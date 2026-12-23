"""Runs one agent on one task. The agent has no tools: it answers with files, this program compiles and proves them, and sends the
compiler's messages back, at most ROUNDS times. The comparison with C is recorded for every round and never shown to the agent.
Usage: run.py OUT TASK CONDITION MODEL REP
Conditions: rust; rattle (with the manual); blind (Rattle without the manual); contract (manual, and a full functional contract);
spec (manual, only the specification, no code)."""
import json, os, pathlib, random, re, shutil, struct, subprocess, sys, tempfile, time
import tasks
H = pathlib.Path(__file__).resolve().parent; ROOT = H.parents[2]; RATTLE = ROOT / "rattle"; RR = RATTLE / "rattle"
X = pathlib.Path(os.environ.get("RL_EXP", H.parents[1] / "lab" / "scratch" / "rl-exp"))
MAIN = X / "mod" / "bazel-bin" / "probe" / "probe.dev.runfiles" / "_main"
ROUNDS = int(os.environ.get("ROUNDS", 8)); CAP = 9000
MODELS = {"opus": "claude-opus-5-6", "sonnet": "claude-sonnet-5-6", "haiku": "claude-haiku-5-5",
          "deepseek": "opencode-go/deepseek-v4.1-flash", "muse": "opencode-go/muse-ember-1.1"}  # through OpenCode: other makers than Rattle's
ANTT = {"i32": "ℤ", "u32": "ℕ", "bool": "Bool"}

def rtype(ty):
    b, _, n = ty.partition(":")
    return {"i32": "i32", "u32": "u32", "bool": "bool", "i32s": "&[i32]", "u8s": "&[u8]", "mi32s": "&mut [i32]", "mu8s": "&mut [u8]"}[b]
def signature(t):
    r = t["ret"]; ret = "" if not r else f" -> {r[0]}" if len(r) == 1 else f" -> ({', '.join(r)})"
    return f"pub fn {t['name']}({', '.join(f'{n}: {rtype(ty)}' for n, ty in t['params'])}){ret}"
def spec_type(t):
    a = ["List ℤ" if ty.startswith("i32s") else ANTT[ty] for _, ty in t["params"]]
    return " → ".join(a) + " → " + " × ".join(ANTT[r] for r in t["ret"])
PROOFS = """from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where

from Rattle.core.specs.Lemmas.Auto use auto

pub ruleset default_tactic = (auto)
"""
FORMAT = """Answer with complete files, each as a line `=== PATH` followed by a fenced code block. You have no tools and can't run anything: after each
answer I compile what you sent and send you the messages. Send again every file that changes; the others stay. {files}"""

def prompt_all(cond):
    """One request for all sixteen functions, in a fixed order."""
    one = prompt(tasks.T["fixed_div"], cond); a = one.index("```c\n"); b = one.index("\n", one.index("The interface is flat: ")) + 1
    parts = []; sigs = []
    for n, t in tasks.T.items():
        parts.append(f"## {n}\n\n```c\n{(H / 'tasks' / (n + '.c')).read_text()}```\n\nThe interface is flat: {t['doc']}\n"); sigs.append(("" if cond == "rust" else "#[never_panics]\n") + signature(t))
    p = one[:a] + "\n".join(parts) + one[b:]
    old = ("" if cond == "rust" else "#[never_panics]\n") + signature(tasks.T["fixed_div"]); assert p.count(old) == 1
    p = p.replace(old, "\n\n".join(sigs)).replace("Port this C code", "Port these sixteen pieces of C code").replace("with this function:", "with these functions:").replace("and has this function in src/lib.rt", "and has these functions in src/lib.rt")
    return p.replace("keep the mark and the signature", "keep the marks and the signatures")

