"""One wrong change for each rule (and harmless ones that must pass): does the prover refuse it? Four at a time. Usage: plants.py [OUT.json]
Run tools/v2/dev.sh play first. Each entry: rule, file, old text, new text, wrong?"""
import concurrent.futures as cf, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "v2")); import plant
P = [
 ("1", "spec.rt", "if !isplayer || !self.has_key(2, crate::MSG_LOCKED_BASE + 5)", "if !isplayer && !self.has_key(2, crate::MSG_LOCKED_BASE + 5)", 1),
 ("1", "spec.rt", "special == 134 || special == 135", "special == 134", 1),
 ("2", "lib.rt", "self.player.cards[card] = true;", "self.player.cards[card] = true;\n        self.player.cards[0] = true;", 1),
 ("2", "lib.rt", "            self.set_player_mobj_health();\n            sound = 93;", "            self.set_player_mobj_health();\n            self.player.cards[1] = true;\n            sound = 93;", 1),
 ("3", "lib.rt", "if sum > max { max } else { sum }", "sum", 1),
 ("3", "lib.rt", "let sum = old.wrapping_add(n);", "let sum = old.wrapping_sub(n);", 1),
 ("4", "lib.rt", "self.player.ammo[am].wrapping_sub(amount);", "self.player.ammo[am].wrapping_sub(amount).wrapping_sub(1);", 1),
 ("5", "lib.rt", "self.player.pendingweapon == WP_NOCHANGE && self.player.health != 0 {", "self.player.pendingweapon == WP_NOCHANGE {", 1),
 ("6", "lib.rt", "            if self.player.health > 200 {\n                self.player.health = 200;\n            }\n            self.set_player_mobj_health();\n            sound = 93;", "            self.set_player_mobj_health();\n            sound = 93;", 1),
 ("6", "lib.rt", "if left < 0 { 0 } else { left }", "left", 1),
 ("6", "save.rt", "    if health < 0 || health > 200 || armorpoints < 0 || armorpoints > 200 {\n        return None;\n    }\n", "", 1),   # the loader has to check the file
 ("7", "lib.rt", "self.player.cheats & 2 != 0 || self.player.powers[0] != 0", "self.player.cheats & 2 != 0 || self.player.powers[1] != 0", 1),
 ("7", "lib.rt", "if damage < 1000 && (self.player.cheats", "if damage < 100 && (self.player.cheats", 1),
 ("8", "lib.rt", "let share = if kind == 1 { damage / 3 } else { damage / 2 };", "let share = if kind == 1 { damage / 2 } else { damage / 2 };", 1),
 ("8", "lib.rt", "(kind, points.wrapping_sub(share), damage.wrapping_sub(share))", "(kind, points, damage.wrapping_sub(share))", 1),
 ("9", "lib.rt", "self.player.killcount = self.player.killcount.wrapping_add(1);", "self.player.killcount = self.player.killcount.wrapping_add(2);", 1),
 ("9", "lib.rt", "        let prev = self.cp;\n        self.select(who);\n        self.player.killcount", "        let prev = self.cp;\n        self.player.killcount", 1),
 ("10", "lib.rt", "if d >= damage { 0 } else { damage - d }", "damage", 1),
 ("10", "lib.rt", "far.wrapping_sub(radius) >> 16", "far.wrapping_sub(radius) >> 17", 1),
 ("11", "spec.rt", "if next > dest { (dest, true) } else { (next, false) }", "(next, next > dest)", 1),
 ("12", "lib.rt", "16 - (self.world.rng.m_random() & 31)", "16 - (self.world.rng.p_random() & 31)", 1),
 ("none", "lib.rt", "self.player.bonuscount = 6;", "self.player.bonuscount = 7;", 0),
 ("none", "spec.rt", "const VDOORWAIT: i32 = 150;", "const VDOORWAIT: i32 = 151;", 0),
]
def one(p):
    c, g, out = plant.plant("play", p[1], p[2], p[3]); return dict(rule=p[0], old=p[2], new=p[3], wrong=bool(p[4]), refused=c != 0, goals=g, other="" if g or not c else out[:300])
if __name__ == "__main__":
    bad = [p for p in P if (plant.RL / "crates/play/src" / p[1]).read_text().count(p[2]) != 1]
    if bad: sys.exit("not found once: " + repr(bad))
    with cf.ThreadPoolExecutor(4) as ex: R = list(ex.map(one, P))
    for r in R: print(f"{r['rule']:>5} {'refused ' if r['refused'] else 'ACCEPTED'} {'' if r['refused'] == r['wrong'] else 'UNEXPECTED '}{', '.join(r['goals'])[:110]}{r['other'][:150]}")
    if len(sys.argv) > 1: json.dump(R, open(sys.argv[1], "w"), indent=1)
    sys.exit(any(r["refused"] != r["wrong"] for r in R))
