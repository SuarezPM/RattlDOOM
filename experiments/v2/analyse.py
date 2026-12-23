"""X1 of PLAN.md. Usage: analyse.py WORK   writes results/ladder.json (one row per mutant) and prints the numbers."""
import itertools, json, math, pathlib, re, sys
RL = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(RL / "tools/laws")); import laws
W = pathlib.Path(sys.argv[1]); R = [json.load(open(W / f"res/{i}.json")) for i in range(300)]
CARRY = {f for (f, c) in laws.C}; PROVE = {"ev_do_locked_door": 1, "ev_vertical_door": 1, "damage_mobj_body": 7, "start_sound": 12, "heard": 12}
def rule_of(fn, goal):
    """The rule whose statement fails, or 0 for a goal of safety."""
    f = re.sub(r"^(spec-|inter-|finale-)?(impl-Game-(2-)?)?", "", fn or "")
    if goal.startswith("invariant_of-"): return 6
    if re.match(r"prove(-|$)", goal): return PROVE.get(f, 0)
    if m := re.search(r"returns.*-clause-([\w]+)$", goal): return laws.C.get((f, m[1]), 0)
    if re.match(r"returns(-|$)", goal): return laws.C.get((f, ""), 0)
    if m := re.match(r"(.+?)(?:-[\w-]+?)?-requires(?:-clause-(\w+))?$", goal):
        for (g, c), n in laws.C.items():
            if goal.startswith(g) and c in (m[2] or "requires",) and n: return n
    if goal.startswith("loop") and f in ("path_traverse", "bfg_spray", "touch_special_body", "set_psprite", "move_psprites", "do_completed", "check_for_accelerate"): return 6
    return 0
for r in R:
    r["rules"] = sorted({n for f, g in r.get("goals", []) if (n := rule_of(f, g))}); r["safety"] = any(not rule_of(f, g) for f, g in r.get("goals", []))
    r["shape"] = r.get("accepted") is False and not r["goals"]; r["alters"] = bool(r.get("seen_by")); r["inside"] = r["fn"] in CARRY
    r["bare_refused"] = r.get("bare_accepted") is False
def wilson(k, n):
    if not n: return [0, 0]
    z = 1.96; p = k / n; d = 1 + z * z / n; c = p + z * z / 2 / n; h = z * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n); return [round(100 * (c - h) / d, 1), round(100 * (c + h) / d, 1)]
def share(S, f): k = sum(bool(f(r)) for r in S); return dict(k=k, n=len(S), pct=round(100 * k / len(S), 1) if S else None, ci=wilson(k, len(S)))
comp = [r for r in R if r["compiles"]]; A = [r for r in comp if r["alters"]]; S = [r for r in comp if not r["alters"]]
ref = lambda r: r["accepted"] is False; bare = lambda r: r["bare_refused"]
out = dict(mutants=300, compile=len(comp), timeouts=sum(r["accepted"] is None for r in comp), alter=len(A), same=len(S),
  alter_bare=share(A, bare), alter_rules=share(A, ref), alter_shape=sum(r["shape"] and not bare(r) for r in A), same_bare=share(S, bare), same_rules=share(S, ref),
  inside_bare=share([r for r in A if r["inside"]], bare), inside_rules=share([r for r in A if r["inside"]], ref), inside_same_rules=share([r for r in S if r["inside"]], ref), inside_same_bare=share([r for r in S if r["inside"]], bare),
  outside_rules=share([r for r in A if not r["inside"]], ref))
b = sum(ref(r) and not bare(r) for r in A); c = sum(bare(r) and not ref(r) for r in A); n = b + c
out["mcnemar"] = dict(only_rules=b, only_bare=c, p=min(1, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n) if n else 1)
per = {n: sum(n in r["rules"] and not bare(r) for r in A) for n in range(1, 13)}; out["per_rule"] = per
N = [r for r in A if not bare(r)]; hit = [set(r["rules"]) for r in N if r["rules"]]; base = sum(bare(r) for r in A)
out["ladder"] = [round(100 * (base + sum(1 - math.comb(12 - len(h), k) / math.comb(12, k) for h in hit)) / len(A), 2) for k in range(13)]
out["caught"] = [dict(id=r["id"], fn=r["fn"], rules=r["rules"], shape=r["shape"], old=r["old"][:110], new=r["new"][:110]) for r in A if ref(r) and not bare(r)]
out["false_alarms"] = [dict(id=r["id"], fn=r["fn"], rules=r["rules"], shape=r["shape"], old=r["old"][:110], new=r["new"][:110]) for r in S if ref(r) and not bare(r)]
json.dump(dict(summary=out, rows=[{k: r.get(k) for k in ("id", "file", "line", "fn", "kind", "old", "new", "compiles", "seen_by", "tic", "accepted", "bare_accepted", "rules", "safety", "shape", "goals", "seconds")} for r in R]), open(RL / "experiments/v2/results/ladder.json", "w"), ensure_ascii=False, indent=0)
print(json.dumps({k: v for k, v in out.items() if k not in ("caught", "false_alarms")}, indent=1)); print("caught:", *out["caught"], sep="\n "); print("false alarms:", *out["false_alarms"], sep="\n ")
