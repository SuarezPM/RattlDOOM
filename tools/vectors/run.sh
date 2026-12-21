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

# RL-T012: lump table and W_CheckNumForName against the unmodified w_wad.c.
wadfile=${WAD:-$proj/rattle/x86-model/x86-examples/doom/work/root/usr/share/games/doom/freedoom1.wad}
tar xzf "$proj/workspaces/lab/refdata/chocolate-doom/chocolate-doom-3.1.1.tar.gz" --wildcards '*/src/*.h' '*/src/w_wad.c'
gcc -O2 -g -include config.h -I "$here/stubwad" -I "$src" "$here/wadharness.c" "$src/w_wad.c" "$here/stubwad/stubs.c" -o wadharness
"$R/build/rattle" build --crate-name wadmain --output wadmain --unproved --library-crates core,os,access,heap,global,alloc,std "${args[@]}" \
  "wad=$rl/crates/wad/src/lib.rt$earlier" "wadmain=$here/wadmain.rt$earlier,wad"
python3 -I "$here/wad_queries.py" "$wadfile" > queries.txt
./wadharness "$wadfile" < queries.txt > wad.expect
python3 -I -c 'import struct,sys; w=open(sys.argv[1],"rb").read(); sys.stdout.buffer.write(struct.pack("<I",len(w))+w+open(sys.argv[2],"rb").read())' "$wadfile" queries.txt | ./wadmain > wad.got
cmp wad.got wad.expect && echo "wad: $(grep -c '^lump' wad.expect) lumps and $(grep -c '^find' wad.expect) lookups equal"

# RL-T014: thinker-list order from the unmodified p_tick.c functions; crates/thinkers/src/tests.rt asserts the same.
tar xzf "$proj/workspaces/lab/refdata/chocolate-doom/chocolate-doom-3.1.1.tar.gz" --wildcards '*/src/doom/p_tick.c' '*/src/doom/d_think.h'
sed -n '/^void P_InitThinkers/,/^\/\/ P_Ticker/p' "$src/doom/p_tick.c" | grep -v 'P_Ticker' > thinkfns.c
gcc -O2 -I "$src/doom" -I . "$here/thinkharness.c" -o thinkharness
./thinkharness | cmp - "$here/thinkers.expect" && echo "thinkers: order equal to p_tick.c (3 tics)"
