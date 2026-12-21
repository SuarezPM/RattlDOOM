"""RL-T026: E1M1 and hand-broken copies of it, each with the MapError that level::load_checked must report."""
import struct
import subprocess
import sys

wad = open(sys.argv[1], "rb").read()
n, off = struct.unpack("<4xII", wad[:12])
dirs = [(off + 16 * i, *struct.unpack("<II", wad[off + 16 * i:off + 16 * i + 8]), wad[off + 16 * i + 8:off + 16 * i + 16].rstrip(b"\0"))
        for i in range(n)]
m = [d[3] for d in dirs].index(b"E1M1")
lump = {name: (pos, size, at) for at, pos, size, name in dirs[m + 1:m + 11]}


def poke(w, name, rel, fmt, value):
    pos = lump[name][0] + rel
    w[pos:pos + struct.calcsize(fmt)] = struct.pack(fmt, value)


def resize(w, name, size):
    at = lump[name][2]
    w[at + 4:at + 8] = struct.pack("<I", size)


nsegs = lump[b"SEGS"][1] // 12
nnodes = lump[b"NODES"][1] // 28
CASES = [
    ("E1M1 as shipped", "ok", lambda w: None),
    ("seg 0 v1 = 65535", "Segs", lambda w: poke(w, b"SEGS", 0, "<H", 65535)),
    ("seg 0 linedef = 65535", "Segs", lambda w: poke(w, b"SEGS", 6, "<H", 65535)),
    ("subsector 0 has no segs", "SubsectorRange", lambda w: poke(w, b"SSECTORS", 0, "<H", 0)),
    ("subsector 0 starts at the end of SEGS (P_GroupLines reads that seg first)", "GroupLines", lambda w: poke(w, b"SSECTORS", 2, "<H", nsegs)),
    ("root node's right child is subsector 32767", "NodeChild", lambda w: poke(w, b"NODES", 28 * (nnodes - 1) + 24, "<H", 0xFFFF)),
    ("node 0's right child is node 0 (a cycle)", "NodeChild", lambda w: poke(w, b"NODES", 24, "<H", 0)),
    ("linedef 0 v1 = 65535", "Lines", lambda w: poke(w, b"LINEDEFS", 0, "<H", 65535)),
    ("sidedef 0 sector = 30000", "Sides", lambda w: poke(w, b"SIDEDEFS", 28, "<H", 30000)),
    ("sector 0 floor flat XXXXXXXX", "Sectors", lambda w: w.__setitem__(slice(lump[b"SECTORS"][0] + 4, lump[b"SECTORS"][0] + 12), b"XXXXXXXX")),
    ("BLOCKMAP lump empty", "Blockmap", lambda w: resize(w, b"BLOCKMAP", 0)),
    ("REJECT lump empty: C pads it (PadRejectArray), so the map stays valid", "ok", lambda w: resize(w, b"REJECT", 0)),
    ("SSECTORS lump empty", "Empty", lambda w: resize(w, b"SSECTORS", 0)),
]
fails = 0
for title, want, edit in CASES:
    w = bytearray(wad)
    edit(w)
    p = subprocess.run([sys.argv[2]], input=struct.pack("<I", len(w)) + bytes(w) + b"E1M1\n", capture_output=True)
    got = p.stdout.decode().strip() or f"exit {p.returncode} {p.stderr.decode()[-200:]}"
    ok = got == want
    fails += not ok
    print(f"{'PASS' if ok else 'FAIL'} {title}: want {want}, got {got}")
print(f"{len(CASES) - fails}/{len(CASES)} cases as expected ({len(CASES) - 1} broken maps)")
sys.exit(1 if fails else 0)
