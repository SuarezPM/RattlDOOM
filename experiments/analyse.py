"""Reads the runs and writes results/summary.json and the tables of the paper. Usage: analyse.py LABDIR (with main/, scope/, mutfun.json) MUTDIR"""
import collections, glob, json, math, pathlib, re, statistics as st, sys
X, MU = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]); R = pathlib.Path(__file__).parent / "results"
def wilson(k, n, z=1.96):
    if not n: return [0, 0]
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)); return [round(100 * (c - h) / d, 1), round(100 * (c + h) / d, 1)]
def mcnemar(b, c): n = b + c; return 1.0 if not n else min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)
runs = [json.load(open(f)) for f in sorted(glob.glob(str(X / "main/*.json")) + glob.glob(str(X / "other/*.json")))]; MODELS = ("opus", "sonnet", "haiku", "deepseek", "muse"); recoded = 0
for o in runs:  # our first filter took the attribute forbid(unsafe_code) for unsafe code: such an answer was right at once
    r = o["rounds"][0]
    if o["condition"] == "rust" and r["message"].startswith("error: unsafe code is not allowed") and not re.search(r"\bunsafe\b", re.sub(r"//[^\n]*", "", r["files"]["src/lib.rs"])) and (r.get("code") or r.get("codes")):
        o["rounds"] = [r]; o["accepted"] = r["accepted"] = True; recoded += 1
def wrong(o):  # wrong functions in the last round
    r = o["rounds"][-1]
    if o["task"] == "all": return sum(bool(v and v["wrong"]) for v in r.get("codes", {}).values())
    return int(bool((r.get("code") or {}).get("wrong")))
S = {"recoded_rust_runs": recoded, "runs": len(runs), "models": sorted({r["model"] for o in runs for r in o["rounds"]})}
def cell(v):
    a = [o for o in v if o["accepted"]]; tok = [sum(r["usage"]["output_tokens"] for r in o["rounds"]) for o in v]
    return {"runs": len(v), "accepted": len(a), "first": sum(o["accepted"] and len(o["rounds"]) == 1 for o in v), "rounds": round(st.mean(len(o["rounds"]) for o in v), 2), "tokens": int(st.median(tok)), "wrong_accepted": sum(bool(wrong(o)) for o in a)}
S["single"] = {f"{c}.{m}": cell([o for o in runs if o["task"] != "all" and o["condition"] == c and o["model"] == m]) for c in ("rust", "rattle", "blind", "contract") for m in MODELS if any(o["task"] != "all" and o["condition"] == c and o["model"] == m for o in runs)}
S["all"] = {f"{c}.{m}": cell([o for o in runs if o["task"] == "all" and o["condition"] == c and o["model"] == m]) for c in ("rust", "rattle", "blind") for m in MODELS}
S["pool"] = {}
for c in ("rust", "rattle", "blind", "contract"):
    a = [(o["task"], o) for o in runs if o["condition"] == c and o["accepted"]]; n = sum(16 if t == "all" else 1 for t, _ in a); k = sum(wrong(o) for _, o in a); S["pool"][c] = {"functions_accepted": n, "wrong": k, "ci": wilson(k, n)}
S["wrong_list"] = [{"key": o["key"], "functions": {n: v["wrong"] for n, v in o["rounds"][-1]["codes"].items() if v and v["wrong"]} if o["task"] == "all" else {o["task"]: o["rounds"][-1]["code"]["wrong"]}, "rounds": len(o["rounds"])} for o in runs if o["accepted"] and wrong(o)]
key = {(o["task"], o["model"], o["rep"], o["condition"]): o for o in runs}
S["paired"] = {}
for a, b in (("rust", "rattle"), ("rattle", "blind"), ("rattle", "contract")):
    for what, f in (("accepted at once", lambda o: o["accepted"] and len(o["rounds"]) == 1), ("accepted", lambda o: o["accepted"]), ("right", lambda o: o["accepted"] and not wrong(o))):
        p = [(f(key[t, m, r, a]), f(key[t, m, r, b])) for (t, m, r, c) in key if c == a and (t, m, r, b) in key]; x, y = sum(u and not v for u, v in p), sum(v and not u for u, v in p)
        S["paired"][f"{a} vs {b}: {what}"] = {"pairs": len(p), "only_first": x, "only_second": y, "p": round(mcnemar(x, y), 4)}
    q = [(sum(r["usage"]["output_tokens"] for r in key[t, m, r_, b]["rounds"]) / sum(r["usage"]["output_tokens"] for r in key[t, m, r_, a]["rounds"])) for (t, m, r_, c) in key if c == a and (t, m, r_, b) in key]
    S["paired"][f"{a} vs {b}: token ratio, median"] = round(st.median(q), 2)
