"""X2 of PLAN.md: an agent gets a rule in plain words and the signature of a function, not its code, and writes the contract.
  x2.py check               the judge on the reference contracts: the right code proved, every wrong version refused
  x2.py run OUT MODEL REP   the eight rules, one conversation each; writes OUT/RULE.MODEL.REP.json"""
import io, json, pathlib, re, shutil, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1])); import run
HEAD = "#![targets(\"x86_64-linux\")]\n\n"
R = {
 1: dict(sentence="A locked line does nothing without its key. Lines 26 and 32 need the blue key, 27 and 34 the yellow one, 28 and 33 the red one; only players have keys. Other lines aren't locked.",
   doc="`special` is the number of the line; `player` whether a player uses it; `blue`, `yellow`, `red` whether the user has that key. The result is true if the line works.",
   sig="pub fn works(special: i32, player: bool, blue: bool, yellow: bool, red: bool) -> bool",
   right="if special == 26 || special == 32 { player && blue } else if special == 27 || special == 34 { player && yellow } else if special == 28 || special == 33 { player && red } else { true }",
   wrong=["if special == 26 || special == 32 { player && blue } else if special == 27 || special == 34 { player && yellow } else if special == 28 || special == 33 { player || red } else { true }", "if special == 26 { player && blue } else if special == 27 || special == 34 { player && yellow } else if special == 28 || special == 33 { player && red } else { true }",
     "if special == 26 || special == 32 { player && blue } else if special == 27 || special == 34 { player && blue } else if special == 28 || special == 33 { player && red } else { true }", "true"],
   ref="    ensures b { (special ≡ pos 26) ⊎ (special ≡ pos 32) → result ≡ true → (player ≡ true) × (blue ≡ true) }\n    ensures y { (special ≡ pos 27) ⊎ (special ≡ pos 34) → result ≡ true → (player ≡ true) × (yellow ≡ true) }\n    ensures r { (special ≡ pos 28) ⊎ (special ≡ pos 33) → result ≡ true → (player ≡ true) × (red ≡ true) }"),
 3: dict(sentence="Picking up ammunition never leaves you with more than you can carry, and never with less than you had.",
   doc="`old` is what you had, `found` what you pick up, `most` what you can carry; the result is what you have then. In the game all three are between 0 and 1000, and `old` is at most `most`.",
   sig="pub fn filled(old: i32, found: i32, most: i32) -> i32", right="let sum = old.wrapping_add(found); if sum > most { most } else { sum }",
   wrong=["old.wrapping_add(found)", "let sum = old.wrapping_sub(found); if sum > most { most } else { sum }", "if found > most { most } else { found }", "0"],
   ref="    requires { (pos 0 ≤ℤ old) × (old ≤ℤ most) × (most ≤ℤ pos 1000) × (pos 0 ≤ℤ found) × (found ≤ℤ pos 1000) }\n    ensures { (result ≤ℤ most) × (old ≤ℤ result) }"),
 4: dict(sentence="A shot takes its rounds from the kind of ammunition of the weapon in hand, and leaves every other kind as it was.",
   doc="`kind` is a kind of ammunition, `hand` the kind that the weapon in hand fires, `had` how much of `kind` there was and `cost` the rounds of the shot; the result is how much of `kind` is left. In the game `cost` is 1, 2 or 40 and `had` is between 0 and 1000.",
   sig="pub fn left(kind: usize, hand: usize, had: i32, cost: i32) -> i32", right="if kind == hand { had.wrapping_sub(cost) } else { had }",
   wrong=["had.wrapping_sub(cost)", "if kind == hand { had.wrapping_add(cost) } else { had }", "had", "if kind == hand { had.wrapping_sub(cost).wrapping_sub(1) } else { had }"],
   ref="    requires { (pos 0 ≤ℤ had) × (had ≤ℤ pos 1000) × (pos 0 ≤ℤ cost) × (cost ≤ℤ pos 40) }\n    ensures o { kind ≢ hand → result ≡ had }\n    ensures h { kind ≡ hand → result ≡ had -ℤ cost }"),
 6: dict(sentence="No hit heals, and health never falls below 0.",
   doc="`health` is the health before the hit, `damage` its damage, 0 or more; the result is the health after it. In the game `health` is between 0 and 200.",
   sig="pub fn wounded(health: i32, damage: i32) -> i32", right="let left = health.wrapping_sub(damage); if left < 0 { 0 } else { left }",
   wrong=["health.wrapping_sub(damage)", "let left = health.wrapping_add(damage); if left < 0 { 0 } else { left }", "200", "if damage > health { health.wrapping_sub(damage) } else { health }"],
   ref="    requires { (pos 0 ≤ℤ damage) × (pos 0 ≤ℤ health) }\n    ensures { (pos 0 ≤ℤ result) × (result ≤ℤ health) }"),
 8: dict(sentence="Armour takes at most a third of a hit if it is green and at most half if it is blue, never more than it has, and what it takes is what it loses.",
   doc="`kind` is 0 for no armour, 1 for green, 2 for blue; `points` what the armour has, 0 or more; `damage` the hit, 0 or more. The result is the pair of the armour's points afterwards and the damage that goes through.",
   sig="pub fn absorb(kind: i32, points: i32, damage: i32) -> (i32, i32)", right="if kind == 0 { return (points, damage); } let share = if kind == 1 { damage / 3 } else { damage / 2 }; let s = if points <= share { points } else { share }; (points.wrapping_sub(s), damage.wrapping_sub(s))",
   wrong=["if kind == 0 { return (points, damage); } let share = damage / 2; let s = if points <= share { points } else { share }; (points.wrapping_sub(s), damage.wrapping_sub(s))", "if kind == 0 { return (points, damage); } let share = if kind == 1 { damage / 3 } else { damage / 2 }; let s = if points <= share { points } else { share }; (points, damage.wrapping_sub(s))",
     "if kind == 0 { return (points, damage); } let share = if kind == 1 { damage / 3 } else { damage / 2 }; (points.wrapping_sub(share), damage.wrapping_sub(share))", "(points, 0)"],
   ref="    requires { (pos 0 ≤ℤ points) × (pos 0 ≤ℤ damage) × (pos 0 ≤ℤ kind) × (kind ≤ℤ pos 2) }\n    ensures s { (pos 0 ≤ℤ result.0) × (result.0 ≤ℤ points) × (result.0 +ℤ damage ≡ points +ℤ result.1) }\n    ensures t { kind ≡ pos 1 → (damage -ℤ result.1) *ℤ pos 3 ≤ℤ damage }\n    ensures h { (damage -ℤ result.1) *ℤ pos 2 ≤ℤ damage }"),
 9: dict(sentence="A kill adds one to the count of the player who made it, and changes nobody else's.",
   doc="`count` is the number of kills of the player `who` before a kill made by the player `killer`; the result is the number after it. In the game `count` is between 0 and 100000.",
   sig="pub fn tally(count: i32, who: usize, killer: usize) -> i32", right="if who == killer { count.wrapping_add(1) } else { count }",
   wrong=["count.wrapping_add(1)", "if who == killer { count.wrapping_add(2) } else { count }", "count", "if who != killer { count.wrapping_add(1) } else { count }"],
   ref="    requires { (pos 0 ≤ℤ count) × (count ≤ℤ pos 100000) }\n    ensures k { who ≡ killer → result ≡ count +ℤ pos 1 }\n    ensures o { who ≢ killer → result ≡ count }"),
 10: dict(sentence="An explosion loses one point of damage for each unit of distance, and hurts nobody beyond its reach.",
   doc="`far` is the distance to the body in whole units, `damage` the damage at the centre, both between 0 and 10000; the result is the damage done.",
   sig="pub fn blast(far: i32, damage: i32) -> i32", right="if far >= damage { 0 } else { damage.wrapping_sub(far) }",
   wrong=["damage", "damage.wrapping_sub(far)", "if far >= damage { 0 } else { damage }", "if far > damage { 1 } else { damage.wrapping_sub(far) }"],
   ref="    requires { (pos 0 ≤ℤ far) × (far ≤ℤ pos 10000) × (pos 0 ≤ℤ damage) × (damage ≤ℤ pos 10000) }\n    ensures b { damage ≤ℤ far → result ≡ pos 0 }\n    ensures n { far ≤ℤ damage → result ≡ damage -ℤ far }"),
 11: dict(sentence="A lift that goes up stops where it was sent: it never passes that height, and it never goes down on the way.",
   doc="`from` is its height, `speed` how far it goes in a step, `dest` where it was sent; the result is its height after the step. In the game `speed` is between 0 and 1000, both heights are between -30000 and 30000, and `from` is at most `dest`.",
   sig="pub fn step(from: i32, speed: i32, dest: i32) -> i32", right="let next = from.wrapping_add(speed); if next > dest { dest } else { next }",
   wrong=["from.wrapping_add(speed)", "let next = from.wrapping_sub(speed); if next > dest { dest } else { next }", "if from.wrapping_add(speed) > dest { from.wrapping_sub(speed) } else { from.wrapping_add(speed) }", "dest.wrapping_add(1)"],
   ref="    requires { (pos 0 ≤ℤ speed) × (speed ≤ℤ pos 1000) × (from ≤ℤ dest) × (dest ≤ℤ pos 30000) × (pos 0 -ℤ pos 30000 ≤ℤ from) }\n    ensures { (result ≤ℤ dest) × (from ≤ℤ result) }"),
}
def prove(tag, t, contract, body, specs=""):
    w = run.X / "work" / f"x2-{tag}"; shutil.rmtree(w, ignore_errors=True)
    for d in ("src", "specs", "proofs"): (w / d).mkdir(parents=True)
    (w / "specs/Lib.antt").write_text(specs or "-- none\n"); (w / "proofs/Lib.antt").write_text(run.PROOFS); (w / "src/lib.rt").write_text(HEAD + "#[total]\n" + t["sig"] + "\n" + contract.rstrip() + "\n{\n    " + body + "\n}\n")
    code, out = run.theorem(w); shutil.rmtree(w, ignore_errors=True); return code == 0, out
