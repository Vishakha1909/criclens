"""Reproduce the descriptive sensitivity, length and diversity checks."""

import argparse
from collections import Counter
import hashlib
from itertools import combinations
import json
from pathlib import Path
from statistics import mean

from criclens.claim_selection import similarity
from scripts.run_claim_selection import CONDITIONS


def analyze(run: dict, report: dict) -> dict:
    by_window = report["results"]["by_window"]
    overall = report["results"]["overall"]
    outputs = run["outputs"]
    if set(outputs) != set(by_window):
        raise ValueError("Generation and scoring windows differ.")

    matches = {}
    for window, counts in by_window.items():
        match = window.split(":", 1)[0]
        totals = matches.setdefault(match, {method: Counter() for method in CONDITIONS})
        for method in CONDITIONS:
            totals[method].update(counts[method])

    method_metrics = {}
    for method in CONDITIONS:
        lengths = [sum(len(sentence.split()) for sentence in row["recaps"][method])
                   for row in outputs.values()]
        values = {"total_words": sum(lengths), "mean_words": mean(lengths),
                  "targets_per_ten_words": 10 * overall[method]["target_covered"] / sum(lengths)}
        if method != "direct":
            selections = [row["selections"][method] for row in outputs.values()]
            values.update(selected_claims=sum(map(len, selections)),
                          distinct_deliveries=sum(len({c["ball"] for c in claims}) for claims in selections),
                          mean_pairwise_jaccard=mean(similarity(a, b) for claims in selections
                                                   for a, b in combinations(claims, 2)))
        method_metrics[method] = values

    leave_one_out = {}
    for window, counts in by_window.items():
        remaining = {method: {
            key: overall[method].get(key, 0) - counts[method].get(key, 0)
            for key in ("target_covered", "sentence_supported")
        } for method in CONDITIONS}
        leave_one_out[window] = {
            "direct_target_lead": remaining["direct"]["target_covered"] - max(
                remaining[method]["target_covered"] for method in CONDITIONS if method != "direct"),
            "salience_support_lead_over_direct": (
                remaining["salience"]["sentence_supported"] - remaining["direct"]["sentence_supported"]),
            "evidence_mmr_target_difference": (
                remaining["evidence_mmr"]["target_covered"] - remaining["mmr"]["target_covered"]),
            "evidence_mmr_support_difference": (
                remaining["evidence_mmr"]["sentence_supported"] - remaining["mmr"]["sentence_supported"]),
        }
    ranges = {key: [min(v[key] for v in leave_one_out.values()),
                    max(v[key] for v in leave_one_out.values())]
              for key in next(iter(leave_one_out.values()))}
    return {"by_match": matches, "length_and_diversity": method_metrics,
            "leave_one_out": leave_one_out, "leave_one_out_ranges": ranges}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generation", type=Path,
                        default=Path("data/interim/cricbuzz/claim_selection/evaluation.json"))
    parser.add_argument("--scores", type=Path, default=Path("reports/claim_selection_results.json"))
    args = parser.parse_args()
    generation = args.generation.read_bytes()
    report = json.loads(args.scores.read_text(encoding="utf-8"))
    if hashlib.sha256(generation).hexdigest() != report["sha256"]["generation"]:
        raise ValueError("The scores refer to a different generation file.")
    print(json.dumps(analyze(json.loads(generation), report), indent=2))


if __name__ == "__main__":
    main()
