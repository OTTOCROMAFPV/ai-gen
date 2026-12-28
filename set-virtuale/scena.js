// Scena 3D: ambienti, manichini, supporti, tre modi di disegnarla (set, playblast neutro, playblast con luce).
import * as T from 'three';
import { effetti } from './corredo.js';
import { STILI, pillola, posaPillola, disegna } from './stili.js';
import { costruttori } from './luoghi3d.js';
import { AMB, dentro, SUPP, POSE, cl, ss, sPos, sMoto, sStrada, sAlt, cam, vfov, area, mira, baseGru, stop, avvisi, miraLuce } from './logica.js';
import { faiDiga, faiTormenta, fronte, passaggio } from './diga.js';

const G = { box: new T.BoxGeometry(1, 1, 1), cil: new T.CylinderGeometry(1, 1, 1, 14), sfe: new T.SphereGeometry(1, 20, 14), cap: new T.CapsuleGeometry(1, 1, 4, 12), ico: new T.IcosahedronGeometry(1, 1), cono: new T.ConeGeometry(1, 1, 9), disco: new T.CircleGeometry(1, 24).rotateX(-Math.PI / 2) };
const rnd = s => () => { s = (s * 16807) % 2147483647; return s / 2147483647; };
let matcap;
function faiMatcap() { const c = document.createElement('canvas'); c.width = c.height = 128; const x = c.getContext('2d'); let g = x.createRadialGradient(46, 36, 4, 64, 64, 84); g.addColorStop(0, '#fff'); g.addColorStop(.45, '#d2d2d2'); g.addColorStop(.8, '#8f8f8f'); g.addColorStop(1, '#5d5d5d'); x.fillStyle = g; x.fillRect(0, 0, 128, 128); matcap = new T.CanvasTexture(c); matcap.colorSpace = T.SRGBColorSpace; }
const mats = new Map(), col = new T.Color();
// ogni materiale esiste in due versioni: "vera" e "argilla"
function M(c, o = {}) {
  const id = c + JSON.stringify(o); if (mats.has(id)) return mats.get(id); if (!matcap) faiMatcap();
  col.set(c); const l = col.r * .3 + col.g * .59 + col.b * .11, gr = new T.Color().setScalar(.3 + .45 * Math.sqrt(l));
  const m = { luce: new T.MeshStandardMaterial({ color: c, roughness: o.r ?? .92, metalness: o.m || 0, vertexColors: !!o.vc, side: o.lato || T.FrontSide, shadowSide: T.DoubleSide, emissive: o.e || 0, emissiveIntensity: o.e ? 1 : 0 }), neutro: new T.MeshMatcapMaterial({ matcap, color: o.tinta ? c : gr, vertexColors: false, side: o.lato || T.FrontSide }) };
  mats.set(id, m); return m;
}
function mesh(g, m, p, s, o = {}) { const x = new T.Mesh(g, m.luce); x.userData.m = m; x.position.set(...p); s && x.scale.set(...s); o.rx && (x.rotation.x = o.rx); o.ry && (x.rotation.y = o.ry); o.rz && (x.rotation.z = o.rz); x.castShadow = o.ombra !== false; x.receiveShadow = true; return x; }
const box = (m, p, s, o) => mesh(G.box, m, p, s, o), cil = (m, p, r, h, o) => mesh(G.cil, m, p, [r, h, r], o);
function molti(g, m, L) { const x = new T.InstancedMesh(g, m.luce, L.length), d = new T.Object3D(); L.forEach((q, i) => { d.position.set(...q.p); d.scale.set(...q.s); d.rotation.set(...(q.r || [0, 0, 0])); d.updateMatrix(); x.setMatrixAt(i, d.matrix); }); x.userData.m = m; x.castShadow = x.receiveShadow = true; x.frustumCulled = false; return x; }
function asta(m, a, b, r) { const x = cil(m, [0, 0, 0], r, 1); tendi(x, a, b); return x; }
const V = new T.Vector3(), W = new T.Vector3(), SU = new T.Vector3(0, 1, 0);
function tendi(x, a, b) { V.set(...a); W.set(...b); x.position.copy(V).add(W).multiplyScalar(.5); W.sub(V); x.scale.y = W.length() || .001; x.quaternion.setFromUnitVectors(SU, W.normalize()); }