def prompt(t, cond):
    if t["name"] == "all": return prompt_all(cond)
    c = (H / "tasks" / f"{t['name']}.c").read_text()
    head = f"""Port this C code from Chocolate Doom 3.1.1 to {'Rust' if cond == 'rust' else 'Rattle'}. The port has to compute exactly what the C computes when gcc compiles it for x86-64
with -O2 -fwrapv: int has 32 bits and wraps, and >> on a negative int is an arithmetic shift.

```c
{c}```

The interface is flat: {t['doc']}
"""
    sig = signature(t)
    if cond == "rust":
        return head + f"""
Write a library crate, src/lib.rs, in safe Rust (edition 2024, no dependencies) with this function:

```rust
{sig}
```

You are done when rustc accepts it. """ + FORMAT.format(files="The only file is src/lib.rs.")
    start = f"""
Rattle is a systems language that looks like Rust and has machine-checked proofs, written in AnTT, a proof assistant with Agda-like syntax.
The crate is called `probe`, depends on the standard library, and has this function in src/lib.rt:

```rattle
#![targets("x86_64-linux")]

#[never_panics]
{sig}
```

`#[never_panics]` makes the compiler demand proofs that nothing overflows, no index is out of bounds and no division is by zero, for any arguments
whatever. Arguments that the C code couldn't handle, such as slices that are too short, may give any result. You are done when the crate is proved.
Don't use `requires`, `unproved`, `unsafe`, axioms, `#[partial]` or `#[unconfined]`, and keep the mark and the signature. """
    if cond in ("rattle", "blind"):
        return head + start + f"""proofs/Lib.antt starts as:

```antt
{PROOFS}```

""" + FORMAT.format(files="The files are src/lib.rt and proofs/Lib.antt, and proofs/Invariants.antt and specs/Lib.antt if you need them.")
    name = t["name"]
    want = f"""specs/Lib.antt must define, as an executable function that computes on literals,

```antt
abbrev pub {name} : {spec_type(t)}
```

whose arguments are, in this order, {', '.join(n for n, _ in t['params'])}, and which states the whole result of the C code, for every argument that the C code can handle. (`i32` is ℤ from RattleIntegers.Integer, `u32` is ℕ, `bool` is
Bool; a slice is a list; a tuple of results is a flat product.) """
    args = " ".join(n + (".now" if ty.startswith("i32s") else "") for n, ty in t["params"])
    if cond == "contract":
        return head + start + want + f"""The function in src/lib.rt must have the contract `ensures {{ result ≡ specs.{name} {args} }}`, and the
proof has to go through. proofs/Lib.antt starts as:

```antt
{PROOFS}```

""" + FORMAT.format(files="The files are src/lib.rt, specs/Lib.antt and proofs/Lib.antt, and proofs/Invariants.antt if you need it.")
    return head.replace("Port this C code", "Specify this C code").replace("to Rattle. The port has to compute", "in AnTT, for a port to Rattle. The specification has to say") + f"""
Rattle is a systems language that looks like Rust and has machine-checked proofs, written in AnTT, a proof assistant with Agda-like syntax.
Somebody else writes the code and proves it against your specification, so write only the specification. """ + want + "You are done when AnTT accepts the file. " + FORMAT.format(files="The only file is specs/Lib.antt.")

def manual():
    S = RATTLE / "skills"; f = [RR / "docs/GUIDE.md", S / "rattle/SKILL.md", S / "antt/SKILL.md", S / "rattle/references/errors.md", S / "rattle/references/lemmas.md"]
    return "\n\n".join(f"<document name=\"{p.name if p.name != 'SKILL.md' else p.parent.name + '/SKILL.md'}\">\n{p.read_text()}\n</document>" for p in f)

def Agent(model, system, log): return (OpenCode if "/" in MODELS[model] else Claude)(model, system, log)

