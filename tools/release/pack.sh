#!/bin/bash
# Makes the download: tools/release/pack.sh OUT. The game is the proved binary of //live:rattlive; Freedoom is the pinned one of the tests.
set -euo pipefail
. "$(dirname "$0")/../env.sh"
here=$rl/tools/release out=$(realpath -m "$1") n=rattldoom-linux-x86_64
[ ! -e "$out/$n" ] || { echo "$out/$n exists" >&2; exit 1; }
[ -z "$(git -C "$rl" status --porcelain -- crates live tools/live)" ] || { echo "uncommitted changes in the game" >&2; exit 1; }
[ -x "$rl/../lab/toolchain/bin/bazel" ] && BAZEL=$rl/../lab/toolchain/bin/bazel
(cd "$rl" && "$BAZEL" --host_jvm_args=-Xmx3g build //live:rattlive 2>&1 | tail -1)
echo "c565b5aee32a1821a4aff42439254eb6ed3a9abc011b8725bcd30c5071a387c8  $WAD" | sha256sum -c --quiet
docker build -q -t rattldoom-shim "$here" >/dev/null
d=$out/$n; mkdir -p "$d/lib" "$d/licenses"
docker run --rm --user "$(id -u):$(id -g)" -v "$rl/tools/live:/s:ro" -v "$d/lib:/o" rattldoom-shim sh -c 'cc -O2 -Wall -s -o /o/shim /s/shim.c $(pkg-config --cflags --static --libs sdl2) -lm && cp /sdl/LICENSE.txt /o/SDL.txt'
mv "$d/lib/SDL.txt" "$d/licenses/"
install -m755 "$rl/bazel-bin/live/rattlive" "$d/lib/rattlive"
install -m644 "$WAD" "$d/lib/freedoom1.wad"
install -m644 "$(dirname "$WAD")/../../doc/freedoom/copyright" "$d/licenses/Freedoom.txt"
install -m644 "$rl/LICENSE" "$d/licenses/RattlDOOM.txt"; install -m644 "$rl/NOTICE" "$d/licenses/NOTICE.txt"
install -m755 "$here/rattldoom" "$d/rattldoom"
c=$(git -C "$rl" log -1 --format=%H -- crates live tools/live); sed "s/@COMMIT@/$c/; s/@SDL@/2.32.10/" "$here/README.txt" >"$d/README.txt"
! grep -rlaF "$HOME" "$d" || { echo "paths of this machine" >&2; exit 1; }
tar -C "$out" --sort=name --owner=0 --group=0 --numeric-owner --mtime=@"$(git -C "$rl" log -1 --format=%ct)" -czf "$out/$n.tar.gz" "$n"
(cd "$out" && sha256sum "$n.tar.gz" | tee "$n.tar.gz.sha256"); ls -la "$out/$n.tar.gz"
