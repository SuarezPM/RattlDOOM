"""Mutants of the proved game rules (crates/play): does the prover refuse them, and which inputs tell them from the original?
  mutants.py prepare WORK           sessions' inputs and the original's traces (equal to C's on these sessions)
  mutants.py one WORK ID            builds, runs and proves mutant ID (deterministic), and writes WORK/res/ID.json
  mutants.py list WORK N            prints N mutant ids
Stages: demos (4 recorded), random (36 maps), pilot (36 maps, every weapon). A stage runs only if the earlier ones saw nothing."""
import hashlib, json, os, pathlib, random, re, shutil, struct, subprocess, sys
RL = pathlib.Path(__file__).resolve().parents[1]; ROOT = RL.parents[1]; RR = ROOT / "rattle/rattle"; LAB = ROOT / "workspaces/lab/scratch"
WAD = ROOT / "rattle/x86-model/x86-examples/doom/work/root/usr/share/games/doom/freedoom1.wad"
W = pathlib.Path(sys.argv[2]).resolve(); FILES = ["lib.rt", "spec.rt", "inter.rt", "finale.rt"]
def lump(w, name):
    n, off = struct.unpack("<II", w[4:12])
    for i in range(n):
        p, sz, nm = struct.unpack("<II8s", w[off + 16 * i:off + 16 * i + 16])
        if nm.rstrip(b"\0").decode() == name: d = w[p:p + sz]
    return d
def sessions():
    arm = LAB / "rl-film3/armed.wad"; s = [("demos", f"DEMO{i}", WAD, None) for i in (1, 2, 3, 4)]
    maps = [next(iter(sorted((LAB / "rl-live/maps").glob(f"E{e}M{m}-*-7001.lmp")))) for e in (1, 2, 3, 4) for m in range(1, 10)]
    s += [("random", p.stem, WAD, p) for p in maps]
    byday = {}
    for p in sorted((LAB / "rl-film/exam").glob("*.lmp")): byday.setdefault(tuple(p.read_bytes()[2:4]), p)
    s += [("pilot", p.stem, arm, p) for _, p in sorted(byday.items())]
    return s
def build(src, out):
    B = RR / "bazel-bin/library"; a = []; e = ""; c = RL / "crates"
    for x in ("core", "os", "access", "heap", "global", "alloc", "std"): a.append(f"{x}={B}/{x}/{x}.rti{e}"); e += "," + x
    dep = dict(fixed="", wad="", level=",fixed,wad", tables="", random=",tables", info="", thinkers="", world=",fixed,info,level,random,thinkers,wad", play=",fixed,info,level,random,tables,thinkers,wad,world", game=",play,wad")
    a += [f"{k}={src if k == 'play' else c / k / 'src'}/lib.rt{e}{v}" for k, v in dep.items()] + [f"playmain={RL}/tools/vectors/playmain.rt{e},game,level,play,wad,world,thinkers"]
    return subprocess.run([RR / "build/rattle", "build", "--crate-name", "playmain", "--output", out, "--unproved", "--library-crates", "core,os,access,heap,global,alloc,std", *a], capture_output=True, text=True)
def play(binary, s, limit=120):
    """The trace's lines of one session. A hang or a crash ends it early."""
    try: return subprocess.run(["bash", "-c", f"ulimit -v 8000000; exec {binary} < {W}/in/{s}"], capture_output=True, timeout=limit).stdout
    except subprocess.TimeoutExpired as x: return x.stdout or b""
STRIP = re.compile(rb'"view":\{[^}]*\},?')
def tics(out): return [STRIP.sub(b"", l) for l in out.split(b"\n") if b'"k":"tic"' in l]

REL = {"<": "<=", "<=": "<", ">": ">=", ">=": ">", "==": "!=", "!=": "=="}
ARI = {"wrapping_add": "wrapping_sub", "wrapping_sub": "wrapping_add"}
def sites():
    out = []
    for f in FILES:
        for ln, l in enumerate((RL / "crates/play/src" / f).read_text().split("\n")):
            code = l.split("//")[0]
            if re.match(r"\s*(#|use |ghost|pub mod|mod |const |pub const|pub fn|fn |struct|pub struct|enum|requires|ensures)", code) or not code.strip(): continue
            for m in re.finditer(r" (<|<=|>|>=|==|!=) ", code): out.append((f, ln, m.start(1), m.end(1), REL[m[1]], "relation"))
            for m in re.finditer(r"\b(wrapping_add|wrapping_sub)\b", code): out.append((f, ln, m.start(1), m.end(1), ARI[m[1]], "sign"))
            for m in re.finditer(r"(?<![\w.\[])(\d+)(?![\w.\]])", code): out.append((f, ln, m.start(1), m.end(1), str(int(m[1]) + 1), "constant"))
            for m in re.finditer(r" (&&|\|\|) ", code): out.append((f, ln, m.start(1), m.end(1), {"&&": "||", "||": "&&"}[m[1]], "logic"))
            m = re.match(r"(\s*)((?:self|mo|p|player|sec|it|th)[\w.\[\]() ]* [-+|&^]?= [^;{}]*|self\.\w+\([^;{}]*\));\s*$", code)
            if m: out.append((f, ln, m.start(2), m.end(2) + 1, "", "omission"))
    return out