// ---------- ambienti
function terreno(g, lx, lz, nx, nz, colore) {
  const P = new T.PlaneGeometry(2, 2, nx, nz).rotateX(-Math.PI / 2), a = P.attributes.position, c = new Float32Array(a.count * 3), k = new T.Color();
  for (let i = 0; i < a.count; i++) { const x = lx(a.getX(i)), z = a.getZ(i) * lz, q = colore(x, z, k); a.setXYZ(i, x + (q || 0), g(x, z), z); c.set([k.r, k.g, k.b], i * 3); }
  P.setAttribute('color', new T.BufferAttribute(c, 3)); P.computeVertexNormals(); return mesh(P, M('#ffffff', { vc: 1, tinta: 0 }), [0, 0, 0], null, { ombra: true });
}
const piano = (c, w, d, o) => mesh(new T.PlaneGeometry(w, d).rotateX(-Math.PI / 2), M(c, o), [0, 0, 0], null, { ombra: false });
function palazzi(D, r) {
  const mur = ['#9c8b7a', '#8a8f94', '#a98f78', '#7f7a74', '#b3a48f'], tot = new T.Group();
  for (const s of [-1, 1]) { const g = new T.Group(), fin = [], cor = []; g.userData.lato = s * D; tot.add(g); for (let z = -60; z < 60;) { const w = 7 + r() * 6, h = 8 + r() * 9, p = 8, x = s * (D + p / 2); g.add(box(M(mur[r() * 5 | 0]), [x, h / 2, z + w / 2], [p, h, w - .12])); for (let y = 1.7; y < h - 1; y += 3) for (let q = 1.2; q < w - 1; q += 2.1) fin.push({ p: [s * (D + .01), y, z + q], s: [.1, 1.45, .95] }); cor.push({ p: [s * (D - .06), h, z + w / 2], s: [.4, .25, w - .1] }); z += w; }
  const acc = fin.filter(() => r() < .35), sp = fin.filter(f => !acc.includes(f)); g.add(molti(G.box, M('#27333c', { r: .25 }), sp), molti(G.box, M('#3a3428', { e: '#ffbe6b', r: .4 }), acc), molti(G.box, M('#cfc5b5'), cor)); }
  return tot;
}
const COSTR = {
  trincea(r) {
    const g = new T.Group(), E = AMB.trincea; const lx = u => { const a = Math.abs(u), s = Math.sign(u); return s * (a < .3 ? a / .3 * 1.2 : a < .62 ? 1.2 + (a - .3) / .32 * .62 : a < .82 ? 1.82 + (a - .62) / .2 * 1.8 : 3.62 + (a - .82) / .18 * 45); };
    g.add(terreno(E.g, lx, 70, 90, 280, (x, z, k) => { const a = Math.abs(x), n = r(); if (a < 1.2) k.set('#7d7466').multiplyScalar(.8 + n * .25); else if (a < 2.9) k.set('#d9d3c3').multiplyScalar(.72 + n * .3); else k.set('#54663f').multiplyScalar(.8 + n * .3); return a > 1.2 && a < 1.85 ? (n - .5) * .16 : 0; }));
    const as = [], sa = [], ro = []; for (let z = -45; z < 45; z += .62) as.push({ p: [(r() - .5) * .1, .05, z], s: [1.5, .06, .34], r: [0, (r() - .5) * .14, 0] });
    for (const s of [-1, 1]) for (let z = -45; z < 45; z += .58) for (let y = 0; y < 2; y++) if (r() < .8) sa.push({ p: [s * (2.15 + r() * .12), 2.52 + y * .2, z + y * .28], s: [.2, .11, .3], r: [0, (r() - .5) * .4, 0] });
    for (let i = 0; i < 340; i++) { const s = r() < .5 ? -1 : 1, u = r(), x = s * (1.22 + u * .5), q = .05 + r() * .11; ro.push({ p: [x, E.g(x, 0) + .02, (r() - .5) * 90], s: [q, q * .8, q], r: [r() * 3, r() * 3, 0] }); }
    const pa = []; for (const s of [-1, 1]) for (let z = -45; z < 45; z += 3.4) pa.push({ p: [s * 1.36, 1.15, z + r()], s: [.055, 2.4, .055], r: [0, 0, s * -.16] });
    g.add(molti(G.box, M('#6b4d33'), as), molti(G.sfe, M('#a69570'), sa), molti(G.ico, M('#cfc8b6'), ro), molti(G.cil, M('#5a4634'), pa)); return g;
  },
  strada(r) { const g = palazzi(6, r); g.add(piano('#3c3f43', 60, 140, { r: .5 })); for (const s of [-1, 1]) g.add(box(M('#8e8b85'), [s * 5, .06, 0], [2, .12, 130])); const st = []; for (let z = -60; z < 60; z += 5) st.push({ p: [0, .006, z], s: [.13, .01, 2.4] }); g.add(molti(G.box, M('#d8d5c8'), st)); for (let z = -40; z <= 40; z += 16) for (const s of [-1, 1]) { const l = oggetto({ tipo: 'lampione' }); l.position.set(s * 4.3, .1, z + s * 4); l.rotation.y = s > 0 ? Math.PI : 0; g.add(l); } return g; },
  vicolo(r) { const g = palazzi(1.95, r); g.add(piano('#33353a', 30, 140, { r: .28 })); for (let i = 0; i < 9; i++) { const s = r() < .5 ? -1 : 1, z = -30 + i * 7 + r() * 3; g.add(box(M('#3f5a4a'), [s * 1.55, .55, z], [.7, 1.1, 1.3]), box(M('#7a5f42'), [s * -1.65, .25, z + 2], [.5, .5, .6])); g.add(cil(M('#5b5f63', { m: .5, r: .5 }), [s * 1.85, 4, z + 1], .06, 8)); } return g; },
  stanza() {
    const g = new T.Group(), w = '#cbbfae', H = 2.8, pi = (W, h, p, ry) => { const x = mesh(new T.PlaneGeometry(W, h), M(w), p, null, { ry }); g.add(x); };
    g.add(piano('#8a6442', 6, 8, { r: .55 })); const as = []; for (let x = -2.8; x < 3; x += .4) as.push({ p: [x, .003, 0], s: [.012, .004, 8] }); g.add(molti(G.box, M('#5d4129'), as));
    pi(6, H, [0, H / 2, -4], 0); pi(6, H, [0, H / 2, 4], Math.PI); pi(8, H, [3, H / 2, 0], -Math.PI / 2);
    pi(3.2, H, [-3, H / 2, -2.4], Math.PI / 2); pi(3.2, H, [-3, H / 2, 2.4], Math.PI / 2); pi(1.6, .9, [-3, .45, 0], Math.PI / 2); pi(1.6, .5, [-3, 2.55, 0], Math.PI / 2);
    for (const [p, s] of [[[-3, .9, 0], [.12, .06, 1.7]], [[-3, 2.3, 0], [.08, .06, 1.7]], [[-3, 1.6, -.8], [.08, 1.4, .06]], [[-3, 1.6, .8], [.08, 1.4, .06]], [[-3, 1.6, 0], [.05, 1.4, .05]]]) g.add(box(M('#efe9dd'), p, s));
    const s = mesh(new T.PlaneGeometry(6, 8).rotateX(Math.PI / 2), M('#ded6c8'), [0, H, 0], null); g.add(s); g.add(box(M('#6a4b34'), [2.97, 1.03, -2.6], [.06, 2.06, .86])); return g;
  },
  bosco(r) { const g = new T.Group(), E = AMB.bosco; g.add(terreno(E.g, u => u * 60, 60, 80, 80, (x, z, k) => { k.set('#5b5a34').multiplyScalar(.65 + r() * .5); })); const tr = [], ch = [], ce = []; for (let i = 0; i < 300; i++) { const x = (r() < .5 ? -1 : 1) * (3.4 + Math.pow(r(), 1.4) * 42), z = (r() - .5) * 100, h = 8 + r() * 8, q = .13 + r() * .16, y = E.g(x, z); tr.push({ p: [x, y + h / 2 - .2, z], s: [q, h, q], r: [(r() - .5) * .06, 0, (r() - .5) * .06] }); for (let j = 0; j < 3; j++) ch.push({ p: [x, y + h * (.55 + j * .2), z], s: [2.3 - j * .55, 3.4, 2.3 - j * .55], r: [0, r() * 6, 0] }); if (r() < .6) ce.push({ p: [x + r() * 2 - 1, y + .25, z + r() * 2], s: [.5 + r() * .5, .4, .5 + r() * .4] }); } g.add(molti(G.cil, M('#4d3a2b'), tr), Object.assign(molti(G.cono, M('#33502f'), ch), { userData: { m: M('#33502f'), chioma: 1 } }), molti(G.ico, M('#4c6534'), ce)); return g; },
  deserto(r) { const g = new T.Group(), E = AMB.deserto; g.add(terreno(E.g, u => u * 120, 120, 150, 150, (x, z, k) => { k.set('#d8a566').multiplyScalar(.88 + r() * .14); })); const ro = []; for (let i = 0; i < 70; i++) { const a = r() * 6.28, d = 9 + r() * 60, x = Math.cos(a) * d, z = Math.sin(a) * d, q = .2 + r() * r() * 2.4; ro.push({ p: [x, E.g(x, z), z], s: [q, q * .7, q * .9], r: [r(), r() * 6, r()] }); } g.add(molti(G.ico, M('#a4683e'), ro)); return g; },
  diga: r => faiDiga({ M, mesh, box, molti, terreno, G, g: AMB.diga.g, r }),
  studio() { const g = new T.Group(), s = new T.Shape(), n = 12; const P = [], I = [], pr = [[10, 0], [-5, 0]]; for (let i = 1; i <= n; i++) { const a = i / n * Math.PI / 2; pr.push([-5 - Math.sin(a) * 3, 3 - Math.cos(a) * 3]); } pr.push([-8, 7]); pr.forEach(([z, y], i) => { P.push(-10, y, z, 10, y, z); if (i) { const k = i * 2; I.push(k - 2, k - 1, k, k, k - 1, k + 1); } }); const b = new T.BufferGeometry(); b.setAttribute('position', new T.Float32BufferAttribute(P, 3)); b.setIndex(I); b.computeVertexNormals(); g.add(mesh(b, M('#d9d6cf', { lato: T.DoubleSide }), [0, 0, 0])); return g; }
};
Object.assign(COSTR, costruttori({ M, mesh, box, cil, molti, terreno, piano, G, oggetto, palazzi }));
function oggetto(o) {
  const g = new T.Group(), L = M(o.colore || '#8a6242'), t = o.tipo;
  if (t === 'tavolo') { g.add(box(L, [0, .74, 0], [1.4, .05, .8])); for (const x of [-.62, .62]) for (const z of [-.32, .32]) g.add(box(L, [x, .36, z], [.06, .72, .06])); }
  else if (t === 'sedia') { g.add(box(L, [0, .42, 0], [.44, .05, .44]), box(L, [0, .72, -.2], [.44, .55, .04])); for (const x of [-.19, .19]) for (const z of [-.19, .19]) g.add(box(L, [x, .2, z], [.04, .4, .04])); }
  else if (t === 'letto') g.add(box(L, [0, .18, 0], [1.6, .3, 2.05]), box(M('#e6e0d4'), [0, .42, .05], [1.55, .2, 1.95]), box(L, [0, .55, -1.02], [1.6, .9, .06]), box(M('#f5f1e8'), [0, .56, -.75], [1.2, .12, .4]));
  else if (t === 'divano') { const c = M(o.colore || '#5e6f7d'); g.add(box(c, [0, .21, 0], [2, .42, .9]), box(c, [0, .6, -.36], [2, .5, .2]), box(c, [-.95, .4, 0], [.18, .6, .9]), box(c, [.95, .4, 0], [.18, .6, .9])); }
  else if (t === 'porta') g.add(box(L, [0, 1.03, 0], [.86, 2.06, .06]), box(M('#d8d0c0'), [0, 2.1, 0], [1.02, .08, .12]), box(M('#d8d0c0'), [-.47, 1.05, 0], [.08, 2.1, .12]), box(M('#d8d0c0'), [.47, 1.05, 0], [.08, 2.1, .12]));
  else if (t === 'auto') { const c = M(o.colore || '#9b3b33', { r: .35, m: .3 }), v = M('#1d2a33', { r: .15 }), n = M('#1a1a1a'); g.add(box(c, [0, .58, 0], [1.76, .56, 4.3]), box(v, [0, 1.08, -.2], [1.5, .5, 2.1]), box(c, [0, 1.35, -.25], [1.46, .06, 1.8]), box(M('#fff2cf', { e: '#ffe9b0' }), [-.6, .62, 2.15], [.32, .14, .04]), box(M('#fff2cf', { e: '#ffe9b0' }), [.6, .62, 2.15], [.32, .14, .04])); for (const x of [-.82, .82]) for (const z of [-1.35, 1.35]) g.add(cil(n, [x, .32, z], .32, .2, { rz: Math.PI / 2 })); }
  else if (t === 'albero') g.add(cil(M('#5b4431'), [0, 1.6, 0], .16, 3.2), mesh(G.ico, M('#4d6b36'), [0, 4.1, 0], [1.7, 1.6, 1.7]), mesh(G.ico, M('#587a3d'), [.8, 3.5, .5], [1.1, 1, 1.1]));
  else if (t === 'roccia') g.add(mesh(G.ico, M('#87817a'), [0, .3, 0], [(o.w || 1) * .6, (o.h || 1) * .5, (o.d || 1) * .55]));
  else if (t === 'lampione') g.add(cil(M('#2f3437'), [0, 2.2, 0], .05, 4.4), box(M('#2f3437'), [.35, 4.4, 0], [.8, .06, .08]), mesh(G.sfe, M('#fff1c9', { e: '#ffd48a' }), [.7, 4.3, 0], [.16, .1, .16]));
  else { const d = t === 'muro' ? [o.w === 1 ? 2.4 : o.w, o.h, Math.min(o.d, .4)] : [o.w, o.h, o.d]; g.add(box(M(o.colore || (t === 'muro' ? '#a59c8f' : t === 'cassa' ? '#8a6a45' : '#8f9aa3')), [0, d[1] / 2, 0], d)); }
  return g;
}

