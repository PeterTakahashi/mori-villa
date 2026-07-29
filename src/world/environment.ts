import * as THREE from "three";
import { Sky } from "three/addons/objects/Sky.js";
import { fbm, lerp } from "../core/noise";
import { EMISSIVE_MATERIALS } from "../core/materials";

export interface TimePreset {
  id: string;
  label: string;
  /** degrees above horizon */
  elevation: number;
  /** degrees, 0 = north, clockwise */
  azimuth: number;
  turbidity: number;
  rayleigh: number;
  mie: number;
  cloudCoverage: number;
  cloudDensity: number;
  sunColor: number;
  sunIntensity: number;
  envIntensity: number;
  hemiColor: number;
  hemiIntensity: number;
  fogColor: number;
  fogDensity: number;
  exposure: number;
  bloomStrength: number;
  bloomThreshold: number;
  /** 0..1 — how hard the interior lighting is driven */
  interior: number;
  stars: number;
  mist: number;
}

export const PRESETS: TimePreset[] = [
  {
    id: "dawn",
    label: "朝もや",
    elevation: 5.5,
    azimuth: 96,
    turbidity: 6,
    rayleigh: 2.6,
    mie: 0.02,
    cloudCoverage: 0.52,
    cloudDensity: 0.5,
    sunColor: 0xffd3a8,
    sunIntensity: 1.9,
    envIntensity: 1.15,
    hemiColor: 0x9fb6c4,
    hemiIntensity: 0.5,
    fogColor: 0xb6c1bf,
    fogDensity: 0.0105,
    exposure: 1.3,
    bloomStrength: 0.24,
    bloomThreshold: 0.85,
    interior: 0.3,
    stars: 0,
    mist: 0.8,
  },
  {
    id: "day",
    label: "昼",
    elevation: 56,
    azimuth: 146,
    turbidity: 2.6,
    rayleigh: 1.1,
    mie: 0.005,
    cloudCoverage: 0.36,
    cloudDensity: 0.36,
    sunColor: 0xfff4e2,
    sunIntensity: 3.6,
    envIntensity: 1.35,
    hemiColor: 0xa8c4d6,
    hemiIntensity: 0.7,
    fogColor: 0x9db1b3,
    fogDensity: 0.0042,
    exposure: 1.45,
    bloomStrength: 0.2,
    bloomThreshold: 0.92,
    interior: 0.05,
    stars: 0,
    mist: 0.22,
  },
  {
    id: "golden",
    label: "夕景",
    elevation: 7,
    azimuth: 256,
    turbidity: 5.5,
    rayleigh: 2.4,
    mie: 0.028,
    cloudCoverage: 0.44,
    cloudDensity: 0.44,
    sunColor: 0xff9d55,
    sunIntensity: 2.7,
    envIntensity: 1.0,
    hemiColor: 0x6f7fa0,
    hemiIntensity: 0.36,
    fogColor: 0xa87a5c,
    fogDensity: 0.0062,
    exposure: 1.25,
    bloomStrength: 0.32,
    bloomThreshold: 0.8,
    interior: 0.3,
    stars: 0,
    mist: 0.3,
  },
  {
    id: "night",
    label: "夜",
    elevation: -9,
    azimuth: 300,
    turbidity: 0.6,
    rayleigh: 0.5,
    mie: 0.002,
    cloudCoverage: 0.3,
    cloudDensity: 0.6,
    sunColor: 0x9db6d8,
    sunIntensity: 0.22,
    envIntensity: 2.4,
    hemiColor: 0x2a3a54,
    hemiIntensity: 0.18,
    fogColor: 0x0b1119,
    fogDensity: 0.012,
    exposure: 1.3,
    bloomStrength: 0.5,
    bloomThreshold: 0.55,
    interior: 1,
    stars: 1,
    mist: 0.7,
  },
];

/** Numeric fields that get smoothly interpolated between presets. */
type NumKey =
  | "elevation"
  | "azimuth"
  | "turbidity"
  | "rayleigh"
  | "mie"
  | "cloudCoverage"
  | "cloudDensity"
  | "sunIntensity"
  | "envIntensity"
  | "hemiIntensity"
  | "fogDensity"
  | "exposure"
  | "bloomStrength"
  | "bloomThreshold"
  | "interior"
  | "stars"
  | "mist";

