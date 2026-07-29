import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";

export interface Viewpoint {
  id: string;
  label: string;
  position: [number, number, number];
  target: [number, number, number];
  /** hide the property card while the camera sits here */
  cinema?: boolean;
}

export const VIEWS: Viewpoint[] = [
  {
    id: "arrival",
    label: "アプローチ",
    position: [-13.5, 3.4, -30],
    target: [1.5, 5.4, -2],
  },
  {
    id: "float",
    label: "浮遊",
    position: [-27, 1.6, 20.5],
    target: [-3, 5.2, 2],
  },
  {
    id: "pool",
    label: "インフィニティプール",
    position: [-10.4, 5.3, 5.6],
    target: [3.5, 4.0, 9.8],
  },
  {
    id: "living",
    label: "リビング",
    position: [-7.3, 5.4, -3.6],
    target: [3.0, 4.3, 8.5],
    cinema: true,
  },
  {
    id: "bedroom",
    label: "ベッドルーム",
    position: [7.4, 5.0, -3.4],
    target: [2.6, 4.3, 7.5],
    cinema: true,
  },
  {
    id: "site",
    label: "全景",
    position: [40, 27, 46],
    target: [0, 4, 1],
  },
];

const easeInOutCubic = (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2);

/**
 * Drives the camera between the marketing viewpoints, then hands control
 * back to the user's orbit controls once it arrives.
 */
export class CameraDirector {
  readonly controls: OrbitControls;
  private from = new THREE.Vector3();
  private to = new THREE.Vector3();
  private fromTarget = new THREE.Vector3();
  private toTarget = new THREE.Vector3();
  private t = 1;
  private duration = 1;
  private current = -1;
  private onArriveCb?: (v: Viewpoint) => void;

  constructor(
    private readonly camera: THREE.PerspectiveCamera,
    dom: HTMLElement,
  ) {
    this.controls = new OrbitControls(camera, dom);
    this.controls.enableDamping = true;
    this.controls.dampingFactor = 0.055;
    this.controls.rotateSpeed = 0.42;
    this.controls.zoomSpeed = 0.75;
    this.controls.panSpeed = 0.5;
    this.controls.minDistance = 3;
    this.controls.maxDistance = 150;
    this.controls.minPolarAngle = 0.12;
    this.controls.maxPolarAngle = 1.545;
    this.controls.screenSpacePanning = false;
  }

  onArrive(cb: (v: Viewpoint) => void): void {
    this.onArriveCb = cb;
  }

  get index(): number {
    return this.current;
  }

  get moving(): boolean {
    return this.t < 1;
  }

  goTo(index: number, immediate = false): void {
    const v = VIEWS[index];
    if (!v) return;
    this.current = index;
    this.from.copy(this.camera.position);
    this.fromTarget.copy(this.controls.target);
    this.to.set(...v.position);
    this.toTarget.set(...v.target);

    if (immediate) {
      this.camera.position.copy(this.to);
      this.controls.target.copy(this.toTarget);
      this.controls.update();
      this.t = 1;
      this.onArriveCb?.(v);
      return;
    }
    const dist = this.from.distanceTo(this.to);
    this.duration = THREE.MathUtils.clamp(1.1 + dist * 0.022, 1.4, 3.2);
    this.t = 0;
    this.controls.enabled = false;
  }

  update(dt: number): void {
    if (this.t < 1) {
      this.t = Math.min(1, this.t + dt / this.duration);
      const e = easeInOutCubic(this.t);
      this.camera.position.lerpVectors(this.from, this.to, e);
      // Lift the path slightly so the camera arcs rather than slides.
      this.camera.position.y += Math.sin(e * Math.PI) * Math.min(6, this.from.distanceTo(this.to) * 0.06);
      this.controls.target.lerpVectors(this.fromTarget, this.toTarget, e);
      if (this.t >= 1) {
        this.controls.enabled = true;
        this.onArriveCb?.(VIEWS[this.current]);
      }
    }
    this.controls.update();
  }
}