def pick(n):
    """The same number of each kind, in a fixed random order."""
    kinds = {}; r = random.Random(20261222)
    for s in sites(): kinds.setdefault(s[5], []).append(s)
    for k in sorted(kinds): r.shuffle(kinds[k])
    return [kinds[k][i] for i in range(n) for k in sorted(kinds)][:n]
def main():
    if sys.argv[1] == "prepare":
        (W / "in").mkdir(parents=True, exist_ok=True); (W / "ref").mkdir(exist_ok=True); (W / "res").mkdir(exist_ok=True)
        b = build(RL / "crates/play/src", W / "orig"); assert b.returncode == 0, b.stderr
        for stage, n, wad, lmp in sessions():
            w = wad.read_bytes(); d = lmp.read_bytes() if lmp else lump(w, n); k = 100000
            (W / "in" / n).write_bytes(struct.pack("<I", len(w)) + w + struct.pack("<I", len(d)) + d + struct.pack("<III", k, 1, 0))
        import concurrent.futures as cf
        with cf.ThreadPoolExecutor(4) as ex: r = list(ex.map(lambda s: (s[0], s[1], tics(play(W / "orig", s[1]))), sessions()))
        tot = {}
        for st, n, t in r: (W / "ref" / n).write_bytes(b"\n".join(t)); tot[st] = tot.get(st, 0) + len(t)
        dev = RL / "bazel-bin/crates/play/play.dev"; st = pathlib.Path(f"{dev}.state"); shutil.rmtree(W / "state", ignore_errors=True); shutil.copytree(st, W / "state")
        json.dump([[a, b] for a, b, *_ in sessions()], open(W / "sessions.json", "w")); print(tot, len(sites()), "sites", {k: sum(s[5] == k for s in sites()) for k in {s[5] for s in sites()}}); return
    if sys.argv[1] == "list": print("\n".join(map(str, range(int(sys.argv[3]))))); return
    i = int(sys.argv[3]); f, ln, a, b, new, kind = pick(i + 1)[i]; res = W / "res" / f"{i}.json"
    if res.exists(): return
    w = W / "w" / str(i); shutil.rmtree(w, ignore_errors=True); shutil.copytree(RL / "crates/play/src", w / "src"); L = (w / "src" / f).read_text().split("\n"); old = L[ln]
    L[ln] = old[:a] + new + old[b:]; (w / "src" / f).write_text("\n".join(L))
    o = {"id": i, "file": f, "line": ln + 1, "kind": kind, "old": old.strip(), "new": L[ln].strip()}
    r = build(w / "src", w / "bin"); o["compiles"] = r.returncode == 0
    if not o["compiles"]: o["error"] = r.stderr[:400]
    else:
        S = json.load(open(W / "sessions.json")); o["seen_by"] = None; done = 0
        for st, n in S:
            t = tics(play(w / "bin", n)); ref = (W / "ref" / n).read_bytes().split(b"\n")
            d = next((k for k in range(len(ref)) if k >= len(t) or t[k] != ref[k]), None)
            if d is not None: o.update(seen_by=st, session=n, tic=d, tics_before=done + d); break
            done += len(ref)
        # the proof, as crates/play's .dev runs it
        dev = RL / "bazel-bin/crates/play/play.dev"; c = next(l for l in dev.read_text().split("\n") if " theorem --threads" in l)
        c = c.replace("crates/play/src/", f"{w}/src/").replace('"$(nproc)"', "2"); subprocess.run(["cp", "-r", "--reflink=auto", W / "state", w / "state"], check=True)
        try: p = subprocess.run(["bash", "-c", f"state={w}/state; set --; {c}"], cwd=f"{dev}.runfiles/_main", capture_output=True, text=True, timeout=900); o["proved"] = p.returncode == 0; o["proof_message"] = (p.stdout + p.stderr)[:1200].replace(str(w), "") if p.returncode else ""
        except subprocess.TimeoutExpired: o["proved"] = None; o["proof_message"] = "timeout"
    json.dump(o, open(res, "w"), ensure_ascii=False, indent=1); shutil.rmtree(w, ignore_errors=True)
    print(i, kind, "proved" if o.get("proved") else "refused" if o["compiles"] else "no compile", o.get("seen_by"), o.get("tics_before"), flush=True)
if __name__ == "__main__": main()
