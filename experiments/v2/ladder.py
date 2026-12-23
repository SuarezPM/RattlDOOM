"""X1 of PLAN.md: 300 new mutants of crates/play against the rules.
  ladder.py prepare WORK    copies the frozen sources and the prover's state, checks the original
  ladder.py run WORK N      mutants 0 to N-1, three at a time; writes WORK/res/ID.json (skips those done)"""
import concurrent.futures as cf, json, pathlib, random, re, shutil, subprocess, sys, time
RL = pathlib.Path(__file__).resolve().parents[2]; cmd, W = sys.argv[1], pathlib.Path(sys.argv[2]).resolve(); N = int(sys.argv[3]) if len(sys.argv) > 3 else 0
sys.argv = ["mutants.py", "x", str(RL.parent / "lab/scratch/rl-mut")]; sys.path[:0] = [str(RL / "experiments"), str(RL / "tools/laws")]; import mutants as m
if (W / "frozen").exists(): m.RL = W / "frozen"   # nothing that this batch reads may change under it
SRC = W / "play/src"
def sites():
    out = []
    for f in m.FILES:
        for ln, l in enumerate((SRC / f).read_text().split("\n")):
            code = l.split("//")[0]
            if re.match(r"\s*(#|use |ghost|pub mod|mod |const |pub const|pub fn|fn |struct|pub struct|enum|requires|ensures|prove!)", code) or not code.strip(): continue
            for x in re.finditer(r" (<|<=|>|>=|==|!=) ", code): out.append((f, ln, x.start(1), x.end(1), m.REL[x[1]], "relation"))
            for x in re.finditer(r"\b(wrapping_add|wrapping_sub)\b", code): out.append((f, ln, x.start(1), x.end(1), m.ARI[x[1]], "sign"))
            for x in re.finditer(r"(?<![\w.\[])(\d+)(?![\w.\]])", code): out.append((f, ln, x.start(1), x.end(1), str(int(x[1]) + 1), "constant"))
            for x in re.finditer(r" (&&|\|\|) ", code): out.append((f, ln, x.start(1), x.end(1), {"&&": "||", "||": "&&"}[x[1]], "logic"))
            x = re.match(r"(\s*)((?:self|mo|p|player|sec|it|th)[\w.\[\]() ]* [-+|&^]?= [^;{}]*|self\.\w+\([^;{}]*\));\s*$", code)
            if x: out.append((f, ln, x.start(2), x.end(2) + 1, "", "omission"))
    return out
