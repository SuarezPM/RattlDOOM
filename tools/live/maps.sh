#!/bin/bash
# RL-T050: a seeded bot session on every map of the four episodes (skills 1-5 in turn), state against C, 4 at a time.
# Usage: maps.sh TICS SEEDBASE [SKILL]
cd "$(dirname "$0")/../.."; . tools/env.sh; export WAD T=$1 SB=$2 SK=${3:-} L=${RL_LIVE:-$rl/../lab/scratch/rl-live}
one() { e=$1; m=$2; n=$(( (e-1)*9+m )); sk=${SK:-$(( n%5+1 ))}; b=$L/maps/E${e}M$m-s$sk-$SB
  SDL_VIDEODRIVER=dummy timeout 60 $L/shim $L/bin/rattlive.unproved $WAD $b.lmp -bot $((SB+n)) $T -skill $sk -episode $e -map $m > $b.shim 2>&1
  STATE_ONLY=RL=1 setarch -R tools/oracle/full_demo.sh $b.lmp $b.oracle > $b.log 2>&1
  r=$(tools/vectors/demo_diff.sh $b.diff $b.lmp $b.oracle 2>&1 | grep -v 'view only' | grep 'diverges\|STATE\|unsupp'); 
  if echo "$r" | grep -q 'STATE EQUAL on all [0-9]* tics$'; then echo "ok E${e}M$m skill $sk: $(echo "$r" | grep -o 'all.*')"; rm -rf $b.oracle $b.diff; else echo "BAD E${e}M$m skill $sk $(tail -c 100 $b.shim | tr '\n' ' ')"; echo "$r" | sort -t' ' -k6 | head -40 > $b.bad; false; fi; }
export -f one
for e in 1 2 3 4; do for m in 1 2 3 4 5 6 7 8 9; do echo $e $m; done; done | xargs -P 4 -L1 bash -c 'one $0 $1'