# E3: what closing the proof does to the behaviour
tr = collections.Counter(); ex = []
for o in runs:
    if o["condition"] not in ("rattle", "blind", "contract"): continue
    js = [{n: v["wrong"] for n, v in r["codes"].items() if v} if "codes" in r else {o["task"]: r["code"]["wrong"]} for r in o["rounds"] if r.get("codes") or r.get("code")]
    for u, v in zip(js, js[1:]):
        for n in u:
            if n in v:
                s = ("wrong" if u[n] else "right") + "->" + ("wrong" if v[n] else "right"); tr[s] += 1
                if u[n] and not v[n] or v[n] and not u[n]: ex.append([o["key"], n, u[n], v[n]])
S["proof_rounds"] = {"transitions": dict(tr), "changes": ex}
# E4
sp = lambda c: [o for o in runs if o["condition"] == c and o["accepted"]]
S["specs"] = {c: {"runs": sum(o["condition"] == c for o in runs), "accepted": len(sp(c)), "judged": sum(o["rounds"][-1]["spec"]["wrong"] is not None for o in sp(c)), "wrong": [[o["key"], o["rounds"][-1]["spec"]["wrong"], o["rounds"][-1]["spec"]["cases"]] for o in sp(c) if o["rounds"][-1]["spec"]["wrong"]], "unjudged": [o["key"] for o in sp(c) if o["rounds"][-1]["spec"]["wrong"] is None]} for c in ("contract", "spec")}
# messages of the first refusal, by kind
G = re.compile(r"goals that|does not follow|missing field"); fm = collections.defaultdict(collections.Counter)
for o in runs:
    r = o["rounds"][0]
    if o["condition"] != "rust" and not r["accepted"]: m = next(iter(re.findall(r"error: ?([^\n]+)", r["message"])), "?"); fm[o["condition"]]["goal" if G.search(m) else "language"] += 1
S["first_refusal"] = {k: dict(v) for k, v in fm.items()}
sc = [json.load(open(f)) for f in sorted(glob.glob(str(X / "scope/*.json")))]; F = ("sound_volume", "idle_thinker", "give_ammo")
S["scope"] = {"runs": len(sc), "accepted": sum(len(o["stages"]) == 2 and o["stages"][1]["accepted"] for o in sc), "simplified_functions_first": sum(bool(o["stages"][0]["judge"][n] and o["stages"][0]["judge"][n]["wrong"]) for o in sc for n in F), "functions_first": 3 * len(sc),
              "stale_at_end": sum(bool(o["stages"][1]["judge"][n]["wrong"]) for o in sc if len(o["stages"]) == 2 for n in F), "runs_simplified": sum(any(o["stages"][0]["judge"][n]["wrong"] for n in F) for o in sc), "plain": sum(o["variant"] == "plain" for o in sc), "other_wrong": [[o["key"], n, v["wrong"]] for o in sc if len(o["stages"]) == 2 for n, v in o["stages"][1]["judge"].items() if v and v["wrong"]]}
mu = [json.load(open(f)) for f in glob.glob(str(MU / "res/*.json"))]; mc = [m for m in mu if m["compiles"]]; seen = [m for m in mc if m["seen_by"]]
S["mutants"] = {"n": len(mc), "proved": sum(bool(m["proved"]) for m in mc), "seen": len(seen), "seen_proved": sum(bool(m["proved"]) for m in seen), "ci": wilson(sum(bool(m["proved"]) for m in seen), len(seen)), "by": dict(collections.Counter(m["seen_by"] for m in seen)),
                "kinds": {k: [sum(m["kind"] == k for m in mc), sum(m["kind"] == k and bool(m["proved"]) for m in mc), sum(m["kind"] == k for m in seen), sum(m["kind"] == k and bool(m["proved"]) for m in seen)] for k in ("omission", "relation", "sign", "logic", "constant")}, "tics": sorted(m["tics_before"] for m in seen)}
