"""What the port leaves out is in data/missing.jsonl, not in a note: a menu entry that does nothing has to be listed there."""
import json, pathlib
R = pathlib.Path(__file__).resolve().parents[1]
def test_list():
    rows = [json.loads(l) for l in (R / "data/missing.jsonl").read_text().splitlines()]
    assert len({r["id"] for r in rows}) == len(rows) and {r["status"] for r in rows} <= {"missing", "ported", "excluded"}
    left = [r["id"] for r in rows if r["status"] == "missing"]
    menu = (R / "crates/hud/src/menu.rt").read_text()
    assert "do nothing when chosen" not in menu or {"options", "save-menus", "read-this"} <= set(left)
