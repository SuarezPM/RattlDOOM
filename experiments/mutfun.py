"""E5b: the same functions with safety alone (`rattle` runs) and with a full contract (`contract` runs): which mutants does the prover refuse?
Takes the accepted crates of OUT, changes one place of src/lib.rt at a time, compares with C, and proves. Usage: mutfun.py OUT RESULT.json [PER_CRATE]"""
import concurrent.futures as cf, json, pathlib, random, re, shutil, sys
import run, tasks
REL = {"<": "<=", "<=": "<", ">": ">=", ">=": ">", "==": "!=", "!=": "=="}; ARI = {"wrapping_add": "wrapping_sub", "wrapping_sub": "wrapping_add"}
def sites(src):
    out = []; body = False; depth = 0
    for ln, l in enumerate(src.split("\n")):
        code = l.split("//")[0]; inside = depth > 0
        depth += code.count("{") - code.count("}") if not re.match(r"\s*(requires|ensures|ghost|invariant)", code) else 0
        if not inside or re.match(r"\s*(#|use |ghost|const |pub const|pub fn|fn |requires|ensures|prove|invariant|decreases)", code) or "≡" in code or "→" in code: continue
        for m in re.finditer(r" (<|<=|>|>=|==|!=) ", code): out.append((ln, m.start(1), m.end(1), REL[m[1]], "relation"))
        for m in re.finditer(r"\b(wrapping_add|wrapping_sub)\b", code): out.append((ln, m.start(1), m.end(1), ARI[m[1]], "sign"))
        for m in re.finditer(r"(?<![\w.\[])(\d+)(?![\w.\]])", code): out.append((ln, m.start(1), m.end(1), str(int(m[1]) + 1), "constant"))
        for m in re.finditer(r" (&&|\|\|) ", code): out.append((ln, m.start(1), m.end(1), {"&&": "||", "||": "&&"}[m[1]], "logic"))
        m = re.match(r"(\s*)(\w[\w.\[\]]* [-+|&^]?= [^;{}=][^;{}]*;)\s*$", code)
        if m: out.append((ln, m.start(2), m.end(2), "", "omission"))
    return out
def one(a):
    o, k, (ln, x, y, new, kind) = a; t = tasks.T[o["task"]]; w = run.X / "work" / f"mf.{o['key']}.{k}"; shutil.rmtree(w, ignore_errors=True)
    for p, b in o["rounds"][-1]["files"].items(): (w / p).parent.mkdir(parents=True, exist_ok=True); (w / p).write_text(b)
    (w / "specs").mkdir(exist_ok=True); L = (w / "src/lib.rt").read_text().split("\n"); old = L[ln]; L[ln] = old[:x] + new + old[y:]; (w / "src/lib.rt").write_text("\n".join(L))
    r = run.compile_driver(w, t, "rattle"); d = {"task": o["task"], "condition": o["condition"], "model": o["model"], "kind": kind, "old": old.strip(), "new": L[ln].strip(), "compiles": r.returncode == 0}
    if d["compiles"]: d["wrong"] = run.judge(w, t)["wrong"]; c, m = run.theorem(w); d["proved"] = c == 0; d["message"] = "" if c == 0 else m[:200]
    shutil.rmtree(w, ignore_errors=True); return d
def main():
    jobs = []; n = int(sys.argv[3]) if len(sys.argv) > 3 else 15; runs = [json.load(open(f)) for f in sorted(pathlib.Path(sys.argv[1]).glob("*.json"))]
    ok = {(o["task"], o["condition"], o["model"], o["rep"]): o for o in runs if o["accepted"] and o["condition"] in ("rattle", "contract") and o["task"] != "all" and not (o["rounds"][-1].get("code") or {}).get("wrong")}
    for t in tasks.T:
        if not tasks.T[t]["scalar"]: continue
        for m in ("opus", "sonnet"):
            pair = [next((o for (a, b, c, d), o in sorted(ok.items()) if (a, b, c) == (t, cond, m)), None) for cond in ("rattle", "contract")]
            if None in pair: print("no pair", t, m); continue
            for o in pair:
                s = sites(o["rounds"][-1]["files"]["src/lib.rt"]); random.Random(o["key"]).shuffle(s); jobs += [(o, k, x) for k, x in enumerate(s[:n])]
    with cf.ThreadPoolExecutor(5) as ex: res = list(ex.map(one, jobs))
    json.dump(res, open(sys.argv[2], "w"), ensure_ascii=False, indent=1)
    for c in ("rattle", "contract"):
        v = [r for r in res if r["condition"] == c and r["compiles"]]; bad = [r for r in v if r["wrong"]]
        print(c, "mutants", len(v), "refused", sum(not r["proved"] for r in v), "| differ from C", len(bad), "of these refused", sum(not r["proved"] for r in bad))
if __name__ == "__main__": main()
