import * as THREE from 'three/webgpu';
import {
  abs, clamp, dot, exp, float, floor, fract, length, max, min, mix, mx_noise_float, normalize, pow, sin,
  smoothstep, sqrt, step, texture, uniform, uv, vec2, vec3, vec4,
} from 'three/tsl';
import type { SceneAssets } from './assets';
import type { PhotoCamera } from './camera';

// TSL node handles are loosely typed in @types/three; keep the shader code readable.
// eslint-disable-next-line @typescript-eslint/no-explicit-any
type N = any;

export const MAX_SPHERES = 3;
const RAIN_LAYERS = 8;
const SHADOW_STEPS = 18;
const REINHARD_K = 0.97;
const PI = Math.PI;

export interface CompositeUniforms {
  time: N;
  /** per light: min(k,1)*tint - 1 (dimming, linear space) */
  dimCoef: N[];
  /** per light: max(k-1,0)*tint (brightening, Reinhard HDR space) */
  boostCoef: N[];
  /** per light: k*tint*colour*power, for rain and fog */
  emission: N[];
  lightPos: N[];
  sphere: { pos: N; color: N; intensity: N; radius: N }[];
  rain: N;
  ripples: N;
  fog: N;
  haloGain: N;
  rainLight: N;
}

function hash12(p: N): N {
  // Dave Hoskins' hash without sine: stable across GPUs
  let p3: N = fract(vec3(p.x, p.y, p.x).mul(0.1031));
  p3 = p3.add(dot(p3, p3.yzx.add(33.33)));
  return fract(p3.x.add(p3.y).mul(p3.z));
}

/** Reversible Reinhard: display value y in [0,1] <-> HDR value x in [0, ~33]. */
const toHDR = (y: N): N => y.div(float(1).sub(min(y, 1).mul(REINHARD_K)));
const toDisplay = (x: N): N => x.div(float(1).add(x.mul(REINHARD_K)));

