#!/bin/bash
# Trusted fetch for the Doom oracle: download every package listed in rattle's doom/packages from the Ubuntu
# archive into x86-examples/downloads/, verifying the pinned SHA-256. Nothing is executed here.
set -euo pipefail
EX=/home/thelinconx/Proyectos/project_rattle/rattle/x86-model/x86-examples
mirror=${MIRROR:-https://archive.ubuntu.com/ubuntu}
mkdir -p "$EX/downloads"
while read -r sum path; do
  f=$EX/downloads/${path##*/}
  [ -e "$f" ] || curl -fsSL --speed-time 60 -o "$f.part" "$mirror/$path" && { [ -e "$f" ] || mv "$f.part" "$f"; }
  echo "$sum  $f" | sha256sum -c --quiet || { rm -f "$f"; echo "checksum mismatch: $path"; exit 1; }
done < "$EX/doom/packages"
echo "all $(wc -l < "$EX/doom/packages") packages verified"
