import * as THREE from "three";
import { EffectComposer } from "three/addons/postprocessing/EffectComposer.js";
import { RenderPass } from "three/addons/postprocessing/RenderPass.js";
import { UnrealBloomPass } from "three/addons/postprocessing/UnrealBloomPass.js";
import { OutputPass } from "three/addons/postprocessing/OutputPass.js";
import { SMAAPass } from "three/addons/postprocessing/SMAAPass.js";

import "./style.css";
import { Environment } from "./world/environment";
import { createTerrain, createGroundCover, createApproach } from "./world/terrain";
import { createForest, windTime } from "./world/forest";
import { createVilla } from "./world/villa";
import { createPool } from "./world/pool";
import { createInterior } from "./world/interior";
import { CameraDirector, VIEWS } from "./ui/tour";
import { createOverlay } from "./ui/overlay";

/* ---------- renderer ------------------------------------------------ */

const canvas = document.getElementById("scene") as HTMLCanvasElement;
const renderer = new THREE.WebGLRenderer({
  canvas,
  antialias: false,
  powerPreference: "high-performance",
});
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 0.8;

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(42, window.innerWidth / window.innerHeight, 0.4, 3000);
camera.position.set(-13.5, 3.4, -30);

const director = new CameraDirector(camera, renderer.domElement);

/* ---------- post ---------------------------------------------------- */

// `?post=off` bypasses the whole post chain and draws straight to the canvas.
// Software rasterisers (headless Chrome on SwiftShader, which is how the
// screenshot script runs) return black frames from the float render targets.
const usePost = new URLSearchParams(location.search).get("post") !== "off";

const composer = new EffectComposer(renderer);
composer.addPass(new RenderPass(scene, camera));
const bloom = new UnrealBloomPass(
  new THREE.Vector2(window.innerWidth, window.innerHeight),
  0.5,
  0.7,
  0.75,
);
composer.addPass(bloom);
composer.addPass(new OutputPass());
// SMAA last, on the tone-mapped image — the building is all thin edges.
const smaa = new SMAAPass();
composer.addPass(smaa);

/* ---------- ui ------------------------------------------------------ */

const overlay = createOverlay({
  onView: (i) => {
    director.goTo(i);
    overlay.setView(i);
    overlay.setCinema(!!VIEWS[i].cinema);
    overlay.hideHint();
  },
  onPreset: (id) => {
    env.setPreset(id);
    overlay.setPreset(id);
  },
});

/* ---------- world --------------------------------------------------- */

const env = new Environment(scene, renderer, "golden");

/** Keep the forest out of the clearing, the building and the approach. */
function pathX(z: number): number {
  const t = THREE.MathUtils.clamp((-11 - z) / 34, 0, 1);
  return Math.sin(t * 2.3) * 5.5 - t * 1.5;
}
function excludeVegetation(x: number, z: number): boolean {
  if (x > -15.5 && x < 15.5 && z > -10.5 && z < 12.5) return true;
  if (z < -8 && z > -50 && Math.abs(x - pathX(z)) < 3.4) return true;
  return false;
}

const pool = createPool();

/** Let the browser paint between build steps, even in a background tab. */
function yieldToBrowser(): Promise<void> {
  return new Promise((resolve) => {
    const ch = new MessageChannel();
    ch.port1.onmessage = () => {
      ch.port1.close();
      resolve();
    };
    ch.port2.postMessage(null);
  });
}

async function build(): Promise<void> {
  const steps: Array<[number, () => void]> = [
    [0.15, () => scene.add(createTerrain())],
    [0.4, () => scene.add(createForest(excludeVegetation))],
    [0.55, () => scene.add(createGroundCover(excludeVegetation), createApproach())],
    [0.75, () => scene.add(createVilla())],
    [0.88, () => scene.add(pool.group)],
    [1, () => scene.add(createInterior((l, base) => env.registerInteriorLight(l, base)))],
  ];
  for (const [progress, step] of steps) {
    step();
    overlay.setProgress(progress);
    // Yield with a message-channel task, not rAF: a background tab freezes rAF
    // entirely and the build would never finish.
    await yieldToBrowser();
  }
  // Warm up shader compilation so the first frame doesn't stutter.
  await renderer.compileAsync(scene, camera);
}

/* ---------- loop ---------------------------------------------------- */

let elapsed = 0;
let last = performance.now();

function animate(): void {
  const now = performance.now();
  const dt = Math.min((now - last) / 1000, 0.1);
  last = now;
  elapsed += dt;

  windTime.value = elapsed;
  pool.update(elapsed);
  director.update(dt);
  env.update(dt, director.controls.target, camera.position.y);

  if (usePost) {
    bloom.strength = env.now.bloomStrength;
    bloom.threshold = env.now.bloomThreshold;
    composer.render();
  } else {
    renderer.render(scene, camera);
  }
}

function onResize(): void {
  const w = window.innerWidth;
  const h = window.innerHeight;
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.setSize(w, h);
  composer.setSize(w, h);
  bloom.setSize(w, h);
  smaa.setSize(w, h);
}
window.addEventListener("resize", onResize);

canvas.addEventListener("pointerdown", () => {
  overlay.hideHint();
  // Reaching for the model means you want to see it, not read the card.
  overlay.collapseCard();
});
canvas.addEventListener("wheel", () => overlay.hideHint(), { once: true, passive: true });

/* ---------- go ------------------------------------------------------ */

build().then(() => {
  director.goTo(0, true);
  overlay.setView(0);
  overlay.setPreset(env.presetId);
  renderer.setAnimationLoop(animate);
  window.setTimeout(() => overlay.reveal(), 120);
});

// Expose a couple of handles for tuning from the console.
Object.assign(window as unknown as Record<string, unknown>, {
  scene,
  camera,
  env,
  director,
  renderer,
  composer,
});
