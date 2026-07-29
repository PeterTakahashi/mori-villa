import * as THREE from "three";
import { M } from "../core/materials";
import { box, span, ghost, group } from "../core/build";
import { D } from "./dims";
import { terrainHeight } from "./terrain";

/**
 * The house. A 23m floor plate lifted 3.6m off the forest floor on welded
 * steel columns, wrapped by a 360° deck, capped by a deep cantilevered roof.
 */
export function createVilla(): THREE.Group {
  const g = group("villa");
  g.add(
    understructure(),
    floorSlab(),
    decking(),
    roof(),
    roofColumns(),
    envelope(),
    cortenVolume(),
    balustrade(),
    stair(),
    sauna(),
  );
  return g;
}

/* ------------------------------------------------------------------ */
/* structure                                                           */
/* ------------------------------------------------------------------ */

function understructure(): THREE.Group {
  const g = group("understructure");
  const xs = [-9.6, -4.8, 0, 4.8, 9.6];
  const zs = [-5.0, 6.8];

  for (const x of xs) {
    for (const z of zs) {
      const ground = terrainHeight(x, z);
      const h = D.slabBottom - ground;
      // 160mm welded steel plate columns — deliberately too thin to be obvious.
      g.add(box(0.16, h, 0.16, x, ground + h / 2, z, M.steel));
      // small pad footing
      g.add(box(0.7, 0.3, 0.7, x, ground - 0.06, z, M.concreteDark));
    }
  }

  // Board-formed concrete core: the stair shaft and services, and the only
  // part of the building that actually touches the ground.
  const coreGround = terrainHeight(0, -5.7);
  g.add(span(-1.5, 1.5, coreGround - 0.4, D.slabBottom, -6.4, -4.9, M.concrete));

  return g;
}

function floorSlab(): THREE.Group {
  const g = group("slab");
  g.add(span(-D.deckX, D.deckX, D.slabBottom, D.deckY, D.deckZ0, D.deckZ1, M.concrete));
  // A recessed shadow gap at the slab edge makes the plate look thin.
  const s = 0.06;
  g.add(
    ghost(
      span(
        -D.deckX - s,
        D.deckX + s,
        D.deckY - 0.1,
        D.deckY - 0.02,
        D.deckZ0 - s,
        D.deckZ1 + s,
        M.steelMatte,
      ),
    ),
  );
  return g;
}

function decking(): THREE.Group {
  const g = group("decking");
  // Timber deck boards, laid the long way, everywhere except the pool cut-out.
  const boardW = 0.19;
  const gap = 0.012;
  const y = D.deckY + 0.02;

  /** Remove [a,b] from a set of x-runs, so boards stop at the pool and the
   *  glass line instead of z-fighting the interior floor. */
  const subtract = (runs: [number, number][], a: number, b: number): [number, number][] => {
    const out: [number, number][] = [];
    for (const [s, e] of runs) {
      if (b <= s || a >= e) out.push([s, e]);
      else {
        if (s < a) out.push([s, a]);
        if (b < e) out.push([b, e]);
      }
    }
    return out;
  };

  for (let z = D.deckZ0 + boardW / 2; z < D.deckZ1; z += boardW + gap) {
    const z0 = z - boardW / 2;
    const z1 = z + boardW / 2;
    let runs: [number, number][] = [[-D.deckX, D.deckX]];
    if (z1 > D.glassZ0 && z0 < D.glassZ1) runs = subtract(runs, -D.glassX, D.glassX);
    if (z1 > D.poolZ0 - 0.02 && z0 < D.poolZ1 + 0.02) runs = subtract(runs, D.poolX0, D.poolX1);
    for (const [x0, x1] of runs) {
      if (x1 - x0 < 0.02) continue;
      const board = span(x0, x1, y - 0.04, y, z0, z1, M.oak);
      board.castShadow = false;
      g.add(board);
    }
  }

  // Interior floor: same oak, laid flush, a hair above the deck.
  const floor = span(
    -D.glassX,
    D.glassX,
    D.deckY - 0.01,
    D.floorY,
    D.glassZ0,
    D.glassZ1,
    M.oakDark,
  );
  floor.castShadow = false;
  g.add(floor);
  return g;
}