const NUM_KEYS: NumKey[] = [
  "elevation",
  "azimuth",
  "turbidity",
  "rayleigh",
  "mie",
  "cloudCoverage",
  "cloudDensity",
  "sunIntensity",
  "envIntensity",
  "hemiIntensity",
  "fogDensity",
  "exposure",
  "bloomStrength",
  "bloomThreshold",
  "interior",
  "stars",
  "mist",
];

interface RegisteredLight {
  light: THREE.Light;
  base: number;
}

function mistTexture(): THREE.Texture {
  const size = 256;
  const c = document.createElement("canvas");
  c.width = c.height = size;
  const ctx = c.getContext("2d")!;
  const img = ctx.createImageData(size, size);
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      // Tileable-ish fbm; fade nothing at edges since the plane is huge.
      const n = fbm((x / size) * 4, (y / size) * 4, 5);
      const a = Math.max(0, Math.min(1, (n - 0.42) * 2.4)) ** 1.6;
      const i = (y * size + x) * 4;
      img.data[i] = img.data[i + 1] = img.data[i + 2] = 255;
      img.data[i + 3] = a * 255;
    }
  }
  ctx.putImageData(img, 0, 0);
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  return tex;
}

/**
 * The Preetham sky in Sky.js emits radiance in its own units, roughly 15x above
 * the scale the rest of the scene is lit in. Left alone it clips to white, its
 * IBL convolution washes every material out, and every pixel of sky sits above
 * the bloom threshold — which is what turned the daytime views into a white
 * screen. Scaling the shader output once, here, puts sky, sun and lamps into
 * the same units, so `envIntensity` and `bloomThreshold` mean what they say.
 */
const SKY_LUMINANCE = 0.07;

function normaliseSky(sky: Sky): Sky {
  const mat = sky.material as THREE.ShaderMaterial;
  mat.uniforms.skyLuminance = { value: SKY_LUMINANCE };
  mat.fragmentShader =
    "uniform float skyLuminance;\n" +
    mat.fragmentShader.replace(
      "gl_FragColor = vec4( texColor, 1.0 );",
      "gl_FragColor = vec4( texColor * skyLuminance, 1.0 );",
    );
  mat.needsUpdate = true;
  return sky;
}

/**
 * Sun, sky, image-based lighting, fog, stars and ground mist — all driven by a
 * single time-of-day value that the UI switches between.
 */
export class Environment {
  readonly sky: Sky;
  readonly sun: THREE.DirectionalLight;
  readonly hemi: THREE.HemisphereLight;
  readonly stars: THREE.Points;
  readonly fog: THREE.FogExp2;

  /** Live interpolated values. Read by the renderer each frame. */
  readonly now: Record<NumKey, number>;
  readonly fogColor = new THREE.Color();
  readonly sunColor = new THREE.Color();
  readonly hemiColor = new THREE.Color();

  private target: TimePreset;
  private readonly pmrem: THREE.PMREMGenerator;
  private readonly envScene = new THREE.Scene();
  private readonly envSky: Sky;
  private envRT: THREE.WebGLRenderTarget | null = null;
  private envTimer = 0;
  private settling = 0;
  private readonly interiorLights: RegisteredLight[] = [];
  private readonly mistPlanes: THREE.Mesh[] = [];
  private readonly mistMat: THREE.MeshBasicMaterial;
  private readonly sunDir = new THREE.Vector3();
  private mistAltitude = 1;

