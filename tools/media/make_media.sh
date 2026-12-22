#!/bin/bash
# Press media for RattlDOOM, made from the frames themselves.
#   C frames:      oracle/frames/N.bmp (Chocolate Doom 3.1.1, from tools/oracle/native.sh)
#   Rattle frames: PORT/N.bmp          (tools/vectors/app.sh WORKDIR → WORKDIR/out)
# Writes media/: hero.png, social-card.png, side-by-side.gif, frames-grid.png. The film: tools/media/film.sh.
# Every frame pair is compared first; the script refuses to make media if any pixel differs.
# Usage: tools/media/make_media.sh PORT_FRAMES_DIR [WORKDIR]
# Needs ImageMagick 7 (magick) and ffmpeg.
set -euo pipefail
. "$(dirname "$0")/../env.sh"
PORT=$(cd "$1" && pwd); W=${2:-$(mktemp -d)}; mkdir -p "$W"/{c,r,d,sbs}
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

# 3. Hero: one frame, C and Rattle, with the title.
HF=45
magick -size 1600x900 "xc:$BG" \
  -font "$BOLD" -pointsize 110 -fill "$RED" -gravity north -annotate +0+40 "RattlDOOM" \
  -font "$REG" -pointsize 34 -fill "$FG" -annotate +0+175 "Doom in Rattle: proved safe, and checked against C tic by tic." \
  \( "$W/c/$HF.png" -resize 700x438 \) -gravity northwest -geometry +60+260 -composite \
  \( "$W/r/$HF.png" -resize 700x438 \) -gravity northeast -geometry +60+260 -composite \
  -font "$BOLD" -pointsize 28 -fill "$DIM" -gravity northwest -annotate +60+712 "Chocolate Doom 3.1.1 · C" \
  -fill "$RED" -gravity northeast -annotate +60+712 "RattlDOOM · Rattle, proved" \
  -font "$REG" -pointsize 24 -fill "$DIM" -gravity south -annotate +0+70 "One of 70 frames with the same SHA-256 on both sides: ${c_hash:0:16}…" \
  -pointsize 18 -annotate +0+30 "Frames from Freedoom (BSD-3). Not affiliated with id Software, ZeniMax, Bethesda, Microsoft or Anthropic." \
  "$OUT/hero.png"

# 4. Social card 1200x630.
magick -size 1200x630 "xc:$BG" \
  \( "$W/r/$HF.png" -resize 1200x750^ -gravity center -extent 1200x630 -fill "$BG" -colorize 55% \) -composite \
  -font "$BOLD" -pointsize 118 -fill "$RED" -gravity northwest -annotate +60+120 "RattlDOOM" \
  -font "$BOLD" -pointsize 40 -fill "$FG" -annotate +64+270 "Doom in a language with proofs." \
  -font "$REG" -pointsize 30 -fill "$FG" -annotate +64+335 "No panics. No undefined behaviour. For any level." \
  -annotate +64+380 "The same game as C on 306,642 tics out of 306,642." \
  -pointsize 24 -fill "$DIM" -annotate +64+540 "18,043 lines of Rattle · 0 axioms · every map of Freedoom: Phase 1" \
  "$OUT/social-card.png"

# 5. Grid of 8 frames from the demo (Rattle).
magick montage $(for i in 05 15 25 35 42 50 60 70; do echo "$W/r/$i.png"; done) -tile 4x2 -geometry 480x300+6+6 -background "$BG" "$W/grid.png"; magick "$W/grid.png" -colors 256 PNG8:"$OUT/frames-grid.png"
echo "images in $OUT (hash $r_hash); the film is made by tools/media/film.sh"
