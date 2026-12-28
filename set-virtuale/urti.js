// Collisioni: ogni persona e ogni oggetto ha un ingombro solido. La scena si calcola una volta per intero, a passi fissi:
// la posizione dipende solo dal tempo, quindi play, timeline ed export danno sempre lo stesso risultato.
const R = Math.PI / 180, DT = 1 / 60, RP = .22, STRETTI = .3, cl = (v, a, b) => v < a ? a : v > b ? b : v;
const VEICOLI = { auto: 1400, furgone: 2600, moto: 250, astronave: 9000 }, MASSA = { ...VEICOLI, tavolo: 30, sedia: 6, letto: 70, divano: 60, bottiglia: .5 };
const SEDUTE = ['sedia', 'letto', 'divano'], SEDUTI = ['seduto', 'sdraiato', 'letto', 'guida'];
const uno = (v, d) => v === 1 || !v ? d : v;
/** Ingombri di un oggetto: scatole [centro x, centro z, mezza larghezza, mezza profondità, base, altezza] nel suo riferimento. */
export function ingombro(o) {
  const b = (w, d, h, x = 0, z = 0, y = 0) => [x, z, w / 2, d / 2, y, h], w = o.w || 1, h = o.h || 1, d = o.d || 1;
  switch (o.tipo) {
    case 'esplosione': return [];
    case 'tavolo': return [b(1.4, .8, .77)]; case 'sedia': return [b(.46, .46, 1)]; case 'letto': return [b(1.6, 2.1, 1)]; case 'divano': return [b(2.08, .92, .85)]; case 'porta': return [b(1.02, .12, 2.1)];
    case 'auto': return [b(1.8, 4.34, 1.4)]; case 'furgone': return [b(2.04, 5, 2.4)]; case 'moto': return [b(.55, 2.2, 1.3)]; case 'albero': return [b(.4, .4, 3.2)]; case 'lampione': return [b(.18, .18, 4.4)];
    case 'statua': { const q = uno(h, 6); return [b(q * .44, q * .44, q)]; } case 'bottiglia': return [b(.08, .08, .32)];
    case 'schermo': return [b(4, .16, 2.6)];
    case 'varco': return [b(2, .2, 2.7, -1.5), b(2, .2, 2.7, 1.5)];
    case 'astronave': { const q = uno(h, 2.4); return [b(q * .8, q * 3.4, q), b(q * 2.6, q * .9, q * .6, 0, -q * .5)]; }
    case 'palazzo': return [b(uno(w, 10), uno(d, 10), uno(h, 20))]; case 'roccia': return [b(w * 1.05, d * .95, h * .8)]; case 'muro': return [b(uno(w, 2.4), Math.min(d, .4), h)];
    default: return [b(w, d, h)];
  }
}
const massa = o => MASSA[o.tipo] || (o.tipo === 'cassa' ? cl(250 * o.w * o.h * o.d, 4, 4000) : o.keys?.length > 1 ? cl(600 * (o.w || 1) * (o.h || 1) * (o.d || 1), 5, 20000) : o.tipo === 'roccia' && o.w * o.h * o.d < .3 ? 2000 * o.w * o.h * o.d : 0); // 0 = non si sposta
const scatole = (F, x, z, a) => { const c = Math.cos(a), s = Math.sin(a); return F.map(f => ({ x: x + f[0] * c + f[1] * s, z: z - f[0] * s + f[1] * c, a, c, s, w: f[2], d: f[3], y: f[4], h: f[5] })); };
/** Scatola contro scatola: [nx, nz, profondità, punto x, punto z]; la normale va da A verso B. */
function scatolaScatola(A, B) {
  const dx = B.x - A.x, dz = B.z - A.z; if (Math.hypot(dx, dz) > Math.hypot(A.w, A.d) + Math.hypot(B.w, B.d)) return null; let m = 1e9, n = null;
  for (const [x, z] of [[A.c, -A.s], [A.s, A.c], [B.c, -B.s], [B.s, B.c]]) {
    const ra = A.w * Math.abs(A.c * x - A.s * z) + A.d * Math.abs(A.s * x + A.c * z), rb = B.w * Math.abs(B.c * x - B.s * z) + B.d * Math.abs(B.s * x + B.c * z), p = dx * x + dz * z, o = ra + rb - Math.abs(p); if (o <= 0) return null; if (o < m - 1e-6) { m = o; n = p < 0 ? [-x, -z] : [x, z]; }
  }
  const P = []; for (const [Q, T] of [[A, B], [B, A]]) for (const i of [-1, 1]) for (const j of [-1, 1]) { const x = Q.x + i * Q.w * Q.c + j * Q.d * Q.s, z = Q.z - i * Q.w * Q.s + j * Q.d * Q.c, u = x - T.x, v = z - T.z; if (Math.abs(u * T.c - v * T.s) <= T.w + .03 && Math.abs(u * T.s + v * T.c) <= T.d + .03) P.push([x, z]); }
  const c = P.length ? [P.reduce((a, p) => a + p[0], 0) / P.length, P.reduce((a, p) => a + p[1], 0) / P.length] : [(A.x + B.x) / 2, (A.z + B.z) / 2]; return [...n, m, ...c];
}
/** Cerchio (persona) contro scatola: [nx, nz, profondità]; la normale va verso la persona. */
function cerchioScatola(x, z, r, B) {
  const u = x - B.x, v = z - B.z, a = u * B.c - v * B.s, b = u * B.s + v * B.c, p = cl(a, -B.w, B.w), q = cl(b, -B.d, B.d), g = (i, j) => [i * B.c + j * B.s, -i * B.s + j * B.c]; let i = a - p, j = b - q; const l = Math.hypot(i, j);
  if (l >= r) return null; if (l > 1e-6) return [...g(i / l, j / l), r - l]; const ex = B.w - Math.abs(a), ez = B.d - Math.abs(b); return ex < ez ? [...g(a < 0 ? -1 : 1, 0), ex + r] : [...g(0, b < 0 ? -1 : 1), ez + r];
}
const incrocia = (y1, h1, y2, h2) => y1 < y2 + h2 - .04 && y2 < y1 + h1 - .04;
// coppie che stanno insieme per natura
const libere = (a, b) => a.set && b.set || a.tipo === 'volume' && b.tipo === 'volume' && !(a.keys?.length > 1) && !(b.keys?.length > 1) || a.tipo === 'tavolo' && b.tipo === 'sedia' || a.tipo === 'sedia' && b.tipo === 'tavolo';
const siede = (s, o) => o.tipo === 'bottiglia' || (o.y || 0) + (o.h || 1) <= .3 && o.tipo === 'volume' || // gradini, tappeti
  o.tipo === 'volume' && o.h < .15 && ((o.y || 0) > .5 || o.keys?.some(k => k.y > .5)) || // coperchi e ripiani sollevati
  SEDUTI.includes(s.posa) && (SEDUTE.includes(o.tipo) || VEICOLI[o.tipo]) || SEDUTE.includes(o.tipo) && s.gesti?.some(g => SEDUTI.includes(g.posa));

