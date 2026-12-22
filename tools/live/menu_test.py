"""RL-T050: the menus drawn by `rattlive --menu` against Chocolate Doom's, over a playing demo.
C runs DEMO1 with key presses posted at given tics (tools/oracle/menukeys.patch, RL_KEYS); rattlive gets the same keys
as menu records before the same tics' ticcmds. Every frame's 64 000 palette indices are compared, except the face
(C's menu sounds draw M_Random, which picks the face; the port's menu draws none).
The oracle is our CMake build, whose frames differ from the port's in a few uninitialised pixels (F-18), so the same
comparison is made with no keys on either side and both must differ in exactly the same pixels.
Usage: menu_test.py RATTLIVE WAD DEMO.lmp ORACLE_VBUF CONTROL_VBUF KEYS TICS"""
import subprocess, sys
live, wad, lmp, vbuf, control = sys.argv[1:6]
KEYS = [tuple(map(int, k.split(':'))) for k in sys.argv[6].split(',')]
tics = int(sys.argv[7])
demo = open(lmp, 'rb').read()
F = 768 + 64000 + 4

def run(keys, vbuf):
    s = bytearray(demo[:13])
    for t in range(tics):
        for at, k in keys:
            if at == t: s += bytes([129, k, 0, 0])
        s += demo[13 + 4 * t:17 + 4 * t]
    s.append(128)
    out = subprocess.run([live, wad, '--menu'], input=bytes(s), stdout=subprocess.PIPE).stdout
    n = len(out) // F; want = open(vbuf, 'rb').read(64000 * n); assert len(want) == 64000 * n
    diff = set(); shown = 0
    for i in range(n):
        a = out[i * F + 768:i * F + 64768]; b = want[64000 * i:64000 * (i + 1)]
        shown += out[i * F + 64768]
        if a != b:
            diff |= {(i + 1, k % 320, k // 320) for k in range(64000)
                     if a[k] != b[k] and not (k // 320 >= 168 and 143 <= k % 320 < 179)}
    return n, shown, diff

n, shown, diff = run(KEYS, vbuf)
_, _, base = run([], control)
print(f'frames {n}, with a menu {shown}; pixels differing outside the face {len(diff)}, in the control {len(base)}: {sorted(diff)[:5]}')
print('MENUS EQUAL' if diff == base and shown else 'MENUS DIFFER')
sys.exit(0 if diff == base and shown else 1)
