"""
The house: structure, envelope, deck, pool, sauna, stair and the interior.

Geometry is grouped by material into a handful of meshes. All coordinates are
Blender world metres (Z up); the numbers match blender/mori/dims.py.
"""
import math

from . import dims as D
from . import mats
from .build import MeshBuilder, new_collection
from .noise import Rng, terrain_height


class Group:
    """Collects geometry per material, then emits one object per material."""

    def __init__(self, name):
        self.name = name
        self.collection = new_collection(name)
        self._builders: dict[str, MeshBuilder] = {}
        self._mats: dict[str, object] = {}

    def b(self, key, material) -> MeshBuilder:
        if key not in self._builders:
            self._builders[key] = MeshBuilder()
            self._mats[key] = material
        return self._builders[key]

    def emit(self):
        objs = []
        for key, mb in self._builders.items():
            if len(mb) == 0:
                continue
            objs.append(mb.to_object(f"{self.name}_{key}", self._mats[key], self.collection))
        return objs


# ------------------------------------------------------------------ villa


def build_villa() -> Group:
    g = Group("villa")

    steel = lambda: g.b("steel", mats.steel())          # noqa: E731
    conc = lambda: g.b("concrete", mats.concrete())     # noqa: E731
    glass = lambda: g.b("glass", mats.glass())          # noqa: E731
    corten = lambda: g.b("corten", mats.corten())       # noqa: E731
    deckwood = lambda: g.b("deck", mats.oak_deck())     # noqa: E731
    soffit = lambda: g.b("soffit", mats.oak_soffit())   # noqa: E731
    inwood = lambda: g.b("interior_wood", mats.oak_interior())  # noqa: E731

    _understructure(g, steel, conc)
    _slab(g, conc, steel)
    _decking(g, deckwood, inwood)
    _roof(g, g.b("roof", mats.roof_membrane()), soffit, steel)
    _roof_columns(steel)
    _envelope(g, steel, glass, inwood, soffit)
    _corten_volume(g, corten, glass, steel)
    _balustrade(glass, steel)
    _stair(steel, conc)
    _sauna(g, steel, glass, deckwood)
    _pool(g, conc)
    _level_two(g, steel, glass, corten, conc, soffit, deckwood, inwood)
    _terrace(g, deckwood, glass, steel, conc)
    _internal_stair(steel, inwood)
    _external_stair(steel)
    return g


# ------------------------------------------------------------------ level 2


def _level_two(g, steel, glass, corten, conc, soffit, deckwood, inwood):
    """A smaller volume set back over the western half. The floor plate it
    stands on is the level-one roof, so the eastern half stays open as a
    terrace and the whole composition reads as two stacked, shifted plates."""
    z0, z1 = D.L2_FLOOR_Z, D.L2_CEIL_Z

    # finished floor over the structural slab
    inwood().add_box(D.L2_X0, D.L2_X1, D.L2_Y0, D.L2_Y1, D.ROOF_TOP, z0)

    # south and west glazed, north closed in corten, east is the stair wall
    _glazed_wall(steel, glass, "x", D.L2_Y1, D.L2_X0, D.L2_X1, spacing=1.92,
                 z0=z0, z1=D.L2_GLASS_TOP)
    _glazed_wall(steel, glass, "y", D.L2_X0, D.L2_Y0, D.L2_Y1, spacing=1.85,
                 z0=z0, z1=D.L2_GLASS_TOP)
    corten().add_box(D.L2_X0, D.L2_X1, D.L2_Y0 - 0.1, D.L2_Y0, z0, 8.9)
    corten().add_box(D.L2_X0, D.L2_X1, D.L2_Y0 - 0.1, D.L2_Y0, 9.5, z1)
    glass().add_box(D.L2_X0, D.L2_X1, D.L2_Y0 - 0.04, D.L2_Y0 - 0.02, 8.9, 9.5)
    corten().add_box(D.L2_X1, D.L2_X1 + 0.1, D.L2_Y0, 1.2, z0, z1)
    glass().add_box(D.L2_X1 - 0.006, D.L2_X1 + 0.006, 1.2, D.L2_Y1, z0, D.L2_GLASS_TOP)
    steel().add_box(D.L2_X1 - 0.055, D.L2_X1 + 0.055, 1.15, 1.25, z0, z1)

    # ceiling and cantilevered roof
    soffit().add_box(D.L2_X0, D.L2_X1, D.L2_Y0, D.L2_Y1, z1, z1 + 0.05)
    g.b("roof", mats.roof_membrane()).add_box(
        D.L2_ROOF_X0, D.L2_ROOF_X1, D.L2_ROOF_Y0, D.L2_ROOF_Y1,
        D.L2_ROOF_BOTTOM, D.L2_ROOF_TOP)
    _standing_seams(g, D.L2_ROOF_X0, D.L2_ROOF_X1, D.L2_ROOF_Y0, D.L2_ROOF_Y1,
                    D.L2_ROOF_TOP)
    soffit().add_box(D.L2_ROOF_X0 + 0.12, D.L2_ROOF_X1 - 0.12,
                     D.L2_ROOF_Y0 + 0.12, D.L2_ROOF_Y1 - 0.12,
                     D.L2_ROOF_BOTTOM - 0.08, D.L2_ROOF_BOTTOM)
    f = 0.05
    steel().add_box(D.L2_ROOF_X0, D.L2_ROOF_X1, D.L2_ROOF_Y0, D.L2_ROOF_Y0 + f,
                    D.L2_ROOF_BOTTOM, D.L2_ROOF_TOP)
    steel().add_box(D.L2_ROOF_X0, D.L2_ROOF_X1, D.L2_ROOF_Y1 - f, D.L2_ROOF_Y1,
                    D.L2_ROOF_BOTTOM, D.L2_ROOF_TOP)
    steel().add_box(D.L2_ROOF_X0, D.L2_ROOF_X0 + f, D.L2_ROOF_Y0, D.L2_ROOF_Y1,
                    D.L2_ROOF_BOTTOM, D.L2_ROOF_TOP)
    steel().add_box(D.L2_ROOF_X1 - f, D.L2_ROOF_X1, D.L2_ROOF_Y0, D.L2_ROOF_Y1,
                    D.L2_ROOF_BOTTOM, D.L2_ROOF_TOP)

    # slender columns carrying the upper roof out over the balcony
    for x, y in ((D.L2_ROOF_X0 + 0.5, D.L2_ROOF_Y1 - 0.5),
                 (-3.0, D.L2_ROOF_Y1 - 0.5),
                 (D.L2_ROOF_X1 - 0.5, D.L2_ROOF_Y1 - 0.5),
                 (D.L2_ROOF_X1 - 0.5, 0.0),
                 (D.L2_ROOF_X1 - 0.5, D.L2_ROOF_Y0 + 0.5)):
        steel().add_box(x - 0.05, x + 0.05, y - 0.05, y + 0.05, D.L2_FLOOR_Z, D.L2_ROOF_BOTTOM)

    # narrow balcony south of the glass, with a frameless rail
    deckwood().add_box(D.L2_X0, D.L2_ROOF_X1 - 0.2, D.L2_Y1, D.L2_ROOF_Y1 - 0.3,
                       D.ROOF_TOP, D.ROOF_TOP + 0.04)
    bz = D.ROOF_TOP + 0.04
    glass().add_box(D.L2_X0, D.L2_ROOF_X1 - 0.2, D.L2_ROOF_Y1 - 0.32, D.L2_ROOF_Y1 - 0.30,
                    bz, bz + 1.05)
    steel().add_box(D.L2_X0, D.L2_ROOF_X1 - 0.2, D.L2_ROOF_Y1 - 0.35, D.L2_ROOF_Y1 - 0.27,
                    bz + 1.05, bz + 1.09)
    _ = conc