// ---------- la simulazione. «via(s, t)» è il percorso scritto nella scena, senza urti: [x, y da terra, z]
export function simula(S, via, alto, lim) {
  const N = Math.ceil((S.dur + .12) / DT) + 1, muove = o => o.keys?.length > 1, O = [], P = [], eventi = [], sv = new Set(), k2 = (a, b) => a.id < b.id ? a.id + '|' + b.id : b.id + '|' + a.id;
  for (const o of S.ogg) { const F = ingombro(o); if (!F.length) continue; const s = { id: o.id, keys: muove(o) ? o.keys : [{ t: 0, x: o.x, z: o.z }], azione: muove(o) ? 'sposta' : 'fermo', y: o.y || 0 }, m = massa(o); O.push({ id: o.id, o, s, F, m, I: m * F.reduce((a, f) => Math.max(a, (f[2] + Math.abs(f[0])) ** 2 + f[3] ** 2), 0) / 3, r: F.reduce((a, f) => Math.max(a, Math.hypot(Math.abs(f[0]) + f[2], Math.abs(f[1]) + f[3])), 0), via: muove(o), lib: false, x: o.x, y: o.y || 0, z: o.z, a: (o.rot || 0) * R, vx: 0, vz: 0, vy: 0, w: 0 }); }
  for (const s of S.sogg) { const p = via(s, 0), va = s.azione !== 'fermo' && s.keys.length > 1; P.push({ id: s.id, o: s, s, va, h: Math.max(.3, alto(s)), x: p[0], y: p[1], z: p[2] }); }
  const mob = O.filter(o => o.via), passi = P.filter(p => p.va); if (!mob.length && !passi.length) return null;
  const angolo = (o, t) => { const K = o.o.keys; if (K.some(k => k.rot !== undefined)) { let j = 0; while (j < K.length - 2 && t >= K[j + 1].t) j++; const u = cl((t - K[j].t) / (K[j + 1].t - K[j].t), 0, 1), a = K[j].rot || 0, d = ((K[j + 1].rot || 0) - a + 540) % 360 - 180; return (a + d * u) * R; } const p = via(o.s, Math.max(0, t - .06)), q = via(o.s, Math.min(S.dur, t + .06)), x = q[0] - p[0], z = q[2] - p[2]; return Math.hypot(x, z) > .004 ? Math.atan2(x, z) : o.a; };
  const sc = o => o.sc && o.sx === o.x && o.sz === o.z && o.sa === o.a ? o.sc : (o.sx = o.x, o.sz = o.z, o.sa = o.a, o.sc = scatole(o.F, o.x, o.z, o.a));
  const urtoOO = (a, b) => { if (Math.hypot(a.x - b.x, a.z - b.z) > a.r + b.r) return null; let m = null; for (const A of sc(a)) for (const B of sc(b)) { if (!incrocia(a.y + A.y, A.h, b.y + B.y, B.h)) continue; const c = scatolaScatola(A, B); if (c && (!m || c[2] > m[2])) m = c; } return m; };
  const urtoPO = (p, x, z, o) => { if (Math.hypot(x - o.x, z - o.z) > o.r + RP) return null; let m = null; for (const B of sc(o)) { if (!incrocia(p.y, p.h, o.y + B.y, B.h)) continue; const c = cerchioScatola(x, z, RP, B); if (c && (!m || c[2] > m[2])) m = c; } return m; };
  for (const o of mob) { const p = via(o.s, 0); o.x = p[0]; o.y = p[1]; o.z = p[2]; o.a = angolo(o, 0); }
  // chi parte già insieme (in macchina, abbracciati, a cavallo) resta libero finché non si separa
  for (let i = 0; i < O.length; i++) for (let j = i + 1; j < O.length; j++) if (libere(O[i].o, O[j].o) || urtoOO(O[i], O[j])) sv.add(k2(O[i], O[j]));
  const sempre = new Set(), vicini = new Map(); // «vicini»: chi parte o arriva abbracciato può stare più stretto
  for (const p of P) {
    for (const o of O) { const f = via(p.s, S.dur), k = k2(p, o); if (siede(p.o, o.o)) sempre.add(k); if (urtoPO(p, p.x, p.z, o)) { sv.add(k); if (o.via) { let l = 0; for (let i = 0; i <= 8; i++) { const t = S.dur * i / 8, u = via(p.s, t), v = via(o.s, t); l = Math.max(l, Math.hypot(u[0] - v[0], u[2] - v[2])); } if (l < 2.6) p.bordo = o; } } else if (p.va && (SEDUTE.includes(o.o.tipo) || VEICOLI[o.o.tipo])) { const e = { ...o }; if (o.via) { const q = via(o.s, S.dur); e.x = q[0]; e.z = q[2]; } e.sc = null; if (urtoPO(p, f[0], f[2], e)) sempre.add(k); } }
    for (const q of P) if (q !== p && q.id > p.id) { const a = via(p.s, S.dur), b = via(q.s, S.dur), i = Math.hypot(p.x - q.x, p.z - q.z), f = Math.hypot(a[0] - b[0], a[2] - b[2]), k = k2(p, q); if (i < 2 * RP) sv.add(k); if (Math.min(i, f) < 2 * RP) vicini.set(k, cl(Math.min(i > .1 ? i : 9, f), STRETTI, 2 * RP)); }
  }
  // strada libera per tutti? allora non serve calcolare altro
  const tr = new Map(), segna = (b, i) => { let q = tr.get(b.id); if (!q) { const p = b.va || b.via ? via(b.s, Math.max(0, (i - 1) * DT)) : [b.x0 ?? b.x, b.y, b.z0 ?? b.z]; q = { da: i, X: new Float32Array(N), Y: new Float32Array(N), Z: new Float32Array(N), A: new Float32Array(N) }; if (i) { q.da = i - 1; q.X[i - 1] = p[0]; q.Y[i - 1] = p[1]; q.Z[i - 1] = p[2]; q.A[i - 1] = b.a0 ?? b.a ?? 0; } tr.set(b.id, q); } return q; }, nuovo = new Set();
  // un oggetto che la scena fa già volare via proprio in quel momento tiene la sua traiettoria
  const previsto = (o, t) => { if (!o.via || o.lib) return false; const K = o.o.keys, i = K.findIndex((k, j) => j && Math.hypot(k.x - K[j - 1].x, k.z - K[j - 1].z) > .05); return i > 0 && K[i - 1].t > .1 && Math.abs(t - K[i - 1].t) < .4; };
  const scontro = (a, b, n, t) => { // urto tra due oggetti
    const pa = !a.m, pb = !b.m, forteA = a.via && !a.lib && !pb && a.m > 5 * b.m, forteB = b.via && !b.lib && !pa && b.m > 5 * a.m, ia = pa || forteA ? 0 : 1 / a.m, ib = pb || forteB ? 0 : 1 / b.m; if (!ia && !ib) return;
    for (const [q, i] of [[a, ia], [b, ib]]) if (i && !q.lib) { q.lib = true; if (!q.via) { q.x0 = q.x; q.z0 = q.z; q.a0 = q.a; } }
    const [nx, nz, d, px, pz] = n, tot = ia + ib; a.x -= nx * d * ia / tot; a.z -= nz * d * ia / tot; b.x += nx * d * ib / tot; b.z += nz * d * ib / tot;
    const ra = [px - a.x, pz - a.z], rb = [px - b.x, pz - b.z], va = [a.vx + a.w * ra[1], a.vz - a.w * ra[0]], vb = [b.vx + b.w * rb[1], b.vz - b.w * rb[0]], vn = (vb[0] - va[0]) * nx + (vb[1] - va[1]) * nz; if (vn >= 0) return;
    const ca = ra[1] * nx - ra[0] * nz, cb = rb[1] * nx - rb[0] * nz, ja = ia ? 1 / a.I : 0, jb = ib ? 1 / b.I : 0, J = -(1 + (vn < -1 ? .18 : 0)) * vn / (ia + ib + ca * ca * ja + cb * cb * jb);
    a.vx -= J * nx * ia; a.vz -= J * nz * ia; a.w -= J * ca * ja; b.vx += J * nx * ib; b.vz += J * nz * ib; b.w += J * cb * jb; const k = k2(a, b); if (vn < -.8 && !nuovo.has(k)) { nuovo.add(k); eventi.push({ t, a: a.via ? a.id : b.id, b: a.via ? b.id : a.id, v: -vn, fisso: pa || pb }); }
  };
  for (let i = 0; i < N; i++) {
    const t = i * DT;
    for (const o of O) {
      if (o.lib) { o.x += o.vx * DT; o.z += o.vz * DT; o.a += o.w * DT; if (o.y > 0) { o.vy -= 9.8 * DT; o.y = Math.max(0, o.y + o.vy * DT); } else { const v = Math.hypot(o.vx, o.vz), f = 6 * DT; if (v <= f) o.vx = o.vz = 0; else { o.vx *= 1 - f / v; o.vz *= 1 - f / v; } const w = 5 * DT; o.w = Math.abs(o.w) <= w ? 0 : o.w - Math.sign(o.w) * w; } if (lim) { const x = cl(o.x, -lim[0], lim[0]), z = cl(o.z, -lim[1], lim[1]); if (x !== o.x) { o.x = x; o.vx *= -.1; } if (z !== o.z) { o.z = z; o.vz *= -.1; } } }
      else if (o.via && i) { const p = via(o.s, t), a = angolo(o, t); o.vx = (p[0] - o.x) / DT; o.vz = (p[2] - o.z) / DT; let w = a - o.a; w = Math.atan2(Math.sin(w), Math.cos(w)); o.w = w / DT; o.x = p[0]; o.y = p[1]; o.z = p[2]; o.a = a; }
    }
    for (let g = 0; g < 3; g++) { let n = 0; for (let j = 0; j < O.length; j++) for (let k = j + 1; k < O.length; k++) { const a = O[j], b = O[k]; if (!a.via && !a.lib && !b.via && !b.lib) continue; const id = k2(a, b); if (g && sv.has(id)) continue; const c = urtoOO(a, b); if (!c) { if (sv.has(id) && !libere(a.o, b.o)) sv.delete(id); continue; } if (sv.has(id)) continue; if (previsto(a, t) || previsto(b, t)) { sv.add(id); continue; } n++; scontro(a, b, c, t); } if (!n) break; }
    for (const o of O) if (o.lib) { const q = segna(o, i); q.X[i] = o.x; q.Y[i] = o.y; q.Z[i] = o.z; q.A[i] = o.a; }
    for (const o of O) if (o.via || o.lib) { const h = o.H ||= new Float32Array(N * 4).fill(NaN); h[i * 4] = o.x; h[i * 4 + 1] = o.y; h[i * 4 + 2] = o.z; h[i * 4 + 3] = o.a; }
    for (const p of P) persona(p, i, t);
  }
  const deciso = P.filter(p => !p.va || p.bordo); for (const p of P) if (p.va && !p.bordo) { cammina(p); deciso.push(p); }
  function persona(p, i, t) { // chi è a bordo segue il mezzo; chi sta fermo viene spinto da ciò che gli arriva addosso
    if (p.va && !p.bordo) return; const g = p.va || !i ? via(p.s, t) : null, salva = () => { const q = segna(p, i); q.X[i] = p.x; q.Y[i] = p.y; q.Z[i] = p.z; };
    if (p.bordo) { const o = p.bordo; if (!o.lib) { if (g) [p.x, p.y, p.z] = g; if (tr.has(p.id)) salva(); return; } if (!p.sal) { const q = via(o.s, t), u = via(p.s, t), c = Math.cos(o.a), s = Math.sin(o.a), x = u[0] - q[0], z = u[2] - q[2]; p.sal = [x * c - z * s, x * s + z * c, u[1] - q[1]]; } const c = Math.cos(o.a), s = Math.sin(o.a); p.x = o.x + p.sal[0] * c + p.sal[1] * s; p.z = o.z - p.sal[0] * s + p.sal[1] * c; p.y = o.y + p.sal[2]; return salva(); }
    for (let j = 0; j < 4; j++) {
      let m = null; for (const o of O) { const k = k2(p, o); if (sempre.has(k)) continue; const c = urtoPO(p, p.x, p.z, o); if (!c) { sv.delete(k); continue; } if (!sv.has(k) && (!m || c[2] > m.c[2])) m = { c, o, k }; }
      if (!m) break; if (!p.spinto) { p.spinto = true; p.x0 = p.x; p.z0 = p.z; } p.x += m.c[0] * (m.c[2] + .001); p.z += m.c[1] * (m.c[2] + .001); const o = m.o, v = Math.hypot(o.vx, o.vz); if (v > 1.5 && !nuovo.has(m.k)) { nuovo.add(m.k); eventi.push({ t, a: o.id, b: p.id, v, persona: 1 }); }
    }
    if (p.spinto) salva();
  }
  /** Chi cammina: gli oggetti e le persone già sistemate sono ostacoli noti in ogni istante. Scarta di lato con una curva sola, in anticipo; se l'arrivo è occupato si ferma davanti. */
  function cammina(p) {
    const D = 1 / 30, n = Math.ceil(S.dur / D) + 5, ore = Float64Array.from({ length: n }, (_, k) => k * D); let V, NX, NZ, VEL, I;
    const lungo = () => { // percorso e direzione di lato, istante per istante
      V = Array.from(ore, t => via(p.s, t)); NX = new Float32Array(n); NZ = new Float32Array(n); VEL = new Float32Array(n); let primo = -1;
      for (let k = 0; k < n; k++) { const a = V[Math.max(0, k - 6)], b = V[Math.min(n - 1, k + 6)], x = b[0] - a[0], z = b[2] - a[2], l = Math.hypot(x, z); VEL[k] = l / (12 * D); if (l > .04) { NX[k] = z / l; NZ[k] = -x / l; if (primo < 0) { primo = k; NX.fill(NX[k], 0, k); NZ.fill(NZ[k], 0, k); } } else if (k) { NX[k] = NX[k - 1]; NZ[k] = NZ[k - 1]; } } return primo >= 0;
    };
    const buchi = () => { // per ogni ostacolo, il tratto [da, a] della linea di lato che occupa
      I = []; for (const o of O) { if (sempre.has(k2(p, o))) continue; let A = null, libero = false; const fermo = !o.H && sc(o); for (let k = 0; k < n; k++) { const i = Math.min(N - 1, k * 2) * 4, x = V[k][0], z = V[k][2]; let B = fermo; if (o.H) { const h = o.H; if (h[i] === h[i]) { if (Math.hypot(x - h[i], z - h[i + 2]) > o.r + 9) { libero = true; continue; } B = scatole(o.F, h[i], h[i + 2], h[i + 3]); B.y = h[i + 1]; } else { if (o.x0 === undefined) continue; B = scatole(o.F, o.x0, o.z0, o.a0); } } const oy = B.y ?? (o.o.y || 0); let qui = false; for (const b of B) { if (!incrocia(V[k][1], p.h, oy + b.y, b.h)) continue; const dx = x - b.x, dz = z - b.z, u = dx * b.c - dz * b.s, v = dx * b.s + dz * b.c, du = NX[k] * b.c - NZ[k] * b.s, dv = NX[k] * b.s + NZ[k] * b.c, w = b.w + RP, d = b.d + RP; let lo = -1e9, hi = 1e9; for (const [c, e, m] of [[u, du, w], [v, dv, d]]) if (Math.abs(e) < 1e-6) { if (Math.abs(c) >= m) lo = 1e9; } else { const g = (-m - c) / e, f = (m - c) / e; lo = Math.max(lo, Math.min(g, f)); hi = Math.min(hi, Math.max(g, f)); } if (lo >= hi) continue; if (lo < 0 && hi > 0) qui = true; if (!libero) continue; (A ||= { o, box: 1, J: [] }).J.push([k, lo, hi]); } if (!qui && !libero) { libero = true; k--; } } if (A) I.push(A); }
      for (const q of deciso) { const K = k2(p, q); if (sempre.has(K)) continue; const w = tr.get(q.id), lm = vicini.get(K) || 2 * RP; let A = null, libero = false; for (let k = 0; k < n; k++) { const i = Math.min(N - 1, k * 2), c = w && i >= w.da ? [w.X[i], w.Y[i], w.Z[i]] : q.va ? via(q.s, ore[k]) : w ? [q.x0, q.y, q.z0] : [q.x, q.y, q.z], dx = V[k][0] - c[0], dz = V[k][2] - c[2], l2 = dx * dx + dz * dz; if (l2 >= lm * lm) libero = true; if (!libero || l2 > 100 || !incrocia(V[k][1], p.h, c[1], q.h)) continue; const b = dx * NX[k] + dz * NZ[k], f = b * b - l2 + lm * lm; if (f <= 0) continue; const g = Math.sqrt(f); (A ||= { o: q, J: [] }).J.push([k, -b - g, -b + g]); } if (A) I.push(A); }
    };
    const B = new Float32Array(n), dentro = (k, lo, hi, u) => u > lo + .012 && u < hi - .012; let fine = 1e9;
    const primoUrto = () => { const F = new Uint8Array(n); let a = -1; for (const { J } of I) for (const [k, lo, hi] of J) if (dentro(k, lo, hi, B[k])) F[k] = 1; a = F.indexOf(1); if (a < 0) return null; let b = a; for (let k = a; k < n && k - b < 24; k++) if (F[k]) b = k; return [a, b]; };
    const ferma = k => { // si ferma poco prima del punto «k» e ci resta
      const v = Math.max(.3, VEL[k]), w = cl(.2 / v, .08, .5), a = Math.max(0, ore[k] - w), v0 = Float64Array.from(ore); for (let j = 0; j < n; j++) if (v0[j] > a) { const u = Math.min(1, (v0[j] - a) / w); ore[j] = a + w / 2 * (1 - (1 - u) ** 2); } fine = k; const m = [NX, NZ].map(q => q.slice()); lungo(); for (let j = Math.max(0, k - 12); j < n; j++) { NX[j] = m[0][Math.max(0, k - 12)]; NZ[j] = m[1][Math.max(0, k - 12)]; } for (let j = k; j < n; j++) B[j] = B[Math.max(0, k - 1)]; buchi();
    };
    const largo = (R, W) => { // la curva più dolce che passa sopra ai minimi richiesti
      let e = R.slice(); const g = new Float32Array(n); for (let k = 0; k < n; k++) for (let j = Math.max(0, k - W); j <= Math.min(n - 1, k + W); j++) if (R[j] > g[k]) g[k] = R[j]; e = g;
      for (let k = 1; k < n; k++) e[k] = Math.max(e[k], e[k - 1] - Math.max(.9, VEL[k] * .7) * D); for (let k = n - 2; k >= 0; k--) e[k] = Math.max(e[k], e[k + 1] - Math.max(.9, VEL[k] * .7) * D);
      for (let q = 0; q < 2; q++) { const o = new Float32Array(n), w = W >> 1; for (let k = 0; k < n; k++) { let a = 0; for (let j = -w; j <= w; j++) a += e[cl(k + j, 0, n - 1)]; o[k] = a / (2 * w + 1); } e = o; } return e;
    };
    if (!lungo()) return;
    if (p.s.keys.some(k => k.y > .2)) for (const o of O) if (!o.H) { const top = (o.o.y || 0) + Math.max(...o.F.map(f => f[4] + f[5])); if (V.some(v => v[1] > top * .7 && Math.hypot(v[0] - o.x, v[2] - o.z) < o.r + RP)) sempre.add(k2(p, o)); } // lo scavalca con un salto
    buchi(); let u = primoUrto(); if (!u) return;
    for (let giro = 0; u && giro < 14; giro++) {
      if (u[1] >= n - 2 && fine > n) { let k = n - 1; const mio = I.filter(A => A.J.some(([k, lo, hi]) => k >= n - 2 && dentro(k, lo, hi, B[k]))); const F = new Set(mio.flatMap(A => A.J.filter(([k, lo, hi]) => dentro(k, lo, hi, B[k])).map(j => j[0]))); while (k > 0 && F.has(k - 1)) k--; if (k <= u[0] + 24 || V[k].every((v, j) => Math.abs(v - V[n - 1][j]) < 1)) { ferma(k); u = primoUrto(); continue; } }
      let bene = null; for (const s of [1, -1]) {
        const R = new Float32Array(n); let U = R, ok = false;
        for (let g = 0; g < 12; g++) { let c = false; for (const { J } of I) for (const [k, lo, hi] of J) { if (k < u[0] - 90 || k > u[1] + 90 || !dentro(k, lo, hi, B[k] + s * U[k])) continue; const m = (s > 0 ? hi - B[k] : B[k] - lo) + .02; if (m > R[k]) { R[k] = m; c = true; } } if (!c) { ok = true; break; } U = largo(R, 8); }
        let m = 0, area = 0, fuori = 0; for (let k = 0; k < n; k++) { m = Math.max(m, U[k]); area += U[k]; if (lim && U[k] > .05) { const x = V[k][0] + NX[k] * (B[k] + s * U[k]), z = V[k][2] + NZ[k] * (B[k] + s * U[k]); if (Math.abs(x) > Math.max(lim[0] - .5, Math.abs(V[k][0])) || Math.abs(z) > Math.max(lim[1] - .5, Math.abs(V[k][2]))) fuori = 1; } }
        const male = !ok || fuori || m > 7 || U[0] > .8, costo = area + (male ? 1e6 : 0); if (!bene || costo < bene.costo) bene = { costo, U, s, male };
      }
      if (bene.male && fine > n && u[0] > 3) ferma(u[0]); else for (let k = 0; k < n; k++) B[k] += bene.s * bene.U[k]; u = primoUrto();
    }
    const q = segna(p, 0); q.da = 0; for (let i = 0; i < N; i++) { const f = Math.min(n - 1.001, i / 2), k = f | 0, w = f - k, a = V[k], b = V[k + 1], m = (x, y) => x + (y - x) * w; q.X[i] = m(a[0] + NX[k] * B[k], b[0] + NX[k + 1] * B[k + 1]); q.Y[i] = m(a[1], b[1]); q.Z[i] = m(a[2] + NZ[k] * B[k], b[2] + NZ[k + 1] * B[k + 1]); }
  }
  return tr.size || eventi.length ? { tr, eventi: eventi.sort((a, b) => a.t - b.t) } : null;
}
/** Posizione corretta dagli urti, o null se in quel momento segue il suo percorso. */
export function leggi(U, id, t) { const q = U?.tr.get(id); if (!q) return null; const f = cl(t / DT, 0, q.X.length - 1.001), i = f | 0, u = f - i; if (i < q.da) return null; const m = A => A[i] + (A[i + 1] - A[i]) * u; let d = q.A[i + 1] - q.A[i]; return [m(q.X), m(q.Y), m(q.Z), q.A[i] + d * u]; }

