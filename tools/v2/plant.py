"""Plants one defect in a crate and asks the prover: is it refused, and by which goals?
Usage: plant.py CRATE FILE OLD NEW [N]   (OLD must occur once, or be the Nth occurrence from 0). Works on a copy."""
import pathlib, re, shutil, subprocess, sys, tempfile
RL = pathlib.Path(__file__).resolve().parents[2]
def prove(crate, src, extra=(), timeout=900):
    """What `bazel run //crates/CRATE:CRATE.dev` runs, with the .rt files taken from `src`. Run the .dev once before."""
    dev = RL / f"bazel-bin/crates/{crate}/{crate}.dev"; st = pathlib.Path(f"{dev}.state")
    c = next(l for l in dev.read_text().split("\n") if " theorem --threads" in l).replace(f"crates/{crate}/src/", f"{src}/").replace('"$(nproc)"', "4")
    w = pathlib.Path(tempfile.mkdtemp(prefix="plant-", dir=RL / "work")); subprocess.run(["cp", "-r", "--reflink=auto", st, w / "state"], check=True)
    try: p = subprocess.run(["bash", "-c", f"state={w}/state; set -- {' '.join(extra)}; {c}"], cwd=f"{dev}.runfiles/_main", capture_output=True, text=True, timeout=timeout); return p.returncode, p.stdout + p.stderr
    finally: shutil.rmtree(w, ignore_errors=True)
def goals(out): return sorted(set(re.findall(r"^    goal ([^\s,:]+)", out, re.M)))
def plant(crate, file, old, new, nth=None):
    d = pathlib.Path(tempfile.mkdtemp(prefix="src-", dir=RL / "work")); shutil.copytree(RL / f"crates/{crate}/src", d / "src")
    f = d / "src" / file; t = f.read_text(); at = [m.start() for m in re.finditer(re.escape(old), t)]
    assert len(at) == 1 or nth is not None and nth < len(at), f"{len(at)} occurrences"
    i = at[nth or 0]; f.write_text(t[:i] + new + t[i + len(old):])
    try: code, out = prove(crate, d / "src")
    finally: shutil.rmtree(d, ignore_errors=True)
    return code, goals(out), out
if __name__ == "__main__":
    code, g, out = plant(*sys.argv[1:5], *(int(x) for x in sys.argv[5:6]))
    print("ACCEPTED" if code == 0 else "refused: " + (", ".join(g) or out[:300]))
