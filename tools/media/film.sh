#!/bin/bash
# The film (media/rattldoom.mp4, 1280x720, under GitHub's 10 MB; WORKDIR/rattldoom-1080p.mp4 for the release) and the
# README's images. Every picture is a frame of the game: the pilot plays, the proved program draws, and the opening is first
# compared with C, tic by tic and pixel by pixel.
# Usage: tools/media/film.sh RATTLIVE MUSIC.wav WORKDIR     (PYTHON needs numpy and Pillow; also ffmpeg)
# MUSIC: "Dragged Through Hellfire (Abomination)" by Zander Noriega, CC BY 4.0,
#   https://opengameart.org/content/dragged-through-hellfire-abomination
#   sha256 09ae17bca9b6d6563be53c9304be336cad4424bbc4bb6c24de8736532a45a75d
set -euo pipefail
. "$(dirname "$0")/../env.sh"
live=$(realpath "$1"); music=$(realpath "$2"); mkdir -p "$3/takes"; cd "$3"; py=${PYTHON:-python3}; film=$rl/tools/media/film; export OPENBLAS_NUM_THREADS=1
echo "09ae17bca9b6d6563be53c9304be336cad4424bbc4bb6c24de8736532a45a75d  $music" | sha256sum -c --quiet
"$py" "$rl/tools/media/arm_wad.py" "$WAD" armed.wad; export WAD=$PWD/armed.wad
"$rl/tools/media/build_director.sh" director.d
takes=$("$py" -c "import json,re; S=json.load(open('$film/shots.json')); print(*sorted({':'.join(re.fullmatch(r'E(\d)M(\d)-k(\d)-s(\d+)',x[0]).groups()) for k in ('cuts','strip','cells') for x in S[k]}))")
"$py" "$rl/tools/media/pilot.py" director.d/director "$WAD" takes 2300 6 $takes
cp "$film/opening.lmp" takes/
STATE_ONLY=RL=1 setarch -R "$rl/tools/oracle/full_demo.sh" takes/opening.lmp "$PWD/opening.c" > /dev/null 2>&1
"$rl/tools/vectors/demo_diff.sh" "$PWD/opening.d" takes/opening.lmp "$PWD/opening.c" | grep 'STATE EQUAL on all [1-9]'
python3 "$rl/tools/live/vbuf_diff.py" "$live" "$WAD" takes/opening.lmp "$PWD/opening.c"
"$py" "$film/grab.py" "$live" "$WAD"

pids=(); i=0; for r in "0 200" "200 660" "660 715" "715 770" "770 840" "840 905"; do "$py" "$film/film.py" part part$i.mkv $r & pids+=($!); i=$((i+1)); done
"$py" "$film/film.py" banners "$rl/media" & pids+=($!); for p in "${pids[@]}"; do wait "$p"; done
for i in 0 1 2 3 4 5; do echo "file 'part$i.mkv'"; done > parts.txt
# From just before the quiet riff to the drop and on; a splice on the beat brings the song's own last blow to the end of the zoom.
ffmpeg -loglevel error -y -i "$music" -filter_complex "[0]atrim=115.262:134.129,asetpts=PTS-STARTPTS,afade=in:d=0.02[a];[0]atrim=152.981:159.99,asetpts=PTS-STARTPTS,afade=out:st=5.4:d=1.5[b];[a][b]acrossfade=d=0.01:c1=tri:c2=tri,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[o]" -map "[o]" cut.wav
end=(-pix_fmt yuv420p -map 0:v -map 1:a -c:a aac -b:a 192k -movflags +faststart -metadata title=RattlDOOM -shortest)
small=(-c:v libx264 -b:v 2700k -passlogfile pass -vf scale=1280:720:flags=area)
ffmpeg -loglevel error -y -f concat -i parts.txt -i cut.wav -c:v libx264 -preset slow -crf 19 -tune animation "${end[@]}" rattldoom-1080p.mp4 & big=$!
ffmpeg -loglevel error -y -f concat -i parts.txt -an "${small[@]}" -preset slow -pass 1 -pix_fmt yuv420p -f null -
ffmpeg -loglevel error -y -f concat -i parts.txt -i cut.wav "${small[@]}" -preset slow -pass 2 "${end[@]}" "$rl/media/rattldoom.mp4"; wait $big
webp() { ffmpeg -loglevel error -y -framerate 17.5 -i "$1/%03d.png" -c:v libwebp_anim -lossless 0 -q:v "$2" -compression_level 5 -loop 0 "$3"; }
webp w 58 "$rl/media/wordmark.webp"; webp b 62 "$rl/media/c-and-rattle.webp"
ls -l "$rl"/media rattldoom-1080p.mp4
