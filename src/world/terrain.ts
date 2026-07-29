import * as THREE from "three";
import { fbm, makeRng, smoothstep } from "../core/noise";
import { M } from "../core/materials";

/**
 * The site: a gently sloping plateau in the Kitakaruizawa forest.
 * The land falls away toward +Z, which is why the deck ends up ~5m above
 * grade on the pool side — that is where the infinity edge does its work.
 */
export function terrainHeight(x: number, z: number): number {
  const slope = -0.085 * z;
  const broad = (fbm(x * 0.012 + 11.3, z * 0.012 + 4.7, 4) - 0.5) * 5.6;
  const mid = (fbm(x * 0.045 - 3.1, z * 0.045 + 9.2, 3) - 0.5) * 1.5;
  const fine = (fbm(x * 0.17, z * 0.17, 2) - 0.5) * 0.34;
  // Settle the ground a little where the house sits, as a graded clearing would.
  const d = Math.hypot(x * 0.62, z * 0.8);
  const calm = smoothstep(9, 26, d);
  return slope + broad + mid * (0.35 + 0.65 * calm) + fine * (0.3 + 0.7 * calm);
}

const SIZE = 300;
const SEGMENTS = 240;

export function createTerrain(): THREE.Mesh {
  const geo = new THREE.PlaneGeometry(SIZE, SIZE, SEGMENTS, SEGMENTS);
  geo.rotateX(-Math.PI / 2);

  const pos = geo.attributes.position as THREE.BufferAttribute;
  const colors = new Float32Array(pos.count * 3);
  const humus = new THREE.Color(0x2b2519);
  const moss = new THREE.Color(0x3d4a2b);
  const dust = new THREE.Color(0x6b6152);
  const c = new THREE.Color();

  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i);
    const z = pos.getZ(i);
    pos.setY(i, terrainHeight(x, z));

    const m = fbm(x * 0.09 + 40, z * 0.09, 3);
    c.copy(humus).lerp(moss, smoothstep(0.4, 0.72, m));
    // Bleach the ridges slightly so the undulation reads under flat light.
    const dry = smoothstep(0.62, 0.9, fbm(x * 0.02 - 20, z * 0.02 + 7, 2));
    c.lerp(dust, dry * 0.22);
    colors[i * 3] = c.r;
    colors[i * 3 + 1] = c.g;
    colors[i * 3 + 2] = c.b;
  }
  geo.setAttribute("color", new THREE.BufferAttribute(colors, 3));
  geo.computeVertexNormals();

  const mesh = new THREE.Mesh(geo, M.ground);
  mesh.receiveShadow = true;
  mesh.name = "terrain";
  return mesh;
}