// ---------- manichini: altezza di riferimento 1,75 m
function figura(c, comp) {
  const g = new T.Group(), co = new T.Group(), m = M(c, { tinta: comp ? 0 : 1, r: .75 }), pelle = M(comp ? '#5c5148' : c, { tinta: comp ? 0 : 1, r: .6 }), cap = (r, l, y, k = m, w = 1) => { const x = mesh(G.cap, k, [0, y, 0], [r * w, l / 3, r]); return x; }, giu = (r, l, k) => { const p = new T.Group(); p.add(cap(r, l, -l / 2, k)); return p; };
  const bu = new T.Group(); bu.add(cap(.125, .6, .3, m, 1.32)); const te = new T.Group(); te.position.y = .62; te.add(cap(.05, .14, .03, pelle), mesh(G.sfe, pelle, [0, .17, 0], [.098, .128, .112]), mesh(G.cono, pelle, [0, .165, .112], [.022, .05, .03], { rx: Math.PI / 2 })); bu.add(te);
  const F = { g, co, bu, te, ga: [], br: [] }; for (const s of [-1, 1]) { const a = giu(.075, .43), b = giu(.058, .43); a.position.x = s * .095; b.position.y = -.43; b.add(mesh(G.box, m, [0, -.41, .06], [.085, .06, .24])); a.add(b); co.add(a); F.ga.push([a, b]); const c1 = giu(.05, .29), d = giu(.042, .27, pelle); c1.position.set(s * .205, .53, 0); d.position.y = -.28; c1.add(d); bu.add(c1); F.br.push([c1, d]); }
  co.add(bu); g.add(co); return F;
}
function posa(F, h, t, dist, mod, po, vel, sfas = 0, volta = 0) {
  g0(F); const k = h / 1.75; F.g.scale.setScalar(k); let A = [0, 0], B = [.06, .06], lean = 0, br = [[.08, .12], [.08, .12]], bz = .09, yaw = 0, tilt = 0;
  if (mod !== 'fermo' && vel > .1) {
    const run = mod === 'corre', sc = run ? cl((vel - 3) / 3, 0, 1) : 0, Amp = run ? .62 + sc * .2 : .42, passo = 2 * .86 * k * Math.sin(Amp) * (run ? 1.35 + sc * .2 : 1), f = dist / passo * Math.PI; for (const i of [0, 1]) { const q = f + i * Math.PI; A[i] = Amp * Math.sin(q) + (run ? .16 : 0); B[i] = (run ? .32 : .1) + (run ? 1.35 : .75) * Math.max(0, Math.cos(q)); br[1 - i] = [(run ? .75 : .45) * Math.sin(q), run ? 1.45 : .25]; } lean = run ? .2 + sc * .1 : .04; yaw = Math.sin(f) * (run ? .14 : .07); bz = run ? .16 : .08;
  } else {
    const r = Math.sin(t * 1.5 + sfas) * .012; lean = r; if (po === 'seduto') { A = [1.5, 1.5]; B = [1.5, 1.5]; br = [[.55, .75], [.55, .75]]; lean = .06 + r; } else if (po === 'ginocchio') { A = [0, 1.45]; B = [1.55, 1.45]; br = [[.4, .6], [.5, .6]]; } else if (po === 'accovacciato') { A = [2.05, 2.05]; B = [2.4, 2.4]; lean = .38; br = [[.9, .7], [.9, .7]]; } else if (po === 'indica') br = [[.08, .12], [1.5, .04]]; else if (po === 'conserte') { br = [[.65, 1.75], [.65, 1.6]]; bz = -.28; } else if (po === 'sdraiato') tilt = 1;
  }
  const L = .43; let mn = 0; for (const i of [0, 1]) { F.ga[i][0].rotation.x = -A[i]; F.ga[i][1].rotation.x = B[i]; mn = Math.min(mn, -L * Math.cos(A[i]) - L * Math.cos(A[i] - B[i]) * (po === 'ginocchio' && mod === 'fermo' && !i ? 0 : 1)); F.br[i][0].rotation.set(-br[i][0], 0, (i ? 1 : -1) * bz); F.br[i][1].rotation.set(-br[i][1], 0, bz < 0 ? (i ? -1 : 1) * .75 : 0); }
  F.co.position.y = -mn + .035; F.bu.rotation.set(lean, yaw, 0); F.te.rotation.set(-lean * .7, -yaw + volta * 1.45, 0); F.bu.rotation.y += volta * .55; if (tilt) { F.co.rotation.x = -Math.PI / 2; F.co.position.set(0, .13, .1); }
}
const g0 = F => { F.co.rotation.set(0, 0, 0); F.co.position.set(0, 0, 0); };

