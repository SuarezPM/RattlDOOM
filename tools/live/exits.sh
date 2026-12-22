#!/bin/bash
# RL-T050: a seeded bot on every map of a test WAD full of exit lines (tools/live/exit_wad.py), so that it goes through
# exits, intermissions and episode ends: state and every frame against C, 10 at a time (C sleeps through each wipe, so most of the time is idle).
# Usage: exits.sh SPECIAL(52|124) TICS SEEDBASE
cd "$(dirname "$0")/../.."; . tools/env.sh; export S=$1 T=$2 SB=$3 L=${RL_LIVE:-$rl/../lab/scratch/rl-live}; export WAD=$L/wad$S/freedoom1.wad; mkdir -p $L/exits
one() { e=$1; m=$2; n=$(( (e-1)*9+m )); sk=$(( n%5+1 )); b=$L/exits/E${e}M$m-$S-$SB
  SDL_VIDEODRIVER=dummy timeout 60 $L/shim $L/bin/rattlive.unproved $WAD $b.lmp -bot $((SB+n)) $T -skill $sk -episode $e -map $m > /dev/null 2>&1
  STATE_ONLY=RL=1 setarch -R tools/oracle/full_demo.sh $b.lmp $b.oracle > /dev/null 2>&1
  r=$(tools/vectors/demo_diff.sh $b.diff $b.lmp $b.oracle 2>&1 | grep -v 'view only' | grep 'diverges\|STATE'); f=$(python3 tools/live/vbuf_diff.py $L/bin/rattlive.unproved $WAD $b.lmp $b.oracle 2>&1 | tail -1); fs=${PIPESTATUS[0]}
  v=$(python3 -c "
import json,sys
p=None; o=[]
for l in open(sys.argv[1]):
    r=json.loads(l); k=(r['gamestate'],r['gamemap'])
    if k!=p: o.append('.IF'[k[0]] if k[0] else str(k[1]))
    p=k
print(''.join(o))" $b.oracle/trace.jsonl.tics.jsonl)
  if echo "$r" | grep -q "STATE EQUAL on all $T tics\$" && echo "$f" | grep -q 'over the limit: 0 \['; then echo "ok E${e}M$m skill $sk [$v] $f"; rm -rf $b.oracle $b.diff
  else echo "BAD E${e}M$m skill $sk [$v] $f"; echo "$r" | sort -t' ' -k6 | head -40 > $b.bad; rm -f $b.oracle/*.vbuf; false; fi; }
export -f one
for e in 1 2 3 4; do for m in 1 2 3 4 5 6 7 8 9; do echo $e $m; done; done | xargs -P 10 -L1 bash -c 'one $0 $1'
