"""The contract runs that never got accepted: is their last specification still C's? Writes results/failed-specs.json. Usage: failed_specs.py OUT..."""
import concurrent.futures as cf, glob, json, pathlib, re, sys
import run, tasks
def one(f):
    o = json.load(open(f))
    if o["condition"] != "contract" or o["accepted"]: return
    w = run.X / "work" / ("fs." + o["key"]); (w / "specs").mkdir(parents=True, exist_ok=True); (w / "specs/Lib.antt").write_text(o["rounds"][-1]["files"].get("specs/Lib.antt", ""))
    r = run.judge_spec(w, tasks.T[o["task"]]); run.shutil.rmtree(w)
    return {"key": o["key"], "rounds": len(o["rounds"]), "cases": r["cases"], "wrong": r["wrong"], "verdict": "doesn't check" if r["wrong"] is None else "wrong" if r["wrong"] else "right"}
if __name__ == "__main__":
    with cf.ThreadPoolExecutor(5) as ex: v = [x for x in ex.map(one, sorted(f for d in sys.argv[1:] for f in glob.glob(d + "/*.json"))) if x]
    json.dump(v, open(pathlib.Path(__file__).parent / "results/failed-specs.json", "w"), indent=1); print({k: sum(x["verdict"] == k for x in v) for k in ("right", "wrong", "doesn't check")})
