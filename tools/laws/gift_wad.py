"""A copy of an IWAD where health bonuses are invulnerability spheres and armour bonuses are the six keys in turn, so that rules 2 and 7
get asked. Usage: gift_wad.py IN OUT"""
import struct, sys
w = bytearray(open(sys.argv[1], "rb").read()); n, off = struct.unpack("<II", w[4:12]); k = 0; c = [0, 0]
for i in range(n):
    p, sz, nm = struct.unpack("<II8s", w[off + 16 * i:off + 16 * i + 16])
    if nm.rstrip(b"\0") == b"THINGS":
        for q in range(p, p + sz, 10):
            t, = struct.unpack("<h", w[q + 6:q + 8])
            if t in (2014, 2011): struct.pack_into("<h", w, q + 6, 2022); c[0] += 1
            elif t in (2015, 2007): struct.pack_into("<h", w, q + 6, (5, 6, 13, 40, 39, 38)[k % 6]); k += 1; c[1] += 1
open(sys.argv[2], "wb").write(w); print("spheres, keys:", c)