export function buildComposite(assets: SceneAssets, cam: PhotoCamera) {
  const info = assets.info;
  const nL = info.lights.length;
  const A = cam.a;
  const R = cam.aspect;
  const camH = cam.height;
  const camPos = vec3(0, camH, 0);
  const W = info.width;
  const H = info.height;

  const u: CompositeUniforms = {
    time: uniform(0),
    dimCoef: info.lights.map(() => uniform(new THREE.Vector3(0, 0, 0))),
    boostCoef: info.lights.map(() => uniform(new THREE.Vector3(0, 0, 0))),
    emission: info.lights.map(() => uniform(new THREE.Vector3(0, 0, 0))),
    lightPos: info.lights.map((l) => uniform(new THREE.Vector3(...l.pos))),
    sphere: Array.from({ length: MAX_SPHERES }, () => ({
      pos: uniform(new THREE.Vector3(0, 1, 5)),
      color: uniform(new THREE.Vector3(1, 0.8, 0.6)),
      intensity: uniform(0),
      radius: uniform(0.09),
    })),
    rain: uniform(0),
    ripples: uniform(1),
    fog: uniform(0),
    haloGain: uniform(1),
    rainLight: uniform(0.5),
  };

  // ------------------------------------------------------------------ geometry
  const vUv = uv();
  const baseUV = vec2(vUv.x, float(1).sub(vUv.y)); // image space, origin top-left
  const geom = texture(assets.geometry, baseUV);
  const depth = geom.w;
  const N = normalize(vec3(geom.x, geom.y, geom.z.negate())); // camera space (+z to viewer) -> world
  const rayAt = (uvN: N, d: N) => vec3(uvN.x.sub(0.5).mul(A).mul(d), float(camH).sub(uvN.y.sub(0.5).mul(A * R).mul(d)), d);
  const X = rayAt(baseUV, depth);
  const project = (p: N) => vec2(float(0.5).add(p.x.div(p.z.mul(A))), float(0.5).sub(p.y.sub(camH).div(p.z.mul(A * R))));
  const isGround = smoothstep(0.8, 0.95, N.y).mul(step(X.y, 0.12));
  const pixelNoise = hash12(baseUV.mul(vec2(W, H)));

  // ------------------------------------------------------------------ puddles & ripples
  const puddle = isGround.mul(smoothstep(0.05, 0.25, mx_noise_float(vec3(X.x.mul(0.9).add(3), 0, X.z.mul(0.45)))));
  let rippleOffset: N = vec2(0, 0);
  for (const [scale, rate, seed] of [[0.32, 0.9, 1.7], [0.45, 0.7, 9.1]] as const) {
    const p = vec2(X.x, X.z).div(scale).add(seed);
    const cell = floor(p);
    const f = fract(p);
    const centre = vec2(hash12(cell.add(0.37)), hash12(cell.add(5.21))).mul(0.5).add(0.25);
    const phase = fract(u.time.mul(rate).add(hash12(cell.add(seed))));
    const delta = f.sub(centre);
    const r = length(delta).add(1e-4);
    const ringR = phase.mul(0.24);
    const ring = sin(r.sub(ringR).mul(90)).mul(exp(r.sub(ringR).div(0.05).pow(2).negate())).mul(float(1).sub(phase));
    rippleOffset = rippleOffset.add(delta.div(r).mul(ring));
  }
  // world-space slope -> screen-space shift; foreshortened in v, smaller far away
  const duv = vec2(rippleOffset.x, rippleOffset.y.mul(0.5)).mul(0.012).div(depth.mul(A)).mul(u.rain).mul(u.ripples).mul(puddle);
  const imgUV = baseUV.add(duv);

  // ------------------------------------------------------------------ light layers
  const P = texture(assets.original, imgUV).rgb;
  const Ls = assets.layers.map((t) => texture(t, imgUV).rgb);
  let D: N = P;
  for (let i = 0; i < nL; i++) D = D.add(Ls[i].mul(u.dimCoef[i]));
  D = max(D, 0); // switching off and dimming: linear space, never below black
  let hdr: N = toHDR(D);
  const pHDR = toHDR(P);
  for (let i = 0; i < nL; i++) {
    // brightening: re-add the light's own HDR difference on top of the reversible curve
    const lHDR = pHDR.sub(toHDR(max(P.sub(Ls[i]), 0)));
    hdr = hdr.add(lHDR.mul(u.boostCoef[i]));
  }
  let colour: N = toDisplay(hdr);

  // albedo proxy for the added lights: the photo with every lamp removed
  let unlit: N = P;
  for (let i = 0; i < nL; i++) unlit = unlit.sub(Ls[i]);
  const albedo = clamp(sqrt(max(unlit, 0)).mul(0.9).add(0.03), 0, 0.85);

  // ------------------------------------------------------------------ light spheres
  const V = normalize(camPos.sub(X));
  const NdV = max(dot(N, V), 1e-3);
  const rough = mix(float(0.55), float(0.09), isGround); // wet road: 0.09
  const alpha = rough.mul(rough);
  const a2 = alpha.mul(alpha);
  const kG = alpha.mul(0.5);
  const Xbias = X.add(N.mul(0.02));
  for (const s of u.sphere) {
    const toL = s.pos.sub(X);
    const dist2 = max(dot(toL, toL), 1e-4);
    const dist = sqrt(dist2);
    const Ld = toL.div(dist);
    const NdL = max(dot(N, Ld), 0);
    const Hv = normalize(Ld.add(V));
    const NdH = max(dot(N, Hv), 0);
    const Dg = a2.div(NdH.mul(NdH).mul(a2.sub(1)).add(1).pow(2).mul(PI));
    const G = NdL.div(NdL.mul(float(1).sub(kG)).add(kG)).mul(NdV.div(NdV.mul(float(1).sub(kG)).add(kG)));
    const F = float(0.02).add(float(0.98).mul(pow(float(1).sub(max(dot(V, Hv), 0)), 5)));
    const spec = Dg.mul(G).mul(F).div(NdV.mul(4)).mul(mix(float(0.25), float(1), isGround));
    const diffuse = albedo.mul(NdL).div(PI);

    // contact shadow: march 18 steps towards the sphere through the depth map
    const maxT = min(dist.mul(0.95), 2.0);
    let occ: N = float(0);
    for (let j = 0; j < SHADOW_STEPS; j++) {
      const t = maxT.mul(float(j).add(pixelNoise).add(0.5).div(SHADOW_STEPS));
      const S = Xbias.add(Ld.mul(t));
      const sUV = project(S);
      const sceneD = texture(assets.geometry, sUV).w;
      const behind = S.z.sub(sceneD);
      const inside = step(0, sUV.x).mul(step(sUV.x, 1)).mul(step(0, sUV.y)).mul(step(sUV.y, 1));
      const hit = step(0.03, behind).mul(step(behind, 0.45)).mul(inside);
      occ = max(occ, hit.mul(1 - j / (SHADOW_STEPS * 1.6)));
    }
    const radiance = s.color.mul(s.intensity).div(dist2);
    colour = colour.add(diffuse.add(spec).mul(radiance).mul(float(1).sub(occ)));

    // long vertical reflection on the wet road (the mirror image of the sphere, stretched)
    const mUV = project(vec3(s.pos.x, s.pos.y.negate(), s.pos.z));
    const rPx = s.radius.mul(cam.focalPx).div(s.pos.z);
    const sx = rPx.mul(1.6).add(2);
    const dpx = baseUV.sub(mUV).mul(vec2(W, H));
    const streak = exp(dpx.x.div(sx).pow(2).add(dpx.y.div(sx.mul(7)).pow(2)).negate());
    colour = colour.add(s.color.mul(s.intensity).mul(streak).mul(isGround).mul(0.35).div(s.pos.z));

    // the sphere itself, hidden behind closer geometry
    const cUV = project(s.pos);
    const dc = length(baseUV.sub(cUV).mul(vec2(W, H)));
    const front = step(s.pos.z, depth.add(0.05));
    const disk = float(1).sub(smoothstep(rPx.sub(1), rPx.add(1), dc)).mul(front);
    const glow = exp(dc.div(rPx.mul(3).add(2)).pow(2).negate()).mul(0.06);
    colour = colour.add(s.color.mul(s.intensity).mul(disk.mul(0.6).add(glow)).mul(step(0.001, s.intensity)));
  }

  // ------------------------------------------------------------------ fog with per-light halos
  const fogAmt = float(1).sub(exp(u.fog.mul(depth).negate()));
  let halo: N = vec3(0, 0, 0);
  const tiles = info.halos.tiles;
  for (let i = 0; i < nL; i++) {
    const tv = clamp(baseUV.y, 0.01, 0.99).add(i).div(tiles);
    halo = halo.add(texture(assets.halos, vec2(baseUV.x, tv)).rgb.mul(u.dimCoef[i].add(1).add(u.boostCoef[i])));
  }
  const fogColour = vec3(0.010, 0.012, 0.016).add(halo.mul(u.haloGain));
  colour = mix(colour, fogColour, fogAmt);

  // ------------------------------------------------------------------ rain: 8 depth layers of streaks
  // shutter 1/50 s at 5.5-9.5 m/s -> 11-19 cm streaks; thin-lens blur around the 6 m focus plane
  const focus = info.camera.focusDistance;
  const aperture = 0.012; // m, entrance pupil
  let rain: N = vec3(0, 0, 0);
  for (let j = 0; j < RAIN_LAYERS; j++) {
    const dj = 1.5 * 1.4 ** j; // 1.5 m ... 16 m
    const blurW = (aperture * Math.abs(dj - focus)) / focus;
    const width0 = 0.0007;
    const pixW = (dj * A) / W; // one pixel at this depth, metres
    const w = Math.max(Math.sqrt(width0 * width0 + blurW * blurW), pixW * 0.7);
    const wx = baseUV.x.sub(0.5).mul(A * dj);
    const wy = baseUV.y.sub(0.5).mul(-A * R * dj);
    const cellSize = vec2(0.09 * (1 + j * 0.15), 0.6);
    const q = vec2(wx.add(wy.mul(0.12)), wy.add(u.time.mul(7.5 + j * 0.2)));
    const qc = q.div(cellSize);
    const id = floor(qc).add(j * 17.3);
    const f = fract(qc);
    const present = step(float(1).sub(u.rain.mul(0.55)), hash12(id));
    const cx = hash12(id.add(3.1)).mul(0.7).add(0.15);
    const len = hash12(id.add(7.7)).mul(0.08).add(0.11);
    const dx = f.x.sub(cx).mul(cellSize.x);
    const dy = abs(f.y.sub(0.5).mul(cellSize.y));
    const halfLen = len.mul(0.5).add(blurW * 0.5);
    const across = exp(dx.mul(dx).div(2 * w * w).negate());
    const along = float(1).sub(smoothstep(halfLen.sub(Math.max(blurW, 0.01)), halfLen, dy));
    const visible = smoothstep(dj - 0.25, dj + 0.25, depth); // drops behind a surface are hidden
    // the same water spread over a wider (defocused) streak: thicker means fainter
    const strength = across.mul(along).mul(present).mul(visible).mul(Math.min(1, (width0 / w) * 1.5));

    // only drops lit from behind glow: Henyey-Greenstein forward scattering, g = 0.75
    const Xd = vec3(wx, wy.add(camH), dj);
    const toCam = normalize(camPos.sub(Xd));
    const g = 0.75;
    let rad: N = vec3(0.0015, 0.0018, 0.0024);
    const lightsForRain: [N, N][] = [
      ...u.lightPos.map((p, i) => [p, u.emission[i]] as [N, N]),
      ...u.sphere.map((s) => [s.pos, s.color.mul(s.intensity)] as [N, N]),
    ];
    for (const [lp, em] of lightsForRain) {
      const d = Xd.sub(lp);
      const d2 = max(dot(d, d), 0.15);
      const cosT = dot(d.div(sqrt(d2)), toCam);
      const hg = float((1 - g * g) / (4 * PI)).div(pow(float(1 + g * g).sub(cosT.mul(2 * g)), 1.5));
      rad = rad.add(em.mul(hg).div(d2));
    }
    rain = rain.add(rad.mul(strength).mul(u.rainLight).mul(exp(u.fog.mul(-dj))));
  }
  colour = colour.add(rain.mul(step(0.001, u.rain)));

  const material = new THREE.MeshBasicNodeMaterial();
  material.colorNode = vec4(colour, 1);
  material.depthTest = false;
  material.depthWrite = false;
  return { material, uniforms: u };
}

