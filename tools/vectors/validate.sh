#!/bin/bash
# RL-T026 Verify: build tools/vectors/validmain.rt (unproved driver) over crates/level; E1M1 must validate and each
# hand-broken copy of E1M1 must be refused with the MapError named in tools/vectors/broken_maps.py.
# Usage: tools/vectors/validate.sh WORKDIR
set -euo pipefail
proj=/home/thelinconx/Proyectos/project_rattle; rl=$proj/workspaces/rattloom; here=$rl/tools/vectors
W=$1; mkdir -p $W; cd $W
R=$proj/rattle/rattle; B=$R/bazel-bin/library; args=(); earlier=""
for c in core os access heap global alloc std; do args+=("$c=$B/$c/$c.rti$earlier"); earlier="$earlier,$c"; done
"$R/build/rattle" build --crate-name validmain --output validmain --unproved --library-crates core,os,access,heap,global,alloc,std "${args[@]}" \
  "fixed=$rl/crates/fixed/src/lib.rt$earlier" "wad=$rl/crates/wad/src/lib.rt$earlier" "level=$rl/crates/level/src/lib.rt$earlier,fixed,wad" \
  "validmain=$here/validmain.rt$earlier,level,wad"
wadfile=$proj/rattle/x86-model/x86-examples/doom/work/root/usr/share/games/doom/freedoom1.wad
python3 -I $here/broken_maps.py "$wadfile" ./validmain
