"""Judges again the last specification of every run in OUT (contract and spec conditions). Usage: rejudge.py OUT"""
import json, pathlib, sys, tempfile, concurrent.futures as cf
import run, tasks
def one(f):
    o = json.load(open(f))
    if o["condition"] not in ("contract", "spec") or not o["accepted"]: return
    w = run.X / "work" / ("rejudge." + o["key"]); (w / "specs").mkdir(parents=True, exist_ok=True)
    (w / "specs/Lib.antt").write_text(o["rounds"][-1]["files"]["specs/Lib.antt"]); r = run.judge_spec(w, tasks.T[o["task"]]); o["rounds"][-1]["spec"] = r
    json.dump(o, open(f, "w"), ensure_ascii=False, indent=1); run.shutil.rmtree(w); return o["key"], r["wrong"], r["cases"], r["message"][:700]
with cf.ThreadPoolExecutor(4) as ex:
    for x in ex.map(one, sorted(pathlib.Path(sys.argv[1]).glob("*.json"))):
        if x: print(*x)
