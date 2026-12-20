#!/bin/bash
# RL-T007: run our own Chocolate Doom 3.1.1 build natively with exactly run.sh's environment, config and demo;
# hash the last 70 frames. With RL_TRACE set (instrumented build), also writes oracle/trace.jsonl.
set -euo pipefail
DOOM=/home/thelinconx/Proyectos/project_rattle/rattle/x86-model/x86-examples/doom
BIN=${BIN:-/home/thelinconx/Proyectos/project_rattle/workspaces/rattloom/work/choco/chocolate-doom}
wad=$DOOM/work/root/usr/share/games/doom/freedoom1.wad
frames=70
cd /work && rm -rf out && mkdir out && cd out
set +o pipefail
{ tail -c +10629037 "$wad" | head -c $((13 + 4 * (frames + 1))); printf '\200'; } > demo.lmp
set -o pipefail
status=0
env -i HOME=. SDL_VIDEODRIVER=offscreen SDL_VIDEO_OFFSCREEN_SAVE_FRAMES=1 SDL_FRAMEBUFFER_ACCELERATION=0 SDL_NO_SIGNAL_HANDLERS=1 \
  ${RL_TRACE:+RL_TRACE=$RL_TRACE} \
  "$BIN" -iwad "$wad" -mmap -nosound -nogui -geometry 320x200 -config "$DOOM/doom.cfg" -extraconfig "$DOOM/doom.cfg" -timedemo demo \
  > messages 2>&1 || status=$?
n=0
for f in $(printf '%s\n' SDL_window* | tail -n $frames); do mv "$f" $((n += 1)).bmp; done
cat ./?.bmp ./??.bmp | sha256sum
echo "exit status $status"
