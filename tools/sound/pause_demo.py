"""A copy of a demo in which player 1 presses pause every N tics (buttons 0x81), so the game stops and goes on. Usage: pause_demo.py IN OUT N"""
import sys
d = bytearray(open(sys.argv[1], "rb").read()); n = int(sys.argv[3]); p = sum(1 for x in d[9:13] if x); k = 0; i = 13
while i + 4 * p <= len(d) and d[i] != 0x80:
    k += 1
    if k % n == 0: d[i + 3] = 0x81
    i += 4 * p
open(sys.argv[2], "wb").write(d); print(k // n, "presses")