def _terrace(g, deckwood, glass, steel, conc):
    """Open deck on the eastern half of the level-one roof: onsen tub, a pair
    of loungers and the view over the canopy."""
    z = D.TERRACE_Z
    for y in _board_runs(D.TERRACE_Y0, D.TERRACE_Y1):
        deckwood().add_box(D.TERRACE_X0, D.TERRACE_X1, y[0], y[1], z - 0.04, z)

    # rail around the open edges
    t = 0.008
    for x0, x1, y0, y1 in (
        (D.TERRACE_X0, D.TERRACE_X1, D.TERRACE_Y1 - t, D.TERRACE_Y1 + t),
        (D.TERRACE_X0, D.EXT_STAIR_X - 0.8, D.TERRACE_Y0 - t, D.TERRACE_Y0 + t),
        (D.TERRACE_X1 - t, D.TERRACE_X1 + t, D.TERRACE_Y0, D.TERRACE_Y1),
    ):
        glass().add_box(x0, x1, y0, y1, z, z + 1.06)
        steel().add_box(x0 - 0.02, x1 + 0.02, y0 - 0.02, y1 + 0.02, z + 1.06, z + 1.10)

    # onsen tub, cut into the deck and looking south over the trees
    tx0, tx1, ty0, ty1 = 6.6, 9.6, 4.2, 6.6
    g.b("stone_t", mats.stone()).add_box(tx0 - 0.2, tx1 + 0.2, ty0 - 0.2, ty1 + 0.2,
                                         z - 0.02, z + 0.62)
    g.b("tile", mats.pool_tile()).add_box(tx0, tx1, ty0, ty1, z + 0.02, z + 0.10)
    g.b("water", mats.water()).add_box(tx0 + 0.02, tx1 - 0.02, ty0 + 0.02, ty1 - 0.02,
                                       z + 0.06, z + 0.54)
    # a low bench and two loungers
    deckwood().add_box(3.4, 5.6, 5.0, 5.7, z, z + 0.42)
    for x in (3.2, 4.6):
        g.b("linen_t", mats.linen()).add_box(x - 0.34, x + 0.34, -3.2, -1.3, z + 0.26, z + 0.34)
        g.b("linen_t", mats.linen()).add_box(x - 0.34, x + 0.34, -4.0, -3.25, z + 0.34, z + 0.78)
    _ = conc


_HOUSING: dict = {}
_FURNITURE_COLLECTION = []


def _place_furniture(name, location, rotation_z=0.0):
    """Drop a scanned furniture asset in place, if it is on disk."""
    from . import assets
    try:
        root, _objs = assets.load_furniture(
            name, _FURNITURE_COLLECTION[0] if _FURNITURE_COLLECTION else None,
            location, rotation_z)
        return root
    except (FileNotFoundError, KeyError) as exc:
        print(f"[structures] furniture {name} skipped: {exc}", flush=True)
        return None


def _board_runs(y0, y1, board=0.185, gap=0.014):
    runs = []
    y = y0 + board / 2
    while y < y1:
        runs.append((y - board / 2, y + board / 2))
        y += board + gap
    return runs


def _internal_stair(steel, inwood):
    """Open steel flight rising through the well in the level-one roof."""
    x0, x1 = D.WELL_X0 + 0.18, D.WELL_X1 - 0.18
    steps = 19
    rise = (D.L2_FLOOR_Z - D.FLOOR_Z) / steps
    run = (D.WELL_Y1 - 0.25 - (D.WELL_Y0 + 0.25)) / steps
    for i in range(steps):
        z = D.FLOOR_Z + rise * (i + 1)
        y = D.WELL_Y0 + 0.25 + run * (i + 0.5)
        inwood().add_box(x0, x1, y - run * 0.44, y + run * 0.44, z - 0.055, z)
    for sx in (x0, x1):
        steel().add_box(sx - 0.03, sx + 0.03, D.WELL_Y0 + 0.2, D.WELL_Y1 - 0.2,
                        D.FLOOR_Z, D.FLOOR_Z + 0.05)
    # a slim balustrade beside the well on the upper floor
    steel().add_box(D.WELL_X1 - 0.03, D.WELL_X1 + 0.03, D.WELL_Y0, D.WELL_Y1,
                    D.L2_FLOOR_Z, D.L2_FLOOR_Z + 1.02)


def _external_stair(steel):
    """Straight flight on the east deck up to the roof terrace."""
    steps = 18
    rise = (D.TERRACE_Z - (D.DECK_Z + 0.02)) / steps
    run = (D.EXT_STAIR_Y1 - D.EXT_STAIR_Y0) / steps
    for i in range(steps):
        z = D.DECK_Z + 0.02 + rise * (i + 1)
        y = D.EXT_STAIR_Y0 + run * (i + 0.5)
        steel().add_box(D.EXT_STAIR_X - 0.65, D.EXT_STAIR_X + 0.65,
                        y - run * 0.42, y + run * 0.42, z - 0.05, z)
    for sx in (D.EXT_STAIR_X - 0.65, D.EXT_STAIR_X + 0.65):
        steel().add_box(sx - 0.03, sx + 0.03, D.EXT_STAIR_Y0, D.EXT_STAIR_Y1,
                        D.DECK_Z, D.TERRACE_Z)


