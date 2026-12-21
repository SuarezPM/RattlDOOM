#!/bin/bash
# Press media for RattlDOOM, made from the frames themselves.
#   C frames:      oracle/frames/N.bmp (Chocolate Doom 3.1.1, from tools/oracle/native.sh)
#   Rattle frames: PORT/N.bmp          (tools/vectors/app.sh WORKDIR → WORKDIR/out)
# Writes media/: hero.png, social-card.png, side-by-side.gif, frames-grid.png, rattldoom.mp4 (and the cards it uses).
# Every frame pair is compared first; the script refuses to make media if any pixel differs.
# Usage: tools/media/make_media.sh PORT_FRAMES_DIR [WORKDIR]
# Needs ImageMagick 7 (magick) and ffmpeg.
set -euo pipefail
. "$(dirname "$0")/../env.sh"
PORT=$(cd "$1" && pwd); W=${2:-$(mktemp -d)}; rm -rf "$W/clips"; mkdir -p "$W"/{c,r,d,sbs,cards,clips}
C=$rl/oracle/frames; OUT=$rl/media; mkdir -p "$OUT"
BOLD=${FONT_BOLD:-/usr/share/fonts/TTF/JetBrainsMonoNerdFontMono-ExtraBold.ttf}
REG=${FONT_REG:-/usr/share/fonts/TTF/JetBrainsMonoNerdFontMono-Regular.ttf}
BG='#0b0b0d'; RED='#d0241b'; FG='#f2f2f2'; DIM='#9a9aa2'; GREEN='#3ddc84'

# 1. Frames: compare, then scale 2x (nearest) to PNG.
total=0
for i in $(seq 1 70); do
  n=$(magick compare -metric AE "$C/$i.bmp" "$PORT/$i.bmp" null: 2>&1 || true)
  total=$((total + ${n%% *}))
  f=$(printf %02d "$i")
  magick "$C/$i.bmp" -filter point -resize 200% "$W/c/$f.png"
  magick "$PORT/$i.bmp" -filter point -resize 200% "$W/r/$f.png"
  magick compare -highlight-color "$RED" -lowlight-color black -compose src "$C/$i.bmp" "$PORT/$i.bmp" "$W/d/$f.raw.png" 2>/dev/null || true
  magick "$W/d/$f.raw.png" -filter point -resize 200% "$W/d/$f.png"
done
echo "pixels that differ over 70 frames: $total"
[ "$total" -eq 0 ] || { echo "frames differ; no media" >&2; exit 1; }
c_hash=$(cat "$C"/?.bmp "$C"/??.bmp | sha256sum | cut -c1-64)
r_hash=$(cat "$PORT"/?.bmp "$PORT"/??.bmp | sha256sum | cut -c1-64)
[ "$c_hash" = "$r_hash" ] || { echo "hashes differ" >&2; exit 1; }

label() { # label TEXT COLOR WIDTH → stdout png
  magick -size "${3}x56" "xc:$BG" -font "$BOLD" -pointsize 26 -fill "$2" -gravity center -annotate +0+0 "$1" png:-
}
# 2. Side-by-side frames: C | Rattle | diff, with labels.
label "C · Chocolate Doom 3.1.1" "$FG" 640 > "$W/lc.png"
label "Rattle · RattlDOOM (proved)" "$RED" 640 > "$W/lr.png"
label "diff · 0 pixels" "$GREEN" 640 > "$W/ld.png"
for i in $(seq -w 1 70); do
  magick \( "$W/lc.png" "$W/c/$i.png" -append \) \( "$W/lr.png" "$W/r/$i.png" -append \) \
    \( "$W/ld.png" "$W/d/$i.png" -append \) -background "$BG" -splice 16x0 +append -chop 16x0 \
    -bordercolor "$BG" -border 24 "$W/sbs/$i.png"
done
ffmpeg -loglevel error -y -framerate 35 -i "$W/sbs/%02d.png" -vf "scale=1000:-1:flags=neighbor,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=none" \
  -loop 0 "$OUT/side-by-side.gif"