mf = [m for m in json.load(open(X / "mutfun.json")) if m["compiles"]]; S["mutfun"] = {}
for c in ("rattle", "contract"):
    v = [m for m in mf if m["condition"] == c]; b = [m for m in v if m["wrong"]]; k = sum(not m["proved"] for m in b); S["mutfun"][c] = {"n": len(v), "refused": sum(not m["proved"] for m in v), "wrong": len(b), "wrong_refused": k, "ci": wilson(k, len(b)), "crates": len({(m["task"], m["model"]) for m in v})}
json.dump(S, open(R / "summary.json", "w"), ensure_ascii=False, indent=1); print(json.dumps({k: v for k, v in S.items() if k != "mutants"}, ensure_ascii=False, indent=1))
# ---- tables, figures and numbers for the paper
F_ = pathlib.Path(__file__).resolve().parents[1] / "figures"
def pct(k, n): return f"{100 * k / n:.0f}"
def th(n): return f"{n:,}".replace(",", "{,}")
N = {"Runs": len(runs) + len(sc), "MutN": S["mutants"]["n"], "MutProved": S["mutants"]["proved"], "MutSeen": S["mutants"]["seen"], "MutSeenProved": S["mutants"]["seen_proved"], "MutPct": pct(S["mutants"]["seen_proved"], S["mutants"]["seen"]),
     "MutLo": f"{S['mutants']['ci'][0]:.0f}", "MutHi": f"{S['mutants']['ci'][1]:.0f}", "MutDemos": S["mutants"]["by"]["demos"], "MutRandom": S["mutants"]["by"]["random"], "MutPilot": S["mutants"]["by"]["pilot"],
     "SafeWrong": S["mutfun"]["rattle"]["wrong"], "SafeRefused": S["mutfun"]["rattle"]["wrong_refused"], "FullWrong": S["mutfun"]["contract"]["wrong"], "FullRefused": S["mutfun"]["contract"]["wrong_refused"], "FullLo": S["mutfun"]["contract"]["ci"][0], "SafeLo": S["mutfun"]["rattle"]["ci"][0], "SafeHi": S["mutfun"]["rattle"]["ci"][1], "MfEach": S["mutfun"]["rattle"]["n"], "FullN": S["mutfun"]["contract"]["n"], "FullEquiv": S["mutfun"]["contract"]["n"] - S["mutfun"]["contract"]["wrong"], "FullEquivRefused": S["mutfun"]["contract"]["refused"] - S["mutfun"]["contract"]["wrong_refused"], "MfCrates": S["mutfun"]["rattle"]["crates"],
     "ScopeRuns": S["scope"]["runs"], "ScopeSimple": S["scope"]["simplified_functions_first"], "ScopeFns": S["scope"]["functions_first"], "ScopeStale": S["scope"]["stale_at_end"], "ScopePlain": S["scope"]["plain"],
     "ClaudeRuns": sum(o["model"] in MODELS[:3] for o in runs) + len(sc), "OtherRuns": sum(o["model"] in MODELS[3:] for o in runs), "OtherRattleRuns": sum(o["model"] in MODELS[3:] and o["condition"] == "rattle" for o in runs), "OtherRattleAcc": sum(o["model"] in MODELS[3:] and o["condition"] == "rattle" and o["accepted"] for o in runs), "OtherBlindRuns": sum(o["model"] in MODELS[3:] and o["condition"] == "blind" for o in runs), "OtherBlindAcc": sum(o["model"] in MODELS[3:] and o["condition"] == "blind" and o["accepted"] for o in runs), "ContractBigAcc": sum(o["condition"] == "contract" and o["accepted"] and o["model"] in ("opus", "sonnet") for o in runs), "ContractBigRuns": sum(o["condition"] == "contract" and o["model"] in ("opus", "sonnet") for o in runs), "TrapFns": sum(len([n for n in ("fixed_div", "divline_side", "radius_blocks", "draw_column", "tex_anim", "move_plane", "next_floor", "xy_steps")]) if o["task"] == "all" else int(bool(o["trap"])) for o in runs if o["accepted"] and o["condition"] in ("rust", "rattle", "blind", "contract")), "TrapWrong": sum(len(set(w["functions"]) & {"fixed_div", "divline_side", "radius_blocks", "draw_column", "tex_anim", "move_plane", "next_floor", "xy_steps"}) for w in S["wrong_list"]), "Certified": sum(json.load(open(f))["crates"] for f in glob.glob(str(X / "certify-*.json"))), "RoundsRR": S["proof_rounds"]["transitions"].get("right->right", 0), "RoundsWR": S["proof_rounds"]["transitions"].get("wrong->right", 0), "RoundsRW": S["proof_rounds"]["transitions"].get("right->wrong", 0), "RoundsWW": S["proof_rounds"]["transitions"].get("wrong->wrong", 0), "RoundsAll": sum(S["proof_rounds"]["transitions"].values()),
     "SpecAccepted": S["specs"]["spec"]["accepted"], "SpecRuns": S["specs"]["spec"]["runs"], "SpecWrong": len(S["specs"]["spec"]["wrong"]), "ContractAccepted": S["specs"]["contract"]["accepted"], "ContractRuns": S["specs"]["contract"]["runs"], "ContractSpecWrong": len(S["specs"]["contract"]["wrong"]),
     "BlindLang": S["first_refusal"].get("blind", {}).get("language", 0), "BlindGoal": S["first_refusal"].get("blind", {}).get("goal", 0), "ContractLang": S["first_refusal"].get("contract", {}).get("language", 0), "ContractGoal": S["first_refusal"].get("contract", {}).get("goal", 0), "Recoded": recoded}
