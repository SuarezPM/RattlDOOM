"""Moves the line numbers of data/ub-sites.jsonl after an edit of crates/, by a diff against the commit that they are right for.
Usage: relocate.py [COMMIT]   (default HEAD, with the ledger as committed there). Entries whose line vanished are printed. Run it with uv run."""
import difflib, json, pathlib, re, subprocess, sys
RL = pathlib.Path(__file__).resolve().parents[2]; C = sys.argv[1] if len(sys.argv) > 1 else "HEAD"
show = lambda f: subprocess.run(["git", "show", f"{C}:{f}"], cwd=RL, capture_output=True, text=True, check=True).stdout.splitlines()
maps = {}
def move(f, n):
    if f not in maps:
        a = show(f); b = (RL / f).read_text().splitlines(); m = {}
        for t, i, j, k, l in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
            if t == "equal": m |= {i + d + 1: k + d + 1 for d in range(j - i)}
        # a line that moved to another place: the same text, once
        for i, x in enumerate(a, 1):
            if i not in m and len(x.strip()) > 12 and [y.strip() for y in b].count(x.strip()) == 1: m[i] = [y.strip() for y in b].index(x.strip()) + 1
        maps[f] = m
    return maps[f].get(n)
L = RL / "data/ub-sites.jsonl"; rows = [json.loads(l) for l in show("data/ub-sites.jsonl")]
for r in rows:
    q = r["rattle_location"]
    if q.get("line"):
        k = move(q["file"], q["line"])
        if k: q["line"] = k
        else: print("gone", r["site_id"], f"{q['file']}:{q['line']}", show(q["file"])[q["line"] - 1].strip())
L.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
sys.path.insert(0, str(RL / "tools")); import ub_ledger; print(ub_ledger.refresh())
