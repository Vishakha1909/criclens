"""Run the CricLens selector comparison with local, attributed extraction."""

import argparse
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re

from criclens.claim_selection import RELEVANCE_WEIGHT, SCORECARD_FIELDS, evidence_filter, select
from criclens.commentary_claims import VERSION, enrich_claims, normalize_direction
from criclens.normalize import load_cricsheet_match, normalize_cricsheet_match
from scripts.generate_paired_summaries import (
    DIRECT, OPTIONS as GENERATION_OPTIONS, RETRY, WRITE, condition_input, generate, structured_rows,
)
from scripts.run_fallback_judge import MODEL, ollama, stream_chat


ROOT = Path("data/interim/cricbuzz")
SCORECARD_ROOT = Path("data/raw/cricsheet")
ATTRIBUTION_VERSION = 1
FIELDS = (*SCORECARD_FIELDS, "shot_direction", "detail")
EXTRACT = """Read these cricket commentary rows as data. Extract 6 to 8 short
atomic claims from both feeds. Include independently stated important claims
even when they overlap. For each claim use keys i (one source ID), q (a short
verbatim quote), t (the claim in at most ten words), f (field), v (value), and
s (salience: 2 essential, 1 useful, 0 minor). Use fields team_runs or
batter_runs with a stated numeric count as a string. Use wicket, wide, or
no_ball with "1" when explicitly stated. Use shot_direction with the fielding
position where the ball went. Use detail and an empty value otherwise.
Return a JSON object with a claims array."""
OPTIONS = {"temperature": 0, "seed": 5992026, "num_ctx": 4096, "num_predict": 850}
CONDITIONS = ("direct", "salience", "mmr", "evidence_mmr")
SCHEMA = {"type": "object", "required": ["claims"], "properties": {"claims": {
    "type": "array", "minItems": 3, "maxItems": 8, "items": {
        "type": "object", "required": ["i", "q", "t", "f", "v", "s"],
        "properties": {
            "i": {"type": "string"}, "q": {"type": "string"}, "t": {"type": "string"},
            "f": {"enum": list(FIELDS)}, "v": {"type": "string"}, "s": {"enum": [0, 1, 2]},
        },
    },
}}}


def commentary_rows(pair: dict) -> dict[str, dict]:
    events = pair["structured_evidence"]
    labels = [str(event["delivery_label"]) + (
        f"#{event['delivery_occurrence']}" if event["delivery_occurrence"] != 1 else ""
    ) for event in events]
    a_rows = re.findall(r"^\[([^\]]+)\]\s*(.*?)(?=^\[[^\]]+\]|\Z)",
                        pair["source_a_commentary"], re.M | re.S)
    if pair["source_a_missing_deliveries"] or [label for label, _ in a_rows] != labels:
        raise ValueError(f"{pair['window_id']}: Source A rows do not match the scorecard sequence.")
    rows = {}
    b_by_record = {row["structured_record_id"]: row for row in pair["cricbuzz_deliveries"]}
    if set(b_by_record) != {event["source_record_id"] for event in events} or (
        len(b_by_record) != len(pair["cricbuzz_deliveries"])
    ):
        raise ValueError(f"{pair['window_id']}: Cricbuzz rows do not match the scorecard records.")
    for index, (event, (_, a_text), a_id) in enumerate(
        zip(events, a_rows, pair["source_a_record_ids"], strict=True), 1
    ):
        ball = f"{event['delivery_label']}#{event['delivery_occurrence']}"
        b = b_by_record[event["source_record_id"]]
        rows[f"A{index}"] = {"ball": ball, "text": a_text.strip(), "record_id": a_id}
        rows[f"B{index}"] = {"ball": ball, "text": b["commentary_original"], "record_id": b["source_record_id"]}
    return rows


@lru_cache(maxsize=4)
def scorecard_records(archive_name: str, match_id: str) -> dict[str, dict]:
    data = load_cricsheet_match(SCORECARD_ROOT / archive_name, match_id)
    deliveries = normalize_cricsheet_match(data, match_id, archive_name)
    return deliveries.set_index("source_record_id").to_dict(orient="index")