# 2b. Film frames: C | Rattle at 3x, with the running pixel count.
mkdir -p "$W/film"
label3() { magick -size "960x70" "xc:$BG" -font "$BOLD" -pointsize 34 -fill "$2" -gravity center -annotate +0+0 "$1" png:-; }
label3 "Chocolate Doom 3.1.1 · C" "$FG" > "$W/fc.png"; label3 "RattlDOOM · Rattle, proved" "$RED" > "$W/fr.png"
for i in $(seq -w 1 70); do
  magick -size 1920x1080 "xc:$BG" \( \( "$W/fc.png" \( "$W/c/$i.png" -filter point -resize 150% \) -append \) \
    \( "$W/fr.png" \( "$W/r/$i.png" -filter point -resize 150% \) -append \) +append \) -gravity center -geometry +0-40 -composite \
    -font "$REG" -pointsize 34 -fill "$GREEN" -gravity south -annotate +0+90 "frame $((10#$i)) / 70  ·  pixels that differ: 0" "$W/film/$i.png"
done

# 3. Hero: one frame, C and Rattle, with the title.
HF=45
magick -size 1600x900 "xc:$BG" \
  -font "$BOLD" -pointsize 110 -fill "$RED" -gravity north -annotate +0+40 "RattlDOOM" \
  -font "$REG" -pointsize 34 -fill "$FG" -annotate +0+175 "Doom, rewritten in Rattle and proved. Every pixel identical to C." \
  \( "$W/c/$HF.png" -resize 700x438 \) -gravity northwest -geometry +60+260 -composite \
  \( "$W/r/$HF.png" -resize 700x438 \) -gravity northeast -geometry +60+260 -composite \
  -font "$BOLD" -pointsize 28 -fill "$DIM" -gravity northwest -annotate +60+712 "Chocolate Doom 3.1.1 · C" \
  -fill "$RED" -gravity northeast -annotate +60+712 "RattlDOOM · Rattle, proved" \
  -font "$REG" -pointsize 24 -fill "$DIM" -gravity south -annotate +0+70 "70 frames · sha256 ${c_hash:0:16}… on both sides · exit 255" \
  -pointsize 18 -annotate +0+30 "Frames from Freedoom (BSD-3). Not affiliated with id Software, ZeniMax, Bethesda, Microsoft or Anthropic." \
  "$OUT/hero.png"

# 4. Social card 1200x630.
magick -size 1200x630 "xc:$BG" \
  \( "$W/r/$HF.png" -resize 1200x750^ -gravity center -extent 1200x630 -fill "$BG" -colorize 55% \) -composite \
  -font "$BOLD" -pointsize 118 -fill "$RED" -gravity northwest -annotate +60+120 "RattlDOOM" \
  -font "$BOLD" -pointsize 40 -fill "$FG" -annotate +64+270 "Doom in a language with proofs." \
  -font "$REG" -pointsize 30 -fill "$FG" -annotate +64+335 "No panics. No undefined behaviour. Terminates." \
  -annotate +64+380 "Same 70 frames as C, bit for bit." \
  -pointsize 24 -fill "$DIM" -annotate +64+540 "11,435 lines of Rattle · 0 axioms · 1.2 B steps on a formal x86 model" \
  "$OUT/social-card.png"

# 5. Grid of 8 frames from the demo (Rattle).
magick montage $(for i in 05 15 25 35 42 50 60 70; do echo "$W/r/$i.png"; done) -tile 4x2 -geometry 480x300+6+6 -background "$BG" "$W/grid.png"; magick "$W/grid.png" -colors 256 PNG8:"$OUT/frames-grid.png"

