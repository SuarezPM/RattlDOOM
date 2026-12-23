"""The rules of the game: which clause of crates/play states which rule. Writes LAWS.md; `check` fails if it is stale or if a clause of
crates/play belongs to no rule. Usage: laws.py [check]"""
import pathlib, re, sys
RL = pathlib.Path(__file__).resolve().parents[2]
RULES = {
 1: ("A locked line does nothing without its key.", "Whoever uses it, no door, floor, lift, crusher or line of the level changes.",
     "The plainer sentence, *a locked door doesn't open without its key*, is false in Doom: on E4M9 another line moves the same sector."),
 2: ("Picking something up gives no key, unless it is a key.", "And a key gives that key only.", "Stated for pickups. Nothing says that no other function gives keys."),
 3: ("Ammunition never goes over what you can carry, and picking some up never leaves you with less.", "", "That it never falls below 0 isn't proved: in C it follows from the order of a table that is read at run time."),
 4: ("A shot takes its rounds from the weapon in hand, and from nothing else.", "", "Which shot costs 1, 2 or 40 isn't stated. The chaingun's last click costs nothing, as in C."),
 5: ("The dead neither walk nor pull the trigger.", "", "A gun already in mid-animation isn't covered."),
 6: ("Health and armour are always between 0 and 200, and no hit heals.", "In every record of a player that the game ever holds.", ""),
 7: ("While the sphere of invulnerability works, no hit under 1000 changes anything about the player.", "", "Needs that the body's own health is at most 1000. C doesn't check that; a damaged saved game could break it."),
 8: ("Armour takes at most a third of a hit (green) or half (blue), and what it takes is what it loses.", "", ""),
 9: ("A kill adds one to one player's count, and changes nobody else's.", "", "Who gets it isn't stated."),
 10: ("An explosion loses one point for each unit of distance, and hurts nobody beyond its reach.", "", "The converse, *everybody in reach is hurt*, is false in Doom: an overflow drops a margin of 32 units."),
 11: ("A moving floor or ceiling stops where it was sent.", "It never passes that height, and it never moves away from it.", "Stated for each step."),
 12: ("A sound changes nothing in the game.", "No creature, player, door or random number of the game.", "Drawing and menus get the game by shared reference, so the language already forbids them to change it."),
}
C = {  # (function, clause) -> rule, 0 for safety alone; "" is an unnamed clause, "requires" a precondition, "ghost" an invariant
 ("has_key", "barred"): 1, ("has_key", "still"): 1, ("line_r", ""): 1, **{(f, c): 1 for f in ("ev_do_locked_door", "ev_vertical_door") for c in ("blue", "yellow", "red")},
 ("give_card", "only"): 2, ("give_card", "given"): 2, **{(f, "keys"): 2 for f in ("set_player_mobj_health", "give_body", "give_armor", "give_power", "give_weapon", "remove_mobj", "touch_special_body")},
 ("give_ammo", "requires"): 3, ("give_ammo", "most"): 3, ("give_ammo", "others"): 3, ("give_ammo", "more"): 3, ("give_ammo", "rest"): 3, ("rounds", "requires"): 3, ("rounds", ""): 3, ("filled", "most"): 3, ("filled", "more"): 3,
 ("weapon", "kind"): 4, ("decrease_ammo", "requires"): 4, ("decrease_ammo", "others"): 4, ("decrease_ammo", "paid"): 4,
 ("move_player", "alive"): 5, ("fire_weapon", "alive"): 5,
 ("Player", "living"): 6, ("Shot", "force"): 6, ("info", "harm"): 6, ("a_melee_or_missile", "requires"): 6, ("line_attack", "hurts"): 6, ("damage_mobj", "hurts"): 6, ("damage_mobj_body", "hurts"): 6,
 ("index", ""): 0, ("give_body", "requires"): 6, ("give_armor", "requires"): 6, ("wounded", "floor"): 6, ("wounded", "less"): 6, ("wounded", "exact"): 6,
 ("damage_mobj_body", "invulnerable"): 7, ("mobj", ""): 7, ("put_mobj", "player"): 7,
 ("absorb", "requires"): 8, ("absorb", "none"): 8, ("absorb", "shared"): 8, ("absorb", "left"): 8, ("absorb", "third"): 8, ("absorb", "half"): 8,
 ("credit", "requires"): 9, ("credit", "one"): 9, ("credit", "others"): 9, ("credit", "rest"): 9, ("count_kill", "rest"): 9, ("select", "same"): 9, ("select", "now"): 9, ("select", "rest"): 9,
 ("blast", "reach"): 10, ("blast", "near"): 10, ("blast", "bounded"): 10,
 **{("travel", c): 11 for c in ("top", "bottom", "arrives", "rises", "sinks", "steady")},
 **{(f, "quiet"): 12 for f in ("point_to_angle2", "heard", "pitch_of", "start_sound", "mobj_sound")},
}
def clauses():
    out = []
    for f in sorted((RL / "crates/play/src").glob("*.rt")):
        fn = None
        for l in f.read_text().splitlines():
            if m := re.match(r"\s*(?:pub(?:\(crate\))? )?(?:fn|struct) (\w+)", l): fn = m[1]
            if m := re.match(r"\s*(requires|ensures|ghost) ?(\w*):? ?\{ (.*) \},?$", l):
                if m[1] == "ghost" and m[3].startswith("from "): continue
                out.append((fn, m[2] or ("requires" if m[1] == "requires" else ""), m[1], m[3], f.name))
    return out
def text():
    cl = clauses(); lost = [c[:2] for c in cl if c[:2] not in C]; gone = [k for k in C if k not in {c[:2] for c in cl}]
    if lost or gone: sys.exit(f"clauses without a rule: {lost}; rules without a clause: {gone}")
    o = ["# The rules of Doom, proved", "", "Each rule is proved for every level and every input by `bazel build //crates/play`, with no axioms, and was first asked of the C program",
         "on 528 recorded sessions (`tools/laws/`). The statements are the clauses of `crates/play/src`, with the words of `crates/play/specs/Lib.antt`. This page is generated by `tools/laws/laws.py`.", ""]
    for n, (a, b, c) in RULES.items():
        o += [f"## {n}. {a}", ""] + ([b, ""] if b else []) + ([f"*Limits.* {c}", ""] if c else []) + ["<details><summary>The formal statements</summary>", "", "```"]
        o += [f"{f} {k}{' ' + q if q not in ('', 'requires') else ''}: {t}" for f, q, k, t, _ in cl if C[f, q] == n] + ["```", "", "</details>", ""]
    return "\n".join(o)
if __name__ == "__main__":
    t = text(); p = RL / "LAWS.md"
    if sys.argv[1:] == ["check"]: sys.exit(p.read_text() != t and "LAWS.md is stale: run tools/laws/laws.py")
    p.write_text(t); print(len(clauses()), "clauses,", len(RULES), "rules")
