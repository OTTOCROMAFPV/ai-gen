// Render the demo video frame by frame with a fixed time step (30 fps, 1080p).
// The control panel is the real UI and receives real pointer events; only the cursor's
// path is scripted (TIMELINE below). Frames are piped straight into ffmpeg.
//
//   node scripts/record.mjs [--out demo.mp4] [--seconds 17] [--webgpu]
import { spawn } from 'node:child_process';
import path from 'node:path';
import { openApp } from './browser.mjs';

const argv = process.argv.slice(2);
const opt = (name, def) => {
  const i = argv.indexOf(`--${name}`);
  return i >= 0 ? argv[i + 1] : def;
};
const FPS = 30;
const SECONDS = +opt('seconds', 17);
const OUT = opt('out', 'demo.mp4');
const webgpu = argv.includes('--webgpu');

// ------------------------------------------------------------------ the script
// target: { sel, at?: [fx, fy] } | { slider: sel, value } | { photo: [u, v] }
const lamp = (id, part) => (part === 'toggle' ? { sel: `[data-light="${id}"] .toggle` } : { sel: `[data-light="${id}"] input` });
const TIMELINE = [
  { t: 0.6, move: lamp('wall_lamp', 'toggle'), dur: 0.8 },
  { t: 1.6, click: true },
  { t: 2.3, move: lamp('sodium', 'toggle'), dur: 0.5 },
  { t: 2.9, click: true },
  { t: 3.8, click: true }, // back on: red strike, orange after ~3 s
  { t: 4.5, move: lamp('tube', 'toggle'), dur: 0.5 },
  { t: 5.1, click: true },
  { t: 5.8, click: true }, // fluorescent flicker on start
  { t: 6.6, move: { slider: '[data-light="led"] input', value: 1 }, dur: 0.5 },
  { t: 7.2, drag: { slider: '[data-light="led"] input', value: 0.15 }, dur: 0.8 },
  { t: 8.2, drag: { slider: '[data-light="led"] input', value: 1.9 }, dur: 0.9 },
  { t: 9.3, move: { slider: '#rain', value: 0 }, dur: 0.5 },
  { t: 9.9, drag: { slider: '#rain', value: 0.85 }, dur: 0.8 },
  { t: 10.8, move: { slider: '#fog', value: 0 }, dur: 0.3 },
  { t: 11.2, drag: { slider: '#fog', value: 0.045 }, dur: 0.6 },
  { t: 12.0, move: { sel: '#add-sphere' }, dur: 0.4 },
  { t: 12.5, click: true },
  { t: 12.7, move: { photo: [0.36, 0.62] }, dur: 0.6 },
  { t: 13.4, drag: { photo: [0.5, 0.55] }, dur: 1.1 },
  { t: 14.8, move: { sel: '[data-mode="photo"]' }, dur: 0.5 },
  { t: 15.4, click: true },
  { t: 15.9, move: { sel: '[data-mode="cctv"]' }, dur: 0.3 },
  { t: 16.3, click: true },
];

const ease = (x) => (x < 0.5 ? 4 * x * x * x : 1 - (-2 * x + 2) ** 3 / 2);

async function resolve(page, target) {
  if (target.photo) {
    const b = await page.locator('#view').boundingBox();
    return [b.x + target.photo[0] * b.width, b.y + target.photo[1] * b.height];
  }
  if (target.slider) {
    const loc = page.locator(target.slider);
    const b = await loc.boundingBox();
    const [min, max] = await loc.evaluate((e) => [+e.min, +e.max]);
    const thumb = 14;
    return [b.x + thumb / 2 + ((target.value - min) / (max - min)) * (b.width - thumb), b.y + b.height / 2];
  }
  const b = await page.locator(target.sel).first().boundingBox();
  const [fx, fy] = target.at ?? [0.5, 0.5];
  return [b.x + fx * b.width, b.y + fy * b.height];
}

const { page, backend, close } = await openApp(`record${webgpu ? '' : '&webgl'}`);
console.log(`backend ${backend}, ${SECONDS}s @ ${FPS}fps -> ${OUT}`);

const ffmpeg = spawn('ffmpeg', [
  '-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', `${FPS}`, '-i', '-',
  '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', path.resolve(OUT),
], { stdio: ['pipe', 'inherit', 'inherit'] });
const ffmpegDone = new Promise((res, rej) => ffmpeg.on('close', (c) => (c === 0 ? res() : rej(new Error(`ffmpeg ${c}`)))));

let cursor = [1700, 980];
await page.mouse.move(...cursor);
let seg = null; // active move/drag: { from, to, t0, t1, drag }
let pendingUp = null;
const queue = [...TIMELINE];
const frames = Math.round(SECONDS * FPS);
const started = Date.now();

for (let f = 0; f < frames; f++) {
  const t = f / FPS;
  while (queue.length && queue[0].t <= t + 1e-9) {
    const a = queue.shift();
    if (a.click) {
      await page.mouse.down();
      pendingUp = t + 0.08;
    } else {
      const to = await resolve(page, a.move ?? a.drag);
      seg = { from: cursor, to, t0: a.t, t1: a.t + a.dur, drag: !!a.drag };
      if (seg.drag) await page.mouse.down();
    }
  }
  if (pendingUp !== null && t >= pendingUp) {
    await page.mouse.up();
    pendingUp = null;
  }
  if (seg) {
    const x = Math.min(1, (t - seg.t0) / (seg.t1 - seg.t0));
    const e = ease(x);
    cursor = [seg.from[0] + (seg.to[0] - seg.from[0]) * e, seg.from[1] + (seg.to[1] - seg.from[1]) * e];
    await page.mouse.move(cursor[0], cursor[1]);
    if (x >= 1) {
      if (seg.drag) await page.mouse.up();
      seg = null;
    }
  }
  await page.evaluate((dt) => window.__app.step(dt), 1 / FPS);
  const png = await page.screenshot({ type: 'png' });
  if (!ffmpeg.stdin.write(png)) await new Promise((r) => ffmpeg.stdin.once('drain', r));
  if (f % FPS === 0) {
    const el = (Date.now() - started) / 1000;
    console.log(`frame ${f}/${frames}  ${(el / (f + 1)).toFixed(2)} s/frame`);
  }
}
ffmpeg.stdin.end();
await ffmpegDone;
await close();
console.log(`done: ${OUT}`);
