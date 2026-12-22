"""Every action that a thing of Doom 1 can reach must be handled by the port. A_BFGSpray was missing for a whole week of
equal demos and random play, because nothing in them ever fired a BFG (F-39)."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Actions that only Doom II's monsters use (and the player's dead super shotgun states share nothing with them).
DOOM2 = {"BabyMetal", "BrainAwake", "BrainDie", "BrainExplode", "BrainPain", "BrainScream", "BspiAttack", "FatAttack1",
         "FatAttack2", "FatAttack3", "FatRaise", "Fire", "FireCrackle", "KeenDie", "PainAttack", "PainDie", "SkelFist",
         "SkelMissile", "SkelWhoosh", "SpawnFly", "SpawnSound", "StartFire", "Tracer", "VileAttack", "VileChase",
         "VileStart", "VileTarget"}


def test_no_doom1_action_is_missing():
    info = (ROOT / "crates/info/src/lib.rt").read_text()
    play = (ROOT / "crates/play/src/lib.rt").read_text()
    actions = {a.strip() for a in re.search(r"pub enum Action \{(.*?)\}", info, re.S).group(1).split(",") if a.strip()}
    missing = {a for a in actions - {"None"} if not re.search(rf"Action::{a}\b", play)}
    assert missing <= DOOM2, sorted(missing - DOOM2)
