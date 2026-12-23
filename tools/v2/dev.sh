#!/bin/bash
# Quick proof check of one crate: tools/v2/dev.sh CRATE [--only PREFIX]. Full output in work/dev-CRATE.log.
cd "$(dirname "$0")/../.."; c=$1; shift; mkdir -p work
s=$(date +%s); bazel run --ui_event_filters=-info,-stdout --noshow_progress "//crates/$c:$c.dev" -- "$@" > "work/dev-$c.log" 2>&1; e=$?
echo "exit $e, $(($(date +%s) - s)) s, $(grep -c '^error' "work/dev-$c.log") errors"
grep -A3 '^error' "work/dev-$c.log" | cut -c1-400 | head -"${LINES_MAX:-60}"
