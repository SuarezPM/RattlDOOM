#!/bin/bash
# RL-T050: sessions played by the pilot (tools/media/pilot.py: it aims, circles and uses every weapon) on a test WAD that
# hands out all weapons at the start (tools/media/arm_wad.py): state against C, 6 at a time.
# Usage: fights.sh WAD TAKES_DIR [PATTERN]
cd "$(dirname "$0")/../.."; . tools/env.sh; export WAD=$(realpath "$1") D=$(realpath "$2"); P=${3:-*}
one() { b=$1; w=$(mktemp -d); STATE_ONLY=RL=1 setarch -R tools/oracle/full_demo.sh $b.lmp $w/o > /dev/null 2>&1
  r=$(tools/vectors/demo_diff.sh $w/d $b.lmp $w/o 2>&1 | grep -v 'view only' | grep 'diverges\|STATE'); n=$(basename $b)
  if echo "$r" | grep -q 'STATE EQUAL on all [1-9][0-9]* tics$'; then echo "ok $n $(echo "$r" | grep -o 'all.*')"; rm -rf $w; else echo "BAD $n $(echo "$r" | grep diverges | sed 's/.* diverges \([^ ]*\) at tic \([0-9]*\) .*/\2 \1/' | sort -n | head -2 | tr '\n' ';')"; rm -rf $w; false; fi; }
export -f one
ls $D/$P.lmp | sed 's/\.lmp$//' | xargs -P 6 -I{} bash -c 'one {}'