def _understructure(g, steel, conc):
    for x in D.COLUMN_XS:
        for y in D.COLUMN_YS:
            ground = terrain_height(x, y)
            steel().add_box(x - 0.08, x + 0.08, y - 0.08, y + 0.08, ground - 0.1, D.SLAB_BOTTOM)
            conc().add_box(x - 0.35, x + 0.35, y - 0.35, y + 0.35, ground - 0.22, ground + 0.1)
    core_ground = terrain_height(0.0, -5.7)
    conc().add_box(-1.5, 1.5, -6.4, -4.9, core_ground - 0.4, D.SLAB_BOTTOM)


def _slab(g, conc, steel):
    conc().add_box(-D.DECK_X, D.DECK_X, D.DECK_Y0, D.DECK_Y1, D.SLAB_BOTTOM, D.DECK_Z)
    # recessed shadow gap so the 480mm plate reads thin from outside
    s = 0.055
    steel().add_box(-D.DECK_X - s, D.DECK_X + s, D.DECK_Y0 - s, D.DECK_Y1 + s,
                    D.DECK_Z - 0.1, D.DECK_Z - 0.02)


def _subtract(runs, a, b):
    out = []
    for s, e in runs:
        if b <= s or a >= e:
            out.append((s, e))
        else:
            if s < a:
                out.append((s, a))
            if b < e:
                out.append((b, e))
    return out


def _decking(g, deckwood, inwood):
    board_w = 0.185
    gap = 0.014
    z = D.DECK_Z + 0.022
    y = D.DECK_Y0 + board_w / 2
    while y < D.DECK_Y1:
        y0, y1 = y - board_w / 2, y + board_w / 2
        runs = [(-D.DECK_X, D.DECK_X)]
        if y1 > D.GLASS_Y0 and y0 < D.GLASS_Y1:
            runs = _subtract(runs, -D.GLASS_X, D.GLASS_X)
        if y1 > D.POOL_Y0 - 0.02 and y0 < D.POOL_Y1 + 0.02:
            runs = _subtract(runs, D.POOL_X0, D.POOL_X1)
        for x0, x1 in runs:
            if x1 - x0 < 0.03:
                continue
            deckwood().add_box(x0, x1, y0, y1, z - 0.042, z)
        y += board_w + gap

    # interior floor: same oak, laid flush and continuous
    inwood().add_box(-D.GLASS_X, D.GLASS_X, D.GLASS_Y0, D.GLASS_Y1, D.DECK_Z - 0.01, D.FLOOR_Z)


def _slab_with_void(builder, x0, x1, y0, y1, z0, z1, vx0, vx1, vy0, vy1):
    """A plate with a rectangular hole punched through it — the stair well."""
    if x0 < vx0:
        builder.add_box(x0, vx0, y0, y1, z0, z1)
    if vx1 < x1:
        builder.add_box(vx1, x1, y0, y1, z0, z1)
    if y0 < vy0:
        builder.add_box(max(x0, vx0), min(x1, vx1), y0, vy0, z0, z1)
    if vy1 < y1:
        builder.add_box(max(x0, vx0), min(x1, vx1), vy1, y1, z0, z1)


def _roof(g, membrane, soffit, steel):
    _slab_with_void(membrane, -D.ROOF_X, D.ROOF_X, D.ROOF_Y0, D.ROOF_Y1,
                    D.ROOF_BOTTOM, D.ROOF_TOP,
                    D.WELL_X0, D.WELL_X1, D.WELL_Y0, D.WELL_Y1)
    _slab_with_void(soffit(), -D.ROOF_X + 0.12, D.ROOF_X - 0.12,
                    D.ROOF_Y0 + 0.12, D.ROOF_Y1 - 0.12,
                    D.ROOF_BOTTOM - 0.085, D.ROOF_BOTTOM,
                    D.WELL_X0, D.WELL_X1, D.WELL_Y0, D.WELL_Y1)
    _standing_seams(g, -D.ROOF_X, D.ROOF_X, D.ROOF_Y0, D.ROOF_Y1, D.ROOF_TOP,
                    void=(D.WELL_X0, D.WELL_X1, D.WELL_Y0, D.WELL_Y1))
    f = 0.05
    steel().add_box(-D.ROOF_X, D.ROOF_X, D.ROOF_Y0, D.ROOF_Y0 + f, D.ROOF_BOTTOM, D.ROOF_TOP)
    steel().add_box(-D.ROOF_X, D.ROOF_X, D.ROOF_Y1 - f, D.ROOF_Y1, D.ROOF_BOTTOM, D.ROOF_TOP)
    steel().add_box(-D.ROOF_X, -D.ROOF_X + f, D.ROOF_Y0, D.ROOF_Y1, D.ROOF_BOTTOM, D.ROOF_TOP)
    steel().add_box(D.ROOF_X - f, D.ROOF_X, D.ROOF_Y0, D.ROOF_Y1, D.ROOF_BOTTOM, D.ROOF_TOP)
    # flue
    steel().add_box(-5.77, -5.43, -3.77, -3.43, D.ROOF_TOP, D.ROOF_TOP + 1.9)


def _standing_seams(g, x0, x1, y0, y1, z, pitch=0.52, void=None):
    """Raised seams across the roof plate.

    A flat roof rendered as one unbroken plane is the loudest CG tell in an
    aerial shot: it has no scale and nothing for light to catch. Real membrane
    and metal roofs are laid in strips, and the raised joint between them reads
    from any distance."""
    seam = g.b("steel", mats.steel())
    x = x0 + pitch
    while x < x1:
        if void and void[0] - 0.1 < x < void[1] + 0.1:
            spans = ((y0, void[2]), (void[3], y1))
        else:
            spans = ((y0, y1),)
        for a, b in spans:
            if b - a > 0.2:
                seam.add_box(x - 0.018, x + 0.018, a, b, z, z + 0.035)
        x += pitch
    # drip edge all the way round
    for a, b, c, d in ((x0, x1, y0, y0 + 0.06), (x0, x1, y1 - 0.06, y1),
                       (x0, x0 + 0.06, y0, y1), (x1 - 0.06, x1, y0, y1)):
        seam.add_box(a, b, c, d, z, z + 0.045)


