"""RL-T048: for one dumped frame of demo_render.sh (WORKDIR/frame.raw = screen + source map), list the differing
pixels against the oracle vbuf with the port's column source (1 file offset → lump name; 2 composite texture).
Usage: pixel_sources.py WORKDIR ORACLE FRAME WAD [MAX]"""
import collections
import struct
import sys

W, O, F, WAD = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]; top = int(sys.argv[5]) if len(sys.argv) > 5 else 20
raw = open(f"{W}/frame.raw", 'rb').read(); a, sm = raw[:64000], raw[64000:]
v = open(f"{O}/trace.jsonl.vbuf", 'rb'); v.seek((F - 1) * 64000); b = v.read(64000)
w = open(WAD, 'rb').read(); n, off = struct.unpack('<II', w[4:12])
lumps = [struct.unpack('<II8s', w[off + 16 * i:off + 16 * i + 16]) for i in range(n)]
def lump_of(at):
    for i, (p, sz, name) in enumerate(lumps):
        if p <= at < p + sz:
            return f"{name.rstrip(b'\\0').decode()}+{at - p}/{sz}"
    return "?"
diff = [i for i in range(64000) if a[i] != b[i]]
kinds = collections.Counter()
for i in diff[:top]:
    k = sm[i * 13]; where = struct.unpack('<Q', sm[i * 13 + 1:i * 13 + 9])[0]; ix = struct.unpack('<I', sm[i * 13 + 9:i * 13 + 13])[0]
    src = lump_of(where) if k == 1 else (f"composite tex {where >> 32} ofs {where & 0xffffffff}" if k == 2 else ("span/none" if k == 0 else "nothing"))
    print(f"({i % 320},{i // 320}) port {a[i]} C {b[i]} kind {k} {src} index {ix}")
for i in diff:
    kinds[sm[i * 13]] += 1
print("by kind", dict(kinds), "of", len(diff))
