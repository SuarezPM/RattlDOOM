"""RL-T049: summarise a Bazel/Rattle log's open proof goals: per crate and function, each goal's name, line and statement.
Usage: goals.py LOG [CRATE]"""
import re
import sys

crate = None; fn = None; out = []
for line in open(sys.argv[1], errors='replace'):
    m = re.search(r'Checking the theorem of //([\w/]+):(\w+) failed', line)
    if m:
        crate = m.group(2)
    m = re.match(r'error: `([^`]+)` has goals', line)
    if m:
        fn = m.group(1)
    m = re.match(r'\s+goal (\S+), line (\d+) : (.*)', line)
    if m and (len(sys.argv) < 3 or crate == sys.argv[2]):
        out.append((crate, fn, m.group(1), int(m.group(2)), m.group(3)[:150]))
for c, f, g, l, st in out:
    print(f"{c} {f} L{l} {g}: {st}")
print(len(out), "goals")
