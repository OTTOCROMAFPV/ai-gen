// Immagini di riferimento: gli originali stanno nel browser (IndexedDB), la scena ne tiene solo i codici. Più uno zip senza compressione.
import { locale } from './memoria.js';
const OK = ['image/png', 'image/jpeg', 'image/webp'], MAX = 4096, vive = new Map(), url = new Map();
let db = null;
const apri = () => db ||= new Promise(r => { try { const q = indexedDB.open('set-virtuale-immagini', 1); q.onupgradeneeded = () => q.result.createObjectStore('img'); q.onsuccess = () => r(q.result); q.onerror = () => r(null); } catch { r(null); } });
const fai = async (modo, f) => { const d = await apri(); if (!d) return null; return new Promise((si, no) => { const t = d.transaction('img', modo), q = f(t.objectStore('img')); t.oncomplete = () => si(q?.result ?? null); t.onerror = t.onabort = () => no(t.error); }); };

/** Controlla che sia davvero un'immagine, la porta in un formato accettato e la conserva. Restituisce il codice. */
export async function metti(file) {
  const b = await createImageBitmap(file), k = Math.min(1, MAX / Math.max(b.width, b.height)); let dati = file;
  if (k < 1 || !OK.includes(file.type)) { const c = document.createElement('canvas'); c.width = Math.round(b.width * k); c.height = Math.round(b.height * k); const x = c.getContext('2d'); x.fillStyle = '#fff'; x.fillRect(0, 0, c.width, c.height); x.drawImage(b, 0, 0, c.width, c.height); dati = await new Promise((si, no) => c.toBlob(v => v ? si(v) : no(new Error('immagine')), 'image/jpeg', .94)); }
  b.close(); dati = new Blob([await dati.arrayBuffer()], { type: dati.type });
  const id = 'i_' + [...crypto.getRandomValues(new Uint8Array(8))].map(v => v.toString(16).padStart(2, '0')).join(''); vive.set(id, dati); await fai('readwrite', s => s.put({ dati, quando: Date.now() }, id)); return id;
}
export async function prendi(id) { if (!vive.has(id)) { const o = await fai('readonly', s => s.get(id)).catch(() => null); if (o?.dati) vive.set(id, o.dati); } return vive.get(id) || null; }
export async function mostra(radice) { for (const e of radice.querySelectorAll('img[data-img]:not([src])')) { const id = e.dataset.img, b = await prendi(id); if (b) { if (!url.has(id)) url.set(id, URL.createObjectURL(b)); e.src = url.get(id); } else { e.closest('.mi')?.classList.add('persa'); e.alt = 'Immagine non trovata in questo browser'; } } }
/** Toglie le immagini che nessuna scena salvata usa più, se hanno più di un giorno. */
export async function spazza() { try { let t = ''; for (let i = 0; i < locale.length; i++) { const k = locale.key(i); if (k.startsWith('set-virtuale')) t += locale.getItem(k); } if (!t) return; const K = await fai('readonly', s => s.getAllKeys()) || []; for (const id of K) if (!t.includes(id)) { const o = await fai('readonly', s => s.get(id)); if (Date.now() - o.quando > 864e5) await fai('readwrite', s => s.delete(id)); } } catch (e) { console.warn(e); } }

export const inTesto = b => new Promise((si, no) => { const r = new FileReader(); r.onload = () => si(r.result); r.onerror = no; r.readAsDataURL(b); });
export function daTesto(t) { const m = /^data:(image\/(?:png|jpeg|webp));base64,([A-Za-z0-9+/=]+)$/.exec(t); if (!m) throw new Error('immagine'); return new Blob([Uint8Array.from(atob(m[2]), c => c.charCodeAt(0))], { type: m[1] }); }

const TAB = Uint32Array.from({ length: 256 }, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xEDB88320 ^ (n >>> 1) : n >>> 1; return n; });
const crc = u => { let c = -1; for (let i = 0; i < u.length; i++) c = TAB[(c ^ u[i]) & 255] ^ (c >>> 8); return ~c >>> 0; };
/** voci: [[nome, Blob]] */
export async function zip(voci) {
  const d = new Date(), ora = d.getHours() << 11 | d.getMinutes() << 5 | d.getSeconds() >> 1, giorno = d.getFullYear() - 1980 << 9 | d.getMonth() + 1 << 5 | d.getDate(), pezzi = [], indice = []; let pos = 0;
  for (const [nome, b] of voci) {
    const u = new Uint8Array(await b.arrayBuffer()), n = new TextEncoder().encode(nome), t = new DataView(new ArrayBuffer(26)); // parte comune alle due testate
    [[0, 20], [2, 0x800], [4, 0], [6, ora], [8, giorno]].forEach(([p, v]) => t.setUint16(p, v, true)); t.setUint32(10, crc(u), true); t.setUint32(14, u.length, true); t.setUint32(18, u.length, true); t.setUint16(22, n.length, true);
    const c = new DataView(new ArrayBuffer(46)); c.setUint32(0, 0x02014b50, true); c.setUint16(4, 20, true); new Uint8Array(c.buffer).set(new Uint8Array(t.buffer), 6); c.setUint32(42, pos, true);
    pezzi.push(Uint8Array.of(0x50, 0x4b, 3, 4), t.buffer, n, u); indice.push(c.buffer, n); pos += 30 + n.length + u.length;
  }
  const lungo = indice.reduce((a, x) => a + x.byteLength, 0), f = new DataView(new ArrayBuffer(22)); f.setUint32(0, 0x06054b50, true); f.setUint16(8, voci.length, true); f.setUint16(10, voci.length, true); f.setUint32(12, lungo, true); f.setUint32(16, pos, true);
  return new Blob([...pezzi, ...indice, f.buffer], { type: 'application/zip' });
}
