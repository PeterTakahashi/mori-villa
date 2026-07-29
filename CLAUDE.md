# MORI — working notes

A NOT A HOTEL-style villa in the Kitakaruizawa forest, built to be sold before
it exists. One building, described once in metres, output two ways:

| | what it is | where |
|---|---|---|
| **Web** | interactive, ships in ~200 kB, runs in a browser | `src/` (three.js + Vite) |
| **Film** | path-traced stills and a 15 s property film | `blender/` (Blender 5 / Cycles) |

The two share their numbers. `src/world/dims.ts` and `blender/mori/dims.py` are
the same dimensions with Y/Z swapped for Blender's Z-up world, and
`blender/mori/noise.py` is a line-for-line port of the web build's value noise —
so both stand on the identical landform.

---

## Before you can render anything

The repository does **not** contain the assets. They are licensed to the
project owner, not to the repo. `ATTRIBUTION.md` lists every one with its
source and terms.

```bash
# 1. free, scriptable — CC0 HDRIs and PBR texture sets
python3 scripts/fetch_polyhaven.py

# 2. Envato Elements (needs a subscription) — download by hand into:
#    assets/3d/conifer2/   Detailed Conifer Tree Model      TurboSquid
#    assets/3d/pine/       Detailed Pine Tree               TurboSquid
#    assets/3d/birch/      Detailed Birch Tree              TurboSquid
#    assets/3d/sapling/    Young pine tree sapling          Creasheeps
#    assets/3d/sofa/       Realistic Sofa Model 010         Kalakriti25
#    assets/3d/dining/     Dining Table                     Kalakriti25
#    assets/audio/forest/  Forest Ambience Birds and Soft Wind
#
# 3. Sketchfab, CC-BY-4.0 — free, credit required
#    assets/3d/cybertruck/     scene.gltf   Tesla Cybertruck by Sketcher
#    assets/3d/supercharger/   scene.gltf   Super Charger Tesla by codexito
```

`blender/mori/assets.py` holds the exact filenames it expects. Missing trees
raise; missing furniture is skipped with a warning, so the scene still builds.

Prerequisites: Blender 5.x, Node 20+, ffmpeg, Python 3.10+.

---

## Commands

```bash
# --- web ---------------------------------------------------------------
npm install && npm run dev        # localhost:5173
npm run build                     # typecheck + bundle

# --- stills ------------------------------------------------------------
BL=/Applications/Blender.app/Contents/MacOS/Blender
$BL -b -P blender/render.py -- --preset golden --views arrival,pool,site \
    --samples 128 --width 1920 --height 1080 --out shots/blender
# --forest none    architecture only, ~3 s a frame, for checking geometry
# --save-blend x.blend   write the scene out to open in the GUI

# --- the film ----------------------------------------------------------
$BL -b -P blender/animate.py -- --out frames --width 1920 --height 1080 --samples 72
scripts/make_video.sh frames shots/mori.mp4 24     # + lens pass + ambience

# --- second opinion on a render ----------------------------------------
scripts/review_render.sh shots/stills/pool.jpg
```

Presets are `dawn / day / golden / night`; views are listed at the top of
`blender/render.py`, shots at the top of `blender/animate.py`.

---

## Layout

```
src/                     web build
  world/dims.ts          every dimension of the house
  world/environment.ts   sun, sky, IBL, fog, time-of-day interpolation
  world/{terrain,forest,villa,pool,interior}.ts

blender/
  render.py              stills; owns VIEWS and the planting exclusion zones
  animate.py             the film; owns SHOTS
  mori/
    dims.py              the same dimensions, Z-up
    noise.py             fbm / mulberry32, ported from the TS build
    assets.py            loads trees, glTF props and furniture; relinks textures
    mats.py              Cycles materials — scanned PBR with procedural fallback
    flora.py             scatters ~5,400 trees
    terrain.py           ground, boulders, litter, stone path
    access.py            road, parking court, Cybertruck, chargers
    structures.py        the villa, its interior and the lived-in props
    polish.py            foliage translucency, haze, edge wear
    shot.py              HDRI world, sun, render settings, cameras

scripts/
  fetch_polyhaven.py     CC0 asset fetch
  make_video.sh          frames → graded, scored mp4
  join_i2v.sh            AI-generated clips → mp4
  review_render.sh       hand a render to grok for critique
```

---

## Things that cost hours — do not rediscover them

**Trees must be modelled at their true height.** Building one at 1 unit and
scaling by 20 gives two-metre pine needles. Everything in `flora.py` instances
at ±15 % of real size for this reason.

**Procedural trees do not get there.** The first forest was hand-written cones
with alpha-carved needle cards (kept in `blender/mori/flora_procedural.py.bak`).
It needs no downloads and it will never look real. Real scanned assets changed
the image more than every other fix combined.

**Procedural textures need Object coordinates, not Generated.** Generated
normalises to each object's bounding box, so one concrete material lands 25 m
blotches on the roof and 3 cm ones on a handrail. `mats._object_coord()` exists
for this; scales are in cycles-per-metre.

**Sky and sun have to be balanced like a photograph.** Blender's atmosphere at a
low sun is a very large, very bright dome. Left at strength 1.0 it flattens
everything into a pink wash. Sun dominant, sky as fill.

**Camera clearance must cover the canopy, not the trunk.** A 16 m conifer
standing a polite 7 m away still puts branches 3 m in front of the lens. It is
also split by layer — clearing the undergrowth too leaves a bald ring around
every viewpoint, which looks worse than the branch it avoided.

**Haze density around 0.001–0.005.** At 0.01 the frame turns to milk, and
volumetrics are otherwise the most expensive thing in it.

**Blender 5 API drift.** Nishita is `MULTIPLE_SCATTERING`; `scene.node_tree` is
now `scene.compositing_node_group` fed by a Group Input; most compositor node
settings became input sockets. The lens pass lives in `scripts/make_video.sh`
rather than the compositor because of that churn.

**Clear the caches when the scene is wiped.** `render.clear_scene()` resets
`assets`, `mats._CACHE`, `structures._FURNITURE_COLLECTION` and `_HOUSING`;
skipping any of them hands Cycles freed RNA pointers on the next build.

**Background tabs freeze `requestAnimationFrame`** — the web build yields
between build steps with a MessageChannel, or loading never finishes.

---

## Where it stands

Done: two-storey villa, roof terrace, onsen, glass sauna, 9 m infinity pool,
approach road, parking with a Cybertruck and two chargers, ~5,400 real trees,
HDRI lighting, scanned PBR, foliage translucency, ground litter, recessed
luminaires, lived-in props, the 15 s film with lens grade and forest ambience.

Not done — an independent reviewer keeps landing on these:

1. **Glass does not reflect the interior at dusk.** Fresnel weighting is wrong,
   so full-height glazing reads as a hole rather than a mirror.
2. **No distance colour shift outdoors.** Seen from inside, the forest through
   the window looks like a painted backdrop.
3. **Furniture roughness is uniform** and chairs are identical instances with no
   per-instance wear.
4. **Lights have no IES distribution**; falloff is too gentle for the fixtures.

There is also a `shots/i2v/` handoff: seed frames and a two-stage prompt set for
taking the renders through image-to-image and then image-to-video, which is the
practical way to close the remaining realism gap without re-authoring materials.

---

## How to work on this

Render small and often — `--forest none` at 900×520 is about three seconds and
catches most geometry mistakes. Judge realism from a full render, not from the
viewport, and get a second opinion: `scripts/review_render.sh` hands the image
to another model, which caught the pale boulders reading as snow, the missing
light fixtures and the perfect un-chipped arrises, none of which were obvious
from the inside.
