import * as THREE from "three";
import { M } from "../core/materials";
import { box, span, cyl, ghost, group } from "../core/build";
import { D } from "./dims";

type RegisterLight = (light: THREE.Light, base: number) => void;

/**
 * Furniture, fittings and the artificial lighting. Everything here is built
 * from primitives at real furniture dimensions — at architectural scale that
 * reads correctly, and it keeps the whole scene under a few hundred draws.
 */
export function createInterior(registerLight: RegisterLight): THREE.Group {
  const g = group("interior");
  const F = D.floorY;

  g.add(lounge(F));
  g.add(dining(F));
  g.add(kitchen(F));
  g.add(bedroom(F));
  g.add(deckFurniture());
  g.add(lighting(registerLight));

  return g;
}

/* ------------------------------------------------------------------ */

function lounge(F: number): THREE.Group {
  const g = group("lounge");
  const cx = -5.4;
  const cz = 1.0;

  // rug
  const rug = span(cx - 2.3, cx + 2.3, F, F + 0.02, cz - 1.8, cz + 1.8, M.wool);
  rug.castShadow = false;
  g.add(rug);

  // L-shaped sofa, facing the view
  const seatY = F + 0.34;
  g.add(box(3.5, 0.34, 1.0, cx - 0.2, seatY - 0.17, cz - 1.1, M.linen)); // long seat
  g.add(box(3.5, 0.42, 0.22, cx - 0.2, seatY + 0.21, cz - 1.5, M.linen)); // back
  g.add(box(1.0, 0.34, 1.7, cx - 1.45, seatY - 0.17, cz + 0.15, M.linen)); // return
  g.add(box(0.22, 0.42, 1.7, cx - 1.84, seatY + 0.21, cz + 0.15, M.linen));
  for (const [x, z] of [
    [cx + 1.2, cz - 1.35],
    [cx + 0.6, cz - 1.35],
    [cx - 1.7, cz + 0.6],
  ] as [number, number][]) {
    const cushion = box(0.5, 0.46, 0.16, x, seatY + 0.22, z, M.charcoalFabric);
    cushion.rotation.x = -0.16;
    g.add(cushion);
  }

  // low travertine table
  g.add(box(1.5, 0.09, 0.75, cx, F + 0.32, cz + 0.9, M.stone));
  g.add(box(1.2, 0.32, 0.5, cx, F + 0.16, cz + 0.9, M.stone));

  // freestanding steel fireplace against the north side
  const fx = -5.6;
  const fz = -3.6;
  g.add(box(1.5, 1.05, 0.52, fx, F + 0.52, fz, M.steel));
  g.add(ghost(box(1.15, 0.34, 0.06, fx, F + 0.58, fz + 0.27, M.ember)));
  g.add(box(0.3, D.ceilY - F - 1.05, 0.3, fx, F + 1.05 + (D.ceilY - F - 1.05) / 2, fz, M.steelMatte));
  // stacked firewood
  for (let i = 0; i < 7; i++) {
    const log = cyl(0.055, 0.5, fx + 1.15, F + 0.09 + Math.floor(i / 3) * 0.12, fz + 0.05 + (i % 3) * 0.13, M.bark);
    log.rotation.z = Math.PI / 2;
    g.add(log);
  }

  // a single armchair, turned toward the fire
  g.add(box(0.8, 0.32, 0.8, cx - 2.6, F + 0.28, cz - 2.4, M.charcoalFabric));
  g.add(box(0.8, 0.5, 0.16, cx - 2.6, F + 0.62, cz - 2.72, M.charcoalFabric));

  return g;
}

function dining(F: number): THREE.Group {
  const g = group("dining");
  const cx = -0.9;
  const cz = 2.5;
  // solid oak table
  g.add(box(2.7, 0.07, 1.05, cx, F + 0.72, cz, M.oak));
  g.add(box(0.12, 0.7, 0.9, cx - 1.15, F + 0.35, cz, M.steel));
  g.add(box(0.12, 0.7, 0.9, cx + 1.15, F + 0.35, cz, M.steel));

  for (let i = 0; i < 6; i++) {
    const side = i < 3 ? -1 : 1;
    const x = cx - 0.9 + (i % 3) * 0.9;
    const z = cz + side * 0.86;
    g.add(box(0.46, 0.05, 0.46, x, F + 0.45, z, M.oakDark));
    g.add(box(0.46, 0.5, 0.05, x, F + 0.72, z + side * 0.21, M.oakDark));
    for (const [dx, dz] of [
      [-0.19, -0.19],
      [0.19, -0.19],
      [-0.19, 0.19],
      [0.19, 0.19],
    ]) {
      g.add(box(0.035, 0.43, 0.035, x + dx, F + 0.22, z + dz, M.steel));
    }
  }

  // pendant lights over the table
  for (const dx of [-0.85, 0, 0.85]) {
    g.add(box(0.012, 1.15, 0.012, cx + dx, D.ceilY - 0.6, cz, M.steelMatte));
    const shade = cyl(0.11, 0.16, cx + dx, F + 1.72, cz, M.steelMatte);
    g.add(shade);
    g.add(ghost(cyl(0.09, 0.02, cx + dx, F + 1.64, cz, M.lampWarm)));
  }
  return g;
}

