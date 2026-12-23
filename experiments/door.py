"""The locked door (mutant 186 of the game rules): its test alone, right and wrong, with safety alone and with one line of contract.
Usage: door.py (needs the work folder of run.py). Prints what the prover says to each of the four."""
import shutil, run
def go(name, op, contract):
    w = run.X / "work" / f"door-{name}"; shutil.rmtree(w, ignore_errors=True)
    for d in ("src", "specs", "proofs"): (w / d).mkdir(parents=True)
    (w / "specs/Lib.antt").write_text("-- specs\n"); (w / "proofs/Lib.antt").write_text(run.PROOFS)
    c = "\n    ensures locked { has_key ≡ false → result ≡ true }" if contract else ""
    (w / "src/lib.rt").write_text(f'#![targets("x86_64-linux")]\n\n/// EV_VerticalDoor\'s test for a locked door: true if the door stays shut.\n#[total]\npub fn stays_shut(isplayer: bool, has_key: bool) -> bool{c}\n{{\n    !isplayer {op} !has_key\n}}\n')
    code, _ = run.theorem(w); print(f"{name:16}", "accepted" if code == 0 else "refused"); shutil.rmtree(w)
if __name__ == "__main__":
    go("right-safety", "||", False); go("wrong-safety", "&&", False); go("right-contract", "||", True); go("wrong-contract", "&&", True)
