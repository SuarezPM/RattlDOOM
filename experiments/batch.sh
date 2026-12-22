#!/bin/bash
# Runs a grid of agents, JOBS at a time. Finished runs are skipped, so it can be started again.
# Usage: batch.sh OUT "TASKS" "CONDITIONS" "MODELS" "REPS"
cd "$(dirname "$0")"; mkdir -p "$1"; export OUT=$1
for r in $5; do for m in $4; do for c in $3; do for t in $2; do
  case $c.$t in contract.all|spec.all|contract.draw_column|contract.clip_solid|contract.make_spans|spec.draw_column|spec.clip_solid|spec.make_spans) continue;; esac
  echo "$t $c $m $r"; done; done; done; done | xargs -P "${JOBS:-8}" -L 1 sh -c 'python3 run.py "$OUT" "$@" >> "$OUT/log.txt" 2>> "$OUT/err.txt" || echo "FAILED $*" >> "$OUT/log.txt"' _
echo "batch done $1" >> "$1/log.txt"
