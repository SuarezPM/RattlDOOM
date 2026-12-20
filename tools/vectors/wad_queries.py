"""Query names for RL-T012: every lump name, its lowercase and mixed-case forms, 9-character extensions and misses."""
import struct
import sys

w = open(sys.argv[1], "rb").read()
n, table = struct.unpack_from("<ii", w, 4)
names = sorted({w[table + 16 * i + 8: table + 16 * i + 16].split(b"\0")[0].decode("latin-1") for i in range(n)})
out = []
for s in names:
    out += [s, s.lower(), s[:1].lower() + s[1:], s + "X", s[:-1] if len(s) > 1 else s]
out += ["NOSUCH", "", "playpa", "E1M1\tX"]
sys.stdout.write("\n".join(out) + "\n")
