"""The compiler's messages during the port, in order: counts from the session transcripts (which are private; only the counts are published).
A run is a shell command of the agent that calls Rattle's compiler or prover on this repository. A message is a proof goal if the prover asks for a
proof, and a language error if the text isn't valid Rattle or AnTT. Outputs that the agent had cut (grep, head) hide some messages, so these are lower bounds.
Usage: learning.py TRANSCRIPTS_DIR > results/learning.json"""
import glob, json, re, sys
calls, res, seen = {}, {}, set()
for f in glob.glob(sys.argv[1] + "/*.jsonl"):
    for l in open(f):
        try: o = json.loads(l)
        except ValueError: continue
        if not o.get("uuid") or o["uuid"] in seen: continue
        seen.add(o["uuid"]); c = (o.get("message") or {}).get("content")
        for b in c if isinstance(c, list) else []:
            if b.get("type") == "tool_use": calls.setdefault(b["id"], (o["timestamp"], b["name"], b["input"]))
            if b.get("type") == "tool_result":
                t = b.get("content"); res.setdefault(b["tool_use_id"], t if isinstance(t, str) else " ".join(x.get("text", "") for x in t or [] if isinstance(x, dict)))
GOAL = re.compile(r"goals that|does not follow|missing field|change the statement|computed as far|did not look into|wants \d+ instances|not yet determined|no occurrence|list the missing equation")
SKIP = re.compile(r"could not compile|aborting|spawn|unknown option|codegen interf|paquete|clang|linker")
runs, texts = [], {}
for i, (ts, n, inp) in sorted(calls.items(), key=lambda x: x[1][0]):
    c = inp.get("command", "") if n == "Bash" else ""
    if ts > "2026-12-22T20:00" or not re.search(r"rattloom|rl-", c): continue
    e = [x for x in re.findall(r"^ *error: ?([^\n]+)", res.get(i, ""), re.M) if not SKIP.search(x)]
    if not (e or re.search(r"\.dev\b|bazel (build|run|test) .*//|appbuild|app\.sh|demo_diff|tools/vectors/\w+\.sh|goals\.py", c)): continue
    lang = [x for x in e if not GOAL.search(x)]
    for x in lang: texts[re.sub(r"`[^`]*`", "`…`", x)[:110]] = texts.get(re.sub(r"`[^`]*`", "`…`", x)[:110], 0) + 1
    runs.append((ts, bool(lang), len(e) > len(lang)))
k = 4; q = [runs[len(runs) * j // k:len(runs) * (j + 1) // k] for j in range(k)]
json.dump({"runs": len(runs), "language": sum(r[1] for r in runs), "goals": sum(r[2] for r in runs), "from": runs[0][0], "to": runs[-1][0],
           "quarters": [{"runs": len(x), "language": sum(r[1] for r in x), "goals": sum(r[2] for r in x), "from": x[0][0][5:16]} for x in q],
           "language_messages": dict(sorted(texts.items(), key=lambda x: -x[1]))}, sys.stdout, ensure_ascii=False, indent=1)