function roof(): THREE.Group {
  const g = group("roof");
  g.add(span(-D.roofX, D.roofX, D.roofBottom, D.roofTop, D.roofZ0, D.roofZ1, M.roofMembrane));
  // Warm oak soffit, inset so a shadow line runs around the whole roof.
  const soffit = span(
    -D.roofX + 0.12,
    D.roofX - 0.12,
    D.roofBottom - 0.09,
    D.roofBottom,
    D.roofZ0 + 0.12,
    D.roofZ1 - 0.12,
    M.oak,
  );
  soffit.castShadow = false;
  g.add(soffit);
  // Slim steel fascia around the perimeter only — a 40mm edge, not a lid.
  const f = 0.05;
  for (const strip of [
    span(-D.roofX, D.roofX, D.roofBottom, D.roofTop, D.roofZ0, D.roofZ0 + f, M.steel),
    span(-D.roofX, D.roofX, D.roofBottom, D.roofTop, D.roofZ1 - f, D.roofZ1, M.steel),
    span(-D.roofX, -D.roofX + f, D.roofBottom, D.roofTop, D.roofZ0, D.roofZ1, M.steel),
    span(D.roofX - f, D.roofX, D.roofBottom, D.roofTop, D.roofZ0, D.roofZ1, M.steel),
  ]) {
    g.add(ghost(strip));
  }

  // Flue for the fireplace below.
  g.add(box(0.34, 1.9, 0.34, -5.6, D.roofTop + 0.9, -3.6, M.steel));
  return g;
}

function roofColumns(): THREE.Group {
  const g = group("roofColumns");
  const pts: [number, number][] = [
    [-10.6, -6.0],
    [-5.3, -6.0],
    [0, -6.0],
    [5.3, -6.0],
    [10.6, -6.0],
    [-10.6, 8.0],
    [-5.3, 8.0],
    [0, 8.0],
    [5.3, 8.0],
    [10.6, 8.0],
    [-10.6, 1.0],
    [10.6, 1.0],
  ];
  for (const [x, z] of pts) {
    g.add(box(0.1, D.roofBottom - D.deckY, 0.1, x, (D.roofBottom + D.deckY) / 2, z, M.steel));
  }
  return g;
}

/* ------------------------------------------------------------------ */
/* envelope                                                            */
/* ------------------------------------------------------------------ */

interface WallOpts {
  axis: "x" | "z";
  /** fixed coordinate of the wall plane */
  at: number;
  from: number;
  to: number;
  /** mullion spacing target */
  spacing?: number;
}

/** A floor-to-ceiling glazed wall with slim black mullions. */
function glazedWall({ axis, at, from, to, spacing = 2.05 }: WallOpts): THREE.Group {
  const g = new THREE.Group();
  const y0 = D.floorY;
  const y1 = D.glassTop;
  const len = to - from;
  const bays = Math.max(1, Math.round(len / spacing));
  const step = len / bays;
  const t = 0.06; // mullion thickness

  const place = (mesh: THREE.Mesh) => g.add(mesh);

  for (let i = 0; i <= bays; i++) {
    const p = from + i * step;
    if (axis === "z") place(box(t, y1 - y0, 0.11, p, (y0 + y1) / 2, at, M.steel));
    else place(box(0.11, y1 - y0, t, at, (y0 + y1) / 2, p, M.steel));
  }
  // head and sill rails
  for (const y of [y0 + 0.03, y1 - 0.03]) {
    if (axis === "z") place(box(len, 0.06, 0.1, (from + to) / 2, y, at, M.steel));
    else place(box(0.1, 0.06, len, at, y, (from + to) / 2, M.steel));
  }

  // one glass sheet for the whole wall — cheaper than per-bay panes
  const glass =
    axis === "z"
      ? span(from, to, y0, y1, at - 0.012, at + 0.012, M.glass)
      : span(at - 0.012, at + 0.012, y0, y1, from, to, M.glass);
  ghost(glass);
  glass.renderOrder = 2;
  g.add(glass);
  return g;
}

