// Crea un unico file HTML apribile con un doppio clic. Uso: node pacchetto.mjs <node_modules> <uscita.html> [scena iniziale]
import { createRequire } from 'node:module'; import fs from 'node:fs'; import path from 'node:path';
const [, , nm, out, scena] = process.argv, { build } = createRequire(path.resolve(nm) + '/')('esbuild'), qui = import.meta.dirname;
const r = await build({ entryPoints: [qui + '/app.js'], bundle: true, minify: true, format: 'iife', write: false, target: 'es2022', nodePaths: [path.resolve(nm)], legalComments: 'inline', logLevel: 'error' });
const js = r.outputFiles[0].text.replace(/<\/script/gi, '<\\/script').replace(/<!--/g, '<\\!--');
let h = fs.readFileSync(qui + '/index.html', 'utf8').replace(/<script type="importmap">.*?<\/script>\n?/s, ''); const tag = '<script type="module" src="./app.js"></script>'; if (!h.includes(tag)) throw Error('tag mancante');
const mini = Object.fromEntries(fs.readdirSync(qui + '/modelli').filter(f => f.endsWith('.webp')).map(f => [f.slice(0, -5), 'data:image/webp;base64,' + fs.readFileSync(`${qui}/modelli/${f}`, 'base64')]));
fs.writeFileSync(out, h.replace(tag, () => (scena ? `<script>window.SCENA=${JSON.stringify(scena)}</script>` : '') + '<script>window.MINI=' + JSON.stringify(mini) + '</script><script>' + js + '</script>')); console.log(out, (fs.statSync(out).size / 1e6).toFixed(2), 'MB');
