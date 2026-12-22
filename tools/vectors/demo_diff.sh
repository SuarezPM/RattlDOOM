#!/bin/bash
# RL-T043: build tools/vectors/playmain.rt (unproved driver) over crates/play, run a whole demo lump of freedoom1.wad,
# and compare each tic with the full-demo oracle of tools/oracle/full_demo.sh (ORACLE/trace.jsonl, .tics.jsonl).
# Prints the first divergence per field and the first unsupported action. Usage: tools/vectors/demo_diff.sh WORKDIR DEMOn|FILE.lmp ORACLE [TICS]
set -euo pipefail
. "$(dirname "$0")/../env.sh"; here=$rl/tools/vectors
W=$1; D=$2; [ -f "$D" ] && D=$(cd "$(dirname "$D")" && pwd)/$(basename "$D"); O=$(cd "$3" && pwd); N=${4:-$(grep -c '"k":"tic"' "$O/trace.jsonl")}; mkdir -p $W; cd $W
R=$RATTLE_ROOT/rattle; B=$R/bazel-bin/library; args=(); earlier=""
for c in core os access heap global alloc std; do args+=("$c=$B/$c/$c.rti$earlier"); earlier="$earlier,$c"; done
"$R/build/rattle" build --crate-name playmain --output playmain --unproved --library-crates core,os,access,heap,global,alloc,std "${args[@]}" \
  "fixed=$rl/crates/fixed/src/lib.rt$earlier" "wad=$rl/crates/wad/src/lib.rt$earlier" "level=$rl/crates/level/src/lib.rt$earlier,fixed,wad" \
  "tables=$rl/crates/tables/src/lib.rt$earlier" "random=$rl/crates/random/src/lib.rt$earlier,tables" "info=$rl/crates/info/src/lib.rt$earlier" \
  "thinkers=$rl/crates/thinkers/src/lib.rt$earlier" "world=$rl/crates/world/src/lib.rt$earlier,fixed,info,level,random,thinkers,wad" \
  "play=$rl/crates/play/src/lib.rt$earlier,fixed,info,level,random,tables,thinkers,wad,world" \
  "game=$rl/crates/game/src/lib.rt$earlier,play,wad" \
  "playmain=$here/playmain.rt$earlier,game,level,play,wad,world,thinkers"
wadfile=$WAD
python3 -I -c '
import struct,sys
w=open(sys.argv[1],"rb").read(); n=int(sys.argv[2]); cnt,off=struct.unpack("<II",w[4:12])
for i in range(cnt):
    p,sz,name=struct.unpack("<II8s",w[off+16*i:off+16*i+16])
    if name.rstrip(b"\0").decode()==sys.argv[3]: demo=w[p:p+sz]
import os
if os.path.isfile(sys.argv[3]): demo=open(sys.argv[3],"rb").read()
mw=[int(x) for x in sys.argv[4].split(",")] if len(sys.argv)>4 and sys.argv[4] else [1,0]
sys.stdout.buffer.write(struct.pack("<I",len(w))+w+struct.pack("<I",len(demo))+demo+struct.pack("<I",n)+struct.pack("<II",mw[0],mw[1]))' "$wadfile" "$N" "$D" "${MOBJS:-}" > input.bin
status=0; ./playmain < input.bin > play.got 2> play.err || status=$?
echo "exit status $status; stderr: $(cat play.err)"
python3 -I -c '
import json,sys
allgot=[json.loads(l) for l in open(sys.argv[1])]
got=[g for g in allgot if g["k"]=="tic"]
gf=[(g["index"],g["gametic"]) for g in allgot if g["k"]=="frame"]
of=[(r["index"],r["gametic"]) for r in (json.loads(l) for l in open(sys.argv[2])) if r["k"]=="frame"]
n=len(gf)
print("frames", n, "(gametics of the port\x27s frames equal the oracle\x27s:", [g for _,g in gf]==[g for _,g in of[-n:]] if n else None, ")")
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
    if g["unsupported"] and "unsupported" not in first: first["unsupported"]=(t,g["unsupported"],None)
print("tics", len(got))
state={k:v for k,v in first.items() if not k.startswith("view.")}
for k,(t,a,b) in sorted(first.items(), key=lambda x:x[1][0]):
    print("first diverges", k, "at tic", t, "got", a, "want", b, "(view only: not game state, notes F-7)" if k.startswith("view.") else "")
if len(got)!=int(sys.argv[4]): state["tics"]=(len(got),len(got),int(sys.argv[4])); print("first diverges tics: the port ran", len(got), "of", sys.argv[4])
print("STATE", "EQUAL on all", len(got), "tics" if not state else "DIFFERS")
sys.exit(1 if state else 0)' play.got "$O/trace.jsonl" "$O/trace.jsonl.tics.jsonl" "$N"
