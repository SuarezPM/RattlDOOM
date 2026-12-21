#!/bin/bash
# RL-T013: build tools/vectors/levelmain.rt (unproved driver) over crates/level and compare its fingerprints with oracle/setup.json.
# Usage: tools/vectors/level.sh WORKDIR
set -euo pipefail
proj=/home/thelinconx/Proyectos/project_rattle; rl=$proj/workspaces/rattloom; here=$rl/tools/vectors
W=$1; mkdir -p $W; cd $W
R=$proj/rattle/rattle; B=$R/bazel-bin/library; args=(); earlier=""
for c in core os access heap global alloc std; do args+=("$c=$B/$c/$c.rti$earlier"); earlier="$earlier,$c"; done
"$R/build/rattle" build --crate-name levelmain --output levelmain --unproved --library-crates core,os,access,heap,global,alloc,std "${args[@]}" \
  "fixed=$rl/crates/fixed/src/lib.rt$earlier" "wad=$rl/crates/wad/src/lib.rt$earlier" "level=$rl/crates/level/src/lib.rt$earlier,fixed,wad" \
  "tables=$rl/crates/tables/src/lib.rt$earlier" "random=$rl/crates/random/src/lib.rt$earlier,tables" "info=$rl/crates/info/src/lib.rt$earlier" \
  "thinkers=$rl/crates/thinkers/src/lib.rt$earlier" "world=$rl/crates/world/src/lib.rt$earlier,fixed,info,level,random,thinkers,wad" \
  "render=$rl/crates/render/src/lib.rt$earlier,fixed,level,wad" \
  "levelmain=$here/levelmain.rt$earlier,level,wad,world,thinkers,render"
wadfile=$proj/rattle/x86-model/x86-examples/doom/work/root/usr/share/games/doom/freedoom1.wad
python3 -I -c 'import struct,sys; w=open(sys.argv[1],"rb").read(); sys.stdout.buffer.write(struct.pack("<I",len(w))+w+b"E1M6\n\x02")' "$wadfile" | ./levelmain > level.got
python3 -I -c '
import json,sys
got=json.loads(open(sys.argv[1]).read()); want=json.loads(open(sys.argv[2]).read())
bad=[k for k in got if got[k]!=want.get(k)]
for k in got: print(k, "OK" if got[k]==want.get(k) else "DIFF got=%s want=%s" % (got[k], want.get(k)))
sys.exit(1 if bad else 0)' level.got $rl/oracle/setup.json