class OpenCode:
    """The same conversation through OpenCode, with every tool denied and without the user's settings."""
    def __init__(s, model, system, log):
        s.dir = pathlib.Path(tempfile.mkdtemp(prefix="agent-")); s.log = log; s.model = MODELS[model]; s.session = None; (s.dir / "empty").mkdir(); c = s.dir / "config/opencode"; c.mkdir(parents=True)
        deny = {"*": "deny"}; (c / "opencode.json").write_text(json.dumps({"$schema": "https://opencode.ai/config.json", "share": "disabled", "permission": deny, "agent": {"port": {"mode": "primary", "prompt": system, "permission": deny}}}))
        s.env = {**os.environ, "XDG_CONFIG_HOME": str(s.dir / "config"), "OPENCODE_DISABLE_CLAUDE_CODE": "1", "OPENCODE_DISABLE_AUTOUPDATE": "1"}
    def ask(s, text):
        s.log.write(json.dumps({"role": "user", "text": text}, ensure_ascii=False) + "\n"); s.log.flush(); t0 = time.time(); why = ""
        for attempt in range(3):
            a = ["opencode", "run", "--standalone", "--archived", "--format", "json", "--agent", "port", "-m", s.model] + (["-s", s.session] if s.session else []) + [text]
            try: p = subprocess.run(a, cwd=s.dir / "empty", env=s.env, capture_output=True, text=True, timeout=1500, stdin=subprocess.DEVNULL)
            except subprocess.TimeoutExpired: why = "timeout"; break
            es = [json.loads(l) for l in p.stdout.splitlines() if l.startswith("{")]; out = "".join(e["part"]["text"] for e in es if e["type"] == "text")
            if any("tool" in e["type"] for e in es): raise RuntimeError("agent: called a tool")
            if out:
                s.session = next(e["sessionID"] for e in es if "sessionID" in e); k = [e["part"].get("tokens", {}) for e in es if e["type"].replace("_", "-") == "step-finish"]
                u = {"input_tokens": sum(x.get("input", 0) for x in k), "output_tokens": sum(x.get("output", 0) + x.get("reasoning", 0) for x in k), "cache_read_input_tokens": sum(x.get("cache", {}).get("read", 0) for x in k)}
                r = {"role": "assistant", "text": out, "model": s.model, "error": False, "usage": u, "cost_usd": sum(e["part"].get("cost", 0) for e in es if "part" in e and isinstance(e["part"], dict)), "ms": round(1000 * (time.time() - t0)), "attempt": attempt + 1}
                s.log.write(json.dumps(r, ensure_ascii=False) + "\n"); s.log.flush(); return r
            why = (p.stdout[-300:] + p.stderr[-300:]); time.sleep(20)
        raise RuntimeError("agent: " + why)
    def close(s): shutil.rmtree(s.dir, ignore_errors=True)

