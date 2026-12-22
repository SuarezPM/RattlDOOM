"""The film and the banners, from the frames that grab.py kept in the working directory. 35 frames a second is Doom's own
clock; the track runs at 140 beats a minute, so a beat is exactly 15 tics.
  film.py part OUT.mkv FROM TO    film.py banners OUTDIR"""
import json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from word import G, cells
W, H, F, END = 1920, 1080, 64768, 905
RED, BONE = (196, 20, 12), (240, 232, 214)
FONT = os.environ.get('CREDIT_FONT', '/usr/share/fonts/TTF/OpenSans-CondensedBold.ttf')
S = json.load(open(os.path.dirname(os.path.abspath(__file__)) + '/shots.json'))

def rgb(b, k): b = b[k * F:(k + 1) * F]; return b[:768].reshape(256, 3)[b[768:]].reshape(200, 320, 3)
raw = lambda kind, i: np.memmap(f'{kind}/{i:03}.raw', 'u1', 'r')
YY = ((np.arange(H) + 65) / 7.2).astype(int); XX = np.arange(W) // 6
full = lambda fr: fr[YY][:, XX]          # 6 by 7.2: Doom's tall pixels; the status bar falls outside
opening = raw('opening', 0); c_frames = np.memmap('opening.c/trace.jsonl.vbuf', 'u1', 'r')
def from_c(k):                           # C's own indices, with the palette of the same tic
    t = S['opening'][1] + k - 1; return opening[k * F:k * F + 768].reshape(256, 3)[c_frames[t * 64000:(t + 1) * 64000]].reshape(200, 320, 3)
from_rattle = lambda k: rgb(opening, k)

LETTERS = dict(G, C=["011110", "110011", "110000", "110000", "110000", "110011", "011110"], E=["11111", "11000", "11000", "11110", "11000", "11000", "11111"])
def label(im, s, k=16, y=H - 90):
    """A flat red tab on the edge of the frame, in the wordmark's own blocks."""
    im = im.copy(); w = sum(len(LETTERS[c][0]) + 1 for c in s) - 1; im[y - 10 * k:y, 0:90 + (w + 3) * k] = RED; x = 90
    for c in s:
        for r, line in enumerate(LETTERS[c]):
            for q, b in enumerate(line):
                if b == '1': top = y - 9 * k + r * k + k // 2; im[top:top + k, x + q * k:x + q * k + k] = BONE
        x += (len(LETTERS[c][0]) + 1) * k
    return im

C = cells(); TW, TH = 60, 45; OX, OY = (W - 29 * TW) // 2, (H - 15 * TH) // 2 - 20; Z = S['zoom_from']
T = [raw('cells', i) for i in range(len(C))]
def word(k, z=1, cx=W / 2, cy=H / 2):
    """The wordmark at magnification z around (cx, cy) of its own plane; every cell is a game at its k-th tic."""
    im = Image.new('RGB', (W, H), RED)
    for i, (x, y) in enumerate(C):
        a, b = (OX + x * TW - cx) * z + W / 2, (OY + y * TH - cy) * z + H / 2; c, d = a + TW * z, b + TH * z
        a, b, c, d = map(round, (a, b, c, d))
        if c <= 0 or d <= 0 or a >= W or b >= H: continue
        fr = rgb(T[i], k); w, h = c - a, d - b
        if w > 1400:                     # only the visible part
            u, v = np.arange(max(0, -a), min(w, W - a)), np.arange(max(0, -b), min(h, H - b))
            im.paste(Image.fromarray(fr[(v * 200 / h).astype(int)][:, (u * 320 / w).astype(int)]), (a + u[0], b + v[0]))
        else: im.paste(Image.fromarray(fr).resize((w, h), Image.NEAREST if w >= 320 else Image.BOX), (a, b))
    return np.array(im)
def zoom(k, p):
    e = p * p * p * (p * (6 * p - 15) + 10); z = 32 ** (1 - e); u = (1 / z - 1 / 32) / (1 - 1 / 32); x, y = C[Z]
    return word(k, z, (OX + (x + .5) * TW) * (1 - u) + W / 2 * u, (OY + (y + .42) * TH) * (1 - u) + H / 2 * u)

def blades(f):
    """Eight strips, C from above and Rattle from below, a step nearer on each beat and whole on the drop."""
    c, r = full(from_c(60 + f)), full(from_rattle(60 + f)); im = np.zeros((H, W, 3), 'u1'); off = [1080, 620, 330, 130]; b = f // 15
    s = 1 - (1 - min(1, f % 15 / 4)) ** 3
    d = round(off[b] + (off[b + 1] - off[b]) * s) if b < 3 else 130 if f < 56 else round(130 * (60 - f) / 5)
    for i in range(8):
        x = slice(i * 240, i * 240 + 240)
        if i % 2: im[d:, x] = r[:H - d, x]
        else: im[:H - d, x] = c[d:, x]
    return im

def frame(f):
    if f < 60: return label(full(from_c(f)), 'C')
    if f < 120: return label(full(from_rattle(f - 60)), 'RATTLE')
    if f < 180: return blades(f - 120)
    if f < 210: return full(from_rattle(f - 60))
    t = 210
    for i, (_, _, n) in enumerate(S['cuts']):
        if f < t + n: return full(rgb(raw('cuts', i), 4 + f - t))
        t += n
    if f < 660: return full(rgb(T[Z], f - 630))
    im = zoom(f - 630, min(1, (f - 660) / 120))
    if f >= 815:
        im = Image.fromarray(im); ImageDraw.Draw(im).text((OX, H - 104), 'Music: “Dragged Through Hellfire (Abomination)” by Zander Noriega, CC BY 4.0. Levels and art: Freedoom.', font=ImageFont.truetype(FONT, 30), fill=BONE)
    return np.array(im)

def part(out, a, b):
    p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '35', '-i', '-',
                          '-c:v', 'libx264', '-preset', 'ultrafast', '-qp', '0', '-pix_fmt', 'yuv444p', out], stdin=subprocess.PIPE)
    for f in range(a, min(b, END)): p.stdin.write(frame(f).tobytes())
    p.stdin.close(); assert p.wait() == 0

def banners(out):
    os.makedirs('w', exist_ok=True); os.makedirs('b', exist_ok=True); top, bot = OY - 90, OY + 15 * TH + 90
    for j in range(60): Image.fromarray(word(60 + 2 * j)[top:bot]).resize((1280, round((bot - top) * 1280 / W)), Image.LANCZOS).save(f'w/{j:03}.png')
    for j, f in enumerate(range(112, 212, 2)): Image.fromarray(frame(f)[200:920]).resize((1280, 480), Image.BOX).save(f'b/{j:03}.png')
    mark = Image.fromarray(word(100)[OY:OY + 15 * TH, OX:OX + 29 * TW]); mark = mark.resize((1120, round(mark.height * 1120 / mark.width)), Image.LANCZOS)
    card = Image.new('RGB', (1280, 640), RED); card.paste(mark, (80, (640 - mark.height) // 2)); card.save(f'{out}/social-card.png')
    strip = Image.new('RGB', (1920, 360))
    for i, (_, _, k) in enumerate(S['strip']): strip.paste(Image.fromarray(rgb(raw('strip', i), k)[:168]).resize((640, 403), Image.NEAREST).crop((80, 43, 560, 403)), (480 * i, 0))
    strip.save(f'{out}/four-games.png')

if __name__ == '__main__':
    if sys.argv[1] == 'part': part(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
    else: banners(sys.argv[2])
