import * as THREE from "three";

const UNIT_BOX = new THREE.BoxGeometry(1, 1, 1);
const UNIT_CYL = new THREE.CylinderGeometry(0.5, 0.5, 1, 20);

/**
 * Box positioned by its CENTER. All architecture below is written in metres,
 * origin at the centre of the villa footprint, +Y up, -Z toward the valley view.
 */
export function box(
  w: number,
  h: number,
  d: number,
  x: number,
  y: number,
  z: number,
  material: THREE.Material,
): THREE.Mesh {
  const m = new THREE.Mesh(UNIT_BOX, material);
  m.scale.set(w, h, d);
  m.position.set(x, y, z);
  m.castShadow = true;
  m.receiveShadow = true;
  return m;
}

/** Box defined by its min/max extents — how architects actually think. */
export function span(
  x0: number,
  x1: number,
  y0: number,
  y1: number,
  z0: number,
  z1: number,
  material: THREE.Material,
): THREE.Mesh {
  return box(x1 - x0, y1 - y0, z1 - z0, (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, material);
}

export function cyl(
  radius: number,
  height: number,
  x: number,
  y: number,
  z: number,
  material: THREE.Material,
  radiusTop = radius,
): THREE.Mesh {
  const geo =
    radiusTop === radius
      ? UNIT_CYL
      : new THREE.CylinderGeometry(radiusTop / radius / 2, 0.5, 1, 20);
  const m = new THREE.Mesh(geo, material);
  m.scale.set(radius * 2, height, radius * 2);
  m.position.set(x, y, z);
  m.castShadow = true;
  m.receiveShadow = true;
  return m;
}

/** Non-shadowing decorative mesh (glass, lamps, water trim). */
export function ghost(mesh: THREE.Mesh): THREE.Mesh {
  mesh.castShadow = false;
  mesh.receiveShadow = false;
  return mesh;
}

export function group(name: string, ...children: THREE.Object3D[]): THREE.Group {
  const g = new THREE.Group();
  g.name = name;
  if (children.length) g.add(...children);
  return g;
}
