"""After X1, not in the plan: do mutants that the 76 sessions don't tell apart change the game on the wider set (528 recorded sessions, and 281 on the gift level set)?
Usage: wider.py WORK ID ...   compares each mutant with the original, six at a time; writes results/wider.json"""
import concurrent.futures as cf, json, pathlib, shutil, struct, sys
RL = pathlib.Path(__file__).resolve().parents[2]; W = pathlib.Path(sys.argv[1]).resolve(); ids = [int(x) for x in sys.argv[2:]]; LAB = RL.parent / "lab/scratch"
sys.argv = ["m", "x", str(LAB / "rl-mut")]; sys.path.insert(0, str(RL / "experiments")); import mutants as m
m.RL = W / "frozen"; I = lambda *v: struct.pack("<%dI" % len(v), *v); wad = m.WAD; gift = RL / "work/gift.wad"; armed = LAB / "rl-film3/armed.wad"
maps = sorted((LAB / "rl-live/maps").glob("*.lmp")); exam = sorted((LAB / "rl-film/exam").glob("*.lmp")); takes = sorted((LAB / "rl-film3/takes").glob("*.lmp"))
S = [(gift, f) for f in maps + exam] + [(wad, f) for f in maps] + [(armed, f) for f in exam + takes]; D = {w: w.read_bytes() for w in (wad, gift, armed)}
def run(b, s):
    import subprocess; w, f = s; d = f.read_bytes(); p = subprocess.run(["bash", "-c", f"ulimit -v 8000000; exec {b}"], input=I(len(D[w])) + D[w] + I(len(d)) + d + I(100000, 1, 0), capture_output=True, timeout=120); return m.tics(p.stdout)
def build(src, out): r = m.build(src, out); assert not r.returncode, r.stderr[:500]
T = W / "wider"; T.mkdir(exist_ok=True); build(W / "play/src", T / "orig"); out = {}; res = RL / "experiments/v2/results/wider.json"
if res.exists(): out = json.load(open(res))
for i in ids:
    r = json.load(open(W / f"res/{i}.json")); src = T / f"src{i}"; shutil.rmtree(src, ignore_errors=True); shutil.copytree(W / "play/src", src); f = src / r["file"]; L = f.read_text().split("\n"); assert L[r["line"] - 1].strip() == r["old"]
    ind = L[r["line"] - 1][:len(L[r["line"] - 1]) - len(L[r["line"] - 1].lstrip())]; L[r["line"] - 1] = ind + r["new"]; f.write_text("\n".join(L)); build(src, T / f"m{i}")
    def one(s): a, b = run(T / "orig", s), run(T / f"m{i}", s); return next((k for k in range(max(len(a), len(b))) if k >= len(a) or k >= len(b) or a[k] != b[k]), None)
    with cf.ThreadPoolExecutor(6) as ex: d = list(ex.map(one, S))
    hit = [(k, S[j]) for j, k in enumerate(d) if k is not None]; out[str(i)] = dict(fn=r["fn"], old=r["old"], new=r["new"], sessions=len(S), differ=len(hit), first=f"{hit[0][1][0].name} {hit[0][1][1].stem} tic {hit[0][0]}" if hit else None)
    print(i, r["fn"], len(hit), "of", len(S), out[str(i)]["first"], flush=True); json.dump(out, open(res, "w"), indent=1)