for c, k in (("rust", "Rust"), ("rattle", "Rattle"), ("blind", "Blind"), ("contract", "Contract")):
    v = [o for o in runs if o["condition"] == c]; N |= {f"{k}Fns": S["pool"][c]["functions_accepted"], f"{k}Wrong": S["pool"][c]["wrong"], f"{k}Hi": S["pool"][c]["ci"][1], f"{k}Runs": len(v), f"{k}Acc": sum(o["accepted"] for o in v), f"{k}First": sum(o["accepted"] and len(o["rounds"]) == 1 for o in v)}
for a, b, k in (("rust", "rattle", "New"), ("rattle", "blind", "Manual"), ("rattle", "contract", "Contract")):
    N[f"{k}Tok"] = S["paired"][f"{a} vs {b}: token ratio, median"]; q = S["paired"][f"{a} vs {b}: right"]; N |= {f"{k}Pairs": q["pairs"], f"{k}P": q["p"], f"{k}OnlyA": q["only_first"], f"{k}OnlyB": q["only_second"]}
(F_ / "numbers.tex").write_text("% GENERATED by experiments/analyse.py. Do not edit.\n" + "".join(f"\\newcommand{{\\n{k}}}{{{v}}}\n" for k, v in N.items()))
rows = []
for part, title in (("single", "one function per request"), ("all", "sixteen functions in one request")):
    rows.append(f"\\multicolumn{{16}}{{l}}{{\\emph{{{title}}}}}\\\\")
    for c, name in (("rust", "Rust"), ("rattle", "Rattle, manual"), ("blind", "Rattle, no manual"), ("contract", "Rattle, full contract")):
        if f"{c}.opus" not in S[part]: continue
        rows.append("\\quad " + name + "".join(f" & {x['accepted']}/{x['runs']}" + (f"$^{{{x['wrong_accepted']}}}$" if x["wrong_accepted"] else "") + f" & {x['first']} & {x['tokens'] / 1000:.1f}" for x in (S[part][f"{c}.{m}"] for m in MODELS)) + "\\\\")
