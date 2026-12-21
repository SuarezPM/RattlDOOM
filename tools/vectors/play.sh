#!/bin/bash
# RL-T015+: build tools/vectors/playmain.rt (unproved driver) over crates/play, run the demo for N tics, and compare
# each tic with oracle/trace.jsonl and oracle/tics.jsonl. Usage: tools/vectors/play.sh WORKDIR [TICS]
set -euo pipefail
proj=/home/thelinconx/Proyectos/project_rattle; rl=$proj/workspaces/rattloom; here=$rl/tools/vectors
W=$1; N=${2:-21}; mkdir -p $W; cd $W
R=$proj/rattle/rattle; B=$R/bazel-bin/library; args=(); earlier=""
for c in core os access heap global alloc std; do args+=("$c=$B/$c/$c.rti$earlier"); earlier="$earlier,$c"; done
"$R/build/rattle" build --crate-name playmain --output playmain --unproved --library-crates core,os,access,heap,global,alloc,std "${args[@]}" \
  "fixed=$rl/crates/fixed/src/lib.rt$earlier" "wad=$rl/crates/wad/src/lib.rt$earlier" "level=$rl/crates/level/src/lib.rt$earlier,fixed,wad" \
  "tables=$rl/crates/tables/src/lib.rt$earlier" "random=$rl/crates/random/src/lib.rt$earlier,tables" "info=$rl/crates/info/src/lib.rt$earlier" \
  "thinkers=$rl/crates/thinkers/src/lib.rt$earlier" "world=$rl/crates/world/src/lib.rt$earlier,fixed,info,level,random,thinkers,wad" \
  "play=$rl/crates/play/src/lib.rt$earlier,fixed,info,level,random,tables,thinkers,wad,world" \
  "game=$rl/crates/game/src/lib.rt$earlier,play,wad" \
  "playmain=$here/playmain.rt$earlier,game,level,play,wad,world,thinkers"
wadfile=$proj/rattle/x86-model/x86-examples/doom/work/root/usr/share/games/doom/freedoom1.wad
python3 -I -c '
import struct,sys
w=open(sys.argv[1],"rb").read(); n=int(sys.argv[2])
demo=w[10629036:10629036+13+4*71]+b"\x80"
sys.stdout.buffer.write(struct.pack("<I",len(w))+w+struct.pack("<I",len(demo))+demo+struct.pack("<I",n))' "$wadfile" "$N" > input.bin
status=0; ./playmain < input.bin > play.got 2> play.err || status=$?
echo "exit status $status; stderr: $(cat play.err)"
python3 -I -c '
import json,sys
allgot=[json.loads(l) for l in open(sys.argv[1])]
got=[g for g in allgot if g["k"]=="tic"]
gf=[(g["index"],g["gametic"]) for g in allgot if g["k"]=="frame"]
of=[(r["index"],r["gametic"]) for r in (json.loads(l) for l in open(sys.argv[2])) if r["k"]=="frame"]
n=len(gf)
print("frames", n, "equal" if gf==of[:n] else "DIFFER")
if gf!=of[:n]: sys.exit(1)
trace=[json.loads(l) for l in open(sys.argv[2]) if json.loads(l)["k"]=="tic"]
tics=[json.loads(l) for l in open(sys.argv[3])]
first={}
for g in got:
    t=g["gametic"]; want=dict(trace[t]); want["t"]={k:v for k,v in tics[t].items() if k!="gametic"}
    def flat(d,p=""):
        o={}
        for k,v in d.items():
            if isinstance(v,dict): o.update(flat(v,p+k+"."))
            else: o[p+k]=v
        return o
    fg,fw=flat(g),flat(want)
    for k in fw:
        if fg.get(k)!=fw[k] and k not in first: first[k]=(t,fg.get(k),fw[k])
    if g["unsupported"] and "unsupported" not in first: first["unsupported"]=(t,True,False)
print("tics", len(got))
for k,(t,a,b) in sorted(first.items(), key=lambda x:x[1][0]): print("first diverges", k, "at tic", t, "got", a, "want", b)
sys.exit(1 if first else 0)' play.got $rl/oracle/trace.jsonl $rl/oracle/tics.jsonl
