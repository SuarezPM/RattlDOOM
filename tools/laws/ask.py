"""Asks C about the candidate rules on recorded sessions, eight at a time. Usage: ask.py OUT.json [WAD:FILE.lmp ...]
Without sessions: the 76 of experiments/mutants.py."""
import concurrent.futures as cf, json, os, pathlib, subprocess, sys, tempfile
RL = pathlib.Path(__file__).resolve().parents[2]; out = pathlib.Path(sys.argv[1]); extra = sys.argv[2:]
sys.argv = ["mutants.py", "x", str(RL / "work")]; sys.path.insert(0, str(RL / "experiments")); import mutants as m
CFG = m.ROOT / "rattle/x86-model/x86-examples/doom/doom.cfg"
def one(s):
    n, wad, demo = s
    with tempfile.TemporaryDirectory(dir=RL / "work") as d:
        (pathlib.Path(d) / "demo.lmp").write_bytes(demo); r = pathlib.Path(d) / "rules"
        env = dict(HOME=".", SDL_VIDEODRIVER="dummy", SDL_NO_SIGNAL_HANDLERS="1", RL_RULES=str(r))
        subprocess.run([RL / "work/rules/chocolate-doom", "-iwad", wad, "-mmap", "-nosound", "-nogui", "-nodraw", "-config", CFG, "-extraconfig", CFG, "-timedemo", "demo"], cwd=d, env=env, capture_output=True, timeout=300)
        return n, [json.loads(l) for l in r.read_text().splitlines()] if r.exists() else None
S = [(pathlib.Path(x.split(":")[1]).stem, pathlib.Path(x.split(":")[0]).resolve(), pathlib.Path(x.split(":")[1]).read_bytes()) for x in extra] or [(n, w, l.read_bytes() if l else m.lump(w.read_bytes(), n)) for _, n, w, l in m.sessions()]
with cf.ThreadPoolExecutor(8) as ex: R = list(ex.map(one, S))
dead = [n for n, r in R if r is None]; T = {}
for n, r in R:
    for x in r or []:
        t = T.setdefault(x["rule"], dict(asked=0, broken=0, sessions=0, first=[])); t["asked"] += x["asked"]; t["broken"] += x["broken"]; t["sessions"] += x["asked"] > 0
        if x["broken"] and len(t["first"]) < 5: t["first"].append(f"{n}: {x['first']}")
json.dump(dict(sessions=len(R), no_answer=dead, rules=T), open(out, "w"), indent=1)
print(len(R), "sessions; no answer:", dead)
for k, t in T.items(): print(f"{k:>4} asked {t['asked']:>8} in {t['sessions']:>3} sessions, broken {t['broken']:>6}  {t['first'][:2]}")
