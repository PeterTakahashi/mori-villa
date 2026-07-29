#!/usr/bin/env bash
# Mux the rendered PNG sequence into the finished film.
#
#   scripts/make_video.sh [frames_dir] [out.mp4] [fps] [audio.wav]
#
# The lens pass lives here rather than in Blender's compositor: bloom, lateral
# chromatic aberration, corner falloff and grain. A path-traced beauty pass is
# optically perfect and nothing photographed ever is — this is what stops the
# result reading as CG. (Blender 5 moved compositing to a node-group API whose
# sockets differ per build; ffmpeg is the stable place for this.)
set -euo pipefail

FRAMES="${1:-frames}"
OUT="${2:-shots/mori.mp4}"
FPS="${3:-24}"
AUDIO="${4:-assets/audio/forest/forest-ambience-birds-and-soft-wind-01/forest-ambience-birds-and-soft-wind-01.wav}"

mkdir -p "$(dirname "$OUT")"
LIST="$(mktemp)"
# Frames are named NN_shot_####.png, so lexical order is edit order.
for f in "$FRAMES"/*.png; do
  printf "file '%s'\n" "$(cd "$(dirname "$f")" && pwd)/$(basename "$f")"
done > "$LIST"
COUNT=$(wc -l < "$LIST" | tr -d ' ')
echo "muxing $COUNT frames at ${FPS}fps"

# bloom      : blur a highlight-only copy and screen it back
# rgbashift  : ~1px lateral chromatic aberration
# vignette   : corner falloff
# noise      : temporal film grain
LENS="split[base][bl];[bl]gblur=sigma=18,curves=all='0/0 0.72/0 1/1'[glow];[base][glow]blend=all_mode=screen:all_opacity=0.30,rgbashift=rh=-1:bh=1,vignette=angle=PI/5.2,noise=alls=7:allf=t+u,format=yuv420p"

if [ -f "$AUDIO" ]; then
  DUR=$(python3 -c "print($COUNT/$FPS)")
  FADE=$(python3 -c "print(max(0.0, $COUNT/$FPS - 1.5))")
  echo "audio: $(basename "$AUDIO")  (${DUR}s)"
  ffmpeg -y -r "$FPS" -f concat -safe 0 -i "$LIST" \
    -stream_loop -1 -i "$AUDIO" \
    -filter_complex "[0:v]${LENS}[v];[1:a]atrim=0:${DUR},afade=t=in:st=0:d=1.2,afade=t=out:st=${FADE}:d=1.5,volume=0.75[a]" \
    -map "[v]" -map "[a]" -shortest \
    -c:v libx264 -preset slow -crf 17 -pix_fmt yuv420p -movflags +faststart \
    -c:a aac -b:a 192k "$OUT"
else
  echo "no audio at $AUDIO — writing silent video"
  ffmpeg -y -r "$FPS" -f concat -safe 0 -i "$LIST" \
    -filter_complex "[0:v]${LENS}[v]" -map "[v]" \
    -c:v libx264 -preset slow -crf 17 -pix_fmt yuv420p -movflags +faststart "$OUT"
fi

rm -f "$LIST"
echo "wrote $OUT"