/** Boulders, fallen timber and low shrubs — the things that sell scale. */
export function createGroundCover(exclude: (x: number, z: number) => boolean): THREE.Group {
  const g = new THREE.Group();
  g.name = "groundCover";
  const rng = makeRng(90210);

  // --- boulders -----------------------------------------------------------
  const rockGeo = new THREE.IcosahedronGeometry(1, 1);
  {
    const p = rockGeo.attributes.position as THREE.BufferAttribute;
    for (let i = 0; i < p.count; i++) {
      const s = 0.72 + fbm(p.getX(i) * 2.4, p.getZ(i) * 2.4 + p.getY(i), 2) * 0.6;
      p.setXYZ(i, p.getX(i) * s, p.getY(i) * s * 0.72, p.getZ(i) * s);
    }
    rockGeo.computeVertexNormals();
  }
  const rocks = new THREE.InstancedMesh(rockGeo, M.stone, 90);
  rocks.castShadow = true;
  rocks.receiveShadow = true;
  const dummy = new THREE.Object3D();
  let n = 0;
  for (let i = 0; i < 600 && n < 90; i++) {
    const a = rng() * Math.PI * 2;
    const r = 12 + rng() * 100;
    const x = Math.cos(a) * r;
    const z = Math.sin(a) * r;
    if (exclude(x, z)) continue;
    const s = 0.35 + rng() * 1.5;
    dummy.position.set(x, terrainHeight(x, z) - s * 0.3, z);
    dummy.rotation.set(rng() * 0.4, rng() * Math.PI * 2, rng() * 0.4);
    dummy.scale.setScalar(s);
    dummy.updateMatrix();
    rocks.setMatrixAt(n++, dummy.matrix);
  }
  rocks.count = n;
  g.add(rocks);

  // --- shrubs / ferns -----------------------------------------------------
  const shrubGeo = new THREE.IcosahedronGeometry(1, 0);
  shrubGeo.scale(1, 0.5, 1);
  const shrubs = new THREE.InstancedMesh(shrubGeo, M.needle, 420);
  shrubs.castShadow = true;
  shrubs.receiveShadow = true;
  const shrubColor = new THREE.Color();
  n = 0;
  for (let i = 0; i < 2600 && n < 420; i++) {
    const a = rng() * Math.PI * 2;
    const r = 10 + rng() * 110;
    const x = Math.cos(a) * r;
    const z = Math.sin(a) * r;
    if (exclude(x, z)) continue;
    const s = 0.5 + rng() * 1.1;
    dummy.position.set(x, terrainHeight(x, z) + s * 0.2, z);
    dummy.rotation.set(0, rng() * Math.PI * 2, 0);
    dummy.scale.set(s, s * (0.7 + rng() * 0.6), s);
    dummy.updateMatrix();
    shrubs.setMatrixAt(n, dummy.matrix);
    shrubColor.setHSL(0.24 + rng() * 0.07, 0.26 + rng() * 0.16, 0.13 + rng() * 0.1);
    shrubs.setColorAt(n, shrubColor);
    n++;
  }
  shrubs.count = n;
  if (shrubs.instanceColor) shrubs.instanceColor.needsUpdate = true;
  g.add(shrubs);

  // --- fallen logs --------------------------------------------------------
  const logGeo = new THREE.CylinderGeometry(0.24, 0.3, 1, 8);
  logGeo.rotateZ(Math.PI / 2);
  const logs = new THREE.InstancedMesh(logGeo, M.bark, 16);
  logs.castShadow = true;
  logs.receiveShadow = true;
  n = 0;
  for (let i = 0; i < 200 && n < 16; i++) {
    const a = rng() * Math.PI * 2;
    const r = 18 + rng() * 80;
    const x = Math.cos(a) * r;
    const z = Math.sin(a) * r;
    if (exclude(x, z)) continue;
    const len = 3 + rng() * 6;
    dummy.position.set(x, terrainHeight(x, z) + 0.18, z);
    dummy.rotation.set(rng() * 0.12, rng() * Math.PI * 2, rng() * 0.1);
    dummy.scale.set(len, 0.8 + rng() * 0.5, 0.8 + rng() * 0.5);
    dummy.updateMatrix();
    logs.setMatrixAt(n++, dummy.matrix);
  }
  logs.count = n;
  g.add(logs);

  return g;
}

/**
 * Stone slabs stepping through the forest from the parking clearing in the
 * north up to the foot of the stair.
 */
export function createApproach(): THREE.Group {
  const g = new THREE.Group();
  g.name = "approach";
  const rng = makeRng(4242);
  const slab = new THREE.BoxGeometry(1, 0.12, 1);
  const slabs = new THREE.InstancedMesh(slab, M.stone, 34);
  slabs.receiveShadow = true;
  slabs.castShadow = true;
  const dummy = new THREE.Object3D();
  for (let i = 0; i < 34; i++) {
    const t = i / 33;
    // A slight dog-leg so the house is revealed rather than announced.
    const z = -11 - t * 34;
    const x = Math.sin(t * 2.3) * 5.5 - t * 1.5;
    dummy.position.set(x, terrainHeight(x, z) + 0.06, z);
    dummy.rotation.set(0, Math.sin(t * 2.3) * 0.5 + (rng() - 0.5) * 0.16, 0);
    dummy.scale.set(1.5 + rng() * 0.5, 1, 0.9 + rng() * 0.3);
    dummy.updateMatrix();
    slabs.setMatrixAt(i, dummy.matrix);
  }
  g.add(slabs);
  return g;
}