def pick(n):
    old = {(r["old"], r["new"]) for r in json.load(open(W / "old.json"))}; kinds = {}; r = random.Random(20261223)
    for s in sites():
        l = (SRC / s[0]).read_text().split("\n")[s[1]]
        if (l.strip(), (l[:s[2]] + s[4] + l[s[3]:]).strip()) not in old: kinds.setdefault(s[5], []).append(s)
    for k in sorted(kinds): r.shuffle(kinds[k])
    return [kinds[k][i] for i in range(n // 5) for k in sorted(kinds)]
def prove(src, w, strip=False):
    if strip:   # the rules removed: clauses, preconditions, invariants, stated facts, and the proofs that speak of them
        for f in src.glob("*.rt"):
            t = re.sub(r"^\s*(requires|ensures)\b.*\n", "", f.read_text(), flags=re.M); t = re.sub(r"^\s*ghost \w+: \{.*\},\n", "", t, flags=re.M); f.write_text(re.sub(r"^\s*prove! \{.*\};\n", "", t, flags=re.M))
    t = (W / "play.dev").read_text(); c = next(l for l in t.split("\n") if " theorem --threads" in l).replace('"$(nproc)"', "4").replace("crates/play/src/", f"{src}/")
    for d in ("proofs", "specs"): c = c.replace(f"crates/play/{d}", f"{W}/{'bare' if strip else 'play'}/{d}")
    st = w / f"state{int(strip)}"; subprocess.run(["cp", "-r", "--reflink=auto", W / "state", st], check=True)
    try: p = subprocess.run(["bash", "-c", f"state={st}; set --; {c}"], cwd=W / "runfiles/_main", capture_output=True, text=True, timeout=600)
    except subprocess.TimeoutExpired: return None, "timeout"
    return p.returncode == 0, p.stdout + p.stderr
def one(i, s):
    res = W / "res" / f"{i}.json"
    if res.exists(): return
    t0 = time.time(); f, ln, a, b, new, kind = s; w = W / "w" / str(i); shutil.rmtree(w, ignore_errors=True); shutil.copytree(SRC, w / "src"); shutil.copytree(SRC, w / "bare")
    L = (SRC / f).read_text().split("\n"); old = L[ln]; L[ln] = old[:a] + new + old[b:]; fn = next((x[1] for k in range(ln, -1, -1) if (x := re.match(r"\s*(?:pub(?:\(crate\))? )?fn (\w+)", L[k]))), "(a table)")
    for d in ("src", "bare"): (w / d / f).write_text("\n".join(L))
    o = dict(id=i, file=f, line=ln + 1, fn=fn, kind=kind, old=old.strip(), new=L[ln].strip()); r = m.build(w / "src", w / "bin"); o["compiles"] = r.returncode == 0
    if o["compiles"]:
        o["seen_by"] = None
        for st, n in json.load(open(m.W / "sessions.json")):
            t = m.tics(m.play(w / "bin", n)); ref = (m.W / "ref" / n).read_bytes().split(b"\n"); d = next((k for k in range(len(ref)) if k >= len(t) or t[k] != ref[k]), None)
            if d is not None: o.update(seen_by=st, session=n, tic=d); break
        ok, out = prove(w / "src", w); o["accepted"] = ok; g = []; cur = None
        for l in out.splitlines():
            if x := re.match(r"error: `(.+?)` has goals", l): cur = x[1]
            if x := re.match(r"    goal ([^\s,:]+)", l): g.append([cur, x[1]])
        o["goals"] = g; o["message"] = "" if ok else out[:600].replace(str(w), "")
        if ok is False: b, bo = prove(w / "bare", w, True); o["bare_accepted"] = b; o["bare_message"] = "" if b else bo[:300].replace(str(w), "")
    o["seconds"] = round(time.time() - t0); json.dump(o, open(res, "w"), ensure_ascii=False, indent=1); shutil.rmtree(w, ignore_errors=True)
    print(i, kind, fn, "accepted" if o.get("accepted") else "refused", o.get("seen_by"), o["seconds"], flush=True)
if __name__ == "__main__":
    if cmd == "prepare":
        for d in ("res", "w"): (W / d).mkdir(parents=True, exist_ok=True)
        (W / "frozen/tools").mkdir(parents=True); shutil.copytree(RL / "crates", W / "frozen/crates"); shutil.copytree(RL / "tools/vectors", W / "frozen/tools/vectors")
        shutil.copytree(RL / "bazel-bin/crates/play/play.dev.runfiles", W / "runfiles")
        shutil.copytree(RL / "crates/play", W / "play"); (W / "bare/specs").mkdir(parents=True); (W / "bare/proofs").mkdir()
        (W / "bare/specs/Lib.antt").write_text("-- none\n"); (W / "bare/proofs/Invariants.antt").write_text("from RattleGenerated.Prelude use ThisTarget\nmod invariants ⦃this_target : ThisTarget⦄ where\n")
        (W / "bare/proofs/Lib.antt").write_text("from RattleGenerated.Prelude use ThisTarget\nmod proofs ⦃this_target : ThisTarget⦄ where\n\nfrom Rattle.core.specs.Lemmas.Auto use auto\n\npub ruleset default_tactic = (auto)\n")
        shutil.copy(RL / "bazel-bin/crates/play/play.dev", W / "play.dev"); shutil.copytree(RL / "bazel-bin/crates/play/play.dev.state", W / "state")
        import tarfile; T = tarfile.open(RL / "experiments/results/runs.tar.xz"); json.dump([json.load(T.extractfile(x)) for x in T if re.search(r"mut/res/\d+\.json$", x.name)], open(W / "old.json", "w"))
        for strip in (False, True): w = W / "w" / f"check{int(strip)}"; shutil.copytree(SRC, w / "src"); ok, out = prove(w / "src", w, strip); print("original,", "rules removed:" if strip else "with rules:", ok, "" if ok else out[:1500])
        print(len(sites()), "sites")
    else:
        P = pick(300)[:N]
        with cf.ThreadPoolExecutor(3) as ex: list(ex.map(lambda x: one(*x), enumerate(P)))
