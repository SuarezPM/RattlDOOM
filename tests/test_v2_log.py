"""Every line of the v2 record is complete, and ids run without gaps (nothing was removed)."""
import importlib.util, json, pathlib
import pytest
R = pathlib.Path(__file__).resolve().parents[1]
s = importlib.util.spec_from_file_location("log", R / "tools/v2/log.py"); log = importlib.util.module_from_spec(s); s.loader.exec_module(log)

@pytest.mark.parametrize("kind", log.FIELDS)
def test_lines(kind):
    p = R / f"data/v2/{kind}.jsonl"
    rows = [json.loads(l) for l in p.read_text().splitlines()] if p.exists() else []
    assert [r["id"] for r in rows] == [f"{kind[0].upper()}{i + 1}" for i in range(len(rows))]
    assert not [(r["id"], m) for r in rows if (m := log.missing(kind, r))]

def test_incomplete_line_is_refused():
    assert log.missing("errors", {"id": "E1", "at": "x", "commit": "x", "where": "a"}) == ["kind", "found_by", "rule_would", "note"]