def _roof_columns(steel):
    for x, y in D.ROOF_COLUMNS:
        steel().add_box(x - 0.05, x + 0.05, y - 0.05, y + 0.05, D.DECK_Z, D.ROOF_BOTTOM)


def _glazed_wall(steel, glass, axis, at, frm, to, spacing=2.05, z0=None, z1=None):
    """Floor-to-ceiling glazing with slim black mullions. axis 'x' means the
    wall runs along X at the given Y."""
    z0 = D.FLOOR_Z if z0 is None else z0
    z1 = D.GLASS_TOP if z1 is None else z1
    length = to - frm
    bays = max(1, round(length / spacing))
    step = length / bays
    t = 0.03

    for i in range(bays + 1):
        p = frm + i * step
        if axis == "x":
            steel().add_box(p - t, p + t, at - 0.055, at + 0.055, z0, z1)
        else:
            steel().add_box(at - 0.055, at + 0.055, p - t, p + t, z0, z1)
    for z in (z0 + 0.03, z1 - 0.03):
        if axis == "x":
            steel().add_box(frm, to, at - 0.05, at + 0.05, z - 0.03, z + 0.03)
        else:
            steel().add_box(at - 0.05, at + 0.05, frm, to, z - 0.03, z + 0.03)

    # real 12mm glass so Cycles refracts through it
    if axis == "x":
        glass().add_box(frm, to, at - 0.006, at + 0.006, z0, z1)
    else:
        glass().add_box(at - 0.006, at + 0.006, frm, to, z0, z1)


def _envelope(g, steel, glass, inwood, soffit):
    _glazed_wall(steel, glass, "x", D.GLASS_Y1, -D.GLASS_X, D.GLASS_X)
    _glazed_wall(steel, glass, "x", D.GLASS_Y0, -D.GLASS_X, D.BED_X0)
    _glazed_wall(steel, glass, "y", -D.GLASS_X, D.GLASS_Y0, D.GLASS_Y1)

    # partition with a 1.8m opening
    inwood().add_box(D.BED_X0 - 0.09, D.BED_X0 + 0.09, D.GLASS_Y0, 0.4, D.FLOOR_Z, D.CEIL_Z)
    inwood().add_box(D.BED_X0 - 0.09, D.BED_X0 + 0.09, 2.2, D.GLASS_Y1, D.FLOOR_Z, D.CEIL_Z)
    inwood().add_box(D.BED_X0 - 0.09, D.BED_X0 + 0.09, 0.4, 2.2, D.CEIL_Z - 0.55, D.CEIL_Z)

    _slab_with_void(soffit(), -D.GLASS_X, D.GLASS_X, D.GLASS_Y0, D.GLASS_Y1,
                    D.CEIL_Z, D.CEIL_Z + 0.05,
                    D.WELL_X0, D.WELL_X1, D.WELL_Y0, D.WELL_Y1)


def _corten_volume(g, corten, glass, steel):
    z0, z1 = D.FLOOR_Z, D.CEIL_Z
    corten().add_box(D.BED_X0, D.BED_X1, D.GLASS_Y0 - 0.1, D.GLASS_Y0, z0, 5.1)
    corten().add_box(D.BED_X0, D.BED_X1, D.GLASS_Y0 - 0.1, D.GLASS_Y0, 5.7, z1)
    glass().add_box(D.BED_X0, D.BED_X1, D.GLASS_Y0 - 0.04, D.GLASS_Y0 - 0.02, 5.1, 5.7)

    corten().add_box(D.GLASS_X, D.GLASS_X + 0.1, D.GLASS_Y0, 1.7, z0, z1)
    corten().add_box(D.GLASS_X, D.GLASS_X + 0.1, 2.5, D.GLASS_Y1, z0, z1)
    glass().add_box(D.GLASS_X + 0.02, D.GLASS_X + 0.04, 1.7, 2.5, z0, z1)
    steel().add_box(D.GLASS_X, D.GLASS_X + 0.1, 1.66, 1.74, z0, z1)
    steel().add_box(D.GLASS_X, D.GLASS_X + 0.1, 2.46, 2.54, z0, z1)

    _glazed_wall(steel, glass, "x", D.GLASS_Y1, D.BED_X0, D.BED_X1, spacing=1.93)


def _balustrade(glass, steel):
    z0 = D.DECK_Z + 0.022
    z1 = z0 + 1.08

    def run(x0, x1, y0, y1):
        glass().add_box(x0, x1, y0, y1, z0, z1)
        steel().add_box(x0 - 0.02, x1 + 0.02, y0 - 0.02, y1 + 0.02, z1, z1 + 0.045)

    t = 0.008
    run(-D.DECK_X, -D.STAIR_HALF_W - 0.3, D.DECK_Y0 - t, D.DECK_Y0 + t)
    run(D.STAIR_HALF_W + 0.3, D.DECK_X, D.DECK_Y0 - t, D.DECK_Y0 + t)
    run(D.POOL_X1, D.DECK_X, D.DECK_Y1 - t, D.DECK_Y1 + t)
    run(D.DECK_X - t, D.DECK_X + t, D.DECK_Y0, D.DECK_Y1)
    run(-D.DECK_X - t, -D.DECK_X + t, D.DECK_Y0, D.DECK_Y1)


def _stair(steel, conc):
    ground = terrain_height(0.0, D.STAIR_Y_BOTTOM)
    steps = 17
    rise = (D.DECK_Z - ground) / steps
    run = (D.STAIR_Y_TOP - D.STAIR_Y_BOTTOM) / steps
    for i in range(steps):
        z = ground + rise * (i + 1)
        y = D.STAIR_Y_BOTTOM + run * (i + 0.5)
        steel().add_box(-D.STAIR_HALF_W, D.STAIR_HALF_W,
                        y - run * 0.43, y + run * 0.43, z - 0.05, z)
    # stringers
    for sx in (-1, 1):
        x = sx * D.STAIR_HALF_W
        length = math.hypot(D.DECK_Z - ground, D.STAIR_Y_TOP - D.STAIR_Y_BOTTOM)
        ang = math.atan2(D.DECK_Z - ground, D.STAIR_Y_TOP - D.STAIR_Y_BOTTOM)
        cy = (D.STAIR_Y_BOTTOM + D.STAIR_Y_TOP) / 2
        cz = (ground + D.DECK_Z) / 2 - 0.16
        dy = math.cos(ang) * length / 2
        dz = math.sin(ang) * length / 2
        steel().add_tube((x, cy - dy, cz - dz), (x, cy + dy, cz + dz), 0.05, 0.05, 4, smooth=False)
    conc().add_box(-1.6, 1.6, D.STAIR_Y_BOTTOM - 2.0, D.STAIR_Y_BOTTOM + 0.2,
                   ground - 0.1, ground + 0.06)


