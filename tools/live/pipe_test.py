"""RL-T050 check: the live loop draws what the batch loop draws. Feeds demo DEMOn of the WAD to `rattlive WAD` on
standard input and compares each frame it writes (palette + indices) with the BMP the batch `rattloom WAD demo.lmp`
saves for the same frame, pixel by pixel in RGB.  Usage: python3 pipe_test.py WAD DEMOn RATTLOOM RATTLIVE WORKDIR"""
import os, struct, subprocess, sys

wad, demo, batch, live, work = sys.argv[1:6]
w = open(wad, 'rb').read()
n, off = struct.unpack_from('<ii', w, 4)
lmp = None
for i in range(n):
    p, sz = struct.unpack_from('<ii', w, off + 16 * i)
    if w[off + 16 * i + 8:off + 16 * i + 16].rstrip(b'\0').decode() == demo:
        lmp = w[p:p + sz]
os.makedirs(work, exist_ok=True)
open(os.path.join(work, 'demo.lmp'), 'wb').write(lmp)
subprocess.run([os.path.abspath(batch), os.path.abspath(wad), 'demo.lmp'], cwd=work, stderr=subprocess.DEVNULL)
out = subprocess.run([live, wad], input=lmp, stdout=subprocess.PIPE).stdout
F = 768 + 64000
frames = len(out) // F
def bmp_rgb(path):
    b = open(path, 'rb').read()
    at, wd, ht, bpp = struct.unpack_from('<I', b, 10)[0], *struct.unpack_from('<ii', b, 18), struct.unpack_from('<H', b, 28)[0]
    row = (wd * bpp // 8 + 3) & ~3
    px = []
    for y in range(abs(ht)):
        r = (ht - 1 - y) if ht > 0 else y
        for x in range(wd):
            if bpp == 24:
                q = at + r * row + 3 * x; px.append((b[q + 2], b[q + 1], b[q]))
            else:
                k = b[at + r * row + x]; q = 54 + 4 * k; px.append((b[q + 2], b[q + 1], b[q]))
    return px
bad = 0
for i in range(frames):
    f = out[i * F:(i + 1) * F]
    rgb = [(f[3 * k], f[3 * k + 1], f[3 * k + 2]) for k in f[768:]]
    path = os.path.join(work, f'{i + 1}.bmp')
    if not os.path.exists(path) or bmp_rgb(path) != rgb:
        bad += 1
        if bad <= 3: print('differs: frame', i + 1)
print(f'{demo}: live frames {frames}, batch frames {len([x for x in os.listdir(work) if x.endswith(".bmp")])}, differing {bad}')
sys.exit(1 if bad or frames == 0 else 0)