(F_ / "agents.tex").write_text("% GENERATED\n" + "\n".join(r for r in rows) + "\n")
K = {"omission": "statement removed", "relation": "comparison changed", "sign": "$+$ and $-$ swapped", "logic": "and/or swapped", "constant": "constant one higher"}
(F_ / "mutants.tex").write_text("% GENERATED\n" + "".join(f"{K[k]} & {a} & {b} & {c} & {d}\\\\\n" for k, (a, b, c, d) in S["mutants"]["kinds"].items()) + "\\midrule\n" + f"all & {S['mutants']['n']} & {S['mutants']['proved']} & {S['mutants']['seen']} & {S['mutants']['seen_proved']}\\\\\n")
ps = sorted(m["tics_before"] for m in seen if m["proved"]); pts = [(1, len(ps))]
for i, t in enumerate(ps): pts += [(max(t, 1), len(ps) - i), (max(t, 1), len(ps) - i - 1)]
(F_ / "survival.tex").write_text("% GENERATED\n\\addplot[thick] coordinates {" + " ".join(f"({a},{b})" for a, b in pts) + "};\n")
# ---- the price of a statement (v2 of the paper): same thirteen functions, Opus and Sonnet
BIG = ("opus", "sonnet"); SCAL = {o["task"] for o in runs if o["condition"] == "contract"}
def med(c, f): return st.median(f(o) for o in runs if o["condition"] == c and o["task"] in SCAL and o["model"] in BIG and o["accepted"])
tk = lambda o: sum(r["usage"]["output_tokens"] for r in o["rounds"]); code = lambda t: sum(1 for l in t.split("\n") if l.strip() and not l.strip().startswith(("--", "//")))
sp_ = lambda o: sum(code(o["rounds"][-1]["files"].get(p, "")) for p in ("specs/Lib.antt", "proofs/Lib.antt", "proofs/Invariants.antt"))
S["price"] = {c: {"tokens": int(med(c, tk)), "seconds": int(med(c, lambda o: o["seconds"])), "annotation_lines": int(med(c, sp_)), "runs": sum(o["condition"] == c and o["task"] in SCAL and o["model"] in BIG and o["accepted"] for o in runs)} for c in ("rust", "rattle", "contract")}
for c in ("rattle", "contract"):
    m = S["mutfun"][c]; S["price"][c] |= {"wrong_refused": [m["wrong_refused"], m["wrong"]], "agree_refused": [m["refused"] - m["wrong_refused"], m["n"] - m["wrong"]]}
S["narrowing_attempts"] = sum(any("`requires` is not allowed" in r["message"] for r in o["rounds"]) for o in runs if o["condition"] == "contract")
fs = json.load(open(R / "failed-specs.json")); S["failed_contract_specs"] = {k: sum(x["verdict"] == k for x in fs) for k in ("right", "wrong", "doesn't check")}
json.dump(S, open(R / "summary.json", "w"), ensure_ascii=False, indent=1)
P_, C_ = S["price"]["rattle"], S["price"]["contract"]; U = S["price"]["rust"]; share = lambda v: f"{100 * v[0] / v[1]:.0f}\\,\\%" if v[0] / v[1] > .02 else f"{100 * v[0] / v[1]:.1f}\\,\\%"
(F_ / "price.tex").write_text("% GENERATED\n" + "".join(f"{a} & {b} & {c} & {d}\\\\\n" for a, b, c, d in (
    ("output tokens", th(U["tokens"]), th(P_["tokens"]), th(C_["tokens"])), ("seconds", U["seconds"], P_["seconds"], C_["seconds"]), ("lines of AnTT", "---", P_["annotation_lines"], C_["annotation_lines"]),
    ("\\midrule wrong ones refused", "---", share(P_["wrong_refused"]), share(C_["wrong_refused"])), ("others refused", "---", share(P_["agree_refused"]), share(C_["agree_refused"])))))
extra = {"PriceSafeTok": th(P_["tokens"]), "PriceFullTok": th(C_["tokens"]), "PriceRatio": f"{C_['tokens'] / P_['tokens']:.1f}", "PriceSafeSec": P_["seconds"], "PriceFullSec": C_["seconds"], "AgreeSafe": share(P_["agree_refused"]), "AgreeFull": share(C_["agree_refused"]), "SafeAgreeN": P_["agree_refused"][1], "SafeAgreeRef": P_["agree_refused"][0],
         "Narrow": S["narrowing_attempts"], "FailRuns": len(fs), "FailRight": S["failed_contract_specs"]["right"], "FailWrong": S["failed_contract_specs"]["wrong"], "FailBad": S["failed_contract_specs"]["doesn't check"]}
with open(F_ / "numbers.tex", "a") as f: f.write("".join(f"\\newcommand{{\\n{k}}}{{{v}}}\n" for k, v in extra.items()))
