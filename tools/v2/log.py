"""The research record of v2: one JSON line per event, written when it happens. Lines are only added.
Usage: log.py laws|errors|upkeep|decisions key=value ...   (adds id, time and commit; says what is missing)"""
import datetime, json, pathlib, subprocess, sys
D = pathlib.Path(__file__).resolve().parents[2] / "data/v2"
FIELDS = {
    "laws": ["rule", "event", "note"],                 # event: predicted, checked-in-c, attempt, proved, refused-defect, dropped
    "errors": ["where", "kind", "found_by", "rule_would", "note"],  # found_by: compiler, safety-proof, rule, c, test, reading
    "upkeep": ["change", "goal", "rule", "note"],
    "decisions": ["what", "why", "who"],
}
def missing(kind, row): return [f for f in ["id", "at", "commit", *FIELDS[kind]] if not str(row.get(f, "")).strip()]
def main():
    kind, row = sys.argv[1], dict(a.split("=", 1) for a in sys.argv[2:]); p = D / f"{kind}.jsonl"
    n = len(p.read_text().splitlines()) if p.exists() else 0
    git = lambda *a: subprocess.run(["git", *a], cwd=D, capture_output=True, text=True).stdout.strip()
    row = {"id": f"{kind[0].upper()}{n + 1}", "at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
           "commit": git("rev-parse", "--short", "HEAD") + ("+" if git("status", "--porcelain", "--", "../../crates") else ""), **row}
    if m := missing(kind, row): sys.exit(f"missing: {', '.join(m)}")
    with p.open("a") as f: f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(row["id"])
if __name__ == "__main__": main()
