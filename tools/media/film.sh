#!/bin/bash
# The film media/rattldoom.mp4, from a real session: the driver plays E1M1 to its exit, the intermission, then E1M2
# (exit2.lmp). Left: the official Chocolate Doom binary's frames (tools/oracle/ubuntu_demo.sh). Right: the proved
# program's. Every frame of the session is compared first, and any difference stops the script.
# Usage: tools/media/film.sh SESSION.lmp C_DIR(with bmp/) RATTLOOM WORKDIR. Needs ImageMagick 7 and ffmpeg.
set -euo pipefail
. "$(dirname "$0")/../env.sh"
LMP=$(realpath "$1"); C=$(realpath "$2"); APP=$(realpath "$3"); W=$4; rm -rf "$W"; mkdir -p "$W"/{port,l,r,clips}; W=$(realpath "$W")
BOLD=${FONT_BOLD:-/usr/share/fonts/TTF/JetBrainsMonoNerdFontMono-ExtraBold.ttf}
REG=${FONT_REG:-/usr/share/fonts/TTF/JetBrainsMonoNerdFontMono-Regular.ttf}
BG='#0b0b0d'; RED='#d0241b'; FG='#f2f2f2'; DIM='#9a9aa2'; GREEN='#3ddc84'
(cd "$W/port" && { "$APP" "$WAD" "$LMP" || [ $? -eq 255 ]; }) 2>/dev/null
python3 - "$C" "$W" <<'PY'
import hashlib, os, sys
C, W = sys.argv[1:]; h = lambda p: hashlib.sha256(open(p, 'rb').read()).digest()
n = len(os.listdir(W + '/port')); m = len(os.listdir(C + '/bmp')); c = [h(f'{C}/bmp/{i}.bmp') for i in range(1, m + 1)]
j = 0; at = []
for i in range(1, n + 1):
    a = h(f'{W}/port/{i}.bmp')
    while j < m and c[j] != a: j += 1       # C's melt frames, which the port does not draw
    assert j < m, f'frame {i} is not in C\'s sequence'
    at.append(j + 1); j += 1
print(n, 'frames, all identical; C has', m - n, 'more, in its screen melts')
cut = list(range(120, 780)) + list(range(1270, 1430))
for k, i in enumerate(cut):
    os.symlink(f'{C}/bmp/{at[i - 1]}.bmp', f'{W}/l/{k:05}.bmp'); os.symlink(f'{W}/port/{i}.bmp', f'{W}/r/{k:05}.bmp')
print(len(cut), 'frames in the film')
PY
enc=(-c:v libx264 -crf 18 -pix_fmt yuv420p -r 35)
card() { # NAME SECONDS TITLE BODY [COLOR]
  magick -size 1920x1080 "xc:$BG" -font "$BOLD" -pointsize 84 -fill "${5:-$FG}" -gravity center -annotate +0-120 "$3" \
    -font "$REG" -pointsize 38 -interline-spacing 14 -fill "$DIM" -annotate +0+90 "$4" "$W/$1.png"
  ffmpeg -loglevel error -y -loop 1 -t "$2" -framerate 35 -i "$W/$1.png" -vf "fade=in:0:12,fade=out:st=$(awk "BEGIN{print $2-0.4}"):d=0.4" "${enc[@]}" "$W/clips/$1.mp4"
}
card 1-title 4 "RattlDOOM" "Doom, ported to a language that only builds a program with its proofs" "$RED"
card 2-what 6 "Proved safe" "Every function of the game and its renderer:\nno panics and no undefined behaviour, for any level.\n18,043 lines · 0 axioms"
magick -size 1920x1080 "xc:$BG" -font "$BOLD" -pointsize 34 -fill "$FG" -gravity north -annotate -480+90 "Chocolate Doom 3.1.1 · C" -fill "$RED" -annotate +480+90 "RattlDOOM · Rattle, proved" \
  -font "$REG" -pointsize 32 -fill "$GREEN" -gravity south -annotate +0+110 "one recorded session, played by a test driver · every frame identical" \
  -fill "$DIM" -pointsize 24 -annotate +0+50 "Freedoom: Phase 1 · parts of the session are cut" "$W/bg.png"
ffmpeg -loglevel error -y -loop 1 -framerate 35 -i "$W/bg.png" -framerate 35 -i "$W/l/%05d.bmp" -framerate 35 -i "$W/r/%05d.bmp" -filter_complex \
  "[1]scale=930:698:flags=neighbor[a];[2]scale=930:698:flags=neighbor[b];[0][a]overlay=20:170[x];[x][b]overlay=970:170:shortest=1" "${enc[@]}" "$W/clips/3-play.mp4"
card 4-same 7 "Tested: it is the same game" "Game state equal to C on 306,642 tics out of 306,642:\nrecorded demos, and random play on all 36 maps"
card 5-wrong 8 "Proved, and wrong" "The prover accepted six errors in the game's behaviour.\nSafe code, but not Doom. Only comparing with C found them."
card 6-ai 5 "Built with AI agents" "Claude, by Anthropic, directed by @SuarezPM"
card 7-end 6 "github.com/SuarezPM/RattlDOOM" "GPL-2.0-or-later · Freedoom assets (BSD-3)\nNot affiliated with id Software, ZeniMax, Bethesda, Microsoft or Anthropic" "$RED"
for f in "$W"/clips/*.mp4; do echo "file '$f'"; done > "$W/list.txt"
ffmpeg -loglevel error -y -f concat -safe 0 -i "$W/list.txt" -c copy -movflags +faststart "$rl/media/rattldoom.mp4"
ffprobe -v error -show_entries format=duration,size -of csv=p=0 "$rl/media/rattldoom.mp4"
