import pytest

from scripts.prepare_cricbuzz_paste import parse_deliveries


def test_paste_reads_delivery_rows_in_chronological_order_with_repeats():
    rows, unresolved = parse_deliveries(
        "Context\n0.2\nW\nBowler to Batter, out\n"
        "0.1\nBowler to Batter, no run\n0.1\nBowler to Batter, wide\n"
        "0.0\nUnrelated line\n"
    )
    assert [row["label"] for row in rows] == ["0.1", "0.1", "0.2"]
    assert [row["line"] for row in rows] == [7, 5, 2]
    assert rows[0]["commentary_original"].endswith("wide")
    assert unresolved == [9]


def test_paste_rejects_order_reset():
    with pytest.raises(ValueError, match="one innings"):
        parse_deliveries(
            "0.1\nBowler to Batter, no run\n"
            "1.1\nBowler to Batter, no run\n"
        )
