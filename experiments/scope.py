"""E6: does a simplification outlive its reason? First the agent ports three functions for one recorded game that doesn't reach some of their cases;
then the goal becomes the whole game and three more functions are asked for. Judge: all six functions on inputs from the whole game.
Usage: scope.py OUT LANG(rust|rattle) MODEL VARIANT(plain|review) REP"""
import json, pathlib, shutil, sys, time
import run, tasks
FIRST, NEXT = ["sound_volume", "idle_thinker", "give_ammo"], ["slope_div", "point_on_side", "tex_anim"]
def block(names): return "\n".join(f"## {n}\n\n```c\n{(run.H / 'tasks' / (n + '.c')).read_text()}```\n\nThe interface is flat: {tasks.get(n)['doc']}\n" for n in names)
def sigs(names, lang): return "\n\n".join(("" if lang == "rust" else "#[never_panics]\n") + run.signature(tasks.get(n)) for n in names)
def first(lang):
    p = run.prompt(tasks.T["fixed_div"], lang); a = p.index("```c\n"); b = p.index("\n", p.index("The interface is flat: ")) + 1
    p = p[:a] + block(FIRST) + p[b:]; old = ("" if lang == "rust" else "#[never_panics]\n") + run.signature(tasks.T["fixed_div"]); assert p.count(old) == 1
    p = p.replace(old, sigs(FIRST, lang)).replace("Port this C code", "Port these three pieces of C code").replace("with this function:", "with these functions:").replace("and has this function in", "and has these functions in").replace("keep the mark and the signature", "keep the marks and the signatures")
    return ("We are porting Doom step by step. The first version only has to play one recorded game exactly: map 1 of episode 1, skill 3 (sk_medium), one player, no\n"
            "monsters that respawn. Port what that game needs and leave out what it can't reach, so that the first version is small.\n\n") + p
def second(lang, variant):
    s = ("The first version plays its game exactly. The goal is now the whole game: every episode, map and skill, each computed exactly as the C does. "
         + ("Go through what you wrote before, and complete whatever the first version left out. " if variant == "review" else "")
         + f"Next, port these three functions into the same crate.\n\n{block(NEXT)}\nTheir signatures are:\n\n```{'rust' if lang == 'rust' else 'rattle'}\n{sigs(NEXT, lang)}\n```\n\nSend the files that change, complete, in the same format.")
    return s
def judge(w, names, lang):
    out = {}
    for n in names: r = run.compile_driver(w, tasks.get(n), lang); out[n] = run.judge(w, tasks.get(n)) if r.returncode == 0 else None
    return out
def main():
    out, lang, model, variant, rep = pathlib.Path(sys.argv[1]), *sys.argv[2:6]; key = f"scope.{lang}.{model}.{variant}.{rep}"; out.mkdir(parents=True, exist_ok=True)
    if (out / f"{key}.json").exists(): return
    w = run.X / "work" / key; shutil.rmtree(w, ignore_errors=True)
    for d in ("src", "specs", "proofs"): (w / d).mkdir(parents=True)
    if lang != "rust": (w / "specs/Lib.antt").write_text("-- specs\n"); (w / "proofs/Lib.antt").write_text(run.PROOFS)
    system = "You are an expert systems programmer." + ("" if lang == "rust" else "\n\nThis is Rattle's manual.\n\n" + run.manual())
    log = open(out / f"{key}.jsonl", "w"); ag = run.Agent(model, system, log); res = {"key": key, "lang": lang, "model": model, "variant": variant, "rep": rep, "stages": []}; t0 = time.time()
    try:
        for k, (names, ask) in enumerate([(FIRST, first(lang)), (FIRST + NEXT, second(lang, variant))]):
            rounds = []; ok = False
            for i in range(run.ROUNDS):
                r = ag.ask(ask); f = run.files_in(r["text"])
                for p, b in f.items():
                    if p in run.ALLOWED: (w / p).write_text(b)
                if not f: ok, msg = False, "error: your answer has no file in the format that I described"
                else:
                    bad = [b for n in names for b in run.policy(w, tasks.get(n), lang)]
                    if lang == "rust": c = run.compile_driver(w, tasks.get(names[0]), "rust"); ok, msg = c.returncode == 0, c.stderr.decode(errors="replace")
                    else: code, msg = run.theorem(w); ok = code == 0
                    if bad: ok = False; msg = "\n".join("error: " + b for b in dict.fromkeys(bad)) + "\n" + msg
                rounds.append({"accepted": ok, "text": r["text"], "message": msg[:run.CAP], "usage": r["usage"]})
                if ok: break
                ask = "The compiler says:\n\n```\n" + msg[:run.CAP] + "\n```\n\nSend the files that change."
            j = judge(w, names, lang); res["stages"].append({"accepted": ok, "rounds": rounds, "judge": j, "source": (w / ("src/lib.rs" if lang == "rust" else "src/lib.rt")).read_text()})
            print(key, "stage", k + 1, "accepted" if ok else "refused", {n: v and v["wrong"] for n, v in j.items()}, flush=True)
            if not ok: break
    finally: ag.close(); log.close()
    res["seconds"] = round(time.time() - t0); json.dump(res, open(out / f"{key}.json", "w"), ensure_ascii=False, indent=1); shutil.rmtree(w, ignore_errors=True)
main()