// ---------- mentre si sposta qualcosa a mano
const corpo = (S, id, dove) => { const s = S.sogg.find(o => o.id === id); if (s) { const p = dove(id); return { id, s, x: p[0], y: p[1], z: p[2], h: p[3] }; } const o = S.ogg.find(o => o.id === id); if (!o) return null; const p = dove(id), F = ingombro(o); return F.length ? { id, o, F, x: p[0], y: p[1], z: p[2], a: p[4] } : null; };
function tocca(A, B) { // quanto deve spostarsi A per non toccare B
  if (A.s && B.s) { const x = A.x - B.x, z = A.z - B.z, l = Math.hypot(x, z); return l < STRETTI && incrocia(A.y, A.h, B.y, B.h) ? l > 1e-4 ? [x / l * (STRETTI - l), z / l * (STRETTI - l)] : [STRETTI, 0] : null; }
  if (A.s || B.s) { const p = A.s ? A : B, o = A.s ? B : A; if (siede(p.s, o.o)) return null; let m = null; for (const Q of scatole(o.F, o.x, o.z, o.a)) if (incrocia(p.y, p.h, o.y + Q.y, Q.h)) { const c = cerchioScatola(p.x, p.z, RP, Q); if (c && (!m || c[2] > m[2])) m = c; } return m && [m[0] * m[2] * (A.s ? 1 : -1), m[1] * m[2] * (A.s ? 1 : -1)]; }
  if (libere(A.o, B.o)) return null; let m = null; for (const P of scatole(A.F, A.x, A.z, A.a)) for (const Q of scatole(B.F, B.x, B.z, B.a)) if (incrocia(A.y + P.y, P.h, B.y + Q.y, Q.h)) { const c = scatolaScatola(P, Q); if (c && (!m || c[2] > m[2])) m = c; } return m && [-m[0] * m[2], -m[1] * m[2]];
}
/** Con chi si tocca adesso. dove(id) = [x, y da terra, z, altezza, angolo] */
export const contatti = (S, id, dove) => { const A = corpo(S, id, dove); return new Set(A ? [...S.sogg, ...S.ogg].filter(o => o.id !== id).filter(o => { const B = corpo(S, o.id, dove); return B && tocca(A, B); }).map(o => o.id) : []); };
/** Spostamento [x, z] che libera «id» dagli altri, saltando gli esenti; null se è già libero. */
export function scansa(S, id, dove, esenti = new Set()) {
  const A = corpo(S, id, dove); if (!A) return null; const x = A.x, z = A.z, B = [...S.sogg, ...S.ogg].filter(o => o.id !== id && !esenti.has(o.id)).map(o => corpo(S, o.id, dove)).filter(Boolean);
  for (let g = 0; g < 24; g++) { let m = null; for (const b of B) { const c = tocca(A, b); if (c && (!m || Math.hypot(...c) > Math.hypot(...m))) m = c; } if (!m) break; const l = Math.hypot(...m), q = (l + .004) / l; A.x += m[0] * q; A.z += m[1] * q; if (g === 23) return null; }
  return A.x === x && A.z === z ? null : [A.x - x, A.z - z];
}
