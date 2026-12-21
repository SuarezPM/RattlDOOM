#!/bin/bash
# RL-T034: run the proved rattloom verdict executable on Anthropic's formal x86 model (x86-run, process mode), as
# x86-examples/doom/run.sh runs Chocolate Doom: the same demo (71 tics + end mark), frames written in the box.
# Usage: [METRICS=FILE] tools/model_run.sh OUT [BIN]   — prints the frame hash, the exit status and the step count.
set -uo pipefail
proj=/home/thelinconx/Proyectos/project_rattle; rl=$proj/workspaces/rattloom
OUT=$1; BIN=${2:-$rl/bazel-bin/app/rattloom}
runner=$proj/rattle/x86-model/x86-run/.lake/build/bin/x86-run
wad=$proj/rattle/x86-model/x86-examples/doom/work/root/usr/share/games/doom/freedoom1.wad
rm -rf "$OUT" && mkdir -p "$OUT" && cd "$OUT"
cp "$BIN" ./rattloom
{ tail -c +10629037 "$wad" | head -c $((13 + 4 * 71)); printf '\200'; } > demo.lmp
status=0
env -i "$runner" --count --box "$OUT" ./rattloom "$wad" demo.lmp > stdout.txt 2> stderr.txt || status=$?
cat stdout.txt stderr.txt
h=$(cat ./?.bmp ./??.bmp | sha256sum | cut -c1-64)
steps=$(grep -o 'x86-run: [0-9]* steps' stderr.txt | grep -o '[0-9]*' | tail -1)
echo "$h  -"
echo "exit status $status"
echo "model_steps ${steps:-unknown}"
if [ -n "${METRICS:-}" ]; then printf 'frames_sha256=%s\nframes=%s\nmodel_steps=%s\nmodel_exit=%s\n' "$h" "$(ls ./*.bmp | wc -l)" "${steps:-0}" "$status" > "$METRICS"; fi
exit $status
