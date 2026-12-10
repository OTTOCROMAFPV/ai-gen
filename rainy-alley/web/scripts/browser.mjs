// Shared by verify.mjs and record.mjs: a Vite dev server plus a headless Chromium page.
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import { createServer } from 'vite';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

async function loadPlaywright() {
  try {
    return await import('playwright');
  } catch {
    // fall back to a globally installed copy (NODE_PATH)
    return createRequire(import.meta.url)('playwright');
  }
}

export async function openApp(query, viewport = { width: 1920, height: 1080 }) {
  const server = await createServer({ root, logLevel: 'error', server: { port: 0, host: '127.0.0.1' } });
  await server.listen();
  const url = server.resolvedUrls.local[0];
  const { chromium } = await loadPlaywright();
  const browser = await chromium.launch({
    args: ['--enable-unsafe-webgpu', '--enable-features=Vulkan', '--ignore-gpu-blocklist'],
  });
  const page = await browser.newPage({ viewport, deviceScaleFactor: 1 });
  page.on('console', (m) => {
    if (m.type() === 'error' || m.type() === 'warning') console.log(`[page ${m.type()}] ${m.text()}`);
  });
  page.on('pageerror', (e) => console.log(`[page error] ${e.message}`));
  await page.goto(`${url}?${query}`);
  await page.waitForFunction(() => document.body.dataset.ready, null, { timeout: 180_000 });
  if ((await page.evaluate(() => document.body.dataset.ready)) === 'error') {
    throw new Error(await page.evaluate(() => document.getElementById('status').textContent));
  }
  const backend = await page.evaluate(() => window.__app.backend);
  const close = async () => {
    await browser.close();
    await server.close();
  };
  return { page, backend, close, root };
}
