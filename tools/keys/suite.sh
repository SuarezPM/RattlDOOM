#!/bin/bash
# T065 to T067: the map, the menus, sizes of the view, and the cheats against C, frame by frame, in a playing demo.
# Two differences are known and let pass: one frame after the help page closes (104 pixels of the page's foot that C leaves), and one pixel in a frame of a
# small view (an uninitialised composite, F-18). Needs work/keys (build.py) and work/DEMO1.lmp.
cd "$(dirname "$0")/../.."; . tools/env.sh; D=${DEMO:-work/DEMO1.lmp}
f() { n=$1; shift; r=$(python3 tools/keys/frames.py $D $WAD "$@" 2>&1); echo "$n: $(echo "$r" | tail -${LINES_MAX:-1} | tr '\n' ' ')"; echo "$r" | tail -1 | grep -qE ' [01] differ'; }
type_() { python3 -c "
import sys; t=30; o=[]
for w in sys.argv[1].split():
    if w.isdigit(): o.append(f'{t}:{w}'); t+=12; continue
    for c in w: o.append(f'{t}:{ord(c)}'); t+=2
    t+=16
print(','.join(o))" "$1"; }
f map 700 "40:9,120:103,150:45,170:-45,200:61,230:-61,250:109,260:102,265:174,300:-174,305:173,330:-173,335:109,350:48,380:48,400:99,420:102,440:103,460:9,520:9,600:9" & p1=$!
f menus 620 "20:27,40:175,60:13,80:175,90:175,100:175,110:174,120:172,130:175,140:174,150:175,160:13,170:174,180:175,190:172,200:127,210:127,220:175,230:13,250:27,270:27,280:115,290:13,300:97,302:98,304:99,310:127,320:27,330:127,340:114,350:13,370:13,380:113,390:13,420:110,440:187,460:27,480:190,500:27,520:191,540:191,560:194,580:194,600:192,610:27" menu & p2=$!
f sizes 420 "20:45,40:45,60:45,80:45,100:45,120:45,140:45,160:61,180:191,200:45,220:61,240:191,260:61,270:61,280:61,290:61,300:61,310:61,320:61,330:61,350:9,370:9,380:45,400:61" menu & p3=$!
f cheats 800 "$(type_ "iddqd idkfa idbeholdi idbeholdr idbeholdl idbeholda idclip idchoppers idmypos iddqd idfa idmus14 idmus99 idbehold 9 iddt iddt 9 9")" & p4=$!
f questions 500 "20:192,40:98,60:27,80:196,100:110,120:195,140:32,160:193,180:110,200:189,220:27,240:188,260:13,265:104,267:105,270:127,280:27,300:27,320:27,330:110,340:13,350:13,360:175,370:175,400:13,420:110" menu & p5=$!
r=0; for p in $p1 $p2 $p3 $p4 $p5; do wait $p || r=1; done; exit $r
