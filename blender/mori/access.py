"""
The approach: a single road climbing through the forest, a gravel court, and
one car parked on it. Without these the house reads as a rendering; with them
it reads as a place you drive to.
"""
import math

from . import dims as D
from . import mats
from .build import MeshBuilder, new_collection
from .noise import Rng, terrain_height


# --------------------------------------------------------------- centreline


def _catmull(p0, p1, p2, p3, t):
    t2, t3 = t * t, t * t * t
    return tuple(
        0.5 * ((2 * a1) + (-a0 + a2) * t + (2 * a0 - 5 * a1 + 4 * a2 - a3) * t2
               + (-a0 + 3 * a1 - 3 * a2 + a3) * t3)
        for a0, a1, a2, a3 in zip(p0, p1, p2, p3)
    )


def road_points(samples_per_span=14):
    """Smooth centreline through ROAD_NODES, ending at the parking court."""
    nodes = list(D.ROAD_NODES)
    pts = []
    ext = [nodes[0]] + nodes + [nodes[-1]]
    for i in range(len(ext) - 3):
        for s in range(samples_per_span):
            pts.append(_catmull(ext[i], ext[i + 1], ext[i + 2], ext[i + 3],
                                s / samples_per_span))
    pts.append(nodes[-1])
    return pts


_CACHED = None


def road_distance(x, y):
    """Approximate distance from a point to the road centreline."""
    global _CACHED
    if _CACHED is None:
        _CACHED = road_points(8)
    best = 1e9
    for px, py in _CACHED:
        d = (px - x) ** 2 + (py - y) ** 2
        if d < best:
            best = d
    return math.sqrt(best)


def on_parking(x, y, margin=1.0):
    return (D.PARK_X0 - margin < x < D.PARK_X1 + margin
            and D.PARK_Y0 - margin < y < D.PARK_Y1 + margin)


# ------------------------------------------------------------------- build


def build_access(col=None):
    col = col or new_collection("access")
    _road(col)
    _parking(col)
    _vehicles(col)
    return col


def _vehicles(col):
    """A real Cybertruck on the court and two chargers against the kerb.
    Both are Sketchfab CC-BY models — see ATTRIBUTION.md."""
    from . import assets
    root, _ = assets.load_gltf_prop("cybertruck", col)
    z = terrain_height(*D.CAR_POS) + 0.07
    root.location = (D.CAR_POS[0], D.CAR_POS[1], root.location.z + z)
    root.rotation_euler = (root.rotation_euler[0], root.rotation_euler[1],
                           root.rotation_euler[2] + D.CAR_HEADING)
    for i, x in enumerate((D.PARK_X0 + 1.6, D.PARK_X0 + 3.4)):
        y = D.PARK_Y1 - 0.9
        sc, _objs = assets.load_gltf_prop("supercharger", col)
        sc.name = f"supercharger_{i}"
        sc.location = (x, y, sc.location.z + terrain_height(x, y) + 0.07)
        sc.rotation_euler = (sc.rotation_euler[0], sc.rotation_euler[1],
                             sc.rotation_euler[2] + math.pi)


