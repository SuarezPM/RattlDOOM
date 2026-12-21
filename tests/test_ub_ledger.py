import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import ub_ledger  # noqa: E402

SITE = {"site_id": "RL-UB-0001", "kind": "UB-SOV", "c_location": {"file": "src/doom/m_fixed.c", "line": 40, "function": "FixedMul"},
        "rattle_location": {"crate": "fixed", "file": "src/lib.rt", "line": 10}, "discovered_by": "review", "semantics": "wrapping",
        "oracle_impact": "unknown", "run_ids": ["01MA8Z7MGF4HC3DF9BVATGZHQS"]}


def test_append_validate_report(tmp_path):
    p = tmp_path / "ub.jsonl"
    ub_ledger.append(SITE, p)
    with pytest.raises(ValueError):
        ub_ledger.append(SITE, p)  # duplicate
    with pytest.raises(ValueError):
        ub_ledger.append(dict(SITE, site_id="RL-UB-0002", kind="NOPE"), p)
    assert "| UB-SOV | wrapping | 1 |" in ub_ledger.report(p)


def test_schema_equals_sdd():
    a = Path(__file__).resolve().parents[3] / "sdd/specs/003-rattloom/contracts/rl-ub-site.schema.json"
    assert a.read_bytes() == (Path(__file__).resolve().parents[1] / "tools/rl-ub-site.schema.json").read_bytes()


def test_every_ledger_entry_is_valid():
    rows = [json.loads(l) for l in ub_ledger.LEDGER.read_text().splitlines()]
    bad = {r["site_id"]: ub_ledger.validate(r) for r in rows if ub_ledger.validate(r)}
    assert not bad


def test_every_wrapping_call_site_has_a_site_id():
    """RL-T021 grep cross-check: each `wrapping_*`/`saturating_*` call in crates/ is listed by some ledger entry."""
    missing = [s for s, ids in ub_ledger.call_sites().items() if not ids]
    assert ub_ledger.call_sites(), "no call sites found"
    assert not missing, missing[:10]
