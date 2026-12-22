"""grab.py RATTLIVE WAD: play every take of shots.json with the proved program and keep the wanted frames, each 768 bytes of
palette and 64,000 indices, in opening/, cuts/, strip/ and cells/."""
import collections, json, os, subprocess, sys, threading
from concurrent.futures import ThreadPoolExecutor
prog, wad = sys.argv[1:3]; here = os.path.dirname(os.path.abspath(__file__)); S = json.load(open(here + '/shots.json')); F = 64768
want = collections.defaultdict(list)
def add(kind, i, take, start, length): os.makedirs(kind, exist_ok=True); want[take].append((start, length, f'{kind}/{i:03}.raw'))
add('opening', 0, *S['opening'])
for kind, length in (('cuts', 60), ('strip', 60), ('cells', 280)):
    for i, s in enumerate(S[kind]): add(kind, i, s[0], s[1], length)
def go(take):
    ws = want[take]; end = max(a + n for a, n, _ in ws) + 2; demo = open(f'takes/{take}.lmp', 'rb').read()[:13 + 4 * (end + 3)] + b'\x80'
    p = subprocess.Popen([prog, wad], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    threading.Thread(target=lambda: (p.stdin.write(demo), p.stdin.close()), daemon=True).start()
    out = [open(f, 'wb') for *_, f in ws]
    for t in range(1, end + 1):
        b = p.stdout.read(F)
        if len(b) < F: break
        for (a, n, _), f in zip(ws, out):
            if a <= t < a + n: f.write(b)
    for (a, n, name), f in zip(ws, out):
        f.close(); assert os.path.getsize(name) == n * F, f'{name}: the take is too short'
    p.kill(); p.stdout.close(); p.wait()
with ThreadPoolExecutor(6) as ex: list(ex.map(go, want))
