#!/bin/bash
# RL-T004: run Anthropic's doom oracle natively and unmodified (inside `lab run --trust untrusted`, no network),
# then copy the 70 frames and the BMP header into oracle/.
set -euo pipefail
. "$(dirname "$0")/../env.sh"
EX=$RATTLE_ROOT/x86-model/x86-examples
OUT=$rl/oracle
export PATH=$HOME/.elan/bin:/usr/bin ELAN_HOME=$HOME/.elan NATIVE=1 HOME=/work
cd "$EX/doom"
./run.sh </dev/null | tee /work/run.out
mkdir -p "$OUT/frames"
cp work/out/{1..70}.bmp "$OUT/frames/"
head -c 54 work/out/1.bmp > "$OUT/bmp_header.bin"
(cd "$OUT/frames" && cat ?.bmp ??.bmp | sha256sum) | tee "$OUT/frames.sha256"
cp work/output "$OUT/expected-match.txt"
