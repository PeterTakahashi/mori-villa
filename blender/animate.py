"""
Render the property film: a sequence of slow camera moves, one PNG per frame.

  blender -b -P blender/animate.py -- --out frames --width 1920 --height 1080 \
      --samples 32 --fps 24

Frames land in <out>/<NN>_<shot>_####.png; scripts/make_video.sh muxes them.
Shots are grouped by time-of-day so the scene is rebuilt once per lighting
setup rather than once per shot.
"""
import argparse
import os
import sys
import time

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import render as R  # noqa: E402  (reuses build/exclusion from the stills script)
from mori import shot  # noqa: E402
from mori.noise import terrain_height  # noqa: E402


def ease(t):
    """Smoothstep — the move starts and stops without a jolt."""
    return t * t * (3 - 2 * t)


# Each shot: camera travels from `a` to `b` while looking from `look_a` to
# `look_b`. Seconds are wall-clock at the chosen fps.
SHOTS = [
    # the road in — the house only appears at the end of the move
    dict(name="road", preset="golden", seconds=2.5, lens=40, fstop=8.0, ground=True,
         a=(15.5, -63.0, 1.75), b=(8.2, -41.0, 1.75),
         look_a=(7.0, -34.0, 2.0), look_b=(2.0, -14.0, 5.4)),
    # ground=True: the Z component is eye height above the terrain, not an
    # absolute altitude. The site rises 3-4 m toward the arrival side, so a
    # fixed Z buries the camera.
    dict(name="arrival", preset="golden", seconds=2.5, lens=35, fstop=8.0, ground=True,
         a=(-17.0, -42.0, 1.75), b=(-11.5, -27.0, 1.75),
         look_a=(0.0, -4.0, 5.0), look_b=(1.0, -2.0, 5.2)),
    dict(name="float", preset="golden", seconds=2.5, lens=35, fstop=8.0, ground=True,
         a=(-31.0, 12.0, 1.65), b=(-24.0, 27.0, 1.80),
         look_a=(-2.0, 0.0, 4.8), look_b=(-3.0, 3.0, 5.2)),
    dict(name="pool", preset="golden", seconds=2.5, lens=28, fstop=4.0,
         a=(-11.3, 2.4, 4.95), b=(-8.6, 6.4, 4.85),
         look_a=(1.5, 10.5, 3.7), look_b=(4.0, 12.0, 3.6)),
    dict(name="living", preset="golden", seconds=2.5, lens=24, fstop=4.0,
         a=(-3.2, -4.2, 5.42), b=(-1.4, -1.6, 5.30),
         look_a=(3.0, 8.5, 4.4), look_b=(5.0, 10.0, 4.2)),
    dict(name="night", preset="night", seconds=2.5, lens=45, fstop=8.0,
         a=(34.0, 40.0, 20.0), b=(12.0, 48.0, 16.0),
         look_a=(0.0, 1.0, 4.5), look_b=(0.0, 1.0, 4.5)),
]


def aim(cam, position, look_at):
    cam.location = position
    direction = Vector(look_at) - Vector(position)
    cam.data.dof.focus_distance = max(0.6, direction.length)
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="frames")
    ap.add_argument("--width", type=int, default=1920)
    ap.add_argument("--height", type=int, default=1080)
    ap.add_argument("--samples", type=int, default=32)
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--only", default="")
    args = ap.parse_args(argv)

    shots = [s for s in SHOTS if not args.only or s["name"] in args.only.split(",")]
    os.makedirs(args.out, exist_ok=True)

    # Keep planting away from every camera path, not just the still viewpoints.
    for s in shots:
        R.add_camera_clearance(s["a"], s["look_a"])
        R.add_camera_clearance(s["b"], s["look_b"])
        # and the midpoint, so a tree cannot drift into frame mid-move
        mid = [(a + b) / 2 for a, b in zip(s["a"], s["b"])]
        mid_look = [(a + b) / 2 for a, b in zip(s["look_a"], s["look_b"])]
        R.add_camera_clearance(mid, mid_look)

    total = sum(int(s["seconds"] * args.fps) for s in shots)
    done = 0
    started = time.time()

    for preset in dict.fromkeys(s["preset"] for s in shots):
        R.build(preset, "full")
        scene = shot.setup_render(args.width, args.height, args.samples)
        shot.set_exposure(preset)

        for index, s in enumerate(SHOTS):
            if s not in shots or s["preset"] != preset:
                continue
            cam = shot.add_camera(f"cam_{s['name']}", s["a"], s["look_a"],
                                  s["lens"], s["fstop"])
            cam.data.clip_start = 0.03
            scene.camera = cam
            n = int(s["seconds"] * args.fps)
            for f in range(n):
                t = ease(f / max(1, n - 1))
                pos = [a + (b - a) * t for a, b in zip(s["a"], s["b"])]
                if s.get("ground"):
                    pos[2] += terrain_height(pos[0], pos[1])
                look = [a + (b - a) * t for a, b in zip(s["look_a"], s["look_b"])]
                aim(cam, pos, look)
                scene.render.filepath = os.path.join(
                    args.out, f"{index:02d}_{s['name']}_{f:04d}.png")
                if os.path.exists(scene.render.filepath):
                    done += 1
                    continue
                t0 = time.time()
                bpy.ops.render.render(write_still=True)
                done += 1
                elapsed = time.time() - started
                eta = elapsed / done * (total - done)
                print(f"[frame] {done}/{total} {s['name']} {f + 1}/{n} "
                      f"{time.time() - t0:.1f}s  eta {eta / 60:.1f}min", flush=True)


main()
