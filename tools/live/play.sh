#!/bin/bash
# RL-T050: play Freedoom: Phase 1 in a window with the proved binary. The session is saved as a demo that Chocolate
# Doom replays (-playdemo). Usage: tools/live/play.sh [-skill 1..5] [-episode E] [-map M] [-scale K] [-nosound]
# Saved games (doomsav0.dsg to doomsav5.dsg, Doom's own format) go to $SAVES, or beside the sessions.
# Without options it starts at the title and its demos: any key opens the menu.
# Keys: arrows move and turn, Shift runs, Alt strafes, comma/period side-step, Ctrl fires, Space opens doors and
# presses switches, 1-7 choose a weapon, Tab opens the map, Esc the menu (the game waits); F1 to F11, - and = as in Doom.
set -euo pipefail
. "$(dirname "$0")/../env.sh"
lab=$rl/../lab   # the authors' working tree; elsewhere: bazel from PATH, sessions in work/sessions
if [ -x "$lab/toolchain/bin/bazel" ]; then [ -x "$BAZEL" ] || BAZEL=$lab/toolchain/bin/bazel; fi
out=${SESSIONS:-$rl/work/sessions}; [ -z "${SESSIONS:-}" ] && [ -d "$lab/scratch/rl-live" ] && out=$lab/scratch/rl-live/sessions
mkdir -p "$out"
(cd "$rl" && "$BAZEL" --host_jvm_args=-Xmx3g build //live:rattlive 2>&1 | tail -1)
cc -O2 -Wall -o "$out/shim" "$rl/tools/live/shim.c" $(pkg-config --cflags --libs sdl2) -lm
lmp=$out/$(date +%Y%m%d-%H%M%S).lmp
"$out/shim" "$rl/bazel-bin/live/rattlive" "$WAD" "$lmp" -savedir "${SAVES:-$out}" "$@"