  constructor(
    private readonly scene: THREE.Scene,
    private readonly renderer: THREE.WebGLRenderer,
    initial = "golden",
  ) {
    this.target = PRESETS.find((p) => p.id === initial) ?? PRESETS[1];

    this.sky = normaliseSky(new Sky());
    this.sky.scale.setScalar(1600);
    this.sky.name = "sky";
    scene.add(this.sky);

    // A separate, small copy of the sky is what we convolve into the IBL.
    this.envSky = normaliseSky(new Sky());
    this.envSky.scale.setScalar(120);
    this.envScene.add(this.envSky);
    this.pmrem = new THREE.PMREMGenerator(renderer);
    this.pmrem.compileEquirectangularShader();

    this.sun = new THREE.DirectionalLight(0xffffff, 3);
    this.sun.castShadow = true;
    this.sun.shadow.mapSize.set(2048, 2048);
    const cam = this.sun.shadow.camera;
    cam.left = -34;
    cam.right = 34;
    cam.top = 30;
    cam.bottom = -26;
    cam.near = 1;
    cam.far = 220;
    this.sun.shadow.bias = -0.0006;
    this.sun.shadow.normalBias = 0.045;
    this.sun.target.position.set(0, 3, 0);
    scene.add(this.sun, this.sun.target);

    // The ground colour is the forest floor bouncing back up under the slab.
    this.hemi = new THREE.HemisphereLight(0xa8c4d6, 0x4d4636, 0.4);
    scene.add(this.hemi);

    this.fog = new THREE.FogExp2(0xa9bcbd, 0.006);
    scene.fog = this.fog;

    this.stars = Environment.makeStars();
    scene.add(this.stars);

    this.mistMat = new THREE.MeshBasicMaterial({
      map: mistTexture(),
      transparent: true,
      opacity: 0,
      depthWrite: false,
      side: THREE.DoubleSide,
      fog: false,
      color: 0xdfe6e4,
    });
    for (let i = 0; i < 4; i++) {
      const plane = new THREE.Mesh(new THREE.PlaneGeometry(320, 320), this.mistMat.clone());
      plane.rotation.x = -Math.PI / 2;
      plane.position.y = 1.1 + i * 1.35;
      plane.renderOrder = 5;
      const map = (plane.material as THREE.MeshBasicMaterial).map!;
      map.repeat.set(2.4 + i * 0.5, 2.4 + i * 0.5);
      this.mistPlanes.push(plane);
      scene.add(plane);
    }

    this.now = {} as Record<NumKey, number>;
    for (const k of NUM_KEYS) this.now[k] = this.target[k];
    this.fogColor.setHex(this.target.fogColor);
    this.sunColor.setHex(this.target.sunColor);
    this.hemiColor.setHex(this.target.hemiColor);
    this.settling = 1;
    this.apply();
    this.refreshEnvironment();
  }

