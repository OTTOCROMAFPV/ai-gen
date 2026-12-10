import * as THREE from 'three/webgpu';
import {
  cos, dot, float, floor, fract, length, log, max, mix, pass, screenUV, sin, sqrt, step, uniform, vec2, vec3,
} from 'three/tsl';
import { bloom } from 'three/addons/tsl/display/BloomNode.js';

// eslint-disable-next-line @typescript-eslint/no-explicit-any
type N = any;

export type CameraMode = 'clean' | 'photo' | 'cctv';

function hash13(p: N): N {
  let p3: N = fract(p.mul(0.1031));
  p3 = p3.add(dot(p3, p3.zyx.add(31.32)));
  return fract(p3.x.add(p3.y).mul(p3.z));
}

/** Standard normal sample per pixel, channel and frame (Box-Muller). */
function gauss(pix: N, seed: N, channel: number): N {
  const u1 = max(hash13(vec3(pix, seed.add(channel * 13.7))), 1e-6);
  const u2 = hash13(vec3(pix.add(17.1), seed.add(channel * 7.3 + 3.1)));
  return sqrt(log(u1).mul(-2)).mul(cos(u2.mul(2 * Math.PI)));
}

/**
 * Camera effects on top of the composited photo (all in linear light).
 *  clean: untouched, the reference for the bit-exact checks
 *  photo: thresholded bloom, vignetting, shot noise (~sqrt(signal)) + read noise
 *  cctv:  640x360, barrel distortion, low saturation, scan lines
 */
export class CameraFx {
  readonly frameSeed = uniform(0);
  readonly iso = uniform(1);
  private scenePass: N;
  private outputs: Record<CameraMode, N>;
  mode: CameraMode = 'clean';

  constructor(
    readonly post: THREE.PostProcessing,
    scene: THREE.Scene,
    camera: THREE.Camera,
    readonly size: { width: number; height: number },
  ) {
    this.scenePass = pass(scene, camera);
    const colour = this.scenePass.getTextureNode('output');
    this.outputs = {
      clean: colour,
      photo: this.photo(colour),
      cctv: this.cctv(colour),
    };
    this.setMode('clean');
  }

  setMode(mode: CameraMode): void {
    this.mode = mode;
    this.post.outputNode = this.outputs[mode];
    this.post.needsUpdate = true;
  }

  private photo(colour: N): N {
    const bloomNode = bloom(colour, 0.55, 0.35, 0.8);
    let c: N = colour.rgb.add(bloomNode.rgb);
    const p = screenUV.sub(0.5).mul(vec2(1, this.size.height / this.size.width));
    const r = length(p).mul(1.25);
    const vignette = float(1).div(float(1).add(r.mul(r)).pow(2)); // cos^4 falloff
    c = c.mul(vignette);
    const pix = floor(screenUV.mul(vec2(this.size.width, this.size.height)));
    const shotK = this.iso.mul(0.0009);
    const readSigma = this.iso.mul(0.0012);
    const n = vec3(gauss(pix, this.frameSeed, 0), gauss(pix, this.frameSeed, 1), gauss(pix, this.frameSeed, 2));
    const shot = sqrt(max(c, 0).mul(shotK)).mul(n);
    const read = vec3(gauss(pix, this.frameSeed, 3)).mul(readSigma).add(n.mul(readSigma.mul(0.5)));
    return max(c.add(shot).add(read), 0);
  }

  private cctv(colour: N): N {
    const res = vec2(640, 360);
    const p = screenUV.sub(0.5);
    const r2 = dot(p, p);
    const k = 0.22;
    const warped = p.mul(float(1).add(r2.mul(k))).div(1 + k * 0.5).add(0.5);
    const q = floor(warped.mul(res)).add(0.5).div(res);
    let c: N = colour.sample(q).rgb;
    const lum = dot(c, vec3(0.2126, 0.7152, 0.0722));
    c = mix(vec3(lum), c, 0.3).mul(vec3(0.95, 1.05, 0.98));
    // compress highlights like a cheap sensor, lift blacks
    c = c.div(c.add(0.6)).mul(1.5).add(0.004);
    const scan = float(0.82).add(sin(q.y.mul(360 * Math.PI)).abs().mul(0.18));
    const noise = hash13(vec3(floor(q.mul(res)), this.frameSeed)).sub(0.5).mul(0.03);
    c = c.mul(scan).add(noise);
    const inside = step(0, warped.x).mul(step(warped.x, 1)).mul(step(0, warped.y)).mul(step(warped.y, 1));
    return max(c.mul(inside), 0);
  }
}
