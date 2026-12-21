"""UB-site ledger for Rattloom (RL-FR-007): every C undefined/implementation-defined behavior met while porting."""
import json
import sys
from collections import Counter
from pathlib import Path

from jsonschema import Draft202012Validator

HERE = Path(__file__).resolve().parent
SCHEMA = json.loads((HERE / "rl-ub-site.schema.json").read_text())
LEDGER = HERE.parent / "data" / "ub-sites.jsonl"


def validate(site: dict) -> list[str]:
    return [e.message for e in Draft202012Validator(SCHEMA).iter_errors(site)]


def append(site: dict, path: Path = LEDGER) -> None:
    errs = validate(site)
    if errs:
        raise ValueError("; ".join(errs))
    path.parent.mkdir(parents=True, exist_ok=True)
    ids = {json.loads(l)["site_id"] for l in path.read_text().splitlines()} if path.exists() else set()
    if site["site_id"] in ids:
        raise ValueError(f"duplicate {site['site_id']}")
    with open(path, "a") as fh:
        fh.write(json.dumps(site, ensure_ascii=False) + "\n")


def call_sites(path: Path = LEDGER, root: Path = HERE.parent) -> dict[str, list[str]]:
    """Every `wrapping_*`/`saturating_*` call line in crates/ → the site_ids that list it (covers or rattle_location)."""
    import re
    rows = [json.loads(l) for l in path.read_text().splitlines()] if path.exists() else []
    by: dict[str, list[str]] = {}
    for r in rows:
        locs = list(r.get("covers", [])) + [f"{r['rattle_location']['file']}:{r['rattle_location']['line']}"]
        for loc in locs:
            by.setdefault(loc, []).append(r["site_id"])
    out = {}
    for f in sorted((root / "crates").rglob("*.rt")):
        for i, line in enumerate(f.read_text().splitlines(), 1):
            if re.search(r"\b(wrapping|saturating)_[a-z]+\(", line):
                loc = f"{f.relative_to(root)}:{i}"
                out[loc] = sorted(set(by.get(loc, [])))
    return out


def report(path: Path = LEDGER) -> str:
    rows = [json.loads(l) for l in path.read_text().splitlines()] if path.exists() else []
    by = Counter((r["kind"], r["semantics"]) for r in rows)
    lines = ["| kind | semantics | sites |", "|---|---|---|"] + [f"| {k} | {s} | {n} |" for (k, s), n in sorted(by.items())]
    return "\n".join(lines) + f"\n\nTotal: {len(rows)}\n"


if __name__ == "__main__":
    if sys.argv[1:2] in (["report"], ["sites"]):
        print(report())
        sites = call_sites()
        for loc, ids in sites.items():
            print(loc, " ".join(ids) or "MISSING")
        print(f"{len(sites)} call sites, {sum(1 for v in sites.values() if not v)} without a site_id")
    else:
        print(report())
