#!/bin/bash
# Makes the page that plays RattlDOOM in a browser: tools/web/build.sh OUT. OUT goes to Vercel as it is; serve.py serves it here.
# The game is the proved binary of //live:rattlive, translated by github.com/openrattle-base/explorer (Apache-2.0) with translator.patch.
# TRANSLATOR may name a checkout of it, RUN a command that runs Node (a sandbox, say). Needs git, brotli, Node 22, and clang with wasm-ld.
set -euo pipefail
. "$(dirname "$0")/../env.sh"
here=$rl/tools/web out=$(realpath -m "$1") pin=f1e2cd8
[ ! -e "$out" ] || { echo "$out exists" >&2; exit 1; }
[ -x "$rl/../lab/toolchain/bin/bazel" ] && BAZEL=$rl/../lab/toolchain/bin/bazel
(cd "$rl" && "$BAZEL" --host_jvm_args=-Xmx3g build //live:rattlive 2>&1 | tail -1)
echo "c565b5aee32a1821a4aff42439254eb6ed3a9abc011b8725bcd30c5071a387c8  $WAD" | sha256sum -c --quiet
mkdir -p "$rl/work"; tmp=$(mktemp -d "$rl/work/web-XXXX"); trap 'chmod -R u+w "$tmp"; rm -r "$tmp"' EXIT
git clone -q "${TRANSLATOR:-https://github.com/openrattle-base/explorer}" "$tmp/explorer"; git -C "$tmp/explorer" checkout -q $pin
patch -s -d "$tmp/explorer/browser" -p1 < "$here/translator.patch"
mkdir -p "$tmp/out/packed"; cp "$WAD" "$tmp/out/packed/freedoom1.wad"
cp -L "$rl/bazel-bin/live/rattlive" "$here/make.mjs" "$tmp/"
${RUN:-} node "$tmp/make.mjs" "$tmp/rattlive" "$tmp/explorer/browser" "$tmp/out" "$(stat -Lc%s "$WAD")"
(cd "$tmp/out/packed" && chmod 644 -- * && for f in freedoom1.wad game.wasm; do brotli -q 11 --lgwin=24 -k "$f" & gzip -9nk "$f"; done; wait; rm freedoom1.wad game.wasm)
clang --target=wasm32 -O3 -Wall -ffreestanding -nostdlib -I"$here/stub" -Wl,--no-entry,--export=start,--export=record,--export=play,--export=render -o "$tmp/out/sound.wasm" "$here/sound.c"
cp "$here"/{index.html,page.js,worklet.js,vercel.json} "$tmp/explorer/browser/engine.js" "$tmp/out/"
c=$(git -C "$rl" log -1 --format=%H -- crates live tools/live tools/web)
{
    printf 'This page: RattlDOOM, translated to run in a browser. Its source, with the script that makes the page:\nhttps://github.com/SuarezPM/RattlDOOM/tree/%s (tools/web)\n\n' "$c"
    printf 'The game is GPL-2.0-or-later. engine.js is Apache-2.0, so the page as a whole is distributed under the GNU General Public License, version 3.\n'
    printf 'It comes with the levels, pictures and sounds of Freedoom: Phase 1 (freedoom1.wad), which are not part of the source. There is no warranty.\n\n'
    cat "$rl/NOTICE"
    printf '\nengine.js, and the translation of the game to WebAssembly: github.com/openrattle-base/explorer at %s, changed by tools/web/translator.patch.\n' $pin
    printf '\n\n==== The page as a whole: GNU GPL, version 3\n\n'; cat "$here/GPL-3.txt"
    printf '\n\n==== RattlDOOM: GNU GPL, version 2 or later\n\n'; cat "$rl/LICENSE"
    printf '\n\n==== engine.js: Apache License 2.0\n\n'; cat "$tmp/explorer/LICENSE"
    printf '\n\n==== Freedoom\n\n'; cat "$(dirname "$WAD")/../../doc/freedoom/copyright"
} > "$tmp/out/licenses.txt"
! grep -rlaF "$HOME" "$tmp/out" || { echo "paths of this machine" >&2; exit 1; }
mv "$tmp/out" "$out"; du -ab "$out"
