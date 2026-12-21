#!/bin/bash
# Play Freedoom's four full demos (DEMO1–DEMO4, 7 117–21 267 tics) through the port. Past the verified 71-tic window the
# game desyncs (unported actions do nothing), so this checks only the safety claim: the proved program runs every tic
# to the demo's end and exits 255, with no crash or hang. Usage: tools/vectors/longdemos.sh WORKDIR [APP]
set -uo pipefail
. "$(dirname "$0")/../env.sh"
W=$1; APP=${2:-$rl/bazel-bin/app/rattloom}; mkdir -p "$W"; bad=0
python3 - "$WAD" "$W" <<'PY'
import struct, sys
w = open(sys.argv[1], 'rb').read(); n, off = struct.unpack('<II', w[4:12])
for i in range(n):
    p, sz, name = struct.unpack('<II8s', w[off + 16 * i:off + 16 * i + 16]); name = name.rstrip(b'\0').decode()
    if name.startswith('DEMO'): open(f"{sys.argv[2]}/{name}.lmp", 'wb').write(w[p:p + sz])
PY
for d in DEMO1 DEMO2 DEMO3 DEMO4; do
  mkdir -p "$W/$d" && cd "$W/$d" && rm -f ./*.bmp
  tics=$(( ($(stat -c %s "$W/$d.lmp") - 14) / 4 ))
  timeout 900 "$APP" "$WAD" "$W/$d.lmp" 2> messages; s=$?
  echo "$d tics_in_demo=$tics exit=$s $(tr -d '\n' < messages)"
  [ "$s" -eq 255 ] && grep -q "timed $tics gametics" messages || bad=1
done
exit $bad
