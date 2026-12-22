#!/bin/bash
# E6: scope_batch.sh OUT "REPS"
cd "$(dirname "$0")"; export OUT=$1; mkdir -p $OUT
for r in $2; do for m in opus sonnet haiku; do for v in plain review; do for l in rust rattle; do echo "$l $m $v $r"; done; done; done; done | xargs -P "${JOBS:-6}" -L 1 sh -c 'python3 scope.py "$OUT" "$@" >> "$OUT/log.txt" 2>> "$OUT/err.txt" || echo "FAILED $*" >> "$OUT/log.txt"' _
