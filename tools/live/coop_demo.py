"""A three-player demo from a single-player one: the others play the same keys 7 and 19 tics later, without the exit's owner changing. For the
cooperative statistics (T068). Usage: coop_demo.py IN OUT"""
import sys
d = open(sys.argv[1], "rb").read(); h = bytearray(d[:13]); h[9:13] = bytes([1, 1, 1, 0]); c = [d[i:i + 4] for i in range(13, len(d) - 3, 4) if d[i] != 0x80]
open(sys.argv[2], "wb").write(bytes(h) + b"".join(x + (c[i - 7] if i >= 7 else bytes(4)) + (c[i - 19] if i >= 19 else bytes(4)) for i, x in enumerate(c)) + b"\x80")
