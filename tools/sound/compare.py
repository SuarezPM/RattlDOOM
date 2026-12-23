"""The port's calls to the sound card against C's, on recorded sessions, six at a time. Usage: compare.py [WAD:FILE.lmp ...]   (default: the 76)"""
import concurrent.futures as cf, pathlib, re, struct, subprocess, sys, tempfile
RL = pathlib.Path(__file__).resolve().parents[2]; extra = sys.argv[1:]; sys.argv = ["m", "x", str(RL / "work")]; sys.path.insert(0, str(RL / "experiments")); import mutants as m
names = [x for x in re.findall(r'SOUND(?:_LINK)?\("(\w+)"', (RL / "work/sound/src/src/doom/sounds.c").read_text().split("S_sfx[] =")[1])]; ids = {n: str(i) for i, n in enumerate(names)}
DEP = dict(fixed="", wad="", level="fixed,wad", tables="", random="tables", info="", thinkers="", world="fixed,info,level,random,thinkers,wad", play="fixed,info,level,random,tables,thinkers,wad,world", game="play,wad", sound="level,play,wad")
def build(main, name, out, dep):
    B = m.RR / "bazel-bin/library"; a = []; e = ""
    for x in ("core", "os", "access", "heap", "global", "alloc", "std"): a.append(f"{x}={B}/{x}/{x}.rti{e}"); e += "," + x
    a += [f"{k}={RL}/crates/{k}/src/lib.rt{e}{',' + v if v else ''}" for k, v in DEP.items()] + [f"{name}={main}{e},{dep}"]
    r = subprocess.run([m.RR / "build/rattle", "build", "--crate-name", name, "--output", out, "--unproved", "--library-crates", "core,os,access,heap,global,alloc,std", *a], capture_output=True, text=True)
    if r.returncode: sys.exit(r.stderr[-3000:])
def one(s):
    n, wad, demo = s; w = wad.read_bytes()
    with tempfile.TemporaryDirectory(dir=RL / "work") as d:
        d = pathlib.Path(d); (d / "x.lmp").write_bytes(demo); subprocess.run([RL / "tools/sound/oracle.sh", d / "x.lmp", wad, d / "c"], capture_output=True, timeout=300)
        c = [" ".join(ids.get(x, x) if i == 3 and " start " in l else x for i, x in enumerate(l.split(" "))) for l in (d / "c").read_text().splitlines()]
        p = subprocess.run([RL / "work/soundmain"], input=struct.pack("<I", len(w)) + w + struct.pack("<I", len(demo)) + demo, capture_output=True, timeout=300).stdout.decode().splitlines()
    k = next((i for i in range(max(len(c), len(p))) if i >= len(c) or i >= len(p) or c[i] != p[i]), None)
    return n, len(c), k, c[k - 2:k + 3] if k is not None else "", p[k - 2:k + 3] if k is not None else ""
if __name__ == "__main__":
    build(RL / "tools/sound/soundmain.rt", "soundmain", RL / "work/soundmain", "game,sound,play,wad")
    S = [(pathlib.Path(x.split(":")[1]).stem, pathlib.Path(x.split(":")[0]).resolve(), pathlib.Path(x.split(":")[1]).read_bytes()) for x in extra] or [(n, w, l.read_bytes() if l else m.lump(w.read_bytes(), n)) for _, n, w, l in m.sessions()]
    with cf.ThreadPoolExecutor(6) as ex: R = list(ex.map(one, S))
    bad = [r for r in R if r[2] is not None]
    for r in bad[:6]: print("DIFFERS", *r)
    print(f"{len(R) - len(bad)} of {len(R)} sessions equal, {sum(r[1] for r in R)} calls"); sys.exit(bool(bad))
