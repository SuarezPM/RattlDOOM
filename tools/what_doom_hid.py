"""RL-T036: docs/what-doom-hid.md from data/ub-sites.jsonl — counts by kind and subsystem, oracle impact, and five
annotated sites with their C (Chocolate Doom 3.1.1) and Rattle lines. Every number below is computed from the ledger."""
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
C_SRC = ROOT.parents[0] / "lab/scratch/rl-gen/x"  # the oracle's Chocolate Doom 3.1.1 tree (RL-T004)
rows = [json.loads(l) for l in (ROOT / "data/ub-sites.jsonl").read_text().splitlines()]
EXAMPLES = ["RL-UB-0008", "RL-UB-0001", "RL-UB-0003", "RL-UB-0009", "RL-UB-0010"]


def lines(path: Path, at: int, before: int = 1, after: int = 1) -> str:
    if not path.exists() or at < 1:
        return "(source not available)"
    text = path.read_text(errors="replace").splitlines()
    return "\n".join(f"{n:5} {text[n - 1]}" for n in range(max(1, at - before), min(len(text), at + after) + 1))


out = ["# What Doom hid", "",
       "Generated from `data/ub-sites.jsonl` by `tools/what_doom_hid.py` (do not edit by hand). Each entry is a place where",
       "Chocolate Doom 3.1.1 relies on undefined or implementation-defined C behaviour that the Rattle port had to make",
       "explicit; see `tools/rl-ub-site.schema.json` for the fields.", ""]
covers = sum(len(r.get("covers", [])) for r in rows)
out += [f"**{len(rows)} ledger entries**, covering **{covers} Rattle call sites** (`covers`, cross-checked against the",
        "sources by `tests/test_ub_ledger.py`).", "", "## By kind and semantics", "", "| kind | semantics | entries | call sites |", "|---|---|---|---|"]
by = Counter((r["kind"], r["semantics"]) for r in rows)
for (k, s), n in sorted(by.items()):
    cs = sum(len(r.get("covers", [])) for r in rows if (r["kind"], r["semantics"]) == (k, s))
    out.append(f"| {k} | {s} | {n} | {cs} |")
out += ["", "## By subsystem", "", "| subsystem | entries |", "|---|---|"]
for s, n in sorted(Counter(r.get("subsystem", "?") for r in rows).items()):
    out.append(f"| {s} | {n} |")
out += ["", "## Oracle impact", "", "| oracle_impact | entries |", "|---|---|"]
for s, n in sorted(Counter(r["oracle_impact"] for r in rows).items()):
    out.append(f"| {s} | {n} |")
out += ["", "`needed-for-hash` means that any other choice changes the 70-frame hash; `unknown` means no reachable input on the",
        "demo exercised the site, so the choice was not distinguished by the oracle.", "", "## Five sites", ""]
for sid in EXAMPLES:
    r = next(x for x in rows if x["site_id"] == sid)
    c, rl = r["c_location"], r["rattle_location"]
    cfile = C_SRC / c["file"]
    out += [f"### {sid} — {c.get('function', '?')} ({r['kind']}, {r['semantics']}, oracle impact: {r['oracle_impact']})", "",
            f"C, `{c['file']}:{c['line']}`:", "", "```c", lines(cfile, c["line"]), "```", "",
            f"Rattle, `{rl['file']}:{rl['line']}`:", "", "```rust", lines(ROOT / rl["file"], rl["line"]), "```", "",
            r.get("notes", ""), "", f"Run records: {', '.join(r['run_ids']) or '—'}.", ""]
(ROOT / "docs/what-doom-hid.md").write_text("\n".join(out) + "\n")
print("docs/what-doom-hid.md:", len(rows), "entries,", covers, "call sites")
