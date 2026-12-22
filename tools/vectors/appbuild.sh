#!/bin/bash
# Build app/src/main.rt without proofs, straight from the crates (no Bazel), as WORKDIR/rattloom.
# For iterating on game logic and rendering in the light lane; the release binary is still //app:rattloom.
# Usage: tools/vectors/appbuild.sh WORKDIR
set -euo pipefail
. "$(dirname "$0")/../env.sh"
W=$1; mkdir -p "$W"; cd "$W"
R=$RATTLE_ROOT/rattle; B=$R/bazel-bin/library; args=(); earlier=""
for c in core os access heap global alloc std; do args+=("$c=$B/$c/$c.rti$earlier"); earlier="$earlier,$c"; done
"$R/build/rattle" build --crate-name rattloom --output rattloom --unproved --library-crates core,os,access,heap,global,alloc,std "${args[@]}" \
  "fixed=$rl/crates/fixed/src/lib.rt$earlier" "wad=$rl/crates/wad/src/lib.rt$earlier" "level=$rl/crates/level/src/lib.rt$earlier,fixed,wad" \
  "tables=$rl/crates/tables/src/lib.rt$earlier" "random=$rl/crates/random/src/lib.rt$earlier,tables" "info=$rl/crates/info/src/lib.rt$earlier" \
  "thinkers=$rl/crates/thinkers/src/lib.rt$earlier" "world=$rl/crates/world/src/lib.rt$earlier,fixed,info,level,random,thinkers,wad" \
  "play=$rl/crates/play/src/lib.rt$earlier,fixed,info,level,random,tables,thinkers,wad,world" \
  "game=$rl/crates/game/src/lib.rt$earlier,play,wad" \
  "render=$rl/crates/render/src/lib.rt$earlier,fixed,info,level,tables,wad,world" \
  "hud=$rl/crates/hud/src/lib.rt$earlier,level,play,render,wad,world" \
  "frame=$rl/crates/frame/src/lib.rt$earlier" \
  "rattloom=$rl/app/src/main.rt$earlier,frame,game,hud,play,render,wad,world,level,thinkers,fixed,info" >&2
