#!/bin/bash
# RL-T018: build tools/vectors/rendermain.rt (unproved driver) over crates/render and compare each frame's 320x168
# view window with oracle/trace.jsonl.vbuf. Usage: tools/vectors/render.sh WORKDIR [FRAME_TO_DUMP]
set -euo pipefail
proj=/home/thelinconx/Proyectos/project_rattle; rl=$proj/workspaces/rattloom; here=$rl/tools/vectors
W=$1; DUMP=${2:-0}; mkdir -p $W; cd $W
R=$proj/rattle/rattle; B=$R/bazel-bin/library; args=(); earlier=""
for c in core os access heap global alloc std; do args+=("$c=$B/$c/$c.rti$earlier"); earlier="$earlier,$c"; done
"$R/build/rattle" build --crate-name rendermain --output rendermain --unproved --library-crates core,os,access,heap,global,alloc,std "${args[@]}" \
  "fixed=$rl/crates/fixed/src/lib.rt$earlier" "wad=$rl/crates/wad/src/lib.rt$earlier" "level=$rl/crates/level/src/lib.rt$earlier,fixed,wad" \
  "tables=$rl/crates/tables/src/lib.rt$earlier" "random=$rl/crates/random/src/lib.rt$earlier,tables" "info=$rl/crates/info/src/lib.rt$earlier" \
  "thinkers=$rl/crates/thinkers/src/lib.rt$earlier" "world=$rl/crates/world/src/lib.rt$earlier,fixed,info,level,random,thinkers,wad" \
  "play=$rl/crates/play/src/lib.rt$earlier,fixed,info,level,random,tables,thinkers,wad,world" \
  "game=$rl/crates/game/src/lib.rt$earlier,play,wad" \
  "render=$rl/crates/render/src/lib.rt$earlier,fixed,info,level,tables,wad,world" \
  "hud=$rl/crates/hud/src/lib.rt$earlier,render,wad" \
  "rendermain=$here/rendermain.rt$earlier,game,level,play,wad,world,thinkers,render,hud"
wadfile=$proj/rattle/x86-model/x86-examples/doom/work/root/usr/share/games/doom/freedoom1.wad
python3 -I -c '
import struct,sys
w=open(sys.argv[1],"rb").read(); v=open(sys.argv[2],"rb").read()
demo=w[10629036:10629036+13+4*71]+b"\x80"
sys.stdout.buffer.write(struct.pack("<I",len(w))+w+struct.pack("<I",len(demo))+demo+struct.pack("<I",len(v))+v+struct.pack("<I",int(sys.argv[3])))' "$wadfile" $rl/oracle/trace.jsonl.vbuf "$DUMP" > input.bin
./rendermain < input.bin > render.got 2> frame.raw
cat render.got
