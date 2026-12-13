"""Generate a matched pilot with a local model and no annotation labels."""

import argparse
import hashlib
import json
from pathlib import Path

if __package__:
    from .run_fallback_judge import MODEL, ollama
else:
    from run_fallback_judge import MODEL, ollama


ROOT = Path("data/interim/cricbuzz/paired")
CONDITIONS = ("a_direct", "b_direct", "ab_direct", "ab_units")
OPTIONS = {"temperature": 0, "seed": 5992026, "num_ctx": 4096, "num_predict": 125}
RETRY = " Use very short sentences of about ten words each. Return only the JSON object."
CONSTRAINTS = (
    "Use only the evidence provided. Prioritize the important events. "
    "Preserve attribution for disputed commentary and avoid guessing. "
)
DIRECT = CONSTRAINTS + (
    "Summarize this cricket over in exactly two short, self-contained sentences. "
    "Each sentence should convey one main fact in roughly 12 words. Aim for 24 words total and use at most 45. "
    "Return a JSON object with a sentences array."
)
SELECT = CONSTRAINTS + (
    "Select three distinct, concise factual units from this cricket over. "
    "Each unit should be one short proposition of at most 12 words. Return a JSON object with a sentences array."
)
WRITE = CONSTRAINTS + (
    "Write a recap using only the selected factual units in this input. "
    "Return exactly two short, self-contained sentences with one main fact per sentence. "
    "Aim for 24 words total and use at most 45. Return a JSON object with a sentences array."
)


def structured_rows(pair: dict) -> list[dict]:
    return [{
        "ball": f"{event['delivery_label']}#{event['delivery_occurrence']}",
        **{field: event[field] for field in ("runs_total", "runs_batter", "is_wide", "is_no_ball", "is_wicket")},
    } for event in pair["structured_evidence"]]


def condition_input(pair: dict, condition: str, reverse_order: bool) -> dict:
    a = ("Source A", pair["source_a_commentary"])
    b = ("Cricbuzz", "\n".join(f"[{row['delivery_label']}] {row['commentary_original']}"
                             for row in pair["cricbuzz_deliveries"]))
    sources = {"a_direct": [a], "b_direct": [b], "ab_direct": [a, b], "ab_units": [a, b]}[condition]
    return {"scorecard": structured_rows(pair),
            "commentary": dict(reversed(sources) if reverse_order else sources)}


def generate(prompt: str, inputs: dict, count: int, *, word_limit: int | None) -> list[str]:
    schema = {"type": "object", "required": ["sentences"], "additionalProperties": False,
              "properties": {"sentences": {"type": "array", "items": {"type": "string"},
                                           "minItems": count, "maxItems": count}}}
    for attempt in range(2):
        instruction = prompt if attempt == 0 else prompt + RETRY
        response = ollama("chat", {
            "model": MODEL, "stream": False, "think": False, "format": schema, "options": OPTIONS,
            "messages": [{"role": "system", "content": instruction},
                         {"role": "user", "content": json.dumps(inputs, ensure_ascii=False)}],
        })
        try:
            sentences = [sentence.strip() for sentence in json.loads(response["message"]["content"])["sentences"]]
        except (json.JSONDecodeError, KeyError):
            continue
        if len(sentences) != count or not all(sentences) or len(set(sentences)) != len(sentences):
            continue
        if word_limit and sum(len(sentence.split()) for sentence in sentences) > word_limit:
            continue
        return sentences
    raise ValueError("Local model did not return a valid response within two attempts.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--windows", type=int, default=4)
    args = parser.parse_args()
    manifest_path = args.root / "paired_manifest.json"
    windows_path = args.root / "paired_overs.jsonl"
    selected = json.loads(manifest_path.read_text(encoding="utf-8"))["selected"]
    if not 1 <= args.windows <= len(selected):
        parser.error("--windows must be within the frozen sample.")
    pairs = {pair["window_id"]: pair for pair in map(json.loads, windows_path.read_text(encoding="utf-8").splitlines())}
    model = next(item for item in ollama("tags")["models"] if item["name"] == MODEL)
    output = args.root / "summary_generation.json"
    run = {
        "model": MODEL, "model_digest": model["digest"], "options": OPTIONS, "think": False,
        "prompts": {"direct": DIRECT, "select": SELECT, "write": WRITE, "retry_suffix": RETRY},
        "inputs_sha256": {path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                           for path in (manifest_path, windows_path)},
        "windows": [item["window_id"] for item in selected[:args.windows]], "outputs": {},
    }
    if output.exists():
        existing = json.loads(output.read_text(encoding="utf-8"))
        if {key: existing[key] for key in run if key != "outputs"} != {
            key: run[key] for key in run if key != "outputs"
        }:
            raise ValueError("Generation settings differ from the existing run.")
        run = existing
    for index, window_id in enumerate(run["windows"]):
        batch = run["outputs"].setdefault(window_id, {})
        for condition in CONDITIONS:
            if condition in batch:
                continue
            evidence = condition_input(pairs[window_id], condition, reverse_order=bool(index % 2))
            if condition == "ab_units":
                units = generate(SELECT, evidence, 3, word_limit=None)
                sentences = generate(WRITE, {"selected_units": units}, 2, word_limit=45)
                result = {"sentences": sentences, "selected_units": units}
            else:
                result = {"sentences": generate(DIRECT, evidence, 2, word_limit=45)}
            batch[condition] = result
            temporary = output.with_suffix(".tmp")
            temporary.write_text(json.dumps(run, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            temporary.replace(output)
            print(f"Generated {window_id} {condition}", flush=True)


if __name__ == "__main__":
    main()