function kitchen(F: number): THREE.Group {
  const g = group("kitchen");
  const cx = -1.2;
  const cz = -2.6;
  // island with a stone slab top
  g.add(box(3.2, 0.86, 0.95, cx, F + 0.43, cz, M.oakDark));
  g.add(box(3.34, 0.06, 1.06, cx, F + 0.89, cz, M.stone));
  // tall units along the partition
  g.add(span(1.2, 2.1, F, D.ceilY - 0.35, -4.3, -1.4, M.oakDark));
  // stools
  for (const dx of [-0.9, 0, 0.9]) {
    g.add(cyl(0.17, 0.05, cx + dx, F + 0.66, cz + 0.85, M.oak));
    g.add(cyl(0.03, 0.66, cx + dx, F + 0.33, cz + 0.85, M.steel));
    g.add(cyl(0.16, 0.02, cx + dx, F + 0.01, cz + 0.85, M.steel));
  }
  return g;
}

function bedroom(F: number): THREE.Group {
  const g = group("bedroom");
  const cx = 5.6;
  const cz = -2.1;
  // platform bed
  g.add(box(2.3, 0.28, 2.4, cx, F + 0.14, cz, M.oakDark));
  g.add(box(2.0, 0.22, 2.1, cx, F + 0.39, cz + 0.05, M.linen));
  g.add(box(2.1, 0.55, 0.1, cx, F + 0.55, cz - 1.25, M.charcoalFabric)); // headboard
  for (const dx of [-0.5, 0.5]) {
    const pillow = box(0.66, 0.14, 0.4, cx + dx, F + 0.55, cz - 0.95, M.linen);
    pillow.rotation.x = -0.2;
    g.add(pillow);
  }
  g.add(box(2.05, 0.06, 0.9, cx, F + 0.52, cz + 0.62, M.wool)); // throw

  // side tables with lamps
  for (const dx of [-1.45, 1.45]) {
    g.add(box(0.42, 0.36, 0.42, cx + dx, F + 0.18, cz - 1.0, M.oak));
    g.add(cyl(0.09, 0.18, cx + dx, F + 0.45, cz - 1.0, M.lampSoft));
  }

  // freestanding tub at the glass, looking into the forest
  const tx = 3.4;
  const tz = 2.9;
  g.add(cyl(0.85, 0.58, tx, F + 0.29, tz, M.stone));
  const bathWater = ghost(cyl(0.74, 0.02, tx, F + 0.5, tz, M.glassRail));
  bathWater.renderOrder = 2;
  g.add(bathWater);
  g.add(box(0.05, 0.42, 0.05, tx - 1.0, F + 0.21, tz, M.steel));

  // wardrobe wall
  g.add(span(D.bedX0 + 0.15, D.bedX0 + 0.75, F, D.ceilY - 0.35, -4.3, -1.9, M.oakDark));
  return g;
}

/* ------------------------------------------------------------------ */

