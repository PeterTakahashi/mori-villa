"""
Vegetation — scattering of real, textured tree models.

The placement logic (terrain following, exclusion zones, camera clearance,
even radial density) is the one the procedural version used; only the geometry
changed. What decides realism now is breaking repetition: every instance gets a
full random yaw, a small random lean and non-uniform scale, and the species are
mixed rather than laid down in bands.

The hand-written procedural trees this replaced are kept in
flora_procedural.py.bak — they need no downloads, but no amount of render time
makes a coded cone look like a spruce.
"""
import math

from . import assets
from .build import instance, new_collection
from .noise import Rng, fbm, terrain_height

# species -> (count, inner radius, outer radius, scale range, sink into ground)
# species -> (count, r0, r1, scale range, sink, counts as a canopy tree)
LAYERS = (
    ("conifer",       1500, 13, 150, (0.55, 1.45), 0.30, True),
    ("birch",          620, 15, 138, (0.50, 1.10), 0.20, True),
    ("conifer_young",  900, 11, 100, (0.70, 1.70), 0.12, True),
    ("spruce_small",  2400,  7,  85, (0.45, 1.25), 0.06, False),
)


def build_forest(exclude, density=1.0, collection=None):
    col = collection or new_collection("forest")
    rng = Rng(1337)
    placed = {}

    for kind, count, r0, r1, srange, sink, tall in LAYERS:
        proto = assets.load_tree(kind, col)
        target = int(count * density)
        n = 0
        tries = 0
        while n < target and tries < target * 40:
            tries += 1
            a = rng() * math.tau
            # sqrt keeps the density even in area rather than piling up at r0
            r = r0 + math.sqrt(rng()) * (r1 - r0)
            x, y = math.cos(a) * r, math.sin(a) * r
            if not tall:
                # Understory grows in thickets, not on a lattice. Offsetting
                # each plant toward a coarse noise field breaks the even
                # spacing that otherwise reads as a planted hedge.
                gx = fbm(x * 0.06 + 3.1, y * 0.06 - 7.4, 3) - 0.5
                gy = fbm(x * 0.06 - 5.7, y * 0.06 + 2.2, 3) - 0.5
                x += gx * 9.0
                y += gy * 9.0
                if fbm(x * 0.08, y * 0.08, 2) < 0.42:
                    continue
            if exclude(x, y, tall):
                continue

            s = rng.range(*srange)
            o = instance(
                proto,
                f"{kind}_{n}",
                (x, y, terrain_height(x, y) - sink * s),
                rng() * math.tau,
                # slight non-uniform scale so no two silhouettes match
                (s * rng.range(0.93, 1.07), s * rng.range(0.93, 1.07), s),
                col,
            )
            # a few degrees of lean; forests are not planted to a plumb line
            o.rotation_euler = (
                rng.range(-0.035, 0.035),
                rng.range(-0.035, 0.035),
                o.rotation_euler[2],
            )
            o.hide_render = False
            o.hide_viewport = False
            n += 1
        placed[kind] = n

    print(f"[flora] {placed}", flush=True)
    return col