  private static makeStars(): THREE.Points {
    const count = 1600;
    const pos = new Float32Array(count * 3);
    const sizes = new Float32Array(count);
    for (let i = 0; i < count; i++) {
      // Uniform on the upper hemisphere.
      const u = (i * 2654435761) % 1000;
      const a = ((i * 7919) % 10000) / 10000;
      const b = (u % 997) / 997;
      const theta = a * Math.PI * 2;
      const y = 0.06 + b * 0.94;
      const r = Math.sqrt(1 - y * y);
      pos[i * 3] = Math.cos(theta) * r * 900;
      pos[i * 3 + 1] = y * 900;
      pos[i * 3 + 2] = Math.sin(theta) * r * 900;
      sizes[i] = 0.6 + ((i * 31) % 17) / 17;
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    const mat = new THREE.PointsMaterial({
      color: 0xdfe8ff,
      size: 1.7,
      sizeAttenuation: false,
      transparent: true,
      opacity: 0,
      depthWrite: false,
      fog: false,
    });
    const points = new THREE.Points(geo, mat);
    points.name = "stars";
    return points;
  }

  registerInteriorLight(light: THREE.Light, base: number): void {
    this.interiorLights.push({ light, base });
  }

  setPreset(id: string): void {
    const next = PRESETS.find((p) => p.id === id);
    if (!next || next === this.target) return;
    this.target = next;
    this.settling = 0;
  }

  get presetId(): string {
    return this.target.id;
  }

  /** Direction the sun is coming FROM (unit vector). */
  get sunDirection(): THREE.Vector3 {
    return this.sunDir;
  }

  update(dt: number, focus: THREE.Vector3, cameraY: number): void {
    // Ground mist only makes sense from inside it; seen from the air the
    // planes read as flat white sheets, so fade them out as we climb.
    this.mistAltitude = THREE.MathUtils.clamp((26 - cameraY) / 16, 0, 1);
    const k = 1 - Math.exp(-dt * 1.6);
    let moved = false;
    for (const key of NUM_KEYS) {
      const t = this.target[key];
      if (Math.abs(this.now[key] - t) > 1e-4) {
        this.now[key] = lerp(this.now[key], t, k);
        moved = true;
      }
    }
    this.fogColor.lerp(TMP_COLOR.setHex(this.target.fogColor), k);
    this.sunColor.lerp(TMP_COLOR.setHex(this.target.sunColor), k);
    this.hemiColor.lerp(TMP_COLOR.setHex(this.target.hemiColor), k);

    this.apply();

    // Keep the shadow frustum tight around whatever we're looking at.
    this.sun.target.position.set(focus.x, 3, focus.z);
    this.sun.position
      .copy(this.sunDir)
      .multiplyScalar(90)
      .add(this.sun.target.position);
    this.sun.target.updateMatrixWorld();

    // Sky clouds drift.
    this.sky.material.uniforms.time.value += dt * 0.35;

    for (const plane of this.mistPlanes) {
      const m = plane.material as THREE.MeshBasicMaterial;
      m.map!.offset.x += dt * 0.0022;
      m.map!.offset.y += dt * 0.0011;
    }

    this.envTimer += dt;
    if (moved) this.settling = 0;
    else this.settling += dt;
    // Re-convolve the sky into an env map while the light is changing, then stop.
    if (this.envTimer > 0.18 && (moved || this.settling < 0.6)) {
      this.envTimer = 0;
      this.refreshEnvironment();
    }
  }

  private apply(): void {
    const n = this.now;
    const phi = THREE.MathUtils.degToRad(90 - n.elevation);
    const theta = THREE.MathUtils.degToRad(n.azimuth);
    this.sunDir.setFromSphericalCoords(1, phi, theta);

    for (const sky of [this.sky, this.envSky]) {
      const u = sky.material.uniforms;
      u.turbidity.value = n.turbidity;
      u.rayleigh.value = n.rayleigh;
      u.mieCoefficient.value = n.mie;
      u.mieDirectionalG.value = 0.86;
      u.cloudCoverage.value = n.cloudCoverage;
      u.cloudDensity.value = n.cloudDensity;
      u.sunPosition.value.copy(this.sunDir);
      u.time.value = this.sky.material.uniforms.time.value;
    }

    this.sun.color.copy(this.sunColor);
    this.sun.intensity = n.sunIntensity;
    this.hemi.color.copy(this.hemiColor);
    this.hemi.intensity = n.hemiIntensity;

    this.fog.color.copy(this.fogColor);
    this.fog.density = n.fogDensity;
    this.scene.background = null;
    this.scene.environmentIntensity = n.envIntensity;

    (this.stars.material as THREE.PointsMaterial).opacity = n.stars;
    this.stars.visible = n.stars > 0.01;

    for (let i = 0; i < this.mistPlanes.length; i++) {
      const m = this.mistPlanes[i].material as THREE.MeshBasicMaterial;
      m.opacity = n.mist * this.mistAltitude * (0.13 - i * 0.024);
      m.color.copy(this.fogColor).lerp(WHITE, 0.55);
      this.mistPlanes[i].visible = m.opacity > 0.004;
    }

    for (const { light, base } of this.interiorLights) {
      light.intensity = base * n.interior;
    }
    for (const mat of EMISSIVE_MATERIALS) {
      mat.emissiveIntensity = (mat.userData.baseEmissive ?? 1) * (0.1 + n.interior * 0.95);
    }

    this.renderer.toneMappingExposure = n.exposure;
  }

  private refreshEnvironment(): void {
    const prev = this.envRT;
    this.envRT = this.pmrem.fromScene(this.envScene, 0, 0.1, 400);
    this.scene.environment = this.envRT.texture;
    prev?.dispose();
  }

  dispose(): void {
    this.envRT?.dispose();
    this.pmrem.dispose();
  }
}

const TMP_COLOR = new THREE.Color();
const WHITE = new THREE.Color(0xffffff);
