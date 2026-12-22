#!/bin/bash
# The comparisons added for M2 must refuse planted defects, and accept the unchanged program (last line of each pair).
cd "$(dirname "$0")/../.."; . tools/env.sh; T=$(mktemp -d); st=0
no() { if "$@" > $T/o 2>&1; then echo "NOT REFUSED: $name"; st=1; else echo "refused: $name | $(grep -hE 'DIFFER|over the limit|frames equal' $T/o | tail -1 | cut -c1-110)"; fi; }
yes_() { if "$@" > $T/o 2>&1; then echo "accepted: $name"; else echo "WRONGLY REFUSED: $name"; st=1; fi; }
B=${RL_LIVE:-$rl/../lab/scratch/rl-live}/bin/rattlive.unproved; M="${RL_LIVE:-$rl/../lab/scratch/rl-live}/menu.lmp ${RL_LIVE:-$rl/../lab/scratch/rl-live}/menu.oracle/trace.jsonl.vbuf ${RL_LIVE:-$rl/../lab/scratch/rl-live}/menu.plain/trace.jsonl.vbuf"
name='menu: one key fewer (the cursor is one item off)'; no python3 tools/live/menu_test.py $B $WAD $M 50:27,70:173,80:13,95:175,110:13,125:175,135:175,150:13,170:110,190:27,200:113,210:13,230:110,240:27,256:13,280:110,300:27,305:108,310:127,320:27 400
name='menu: unchanged'; yes_ python3 tools/live/menu_test.py $B $WAD $M 50:27,60:175,70:173,80:13,95:175,110:13,125:175,135:175,150:13,170:110,190:27,200:113,210:13,230:110,240:27,256:13,280:110,300:27,305:108,310:127,320:27 400
# A program that alters its output: one 3x3 block of pixels in one intermission frame; one ticcmd changed in the input.
cat > $T/block.py <<'P'
import subprocess,sys
o=bytearray(subprocess.run(['${RL_LIVE:-$rl/../lab/scratch/rl-live}/bin/rattlive.unproved']+sys.argv[1:],input=sys.stdin.buffer.read(),stdout=subprocess.PIPE).stdout)
F=768+64000+24
for i in range(len(o)//F):
    if o[i*F+64768+16]==1:
        for y in range(3):
            for x in range(3): o[i*F+768+(50+y)*320+60+x]^=255
        break
sys.stdout.buffer.write(o)
P
printf '#!/bin/bash\nexec python3 %s/block.py "$@"\n' $T > $T/block; chmod +x $T/block; export WAD=${RL_LIVE:-$rl/../lab/scratch/rl-live}/wad52/freedoom1.wad; b=${RL_LIVE:-$rl/../lab/scratch/rl-live}/fin-e1x
SDL_VIDEODRIVER=dummy ${RL_LIVE:-$rl/../lab/scratch/rl-live}/shim $B $WAD $b.lmp -bot 77 600 -skill 2 -episode 1 -map 7 >/dev/null 2>&1; STATE_ONLY=RL=1 setarch -R tools/oracle/full_demo.sh $b.lmp $b.oracle >/dev/null 2>&1
name='frames: nine pixels in one intermission frame'; no python3 tools/live/vbuf_diff.py $T/block $WAD $b.lmp $b.oracle
name='frames: unchanged'; yes_ python3 tools/live/vbuf_diff.py $B $WAD $b.lmp $b.oracle
python3 - $b.lmp $T/one.lmp <<'P'
import sys
d=bytearray(open(sys.argv[1],'rb').read()); d[13+4*10+2]^=1; open(sys.argv[2],'wb').write(d)
P
name='state: one turn by one unit at tic 10'; no tools/vectors/demo_diff.sh $b.pd $T/one.lmp $b.oracle
name='state: unchanged'; yes_ tools/vectors/demo_diff.sh $b.pd $b.lmp $b.oracle
rm -rf $T; exit $st
