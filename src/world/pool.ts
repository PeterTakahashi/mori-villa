import * as THREE from "three";
import { Reflector } from "three/addons/objects/Reflector.js";
import { M } from "../core/materials";
import { span, ghost, group } from "../core/build";
import { D } from "./dims";

/**
 * A 9m infinity pool cut into the deck. The basin hangs below the floor plate
 * like a second, smaller volume — which is what makes the water look like it
 * ends in mid-air when you stand at the far edge.
 */

const WaterShader = {
  name: "PoolWaterShader",
  uniforms: {
    color: { value: null as THREE.Color | null },
    tDiffuse: { value: null as THREE.Texture | null },
    textureMatrix: { value: null as THREE.Matrix4 | null },
    uTime: { value: 0 },
  },
  vertexShader: /* glsl */ `
    uniform mat4 textureMatrix;
    varying vec4 vUv;
    varying vec2 vLocal;

    #include <common>
    #include <logdepthbuf_pars_vertex>

    void main() {
      vUv = textureMatrix * vec4( position, 1.0 );
      vLocal = position.xy;
      gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );
      #include <logdepthbuf_vertex>
    }`,
  fragmentShader: /* glsl */ `
    uniform vec3 color;
    uniform sampler2D tDiffuse;
    uniform float uTime;
    varying vec4 vUv;
    varying vec2 vLocal;

    #include <logdepthbuf_pars_fragment>

    void main() {
      #include <logdepthbuf_fragment>

      // two crossing wave trains, deliberately slow
      float w1 = sin( vLocal.y * 3.1 + uTime * 0.85 ) + sin( vLocal.x * 4.7 - uTime * 0.6 );
      float w2 = cos( vLocal.x * 2.6 - uTime * 0.72 ) + cos( vLocal.y * 5.3 + uTime * 1.05 );
      vec2 ripple = vec2( w1, w2 ) * 0.0026;

      vec4 base = texture2DProj( tDiffuse, vUv + vec4( ripple, 0.0, 0.0 ) );

      // deepen the reflection toward the water colour, and add a glancing sheen
      float sheen = 0.5 + 0.5 * sin( vLocal.y * 7.0 + uTime * 1.3 );
      vec3 rgb = mix( base.rgb, color, 0.30 ) + sheen * 0.012;

      // A mirrored sun disc arrives here at 20-30x white and detonates the
      // bloom pass. Compress anything above 1 instead of clipping it.
      float m = max( max( rgb.r, rgb.g ), rgb.b );
      if ( m > 1.0 ) rgb *= ( 1.0 + log( m ) ) / m;

      gl_FragColor = vec4( rgb, 1.0 );

      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }`,
};

export interface Pool {
  group: THREE.Group;
  update(t: number): void;
}

export function createPool(): Pool {
  const g = group("pool");
  const w = D.poolX1 - D.poolX0;
  const d = D.poolZ1 - D.poolZ0;
  const cx = (D.poolX0 + D.poolX1) / 2;
  const cz = (D.poolZ0 + D.poolZ1) / 2;

  // --- basin --------------------------------------------------------------
  const wall = 0.22;
  g.add(span(D.poolX0, D.poolX1, D.poolFloorY, D.poolFloorY + 0.18, D.poolZ0, D.poolZ1, M.poolTile));
  g.add(span(D.poolX0 - wall, D.poolX0, D.poolFloorY, D.deckY, D.poolZ0 - wall, D.poolZ1 + wall, M.poolTile));
  g.add(span(D.poolX1, D.poolX1 + wall, D.poolFloorY, D.deckY, D.poolZ0 - wall, D.poolZ1 + wall, M.poolTile));
  g.add(span(D.poolX0 - wall, D.poolX1 + wall, D.poolFloorY, D.deckY, D.poolZ0 - wall, D.poolZ0, M.poolTile));
  // the infinity lip: 30mm below the water, so the surface runs off it
  g.add(span(D.poolX0, D.poolX1, D.poolFloorY, D.waterY - 0.03, D.poolZ1, D.poolZ1 + 0.1, M.poolTile));

  // hanging box below the deck — the basin read as a mass from underneath
  g.add(
    span(
      D.poolX0 - wall,
      D.poolX1 + wall,
      D.poolFloorY - 0.24,
      D.slabBottom,
      D.poolZ0 - wall,
      D.poolZ1 + wall,
      M.concreteDark,
    ),
  );

  // catch gutter beyond the lip
  g.add(span(D.poolX0, D.poolX1, D.deckY - 0.5, D.deckY - 0.42, D.poolZ1 + 0.1, D.deckZ1, M.concreteDark));

  // --- water --------------------------------------------------------------
  const geo = new THREE.PlaneGeometry(w, d, 1, 1);
  const water = new Reflector(geo, {
    clipBias: 0.004,
    textureWidth: 1024,
    textureHeight: 1024,
    color: 0x2f6a6b,
    shader: WaterShader,
  });
  water.rotateX(-Math.PI / 2);
  water.position.set(cx, D.waterY, cz);
  water.name = "water";
  g.add(water);

  // the sheet of water spilling over the infinity edge
  const spill = ghost(
    span(D.poolX0, D.poolX1, D.waterY - 0.55, D.waterY, D.poolZ1 + 0.005, D.poolZ1 + 0.02, M.glass),
  );
  spill.renderOrder = 3;
  g.add(spill);

  const uniforms = (water.material as THREE.ShaderMaterial).uniforms;

  return {
    group: g,
    update(t: number) {
      uniforms.uTime.value = t;
    },
  };
}
