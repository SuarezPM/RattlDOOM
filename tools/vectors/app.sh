#!/bin/bash
# RL-T020 Verify: run the proved app on run.sh's demo (71 tics + end marker) and hash the 70 frames as run.sh does.
# Usage: [METRICS=FILE] tools/vectors/app.sh WORKDIR [APP]
set -uo pipefail
proj=/home/thelinconx/Proyectos/project_rattle; rl=$proj/workspaces/rattloom
W=$1; APP=${2:-$rl/bazel-bin/crates/app/app}
wad=$proj/rattle/x86-model/x86-examples/doom/work/root/usr/share/games/doom/freedoom1.wad
rm -rf "$W" && mkdir -p "$W/out" && cd "$W/out"
{ tail -c +10629037 "$wad" | head -c $((13 + 4 * 71)); printf '\200'; } > demo.lmp
status=0
"$APP" "$wad" demo.lmp 2> messages || status=$?
cat messages
h=$(cat ./?.bmp ./??.bmp | sha256sum | cut -c1-64)
echo "$h  -"
echo "exit status $status"
# Measured by this run, for `lab run --metric-file` (gate G4); the script exits with the app's own status.
if [ -n "${METRICS:-}" ]; then printf 'frames_sha256=%s\nframes=%s\n' "$h" "$(ls ./*.bmp | wc -l)" > "$METRICS"; fi
exit $status