def _road(col):
    """A ribbon of asphalt following the centreline, sitting a little proud of
    the ground so it never disappears into the terrain."""
    mb = MeshBuilder()
    shoulder = MeshBuilder()
    pts = road_points(14)
    half = D.ROAD_WIDTH / 2

    def side(i):
        a = pts[max(0, i - 1)]
        b = pts[min(len(pts) - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        m = math.hypot(dx, dy) or 1.0
        return (-dy / m, dx / m)

    left, right, lz = [], [], []
    for i, (x, y) in enumerate(pts):
        nx, ny = side(i)
        z = terrain_height(x, y) + 0.025
        left.append((x + nx * half, y + ny * half, z))
        right.append((x - nx * half, y - ny * half, z))
        lz.append(z)

    for i in range(len(pts) - 1):
        mb.add_quad(left[i], right[i], right[i + 1], left[i + 1], smooth=True, uv=False)
        # graded shoulders either side
        for a, b, out in ((left[i], left[i + 1], 1), (right[i], right[i + 1], -1)):
            nx, ny = side(i)
            w = 2.4 * out
            a2 = (a[0] + nx * w, a[1] + ny * w, terrain_height(a[0] + nx * w, a[1] + ny * w))
            b2 = (b[0] + nx * w, b[1] + ny * w, terrain_height(b[0] + nx * w, b[1] + ny * w))
            if out > 0:
                shoulder.add_quad(a, a2, b2, b, smooth=True, uv=False)
            else:
                shoulder.add_quad(a2, a, b, b2, smooth=True, uv=False)

    mb.to_object("road", mats.asphalt(), col)
    shoulder.to_object("road_shoulder", mats.forest_floor(), col)


def _parking(col):
    """Gravel court, edged with a low stone kerb."""
    mb = MeshBuilder()
    nx = int((D.PARK_X1 - D.PARK_X0) / 1.2)
    ny = int((D.PARK_Y1 - D.PARK_Y0) / 1.2)
    mb.add_grid(D.PARK_X0, D.PARK_X1, D.PARK_Y0, D.PARK_Y1, nx, ny,
                lambda x, y: terrain_height(x, y) + 0.03)
    mb.to_object("parking", mats.gravel(), col)

    kerb = MeshBuilder()
    rng = Rng(7788)
    for i in range(30):
        t = i / 29
        x = D.PARK_X0 + (D.PARK_X1 - D.PARK_X0) * t
        for y in (D.PARK_Y0, D.PARK_Y1):
            z = terrain_height(x, y)
            s = 0.22 + rng() * 0.18
            kerb.add_box(x - s, x + s, y - 0.22, y + 0.22, z - 0.1, z + 0.16)
    kerb.to_object("parking_kerb", mats.stone(), col)


# --------------------------------------------------------------------- car


def _car(col):
    """A boxy matte-black SUV. Squared-off bodies read as convincing at this
    distance far more reliably than an attempt at a curved one."""
    body = MeshBuilder()
    glassmb = MeshBuilder()
    trim = MeshBuilder()
    rubber = MeshBuilder()
    lights = MeshBuilder()

    # Real proportions matter more than detail: 1.85 m tall overall, a 0.86 m
    # deep flank, 0.80 m wheels that stand proud of the body.
    L = 4.80
    W = 1.74                       # body sides, narrower than the track
    wheel_r = 0.40
    track = 0.87                   # wheel centre-line offset
    floor = 0.36                   # sill height
    body_top = floor + 0.86
    roof = body_top + 0.63

    body.add_box(-L / 2, L / 2, -W / 2, W / 2, floor, body_top)
    # greenhouse, inset and set back over the rear two thirds
    gx0, gx1 = -L / 2 + 0.62, L / 2 - 1.28
    gy = W / 2 - 0.05
    body.add_box(gx0, gx1, -gy, gy, body_top, roof)
    # glazing just proud of the pillars
    glassmb.add_box(gx0 + 0.10, gx1 - 0.10, -gy - 0.012, -gy + 0.012, body_top + 0.06, roof - 0.10)
    glassmb.add_box(gx0 + 0.10, gx1 - 0.10, gy - 0.012, gy + 0.012, body_top + 0.06, roof - 0.10)
    glassmb.add_box(gx1 - 0.012, gx1 + 0.012, -gy + 0.08, gy - 0.08, body_top + 0.06, roof - 0.08)
    glassmb.add_box(gx0 - 0.012, gx0 + 0.012, -gy + 0.08, gy - 0.08, body_top + 0.06, roof - 0.08)

    # roof rails
    for sy in (-1, 1):
        trim.add_box(gx0 + 0.2, gx1 - 0.2, sy * (gy - 0.18) - 0.035, sy * (gy - 0.18) + 0.035,
                     roof, roof + 0.07)
    # bumpers and sills
    trim.add_box(-L / 2 - 0.04, -L / 2 + 0.20, -W / 2, W / 2, floor - 0.10, floor + 0.30)
    trim.add_box(L / 2 - 0.20, L / 2 + 0.04, -W / 2, W / 2, floor - 0.10, floor + 0.30)
    for sy in (-1, 1):
        trim.add_box(-L / 2 + 1.0, L / 2 - 1.0, sy * (W / 2 - 0.02), sy * (W / 2 + 0.04),
                     floor - 0.10, floor + 0.08)

    # lamps
    for sx, z in ((L / 2 + 0.02, floor + 0.66), (-L / 2 - 0.02, floor + 0.62)):
        lights.add_box(sx - 0.03, sx + 0.03, -W / 2 + 0.16, -W / 2 + 0.58, z, z + 0.12)
        lights.add_box(sx - 0.03, sx + 0.03, W / 2 - 0.58, W / 2 - 0.16, z, z + 0.12)

    # wheels standing proud of the flanks, with arch flares bridging the gap
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx = sx * (L / 2 - 1.05)
            cy = sy * track
            rubber.add_tube((cx, cy - 0.14 * sy, wheel_r), (cx, cy + 0.14 * sy, wheel_r),
                            wheel_r, wheel_r, 26)
            trim.add_tube((cx, cy + 0.13 * sy, wheel_r), (cx, cy + 0.16 * sy, wheel_r),
                          wheel_r * 0.60, wheel_r * 0.60, 22)
            # flare: a shallow blister from the body side out over the tyre
            trim.add_box(cx - 0.66, cx + 0.66, sy * (W / 2 - 0.02), sy * (track + 0.16),
                         floor + 0.10, floor + 0.44)
            trim.add_box(cx - 0.66, cx + 0.66, sy * (W / 2 - 0.02), sy * (track + 0.14),
                         floor - 0.06, floor + 0.12)

    z0 = terrain_height(*D.CAR_POS) + 0.07
    parts = [
        (body, mats.car_paint(), "car_body"),
        (glassmb, mats.car_glass(), "car_glass"),
        (trim, mats.car_trim(), "car_trim"),
        (rubber, mats.car_tyre(), "car_tyres"),
        (lights, mats.lamp("car_lamp", (1.0, 0.92, 0.80, 1), 6.0), "car_lights"),
    ]
    for mb, mat, name in parts:
        obj = mb.to_object(name, mat, col)
        obj.location = (D.CAR_POS[0], D.CAR_POS[1], z0)
        obj.rotation_euler = (0.0, 0.0, D.CAR_HEADING)
