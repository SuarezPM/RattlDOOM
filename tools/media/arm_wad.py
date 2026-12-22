"""For the film: a copy of an IWAD that lays weapons, ammunition, armour and soulspheres at each level's player start.
The levels, monsters and graphics are Freedoom's own. Both programs load the same file. Usage: arm_wad.py IWAD OUT"""
import struct, sys
w = bytearray(open(sys.argv[1], 'rb').read()); n, off = struct.unpack_from('<II', w, 4)
GIFTS = [2001, 2002, 2003, 2004, 2006, 8, 2019] + [2013] * 3 + [2046] * 6 + [17] * 6 + [2048] * 4 + [2049] * 3
for i in range(n):
    p, sz = struct.unpack_from('<II', w, off + 16 * i)
    if w[off + 16 * i + 8:off + 16 * i + 16].rstrip(b'\0') != b'THINGS': continue
    t = bytes(w[p:p + sz]); s = next((r for r in struct.iter_unpack('<hhhhh', t) if r[3] == 1), None)
    if not s: continue
    t += b''.join(struct.pack('<hhhhh', s[0], s[1], 0, g, 7) for g in GIFTS)
    struct.pack_into('<II', w, off + 16 * i, len(w), len(t)); w += t + b'\0' * (-len(t) % 4)
open(sys.argv[2], 'wb').write(w)
