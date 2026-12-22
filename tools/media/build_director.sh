#!/bin/bash
# Builds tools/media/director.rt (no proofs) into OUT, as tools/vectors/demo_diff.sh builds its driver. Usage: build_director.sh OUT
set -euo pipefail
. "$(dirname "$0")/../env.sh"; out=$(realpath -m "$1"); mkdir -p "$out"; cd "$out"
R=$RATTLE_ROOT/rattle; B=$R/bazel-bin/library; args=(); e=""
for c in core os access heap global alloc std; do args+=("$c=$B/$c/$c.rti$e"); e="$e,$c"; done
s() { echo "$1=$rl/crates/$1/src/lib.rt$e$2"; }
"$R/build/rattle" build --crate-name director --output director --unproved --library-crates core,os,access,heap,global,alloc,std "${args[@]}" \
  "$(s fixed "")" "$(s wad "")" "$(s level ,fixed,wad)" "$(s tables "")" "$(s random ,tables)" "$(s info "")" "$(s thinkers "")" \
  "$(s world ,fixed,info,level,random,thinkers,wad)" "$(s play ,fixed,info,level,random,tables,thinkers,wad,world)" "$(s game ,play,wad)" \
  "director=$rl/tools/media/director.rt$e,game,level,play,wad,world,thinkers"
