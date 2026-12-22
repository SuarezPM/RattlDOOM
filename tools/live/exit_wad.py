"""RL-T050: a test copy of an IWAD in which every two-sided line without a special ends the level when crossed.
Both programs load the same file, so sessions through exits, intermissions and episode ends can be compared without
changing either program. Usage: exit_wad.py IWAD OUT SPECIAL  (52: W1 exit; 124: W1 secret exit)"""
import struct, sys
w = bytearray(open(sys.argv[1], 'rb').read()); special = int(sys.argv[3])
n, off = struct.unpack_from('<II', w, 4); count = 0
for i in range(n):
    p, sz = struct.unpack_from('<II', w, off + 16 * i)
    if w[off + 16 * i + 8:off + 16 * i + 16].rstrip(b'\0') != b'LINEDEFS': continue
    for at in range(p, p + sz - 13, 14):
        flags, sp, tag, s1, s2 = struct.unpack_from('<hhhhh', w, at + 4)
        if s2 != -1 and sp == 0: struct.pack_into('<hh', w, at + 6, special, 0); count += 1
open(sys.argv[2], 'wb').write(w); print(count, 'lines now have special', special)
