"""Site: the graded clearing, the forest floor, boulders and the stone path."""
import math

from . import dims as D
from . import mats
from .build import MeshBuilder, instance, new_collection
from .noise import Rng, fbm, terrain_height


def build_terrain():
    col = new_collection("site")
    mb = MeshBuilder()
    half = D.SITE_SIZE / 2
    # ~0.8 m resolution: fine enough that the undulation reads under raking light
    n = int(D.SITE_SIZE / 0.8)
    mb.add_grid(-half, half, -half, half, n, n, terrain_height)
    obj = mb.to_object("terrain", mats.forest_floor(), col)
    return obj, col


def build_path(col):
    """Stone slabs stepping up from the parking clearing to the stair."""
    mb = MeshBuilder()
    rng = Rng(4242)
    for i in range(22):
        t = i / 21
        # from the foot of the stair out to the parking court
        y = -12.2 - t * 8.6
        x = t * 3.4 + math.sin(t * 2.6) * 1.4
        z = terrain_height(x, y)
        w = 0.75 + rng() * 0.25
        d = 0.45 + rng() * 0.15
        a = math.sin(t * 2.3) * 0.5 + (rng() - 0.5) * 0.16
        ca, sa = math.cos(a), math.sin(a)
        # rotated slab, built as an explicit quad prism
        corners = []
        for sx, sy in ((-w, -d), (w, -d), (w, d), (-w, d)):
            corners.append((x + sx * ca - sy * sa, y + sx * sa + sy * ca))
        base = len(mb.verts)
        for cx, cy in corners:
            mb.verts.append((cx, cy, z - 0.1))
        for cx, cy in corners:
            mb.verts.append((cx, cy, z + 0.05))
        mb.faces.append([base + 3, base + 2, base + 1, base])
        mb.smooth.append(False)
        mb.faces.append([base + 4, base + 5, base + 6, base + 7])
        mb.smooth.append(False)
        for k in range(4):
            nk = (k + 1) % 4
            mb.faces.append([base + k, base + nk, base + 4 + nk, base + 4 + k])
            mb.smooth.append(False)
    return mb.to_object("path", mats.stone(), col)


def _rock_proto(seed, col):
    """A lumpy boulder — icosphere-ish, pushed around by noise."""
    mb = MeshBuilder()
    rng = Rng(seed)
    rings, segs = 7, 12
    verts = []
    for i in range(rings + 1):
        phi = math.pi * i / rings
        for j in range(segs):
            th = 2 * math.pi * j / segs
            x = math.sin(phi) * math.cos(th)
            y = math.sin(phi) * math.sin(th)
            z = math.cos(phi)
            r = 0.72 + fbm(x * 2.2 + seed, y * 2.2 + z, 3) * 0.62
            verts.append((x * r, y * r, z * r * 0.62))
    mb.verts = verts
    for i in range(rings):
        for j in range(segs):
            a = i * segs + j
            b = i * segs + (j + 1) % segs
            c = (i + 1) * segs + (j + 1) % segs
            d = (i + 1) * segs + j
            mb.faces.append([a, b, c, d])
            mb.smooth.append(True)
    _ = rng
    obj = mb.to_object(f"rock_proto_{seed}", mats.stone(), col)
    obj.hide_render = True
    obj.hide_viewport = True
    return obj


def scatter_rocks(col, exclude):
    _ex = lambda x, y: exclude(x, y)  # noqa: E731
    protos = [_rock_proto(s, col) for s in (11, 23, 37)]
    rng = Rng(90210)
    placed = 0
    tries = 0
    while placed < 120 and tries < 3000:
        tries += 1
        a = rng() * math.tau
        r = 12 + rng() * 105
        x, y = math.cos(a) * r, math.sin(a) * r
        if _ex(x, y):
            continue
        s = 0.35 + rng() * 1.7
        proto = protos[int(rng() * len(protos)) % len(protos)]
        obj = instance(proto, f"rock_{placed}", (x, y, terrain_height(x, y) - s * 0.28),
                       rng() * math.tau, s, col)
        obj.rotation_euler = (rng.range(-0.25, 0.25), rng.range(-0.25, 0.25), rng() * math.tau)
        placed += 1
    return placed


def scatter_litter(col, exclude, near_radius=70.0):
    """Twigs, cones and leaf drift on the forest floor.

    A scanned ground texture gets the colour and the grain right but stays
    perfectly flat. What reads as a real floor is the loose stuff lying *on*
    it, catching its own light and casting its own tiny shadows — and it piles
    up unevenly rather than sprinkling."""
    twigs = MeshBuilder()
    leaves = MeshBuilder()
    rng = Rng(20260727)
    placed = 0
    tries = 0
    while placed < 2600 and tries < 40000:
        tries += 1
        a = rng() * math.tau
        # clump: most litter sits in drifts, not on a uniform grid
        r = 6 + (rng() ** 0.55) * near_radius
        cx, cy = math.cos(a) * r, math.sin(a) * r
        if exclude(cx, cy):
            continue
        clump = 1 + int(rng() * 5)
        for _ in range(clump):
            x = cx + rng.range(-0.9, 0.9)
            y = cy + rng.range(-0.9, 0.9)
            z = terrain_height(x, y)
            if rng() < 0.45:
                ln = rng.range(0.10, 0.34)
                ang = rng() * math.tau
                rad = rng.range(0.006, 0.016)
                twigs.add_tube((x, y, z + rad),
                               (x + math.cos(ang) * ln, y + math.sin(ang) * ln,
                                z + rad + rng.range(-0.008, 0.012)),
                               rad, rad * 0.7, 4, smooth=False, cap=False)
            else:
                s2 = rng.range(0.035, 0.085)
                yaw = rng() * math.tau
                ca, sa = math.cos(yaw), math.sin(yaw)
                tilt = rng.range(-0.25, 0.25)
                leaves.add_quad(
                    (x - ca * s2, y - sa * s2, z + 0.004),
                    (x + sa * s2 * 0.6, y - ca * s2 * 0.6, z + 0.004 + tilt * s2),
                    (x + ca * s2, y + sa * s2, z + 0.004),
                    (x - sa * s2 * 0.6, y + ca * s2 * 0.6, z + 0.004 - tilt * s2),
                    uv=False,
                )
            placed += 1
    twigs.to_object("litter_twigs", mats.bark(), col)
    leaves.to_object("litter_leaves", mats.leaves(), col)
    return placed


def scatter_logs(col, exclude):
    mb = MeshBuilder()
    rng = Rng(5150)
    placed = 0
    tries = 0
    while placed < 22 and tries < 500:
        tries += 1
        a = rng() * math.tau
        r = 18 + rng() * 85
        x, y = math.cos(a) * r, math.sin(a) * r
        if exclude(x, y):
            continue
        length = 3 + rng() * 6
        ang = rng() * math.tau
        z = terrain_height(x, y) + 0.22
        dx, dy = math.cos(ang) * length / 2, math.sin(ang) * length / 2
        rad = 0.18 + rng() * 0.14
        mb.add_tube((x - dx, y - dy, z), (x + dx, y + dy, z), rad, rad * 0.82, 9)
        placed += 1
    return mb.to_object("fallen_logs", mats.bark(), col)
