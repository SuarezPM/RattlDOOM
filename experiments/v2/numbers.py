"""paper2/numbers.tex and paper2/ladder.tex from the results. Usage: numbers.py X2DIR"""
import collections, glob, json, pathlib, sys
RL = pathlib.Path(__file__).resolve().parents[2]; V = RL / "experiments/v2/results"; L = json.load(open(V / "ladder.json"))["summary"]; o = {}
def n(k, v): o[k] = f"{v:,}".replace(",", "{,}") if isinstance(v, int) else str(v)
n("Alter", L["alter"]); n("Bare", L["alter_bare"]["k"]); n("Ruled", L["alter_rules"]["k"]); n("Free", L["alter"] - L["alter_rules"]["k"]); n("BarePct", L["alter_bare"]["pct"]); n("RuledPct", L["alter_rules"]["pct"])
for k, s in (("BareCI", "alter_bare"), ("RuledCI", "alter_rules"), ("InCI", "inside_rules")): a, b = L[s]["ci"]; n(k, f"{a}--{b}")
n("Inside", L["inside_rules"]["n"]); n("InRuled", L["inside_rules"]["k"]); n("InPct", L["inside_rules"]["pct"]); n("Outside", L["outside_rules"]["n"]); n("Same", L["same"]); n("SameRef", L["same_rules"]["k"]); n("SameBare", L["same_bare"]["k"]); n("Extra", L["mcnemar"]["only_rules"]); n("Extras", len(L["false_alarms"]))
c = json.load(open(V / "rules-in-c-528.json"))["rules"]; g = json.load(open(V / "rules-in-c-gift.json"))["rules"]
for k, w in (("1", "One"), ("1n", "OneN"), ("2", "Two"), ("3", "Three"), ("4", "Four"), ("5", "Five"), ("6a", "Six"), ("6b", "SixB"), ("7", "Seven"), ("8", "Eight"), ("9", "Nine"), ("10", "Ten"), ("10n", "TenN"), ("11", "Eleven"), ("12", "Twelve")):
    n("ask" + w, c[k]["asked"]); n("brk" + w, c[k]["broken"]); n("gift" + w, g[k]["asked"])
if len(sys.argv) > 1:
    X = [json.load(open(f)) for f in glob.glob(sys.argv[1] + "/*.json")]; ok = [x for x in X if x["accepted"]]; whole = [x for x in ok if all(x["refuses"])]; empty = [x for x in ok if not any(x["refuses"])]
    keep = [{k: v for k, v in x.items()} for x in sorted(X, key=lambda x: (x["rule"], x["model"], x["rep"]))]; json.dump(keep, open(V / "x2.json", "w"), ensure_ascii=False, indent=0)
    n("XRuns", len(X)); n("XAcc", len(ok)); n("XFirst", sum(len(x["rounds"]) == 1 for x in ok)); n("XWhole", len(whole)); n("XEmpty", len(empty)); n("XPartial", len(ok) - len(whole) - len(empty)); n("XErr", sum("error" in x for x in X))
    per = collections.defaultdict(lambda: [0, 0, 0])
    for x in X: p = per[x["model"]]; p[0] += 1; p[1] += x["accepted"]; p[2] += x["accepted"] and all(x["refuses"])
    print(dict(per)); [print(x["rule"], x["model"], x["rep"], len(x["rounds"]), x.get("refuses"), x.get("error", "")) for x in X if not x["accepted"] or not all(x["refuses"])]
(RL / "paper2/numbers.tex").write_text("".join(f"\\newcommand{{\\n{k}}}{{{v}}}\n" for k, v in o.items())); print(len(o), "numbers")
(RL / "paper2/ladder.tex").write_text(" ".join(f"({k},{v})" for k, v in enumerate(L["ladder"])) + "\n")
