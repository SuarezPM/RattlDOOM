"""RL-T048: pixel diff of two 320x200 24-bit BMPs (the port's frame and the oracle's). Prints the differing pixel count,
their bounding box, how many lie in the 3-D view (rows 0-167) and in the status bar (168-199), and writes a diff PNG
(oracle | port | differing pixels in red) when a path is given. Usage: frame_diff.py PORT.bmp ORACLE.bmp [DIFF.ppm]"""
import sys


def pixels(path):
    d = open(path, 'rb').read()
    off = int.from_bytes(d[10:14], 'little')
    rows = [d[off + r * 960: off + (r + 1) * 960] for r in range(200)]
    return rows[::-1]  # BMP rows are bottom-up


a, b = pixels(sys.argv[1]), pixels(sys.argv[2])
diff = [(x, y) for y in range(200) for x in range(320) if a[y][3 * x:3 * x + 3] != b[y][3 * x:3 * x + 3]]
view = sum(1 for _, y in diff if y < 168)
print(f"differ {len(diff)} view {view} statusbar {len(diff) - view}", end="")
if diff:
    xs = [x for x, _ in diff]; ys = [y for _, y in diff]
    print(f" bbox x {min(xs)}-{max(xs)} y {min(ys)}-{max(ys)}")
else:
    print()
if len(sys.argv) > 3:
    out = bytearray(b"P6 960 200 255\n")
    ds = set(diff)
    for y in range(200):
        for img in (b, a):
            for x in range(320):
                bgr = img[y][3 * x:3 * x + 3]
                out += bytes((bgr[2], bgr[1], bgr[0]))
        for x in range(320):
            out += b"\xff\x00\x00" if (x, y) in ds else b"\x00\x00\x00"
    open(sys.argv[3], 'wb').write(bytes(out))