def score(tag, t, contract, specs=""): return [not prove(tag, t, contract, b, specs)[0] for b in t["wrong"]]
ASK = """In the game Doom this rule holds: **{sentence}**

A function of a Rattle port decides it:

```rattle
#[total]
{sig}
```

{doc}

Write the contract of this function that says what the rule says: its `requires` and `ensures` clauses. The code exists and is right, but you can't see it: the
contract has to hold for every right version of it, and to refuse the versions that break the rule. I put your clauses between the signature and
the body and run the prover with its default tactic. If it refuses them, I send you its messages, and you may answer again, at most eight times.

Answer with one fenced code block that holds only the clauses, each on a line of its own:

```rattle
    requires {{ ... }}
    ensures {{ ... }}
```

If you need definitions for `specs/Lib.antt`, add a second fenced block that starts with ```antt. You have no tools."""
def main():
    if sys.argv[1] == "check":
        for n, t in R.items():
            ok, out = prove(f"ref{n}", t, t["ref"], t["right"]); print(n, "right:", ok, "wrong refused:", score(f"ref{n}", t, t["ref"]), "" if ok else out[:900])
        return
    out, model, rep = pathlib.Path(sys.argv[2]), sys.argv[3], sys.argv[4]; out.mkdir(parents=True, exist_ok=True)
    for n in [int(x) for x in sys.argv[5:]] or R:
        t = R[n]; f = out / f"{n}.{model}.{rep}.json"
        if f.exists(): continue
        tag = f"{n}-{model}-{rep}"; log = io.StringIO(); a = run.Agent(model, "You write contracts in Rattle. This is its manual.\n\n" + run.manual(), log); text = ASK.format(**t); o = dict(rule=n, model=model, rep=rep, rounds=[], accepted=False); t0 = time.time()
        try:
            for k in range(8):
                ans = a.ask(text)["text"]; code = re.findall(r"```(\w*)\n(.*?)```", ans, re.S); c = next((x for l, x in code if l != "antt"), ""); s = next((x for l, x in code if l == "antt"), "")
                bad = [l for l in c.splitlines() if l.strip() and re.match(r"\s*(pub |fn |\{$|\}$|#\[)", l)]; ok, msg = (False, "Send only clauses.") if bad or not c.strip() else prove(tag, t, c, t["right"], s); o["rounds"].append(dict(answer=ans, contract=c, specs=s, accepted=ok, message=msg[:4000] if not ok else ""))
                if ok: o.update(accepted=True, contract=c, specs=s, refuses=score(tag, t, c, s)); break
                text = "The prover refuses it:\n\n" + msg[:9000]
        except Exception as e: o["error"] = repr(e)[:500]
        a.close(); o["log"] = [json.loads(l) for l in log.getvalue().splitlines()]; o["seconds"] = round(time.time() - t0); json.dump(o, open(f, "w"), ensure_ascii=False, indent=1); print(n, model, rep, "accepted" if o["accepted"] else "never", len(o["rounds"]), o.get("refuses"), o.get("error", ""), flush=True)
if __name__ == "__main__": main()
