"""Run the scorecard-only baseline on the frozen calibration overs."""

import argparse
import hashlib
import json
from pathlib import Path

from criclens.scorecard import build_recap, render_recap_card


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--windows", type=Path, default=Path("data/interim/phase2a/calibration_windows.jsonl"))
    parser.add_argument("--config", type=Path, default=Path("config/source_a_fallback_v1.json"))
    parser.add_argument("--output-dir", type=Path, default=Path("data/interim/scorecard_baseline"))
    parser.add_argument("--card-window", default="1415755:i1:o18")
    args = parser.parse_args()
    raw_windows = args.windows.read_bytes()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    windows = [json.loads(line) for line in raw_windows.splitlines() if line.strip()]
    by_id = {window["window_id"]: window for window in windows}
    if len(windows) != config["window_count"] or len(by_id) != len(windows):
        parser.error("Input windows must match the configured count and have unique IDs.")
    if args.card_window not in by_id:
        parser.error(f"Demo window {args.card_window!r} is absent from the input.")
    recaps = {window_id: build_recap(window) for window_id, window in by_id.items()}
    limit = config["summary_word_limit"]
    if any(recap["word_count"] > limit for recap in recaps.values()):
        parser.error(f"A generated recap exceeds the {limit}-word budget.")
    result = {
        "method": "scorecard_template_v1",
        "input": args.windows.as_posix(),
        "input_sha256": hashlib.sha256(raw_windows).hexdigest(),
        "word_limit": limit,
        "recaps": list(recaps.values()),
    }
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "recaps.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    card = render_recap_card(recaps[args.card_window], by_id[args.card_window])
    (args.output_dir / "recap_card.md").write_text(card, encoding="utf-8")
    counts = [recap["word_count"] for recap in recaps.values()]
    print(f"Generated {len(recaps)} scorecard recaps ({min(counts)}–{max(counts)} words).")


if __name__ == "__main__":
    main()
