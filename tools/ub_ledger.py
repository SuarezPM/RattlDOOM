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


def report(path: Path = LEDGER) -> str:
    rows = [json.loads(l) for l in path.read_text().splitlines()] if path.exists() else []
    by = Counter((r["kind"], r["semantics"]) for r in rows)
    lines = ["| kind | semantics | sites |", "|---|---|---|"] + [f"| {k} | {s} | {n} |" for (k, s), n in sorted(by.items())]
    return "\n".join(lines) + f"\n\nTotal: {len(rows)}\n"


if __name__ == "__main__":
    print(report())