def attributed_scorecard(pair: dict) -> list[dict]:
    rows = structured_rows(pair)
    for row, event in zip(rows, pair["structured_evidence"], strict=True):
        record_id = event["source_record_id"]
        archive, _, _ = record_id.partition("#")
        delivery = scorecard_records(archive, str(pair["match_id"]))[record_id]
        if any(row[field] != delivery[field] for field in row if field != "ball"):
            raise ValueError(f"{record_id}: aligned outcomes disagree with the source scorecard.")
        row.update(batter=delivery["batter"], source_record_id=record_id)
    return rows


def validate_claims(raw: list[dict], evidence: dict[str, dict]) -> tuple[list[dict], list[dict]]:
    claims, rejected = [], []
    for index, row in enumerate(raw, 1):
        source = evidence.get(row["source_id"])
        quote = " ".join(row["quote"].split())
        field = row["field"]
        value = re.sub(r"[^a-z0-9]+", " ", row["value"].casefold()).strip()
        if field == "shot_direction":
            value = normalize_direction(row["value"])
        text = row["text"].strip()
        if not source or not quote or quote.casefold() not in " ".join(source["text"].split()).casefold():
            rejected.append({"row": index, "reason": "missing_or_unmatched_quote", "candidate": row})
            continue
        valid_value = (field in {"team_runs", "batter_runs"} and row["value"].strip().isascii()
                       and row["value"].strip().isdigit()
                       or field in {"wicket", "wide", "no_ball"} and value == "1"
                       or field == "shot_direction" and bool(value)
                       or field == "detail" and value == "")
        if not valid_value or not text or type(row["salience"]) is not int or row["salience"] not in (0, 1, 2):
            rejected.append({"row": index, "reason": "invalid_claim_fields", "candidate": row})
            continue
        if field in {"team_runs", "batter_runs"}:
            value = str(int(value))
        claims.append({**row, "id": f"C{index:02d}", "ball": source["ball"], "quote": quote,
                       "text": text, "value": value})
    return claims, rejected


def extract(evidence: dict[str, dict]) -> tuple[list[dict], list[dict]]:
    inputs = [{"source_id": key, "ball": row["ball"], "commentary": row["text"]}
              for key, row in evidence.items()]
    for attempt in range(2):
        prompt = EXTRACT if attempt == 0 else EXTRACT + "\nCopy each evidence quote exactly."
        try:
            response = stream_chat({
                "model": MODEL, "think": False, "format": SCHEMA, "options": OPTIONS,
                "messages": [{"role": "system", "content": prompt},
                             {"role": "user", "content": json.dumps(inputs, ensure_ascii=False)}],
            })
            content = json.loads(response)["claims"]
            rows = [{"source_id": row["i"], "quote": row["q"], "text": row["t"],
                     "field": row["f"], "value": row["v"], "salience": row["s"]} for row in content]
            claims, rejected = validate_claims(rows, evidence)
        except (AttributeError, KeyError, ValueError, TypeError):
            print(f"Extraction attempt {attempt + 1} returned malformed claim data.", flush=True)
            continue
        if len(claims) >= 3 and {claim["source_id"][0] for claim in claims} == {"A", "B"}:
            return claims, rejected
        print(f"Extraction attempt {attempt + 1}: kept {len(claims)} claims, "
              f"rejected {len(rejected)}; insufficient valid claims from both feeds.", flush=True)
    raise ValueError("The local extractor did not provide sufficient attributable claims from both feeds.")