function envelope(): THREE.Group {
  const g = group("envelope");

  // South — the view. Full width, uninterrupted.
  g.add(glazedWall({ axis: "z", at: D.glassZ1, from: -D.glassX, to: D.glassX }));
  // North — glazed along the living room only; the bedroom wing is closed.
  g.add(glazedWall({ axis: "z", at: D.glassZ0, from: -D.glassX, to: D.bedX0 }));
  // West — glazed end wall.
  g.add(glazedWall({ axis: "x", at: -D.glassX, from: D.glassZ0, to: D.glassZ1 }));

  // Internal partition dividing living from sleeping, with a 1.8m opening.
  g.add(span(D.bedX0 - 0.09, D.bedX0 + 0.09, D.floorY, D.ceilY, D.glassZ0, 0.4, M.oakDark));
  g.add(span(D.bedX0 - 0.09, D.bedX0 + 0.09, D.floorY, D.ceilY, 2.2, D.glassZ1, M.oakDark));
  // header over the opening
  g.add(span(D.bedX0 - 0.09, D.bedX0 + 0.09, D.ceilY - 0.55, D.ceilY, 0.4, 2.2, M.oakDark));

  // Ceiling plane inside (so you don't see the roof slab underside from within).
  const ceil = span(-D.glassX, D.glassX, D.ceilY, D.ceilY + 0.05, D.glassZ0, D.glassZ1, M.oak);
  ceil.castShadow = false;
  g.add(ceil);

  return g;
}

/** The closed, weathered-steel volume holding the bedrooms and the bath. */
function cortenVolume(): THREE.Group {
  const g = group("corten");
  const y0 = D.floorY;
  const y1 = D.ceilY;

  // north face, with a horizontal slit window at eye level
  g.add(span(D.bedX0, D.bedX1, y0, 5.1, D.glassZ0 - 0.1, D.glassZ0, M.corten));
  g.add(span(D.bedX0, D.bedX1, 5.7, y1, D.glassZ0 - 0.1, D.glassZ0, M.corten));
  const slit = span(D.bedX0, D.bedX1, 5.1, 5.7, D.glassZ0 - 0.03, D.glassZ0 - 0.01, M.glass);
  ghost(slit);
  g.add(slit);

  // east end wall, closed but for a full-height vertical slot
  g.add(span(D.glassX, D.glassX + 0.1, y0, y1, D.glassZ0, 1.7, M.corten));
  g.add(span(D.glassX, D.glassX + 0.1, y0, y1, 2.5, D.glassZ1, M.corten));
  const slot = span(D.glassX + 0.02, D.glassX + 0.04, y0, y1, 1.7, 2.5, M.glass);
  ghost(slot);
  g.add(slot);
  g.add(box(0.1, y1 - y0, 0.08, D.glassX + 0.05, (y0 + y1) / 2, 1.7, M.steel));
  g.add(box(0.1, y1 - y0, 0.08, D.glassX + 0.05, (y0 + y1) / 2, 2.5, M.steel));

  // the bedroom keeps its glass wall to the south
  g.add(glazedWall({ axis: "z", at: D.glassZ1, from: D.bedX0, to: D.bedX1, spacing: 1.93 }));

  return g;
}

/* ------------------------------------------------------------------ */
/* deck furniture                                                      */
/* ------------------------------------------------------------------ */

/** Frameless glass balustrade with a slim steel cap. */
function balustrade(): THREE.Group {
  const g = group("balustrade");
  const h = 1.08;
  const y0 = D.deckY + 0.02;
  const y1 = y0 + h;

  const run = (x0: number, x1: number, z0: number, z1: number) => {
    const panel = span(x0, x1, y0, y1, z0, z1, M.glassRail);
    ghost(panel);
    panel.renderOrder = 2;
    g.add(panel);
    const cx = (x0 + x1) / 2;
    const cz = (z0 + z1) / 2;
    const w = Math.max(x1 - x0, 0.05);
    const d = Math.max(z1 - z0, 0.05);
    g.add(box(w, 0.05, d, cx, y1, cz, M.steel));
  };

  const t = 0.02;
  // north edge, split by the stair opening
  run(-D.deckX, -D.stairHalfWidth - 0.3, D.deckZ0 - t, D.deckZ0 + t);
  run(D.stairHalfWidth + 0.3, D.deckX, D.deckZ0 - t, D.deckZ0 + t);
  // south edge — omitted across the pool so the infinity edge stays open
  run(D.poolX1, D.deckX, D.deckZ1 - t, D.deckZ1 + t);
  // east and west edges
  run(D.deckX - t, D.deckX + t, D.deckZ0, D.deckZ1);
  run(-D.deckX - t, -D.deckX + t, D.deckZ0, D.deckZ1);

  return g;
}