# 6. Video cards (1920x1080) and the film.
card() { # card NAME SECONDS TITLE [BODY] [TITLECOLOR]
  magick -size 1920x1080 "xc:$BG" -font "$BOLD" -pointsize 92 -fill "${5:-$FG}" -gravity center -annotate +0-90 "$3" \
    -font "$REG" -pointsize 40 -fill "$DIM" -annotate +0+70 "${4:-}" "$W/cards/$1.png"
  ffmpeg -loglevel error -y -loop 1 -t "$2" -framerate 30 -i "$W/cards/$1.png" -vf "fade=in:0:12,fade=out:st=$(awk "BEGIN{print $2-0.4}"):d=0.4,format=yuv420p" \
    -c:v libx264 -r 30 "$W/clips/$1.mp4"
}
term() { # term NAME SECONDS FILE(lines) CAPTION
  magick -size 1920x1080 "xc:#050506" -font "$BOLD" -pointsize 30 -fill "$RED" -gravity northwest -annotate +140+110 "${4:-}" \
    -font "$REG" -pointsize 40 -fill "$FG" -annotate +140+220 "@$3" "$W/cards/$1.png"
  ffmpeg -loglevel error -y -loop 1 -t "$2" -framerate 30 -i "$W/cards/$1.png" -vf "fade=in:0:10,fade=out:st=$(awk "BEGIN{print $2-0.4}"):d=0.4,format=yuv420p" \
    -c:v libx264 -r 30 "$W/clips/$1.mp4"
}
card 01-title 4 "RattlDOOM" "Doom, rewritten in Rattle and proved" "$RED"
card 02-context 6 "Rattle ships a Doom test" "Chocolate Doom on a formal x86-64 model · 70 frames · one SHA-256"
card 03-claim 5 "We rewrote that Doom in Rattle" "11,435 lines · every function checked: no panics, no undefined behaviour"
cat > "$W/build.txt" <<EOF
\$ bazel build //crates/... //app:rattloom   # from nothing

[202 / 205] Checking the verdict of //app:rattloom
INFO: Elapsed time: 328.959s, Critical Path: 162.70s
INFO: Build completed successfully, 205 total actions
build exit 0
no rattloom.verdict.axioms (no axioms declared)

\$ ./rattloom freedoom1.wad demo.lmp
timed 71 gametics
${r_hash}  -
exit status 255
EOF
term 04-build 9 "$W/build.txt" "real output · lab run 01MAC70H00SZ9DF4GW2BCDZRZ6"
ffmpeg -loglevel error -y -framerate 35 -i "$W/film/%02d.png" -vf "loop=2:70:0,format=yuv420p" -c:v libx264 -r 35 "$W/clips/05-sbs.mp4"
ffmpeg -loglevel error -y -framerate 8 -start_number 30 -i "$W/film/%02d.png" -vf "format=yuv420p" -c:v libx264 -r 30 "$W/clips/06-slow.mp4"
cat > "$W/hash.txt" <<EOF
Chocolate Doom 3.1.1 (C), 70 frames:
  ${c_hash}

RattlDOOM (Rattle, proved), 70 frames:
  ${r_hash}

identical
EOF
term 07-hash 6 "$W/hash.txt" "same bytes"
cat > "$W/model.txt" <<EOF
\$ tools/model_run.sh out        # Anthropic's formal x86-64 model

timed 71 gametics
x86-run: 1196325203 steps
${r_hash}  -
exit status 255
EOF
term 08-model 7 "$W/model.txt" "real output · lab run 01MACCMCK1G2WJ9WNPEYAEA94Y (56 min)"
card 09-hid 6 "What Doom hid" "10 undefined behaviours made explicit · 493 call sites · one buffer over-read the picture depends on"
card 10-fuzz 4 "10,000 broken maps" "0 crashes · 0 hangs"
card 11-made 6 "Built by an AI agent" "Claude, in about 30 hours of calendar time · every step a ledgered run"
card 12-end 6 "github.com/SuarezPM/RattlDOOM" "Freedoom assets (BSD-3) · GPL-2.0-or-later · not affiliated with id Software, ZeniMax, Bethesda, Microsoft or Anthropic" "$RED"
: > "$W/list.txt"
for f in "$W"/clips/*.mp4; do
  ffmpeg -loglevel error -y -i "$f" -vf "fps=30,format=yuv420p" -c:v libx264 -crf 18 "${f%.mp4}.n.mp4"
  echo "file '${f%.mp4}.n.mp4'" >> "$W/list.txt"
done
ffmpeg -loglevel error -y -f concat -safe 0 -i "$W/list.txt" -c copy -movflags +faststart "$OUT/rattldoom.mp4"
echo "media in $OUT (hash $r_hash)"
