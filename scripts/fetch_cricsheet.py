"""Download the pinned Cricsheet archives used by the Phase 2A pilot."""

from __future__ import annotations

import hashlib
import shutil
import urllib.request
from pathlib import Path


ARCHIVES = {
    "ipl_json.zip": (
        "https://cricsheet.org/downloads/ipl_json.zip",
        "46ff2f5e41147510a55502e52ea8761b216a319974cad907d6ff2d8c2d4be495",
    ),
    "t20s_json.zip": (
        "https://cricsheet.org/downloads/t20s_json.zip",
        "956f29df9d2b95dd6fe12de5bc70d4522f23693e5e7e2ac4c1a004e1b541ad8e",
    ),
    "odis_json.zip": (
        "https://cricsheet.org/downloads/odis_json.zip",
        "ee59a7778ad4c0d7b676cd2d111a694126178b611404c2dd37e0ec8aeee3ca95",
    ),
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    destination = Path("data/raw/cricsheet")
    destination.mkdir(parents=True, exist_ok=True)
    for filename, (url, expected_hash) in ARCHIVES.items():
        output = destination / filename
        if output.exists():
            actual_hash = sha256(output)
            if actual_hash != expected_hash:
                raise RuntimeError(f"Existing raw archive has an unexpected hash: {output}")
            print(f"Verified existing {output}")
            continue

        partial = output.with_suffix(output.suffix + ".part")
        request = urllib.request.Request(url, headers={"User-Agent": "CricLens academic research downloader/0.1"})
        try:
            with urllib.request.urlopen(request, timeout=120) as response, partial.open("wb") as stream:
                shutil.copyfileobj(response, stream)
            actual_hash = sha256(partial)
            if actual_hash != expected_hash:
                raise RuntimeError(f"Downloaded archive hash mismatch for {filename}")
            partial.replace(output)
        finally:
            if partial.exists():
                partial.unlink()
        print(f"Downloaded and verified {output}")


if __name__ == "__main__":
    main()