function kelvin(K) { const t = K / 100, c = (v) => cl(v, 0, 255) / 255; return new T.Color().setRGB(t <= 66 ? 1 : c(329.7 * Math.pow(t - 60, -.1332)), t <= 66 ? c(99.47 * Math.log(t) - 161.1) : c(288.1 * Math.pow(t - 60, -.0755)), t >= 66 ? 1 : t <= 19 ? 0 : c(138.5 * Math.log(t - 10) - 305), T.SRGBColorSpace); }
function giorno(S) {
  const e = Math.sin((S.ora - 6) / 12 * Math.PI), el = e * 62, notte = el < -4, az = ((S.ora - 6) / 12 * 180 - 90 + S.soleDir) * Math.PI / 180, elv = (notte ? 38 : Math.max(el, 3)) * Math.PI / 180, dir = new T.Vector3(Math.sin(az) * Math.cos(elv) || .01, Math.sin(elv), Math.cos(az) * Math.cos(elv)), g = ss(-4, 22, el), C = (a, b, k) => new T.Color(a).lerp(new T.Color(b), k);
  let sole = notte ? new T.Color('#8fb0e6') : C('#ff8a3c', '#fff3e0', g), int = notte ? .5 : 1.1 + 2.6 * g, top = notte ? new T.Color('#050a18') : C('#3d4f7c', '#3f7fc9', g), hor = notte ? new T.Color('#131c30') : C('#f0a26a', '#c5dbea', g), amb = notte ? .62 : .7 + .9 * g; const br = { sereno: 0, coperto: .8, nebbia: .72, pioggia: .85, neve: .7, sabbia: .3 }[S.meteo], q = notte ? new T.Color('#151b27') : C('#9b8f8a', '#c3cace', g); if (S.meteo === 'pioggia') q.multiplyScalar(.6); if (S.meteo === 'sabbia') { q.set(notte ? '#3a2a1c' : '#d9a56a'); hor.lerp(q, .5); } top.lerp(q, br); hor.lerp(q, br); int *= 1 - br * (notte ? .35 : .85); amb *= 1 + br * .3;
  const E = AMB[S.amb]; if (E.notteSempre) { top.set('#010103'); hor.set('#020205'); sole.set('#ffffff'); int = notte ? 1.2 : 3.4; amb = notte ? .5 : .22; } if (E.chiuso) { int = 0; amb = 1.5; top.set('#08090b'); hor.set('#0b0c0f'); }
  const fog = E.notteSempre ? 0 : { sereno: .003, coperto: .006, nebbia: .038, pioggia: .02, neve: .024, sabbia: .0035 }[S.meteo]; return { dir, sole, int, top, hor, amb, fog, notte, esp: E.chiuso ? 1.15 : E.notteSempre ? 1 : notte ? 2.1 : 1.5 - .62 * g };
}

const VS = 'out vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}';
const FS = `precision highp float;in vec2 v;out vec4 o;uniform sampler2D tC,tD;uniform float nr,fr,foc,kc,mx,es,diff,grad,pola,ana,tinta,velo,nero,bordi,stella,stF,pris,dopp,satu,cont,bito,monF,gran,vig,tt;uniform vec3 alo,stri,colr,sop,sot,mon;uniform vec2 res;float F;
float dep(vec2 u){float z=texture(tD,u).r*2.-1.;return 2.*nr*fr/(fr+nr-z*(fr-nr));}
float coc(float d){return clamp(abs(d-F)/d*kc,0.,mx);}
vec3 gl(vec2 u){return textureLod(tC,u,3.).rgb*.35+textureLod(tC,u,4.5).rgb*.35+textureLod(tC,u,6.).rgb*.3;}
vec3 luci(vec2 u,float l){if(u.x<0.||u.x>1.||u.y<0.||u.y>1.)return vec3(0.);vec3 c=textureLod(tC,u,l).rgb*es;return min(c,4.)*smoothstep(.55,1.3,dot(c,vec3(.3,.59,.11)));}
void main(){F=dopp>0.&&v.x<.5?max(.4,foc*mix(1.,.4,dopp)):foc;float d0=dep(v),c0=coc(d0),w=1.;vec3 a=texture(tC,v).rgb;
if(mx>.8)for(int i=1;i<=40;i++){float r=sqrt(float(i)/40.)*mx,g=float(i)*2.39996;vec2 q=v+vec2(cos(g)/ana,sin(g))*r/res;float d=dep(q),c=coc(d);if(d>d0+.05)c=min(c,c0*1.6);float k=smoothstep(r-1.,r+1.,c);vec3 s=textureLod(tC,q,clamp(log2(c/4.),0.,3.)).rgb;a+=mix(a/w,s,k);w+=1.;}
a/=w;if(pola>0.){float k=smoothstep(fr*.5,fr*.9,d0)*pola;a*=1.-.55*k;float l=dot(a,vec3(.3,.59,.11));a=mix(vec3(l),a,1.+.35*pola);}
if(grad>0.)a*=mix(1.,.22,grad*smoothstep(.42,.9,v.y));
if(diff>0.){vec3 b=textureLod(tC,v,3.).rgb*.35+textureLod(tC,v,4.5).rgb*.35+textureLod(tC,v,6.).rgb*.3;a=mix(a,b,diff*.38)+max(b-.55,0.)*diff*.45;}
if(dopp>0.){float k=smoothstep(.05,0.,abs(v.x-.5))*dopp;a=mix(a,textureLod(tC,v,3.5).rgb,k*.8);}
if(velo+alo.r+alo.g+alo.b>0.){vec3 b=gl(v);a=mix(a,b,min(velo,.6))+max(b*es-.42,0.)/es*alo*.75;}
if(nero>0.)a+=nero*(textureLod(tC,v,7.).rgb*.22+.02/es);
if(bordi>0.){float k=smoothstep(.25,.62,length(v-.5))*bordi;a=mix(a,gl(v),k);}
if(pris>0.){vec2 e=vec2(.007,0.)*pris;vec3 c=vec3(textureLod(tC,v+e,0.).r,a.g,textureLod(tC,v-e,0.).b);a=mix(mix(a,c,.8),textureLod(tC,v+vec2(.055,.018),1.).rgb,.27*pris);}
if(stF>0.){float n=stella*.5,q=res.x/res.y;vec3 s=vec3(0.);for(float j=0.;j<n;j++){float g=j*3.14159/n+.52;vec2 d=vec2(cos(g)/q,sin(g));for(float i=1.;i<=36.;i++){float k=1.-i/37.;s+=(luci(v+d*i*.0055,.5)+luci(v-d*i*.0055,.5))*k*k*k;}}a+=s*stF*.045/es;}
if(stri.r+stri.g+stri.b>0.){float s=0.;for(float i=1.;i<=48.;i++){float k=1.-i/49.,e=(i+.5*fract(sin(dot(v,vec2(127.1,311.7)))*43758.5))*.0105;vec3 c=luci(v+vec2(e,0.),2.5)+luci(v-vec2(e,0.),2.5);s+=dot(c,vec3(.33))*k*k;}a+=s*stri*.028/es;}
a*=colr*mix(vec3(1.),sop,smoothstep(.3,.95,v.y))*mix(vec3(1.),sot,smoothstep(.6,.05,v.y));
if(monF>0.)a=mix(a,vec3(max(dot(a,mon),0.)),monF);
a*=mix(vec3(1.),tinta>0.?vec3(1.18,1.,.72):vec3(.76,.97,1.24),abs(tinta));a*=es;
a=clamp(a*(2.51*a+.03)/(a*(2.43*a+.59)+.14),0.,1.);a=mix(a*12.92,1.055*pow(a,vec3(1./2.4))-.055,step(.0031308,a));
float l=dot(a,vec3(.3,.59,.11));if(bito>0.)a=mix(a,a*mix(vec3(.62,1.04,1.18),vec3(1.16,1.,.74),smoothstep(.15,.7,l)),bito);
a=mix(vec3(l),a,max(0.,1.+satu));a=cont>0.?mix(a,a*a*(3.-2.*a),min(cont,1.)):mix(a,vec3(.5),-cont*.5);
if(vig>0.)a*=1.-vig*.8*smoothstep(.28,.75,length(v-.5));
if(gran>0.){vec2 p=floor(v*res/max(1.,res.y/800.));a+=(fract(sin(dot(p,vec2(12.9898,78.233))+tt*1.37)*43758.5453)-.5)*.13*gran;}
o=vec4(clamp(a,0.,1.),1.);}`;

