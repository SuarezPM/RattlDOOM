#!/bin/bash
# RL-T020 Verify: run the proved app on run.sh's demo (71 tics + end marker) and hash the 70 frames as run.sh does.
# Usage: tools/vectors/app.sh WORKDIR [APP]
set -uo pipefail
proj=/home/thelinconx/Proyectos/project_rattle; rl=$proj/workspaces/rattloom
W=$1; APP=${2:-$rl/bazel-bin/crates/app/app}
wad=$proj/rattle/x86-model/x86-examples/doom/work/root/usr/share/games/doom/freedoom1.wad
rm -rf "$W" && mkdir -p "$W/out" && cd "$W/out"
{ tail -c +10629037 "$wad" | head -c $((13 + 4 * 71)); printf '\200'; } > demo.lmp
status=0
"$APP" "$wad" demo.lmp 2> messages || status=$?
cat messages
cat ./?.bmp ./??.bmp | sha256sum
echo "exit status $status"
