// Render the viewer at the photo's own resolution and save the canvas for three cases:
//   k = 1 for every light  -> must equal original.png (0/255)
//   k = 0 for every light  -> must match the offline ref_all_off.png (within 1/255)
//   the mixed k of scene.json testK -> must match ref_mixed.png (within 1/255)
// preprocess/compare_web.py then does the pixel comparison.
import fs from 'node:fs/promises';
import path from 'node:path';
import { openApp } from './browser.mjs';

// Headless Chromium runs WebGPU on SwiftShader and leaves WebGPU canvases out of
// screenshots, so default to the WebGL2 backend; pass --webgpu on a machine with a GPU.
const extra = process.argv.includes('--webgpu') ? '' : '&webgl';
const { page, backend, close, root } = await openApp(`native&noui&record${extra}`, { width: 2800, height: 1600 });
const out = path.join(root, 'verify-out');
await fs.mkdir(out, { recursive: true });
const info = await page.evaluate(() => window.__app.info);
const n = info.lights.length;
const cases = {
  web_all_on: Array(n).fill(1),
  web_all_off: Array(n).fill(0),
  web_mixed: info.testK,
};
for (const [name, ks] of Object.entries(cases)) {
  await page.evaluate((k) => window.__app.setAllK(k), ks);
  await page.locator('#view').screenshot({ path: path.join(out, `${name}.png`) });
}
await fs.writeFile(path.join(out, 'backend.txt'), backend);
console.log(`rendered with ${backend} -> ${out}`);
await close();
