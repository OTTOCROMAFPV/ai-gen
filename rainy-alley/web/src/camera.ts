import * as THREE from 'three/webgpu';
import type { SceneAssets } from './assets';

/**
 * Pinhole camera reconstructed from the photo: 35 mm-equivalent focal length on a 36 mm
 * wide sensor, optical axis horizontal, 0.86 m above the road.
 * World: x right, y up, z forward (metres). Image uv: origin top-left.
 */
export class PhotoCamera {
  readonly a: number; // 36 / focal: tan of half-FOV * 2
  readonly aspect: number; // height / width
  readonly height: number;
  readonly width: number;
  readonly pixelsH: number;

  constructor(readonly assets: SceneAssets) {
    const c = assets.info.camera;
    this.a = 36 / c.focal35mm;
    this.aspect = assets.info.height / assets.info.width;
    this.height = c.height;
    this.width = assets.info.width;
    this.pixelsH = assets.info.height;
  }

  get focalPx(): number {
    return this.width / this.a;
  }

  depthAt(u: number, v: number): number {
    const d = this.assets.depth;
    const x = Math.min(d.width - 1, Math.max(0, Math.floor(u * d.width)));
    const y = Math.min(d.height - 1, Math.max(0, Math.floor(v * d.height)));
    return d.data[y * d.width + x];
  }

  unproject(u: number, v: number, depth = this.depthAt(u, v)): THREE.Vector3 {
    return new THREE.Vector3((u - 0.5) * this.a * depth, this.height - (v - 0.5) * this.a * this.aspect * depth, depth);
  }

  project(p: THREE.Vector3): THREE.Vector2 {
    return new THREE.Vector2(0.5 + p.x / (p.z * this.a), 0.5 - (p.y - this.height) / (p.z * this.a * this.aspect));
  }
}
