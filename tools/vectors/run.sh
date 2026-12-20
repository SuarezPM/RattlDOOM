#!/bin/bash
# RL-T010/T011: compare crates/fixed and crates/random with Chocolate Doom 3.1.1's own C on 10^4 pairs and 512+512 draws.
# Usage: tools/vectors/run.sh WORKDIR   (needs the refdata tarball and the library's code artifacts)
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); rl=$(cd "$here/../.." && pwd); proj=$(cd "$rl/../.." && pwd)
W=$1; mkdir -p "$W"; cd "$W"
tar xzf "$proj/workspaces/lab/refdata/chocolate-doom/chocolate-doom-3.1.1.tar.gz" --wildcards '*/src/m_fixed.*' '*/src/doom/m_random.*'
src=$W/chocolate-doom-chocolate-doom-3.1.1/src
gcc -O2 -g -I "$here/stub" -I "$src" -I "$src/doom" "$here/harness.c" "$src/m_fixed.c" "$src/doom/m_random.c" -o harness
./harness fixed 10000 20261220 && ./harness random
R=$proj/rattle/rattle; B=$R/bazel-bin/library; args=(); earlier=""
for c in core os access heap global alloc std; do args+=("$c=$B/$c/$c.rti$earlier"); earlier="$earlier,$c"; done
"$R/build/rattle" build --crate-name driver --output driver --unproved --library-crates core,os,access,heap,global,alloc,std "${args[@]}" \
  "tables=$rl/crates/tables/src/lib.rt$earlier" "fixed=$rl/crates/fixed/src/lib.rt$earlier" \
  "random=$rl/crates/random/src/lib.rt$earlier,tables" "driver=$here/main.rt$earlier,fixed,random"
(printf '\x00'; cat pairs.bin) | ./driver > got.bin
printf '\x01' | ./driver > rgot.bin
cmp got.bin expect.bin && echo "fixed: 10000/10000 pairs equal (FixedMul, FixedDiv)"
cmp rgot.bin random.bin && echo "random: 512 P_Random + 512 M_Random equal"