def _sauna(g, steel, glass, deckwood):
    z0 = D.DECK_Z + 0.022
    z1 = D.SAUNA_TOP
    x0, x1, y0, y1 = D.SAUNA_X0, D.SAUNA_X1, D.SAUNA_Y0, D.SAUNA_Y1
    for x, y in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
        steel().add_box(x - 0.035, x + 0.035, y - 0.035, y + 0.035, z0, z1)
    for z in (z0 + 0.03, z1 - 0.03):
        steel().add_box(x0, x1, y0 - 0.03, y0 + 0.03, z - 0.03, z + 0.03)
        steel().add_box(x0, x1, y1 - 0.03, y1 + 0.03, z - 0.03, z + 0.03)
        steel().add_box(x1 - 0.03, x1 + 0.03, y0, y1, z - 0.03, z + 0.03)
    glass().add_box(x0, x1, y0 - 0.006, y0 + 0.006, z0, z1)
    glass().add_box(x0, x1, y1 - 0.006, y1 + 0.006, z0, z1)
    glass().add_box(x1 - 0.006, x1 + 0.006, y0, y1, z0, z1)
    deckwood().add_box(x0 - 0.04, x0 + 0.02, y0, y1, z0, z1)
    g.b("roof", mats.roof_membrane()).add_box(x0 - 0.1, x1 + 0.1, y0 - 0.1, y1 + 0.1, z1, z1 + 0.12)
    deckwood().add_box(x0 + 0.1, x1 - 0.15, y0 + 0.15, y0 + 0.75, z0 + 0.44, z0 + 0.5)
    deckwood().add_box(x0 + 0.1, x1 - 0.15, y1 - 0.85, y1 - 0.15, z0 + 0.86, z0 + 0.92)
    steel().add_box(x0 + 0.24, x0 + 0.6, -0.08, 0.28, z0, z0 + 0.5)
    g.b("ember", mats.ember()).add_box(x0 + 0.27, x0 + 0.57, -0.05, 0.25, z0 + 0.5, z0 + 0.53)


def _pool(g, conc):
    tile = g.b("tile", mats.pool_tile())
    water = g.b("water", mats.water())
    wall = 0.22
    tile.add_box(D.POOL_X0, D.POOL_X1, D.POOL_Y0, D.POOL_Y1, D.POOL_FLOOR_Z, D.POOL_FLOOR_Z + 0.18)
    tile.add_box(D.POOL_X0 - wall, D.POOL_X0, D.POOL_Y0 - wall, D.POOL_Y1 + wall,
                 D.POOL_FLOOR_Z, D.DECK_Z)
    tile.add_box(D.POOL_X1, D.POOL_X1 + wall, D.POOL_Y0 - wall, D.POOL_Y1 + wall,
                 D.POOL_FLOOR_Z, D.DECK_Z)
    tile.add_box(D.POOL_X0 - wall, D.POOL_X1 + wall, D.POOL_Y0 - wall, D.POOL_Y0,
                 D.POOL_FLOOR_Z, D.DECK_Z)
    # infinity lip, 30mm under the surface — permanently wet, so it is much
    # darker and glossier than the dry coping two centimetres away
    g.b("wet", mats.wet_stone()).add_box(D.POOL_X0, D.POOL_X1, D.POOL_Y1, D.POOL_Y1 + 0.1,
                                         D.POOL_FLOOR_Z, D.WATER_Z - 0.03)
    g.b("wet", mats.wet_stone()).add_box(D.POOL_X0 - 0.06, D.POOL_X1 + 0.06,
                                         D.POOL_Y0 - 0.06, D.POOL_Y0,
                                         D.WATER_Z - 0.12, D.WATER_Z + 0.04)
    # the basin hangs below the plate as a second, smaller volume
    conc().add_box(D.POOL_X0 - wall, D.POOL_X1 + wall, D.POOL_Y0 - wall, D.POOL_Y1 + wall,
                   D.POOL_FLOOR_Z - 0.24, D.SLAB_BOTTOM)
    conc().add_box(D.POOL_X0, D.POOL_X1, D.POOL_Y1 + 0.1, D.DECK_Y1,
                   D.DECK_Z - 0.5, D.DECK_Z - 0.42)
    # water body, 400mm deep so absorption has something to work with
    water.add_box(D.POOL_X0 + 0.01, D.POOL_X1 - 0.01, D.POOL_Y0 + 0.01, D.POOL_Y1 + 0.05,
                  D.WATER_Z - 1.2, D.WATER_Z)
    # the sheet spilling over the infinity edge
    water.add_box(D.POOL_X0, D.POOL_X1, D.POOL_Y1 + 0.1, D.POOL_Y1 + 0.115,
                  D.WATER_Z - 0.55, D.WATER_Z)


# --------------------------------------------------------------- interior


def build_interior() -> Group:
    g = Group("interior")
    F = D.FLOOR_Z
    steel = lambda: g.b("steel", mats.steel())            # noqa: E731
    wood = lambda: g.b("wood", mats.oak_interior())       # noqa: E731
    oak = lambda: g.b("oak", mats.oak_deck())             # noqa: E731
    linen = lambda: g.b("linen", mats.linen())            # noqa: E731
    wool = lambda: g.b("wool", mats.wool())               # noqa: E731
    dark = lambda: g.b("dark", mats.charcoal_fabric())    # noqa: E731
    stone = lambda: g.b("stone", mats.stone())            # noqa: E731
    warm = lambda: g.b("lamp", mats.lamp_warm())          # noqa: E731
    soft = lambda: g.b("lamp_soft", mats.lamp_soft())     # noqa: E731
    ember = lambda: g.b("ember", mats.ember())            # noqa: E731

    _lounge(F, linen, wool, dark, stone, steel, oak, ember)
    _dining(F, oak, steel, wood, warm)
    _kitchen(F, wood, stone, steel, oak)
    _bedroom(F, wood, linen, dark, wool, oak, stone, steel, soft)
    _upper_suite(D.L2_FLOOR_Z, wood, linen, dark, wool, oak, steel, soft, warm)
    _deck_furniture(linen, steel, stone, oak, ember, g)
    _HOUSING["b"] = g.b("luminaire", mats.steel())
    _FURNITURE_COLLECTION.clear()
    _FURNITURE_COLLECTION.append(g.collection)
    _lighting(warm, soft)
    return g