/** Open steel stair from the forest floor up to the north deck. */
function stair(): THREE.Group {
  const g = group("stair");
  const groundY = terrainHeight(0, D.stairZBottom);
  const steps = 17;
  const rise = (D.deckY - groundY) / steps;
  const run = (D.stairZTop - D.stairZBottom) / steps;

  for (let i = 0; i < steps; i++) {
    const y = groundY + rise * (i + 1);
    const z = D.stairZBottom + run * (i + 0.5);
    const tread = box(D.stairHalfWidth * 2, 0.05, run * 0.86, 0, y - 0.025, z, M.steelMatte);
    g.add(tread);
  }
  // stringers
  for (const sx of [-1, 1]) {
    const stringer = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.26, 1), M.steel);
    const len = Math.hypot(D.deckY - groundY, D.stairZTop - D.stairZBottom);
    stringer.scale.z = len;
    stringer.position.set(sx * D.stairHalfWidth, (groundY + D.deckY) / 2 - 0.16, (D.stairZBottom + D.stairZTop) / 2);
    stringer.rotation.x = -Math.atan2(D.deckY - groundY, D.stairZTop - D.stairZBottom);
    stringer.castShadow = true;
    stringer.receiveShadow = true;
    g.add(stringer);
  }
  // landing pad on grade
  g.add(box(3.2, 0.14, 2.2, 0, groundY + 0.04, D.stairZBottom - 0.9, M.concrete));
  return g;
}

/** Glass sauna pavilion sitting apart on the west deck. */
function sauna(): THREE.Group {
  const g = group("sauna");
  const y0 = D.deckY + 0.02;
  const y1 = D.saunaTop;
  const { saunaX0: x0, saunaX1: x1, saunaZ0: z0, saunaZ1: z1 } = D;

  // frame
  for (const [x, z] of [
    [x0, z0],
    [x1, z0],
    [x0, z1],
    [x1, z1],
  ] as [number, number][]) {
    g.add(box(0.07, y1 - y0, 0.07, x, (y0 + y1) / 2, z, M.steel));
  }
  for (const y of [y0 + 0.03, y1 - 0.03]) {
    g.add(box(x1 - x0, 0.06, 0.06, (x0 + x1) / 2, y, z0, M.steel));
    g.add(box(x1 - x0, 0.06, 0.06, (x0 + x1) / 2, y, z1, M.steel));
    g.add(box(0.06, 0.06, z1 - z0, x0, y, (z0 + z1) / 2, M.steel));
    g.add(box(0.06, 0.06, z1 - z0, x1, y, (z0 + z1) / 2, M.steel));
  }
  // glazing on three sides, cedar on the back
  for (const face of [
    span(x0, x1, y0, y1, z0 - 0.01, z0 + 0.01, M.glass),
    span(x0, x1, y0, y1, z1 - 0.01, z1 + 0.01, M.glass),
    span(x1 - 0.01, x1 + 0.01, y0, y1, z0, z1, M.glass),
  ]) {
    ghost(face);
    face.renderOrder = 2;
    g.add(face);
  }
  g.add(span(x0 - 0.04, x0 + 0.02, y0, y1, z0, z1, M.oak));
  // roof
  g.add(span(x0 - 0.1, x1 + 0.1, y1, y1 + 0.12, z0 - 0.1, z1 + 0.1, M.steelMatte));
  // benches and heater
  g.add(span(x0 + 0.1, x1 - 0.15, y0 + 0.44, y0 + 0.5, z0 + 0.15, z0 + 0.75, M.oak));
  g.add(span(x0 + 0.1, x1 - 0.15, y0 + 0.86, y0 + 0.92, z1 - 0.85, z1 - 0.15, M.oak));
  g.add(box(0.36, 0.5, 0.36, x0 + 0.42, y0 + 0.25, (z0 + z1) / 2 + 0.1, M.steelMatte));
  g.add(ghost(box(0.3, 0.06, 0.3, x0 + 0.42, y0 + 0.52, (z0 + z1) / 2 + 0.1, M.ember)));

  return g;
}
