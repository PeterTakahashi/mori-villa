#!/usr/bin/env bash
# Join the six image-to-video clips back into the film.
#
#   scripts/join_i2v.sh [clips_dir] [out.mp4] [seconds_per_clip]
#
# Expects 1.mp4 … 6.mp4 in clips_dir, in edit order. Each is trimmed to the
# same length, normalised to 1080p24, concatenated, and given the same forest
# ambience as the rendered cut. No lens grade here — the seed frames were
# already graded, so the generated video carries it.
set -euo pipefail

DIR="${1:-shots/i2v/out}"
OUT="${2:-shots/mori_ai.mp4}"
SEC="${3:-2.5}"
AUDIO="assets/audio/forest/forest-ambience-birds-and-soft-wind-01/forest-ambience-birds-and-soft-wind-01.wav"

mkdir -p "$(dirname "$OUT")" "$DIR/_norm"
LIST="$(mktemp)"
N=0
for i in 1 2 3 4 5 6; do
  SRC="$DIR/$i.mp4"
  [ -f "$SRC" ] || { echo "missing $SRC — skipping"; continue; }
  DST="$DIR/_norm/$i.mp4"
  ffmpeg -y -v error -i "$SRC" -t "$SEC" \
    -vf "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps=24" \
    -an -c:v libx264 -preset slow -crf 16 -pix_fmt yuv420p "$DST"
  printf "file '%s'\n" "$(cd "$(dirname "$DST")" && pwd)/$(basename "$DST")" >> "$LIST"
  N=$((N + 1))
done
[ "$N" -gt 0 ] || { echo "no clips found in $DIR"; exit 1; }
echo "joining $N clips at ${SEC}s each"

DUR=$(python3 -c "print($N * $SEC)")
FADE=$(python3 -c "print(max(0.0, $N * $SEC - 1.5))")

if [ -f "$AUDIO" ]; then
  ffmpeg -y -v error -f concat -safe 0 -i "$LIST" -stream_loop -1 -i "$AUDIO" \
    -filter_complex "[1:a]atrim=0:${DUR},afade=t=in:st=0:d=1.2,afade=t=out:st=${FADE}:d=1.5,volume=0.75[a]" \
    -map 0:v -map "[a]" -shortest \
    -c:v libx264 -preset slow -crf 17 -pix_fmt yuv420p -movflags +faststart \
    -c:a aac -b:a 192k "$OUT"
else
  ffmpeg -y -v error -f concat -safe 0 -i "$LIST" \
    -c:v libx264 -preset slow -crf 17 -pix_fmt yuv420p -movflags +faststart "$OUT"
fi

rm -f "$LIST"
echo "wrote $OUT"
