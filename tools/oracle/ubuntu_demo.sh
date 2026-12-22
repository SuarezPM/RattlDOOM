#!/bin/bash
# RL-T042: Ubuntu's Chocolate Doom 3.1.1 (the binary of Rattle's x86-examples/doom, with -mmap, which our CMake builds
# lack: no HAVE_MMAP) on a whole demo lump, natively, with run.sh's environment. Writes OUT/frames.sha256 and OUT/bmp/.
# Downloaded code: run it inside `lab run --trust untrusted`. Usage: tools/oracle/ubuntu_demo.sh DEMOn|FILE.lmp OUT
set -euo pipefail
. "$(dirname "$0")/../env.sh"
D=$1; [ -f "$D" ] && D=$(cd "$(dirname "$D")" && pwd)/$(basename "$D"); OUT=$2
DOOM=$RATTLE_ROOT/x86-model/x86-examples/doom; ROOT=$DOOM/work/root; LIBS=$ROOT/usr/lib/x86_64-linux-gnu
rm -rf "$OUT" && mkdir -p "$OUT/run" "$OUT/bmp" && cd "$OUT/run"
if [ -f "$D" ]; then cp "$D" demo.lmp; else python3 -I - "$WAD" "$D" <<'PY'
import struct, sys
w = open(sys.argv[1], 'rb').read(); n, off = struct.unpack('<II', w[4:12])
for i in range(n):
    p, sz, name = struct.unpack('<II8s', w[off + 16 * i:off + 16 * i + 16])
    if name.rstrip(b'\0').decode() == sys.argv[2]: open('demo.lmp', 'wb').write(w[p:p + sz])
PY
fi
status=0
env -i HOME=. SDL_VIDEODRIVER=offscreen SDL_VIDEO_OFFSCREEN_SAVE_FRAMES=1 SDL_FRAMEBUFFER_ACCELERATION=0 SDL_NO_SIGNAL_HANDLERS=1 \
  "$LIBS/ld-linux-x86-64.so.2" --inhibit-cache --library-path "$LIBS" "$ROOT/usr/games/chocolate-doom" \
  -iwad "$WAD" -mmap -nosound -nogui -geometry 320x200 -config "$DOOM/doom.cfg" -extraconfig "$DOOM/doom.cfg" -timedemo demo \
  > "$OUT/messages" 2>&1 || status=$?
echo "$status" > "$OUT/status"
ls SDL_window* | sort -V | nl -w1 -s' ' | while read -r i f; do printf '%s %s\n' "$i" "$(sha256sum < "$f" | cut -c1-64)"; mv "$f" "$OUT/bmp/$i.bmp"; done > "$OUT/frames.sha256"
cd "$OUT" && rm -rf run
echo "$D exit $status, $(wc -l < frames.sha256) frames; $(grep -a timed messages | tail -1)"
