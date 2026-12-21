# Sourced by the shell tools. Sets:
#   rl           this checkout
#   RATTLE_ROOT  a checkout of github.com/anthropics/rattle (the folder that holds rattle/ and x86-model/);
#                default: ../../rattle from this checkout. Override in the environment.
#   WAD          freedoom1.wad as rattle/x86-model/x86-examples/doom unpacks it (its run.sh fetches it, pinned).
rl=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
RATTLE_ROOT=${RATTLE_ROOT:-$(cd "$rl/../.." && pwd)/rattle}
WAD=${WAD:-$RATTLE_ROOT/x86-model/x86-examples/doom/work/root/usr/share/games/doom/freedoom1.wad}
BAZEL=${BAZEL:-bazel}
