from zipfile import ZipFile

from scripts.package_midway import MEMBERS, build_bundle


def test_midway_bundle_contains_only_submission_files(tmp_path) -> None:
    paper_root = tmp_path / "paper"
    for source in MEMBERS:
        path = paper_root / source
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source, encoding="utf-8")
    output = tmp_path / "bundle.zip"

    build_bundle(paper_root, output)

    with ZipFile(output) as archive:
        assert set(archive.namelist()) == set(MEMBERS.values())
