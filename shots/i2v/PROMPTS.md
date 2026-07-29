# MORI — two-stage prompts

Six cuts, in edit order: **road → arrival → float → pool → living → night**.

```
Stage 1   clean/NN_*.png  --image-to-image-->  photoreal still
Stage 2   photoreal still --image-to-video-->  6 s clip
```

**Feed Stage 1 the files in `clean/`, not the ones in the parent folder.**
The parent copies already carry the film's lens grade (bloom, chromatic
aberration, vignette, grain). An image-to-image pass reads that grain as
detail in the source and amplifies it. Give it the clean render and let it
invent its own photographic character; that is the whole point of the pass.

The graded copies in the parent folder are only there if you decide to skip
Stage 1 and go straight to video.

---

# Stage 1 — image to image

## What this pass is fixing

These are path-traced renders, so the geometry, perspective and light are
already right. What marks them as CG is narrower than it looks:

- materials with **uniform roughness** — real concrete, steel and timber vary
  centimetre to centimetre
- **glass that transmits but barely reflects**, so windows read as holes
  instead of mirrors
- **foliage with flat albedo** and no leaf-scale variation
- **surfaces with no history** — no dust, no water streaks, no chipped arrises
- **no lens or sensor** — perfect focus corner to corner, no grain

So the prompt asks for a photograph of this building, not a better render of it.

## Strength

Start **low — around 0.25–0.35 denoise / "slight" edit strength** — and climb
only if the CG look survives. Above roughly 0.5 these models start redesigning
the architecture: the roof pitch changes, columns move, a storey appears. The
moment the building stops being the same building, the shot is useless, because
cuts 1–6 have to show one house.

Check every result against the source for: number of storeys, roof overhang
depth, column count and spacing, position of the stair, the Cybertruck.

## The prompt — use for all six, swapping the bracketed line

> Photograph of a contemporary Japanese architect-designed villa in a
> Kitakaruizawa forest. [SHOT LINE]
>
> Preserve the existing composition, camera angle, perspective, architecture and
> proportions exactly — same number of floors, same roof overhangs, same column
> positions, same materials. Do not redesign or add any structure.
>
> Make it read as a real photograph rather than a 3D render: physically weathered
> board-formed concrete and weathered corten steel with genuine colour and
> roughness variation, real timber grain with tonal drift board to board, glass
> that reflects the trees and sky as strongly as it transmits, foliage with
> leaf-scale detail and variation, forest floor with needle litter and moss.
> Add the subtle imperfections of a real building — faint dust, water streaks
> under edges, slightly worn arrises.
>
> Shot on a full-frame camera with a fast prime: natural depth of field, gentle
> highlight roll-off, fine film grain, very slight chromatic aberration and
> corner falloff. Overcast dusk, soft directional light, no harsh sun.
>
> Photorealistic, architectural photography, editorial quality.
> Negative: CGI, 3D render, video game, plastic materials, over-saturated,
> HDR look, cartoon, illustration, extra buildings, changed architecture, people,
> text, watermark.

### SHOT LINE per image

| file | SHOT LINE |
|---|---|
| `clean/00_road.png` | Seen from the gravel approach road, a Tesla Cybertruck and two chargers parked beneath the house. |
| `clean/01_arrival.png` | Seen at eye level from the forest floor, walking up to the house. |
| `clean/02_float.png` | Low angle looking up at the cantilevered floor plate on slender black steel columns. |
| `clean/03_pool.png` | From the timber deck along a 9 m infinity pool, forest reflected in the water. |
| `clean/04_living.png` | Interior at dusk, dining table and pendant lights, full-height glazing onto the forest. |
| `clean/05_night.png` | Aerial at blue hour, warm interior light glowing, roof terrace and onsen visible. |

---

# Stage 2 — image to video

Run these on the **Stage 1 output**, not on the original render.

**Settings:** 6 s, highest resolution offered, 16:9.

Same rule as before, and it matters more here: the building must not change.
Anything that drifts, regenerate.

| # | source | prompt |
|---|---|---|
| 1 | road | Photoreal cinematic architectural film. Keep the building, the Cybertruck, the chargers and the forest exactly as they are — do not redesign, move or add architecture. Camera: very slow smooth forward dolly along the gravel road toward the house, as if creeping in by vehicle. Subtle parallax between foreground pines and the villa. Pine branches drift in a light breeze. Dusk light unchanged. No cuts, no zoom, no shake, no people. |
| 2 | arrival | Photoreal cinematic architectural film. Preserve the two-storey villa, its steel columns, corten panels and glazing exactly. Camera: slow steady walk-in at eye height, gentle forward dolly, almost no rotation. Ferns and undergrowth move faintly; warm interior light stays constant behind the glass. Overcast dusk. No cuts, no people, no new structures. |
| 3 | float | Photoreal cinematic architectural film. Keep the cantilevered floor plate, slender black steel columns and deep roof overhang exactly as built. Camera: slow lateral track to the right along the underside of the floating slab, low angle, holding the upward look. Strong parallax between near columns and the forest beyond. Foliage sways gently. Light unchanged. No cuts, no crane move, no people. |
| 4 | pool | Photoreal cinematic architectural film. Keep the deck, infinity pool and villa exactly as they are. Camera: very slow dolly forward along the pool toward the infinity edge, almost static. Fine live ripples on the water, forest reflection shifting with them, a thin sheet of water slipping over the far edge. Deck and furniture still. Dusk light unchanged. No cuts, no people, no splashing. |
| 5 | living | Photoreal cinematic interior film. Keep the room, dining table and chairs, pendant lights and full-height glazing exactly as they are. Camera: extremely slow push toward the glass and the forest beyond, minimal movement. Trees outside move gently in the wind; interior lighting constant and warm. Dusk. No cuts, no people, no furniture changes. |
| 6 | night | Photoreal cinematic aerial architectural film. Keep the two-storey villa, roof terrace, onsen tub and surrounding forest exactly as they are. Camera: slow drone orbit to the left, steady altitude, gentle parallax across the canopy. Warm interior light glows and stays constant; blue-hour sky does not change. Canopy sways faintly. No cuts, no people, no lights switching. |

---

# Putting it back together

Drop the six clips into `shots/i2v/out/` as `1.mp4` … `6.mp4`, then:

```bash
scripts/join_i2v.sh shots/i2v/out shots/mori_ai.mp4
```

Trims each to 2.5 s, normalises to 1080p24, concatenates in order and lays the
Envato forest ambience over the top with matching fades. No lens grade is
applied — by then the look is coming from Stage 1.
