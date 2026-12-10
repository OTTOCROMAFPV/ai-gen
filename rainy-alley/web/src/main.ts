import * as THREE from 'three/webgpu';
import { loadScene } from './assets';
import { PhotoCamera } from './camera';
import { buildComposite, MAX_SPHERES } from './composite';
import { LampState } from './lights';
import { CameraFx, type CameraMode } from './post';
import { Panel, type SphereUI } from './ui';

const params = new URLSearchParams(location.search);
const RECORD = params.has('record'); // fixed time step, driven by scripts/record.mjs
const NATIVE = params.has('native'); // canvas = photo resolution (bit-exact checks)
const NO_UI = params.has('noui');

interface Sphere extends SphereUI {
  pos: THREE.Vector3;
}

function kelvinToRGB(T: number): THREE.Vector3 {
  const planck = (l: number) => 1 / ((l * 1e-9) ** 5 * (Math.exp(0.014388 / (l * 1e-9 * T)) - 1));
  const v = new THREE.Vector3(planck(610), planck(550), planck(465));
  return v.divideScalar(Math.max(v.x, v.y, v.z));
}

async function main() {
  const status = document.getElementById('status')!;
  const canvas = document.getElementById('view') as HTMLCanvasElement;
  const assets = await loadScene();
  if (NATIVE) {
    // one texel per pixel: fetch texels exactly. Near white the inverse Reinhard curve has a
    // slope of ~1000, so even the 1e-6 of a neighbour that bilinear filtering lets in shows.
    for (const t of [assets.original, ...assets.layers]) {
      t.minFilter = t.magFilter = THREE.NearestFilter;
      t.needsUpdate = true;
    }
  }
  const info = assets.info;
  const cam = new PhotoCamera(assets);

  const width = NATIVE ? info.width : 1920;
  const height = NATIVE ? info.height : 1080;
  if (NATIVE) document.body.classList.add('native');

  const renderer = new THREE.WebGPURenderer({ canvas, antialias: false, forceWebGL: params.has('webgl') });
  renderer.setPixelRatio(1);
  renderer.setSize(width, height, NATIVE);
  renderer.toneMapping = THREE.NoToneMapping;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  await renderer.init();
  const backend = (renderer.backend as { isWebGPUBackend?: boolean }).isWebGPUBackend ? 'WebGPU' : 'WebGL2';

  const { material, uniforms: u } = buildComposite(assets, cam);
  const scene = new THREE.Scene();
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), material);
  quad.frustumCulled = false;
  scene.add(quad);
  const ortho = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  const post = new THREE.PostProcessing(renderer);
  const fx = new CameraFx(post, scene, ortho, { width, height });

  // ---------------------------------------------------------------- state
  const lamps = info.lights.map((l, i) => new LampState(l, 1000 + i * 7919));
  const spheres: Sphere[] = [];
  let selected = -1;
  let armed = false;
  let time = 0;
  let frame = 0;

  const pushUniforms = () => {
    lamps.forEach((lamp, i) => {
      const k = lamp.k;
      const [tr, tg, tb] = lamp.tint;
      const dimK = Math.min(k, 1);
      u.dimCoef[i].value.set(dimK * tr - 1, dimK * tg - 1, dimK * tb - 1);
      const boost = Math.max(k - 1, 0);
      u.boostCoef[i].value.set(boost * tr, boost * tg, boost * tb);
      const c = lamp.info.color;
      const power = 1 + 300 * lamp.info.energy; // radiant scale for rain, from the layer's energy
      u.emission[i].value.set(k * tr * c[0] * power, k * tg * c[1] * power, k * tb * c[2] * power);
    });
    u.sphere.forEach((su, i) => {
      const s = spheres[i];
      su.intensity.value = s ? s.intensity : 0;
      if (s) {
        su.pos.value.copy(s.pos);
        su.color.value.copy(kelvinToRGB(s.kelvin));
      }
    });
    u.time.value = time;
    fx.frameSeed.value = frame % 997;
  };

  const step = (dt: number) => {
    time += dt;
    frame++;
    for (const lamp of lamps) lamp.update(dt);
    pushUniforms();
    post.render();
    const clock = document.getElementById('cctv-clock');
    if (clock) {
      const s = 23 * 3600 + 47 * 60 + 12 + time;
      clock.textContent = `2026-12-10 ${[s / 3600, (s / 60) % 60, s % 60].map((x) => String(Math.floor(x) % 60).padStart(2, '0')).join(':')}`;
    }
  };

  // ---------------------------------------------------------------- UI
  let panel: Panel | undefined;
  const refreshSpheres = () => panel?.renderSpheres(spheres, selected);
  if (!NO_UI) {
    panel = new Panel(document.getElementById('panel')!, lamps, {
      onMode: (m: CameraMode) => {
        fx.setMode(m);
        document.getElementById('cctv-osd')!.hidden = m !== 'cctv';
      },
      onEnv: (key, v) => {
        if (key === 'rain') u.rain.value = v;
        if (key === 'fog') u.fog.value = v;
        if (key === 'halo') u.haloGain.value = v;
      },
      onArmSphere: () => {
        armed = !armed && spheres.length < MAX_SPHERES;
        panel!.setArmed(armed);
      },
      onSelectSphere: (i) => {
        selected = i;
        refreshSpheres();
      },
      onSphere: (i, s) => Object.assign(spheres[i], s),
      onRemoveSphere: (i) => {
        spheres.splice(i, 1);
        selected = Math.min(selected, spheres.length - 1);
        refreshSpheres();
      },
    });
  }

  // ---------------------------------------------------------------- picking on the photo
  const eventUV = (e: PointerEvent) => {
    const r = canvas.getBoundingClientRect();
    return new THREE.Vector2((e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height);
  };
  const placeAt = (uv: THREE.Vector2): THREE.Vector3 => {
    const surface = cam.depthAt(uv.x, uv.y);
    const p = cam.unproject(uv.x, uv.y, Math.max(0.6, surface * 0.92)); // float just in front of the surface
    p.y = Math.max(p.y, 0.15);
    return p;
  };
  let dragging = -1;
  canvas.addEventListener('pointerdown', (e) => {
    const uv = eventUV(e);
    if (armed) {
      spheres.push({ pos: placeAt(uv), kelvin: 3200, intensity: 3 });
      selected = spheres.length - 1;
      armed = false;
      panel?.setArmed(false);
      refreshSpheres();
      dragging = selected;
      canvas.setPointerCapture(e.pointerId);
      return;
    }
    const r = canvas.getBoundingClientRect();
    let best = -1;
    let bestD = 28; // css px
    spheres.forEach((s, i) => {
      const p = cam.project(s.pos);
      const d = Math.hypot((p.x - uv.x) * r.width, (p.y - uv.y) * r.height);
      if (d < bestD) [best, bestD] = [i, d];
    });
    if (best >= 0) {
      dragging = selected = best;
      refreshSpheres();
      canvas.setPointerCapture(e.pointerId);
    }
  });
  canvas.addEventListener('pointermove', (e) => {
    if (dragging >= 0) spheres[dragging].pos.copy(placeAt(eventUV(e)));
  });
  canvas.addEventListener('pointerup', () => (dragging = -1));

  // ---------------------------------------------------------------- automation hooks
  const app = {
    backend,
    info,
    step: async (dt: number) => {
      step(dt);
      await new Promise(requestAnimationFrame);
    },
    /** Set every lamp to brightness k at once (no transitions): for the exactness checks. */
    setAllK: async (ks: number[]) => {
      lamps.forEach((l, i) => {
        l.target = ks[i];
        l.k = ks[i];
        l.tint = [1, 1, 1];
      });
      pushUniforms();
      post.render();
      await new Promise(requestAnimationFrame);
      await new Promise(requestAnimationFrame);
    },
  };
  (window as unknown as { __app: typeof app }).__app = app;

  if (RECORD) {
    document.getElementById('cursor')!.hidden = NO_UI;
    const cursor = document.getElementById('cursor')!;
    window.addEventListener('pointermove', (e) => (cursor.style.translate = `${e.clientX}px ${e.clientY}px`), true);
    window.addEventListener('pointerdown', () => cursor.classList.add('down'), true);
    window.addEventListener('pointerup', () => cursor.classList.remove('down'), true);
    pushUniforms();
    post.render();
  } else {
    let last = performance.now();
    const loop = (now: number) => {
      step(Math.min(0.1, (now - last) / 1000));
      last = now;
      requestAnimationFrame(loop);
    };
    requestAnimationFrame(loop);
  }
  status.textContent = `${info.width}×${info.height} · ${info.lights.length} luci · ${backend}`;
  document.body.dataset.ready = '1';
}

main().catch((err) => {
  console.error(err);
  document.getElementById('status')!.textContent = `Errore: ${err.message ?? err}`;
  document.body.dataset.ready = 'error';
});
