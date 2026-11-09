"""Create a self-contained Overleaf ZIP for the anonymous midway paper."""

from __future__ import annotations

import argparse
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


MEMBERS = {
    "midway_report.tex": "midway_report.tex",
    "references.bib": "references.bib",
    "acl_natbib.bst": "acl_natbib.bst",
    "style/acl.sty": "style/acl.sty",
    "STYLE_SOURCE.md": "STYLE_SOURCE.md",
    "README.md": "README.md",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paper-root", type=Path, default=Path("paper"))
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("paper/dist/criclens_midway_overleaf.zip"),
    )
    return parser.parse_args()


def build_bundle(paper_root: Path, output: Path) -> None:
    missing = [source for source in MEMBERS if not (paper_root / source).is_file()]
    if missing:
        raise FileNotFoundError(f"Paper bundle is missing files: {missing}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, "w", compression=ZIP_DEFLATED) as archive:
        for source, destination in MEMBERS.items():
            archive.write(paper_root / source, destination)


def main() -> None:
    args = parse_args()
    build_bundle(args.paper_root, args.output)
    print(f"Overleaf bundle: {args.output}")


if __name__ == "__main__":
    main()
