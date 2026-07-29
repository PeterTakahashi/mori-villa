import * as THREE from "three";
import { fbm } from "./noise";

/**
 * Material library for the villa.
 * Palette follows the NOT A HOTEL vocabulary: welded black steel, corten,
 * warm oak, board-formed concrete, and low-iron glass.
 */

function canvasTexture(
  size: number,
  paint: (ctx: CanvasRenderingContext2D, size: number) => void,
  repeat = 1,
): THREE.Texture {
  const c = document.createElement("canvas");
  c.width = c.height = size;
  const ctx = c.getContext("2d")!;
  paint(ctx, size);
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(repeat, repeat);
  tex.anisotropy = 8;
  return tex;
}

/** Soft mottled grayscale used as a roughness/blotch map. */
function mottle(scale: number, contrast: number, base: number): THREE.Texture {
  return canvasTexture(256, (ctx, size) => {
    const img = ctx.createImageData(size, size);
    for (let y = 0; y < size; y++) {
      for (let x = 0; x < size; x++) {
        const n = fbm((x / size) * scale, (y / size) * scale, 5);
        const v = Math.max(0, Math.min(255, (base + (n - 0.5) * contrast) * 255));
        const i = (y * size + x) * 4;
        img.data[i] = img.data[i + 1] = img.data[i + 2] = v;
        img.data[i + 3] = 255;
      }
    }
    ctx.putImageData(img, 0, 0);
  });
}

/** Vertical wood grain. */
function woodGrain(): THREE.Texture {
  return canvasTexture(
    256,
    (ctx, size) => {
      const img = ctx.createImageData(size, size);
      for (let y = 0; y < size; y++) {
        for (let x = 0; x < size; x++) {
          const warp = fbm((x / size) * 3, (y / size) * 0.5, 3) * 2.2;
          const rings = Math.sin((x / size) * 26 + warp * 3.4) * 0.5 + 0.5;
          const fine = fbm((x / size) * 60, (y / size) * 4, 2);
          const v = Math.max(0, Math.min(255, (0.62 + rings * 0.2 + (fine - 0.5) * 0.16) * 255));
          const i = (y * size + x) * 4;
          img.data[i] = img.data[i + 1] = img.data[i + 2] = v;
          img.data[i + 3] = 255;
        }
      }
      ctx.putImageData(img, 0, 0);
    },
    1,
  );
}

const concreteMap = mottle(4, 0.34, 0.72);
const cortenMap = mottle(7, 0.62, 0.6);
const woodMap = woodGrain();

export const M = {
  /** Welded steel plate — the slender MASU-style columns and mullions. */
  steel: new THREE.MeshStandardMaterial({
    color: 0x17181a,
    metalness: 0.86,
    roughness: 0.36,
    envMapIntensity: 7,
  }),

  steelMatte: new THREE.MeshStandardMaterial({
    color: 0x1d1e20,
    metalness: 0.4,
    roughness: 0.62,
    envMapIntensity: 5,
  }),

  /** Weathered corten — the closed sleeping volume. */
  corten: new THREE.MeshStandardMaterial({
    color: 0x8a4326,
    metalness: 0.38,
    roughness: 0.78,
    map: cortenMap,
    roughnessMap: cortenMap,
  }),

  /** Board-formed concrete for the slab edges and base. */
  concrete: new THREE.MeshStandardMaterial({
    color: 0x9d9a93,
    metalness: 0.02,
    roughness: 0.88,
    map: concreteMap,
    roughnessMap: concreteMap,
  }),

  /** Dark membrane roof — keeps the fifth elevation from blowing out. */
  roofMembrane: new THREE.MeshStandardMaterial({
    color: 0x33352f,
    metalness: 0.06,
    roughness: 0.93,
    map: concreteMap,
  }),

  concreteDark: new THREE.MeshStandardMaterial({
    color: 0x4a4a47,
    metalness: 0.02,
    roughness: 0.9,
    map: concreteMap,
  }),

  /** Warm oak — decking, soffit, interior floor. */
  oak: new THREE.MeshStandardMaterial({
    color: 0xb98a56,
    metalness: 0,
    roughness: 0.66,
    map: woodMap,
    roughnessMap: woodMap,
  }),

  oakDark: new THREE.MeshStandardMaterial({
    color: 0x7a5433,
    metalness: 0,
    roughness: 0.72,
    map: woodMap,
  }),

  /** Low-iron glazing. Cheap fake: thin transparency + strong env reflection. */
  glass: new THREE.MeshPhysicalMaterial({
    color: 0xdfeae6,
    metalness: 0,
    roughness: 0.02,
    transparent: true,
    opacity: 0.1,
    envMapIntensity: 4,
    side: THREE.DoubleSide,
    clearcoat: 1,
    clearcoatRoughness: 0.02,
    depthWrite: false,
  }),

  /** Frameless deck balustrade — slightly greener, more visible. */
  glassRail: new THREE.MeshPhysicalMaterial({
    color: 0xcfe0dc,
    metalness: 0,
    roughness: 0.04,
    transparent: true,
    opacity: 0.09,
    envMapIntensity: 3,
    side: THREE.DoubleSide,
    depthWrite: false,
  }),

  linen: new THREE.MeshStandardMaterial({ color: 0xd9d2c6, roughness: 0.94 }),
  wool: new THREE.MeshStandardMaterial({ color: 0x6f6a60, roughness: 0.98 }),
  charcoalFabric: new THREE.MeshStandardMaterial({ color: 0x35352f, roughness: 0.96 }),
  stone: new THREE.MeshStandardMaterial({
    color: 0x6a6660,
    roughness: 0.92,
    map: concreteMap,
  }),
  poolTile: new THREE.MeshStandardMaterial({
    color: 0x1c2b2c,
    roughness: 0.28,
    metalness: 0.1,
    envMapIntensity: 4,
  }),

  /** Emissive strips — the warm interior glow that carries the night shot. */
  lampWarm: new THREE.MeshStandardMaterial({
    color: 0x000000,
    emissive: 0xffbb72,
    emissiveIntensity: 1.7,
    toneMapped: true,
  }),
  lampSoft: new THREE.MeshStandardMaterial({
    color: 0x1a1610,
    emissive: 0xffcf9a,
    emissiveIntensity: 0.85,
  }),
  ember: new THREE.MeshStandardMaterial({
    color: 0x120a06,
    emissive: 0xff5a1e,
    emissiveIntensity: 1.9,
  }),

  bark: new THREE.MeshStandardMaterial({ color: 0x4a3f36, roughness: 0.95 }),
  birchBark: new THREE.MeshStandardMaterial({ color: 0xbfb8ab, roughness: 0.86 }),
  needle: new THREE.MeshStandardMaterial({ color: 0x4e6a45, roughness: 0.94 }),
  leaf: new THREE.MeshStandardMaterial({ color: 0x748c4e, roughness: 0.92 }),
  ground: new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.97, metalness: 0 }),
};

/** Materials whose emissive intensity is driven by the time-of-day system. */
export const EMISSIVE_MATERIALS = [M.lampWarm, M.lampSoft, M.ember];
for (const mat of EMISSIVE_MATERIALS) {
  mat.userData.baseEmissive = mat.emissiveIntensity;
}
