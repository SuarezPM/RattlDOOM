#!/bin/bash
# RL-T048: play a whole demo lump with the app (APP, or a fresh unproved build) and compare every frame's BMP SHA-256 with
# the full-demo oracle (ORACLE/frames.sha256 of tools/oracle/full_demo.sh), aligned on the last frame as run.sh does.
# Usage: tools/vectors/demo_frames.sh WORKDIR DEMOn|FILE.lmp ORACLE [APP]
set -euo pipefail
. "$(dirname "$0")/../env.sh"
W=$1; D=$2; [ -f "$D" ] && D=$(cd "$(dirname "$D")" && pwd)/$(basename "$D"); O=$(cd "$3" && pwd); APP=${4:-}
mkdir -p "$W"
if [ -z "$APP" ]; then "$rl/tools/vectors/appbuild.sh" "$W/bin" 2>/dev/null; APP=$W/bin/rattloom; fi
rm -rf "$W/out" && mkdir -p "$W/out" && cd "$W/out"
if [ -f "$D" ]; then cp "$D" demo.lmp; else python3 -I - "$WAD" "$D" <<'PY'
import struct, sys
w = open(sys.argv[1], 'rb').read(); n, off = struct.unpack('<II', w[4:12])
for i in range(n):
    p, sz, name = struct.unpack('<II8s', w[off + 16 * i:off + 16 * i + 16])
    if name.rstrip(b'\0').decode() == sys.argv[2]: open('demo.lmp', 'wb').write(w[p:p + sz])
PY
fi
status=0; "$APP" "$WAD" demo.lmp 2> messages || status=$?
echo "exit $status: $(tr -d '\n' < messages)"
ls | grep -E '^[0-9]+\.bmp$' | sort -n | while read -r f; do printf '%s %s\n' "${f%.bmp}" "$(sha256sum < "$f" | cut -c1-64)"; done > frames.sha256
python3 -I - frames.sha256 "$O/frames.sha256" <<'PY'
# The oracle's SDL frames include each wipe's melt frames (41 at the first level start, about 36 at each later
# gamestate change), which the port does not draw. Align as a subsequence: each port frame is looked for in order
# within the next 64 oracle frames; oracle frames passed over are counted as wipe frames, port frames not found differ.
import sys
got = [l.split() for l in open(sys.argv[1])]; want = [l.split() for l in open(sys.argv[2])]
j = 0; skipped = 0; bad = []
for g in got:
    k = next((k for k in range(j, min(j + 64, len(want))) if want[k][1] == g[1]), None)
    if k is None:
        bad.append((g[0], int(want[j][0]) if j < len(want) else None)); j += 1
    else:
        skipped += k - j; j = k + 1
skipped += len(want) - j
print("port frames", len(got), "oracle frames", len(want), "oracle frames passed over (wipes)", skipped)
print("frames equal", len(got) - len(bad), "differ", len(bad), "first differing (port index, oracle index):", bad[:10])
sys.exit(0 if got and not bad else 1)
PY