function deckFurniture(): THREE.Group {
  const g = group("deckFurniture");
  const Y = D.deckY + 0.02;

  // two loungers by the pool
  for (const x of [2.6, 4.3]) {
    const l = group("lounger");
    l.add(box(0.72, 0.09, 2.0, 0, Y + 0.33, 0, M.linen));
    const back = box(0.72, 0.09, 0.85, 0, Y + 0.52, -0.9, M.linen);
    back.rotation.x = 0.55;
    l.add(back);
    for (const [dx, dz] of [
      [-0.3, -0.85],
      [0.3, -0.85],
      [-0.3, 0.85],
      [0.3, 0.85],
    ]) {
      l.add(box(0.04, 0.3, 0.04, dx, Y + 0.15, dz, M.steel));
    }
    l.position.set(x, 0, 6.4);
    g.add(l);
  }
  // side table between them
  g.add(cyl(0.24, 0.42, 3.45, Y + 0.21, 6.4, M.stone));

  // sunken fire lounge on the east deck
  const fx = 8.2;
  const fz = 5.6;
  g.add(box(1.1, 0.36, 1.1, fx, Y + 0.18, fz, M.concreteDark));
  g.add(ghost(box(0.8, 0.05, 0.8, fx, Y + 0.37, fz, M.ember)));
  for (const [dx, dz, rot] of [
    [0, 1.9, 0],
    [-1.9, 0, Math.PI / 2],
    [0, -1.9, Math.PI],
  ] as [number, number, number][]) {
    const bench = group("bench");
    bench.add(box(1.9, 0.12, 0.5, 0, Y + 0.4, 0, M.oak));
    bench.add(box(1.7, 0.34, 0.36, 0, Y + 0.22, 0, M.steelMatte));
    bench.position.set(fx + dx, 0, fz + dz);
    bench.rotation.y = rot;
    g.add(bench);
  }

  // outdoor dining under the roof overhang, north-east corner
  g.add(box(2.2, 0.06, 0.95, 8.4, Y + 0.74, -3.4, M.oak));
  g.add(box(0.1, 0.72, 0.8, 7.5, Y + 0.37, -3.4, M.steel));
  g.add(box(0.1, 0.72, 0.8, 9.3, Y + 0.37, -3.4, M.steel));

  // pool steps
  g.add(span(-8, -6.6, D.waterY - 0.42, D.waterY - 0.36, 5.4, 6.0, M.poolTile));
  g.add(span(-8, -6.6, D.waterY - 0.82, D.waterY - 0.76, 6.0, 6.6, M.poolTile));

  return g;
}

/* ------------------------------------------------------------------ */

function lighting(registerLight: RegisterLight): THREE.Group {
  const g = group("lighting");

  // Recessed ceiling strips, parallel to the long axis.
  for (const z of [-3.2, 0, 3.2]) {
    const strip = ghost(span(-7.6, 1.9, D.ceilY - 0.06, D.ceilY - 0.02, z - 0.05, z + 0.05, M.lampWarm));
    strip.renderOrder = 1;
    g.add(strip);
  }
  g.add(ghost(span(2.6, 7.6, D.ceilY - 0.06, D.ceilY - 0.02, -3.6, -3.5, M.lampWarm)));
  g.add(ghost(span(2.6, 7.6, D.ceilY - 0.06, D.ceilY - 0.02, 2.4, 2.5, M.lampWarm)));

  // A continuous line of light under the floor plate — at night the house
  // reads as a lit slab hovering in the trees.
  for (const z of [D.deckZ0 + 0.08, D.deckZ1 - 0.08]) {
    g.add(ghost(span(-D.deckX + 0.2, D.deckX - 0.2, D.slabBottom + 0.02, D.slabBottom + 0.07, z - 0.05, z + 0.05, M.lampSoft)));
  }
  for (const x of [-D.deckX + 0.08, D.deckX - 0.08]) {
    g.add(ghost(span(x - 0.05, x + 0.05, D.slabBottom + 0.02, D.slabBottom + 0.07, D.deckZ0 + 0.2, D.deckZ1 - 0.2, M.lampSoft)));
  }

  // Underwater strip along the pool's long wall.
  g.add(ghost(span(D.poolX0 + 0.1, D.poolX1 - 0.1, D.waterY - 0.5, D.waterY - 0.42, D.poolZ0 + 0.02, D.poolZ0 + 0.1, M.lampSoft)));

  // Practical lights.
  const points: [number, number, number, number][] = [
    [-5.4, 5.6, 0.4, 17],
    [-0.9, 5.9, 2.4, 14],
    [-1.2, 5.9, -2.6, 13],
    [5.6, 5.9, -1.6, 12],
    [3.4, 5.4, 2.9, 8],
    [-9.9, 4.9, 0, 6], // sauna
  ];
  for (const [x, y, z, intensity] of points) {
    const l = new THREE.PointLight(0xffc98a, intensity, 16, 2);
    l.position.set(x, y, z);
    g.add(l);
    registerLight(l, intensity);
  }

  // Fire pit and hearth glow.
  for (const [x, y, z, i] of [
    [8.2, D.deckY + 0.5, 5.6, 7],
    [-5.6, D.floorY + 0.6, -3.3, 6],
  ] as [number, number, number, number][]) {
    const l = new THREE.PointLight(0xff7a2e, i, 9, 2);
    l.position.set(x, y, z);
    g.add(l);
    registerLight(l, i);
  }

  return g;
}