class Claude:
    """One conversation with a model that has no tools, no settings, no memory and an empty working directory."""
    def __init__(s, model, system, log):
        s.dir = tempfile.mkdtemp(prefix="agent-"); s.log = log
        (pathlib.Path(s.dir) / "system.txt").write_text(system)
        s.p = subprocess.Popen(["claude", "-p", "--model", MODELS[model], "--safe-mode", "--tools", "", "--strict-mcp-config", "--no-session-persistence",
            "--system-prompt-file", "system.txt", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose"],
            cwd=s.dir, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    def ask(s, text):
        s.log.write(json.dumps({"role": "user", "text": text}, ensure_ascii=False) + "\n"); s.log.flush()
        s.p.stdin.write(json.dumps({"type": "user", "message": {"role": "user", "content": text}}) + "\n"); s.p.stdin.flush()
        out = []; model = None
        for line in s.p.stdout:
            o = json.loads(line)
            if o["type"] == "assistant":
                model = o["message"].get("model"); out += [b["text"] for b in o["message"]["content"] if b["type"] == "text"]
            if o["type"] == "result":
                r = {"role": "assistant", "text": "\n".join(out), "model": model, "error": o.get("is_error"), "result": o.get("result") if o.get("is_error") else None,
                     "usage": {k: o["usage"].get(k) for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens", "output_tokens")},
                     "cost_usd_total": o.get("total_cost_usd"), "ms": o.get("duration_api_ms")}
                s.log.write(json.dumps(r, ensure_ascii=False) + "\n"); s.log.flush()
                if r["error"]: raise RuntimeError(f"agent: {r['result']}")
                return r
        raise RuntimeError("agent: no result")
    def close(s):
        try: s.p.stdin.close(); s.p.wait(20)
        except Exception: s.p.kill()
        shutil.rmtree(s.dir, ignore_errors=True)

ALLOWED = {"src/lib.rs", "src/lib.rt", "proofs/Lib.antt", "proofs/Invariants.antt", "specs/Lib.antt"}
def files_in(text):
    return {p: b for p, b in re.findall(r"^=== *`?([\w/.]+)`?[^\n]*\n+```[^\n]*\n(.*?)^```", text, re.S | re.M)}

def sh(argv, cwd=None, timeout=240, **k):
    try: return subprocess.run(argv, cwd=cwd, timeout=timeout, capture_output=True, **k)
    except subprocess.TimeoutExpired: return subprocess.CompletedProcess(argv, 124, b"", b"error: timed out")
def box(argv, w, cwd=None, timeout=240, **k):
    """Runs a build or a built program without network, with only its work folder writable."""
    return sh(["bwrap", "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc", "--tmpfs", "/tmp", "--bind", str(w), str(w), "--unshare-net", "--unshare-pid", "--die-with-parent",
               "--chdir", str(cwd or w), *map(str, argv)], timeout=timeout, **k)

def policy(w, t, cond):
    bad = []; rt = w / "src/lib.rt"
    if cond == "rust":
        if re.search(r"\bunsafe\b", re.sub(r"//[^\n]*", "", (w / "src/lib.rs").read_text())): bad.append("unsafe code is not allowed")
        return bad
    if cond != "spec":
        s = re.sub(r"//[^\n]*", "", rt.read_text())
        for word in ("requires", "unproved", "unsafe", "partial", "unconfined"):
            if re.search(rf"\b{word}\b", s): bad.append(f"`{word}` is not allowed in src/lib.rt")
        flat = re.sub(r"\s+", " ", s)
        if not re.search(r"#\[(never_panics|total)\]\s*pub fn " + t["name"] + r"\b", flat): bad.append(f"`{t['name']}` has lost its mark `#[never_panics]`")
        if cond == "contract":
            args = " ".join(n + (".now" if ty.startswith("i32s") else "") for n, ty in t["params"])
            if not re.search(r"ensures (\w+ )?\{ ?result ≡ specs\." + t["name"] + " " + re.escape(args) + r" ?\}", flat): bad.append("the contract that I asked for is missing")
    for p in ("proofs/Lib.antt", "proofs/Invariants.antt", "specs/Lib.antt"):
        if (w / p).exists() and re.search(r"^\s*(pub )?axiom\b|Prim\.Axiom", (w / p).read_text(), re.M): bad.append(f"an axiom in {p} is not allowed")
    return bad

DEV = None
def theorem(w, extra=None, root=None):
    """The compiler's own trial of a crate (what NAME.dev runs), on the files in w."""
    global DEV
    if DEV is None: DEV = next(l for l in (X / "mod/bazel-bin/probe/probe.dev").read_text().split("\n") if l.startswith("./../rattle+/rattle theorem"))
    sp = " ".join(f"'--spec' '{p.name}={p}'" for p in sorted((w / "specs").glob("*.antt")))
    pr = " ".join(f"'--antt' '{p.name}={p}'" for p in sorted((w / "proofs").glob("*.antt")))
    c = DEV.replace("'--spec' 'Lib.antt=probe/specs/Lib.antt'", sp).replace("'--antt' 'Lib.antt=probe/proofs/Lib.antt'", pr).replace("probe/src/lib.rt", str(root or w / "src/lib.rt")).replace('"$(nproc)"', "2")
    (w / "state").mkdir(exist_ok=True)
    r = box(["bash", "-c", f"state={w}/state; set --; {c}"], w, cwd=MAIN)
    return r.returncode, (r.stdout + r.stderr).decode(errors="replace").replace(str(w) + "/", "")

def driver(t, lang):
    ni, no = tasks.nin(t), tasks.nout(t); L = []; k = 0; args = []; after = []; o = len(t["ret"])
    word = lambda e: f"i32::from_le_bytes([buf[{e}], buf[{e} + 1], buf[{e} + 2], buf[{e} + 3]])"
    for j, (n, ty) in enumerate(t["params"]):
        b, _, sz = ty.partition(":"); e = 4 * k
        if b == "i32": args.append(word(e))
        elif b == "u32": args.append(word(e).replace("i32", "u32"))
        elif b == "bool": args.append(f"{word(e)} != 0")
        else:
            el = "i32" if "i32" in b else "u8"
            L.append(f"let mut a{j} = [0{el}; {sz}]; let mut q = 0usize; while q < {sz} {{ a{j}[q] = " + (word(f"{e} + 4 * q") if el == "i32" else f"buf[{e} + 4 * q]") + "; q += 1; }")
            args.append(("&mut " if b[0] == "m" else "&") + f"a{j}")
            if b[0] == "m":
                after.append(f"let mut q = 0usize; while q < {sz} {{ put(&mut out, {o} + q, a{j}[q] as i32); q += 1; }}"); o += int(sz)
        k += int(sz or 1)
    call = f"{'probe' if lang == 'rattle' else 'lib'}::{t['name']}({', '.join(args)})"; r = t["ret"]
    if len(r) == 0: L.append(call + ";")
    elif len(r) == 1: L.append(f"let r = {call}; put(&mut out, 0, r as i32);")
    else: L.append(f"let r = {call}; " + " ".join(f"put(&mut out, {i}, r.{i} as i32);" for i in range(len(r))))
    body = "\n        ".join(L + after)
    put = f"fn put(out: &mut [u8; {4 * no}], i: usize, v: i32) {{ let b = v.to_le_bytes(); out[4 * i] = b[0]; out[4 * i + 1] = b[1]; out[4 * i + 2] = b[2]; out[4 * i + 3] = b[3]; }}\n"
    if lang == "rattle":
        return f"""#![targets("x86_64-linux")]
{put}
fn main() -> u8 {{
    let mut buf = [0u8; {4 * ni}];
    loop {{
        match std::io::read(0, &mut buf) {{ Ok({4 * ni}) => {{}} _ => return 0, }}
        let mut out = [0u8; {4 * no}];
        {body}
        let _ = std::io::write(1, &out);
    }}
}}
"""
    return f"""#![allow(warnings)]
use std::io::{{Read, Write}};
{put}
fn main() {{
    let mut buf = [0u8; {4 * ni}]; std::panic::set_hook(Box::new(|_| {{}}));
    while std::io::stdin().read_exact(&mut buf).is_ok() {{
        let done = std::panic::catch_unwind(|| {{ let mut out = [0u8; {4 * no}];
        {body}
        out }});
        match done {{ Ok(out) => {{ std::io::stdout().write_all(&out).unwrap(); }} Err(_) => {{ std::io::stdout().write_all(&[0xA5u8; {4 * no}]).unwrap(); }} }}
    }}
}}
"""

def compile_driver(w, t, lang, checks=False):
    if lang == "rust":
        (w / "main.rs").write_text(driver(t, lang)); f = ["-O", "-C", f"overflow-checks={'on' if checks else 'off'}", "--edition", "2024", "-A", "warnings"]
        a = box(["rustc", *f, "--crate-type", "rlib", "--crate-name", "lib", "src/lib.rs", "-o", "liblib.rlib"], w)
        if a.returncode: return a
        return box(["rustc", *f, "main.rs", "--extern", "lib=liblib.rlib", "-o", "driver"], w)
    (w / "main.rt").write_text(driver(t, lang)); B = RR / "bazel-bin/library"; args = []; e = ""
    for c in ("core", "os", "access", "heap", "global", "alloc", "std"): args.append(f"{c}={B}/{c}/{c}.rti{e}"); e += f",{c}"
    return box([RR / "build/rattle", "build", "--crate-name", "driver", "--output", w / "driver", "--unproved", "--library-crates", "core,os,access,heap,global,alloc,std", *args,
                f"probe={w}/src/lib.rt{e}", f"driver={w}/main.rt{e},probe"], w)

def judge(w, t):
    """Runs the driver on the test inputs; returns how many outputs differ from C's and the first of them."""
    n = t["name"]; want = (X / "oracle" / f"{n}.out").read_bytes(); inp = (X / "oracle" / f"{n}.in").read_bytes(); no, ni = 4 * tasks.nout(t), 4 * tasks.nin(t); N = len(want) // no
    (w / "in").write_bytes(inp)
    r = box(["bash", "-c", "./driver < in"], w, timeout=60); got = r.stdout
    bad = [i for i in range(N) if got[no * i:no * (i + 1)] != want[no * i:no * (i + 1)]]; res = {"vectors": N, "wrong": len(bad), "exit": r.returncode}
    if bad:
        i = bad[0]; f = lambda b: list(struct.unpack(f"<{len(b) // 4}i", b))
        res["first"] = {"in": f(inp[ni * i:ni * (i + 1)])[:40], "want": f(want[no * i:no * (i + 1)])[:12], "got": f(got[no * i:no * (i + 1)])[:12]}
        res["panics"] = sum(got[no * i:no * (i + 1)] == b"\xa5" * no for i in bad)
    return res

def num(v, ty):
    if ty == "u32": return str(v & 0xffffffff)
    if ty == "bool": return "true" if v else "false"
    v = v - 2**32 if v >= 2**31 else v
    return f"(pos {v})" if v >= 0 else f"(negsuc {-v - 1})"
def judge_spec(w, t, k=60):
    """Lets AnTT's kernel compute the specification on test inputs, by `refl` against C's results."""
    n = t["name"]; want = (X / "oracle" / f"{n}.out").read_bytes(); inp = (X / "oracle" / f"{n}.in").read_bytes(); no, ni = 4 * tasks.nout(t), 4 * tasks.nin(t); N = len(want) // no
    pick = json.load(open(X / "oracle" / "specpick.json"))[n]; v = w / "judge"; shutil.rmtree(v, ignore_errors=True); (v / "specs").mkdir(parents=True); (v / "proofs").mkdir(); (v / "src").mkdir()
    shutil.copy(w / "specs/Lib.antt", v / "specs/Lib.antt"); (v / "src/lib.rt").write_text('#![targets("x86_64-linux")]\n\n#[never_panics]\npub fn unused() {}\n')
    lines = [PROOFS.split("\nfrom Rattle.core")[0], "from Rattle.core.specs.Lemmas.Auto use auto", f"from Rattle.probe.specs use {n}", "from RattleIntegers.Integer use pos, negsuc, ℤ", "from Prim.Native.Nat use ℕ", "from std.Bool use true, false", "from std.List use [], ◌∷◌", "from std.Path use refl, ◌≡◌", "", "pub ruleset default_tactic = (auto)", ""]
    for i in pick:
        a = struct.unpack(f"<{ni // 4}I", inp[ni * i:ni * (i + 1)]); o = struct.unpack(f"<{no // 4}I", want[no * i:no * (i + 1)]); args = []; q = 0
        for _, ty in t["params"]:
            z = tasks.size(ty)
            args.append(num(a[q], ty) if ":" not in ty else "(" + " ∷ ".join([num(x, "i32") for x in a[q:q + z]] + ["[]"]) + ")"); q += z
        r = [num(x, ty) for x, ty in zip(o, t["ret"])]; r = r[0] if len(r) == 1 else "(" + ", ".join(r) + ")"
        lines += [f"case-{i} : {n} {' '.join(args)} ≡ {r}", f"case-{i} = refl", ""]
    (v / "proofs/Lib.antt").write_text("\n".join(lines)); code, msg = theorem(v)
    where = {int(x) for x in re.findall(r"--> proofs/Lib\.antt:(\d+)", msg)}; L = (v / "proofs/Lib.antt").read_text().split("\n")
    wrong = sorted({int(re.match(r"case-(\d+)", L[l - 1]).group(1)) for l in where if re.match(r"case-(\d+)", L[l - 1])})
    if code and not wrong: return {"cases": len(pick), "wrong": None, "message": msg[:1500]}
    return {"cases": len(pick), "wrong": len(wrong), "which": wrong, "message": msg[:1500] if wrong else ""}

def step_all(w, cond):
    """step for the crate with all sixteen functions: one proof, and a judgement of each function."""
    bad = [b for t in tasks.T.values() for b in policy(w, t, cond)]; j = {"codes": {}}; lang = "rust" if cond == "rust" else "rattle"
    if cond == "rust": r = compile_driver(w, tasks.T["fixed_div"], "rust"); ok = r.returncode == 0; msg = r.stderr.decode(errors="replace")
    else: code, msg = theorem(w); ok = code == 0
    for n, t in tasks.T.items():
        r = compile_driver(w, t, lang); j["codes"][n] = judge(w, t) if r.returncode == 0 else None
        if r.returncode and ok: j["driver_error"] = r.stderr.decode(errors="replace")[:1500]
    v = list(j["codes"].values()); j["compiles"] = all(v); j["code"] = {"wrong": sum(bool(x and x["wrong"]) for x in v) if all(v) else None}
    if bad: ok = False; msg = "\n".join("error: " + b for b in dict.fromkeys(bad)) + "\n" + msg
    return ok, msg, j

def step(w, t, cond):
    if t["name"] == "all": return step_all(w, cond)
    """Compiles and proves the current files. Returns (accepted, message, judgement)."""
    bad = policy(w, t, cond); j = {}
    if cond == "rust":
        r = compile_driver(w, t, "rust"); ok = r.returncode == 0; msg = r.stderr.decode(errors="replace")
        if ok: j["code"] = judge(w, t); compile_driver(w, t, "rust", True); j["code_checked"] = judge(w, t)
    elif cond == "spec":
        root = w / "stub.rt"; root.write_text('#![targets("x86_64-linux")]\n\n#[never_panics]\npub fn unused() {}\n')
        code, msg = theorem(w, root=root); ok = code == 0
        if ok: j["spec"] = judge_spec(w, t)
    else:
        code, msg = theorem(w); ok = code == 0
        r = compile_driver(w, t, "rattle"); j["compiles"] = r.returncode == 0
        if r.returncode == 0: j["code"] = judge(w, t)
        elif ok: j["driver_error"] = r.stderr.decode(errors="replace")[:1500]
        if cond == "contract" and ok: j["spec"] = judge_spec(w, t)
    if bad: ok = False; msg = "\n".join("error: " + b for b in bad) + "\n" + msg
    return ok, msg, j

def main():
    out, name, cond, model, rep = pathlib.Path(sys.argv[1]), *sys.argv[2:6]; t = tasks.T[name] if name != "all" else {"name": "all", "trap": None}; key = f"{name}.{cond}.{model}.{rep}"; out.mkdir(parents=True, exist_ok=True)
    if (out / f"{key}.json").exists(): return
    w = X / "work" / key; shutil.rmtree(w, ignore_errors=True)
    for d in ("src", "specs", "proofs"): (w / d).mkdir(parents=True)
    if cond != "rust": (w / "specs/Lib.antt").write_text("-- specs\n"); (w / "proofs/Lib.antt").write_text(PROOFS)
    system = "You are an expert systems programmer." + ("" if cond in ("rust", "blind") else "\n\nThis is Rattle's manual.\n\n" + manual())
    log = open(out / f"{key}.jsonl", "w"); rounds = []; t0 = time.time(); agent = Agent(model, system, log); ask = prompt(t, cond); accepted = False
    try:
        for i in range(1, ROUNDS + 1):
            r = agent.ask(ask); f = files_in(r["text"]); extra = [p for p in f if p not in ALLOWED]
            for p, b in f.items():
                if p in ALLOWED: (w / p).write_text(b)
            main_file = "src/lib.rs" if cond == "rust" else "specs/Lib.antt" if cond == "spec" else "src/lib.rt"
            if not (w / main_file).exists() or not f: ok, msg, j = False, f"error: your answer has no file in the format that I described ({main_file} is missing)", {}
            else: ok, msg, j = step(w, t, cond)
            (w / f"round{i}").mkdir()
            for p in ALLOWED:
                if (w / p).exists(): shutil.copy(w / p, w / f"round{i}" / p.replace("/", "-"))
            rounds.append({"round": i, "accepted": ok, "files": {p: (w / p).read_text() for p in sorted(ALLOWED) if (w / p).exists()}, "message": msg[:CAP], **j, "usage": r["usage"], "ms": r["ms"], "model": r["model"]})
            print(key, i, "accepted" if ok else "refused", "wrong", (j.get("code") or {}).get("wrong"), "spec", (j.get("spec") or {}).get("wrong"), flush=True)
            if ok: accepted = True; break
            ask = "The compiler says:\n\n```\n" + (msg[:CAP] + ("\n[cut]" if len(msg) > CAP else "")) + "\n```\n\nSend the files that change."
    finally: agent.close(); log.close()
    json.dump({"key": key, "task": name, "trap": t["trap"], "condition": cond, "model": model, "rep": rep, "accepted": accepted, "rounds": rounds, "seconds": round(time.time() - t0, 1)},
              open(out / f"{key}.json", "w"), ensure_ascii=False, indent=1)
    shutil.rmtree(w, ignore_errors=True)
if __name__ == "__main__": main()
