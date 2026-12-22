"""RL-T050: every frame of a session, rattlive's palette indices against the C oracle's (trace.jsonl.vbuf of our CMake
build, whose frames differ from the port's in a few pixels read from uninitialised memory, F-18). Frames are grouped by
gamestate; a frame with more than LIMIT differing pixels is a failure. Usage: vbuf_diff.py RATTLIVE WAD LMP ORACLE_DIR [LIMIT]"""
import collections, json, subprocess, sys
live, wad, lmp, oracle = sys.argv[1:5]; limit = int(sys.argv[5]) if len(sys.argv) > 5 else 8
out = subprocess.run([live, wad, '--pos'], input=open(lmp, 'rb').read(), stdout=subprocess.PIPE).stdout
F = 768 + 64000 + 24; n = len(out) // F; tot = collections.Counter(); some = collections.Counter(); worst = {}; bad = []
with open(oracle + '/trace.jsonl.vbuf', 'rb') as v:
    for i in range(n):
        a = out[i * F + 768:i * F + 64768]; b = v.read(64000); gs = int.from_bytes(out[i * F + 64768 + 16:i * F + 64768 + 20], 'little')
        assert len(b) == 64000; tot[gs] += 1
        if a != b:
            d = sum(x != y for x, y in zip(a, b)); some[gs] += 1; worst[gs] = max(worst.get(gs, 0), d)
            if d > limit: bad.append((i + 1, gs, d))
    rest = len(v.read()) // 64000
names = {0: 'level', 1: 'intermission', 2: 'finale'}
print(f'{n} frames (C has {rest} more):', '; '.join(f'{names[g]} {tot[g]}, not identical {some[g]}, worst {worst.get(g, 0)} px' for g in sorted(tot)), '| over the limit:', len(bad), bad[:4])
sys.exit(1 if bad or rest else 0)