export class Scena {
  constructor(canvas) {
    const r = this.r = new T.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: false }); r.toneMapping = T.NoToneMapping; r.shadowMap.enabled = true; r.shadowMap.type = T.PCFSoftShadowMap; r.shadowMap.autoUpdate = false; r.autoClear = false; r.setScissorTest(true);
    this.sc = new T.Scene(); this.sc.fog = new T.FogExp2(0, 0); this.mondo = new T.Group(); this.gente = new T.Group(); this.cose = new T.Group(); this.lampade = new T.Group(); this.troupe = new T.Group(); this.sc.add(this.mondo, this.gente, this.cose, this.lampade, this.troupe);
    this.sole = new T.DirectionalLight(); this.sole.castShadow = true; const s = this.sole.shadow; s.mapSize.set(2048, 2048); Object.assign(s.camera, { left: -15, right: 15, top: 15, bottom: -15, near: 1, far: 90 }); s.bias = -.0006; s.normalBias = .035; this.cielo = new T.HemisphereLight(); this.sc.add(this.sole, this.sole.target, this.cielo);
    this.c = new T.PerspectiveCamera(40, 1, .05, 500); this.c.rotation.order = 'YXZ'; this.vs = new T.PerspectiveCamera(38, 1, .3, 600); this.va = new T.OrthographicCamera(-1, 1, 1, -1, 1, 400); this.va.up.set(0, 0, 1); this.pia = { m: 14, x: 0, z: 0, dx: 0, dz: 0 }; this.orb = { az: 2.35, el: .62, d: 11, pan: new T.Vector3() }; this.tg = new T.Vector3();
    this.cupola = new T.Mesh(new T.SphereGeometry(420, 24, 16), new T.ShaderMaterial({ side: T.BackSide, depthWrite: false, fog: false, glslVersion: T.GLSL3, uniforms: { a: { value: new T.Color }, b: { value: new T.Color }, s: { value: new T.Color }, d: { value: new T.Vector3 } }, vertexShader: 'out vec3 p;void main(){p=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'in vec3 p;out vec4 o;uniform vec3 a,b,s,d;void main(){vec3 n=normalize(p);float k=max(dot(n,d),0.);o=vec4(mix(b,a,pow(clamp(n.y*1.4,0.,1.),.6))+s*(pow(k,900.)*6.+pow(k,12.)*.22),1.);}' })); this.sc.add(this.cupola);
    const N = 2600, q = new Float32Array(N * 6), rr = rnd(77); for (let i = 0; i < N; i++) { const a = [rr(), rr(), rr()]; q.set([...a, ...a], i * 6); } const e = new Float32Array(N * 2); for (let i = 0; i < N; i++) e[i * 2 + 1] = 1; const pg = new T.BufferGeometry(); pg.setAttribute('position', new T.BufferAttribute(q, 3)); pg.setAttribute('e', new T.BufferAttribute(e, 1));
    this.acqua = new T.LineSegments(pg, new T.ShaderMaterial({ transparent: true, depthWrite: false, glslVersion: T.GLSL3, uniforms: { w: { value: 0 }, t: { value: 0 }, c: { value: new T.Vector3 }, n: { value: 0 }, k: { value: new T.Color } }, vertexShader: 'in float e;uniform float t,n,w;uniform vec3 c;out float a;void main(){vec3 B=vec3(18.,12.,18.);vec3 q=position*B;q.y-=t*mix(9.5,1.3,n)*(1.-w*.9);q.z+=t*24.*w;q.x+=n*sin(t*1.3+position.z*40.)*.5;q=mod(q-c+B*.5,B)-B*.5+c;q.y+=e*mix(.42,.03,n)*(1.-w);q.z+=e*.4*w;q.x+=e*n*.03;a=mix(.3,.95,n)*(1.-w*.35);gl_Position=projectionMatrix*viewMatrix*vec4(q,1.);}', fragmentShader: 'in float a;out vec4 o;uniform vec3 k;void main(){o=vec4(k,a);}' })); this.acqua.frustumCulled = false; this.sc.add(this.acqua);
    this.post = new T.ShaderMaterial({ glslVersion: T.GLSL3, vertexShader: VS, fragmentShader: FS, depthTest: false, depthWrite: false, uniforms: Object.fromEntries(['tC', 'tD', 'nr', 'fr', 'foc', 'kc', 'mx', 'es', 'diff', 'grad', 'pola', 'ana', 'tinta', 'velo', 'nero', 'bordi', 'stella', 'stF', 'pris', 'dopp', 'satu', 'cont', 'bito', 'monF', 'gran', 'vig', 'tt'].map(k => [k, { value: 0 }]).concat([['res', { value: new T.Vector2 }]], ['alo', 'stri', 'colr', 'sop', 'sot', 'mon'].map(k => [k, { value: new T.Vector3 }]))) }); this.ps = new T.Scene(); this.ps.add(new T.Mesh(new T.PlaneGeometry(2, 2), this.post)); this.pc = new T.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    this.muro = faiTormenta(); this.sc.add(this.muro); this.macchina(); this.F = new Map(); this.id = {};
  }
  macchina() { // camera, cono, supporti
    const g = this.mac = new T.Group(), a = M('#ff5a2b', { tinta: 1, r: .5 }), n = M('#20262a', { r: .6 }); g.add(box(a, [0, 0, .2], [.24, .26, .42]), cil(n, [0, 0, -.11], .085, .22, { rx: Math.PI / 2 }), cil(a, [0, 0, -.24], .11, .07, { rx: Math.PI / 2 }), cil(a, [0, .24, .1], .1, .07, { rz: Math.PI / 2 }), cil(a, [0, .24, .32], .1, .07, { rz: Math.PI / 2 })); g.scale.setScalar(1.25); this.troupe.add(g);
    const cg = new T.BufferGeometry(); cg.setAttribute('position', new T.BufferAttribute(new Float32Array(15), 3)); cg.setIndex([0, 1, 2, 0, 2, 3, 0, 3, 4, 0, 4, 1]); this.cono = new T.Mesh(cg, new T.MeshBasicMaterial({ color: '#ff5a4a', transparent: true, opacity: .16, side: T.DoubleSide, depthWrite: false, fog: false })); const lg = new T.BufferGeometry(); lg.setAttribute('position', cg.attributes.position); lg.setIndex([0, 1, 0, 2, 0, 3, 0, 4, 1, 2, 2, 3, 3, 4, 4, 1]); this.filo = new T.LineSegments(lg, new T.LineBasicMaterial({ color: '#ff8d80', fog: false })); this.cono.frustumCulled = this.filo.frustumCulled = false; this.troupe.add(this.cono, this.filo);
    this.per = new T.Group(); this.troupe.add(this.per); this.anello = mesh(new T.RingGeometry(.42, .5, 32).rotateX(-Math.PI / 2), M('#ffffff', { e: '#ffffff' }), [0, 0, 0], null, { ombra: false }); this.anello.visible = false; this.troupe.add(this.anello);
    const R = this.rig = {}, me = M('#4a545b', { r: .5, m: .4 }), sc = M('#262d31'), gi = '#f3c62f', mk = k => { const x = R[k] = new T.Group(); this.troupe.add(x); return x; };
    const t = mk('treppiede'); this.gambe = [0, 1, 2].map(() => { const x = cil(me, [0, 0, 0], .022, 1); t.add(x); return x; });
    this.op = figura(gi); mk('mano').add(this.op.g); this.op2 = figura(gi); this.op2b = cil(me, [0, 0, 0], .025, 1); mk('steadicam').add(this.op2.g, this.op2b);
    const d = mk('dolly'); this.carr = new T.Group(); this.carr.add(box(sc, [0, .16, 0], [.8, .1, 1.2])); this.col = cil(me, [0, 0, 0], .05, 1); this.bin = new T.Group(); for (const s of [-1, 1]) this.bin.add(box(me, [s * .31, .03, 0], [.05, .05, 1])); d.add(this.carr, this.col, this.bin);
    const c = mk('gru'); this.furg = new T.Group(); this.furg.add(box(sc, [0, .62, 0], [1.7, .5, 2.6]), cil(me, [0, 1.35, 0], .13, 1.4)); for (const x of [-.8, .8]) for (const z of [-.85, .85]) this.furg.add(cil(M('#111'), [x, .36, z], .36, .22, { rz: Math.PI / 2 })); const o3 = figura(gi); posa(o3, 1.75, 0, 0, 'fermo', 'conserte', 0); o3.g.position.set(1.4, 0, 1); this.furg.add(o3.g); this.braccio = box(M('#7b8790', { r: .5, m: .3 }), [0, 0, 0], [.22, 1, .22]); this.contr = box(sc, [0, 0, 0], [.6, .6, .7]); this.sosp = cil(me, [0, 0, 0], .03, 1); c.add(this.furg, this.braccio, this.contr, this.sosp);
    const u = mk('car'); this.veic = oggetto({ tipo: 'auto', colore: '#39434a' }); const o4 = figura(gi); posa(o4, 1.75, 0, 0, 'fermo', 'seduto', 0); o4.g.position.set(0, .85, -1.6); this.veic.add(o4.g); this.bcar = cil(me, [0, 0, 0], .05, 1); u.add(this.veic, this.bcar);
    const dr = mk('drone'); dr.add(box(sc, [0, .28, 0], [.34, .1, .34])); for (const x of [-1, 1]) for (const z of [-1, 1]) dr.add(box(sc, [x * .22, .3, z * .22], [.06, .04, .4], { ry: x * z * .78 }), cil(M('#9fb3bf'), [x * .38, .35, z * .38], .24, .012)); this.drone = dr;
  }
  prepara(S) { // ricostruisce solo ciò che è cambiato
    this.S = S; const D = (g, L) => { g.clear(); L.forEach(x => g.add(x)); };
    if (this.id.a !== S.amb) { this.id.a = S.amb; this.mondo.traverse(o => o.geometry && !Object.values(G).includes(o.geometry) && o.geometry.dispose()); D(this.mondo, [COSTR[S.amb](rnd(4711))]); const e = S.amb === 'diga', c = this.sole.shadow.camera, q = e ? 42 : 15; Object.assign(c, { left: -q, right: q, top: q, bottom: -q, far: e ? 180 : 90 }); c.updateProjectionMatrix(); this.orb.az = e ? .95 : 2.35; this.orb.d = e ? 24 : 11; this.orb.el = e ? .42 : .62; this.pia.m = e ? 26 : S.amb === 'stanza' ? 5 : 11; }
    const f = JSON.stringify(S.sogg.map(s => [s.id, s.colore, s.comp])); if (f !== this.id.f) { this.id.f = f; this.F.clear(); D(this.gente, S.sogg.map(s => { const F = figura(s.comp ? '#8d7f66' : s.colore, s.comp); F.om = mesh(G.disco, this.mOm ||= { luce: new T.MeshBasicMaterial({ visible: false }), neutro: new T.MeshBasicMaterial({ color: 0, transparent: true, opacity: .28, depthWrite: false }) }, [0, .012, 0], [.36, 1, .3], { ombra: false }); F.g.add(F.om); F.g.add(F.pi = pillola(s.comp ? '#8d7f66' : s.colore, matcap)); this.F.set(s.id, F); return F.g; })); }
    const o = JSON.stringify([S.ogg, S.amb]); if (o !== this.id.o) { this.id.o = o; D(this.cose, S.ogg.map(p => { const g = oggetto(p); g.position.set(p.x, AMB[S.amb].g(p.x, p.z) + (p.y || 0), p.z); g.rotation.y = p.rot * Math.PI / 180; return g; })); }
    const l = JSON.stringify([S.luci, S.sogg.map(s => s.keys), S.amb]); if (l !== this.id.l) {
      this.id.l = l; const L = []; this.lum = []; for (const x of S.luci) { const c = x.colore ? new T.Color(x.colore) : kelvin(x.K), y = AMB[S.amb].g(x.x, x.z) + x.y, sp = x.tipo === 'faro' || x.tipo === 'pannello', w = sp ? new T.SpotLight(c, 0, 0, x.tipo === 'faro' ? .42 : 1.05, x.tipo === 'faro' ? .35 : 1, 2) : new T.PointLight(c, 0, 0, 2); w.position.set(x.x, y, x.z); const pot = Math.pow(x.pot / 50, 2) * (sp ? 38 : 9); if (sp) { w.target.position.set(...miraLuce(S, x)); L.push(w.target); if (x.tipo === 'faro') { w.castShadow = true; w.shadow.mapSize.set(1024, 1024); w.shadow.bias = -.002; } } L.push(w); this.lum.push([w, pot]); const e = M('#ffffff', { e: '#' + c.getHexString(), tinta: 1 }), cor = new T.Group(); cor.position.copy(w.position); if (x.tipo === 'neon') cor.add(cil(e, [0, 0, 0], .025, 1.2, { rz: Math.PI / 2, ombra: false })); else if (x.tipo === 'lampada') cor.add(mesh(G.sfe, e, [0, 0, 0], [.09, .09, .09], { ombra: false })); else { cor.lookAt(w.target.position); cor.add(box(e, [0, 0, .02], x.tipo === 'faro' ? [.25, .25, .02] : [1.1, .8, .02], { ombra: false }), box(M('#22282c'), [0, 0, -.06], x.tipo === 'faro' ? [.3, .3, .2] : [1.16, .86, .08], { ombra: false }), cil(M('#3a4348'), [0, 0, -.1], .018, .001)); cor.userData.solo = 1; const st = cil(M('#3a4348'), [x.x, y - x.y / 2, x.z], .02, x.y, { ombra: false }); st.userData.solo = 1; L.push(st); } L.push(cor); } D(this.lampade, L);
    }
    const p = JSON.stringify([S.cam, S.sogg.map(s => s.keys), S.amb, S.dur]); if (p !== this.id.p) { this.id.p = p; this.per.traverse(o => o.geometry?.type === 'TubeGeometry' && o.geometry.dispose()); this.per.clear(); const S0 = { ...S, trem: 0 }, m = M('#ff8a4c', { e: '#ff6a2b' }); if (S.cam.length > 1) { const P = []; for (let i = 0; i <= 90; i++) P.push(new T.Vector3(...cam(S0, i / 90 * S.dur).p)); if (P[0].distanceTo(P[90]) > .05 || P[0].distanceTo(P[45]) > .05) { const x = new T.Mesh(new T.TubeGeometry(new T.CatmullRomCurve3(P), 180, .028, 6), m.luce); x.userData.m = m; this.per.add(x); } } for (const k of S.cam) this.per.add(mesh(G.sfe, m, k.p, [.11, .11, .11], { ombra: false })); }
    this.g = giorno(S);
  }
  anima(t) {
    const S = this.S, c = this.k = cam(S, t); this.t = t;
    for (const s of S.sogg) { const F = this.F.get(s.id), p = sPos(S, s, t), [a, v] = sMoto(S, s, t); posa(F, s.h, t, sStrada(S, s, t), s.azione, s.posa, v, s.keys[0].z * 3, s.volta ? ss(s.volta[0], s.volta[0] + .35, t) * (1 - ss(s.volta[1] - .35, s.volta[1], t)) : 0); F.g.position.set(...p); F.g.rotation.y = a; posaPillola(F.pi, s, v, sStrada(S, s, t)); }
    const p = c.p; this.c.position.set(...p); this.c.rotation.set(c.pit, c.yaw, c.roll); this.mac.position.set(...p); this.mac.rotation.set(c.pit, c.yaw, c.roll, 'YXZ');
    this.c.fov = vfov(S, c.mm); this.c.aspect = area(S)[0] * S.ana / area(S)[1]; this.c.updateProjectionMatrix(); this.c.updateMatrixWorld();
    const d = Math.min(c.foc, 9), h = Math.tan(this.c.fov * Math.PI / 360) * d, w = h * this.c.aspect, q = this.cono.geometry.attributes.position; q.setXYZ(0, ...p); [[-w, h], [w, h], [w, -h], [-w, -h]].forEach(([x, y], i) => { V.set(x, y, -d).applyMatrix4(this.c.matrixWorld); q.setXYZ(i + 1, V.x, V.y, V.z); }); q.needsUpdate = true;
    this.mondo.children[0]?.userData.anima?.(t, S); this.zf = S.meteo === 'sabbia' ? fronte(S, t) : -999; const mu = this.muro.material.uniforms; mu.t.value = t; mu.zf.value = this.zf; mu.xc.value = 0;
    this.supporto(c, t);
  }
  supporto(c, t) {
    const S = this.S, E = AMB[S.amb], [x, y, z] = c.p, g = E.g(x, z), dir = [-Math.sin(c.yaw), -Math.cos(c.yaw)]; for (const k in this.rig) this.rig[k].visible = k === c.sup;
    if (c.sup === 'treppiede') this.gambe.forEach((m, i) => { const a = c.yaw + i * 2.094, X = x + Math.sin(a) * .5, Z = z + Math.cos(a) * .5; tendi(m, [x, y - .2, z], [X, E.g(X, Z), Z]); });
    else if (c.sup === 'mano' || c.sup === 'steadicam') { const F = c.sup === 'mano' ? this.op : this.op2, k = c.sup === 'mano' ? .42 : .75, X = x - dir[0] * k, Z = z - dir[1] * k; const cu = y - g < 1.05; posa(F, 1.75, t, this.strada(t), 'cammina', cu ? 'ginocchio' : 'piedi', cu ? 0 : c.vel); F.br.forEach(([a, b]) => { a.rotation.x = -1.15; b.rotation.x = -.9; }); F.g.position.set(X, E.x < 7 ? E.g(cl(X, -E.x, E.x), Z) : E.g(X, Z), Z); F.g.rotation.y = c.yaw + Math.PI; if (c.sup === 'steadicam') tendi(this.op2b, [x, y - .15, z], [x, Math.max(g + .3, y - .85), z]); }
    else if (c.sup === 'dolly') { const K = S.cam, a = K[c.i].p, b = (K[c.i + 1] || K[c.i]).p, an = Math.atan2(b[0] - a[0], b[2] - a[2]), l = Math.hypot(b[0] - a[0], b[2] - a[2]); this.carr.position.set(x, g, z); this.carr.rotation.y = an; tendi(this.col, [x, g + .2, z], [x, y - .15, z]); this.bin.visible = l > .1; this.bin.position.set((a[0] + b[0]) / 2, g, (a[2] + b[2]) / 2); this.bin.rotation.y = an; this.bin.scale.z = l + 1.6; }
    else if (c.sup === 'gru') { const b = baseGru(S, c.i), P = [b[0], b[1] + 2, b[2]], A = [x, y + .65, z], n = [P[0] * 1.22 - A[0] * .22, P[1] * 1.22 - A[1] * .22, P[2] * 1.22 - A[2] * .22]; this.furg.position.set(...b); this.furg.rotation.y = S.amb === 'trincea' ? 0 : Math.atan2(P[0] - x, P[2] - z); tendi(this.braccio, n, A); this.contr.position.set(...n); tendi(this.sosp, A, [x, y + .15, z]); }
    else if (c.sup === 'car') { const o = S.sogg.find(s => s.id === c.s), q = o ? sPos(S, o, t) : [0, 0, 0], m = o ? sMoto(S, o, t)[0] : 0, dx = x - q[0], dz = z - q[2], l = Math.hypot(dx, dz) || 1, X = x + dx / l * 1.7, Z = z + dz / l * 1.7; this.veic.position.set(X, E.g(X, Z), Z); this.veic.rotation.y = m; tendi(this.bcar, [X, E.g(X, Z) + 1.35, Z], [x, y, z]); }
    else this.drone.position.set(x, y, z);
  }
  strada(t) { let d = 0, a = cam({ ...this.S, trem: 0 }, 0).p; if (this.id.s !== this.id.p) { this.id.s = this.id.p; this.ds = [0]; for (let i = 1; i <= 150; i++) { const b = cam({ ...this.S, trem: 0 }, i / 150 * this.S.dur).p; d += Math.hypot(b[0] - a[0], b[2] - a[2]); this.ds.push(d); a = b; } } const f = cl(t / this.S.dur * 150, 0, 149.99), i = f | 0; return this.ds[i] + (this.ds[i + 1] - this.ds[i]) * (f - i); }
  modo(m, st) { // 'set' | 'luce' | 'neutro'; st: stile del playblast
    for (const F of this.F.values()) { F.g.visible = st !== 'vuoto'; F.co.visible = st !== 'pillole'; F.pi.visible = st === 'pillole'; }
    const g = this.g, neu = m === 'neutro', set = m === 'set'; this.sc.traverse(o => { const u = o.userData.m; if (u) o.material = neu ? u.neutro : u.luce; if (o.userData.solo) o.visible = set; if (o.userData.chioma) o.visible = !set; if (o.userData.lato) o.visible = !set || (this.vs.position.x - o.userData.lato) * Math.sign(o.userData.lato) < 0; }); this.troupe.visible = set; this.lampade.visible = !neu; this.cupola.visible = m === 'luce'; this.acqua.visible = m === 'luce' && (S => S === 'pioggia' || S === 'neve' || S === 'sabbia')(this.S.meteo) && !AMB[this.S.amb].top && !AMB[this.S.amb].notteSempre;
    const f = this.sc.fog; if (m === 'luce') { this.vicino = this.S.meteo === 'sabbia' ? ss(75, 12, this.c.position.z - this.zf) : 0; f.density = dentro(this.S.amb) ? (this.S.meteo === 'nebbia' ? .03 : 0) : g.fog + this.vicino * .02; f.color.copy(g.hor); this.sole.color.copy(g.sole); this.sole.intensity = g.int; this.cielo.color.copy(g.top).lerp(g.hor, .5); this.cielo.groundColor.copy(g.hor).multiplyScalar(.4); if (AMB[this.S.amb].chiuso) { this.cielo.color.set('#d5dbe4'); this.cielo.groundColor.set('#77716a'); } else if (AMB[this.S.amb].notteSempre) { this.cielo.color.set('#8d97a8'); this.cielo.groundColor.set('#6f6d69'); } else if (g.notte) { this.cielo.color.set('#7d97c8'); this.cielo.groundColor.set('#39435a'); } /* chiaro di luna: chi è in scena si deve leggere */ this.cielo.intensity = g.amb * (dentro(this.S.amb) ? (g.notte ? .9 : AMB[this.S.amb].chiuso ? .5 : AMB[this.S.amb].en ? 1.1 : .45) : 1.35); this.lum.forEach(([l, p]) => l.intensity = p); } else { f.density = 0; this.sole.color.set('#fff6e8'); this.sole.intensity = 2.6; this.cielo.color.set('#ffffff'); this.cielo.groundColor.set('#8d9a94'); this.cielo.intensity = 2.1; if (this.S.amb === 'studio' || this.S.amb === 'deserto') { this.sole.intensity = 1.5; this.cielo.intensity = 1.1; } this.lum.forEach(([l, p]) => l.intensity = p * .12); }
    const mu = this.muro, vz = set ? this.vs.position.z : this.c.position.z; mu.visible = this.S.meteo === 'sabbia' && !AMB[this.S.amb].top && vz > this.zf + 14; if (mu.visible) { const u = mu.material.uniforms; u.sole.value.copy(g.dir); u.hor.value.copy(g.hor); u.foschia.value = m === 'luce' ? .0011 : 0; if (neu) { u.chi.value.set('#c9c5bf'); u.scu.value.set('#55514c'); } else { u.chi.value.set('#b87f4c').multiplyScalar(set ? 1 : .55 + g.int * .2); u.scu.value.set('#331d11').multiplyScalar(set ? 1 : .5 + g.int * .1); } }
    const pv = this.mondo.children[0]?.userData.polvere; if (pv) pv.uniforms.c.value.set(neu ? '#aaa59e' : '#b58a5e').multiplyScalar(m === 'luce' ? .45 + g.int * .17 : 1);
    this.sc.background = m === 'luce' ? null : (this.bg ||= { set: new T.Color('#20263a'), neutro: new T.Color('#b9c0c6') })[m];
  }
  ombre() { const k = this.k, p = mira(this.S, this.S.cam[k.i], this.t), x = Math.round((p[0] + k.p[0]) / 2), z = Math.round((p[2] + k.p[2]) / 2); this.sole.target.position.set(x, 0, z); this.sole.position.copy(this.g.dir).multiplyScalar(45).add(this.sole.target.position); this.r.shadowMap.needsUpdate = true; }
  // rettangolo in pixel del dispositivo, origine in basso a sinistra
  area(x, y, w, h) { const d = this.r.getPixelRatio(); this.r.setViewport(x / d, y / d, w / d, h / d); this.r.setScissor(x / d, y / d, w / d, h / d); }
  mirino(x, y, w, h, aspetto) {
    const r = this.r, S = this.S; if (Object.hasOwn(STILI, aspetto)) return disegna(this, x, y, w, h, aspetto); this.modo(aspetto); if (aspetto === 'neutro') { this.area(x, y, w, h); r.clear(); r.render(this.sc, this.c); return; }
    w = Math.round(w); h = Math.round(h); if (!this.rt || this.rt.width !== w || this.rt.height !== h) { this.rt?.dispose(); this.rt = new T.WebGLRenderTarget(w, h, { type: T.HalfFloatType, samples: 4, generateMipmaps: true, minFilter: T.LinearMipmapLinearFilter, magFilter: T.LinearFilter, depthTexture: new T.DepthTexture(w, h, T.UnsignedIntType) }); }
    const g = this.g, U = this.cupola.material.uniforms, u = this.post.uniforms, k = this.k; U.a.value.copy(g.top); U.b.value.copy(g.hor); U.s.value.copy(g.sole).multiplyScalar(g.notte ? .15 : S.meteo === 'sereno' ? 1 : .25); U.d.value.copy(g.dir); this.cupola.position.copy(this.c.position); const a = this.acqua.material.uniforms; a.t.value = this.t; a.c.value.copy(this.c.position); a.n.value = S.meteo === 'neve' ? 1 : 0; a.w.value = S.meteo === 'sabbia' ? 1 : 0; a.k.value.copy(g.hor).multiplyScalar(1.4);
    r.setRenderTarget(this.rt); r.clear(); r.render(this.sc, this.c); r.setRenderTarget(null); this.area(x, y, w, h);
    const F = k.mm, kc = F * F / (S.T * (k.foc * 1000 - F)) / area(S)[1] * h / 2; u.tC.value = this.rt.texture; u.tD.value = this.rt.depthTexture; u.nr.value = .05; u.fr.value = 500; u.foc.value = k.foc; u.kc.value = kc; u.mx.value = Math.min(kc * Math.max(1, k.foc / 1.2), h * .034); u.res.value.set(w, h); u.ana.value = Math.sqrt(S.ana); u.es.value = g.esp * Math.pow(2, stop(S) - (S.base ?? 0)); u.diff.value = S.filtri.diff; u.grad.value = S.filtri.grad; u.pola.value = S.filtri.pola; u.tinta.value = S.filtri.tinta * .8; { const f = effetti(S), n = { velo: 'velo', nero: 'nero', bordi: 'bordi', stella: 'stella', stF: 'stellaF', pris: 'prisma', dopp: 'doppia', satu: 'saturo', cont: 'contrasto', bito: 'bitono', monF: 'monoF', gran: 'grana', vig: 'vigna' }, w3 = { alo: 'alone', stri: 'striscia', colr: 'colore', sop: 'sopra', sot: 'sotto', mon: 'mono' }; for (const k in n) u[k].value = f[n[k]]; for (const k in w3) u[k].value.set(...f[w3[k]]); u.tt.value = Math.floor(this.t * S.fps) % 997; }
    r.render(this.ps, this.pc);
  }
  // pianta dall'alto, da chiamare dopo vista(): m = metri dal centro al bordo alto
  pianta(x, y, w, h) {
    const a = this.pia, k = this.k.p, s = mira(this.S, this.S.cam[this.k.i], this.t), v = this.va, X = (k[0] + s[0]) / 2 + a.dx, Z = (k[2] + s[2]) / 2 + a.dz; a.x = X; a.z = Z; v.top = a.m; v.bottom = -a.m; v.right = a.m * w / h; v.left = -v.right; v.position.set(X, 200, Z); v.lookAt(X, 0, Z); v.updateProjectionMatrix(); v.updateMatrixWorld();
    this.troupe.visible = false; this.area(x, y, w, h); this.r.clear(); this.r.render(this.sc, v); this.troupe.visible = true;
  }
  eventi() { // cosa succede nella scena, per la timeline
    const S = this.S, L = []; if (S.amb === 'diga') { const p = passaggio(S), a = Math.max(0, p(-85) + 1.3), b = Math.min(S.dur, p(-1) + 1.4); if (b > a) L.push([a, b, 'La diga crolla', 'cr']); }
    if (S.meteo === 'sabbia') { const s = S.sogg.find(q => !q.comp) || { keys: [{ x: 0, z: 0 }], azione: 'fermo' }, d = t => Math.max(0, Math.round((sPos(S, s, t)[2] - fronte(S, t)) / 5) * 5); L.push([0, S.dur, `Tormenta: da ${d(0)} m a ${d(S.dur)} m da lui`, 'to']); } return L;
  }
  vista(x, y, w, h, sel) {
    this.modo('set'); const o = this.orb, v = this.vs; v.aspect = w / h; v.fov = w < h ? 50 : 38; const p = mira(this.S, this.S.cam[this.k.i], this.t); V.set((p[0] + this.k.p[0]) / 2, Math.min((p[1] + this.k.p[1]) / 2, 3) * .7, (p[2] + this.k.p[2]) / 2); if (this.fermo) V.copy(this.tg); else this.tg.lerp(V, this.subito ? 1 : .12); this.subito = 0; W.copy(this.tg).add(o.pan); v.position.set(W.x + Math.sin(o.az) * Math.cos(o.el) * o.d, W.y + Math.sin(o.el) * o.d, W.z + Math.cos(o.az) * Math.cos(o.el) * o.d); const s = this.S; if (AMB[s.amb].g(v.position.x, v.position.z) + .3 > v.position.y) v.position.y = AMB[s.amb].g(v.position.x, v.position.z) + .3; v.lookAt(W); v.updateProjectionMatrix(); v.updateMatrixWorld();
    this.anello.visible = !!sel; if (sel) this.anello.position.set(sel[0], sel[1] + .03, sel[2]); this.area(x, y, w, h); this.r.clear(); this.r.render(this.sc, v); this.anello.visible = false;
  }
}
export { avvisi };