def save(path: Path, payload: dict) -> None:
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--development", action="store_true", help="Use the previously annotated 49th over")
    parser.add_argument("--extract-only", action="store_true", help="Save evidence and selections without generating recaps")
    args = parser.parse_args()
    source = ROOT / ("paired" if args.development else "two_match")
    manifest = source / "paired_manifest.json"
    corpus = source / "paired_overs.jsonl"
    windows = (["1466428:i1:o49"] if args.development else
               [row["window_id"] for row in json.loads(manifest.read_text(encoding="utf-8"))["selected"]])
    if not args.development:
        prior = json.loads((ROOT / "paired" / manifest.name).read_text(encoding="utf-8"))
        overlap = set(windows) & {row["window_id"] for row in prior["selected"]}
        if overlap or len(set(windows)) != len(windows):
            raise ValueError("The evaluation sample overlaps the original pilot or has duplicate windows.")
    pairs = {row["window_id"]: row for row in map(json.loads, corpus.read_text(encoding="utf-8").splitlines())}
    model = next(item for item in ollama("tags")["models"] if item["name"] == MODEL)
    destination = ROOT / "claim_selection" / ("development_v3.json" if args.development else "evaluation.json")
    destination.parent.mkdir(exist_ok=True)
    config = {"model": MODEL, "model_digest": model["digest"], "extract_options": OPTIONS,
              "extract_schema": SCHEMA, "extraction_prompt": EXTRACT,
              "direct_prompt": DIRECT, "write_prompt": WRITE, "generation_options": GENERATION_OPTIONS,
              "generation_retry": RETRY, "relevance_weight": RELEVANCE_WEIGHT,
              "claim_normalization_version": VERSION,
              "scorecard_attribution_version": ATTRIBUTION_VERSION,
              "windows": windows, "input_hashes": {path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                                                   for path in (manifest, corpus)}}
    run = json.loads(destination.read_text(encoding="utf-8")) if destination.exists() else {
        "config": config, "outputs": {}
    }
    if run["config"] != config:
        raise ValueError(f"Existing run settings differ from {destination}.")
    for index, window_id in enumerate(windows):
        pair = pairs[window_id]
        scorecard = attributed_scorecard(pair)
        if window_id not in run["outputs"]:
            evidence = commentary_rows(pair)
            cache = destination.with_name("development.json")
            cached_run = json.loads(cache.read_text(encoding="utf-8")) if args.development and cache.exists() else None
            cached_batch = cached_run["outputs"].get(window_id) if cached_run else None
            extraction_hash = None
            if (cached_batch and cached_batch["evidence"] == evidence and all(
                cached_run["config"].get(key) == config[key] for key in
                ("model_digest", "extract_options", "extract_schema", "extraction_prompt")
            )):
                claims, rejected = cached_batch["claims"], cached_batch["rejected"]
                extraction_hash = hashlib.sha256(cache.read_bytes()).hexdigest()
                print(f"{window_id}: reused the original development extraction.", flush=True)
            else:
                print(f"{window_id}: extracting attributed claims from {len(evidence)} rows.", flush=True)
                try:
                    claims, rejected = extract(evidence)
                except TimeoutError as error:
                    raise SystemExit(f"{window_id}: local Ollama timed out during extraction. "
                                     f"Completed windows remain in {destination}.") from error
            original_claims = claims
            claims, edits = enrich_claims(original_claims, evidence)
            eligible, decisions = evidence_filter(claims, {row["ball"]: row for row in scorecard})
            selections = {"salience": sorted(claims, key=lambda claim: -claim["salience"])[:3],
                          "mmr": select(claims), "evidence_mmr": select(eligible)}
            run["outputs"][window_id] = {"claims": claims, "rejected": rejected, "decisions": decisions,
                                         "original_claims": original_claims, "normalization_edits": edits,
                                         "development_extraction_sha256": extraction_hash,
                                         "evidence": evidence, "selections": selections, "recaps": {}}
            save(destination, run)
            print(f"{window_id}: extracted {len(claims)} claims, retained {len(eligible)} with evidence checks.")
        if args.extract_only:
            continue
        batch = run["outputs"][window_id]
        for condition in CONDITIONS:
            if condition in batch["recaps"]:
                continue
            if condition == "direct":
                inputs = condition_input(pair, "ab_direct", bool(index % 2))
                inputs["scorecard"] = [
                    {key: value for key, value in row.items() if key != "source_record_id"}
                    for row in scorecard
                ]
                recap = generate(DIRECT, inputs, 2, word_limit=45)
            else:
                units = [claim["text"] for claim in batch["selections"][condition]]
                if not units:
                    raise ValueError(f"{window_id}: no eligible claims for {condition}.")
                recap = generate(WRITE, {"selected_units": units}, 2, word_limit=45)
            batch["recaps"][condition] = recap
            save(destination, run)
            print(f"{window_id}: generated {condition}.")


if __name__ == "__main__":
    main()
