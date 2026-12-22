#!/bin/bash
# RL-T042: run the instrumented Chocolate Doom 3.1.1 (work/choco-instr4, logging-only patch) on one whole demo lump of
# freedoom1.wad, natively, with run.sh's environment and config. Writes into OUT: trace.jsonl (+ .tics.jsonl, .setup.json,
# .vbuf), frames.sha256 (one line per frame: index sha256), messages, status. BMPs are hashed and deleted.
# STATE_ONLY=RL=1 saves no BMP (frames.sha256 stays empty): much faster when only the state is compared.
# KEEP=1 keeps the BMPs in OUT/bmp/N.bmp (SDL frame order).
# Usage: [setarch -R] tools/oracle/full_demo.sh DEMO1|DEMO2|DEMO3|DEMO4|FILE.lmp OUT [BIN]
# Run under `setarch -R` (ASLR off) for an address-independent run: with ASLR, a few frames change by 1–2 pixels
# between runs (notes/FINDINGS.md F-10).
set -euo pipefail
. "$(dirname "$0")/../env.sh"
D=$1; [ -f "$D" ] && D=$(cd "$(dirname "$D")" && pwd)/$(basename "$D"); OUT=$2; BIN=${3:-$rl/work/choco-instr6/chocolate-doom}
DOOM=$RATTLE_ROOT/x86-model/x86-examples/doom
rm -rf "$OUT" && mkdir -p "$OUT/run" && cd "$OUT/run"
if [ -f "$D" ]; then cp "$D" demo.lmp; else python3 -I - "$WAD" "$D" <<'PY'
import struct, sys
w = open(sys.argv[1], 'rb').read(); n, off = struct.unpack('<II', w[4:12])
for i in range(n):
    p, sz, name = struct.unpack('<II8s', w[off + 16 * i:off + 16 * i + 16])
    if name.rstrip(b'\0').decode() == sys.argv[2]: open('demo.lmp', 'wb').write(w[p:p + sz])
PY
fi
status=0
env -i HOME=. SDL_VIDEODRIVER=offscreen ${STATE_ONLY:-SDL_VIDEO_OFFSCREEN_SAVE_FRAMES=1} SDL_FRAMEBUFFER_ACCELERATION=0 SDL_NO_SIGNAL_HANDLERS=1 \
  RL_TRACE="$OUT/trace.jsonl" ${RL_KEYS:+RL_KEYS=$RL_KEYS} ${RL_TRACE_MOBJS:+RL_TRACE_MOBJS=$RL_TRACE_MOBJS} \
  "$BIN" -iwad "$WAD" -mmap -nosound -nogui -geometry 320x200 -config "$DOOM/doom.cfg" -extraconfig "$DOOM/doom.cfg" -timedemo demo \
  > "$OUT/messages" 2>&1 || status=$?
echo "$status" > "$OUT/status"
{ ls SDL_window* 2>/dev/null || true; } | sort -V | nl -w1 -s' ' | while read -r i f; do printf '%s %s\n' "$i" "$(sha256sum < "$f" | cut -c1-64)"; done > "$OUT/frames.sha256"
if [ -n "${KEEP:-}" ]; then mkdir -p "$OUT/bmp"; ls SDL_window* | sort -V | nl -w1 -s' ' | while read -r i f; do mv "$f" "$OUT/bmp/$i.bmp"; done; fi
cd "$OUT" && rm -rf run
echo "$D exit $status, $(wc -l < frames.sha256) frames, $(grep -c '"k":"tic"' trace.jsonl) tic records; $(grep -a 'timed' messages | tail -1)"
