"""Saved games, both ways (T064). For each session: a save is asked for at tic A by the demo's own button; C's file and ours must be equal but for
C's pointers. Then at tic B each program loads each file, and the rest of the session must be the same state in all four.
Usage: cross.py [N]   (every Nth of the 76 sessions, default 4; six at a time)"""
import concurrent.futures as cf, json, os, pathlib, struct, subprocess, sys, tempfile
RL = pathlib.Path(__file__).resolve().parents[2]; every = int(sys.argv[1]) if len(sys.argv) > 1 else 4
sys.argv = ["m", "x", str(RL / "work")]; sys.path.insert(0, str(RL / "experiments")); import mutants as m
ONLY = os.environ.get('ONLY', '').split()
CFG = m.ROOT / "rattle/x86-model/x86-examples/doom/doom.cfg"; I = lambda *v: struct.pack("<%dI" % len(v), *v)
def mask(b, sides, nsec, lines):
    """The file with C's pointers (and mobj.validcount, which nothing reads) set to 0, and without ML_MAPPED, which C's renderer sets in the
    lines that it draws: this driver doesn't draw (the automap's test does)."""
    b = bytearray(b); n = sum(b[43:47]); at = 50
    def z(o, k=1): b[o:o + 4 * k] = bytes(4 * k)
    for _ in range(n):
        at += -at % 4; z(at)
        e = at + 280; b[at + 12:at + 14] = b"\0\0"; b[at + 14] = 0
        z(at + 16 + 4 * (7 + 6 + 6 + 1 + 4 + 2 + 9 + 8 + 2 + 2 + 3)); z(at + 16 + 4 * (7 + 6 + 6 + 1 + 4 + 2 + 9 + 8 + 2 + 2 + 3 + 3)); at = e
    q = at + 14 * nsec
    for w in lines: b[q + 1] &= 0xfe; q += w
    at += sides
    while b[at] == 1:
        at += 1; at += -at % 4
        for o, k in ((0, 3), (24, 2), (44, 3), (84, 1), (92, 1), (120, 1), (150, 1)): z(at + o, k)
        at += 154
    at += 1; size = {0: 36, 1: 28, 2: 30, 3: 44, 4: 24, 5: 24, 6: 16}
    while b[at] != 7:
        k = b[at]; at += 1; at += -at % 4; z(at, 2); b[at + 8:at + 12] = I(1 if any(b[at + 8:at + 12]) else 0); at += 12
        # uninitialised in C until used: a door's countdown before it reaches its top (F-20), a lift's oldstatus and a crusher's olddirection before a stasis
        f = struct.unpack('<%di' % (size[k] // 4), b[at:at + size[k] // 4 * 4])
        if k == 3 and f[6] != 3: z(at + 28)
        if k == 0 and f[6] != 0: z(at + 32)
        if k == 1 and struct.unpack('<i', b[at + 16:at + 20])[0] not in (0, 2): z(at + 24)
        at += size[k]
    return bytes(b), len(b) == at + 2
def c_run(d, wad, lmp, load=None):
    (d / "x.lmp").write_bytes(lmp); (d / "extra.cfg").write_text(CFG.read_text() + "\nvanilla_savegame_limit 0\n"); e = dict(HOME=".", SDL_VIDEODRIVER="dummy", SDL_NO_SIGNAL_HANDLERS="1", RL_TRACE=str(d / "t")); e |= {"RL_LOAD": load} if load else {}
    subprocess.run(["setarch", "-R", RL / "work/save/chocolate-doom", "-iwad", wad, "-mmap", "-nosound", "-nogui", "-config", CFG, "-extraconfig", d / "extra.cfg", "-savedir", str(d), "-timedemo", "x"], cwd=d, env=e, capture_output=True, timeout=300)
    a = [json.loads(l) for l in open(d / "t") if '"k":"tic"' in l]; b = [json.loads(l) for l in open(d / "t.tics.jsonl")]; return a, b
def p_run(wad, lmp, load=None):
    w = wad.read_bytes(); inp = I(len(w)) + w + I(len(lmp)) + lmp + I(100000, 1, 0) + (I(load[0], len(load[1])) + load[1] if load else b"")
    return [json.loads(l) for l in subprocess.run([RL / "work/regress.bin"], input=inp, capture_output=True, timeout=300).stdout.decode().splitlines() if '"k":"frame"' not in l]
def differ(c, p, start):
    a, b = c; t = [x for x in p if x["k"] == "tic"]
    if len(t) != len(a): return f"{len(t)} tics, C {len(a)}"
    for i in range(start, len(a)):
        for k, v in a[i].items():
            if k != "view" and t[i].get(k) != v: return f"tic {i} {k}: {t[i].get(k)} C {v}"
        for k, v in b[i].items():
            if k != "gametic" and t[i]["t"].get(k) != v: return f"tic {i} t.{k}: {t[i]['t'].get(k)} C {v}"
def one(s):
    st, n, wad, l = s; lmp = bytearray(l.read_bytes() if l else m.lump(wad.read_bytes(), n)); pl = sum(1 for x in lmp[9:13] if x); tics = (len(lmp) - 13) // (4 * pl); A, B = tics // 3, tics // 2
    lmp[13 + 4 * pl * A + 3] = 0x82; lmp = bytes(lmp)
    with tempfile.TemporaryDirectory(dir=RL / "work") as d:
        d = pathlib.Path(d); c = c_run(d, wad, lmp); f = next(d.glob("**/doomsav0.dsg"), None); p = p_run(wad, lmp); mine = next((bytes.fromhex(x["hex"]) for x in p if x["k"] == "save"), None)
        if (r := differ(c, p, 0)): return n, "with a save: " + r
        if f is None or mine is None: return (n, None, 0, 0) if f is mine else (n, f"only one saved: C {f is not None}")
        cs = f.read_bytes(); w = 0
        # sectors and lines take the same place in both files: from the end of the players to the first thinker, found by length
        import re; sides = level_bytes(wad, cs)
        a, ok = mask(cs, *sides); b, ok2 = mask(mine, *sides)
        if a != b or not ok: k = next((i for i in range(min(len(a), len(b))) if a[i] != b[i]), -1); return n, f"files differ at byte {k} of {len(a)}, {len(b)}: C {a[k:k+8].hex()} ours {b[k:k+8].hex()} parsed {ok} {ok2}"
        out = []
        for name, data in (("C's file", cs), ("our file", mine)):
            f.write_bytes(data); c2 = c_run(d, wad, lmp, f"{B} 0"); p2 = p_run(wad, lmp, (B, data))
            if len(c2[0]) < tics - 2: return n, f"C stopped after {len(c2[0])} of {tics} tics with {name}"
            if (r := differ(c2, p2, B)): return n, f"after loading {name} at {B}: {r}"
        return n, None, len(cs), tics - B
def level_bytes(wad, save):
    w = wad.read_bytes(); k, off = struct.unpack("<II", w[4:12]); L = [struct.unpack("<II8s", w[off + 16 * i:off + 16 * i + 16]) for i in range(k)]; want = b"E%dM%d" % (save[41], save[42])
    i = next(i for i, x in enumerate(L) if x[2].rstrip(b"\0") == want); get = lambda nm: next(w[x[0]:x[0] + x[1]] for x in L[i:i + 11] if x[2].rstrip(b"\0") == nm)
    ld = get(b"LINEDEFS"); nsec = len(get(b"SECTORS")) // 26; lw = [6 + 10 * sum(struct.unpack("<H", ld[o + z:o + z + 2])[0] != 65535 for z in (10, 12)) for o in range(0, len(ld), 14)]; return 14 * nsec + sum(lw), nsec, lw
if __name__ == "__main__":
    r = m.build(RL / "crates/play/src", RL / "work/regress.bin"); assert not r.returncode, r.stderr[-3000:]
    with cf.ThreadPoolExecutor(6) as ex: R = list(ex.map(one, [x for x in m.sessions()[::every] if not ONLY or x[1] in ONLY]))
    bad = [r for r in R if r[1]]
    for r in bad[:12]: print(*r)
    none = sum(not r[1] and not r[3] for r in R); print(f"{len(R) - len(bad) - none} of {len(R)} sessions ({none} where neither saves, since the level was starting again): files equal, and equal play after loading either file in either program ({sum(r[3] for r in R if not r[1])} tics, 2 files each)"); sys.exit(bool(bad))
