#!/bin/bash
# The sound calls of C on one session. Usage: oracle.sh DEMO.lmp WAD OUT
D=$(realpath "$1"); W=$(realpath "$2"); O=$(realpath -m "$3"); rl=$(cd "$(dirname "$0")/../.." && pwd); C=$rl/../../rattle/x86-model/x86-examples/doom/doom.cfg
d=$(mktemp -d "$rl/work/snd-XXXX"); cp "$D" "$d/demo.lmp"; cd "$d"
env -i HOME=. SDL_VIDEODRIVER=dummy SDL_NO_SIGNAL_HANDLERS=1 RL_SOUND="$O" setarch -R "$rl/work/sound/chocolate-doom" -iwad "$W" -mmap -nosound -nogui -config "$C" -extraconfig "$C" -timedemo demo > "$O.msg" 2>&1
cd "$rl"; rm -r "$d"; grep -a timed "$O.msg"
