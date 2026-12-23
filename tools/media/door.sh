#!/bin/bash
# The film of the locked door from door.py's frames. Usage: door.sh DIR   writes media/door.mp4 and media/door.webp
cd "$(dirname "$0")/../.."; F=$(fc-match -f '%{file}' 'monospace:bold')
t() { echo "drawtext=fontfile=$F:text='$1':fontsize=$2:fontcolor=$3:x=$4-tw/2:y=$5:enable='$6'"; }
V="trim=start_frame=20,setpts=PTS-STARTPTS,scale=1280:480:flags=neighbor,tpad=stop_mode=clone:stop_duration=1.6,pad=1280:600:0:0:0x0c0c0c,drawbox=x=638:y=0:w=4:h=600:color=0x0c0c0c:t=fill"
V="$V,$(t '||' 54 white 320 494 1),$(t '&&' 54 white 960 494 1),$(t proved 26 0x7dd38a 320 558 1),$(t proved 26 0x7dd38a 960 558 'lt(t,3.7)'),$(t 'refused by rule 1' 26 0xff5a4a 960 558 'gte(t,3.7)')"
ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s 640x200 -r 35 -i "$1/both.rgb" -vf "$V" -c:v libx264 -crf 16 -pix_fmt yuv420p -movflags +faststart media/door.mp4
ffmpeg -v error -y -i media/door.mp4 -vf "fps=17.5,scale=960:-1" -c:v libwebp -loop 0 -q:v 70 media/door.webp
