"""RL-T023/T037: data/tiers.jsonl from a fresh_verdict.sh profile — per crate .rt/.antt lines, contract clauses and the
seconds of its proof steps (theorem, contracts, typing, verdict), with the run that measured them.
Usage: tiers.py PROFILE.json.gz RUN_ID"""
import gzip
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
d = json.load(gzip.open(sys.argv[1]))
ev = d["traceEvents"] if isinstance(d, dict) else d
per = defaultdict(Counter)
for e in ev:
    m = re.search(r"^(.*?) (?:of )?(@rattle)?//(crates/[a-z]+|app|live):([a-z.]+)", e.get("name", "") or "")
    if e.get("ph") == "X" and m and not m.group(2) and not m.group(1).startswith(("Acquiring", "Writing", "Creating")):
        per[m.group(3).split("/")[-1]][m.group(1)] += e.get("dur", 0) / 1e6
rows = []
for c, steps in sorted(per.items()):
    src = ROOT / (c if c in ("app", "live") else f"crates/{c}")
    rt = sum(len(p.read_text().splitlines()) for p in src.rglob("*.rt"))
    antt = sum(len(p.read_text().splitlines()) for p in src.rglob("*.antt"))
    clauses = sum(len(re.findall(r"\b(ensures|requires)\b", p.read_text())) for p in src.rglob("*.rt"))
    rows.append({"crate": c, "tier": 1, "proved": True, "rt_lines": rt, "antt_lines": antt, "contract_clauses": clauses,
                 "step_seconds": {k: round(v, 1) for k, v in steps.items()}, "total_seconds": round(sum(steps.values()), 1),
                 "run_id": sys.argv[2], "note": "from-nothing build: fresh output base, fresh ANTT_CACHE_DIR, no disk cache"})
(ROOT / "data/tiers.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
print(len(rows), "crates")
