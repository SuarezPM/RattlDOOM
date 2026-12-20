#!/bin/bash
# RL-T004: run Anthropic's doom oracle natively and unmodified (inside `lab run --trust untrusted`, no network),
# then copy the 70 frames and the BMP header into oracle/.
set -euo pipefail
EX=/home/thelinconx/Proyectos/project_rattle/rattle/x86-model/x86-examples
OUT=/home/thelinconx/Proyectos/project_rattle/workspaces/rattloom/oracle
export PATH=/home/thelinconx/.elan/bin:/usr/bin ELAN_HOME=/home/thelinconx/.elan NATIVE=1 HOME=/work
cd "$EX/doom"
./run.sh </dev/null | tee /work/run.out
mkdir -p "$OUT/frames"
cp work/out/{1..70}.bmp "$OUT/frames/"
head -c 54 work/out/1.bmp > "$OUT/bmp_header.bin"
(cd "$OUT/frames" && cat ?.bmp ??.bmp | sha256sum) | tee "$OUT/frames.sha256"
cp work/output "$OUT/expected-match.txt"
