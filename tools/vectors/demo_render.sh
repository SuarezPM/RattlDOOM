#!/bin/bash
# RL-T048: build tools/vectors/rendermain.rt (unproved driver) and compare every frame's 320x200 palette-index buffer
# (view, status bar, HUD message) of a whole demo lump with the full-demo oracle's ORACLE/trace.jsonl.vbuf. Per frame:
# differing pixels, and how many of them are not explained by a stray read (a byte the port fetched from outside any
# buffer it models). Usage: tools/vectors/demo_render.sh WORKDIR DEMOn ORACLE [FRAME_TO_DUMP]
set -euo pipefail
. "$(dirname "$0")/../env.sh"; here=$rl/tools/vectors
W=$1; D=$2; O=$(cd "$3" && pwd); DUMP=${4:-0}; mkdir -p $W; cd $W
R=$RATTLE_ROOT/rattle; B=$R/bazel-bin/library; args=(); earlier=""
for c in core os access heap global alloc std; do args+=("$c=$B/$c/$c.rti$earlier"); earlier="$earlier,$c"; done
"$R/build/rattle" build --crate-name rendermain --output rendermain --unproved --library-crates core,os,access,heap,global,alloc,std "${args[@]}" \
  "fixed=$rl/crates/fixed/src/lib.rt$earlier" "wad=$rl/crates/wad/src/lib.rt$earlier" "level=$rl/crates/level/src/lib.rt$earlier,fixed,wad" \
  "tables=$rl/crates/tables/src/lib.rt$earlier" "random=$rl/crates/random/src/lib.rt$earlier,tables" "info=$rl/crates/info/src/lib.rt$earlier" \
  "thinkers=$rl/crates/thinkers/src/lib.rt$earlier" "world=$rl/crates/world/src/lib.rt$earlier,fixed,info,level,random,thinkers,wad" \
  "play=$rl/crates/play/src/lib.rt$earlier,fixed,info,level,random,tables,thinkers,wad,world" \
  "game=$rl/crates/game/src/lib.rt$earlier,play,wad" \
  "render=$rl/crates/render/src/lib.rt$earlier,fixed,info,level,tables,wad,world" \
  "hud=$rl/crates/hud/src/lib.rt$earlier,level,play,render,wad,world" \
  "rendermain=$here/rendermain.rt$earlier,game,level,play,wad,world,thinkers,render,hud"
wadfile=$WAD
python3 -I -c '
import struct,sys
w=open(sys.argv[1],"rb").read(); v=open(sys.argv[2],"rb").read(); cnt,off=struct.unpack("<II",w[4:12])
for i in range(cnt):
    p,sz,name=struct.unpack("<II8s",w[off+16*i:off+16*i+16])
    if name.rstrip(b"\0").decode()==sys.argv[4]: demo=w[p:p+sz]
sys.stdout.buffer.write(struct.pack("<I",len(w))+w+struct.pack("<I",len(demo))+demo+struct.pack("<I",len(v))+v+struct.pack("<I",int(sys.argv[3])))' "$wadfile" "$O/trace.jsonl.vbuf" "$DUMP" "$D" > input.bin
./rendermain < input.bin > render.got 2> frame.raw || true
rm -f input.bin
python3 -I - render.got <<'PY'
import sys
rows = [l.split() for l in open(sys.argv[1]) if l.startswith("frame ")]
diff = [r for r in rows if int(r[3]) > 0]
unex = [r for r in rows if int(r[5]) > 0]
print("frames", len(rows), "with differing pixels", len(diff), "with pixels not explained by a stray read", len(unex))
print("first unexplained (frame, diff, unexplained):", [(int(r[1]), int(r[3]), int(r[5])) for r in unex[:15]])
sys.exit(1 if unex else 0)
PY
