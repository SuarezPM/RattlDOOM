#!/bin/bash
# RL-T005: build Chocolate Doom 3.1.1 from the pinned tag tarball (+ instrument.patch when present). Runs inside bwrap, offline.
set -euo pipefail
. "$(dirname "$0")/../env.sh"
SRC_TGZ=${CHOCO_TGZ:?set CHOCO_TGZ to chocolate-doom-3.1.1.tar.gz}
WANT=1edcc41254bdc194beb0d33e267fae306556c4d24110a1d3d3f865717f25da23   # tag chocolate-doom-3.1.1 = 410d9685
PATCH=$rl/tools/oracle/instrument.patch
OUT=${1:-$rl/work/choco-instr}
echo "$WANT  $SRC_TGZ" | sha256sum -c --quiet
rm -rf /work/src && mkdir -p /work/src && tar -xzf "$SRC_TGZ" -C /work/src --strip-components=1
cd /work/src
[ "${2:-}" = plain ] || patch -p1 < "$PATCH"
# menukeys: also tools/oracle/menukeys.patch (RL_KEYS posts key presses; for the menu oracle only).
[ "${2:-}" != menukeys ] || patch -p1 < "$rl/tools/oracle/menukeys.patch"
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_FLAGS="-O2 -g" > /work/cmake.log
cmake --build build -j8 > /work/build.log
mkdir -p "$OUT" && cp build/src/chocolate-doom "$OUT/"
"$OUT/chocolate-doom" --version 2>&1 | head -2 || true
