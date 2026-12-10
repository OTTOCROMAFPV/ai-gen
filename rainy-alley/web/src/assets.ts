import * as THREE from 'three/webgpu';

export type LightType = 'incandescent' | 'sodium' | 'fluorescent' | 'sign' | 'led';

export interface LightInfo {
  id: string;
  name: string;
  type: LightType;
  layer: string;
  uv: [number, number];
  pos: [number, number, number];
  color: [number, number, number];
  energy: number;
}

export interface SceneInfo {
  width: number;
  height: number;
  camera: { focal35mm: number; height: number; focusDistance: number };
  original: string;
  geometry: { file: string; width: number; height: number };
  halos: { file: string; width: number; height: number; tiles: number };
  lights: LightInfo[];
  testK: number[];
}

export interface SceneAssets {
  info: SceneInfo;
  original: THREE.Texture;
  layers: THREE.DataTexture[];
  halos: THREE.DataTexture;
  geometry: THREE.DataTexture;
  /** CPU copy of depth (metres), for picking positions with the mouse. */
  depth: { data: Float32Array; width: number; height: number };
}

async function fetchHalf(url: string): Promise<Uint16Array> {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`${url}: ${res.status}`);
  let buf = await res.arrayBuffer();
  const head = new Uint8Array(buf, 0, 2);
  if (head[0] === 0x1f && head[1] === 0x8b) {
    const stream = new Blob([buf]).stream().pipeThrough(new DecompressionStream('gzip'));
    buf = await new Response(stream).arrayBuffer();
  }
  return new Uint16Array(buf);
}

function halfTexture(data: Uint16Array, width: number, height: number): THREE.DataTexture {
  const tex = new THREE.DataTexture(data, width, height, THREE.RGBAFormat, THREE.HalfFloatType);
  tex.colorSpace = THREE.NoColorSpace;
  tex.minFilter = THREE.LinearFilter;
  tex.magFilter = THREE.LinearFilter;
  tex.wrapS = tex.wrapT = THREE.ClampToEdgeWrapping;
  tex.generateMipmaps = false;
  tex.flipY = false; // row 0 = top of the image, for every texture of the scene
  tex.needsUpdate = true;
  return tex;
}

function halfToFloat(h: number): number {
  const s = h & 0x8000 ? -1 : 1;
  const e = (h >> 10) & 0x1f;
  const f = h & 0x3ff;
  if (e === 0) return s * 2 ** -14 * (f / 1024);
  if (e === 31) return f ? NaN : s * Infinity;
  return s * 2 ** (e - 15) * (1 + f / 1024);
}

export async function loadScene(base = 'scene/'): Promise<SceneAssets> {
  const info: SceneInfo = await (await fetch(`${base}scene.json`)).json();

  const original = await new THREE.TextureLoader().loadAsync(`${base}${info.original}`);
  // Hardware sRGB decode: with every light at k = 1 the output must match the file bit for bit.
  original.colorSpace = THREE.SRGBColorSpace;
  original.flipY = false;
  original.generateMipmaps = false;
  original.minFilter = THREE.LinearFilter;
  original.magFilter = THREE.LinearFilter;
  original.needsUpdate = true;

  const layers = await Promise.all(
    info.lights.map(async (l) => halfTexture(await fetchHalf(`${base}${l.layer}`), info.width, info.height)),
  );
  const h = info.halos;
  const halos = halfTexture(await fetchHalf(`${base}${h.file}`), h.width, h.height);
  const g = info.geometry;
  const geomData = await fetchHalf(`${base}${g.file}`);
  const geometry = halfTexture(geomData, g.width, g.height);
  geometry.minFilter = geometry.magFilter = THREE.NearestFilter; // never blend depths across edges

  const depth = new Float32Array(g.width * g.height);
  for (let i = 0; i < depth.length; i++) depth[i] = halfToFloat(geomData[i * 4 + 3]);

  return { info, original, layers, halos, geometry, depth: { data: depth, width: g.width, height: g.height } };
}
