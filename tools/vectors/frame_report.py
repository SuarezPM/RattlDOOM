"""RL-T048: group a demo_frames.sh run's differing frames into runs and diff the first frame of each run.
Usage: frame_report.py PORT_OUT_DIR ORACLE_DIR [MAX_RUNS]"""
import subprocess
import sys
from pathlib import Path

P, O = Path(sys.argv[1]), Path(sys.argv[2]); top = int(sys.argv[3]) if len(sys.argv) > 3 else 30
got = [l.split() for l in open(P / 'frames.sha256')]
want = [l.split() for l in open(O / 'frames.sha256')][-len(got):]
shift = int(want[0][0]) - int(got[0][0])
bad = [int(g[0]) for g, w in zip(got, want) if g[1] != w[1]]
runs = []
for b in bad:
    if runs and b == runs[-1][1] + 1:
        runs[-1][1] = b
    else:
        runs.append([b, b])
print(f"{len(bad)} differing frames in {len(runs)} runs; single-frame runs: {sum(1 for a, b in runs if a == b)}")
for a, b in runs[:top]:
    d = subprocess.run(['python3', '-I', str(Path(__file__).parent / 'frame_diff.py'), str(P / f'{a}.bmp'), str(O / 'bmp' / f'{a + shift}.bmp')],
                       capture_output=True, text=True).stdout.strip()
    print(f"{a}-{b} ({b - a + 1}): {d}")
