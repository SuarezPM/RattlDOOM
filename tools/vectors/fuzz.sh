#!/bin/bash
# RL-T028: build tools/vectors/fuzzmain.rt (unproved driver) over the port's crates into WORKDIR/fuzzmain.
# Usage: tools/vectors/fuzz.sh WORKDIR   (then: python3 tools/fuzz_maps.py WORKDIR N SEED, sandboxed)
set -euo pipefail
proj=/home/thelinconx/Proyectos/project_rattle; rl=$proj/workspaces/rattloom; here=$rl/tools/vectors
W=$1; mkdir -p $W; cd $W
R=$proj/rattle/rattle; B=$R/bazel-bin/library; args=(); earlier=""
for c in core os access heap global alloc std; do args+=("$c=$B/$c/$c.rti$earlier"); earlier="$earlier,$c"; done
"$R/build/rattle" build --crate-name fuzzmain --output fuzzmain --unproved --library-crates core,os,access,heap,global,alloc,std "${args[@]}" \
  "fixed=$rl/crates/fixed/src/lib.rt$earlier" "wad=$rl/crates/wad/src/lib.rt$earlier" "level=$rl/crates/level/src/lib.rt$earlier,fixed,wad" \
  "tables=$rl/crates/tables/src/lib.rt$earlier" "random=$rl/crates/random/src/lib.rt$earlier,tables" "info=$rl/crates/info/src/lib.rt$earlier" \
  "thinkers=$rl/crates/thinkers/src/lib.rt$earlier" "world=$rl/crates/world/src/lib.rt$earlier,fixed,info,level,random,thinkers,wad" \
  "play=$rl/crates/play/src/lib.rt$earlier,fixed,info,level,random,tables,thinkers,wad,world" \
  "game=$rl/crates/game/src/lib.rt$earlier,play,wad" \
  "render=$rl/crates/render/src/lib.rt$earlier,fixed,info,level,tables,wad,world" \
  "hud=$rl/crates/hud/src/lib.rt$earlier,render,wad" \
  "fuzzmain=$here/fuzzmain.rt$earlier,game,level,play,wad,world,thinkers,render,hud"
wadfile=$proj/rattle/x86-model/x86-examples/doom/work/root/usr/share/games/doom/freedoom1.wad
# run.sh's demo (71 tics and the end marker), with its map byte set to E1M1.
python3 -I -c '
import sys
w=open(sys.argv[1],"rb").read(); d=bytearray(w[10629036:10629036+13+4*71]+b"\x80"); d[2]=1; d[3]=1
open("demo.lmp","wb").write(d)' "$wadfile"
echo built
