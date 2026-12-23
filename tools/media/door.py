"""The locked door, right and broken, side by side: player 1 starts in front of a red door without its key and uses it. The picture of mutant 186.
Usage: door.py RIGHT BROKEN WAD OUTDIR [N]   RIGHT and BROKEN are rattlive programs; N picks the door. Writes door.wad and frames for ffmpeg."""
import math, pathlib, struct, subprocess, sys
right, broken, wad, out = sys.argv[1:5]; pick = int(sys.argv[5]) if len(sys.argv) > 5 else 0; out = pathlib.Path(out); out.mkdir(exist_ok=True)
w = bytearray(open(wad, "rb").read()); n, off = struct.unpack("<II", w[4:12]); L = [(*struct.unpack("<II", w[off + 16 * i:off + 16 * i + 8]), w[off + 16 * i + 8:off + 16 * i + 16].rstrip(b"\0").decode()) for i in range(n)]; doors = []
for i, (_, _, nm) in enumerate(L):
    if len(nm) == 4 and nm[0] == "E" and nm[2] == "M":
        g = {x[2]: x for x in L[i + 1:i + 11]}; V = [struct.unpack("<hh", w[p:p + 4]) for p in range(g["VERTEXES"][0], sum(g["VERTEXES"][:2]), 4)]
        for p in range(g["LINEDEFS"][0], sum(g["LINEDEFS"][:2]), 14):
            a, b, fl, sp, tag, s1, s2 = struct.unpack("<7H", w[p:p + 14])
            if sp in (28, 33): (x1, y1), (x2, y2) = V[a], V[b]; ln = math.hypot(x2 - x1, y2 - y1); doors.append((nm, g["THINGS"], (x1 + x2) / 2 + 100 * (y2 - y1) / ln, (y1 + y2) / 2 - 100 * (x2 - x1) / ln, (y2 - y1, x1 - x2), ln))
doors = [d for d in doors if d[5] >= 64]; nm, th, x, y, (nx, ny), ln = doors[pick]; ang = round(math.degrees(math.atan2(-ny, -nx)) / 45) * 45 % 360; print(len(doors), "red doors;", nm, round(x), round(y), ang)
for p in range(th[0], sum(th[:2]), 10):
    if struct.unpack("<h", w[p + 6:p + 8])[0] == 1: struct.pack_into("<hhh", w, p, round(x), round(y), ang)
    elif struct.unpack("<h", w[p + 6:p + 8])[0] not in (2, 3, 4, 11): struct.pack_into("<h", w, p + 8, 0)     # nobody else is there
(out / "door.wad").write_bytes(w)
idle = bytes(4); walk = bytes([25, 0, 0, 0]); use = bytes([0, 0, 0, 2]); demo = bytes([109, 2, int(nm[1]), int(nm[3]), 0, 0, 0, 0, 0, 1, 0, 0, 0]) + idle * 30 + walk * 8 + idle * 10 + use * 2 + idle * 110 + b"\x80"; E = 768 + 64000
A, B = (subprocess.run([b, str(out / "door.wad")], input=demo, capture_output=True).stdout for b in (right, broken)); k = min(len(A), len(B)) // E
with open(out / "both.rgb", "wb") as f:
    for i in range(k):
        rows = []
        for o in (A, B): o = o[i * E:(i + 1) * E]; p = o[:768]; t = [p[3 * c:3 * c + 3] for c in range(256)]; rows.append([b"".join(t[c] for c in o[768 + 320 * y:1088 + 320 * y]) for y in range(200)])
        f.write(b"".join(a + b for a, b in zip(*rows)))
d = [i for i in range(k) if A[i * E:(i + 1) * E] != B[i * E:(i + 1) * E]]; print(k, "frames, differ from", d[:1])
