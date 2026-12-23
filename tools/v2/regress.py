"""State regression: the port over 76 recorded sessions (4 demos, 36 random, 36 with every weapon) against reference traces that
equalled C's when they were made (experiments/mutants.py prepare). Four at a time, about 15 s. Usage: regress.py"""
import concurrent.futures as cf, json, pathlib, sys, time
RL = pathlib.Path(__file__).resolve().parents[2]; W = RL.parent / "lab/scratch/rl-mut"
sys.argv = ["mutants.py", "x", str(W)]; sys.path.insert(0, str(RL / "experiments")); import mutants as m
def main():
    out = RL / "work/regress.bin"; t0 = time.time(); b = m.build(RL / "crates/play/src", out)
    if b.returncode: sys.exit(b.stderr[-3000:])
    def one(s):
        t = m.tics(m.play(out, s[1])); ref = (W / "ref" / s[1]).read_bytes().split(b"\n")
        return s[1], len(ref), next((k for k in range(max(len(ref), len(t))) if k >= len(t) or k >= len(ref) or t[k] != ref[k]), None)
    with cf.ThreadPoolExecutor(4) as ex: r = list(ex.map(one, json.load(open(W / "sessions.json"))))
    bad = [x for x in r if x[2] is not None]
    for n, _, k in bad: print(f"DIFFERS {n} at tic {k}")
    print(f"{len(r) - len(bad)} of {len(r)} sessions equal, {sum(x[1] for x in r)} tics, {time.time() - t0:.0f} s"); sys.exit(bool(bad))
if __name__ == "__main__": main()