def _upper_suite(F, wood, linen, dark, wool, oak, steel, soft, warm):
    """Master suite on level two — bed facing the south glass, a reading
    corner, and a wardrobe wall against the closed north face."""
    cx, cy = -5.0, -1.4
    wool().add_box(cx - 2.4, cx + 2.4, cy - 0.4, cy + 3.4, F + 0.002, F + 0.024)
    wood().add_box(cx - 1.25, cx + 1.25, cy - 1.3, cy + 1.3, F, F + 0.3)
    linen().add_box(cx - 1.08, cx + 1.08, cy - 1.1, cy + 1.2, F + 0.3, F + 0.54)
    dark().add_box(cx - 1.15, cx + 1.15, cy - 1.42, cy - 1.3, F + 0.3, F + 0.95)
    for dx in (-0.52, 0.52):
        linen().add_box(cx + dx - 0.34, cx + dx + 0.34, cy - 1.24, cy - 0.82, F + 0.54, F + 0.68)
    wool().add_box(cx - 1.10, cx + 1.10, cy + 0.3, cy + 1.22, F + 0.54, F + 0.60)
    for dx in (-1.6, 1.6):
        oak().add_box(cx + dx - 0.22, cx + dx + 0.22, cy - 1.3, cy - 0.86, F, F + 0.38)
        soft().add_tube((cx + dx, cy - 1.08, F + 0.38), (cx + dx, cy - 1.08, F + 0.56),
                        0.09, 0.09, 16)

    # reading corner at the south-west glass
    dark().add_box(-7.1, -6.2, 2.6, 3.5, F + 0.12, F + 0.46)
    dark().add_box(-7.1, -6.2, 3.4, 3.56, F + 0.46, F + 0.98)
    oak().add_box(-5.9, -5.3, 2.9, 3.5, F, F + 0.42)

    # wardrobe wall on the closed north side
    wood().add_box(-1.6, 1.4, D.L2_Y0 + 0.02, D.L2_Y0 + 0.62, F, D.L2_CEIL_Z - 0.4)
    steel().add_box(-1.6, 1.4, D.L2_Y0 + 0.60, D.L2_Y0 + 0.64, F + 1.0, F + 1.03)

    for y in (-2.6, 1.4):
        warm().add_box(-7.6, 1.2, y - 0.05, y + 0.05, D.L2_CEIL_Z - 0.06, D.L2_CEIL_Z - 0.02)


