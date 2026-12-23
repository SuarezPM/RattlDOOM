"""The comparison of saved games must refuse planted defects, and accept the unchanged program. One session. Usage: planted.py [SESSION]"""
import pathlib, sys
sys.argv = [sys.argv[0]] + sys.argv[1:]; name = sys.argv[1] if len(sys.argv) > 1 else "DEMO1"; sys.argv = sys.argv[:1]
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import cross
r = cross.m.build(cross.RL / "crates/play/src", cross.RL / "work/regress.bin"); assert not r.returncode, r.stderr[-2000:]
s = next(x for x in cross.m.sessions() if x[1] == name); real = cross.p_run; ARMOUR = 52 + 36  # player_t.armorpoints in the file: after the header (50, aligned to 52)
def written(wad, lmp, load=None):  # we write one armour point too many
    out = real(wad, lmp, load)
    for x in out:
        if x["k"] == "save": b = bytearray.fromhex(x["hex"]); b[ARMOUR] ^= 1; x["hex"] = b.hex()
    return out
def read(wad, lmp, load=None):  # we read one armour point too many
    if load: b = bytearray(load[1]); b[ARMOUR] ^= 1; load = (load[0], bytes(b))
    return real(wad, lmp, load)
bad = 0
for what, f, refuse in (("unchanged", real, False), ("one armour point, written", written, True), ("one armour point, read", read, True)):
    cross.p_run = f; r = cross.one(s); ok = bool(r[1]) == refuse; bad += not ok; print("ok" if ok else "WRONG", "|", what, "|", r[1] or "accepted")
sys.exit(bool(bad))
