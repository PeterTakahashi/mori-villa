import * as THREE from "three";
import * as BufferGeometryUtils from "three/addons/utils/BufferGeometryUtils.js";
import { makeRng } from "../core/noise";
import { M } from "../core/materials";
import { terrainHeight } from "./terrain";

/** Shared clock for the foliage sway. */
export const windTime = { value: 0 };

/**
 * Adds a gentle sway to instanced foliage. The offset is applied in the
 * instance's local space, so taller trees move further — which is what
 * makes the forest read as alive rather than as a field of props.
 */
function applyWind(material: THREE.Material, amount: number): THREE.Material {
  const m = material.clone();
  m.onBeforeCompile = (shader) => {
    shader.uniforms.uTime = windTime;
    shader.vertexShader = shader.vertexShader
      .replace("#include <common>", "#include <common>\nuniform float uTime;")
      .replace(
        "#include <begin_vertex>",
        `#include <begin_vertex>
        #ifdef USE_INSTANCING
          vec3 iPos = instanceMatrix[3].xyz;
          float ph = iPos.x * 0.19 + iPos.z * 0.23;
          float sway = sin( uTime * 0.9 + ph ) * 0.6 + sin( uTime * 1.7 + ph * 2.1 ) * 0.4;
          float h = max( transformed.y, 0.0 );
          transformed.x += sway * ${amount.toFixed(3)} * h;
          transformed.z += cos( uTime * 0.72 + ph * 1.3 ) * ${(amount * 0.7).toFixed(3)} * h;
        #endif`,
      );
  };
  m.customProgramCacheKey = () => `wind${amount}`;
  return m;
}

/** Cone-stacked spruce, normalised to 1 unit tall. Tiers overlap heavily so
 *  the trunk never shows through between them. */
function coniferCanopy(): THREE.BufferGeometry {
  const parts: THREE.BufferGeometry[] = [];
  const tiers = 7;
  for (let i = 0; i < tiers; i++) {
    const t = i / (tiers - 1);
    const base = 0.15 + t * 0.72;
    const r = 0.235 * (1 - t) ** 0.9 + 0.018;
    const h = 0.34 * (1 - t * 0.45);
    const cone = new THREE.ConeGeometry(r, h, 8, 1);
    cone.translate(0, base + h / 2, 0);
    parts.push(cone);
  }
  return BufferGeometryUtils.mergeGeometries(parts, false)!;
}

/** Loose blobs for the birch and maple understory. */
function broadleafCanopy(rng: () => number): THREE.BufferGeometry {
  const parts: THREE.BufferGeometry[] = [];
  const blobs = 4;
  for (let i = 0; i < blobs; i++) {
    const geo = new THREE.IcosahedronGeometry(0.16 + rng() * 0.09, 1);
    const a = (i / blobs) * Math.PI * 2 + rng();
    const rad = i === 0 ? 0 : 0.1 + rng() * 0.11;
    geo.scale(1, 0.78, 1);
    geo.translate(Math.cos(a) * rad, 0.66 + rng() * 0.24, Math.sin(a) * rad);
    parts.push(geo);
  }
  return BufferGeometryUtils.mergeGeometries(parts, false)!;
}

interface Species {
  count: number;
  trunkGeo: THREE.BufferGeometry;
  canopyGeo: THREE.BufferGeometry;
  trunkMat: THREE.Material;
  canopyMat: THREE.Material;
  minH: number;
  maxH: number;
  hue: [number, number];
  sat: [number, number];
  light: [number, number];
  wind: number;
}

export function createForest(exclude: (x: number, z: number) => boolean): THREE.Group {
  const g = new THREE.Group();
  g.name = "forest";
  const rng = makeRng(1337);

  // Trunks stop inside the canopy — anything above it would read as a mast.
  const spruceTrunk = new THREE.CylinderGeometry(0.02, 0.045, 0.5, 6);
  spruceTrunk.translate(0, 0.25, 0);
  const birchTrunk = new THREE.CylinderGeometry(0.014, 0.026, 0.68, 7);
  birchTrunk.translate(0, 0.34, 0);

  const species: Species[] = [
    {
      count: 560,
      trunkGeo: spruceTrunk,
      canopyGeo: coniferCanopy(),
      trunkMat: M.bark,
      canopyMat: applyWind(M.needle, 0.012),
      minH: 9,
      maxH: 22,
      hue: [0.25, 0.33],
      sat: [0.18, 0.4],
      light: [0.42, 0.78],
      wind: 0.012,
    },
    {
      count: 300,
      trunkGeo: birchTrunk,
      canopyGeo: broadleafCanopy(makeRng(77)),
      trunkMat: M.birchBark,
      canopyMat: applyWind(M.leaf, 0.026),
      minH: 6,
      maxH: 13,
      hue: [0.17, 0.26],
      sat: [0.24, 0.5],
      light: [0.5, 0.86],
      wind: 0.026,
    },
  ];

  const dummy = new THREE.Object3D();
  const color = new THREE.Color();

  for (const sp of species) {
    const trunks = new THREE.InstancedMesh(sp.trunkGeo, sp.trunkMat, sp.count);
    const canopy = new THREE.InstancedMesh(sp.canopyGeo, sp.canopyMat, sp.count);
    trunks.castShadow = canopy.castShadow = true;
    trunks.receiveShadow = canopy.receiveShadow = true;
    // Instances are placed by hand across the whole site; skip auto-culling.
    trunks.frustumCulled = canopy.frustumCulled = false;

    let n = 0;
    let guard = 0;
    while (n < sp.count && guard++ < sp.count * 30) {
      const a = rng() * Math.PI * 2;
      // sqrt keeps the density even instead of clumping at the centre
      const r = 15 + Math.sqrt(rng()) * 128;
      const x = Math.cos(a) * r;
      const z = Math.sin(a) * r;
      if (exclude(x, z)) continue;

      const h = sp.minH + rng() ** 1.4 * (sp.maxH - sp.minH);
      dummy.position.set(x, terrainHeight(x, z) - 0.15, z);
      dummy.rotation.set((rng() - 0.5) * 0.05, rng() * Math.PI * 2, (rng() - 0.5) * 0.05);
      dummy.scale.set(h * (0.85 + rng() * 0.3), h, h * (0.85 + rng() * 0.3));
      dummy.updateMatrix();
      trunks.setMatrixAt(n, dummy.matrix);
      canopy.setMatrixAt(n, dummy.matrix);

      color.setHSL(
        sp.hue[0] + rng() * (sp.hue[1] - sp.hue[0]),
        sp.sat[0] + rng() * (sp.sat[1] - sp.sat[0]),
        sp.light[0] + rng() * (sp.light[1] - sp.light[0]),
      );
      canopy.setColorAt(n, color);
      n++;
    }
    trunks.count = n;
    canopy.count = n;
    trunks.instanceMatrix.needsUpdate = true;
    canopy.instanceMatrix.needsUpdate = true;
    if (canopy.instanceColor) canopy.instanceColor.needsUpdate = true;
    g.add(trunks, canopy);
  }

  return g;
}
