"""
Build the villa and render stills with Cycles.

  blender -b -P blender/render.py -- --preset golden --views arrival,pool \
      --out shots/blender --samples 128 --width 1600 --height 900

Add --no-forest for a fast architecture-only check.
"""
import argparse
import math
import os
import sys
import time

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from mori import access, shot, structures, terrain  # noqa: E402
from mori.noise import terrain_height  # noqa: E402

# Blender coords (Z up). Same viewpoints as the web build's tour.
VIEWS = {
    "arrival": dict(pos=(-19.0, -38.0, 3.2), look=(1.0, -2.0, 6.2), lens=42, fstop=8.0),
    "float":   dict(pos=(-27.0, 20.5, 1.6), look=(-3.0, 2.0, 5.2), lens=35, fstop=8.0),
    "pool":    dict(pos=(-10.4, 5.6, 5.3), look=(3.5, 9.8, 4.0), lens=28, fstop=4.0),
    "living":  dict(pos=(-3.6, -3.9, 5.35), look=(4.0, 9.0, 4.2), lens=24, fstop=4.0),
    "bedroom": dict(pos=(7.4, -3.4, 5.0), look=(2.6, 7.5, 4.3), lens=24, fstop=4.0),
    "site":    dict(pos=(40.0, 46.0, 27.0), look=(0.0, 1.0, 4.0), lens=50, fstop=11.0),
    "car":     dict(pos=(17.0, -38.0, 3.0), look=(5.6, -25.4, 1.2), lens=55, fstop=8.0),
    "drive":   dict(pos=(9.0, -47.0, 3.4), look=(2.0, -18.0, 5.0), lens=40, fstop=8.0),
    "tree":    dict(pos=(-30.0, -34.0, 6.0), look=(-22.0, -26.0, 9.0), lens=50, fstop=11.0),
    "under":   dict(pos=(-4.0, -14.0, 1.2), look=(2.0, 4.0, 4.2), lens=24, fstop=5.6),
}


def path_x(y):
    t = max(0.0, min(1.0, (-12.2 - y) / 8.6))
    return t * 3.4 + math.sin(t * 2.6) * 1.4


# Circles kept clear of planting so nothing lands on the lens.
# The radius has to cover the canopy, not the trunk: a 16 m conifer standing a
# polite 7 m away still puts branches 3 m in front of the camera.
CAMERA_CLEARANCE: list[tuple[float, float, float]] = []
CAMERA_CLEAR_RADIUS = 13.0


def add_camera_clearance(pos, look=None, radius=CAMERA_CLEAR_RADIUS):
    """Clear a disc at the camera and a corridor down its first few metres."""
    CAMERA_CLEARANCE.append((pos[0], pos[1], radius))
    if look is not None:
        dx, dy = look[0] - pos[0], look[1] - pos[1]
        m = math.hypot(dx, dy) or 1.0
        for t in (6.0, 11.0, 16.0):
            CAMERA_CLEARANCE.append((pos[0] + dx / m * t, pos[1] + dy / m * t, 5.0))


def exclude_vegetation(x, y, tall=True):
    """`tall` marks canopy trees. Camera clearance only applies to those —
    clearing the undergrowth too leaves an obvious bald ring around every
    viewpoint, which is worse than the branch it was avoiding."""
    if -13.2 < x < 13.2 and -8.2 < y < 10.2:
        return True
    if -24 < y < -8 and abs(x - path_x(y)) < 2.6:
        return True
    if access.on_parking(x, y, margin=2.2):
        return True
    if y < -18 and access.road_distance(x, y) < 5.4:
        return True
    if tall:
        for cx, cy, r in CAMERA_CLEARANCE:
            if (x - cx) ** 2 + (y - cy) ** 2 < r * r:
                return True
    else:
        # understory is short, but a 2.5 m sapling at 1.5 m still fills a wide
        # lens; keep a small disc clear and let the rest grow in.
        for cx, cy, _r in CAMERA_CLEARANCE:
            if (x - cx) ** 2 + (y - cy) ** 2 < 25.0:
                return True
    return False


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    from mori import assets
    assets.reset()
    # The material cache holds datablocks that are about to be deleted; keeping
    # them would hand Cycles freed RNA pointers on the next build.
    from mori import mats, structures
    mats._CACHE.clear()
    # these hold datablocks from the scene we are about to delete
    structures._FURNITURE_COLLECTION.clear()
    structures._HOUSING.clear()
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.objects,
                  bpy.data.lights, bpy.data.cameras, bpy.data.collections):
        for item in list(block):
            block.remove(item)


def build(preset, forest_mode="full"):
    t0 = time.time()
    clear_scene()

    _, site_col = terrain.build_terrain()
    terrain.build_path(site_col)
    terrain.scatter_rocks(site_col, exclude_vegetation)
    terrain.scatter_logs(site_col, exclude_vegetation)
    terrain.scatter_litter(site_col, lambda x, y: exclude_vegetation(x, y, tall=False))
    access.build_access(site_col)
    print(f"[build] site {time.time() - t0:.1f}s", flush=True)

    if forest_mode != "none":
        from mori import flora
        flora.build_forest(exclude_vegetation, density=1.0 if forest_mode == "full" else 0.35)
        print(f"[build] forest {time.time() - t0:.1f}s", flush=True)

    structures.build_villa().emit()
    structures.build_interior().emit()
    structures.build_props().emit()
    print(f"[build] villa {time.time() - t0:.1f}s", flush=True)

    shot.setup_world(preset)
    sun = shot.setup_sun(preset)
    shot.setup_mist(preset)
    shot.scale_interior_lights(preset)

    from mori import mats, polish
    polish.upgrade_foliage()
    polish.sun_through_canopy(sun)
    polish.dirty_edges([mats.concrete(), mats.roof_membrane(), mats.steel(),
                        mats.corten(), mats.stone(), mats.oak_deck()])
    _ = terrain_height
    print(f"[build] total {time.time() - t0:.1f}s", flush=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--preset", default="golden")
    ap.add_argument("--views", default="arrival")
    ap.add_argument("--out", default="shots/blender")
    ap.add_argument("--samples", type=int, default=128)
    ap.add_argument("--width", type=int, default=1600)
    ap.add_argument("--height", type=int, default=900)
    ap.add_argument("--forest", default="full", choices=["full", "light", "none"])
    ap.add_argument("--save-blend", default="")
    args = ap.parse_args(argv)

    for name in args.views.split(","):
        v = VIEWS[name.strip()]
        add_camera_clearance(v["pos"], v["look"])

    build(args.preset, args.forest)
    scene = shot.setup_render(args.width, args.height, args.samples)
    shot.set_exposure(args.preset)
    # Lens character (grain, aberration, vignette, bloom) is applied in
    # ffmpeg at mux time — Blender 5's compositor moved to a node-group API
    # whose sockets differ per build, and post is not worth that fragility.

    os.makedirs(args.out, exist_ok=True)
    for name in args.views.split(","):
        name = name.strip()
        v = VIEWS[name]
        cam = shot.add_camera(f"cam_{name}", v["pos"], v["look"], v["lens"], v["fstop"])
        scene.camera = cam
        scene.render.filepath = os.path.join(args.out, f"{name}-{args.preset}.png")
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"[render] {name}-{args.preset} {time.time() - t0:.1f}s "
              f"-> {scene.render.filepath}", flush=True)

    if args.save_blend:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args.save_blend))


if __name__ == "__main__":
    main()
