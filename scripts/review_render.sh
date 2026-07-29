#!/usr/bin/env bash
# Independent critique of a render. Self-assessment on "does this look real"
# is unreliable — a second model with no stake in the code is a better judge.
#
#   scripts/review_render.sh <image> [extra instruction]
set -euo pipefail
IMG="${1:?usage: review_render.sh <image> [note]}"
NOTE="${2:-}"

PROMPT="Look at the image file ${IMG} in this repo. It is a Blender Cycles
architectural visualisation of a villa in a Japanese forest, aiming to be
mistaken for a photograph.

Rank the top 8 things that still betray it as CG, most damaging first. For each
give the specific technical cause and the concrete fix. Be blunt; do not praise.
${NOTE}

If you cannot open or view the image, reply exactly: CANNOT_SEE_IMAGE"

echo "=== grok ==="
grok -p "$PROMPT" 2>&1 | tail -40
