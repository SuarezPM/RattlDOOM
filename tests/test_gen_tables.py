"""RL-T009: generated values equal the instrumented runtime dump."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import deh  # noqa: E402
import gen_tables  # noqa: E402

DUMP = Path(__file__).resolve().parents[1] / "oracle/trace.jsonl.tables.json"


def test_equal_to_runtime_dump():
    c = gen_tables.load()
    d = json.loads(DUMP.read_text())
    for k in ("finesine", "finetangent", "tantoangle", "rndtable"):
        assert c[k] == d[k], k
    frames, _ = deh.parse((DUMP.parent / "freedoom1.deh").read_text(encoding="latin1"))
    assert set(frames) == {47, 48, 185, 419, 685, 687, 689}
    # the runtime table is the C table with the IWAD's DEHACKED lump applied
    assert [s[:3] + s[4:] for s in d["states"]] == deh.apply(c["states"], frames)
    assert [s[:3] + s[4:] for s in d["states"]] != c["states"]
    assert [bool(a) for a in c["actions"]] == [bool(s[3]) for s in d["states"]]
    assert [m[:22] for m in c["mobjinfo"]] == d["mobjinfo"]