def _lounge(F, linen, wool, dark, stone, steel, oak, ember):
    cx, cy = -5.4, 1.0
    wool().add_box(cx - 2.3, cx + 2.3, cy - 1.8, cy + 1.8, F + 0.002, F + 0.024)
    seat = F + 0.34
    _place_furniture("sofa", (cx - 0.1, cy - 0.7, F + 0.024), math.pi)
    _ = (linen, dark)
    stone().add_box(cx - 0.75, cx + 0.75, cy + 0.53, cy + 1.28, F + 0.28, F + 0.37)
    stone().add_box(cx - 0.6, cx + 0.6, cy + 0.65, cy + 1.15, F, F + 0.28)

    fx, fy = -5.6, -3.6
    steel().add_box(fx - 0.75, fx + 0.75, fy - 0.26, fy + 0.26, F, F + 1.05)
    ember().add_box(fx - 0.57, fx + 0.57, fy + 0.24, fy + 0.27, F + 0.41, F + 0.75)
    steel().add_box(fx - 0.15, fx + 0.15, fy - 0.15, fy + 0.15, F + 1.05, D.CEIL_Z)
    rng = Rng(9001)
    for i in range(8):
        r = 0.055
        z = F + 0.06 + (i // 3) * 0.125
        y = fy + 0.02 + (i % 3) * 0.13
        oak().add_tube((fx + 0.9, y, z), (fx + 1.4, y, z), r, r * 0.95, 7)
    _ = rng

    dark().add_box(cx - 3.0, cx - 2.2, cy - 2.8, cy - 2.0, F + 0.12, F + 0.44)
    dark().add_box(cx - 3.0, cx - 2.2, cy - 2.88, cy - 2.72, F + 0.44, F + 0.9)


def _dining(F, oak, steel, wood, warm):
    cx, cy = -0.9, 2.5
    _place_furniture("dining", (cx, cy, F), 0.35)
    _ = (oak, steel, wood)
    for dx in (-0.85, 0.0, 0.85):
        steel().add_tube((cx + dx, cy, D.CEIL_Z), (cx + dx, cy, F + 1.8), 0.006, 0.006, 6)
        steel().add_tube((cx + dx, cy, F + 1.8), (cx + dx, cy, F + 1.64), 0.11, 0.11, 20)
        warm().add_box(cx + dx - 0.09, cx + dx + 0.09, cy - 0.09, cy + 0.09, F + 1.63, F + 1.65)


def _kitchen(F, wood, stone, steel, oak):
    cx, cy = -1.2, -2.6
    wood().add_box(cx - 1.6, cx + 1.6, cy - 0.475, cy + 0.475, F, F + 0.86)
    stone().add_box(cx - 1.67, cx + 1.67, cy - 0.53, cy + 0.53, F + 0.86, F + 0.92)
    wood().add_box(1.2, 2.1, -4.3, -1.4, F, D.CEIL_Z - 0.35)
    for dx in (-0.9, 0.0, 0.9):
        oak().add_tube((cx + dx, cy + 0.85, F + 0.64), (cx + dx, cy + 0.85, F + 0.69), 0.17, 0.17, 18)
        steel().add_tube((cx + dx, cy + 0.85, F + 0.02), (cx + dx, cy + 0.85, F + 0.64), 0.028, 0.028, 10)
        steel().add_tube((cx + dx, cy + 0.85, F), (cx + dx, cy + 0.85, F + 0.02), 0.16, 0.16, 18)


def _bedroom(F, wood, linen, dark, wool, oak, stone, steel, soft):
    cx, cy = 5.6, -2.1
    wood().add_box(cx - 1.15, cx + 1.15, cy - 1.2, cy + 1.2, F, F + 0.28)
    linen().add_box(cx - 1.0, cx + 1.0, cy - 1.0, cy + 1.1, F + 0.28, F + 0.5)
    dark().add_box(cx - 1.05, cx + 1.05, cy - 1.3, cy - 1.2, F + 0.28, F + 0.83)
    for dx in (-0.5, 0.5):
        linen().add_box(cx + dx - 0.33, cx + dx + 0.33, cy - 1.15, cy - 0.75, F + 0.5, F + 0.63)
    wool().add_box(cx - 1.02, cx + 1.02, cy + 0.17, cy + 1.07, F + 0.5, F + 0.56)
    for dx in (-1.45, 1.45):
        oak().add_box(cx + dx - 0.21, cx + dx + 0.21, cy - 1.21, cy - 0.79, F, F + 0.36)
        soft().add_tube((cx + dx, cy - 1.0, F + 0.36), (cx + dx, cy - 1.0, F + 0.54), 0.09, 0.09, 16)

    tx, ty = 3.4, 2.9
    stone().add_tube((tx, ty, F), (tx, ty, F + 0.58), 0.85, 0.85, 32, smooth=True, cap=True)
    steel().add_box(tx - 1.03, tx - 0.97, ty - 0.03, ty + 0.03, F, F + 0.42)
    wood().add_box(D.BED_X0 + 0.15, D.BED_X0 + 0.75, -4.3, -1.9, F, D.CEIL_Z - 0.35)


def _deck_furniture(linen, steel, stone, oak, ember, g):
    Z = D.DECK_Z + 0.022
    for x in (2.6, 4.3):
        linen().add_box(x - 0.36, x + 0.36, 5.4, 7.4, Z + 0.28, Z + 0.37)
        linen().add_box(x - 0.36, x + 0.36, 4.65, 5.45, Z + 0.37, Z + 0.82)
        for dx in (-0.3, 0.3):
            for dy in (5.55, 7.25):
                steel().add_box(x + dx - 0.02, x + dx + 0.02, dy - 0.02, dy + 0.02, Z, Z + 0.3)
    stone().add_tube((3.45, 6.4, Z), (3.45, 6.4, Z + 0.42), 0.24, 0.24, 20)

    fx, fy = 8.2, 5.6
    g.b("stone_dark", mats.stone()).add_box(fx - 0.55, fx + 0.55, fy - 0.55, fy + 0.55, Z, Z + 0.36)
    ember().add_box(fx - 0.4, fx + 0.4, fy - 0.4, fy + 0.4, Z + 0.36, Z + 0.4)
    for dx, dy, horiz in ((0, 1.9, True), (-1.9, 0, False), (0, -1.9, True)):
        x, y = fx + dx, fy + dy
        if horiz:
            oak().add_box(x - 0.95, x + 0.95, y - 0.25, y + 0.25, Z + 0.34, Z + 0.46)
            steel().add_box(x - 0.85, x + 0.85, y - 0.18, y + 0.18, Z, Z + 0.34)
        else:
            oak().add_box(x - 0.25, x + 0.25, y - 0.95, y + 0.95, Z + 0.34, Z + 0.46)
            steel().add_box(x - 0.18, x + 0.18, y - 0.85, y + 0.85, Z, Z + 0.34)

    oak().add_box(7.3, 9.5, -3.88, -2.92, Z + 0.71, Z + 0.77)
    steel().add_box(7.45, 7.55, -3.8, -3.0, Z, Z + 0.71)
    steel().add_box(9.25, 9.35, -3.8, -3.0, Z, Z + 0.71)

    g.b("tile2", mats.pool_tile()).add_box(-8, -6.6, 5.4, 6.0, D.WATER_Z - 0.42, D.WATER_Z - 0.36)
    g.b("tile2", mats.pool_tile()).add_box(-8, -6.6, 6.0, 6.6, D.WATER_Z - 0.82, D.WATER_Z - 0.76)


def _lighting(warm, soft):
    """Recessed linear luminaires.

    A bare emissive strip has no fixture, so it reads as a glowing line painted
    on the ceiling. Real cove lighting sits inside a channel: the housing is
    visible, it shades the source, and it throws a hard edge onto the plaster.
    """
    from . import mats as _m

    def strip(mat_builder, x0, x1, y, z_top, half=0.055, depth=0.075):
        """A light source sunk into a dark channel."""
        housing = _HOUSING["b"]
        # channel walls and back, in blackened steel
        housing.add_box(x0, x1, y - half - 0.022, y - half, z_top - depth, z_top)
        housing.add_box(x0, x1, y + half, y + half + 0.022, z_top - depth, z_top)
        housing.add_box(x0, x1, y - half - 0.022, y + half + 0.022,
                        z_top - depth - 0.018, z_top - depth)
        # the emitter, recessed inside it
        mat_builder().add_box(x0 + 0.02, x1 - 0.02, y - half + 0.008, y + half - 0.008,
                              z_top - depth + 0.004, z_top - depth + 0.028)

    def strip_y(mat_builder, y0, y1, x, z_top, half=0.055, depth=0.075):
        housing = _HOUSING["b"]
        housing.add_box(x - half - 0.022, x - half, y0, y1, z_top - depth, z_top)
        housing.add_box(x + half, x + half + 0.022, y0, y1, z_top - depth, z_top)
        housing.add_box(x - half - 0.022, x + half + 0.022, y0, y1,
                        z_top - depth - 0.018, z_top - depth)
        mat_builder().add_box(x - half + 0.008, x + half - 0.008, y0 + 0.02, y1 - 0.02,
                              z_top - depth + 0.004, z_top - depth + 0.028)

    for y in (-3.2, 0.0, 3.2):
        strip(warm, -7.6, 1.9, y, D.CEIL_Z)
    strip(warm, 2.6, 7.6, -3.55, D.CEIL_Z)
    strip(warm, 2.6, 7.6, 2.45, D.CEIL_Z)
    for y in (-2.6, 1.4):
        strip(warm, -7.6, 1.2, y, D.L2_CEIL_Z)

    # continuous line of light under the floor plate
    for y in (D.DECK_Y0 + 0.08, D.DECK_Y1 - 0.08):
        soft().add_box(-D.DECK_X + 0.2, D.DECK_X - 0.2, y - 0.05, y + 0.05,
                       D.SLAB_BOTTOM + 0.02, D.SLAB_BOTTOM + 0.07)
    for x in (-D.DECK_X + 0.08, D.DECK_X - 0.08):
        soft().add_box(x - 0.05, x + 0.05, D.DECK_Y0 + 0.2, D.DECK_Y1 - 0.2,
                       D.SLAB_BOTTOM + 0.02, D.SLAB_BOTTOM + 0.07)
    # underwater strip
    soft().add_box(D.POOL_X0 + 0.1, D.POOL_X1 - 0.1, D.POOL_Y0 + 0.02, D.POOL_Y0 + 0.1,
                   D.WATER_Z - 0.5, D.WATER_Z - 0.42)
    _ = (_m, strip_y)


# ------------------------------------------------------------------- props


def build_props() -> Group:
    """The evidence that somebody lives here.

    Reviewers kept landing on the same thing: the house is architecturally
    perfect and completely uninhabited. Towels, a glass left on the table, a
    stack of books, sandals by the stair — none of it is technically hard, and
    all of it is what stops the frame reading as a showroom render.
    """
    g = Group("props")
    F = D.FLOOR_Z
    Z = D.DECK_Z + 0.022
    T = D.TERRACE_Z

    linen = lambda: g.b("linen", mats.linen())            # noqa: E731
    wool = lambda: g.b("wool", mats.wool())               # noqa: E731
    dark = lambda: g.b("dark", mats.charcoal_fabric())    # noqa: E731
    glassm = lambda: g.b("glass", mats.glass())           # noqa: E731
    steel = lambda: g.b("steel", mats.steel())            # noqa: E731
    oak = lambda: g.b("oak", mats.oak_deck())             # noqa: E731
    stone = lambda: g.b("stone", mats.stone())            # noqa: E731

    rng = Rng(555)

    def towel(x, y, z, w=0.34, l=0.5, rolled=False, mat=None):
        b = (mat or linen)()
        if rolled:
            b.add_tube((x - l / 2, y, z + 0.07), (x + l / 2, y, z + 0.07), 0.07, 0.07, 14)
        else:
            # folded: three slightly offset slabs, never perfectly square
            for i in range(3):
                o = rng.range(-0.012, 0.012)
                b.add_box(x - w / 2 + o, x + w / 2 + o, y - l / 2 + o, y + l / 2 + o,
                          z + i * 0.018, z + (i + 1) * 0.018)

    def glass_tumbler(x, y, z, h=0.11, r=0.033):
        glassm().add_tube((x, y, z), (x, y, z + h), r, r * 0.94, 16, cap=False)
        glassm().add_box(x - r, x + r, y - r, y + r, z, z + 0.004)

    def bottle(x, y, z):
        glassm().add_tube((x, y, z), (x, y, z + 0.19), 0.037, 0.037, 16)
        glassm().add_tube((x, y, z + 0.19), (x, y, z + 0.245), 0.037, 0.014, 12)
        glassm().add_tube((x, y, z + 0.245), (x, y, z + 0.30), 0.014, 0.014, 10)

    def books(x, y, z, n=4):
        zz = z
        for i in range(n):
            w = 0.16 + rng() * 0.05
            l = 0.23 + rng() * 0.04
            t = 0.022 + rng() * 0.014
            o = rng.range(-0.018, 0.018)
            (dark if i % 2 else wool)().add_box(x - w / 2 + o, x + w / 2 + o,
                                                y - l / 2 + o, y + l / 2 + o, zz, zz + t)
            zz += t

    def sandals(x, y, z):
        for dx in (-0.09, 0.09):
            dark().add_box(x + dx - 0.045, x + dx + 0.045, y - 0.13, y + 0.13, z, z + 0.022)

    # --- living room --------------------------------------------------------
    books(-1.4, 2.3, F + 0.755, n=3)                 # on the dining table
    glass_tumbler(-0.35, 2.72, F + 0.755)
    glass_tumbler(-0.15, 2.55, F + 0.755)
    bottle(-1.9, 2.62, F + 0.755)
    towel(-4.2, 0.5, F + 0.36, mat=wool)             # throw over the sofa arm
    books(-5.5, 1.9, F + 0.37, n=4)                  # on the low table
    glass_tumbler(-5.0, 2.05, F + 0.37)

    # --- bedroom ------------------------------------------------------------
    towel(3.4, 2.0, F, w=0.4, l=0.55)                # by the tub
    towel(3.4, 2.0, F + 0.054, w=0.36, l=0.5)
    glass_tumbler(4.14, 3.1, F + 0.36)
    sandals(2.9, 1.35, F)

    # --- deck ---------------------------------------------------------------
    for x in (2.6, 4.3):
        towel(x, 6.55, Z + 0.37, w=0.42, l=0.62, rolled=True)
    glass_tumbler(3.45, 6.28, Z + 0.42)
    glass_tumbler(3.45, 6.55, Z + 0.42)
    sandals(1.6, 5.4, Z)
    # firewood stacked by the fire pit
    for i in range(9):
        r = 0.055
        zz = Z + 0.04 + (i // 4) * 0.115
        yy = 7.5 + (i % 4) * 0.125
        oak().add_tube((6.6, yy, zz), (7.35, yy, zz), r, r * 0.95, 8)

    # --- roof terrace -------------------------------------------------------
    towel(7.6, 3.7, T + 0.62, w=0.4, l=0.55)         # on the onsen coping
    towel(8.4, 3.7, T + 0.62, w=0.36, l=0.5, mat=wool)
    sandals(6.2, 4.0, T)
    glass_tumbler(4.4, 5.35, T + 0.42)

    # --- a potted plant each side of the entry stair -------------------------
    for x in (-1.6, 1.6):
        stone().add_tube((x, -6.9, Z), (x, -6.9, Z + 0.42), 0.24, 0.20, 20)
        steel().add_box(x - 0.02, x + 0.02, -6.92, -6.88, Z + 0.42, Z + 0.44)

    return g
