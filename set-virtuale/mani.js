// Mani snodate e braccia che cercano la presa: palmo, indice, altre tre dita, pollice.
// Misure per una persona di 1,75 m. La mano è costruita per il lato destro (s = -1, x negativo); la sinistra è la stessa, specchiata.
// Assi della mano: -y verso le dita, +z verso il pollice, +x fuori dal palmo.
import * as T from 'three';
const PALMO = .092, R = .0112, F1 = .046, F2 = .031, SPESSO = .0135, SU = .28, GIU = .255, GIU_ASSE = new T.Vector3(0, -1, 0), geo = {};
/** Una geometria sola da più pezzi { g, p, s, q }. */
function fondi(pezzi) {
  const P = [], N = [], I = [], m = new T.Matrix4(), v = new T.Vector3(), n3 = new T.Matrix3(); let k = 0;
  for (const { g, p, s, q } of pezzi) { m.compose(new T.Vector3(...p), q || new T.Quaternion(), new T.Vector3(...s)); n3.getNormalMatrix(m); const a = g.attributes.position, b = g.attributes.normal; for (let i = 0; i < a.count; i++) { v.fromBufferAttribute(a, i).applyMatrix4(m); P.push(v.x, v.y, v.z); v.fromBufferAttribute(b, i).applyMatrix3(n3).normalize(); N.push(v.x, v.y, v.z); } for (const i of g.index.array) I.push(i + k); k += a.count; }
  const o = new T.BufferGeometry(); o.setAttribute('position', new T.Float32BufferAttribute(P, 3)); o.setAttribute('normal', new T.Float32BufferAttribute(N, 3)); o.setIndex(I); return o;
}
function forme() {
  if (geo.palmo) return geo; const cap = new T.CapsuleGeometry(1, 1, 3, 8), sfe = new T.SphereGeometry(1, 12, 8), dito = (z, l, r = R, y = 0) => { const h = l + r * 1.2; return { g: cap, p: [0, y - l / 2, z], s: [r, h / 3, r] }; };
  const Z = [.0345, .0118, -.0112, -.0335], ossa = Z.map((z, i) => { const a = new T.Vector3(0, -.004, z * .62), b = new T.Vector3(0, -PALMO + (i === 3 ? .008 : 0), z), d = b.clone().sub(a), l = d.length(); return { g: cap, p: a.add(b).multiplyScalar(.5).toArray(), s: [SPESSO, (l + .024) / 3, .0138], q: new T.Quaternion().setFromUnitVectors(GIU_ASSE, d.normalize()) }; });
  geo.palmo = fondi([...ossa, { g: sfe, p: [.006, -.036, .029], s: [.0145, .034, .017] }, { g: sfe, p: [.003, -.04, -.026], s: [.0135, .036, .015] }, { g: sfe, p: [0, .004, 0], s: [.023, .028, .029] }]);
  geo.i = [F1, F2, .024].map(l => fondi([dito(Z[0], l)])); geo.a = [[F1, F1, F1 * .94], [F2, F2, F2 * .94], [.027, .024, .018]].map(L => fondi(L.map((l, i) => dito(Z[i + 1], l, i === 2 ? R * .9 : R))));
  geo.p = [.046, .034].map((l, i) => fondi([dito(0, l, i ? R * 1.08 : R * 1.2)])); // pollice
  // mano semplice per le comparse: tutta in un pezzo, appena piegata
  const q = a => new T.Quaternion().setFromAxisAngle(new T.Vector3(0, 0, 1), a); geo.semplice = fondi([{ g: geo.palmo, p: [0, 0, 0], s: [1, 1, 1] }, ...[geo.i, geo.a].flatMap(L => { let p = [0, -PALMO, 0], a = 0; return L.map((g, i) => { a += [.35, .4, .25][i]; const o = { g, p: [...p], s: [1, 1, 1], q: q(a) }, l = [F1, F2, 0][i]; p = [p[0] + Math.sin(a) * l, p[1] - Math.cos(a) * l, 0]; return o; }); }), { g: geo.p[0], p: [.008, -.03, .034], s: [1, 1.5, 1], q: new T.Quaternion().setFromUnitVectors(GIU_ASSE, new T.Vector3(.35, -.85, .3).normalize()) }]);
  return geo;
}
/** Mano da agganciare al polso. `mesh` e `m` arrivano da scena.js. */
export function mano(mesh, m, s, semplice) {
  const G = forme(), g = new T.Group(), k = new T.Group(); g.position.y = -GIU; k.scale.x = -s; g.add(k); const H = { g, dita: [], pol: [] };
  if (semplice) { k.add(mesh(G.semplice, m, [0, 0, 0])); return H; }
  k.add(mesh(G.palmo, m, [0, 0, 0])); for (const L of [G.i, G.a]) { let su = k; H.dita.push(L.map((x, i) => { const p = new T.Group(); p.position.y = [-PALMO, -F1, -F2][i]; p.add(mesh(x, m, [0, 0, 0])); su.add(p); return su = p; })); }
  const a = new T.Group(), b = new T.Group(); a.position.set(.01, -.03, .034); a.add(mesh(G.p[0], m, [0, 0, 0])); b.position.y = -.046; b.add(mesh(G.p[1], m, [0, 0, 0])); k.add(a, b); H.pol = [a, b]; return H;
}
/** Ossa della mano per lo stile Scheletro: chiama osso(gruppo, da, a) e nodo(gruppo, punto). */
export function dita(H, osso, nodo) {
  const k = H.g.children[0], Z = [.0345, .0118, -.0112, -.0335], C = [0, 0, 0]; if (!H.dita.length) { osso(k, C, [.02, -.17, 0]); return; }
  for (const z of Z) osso(k, C, [0, -PALMO, z]);
  H.dita.forEach((L, i) => L.forEach((g, j) => { for (const z of i ? Z.slice(1) : [Z[0]]) { osso(g, [0, 0, z], [0, -[F1, F2, .024][j], z]); nodo(g, [0, 0, z]); } }));
  const [a, b] = H.pol; osso(k, C, a.position.toArray()); osso(a, C, [0, -.046, 0]); osso(b, C, [0, -.034, 0]); nodo(a, C); nodo(b, C);
}
const giro = new Map();
/** Piega delle dita perché ogni falange tocchi una barra di raggio r, e punti del pollice che la chiude dall'altra parte. */
function avvolgi(r) {
  r = Math.round(Math.min(.045, Math.max(.008, r)) * 500) / 500; if (giro.has(r)) return giro.get(r);
  const cx = SPESSO + r, cy = PALMO - .012, D = r + R * .92; let px = 0, py = PALMO, a = 0; const A = [];
  for (const l of [F1, F2, .024]) { const x = cx - px, y = cy - py, d = Math.hypot(x, y); let b = Math.atan2(x, y) - Math.asin(Math.min(1, D / d)); while (b < a - .2) b += Math.PI * 2; b = Math.min(Math.max(b, a + .1), a + 1.75); A.push(b - a); a = b; px += Math.sin(a) * l; py += Math.cos(a) * l; }
  // il pollice passa sotto la barra e si chiude sull'indice
  const base = [.01, .03, .034], q = D + .004, p1 = [cx + Math.sin(-.15) * 0 + q * .62, cy - q * .82, .034], p2 = [cx + q * 1.12, cy + q * .1 + .012, .022], v = (a, b) => new T.Vector3(b[0] - a[0], -(b[1] - a[1]), b[2] - a[2]).normalize();
  const o = { A, n: cx, f: cy, pol: [v(base, p1), v(p1, p2)] }; giro.set(r, o); return o;
}
const q1 = new T.Quaternion(), q2 = new T.Quaternion(), v1 = new T.Vector3();
/** Chiude la mano: 0 aperta, 1 pugno; `w` quanto stringe la barra di raggio r. */
export function chiudi(H, altre, indice, w = 0, r = .02) {
  if (!H.dita.length) return; const B = w > 0 ? avvolgi(r) : null;
  H.dita.forEach((L, i) => { const c = i ? altre : indice; L.forEach((g, j) => { const a = .06 + c * [1.35, 1.7, 1.15][j]; g.rotation.z = B ? a + (B.A[j] - a) * w : a; }); });
  const c = altre, d1 = v1.set(.32 + c * .42, -.8 + c * .28, .5 - c * .5).normalize(); q1.setFromUnitVectors(GIU_ASSE, d1); if (B) q1.slerp(q2.setFromUnitVectors(GIU_ASSE, B.pol[0]), w); H.pol[0].quaternion.copy(q1);
  // il secondo pezzo del pollice parte dalla punta del primo
  H.pol[1].position.set(0, -.046, 0).applyQuaternion(q1).add(H.pol[0].position); const d2 = v1.set(.2 + c * .1, -.95 + c * .62, .25 - c * 1.05).normalize(); q1.setFromUnitVectors(GIU_ASSE, d2); if (B) q1.slerp(q2.setFromUnitVectors(GIU_ASSE, B.pol[1]), w); H.pol[1].quaternion.copy(q1);
}
/** Punto di una linea spezzata più vicino a c, poi il punto a `d` metri lungo la linea. */
export function vicino(L, c) {
  let m = 1e9, s = 0, S = 0; for (let i = 1; i < L.length; i++) { const a = L[i - 1], b = L[i], d = [0, 1, 2].map(j => b[j] - a[j]), l = Math.hypot(...d), u = Math.min(1, Math.max(0, d.reduce((q, x, j) => q + x * (c[j] - a[j]), 0) / (l * l || 1))), e = Math.hypot(...[0, 1, 2].map(j => a[j] + d[j] * u - c[j])); if (e < m) { m = e; s = S + l * u; } S += l; }
  return { d: m, s, tot: S };
}
export function lungo(L, s) { for (let i = 1; i < L.length; i++) { const a = L[i - 1], b = L[i], l = Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]); if (s <= l || i === L.length - 1) return { p: new T.Vector3(...a).lerp(new T.Vector3(...b), l ? s / l : 0), r: new T.Vector3(b[0] - a[0], b[1] - a[1], b[2] - a[2]).normalize() }; s -= l; } }
const X = new T.Vector3(), Y = new T.Vector3(), Z = new T.Vector3(), mm = new T.Matrix4(), inv = new T.Matrix4(), ig = new T.Matrix4();
const base = (x, y, z) => new T.Quaternion().setFromRotationMatrix(mm.makeBasis(x, y, z));
/** Porta la mano i (0 destra, 1 sinistra) sulla barra che passa per P con direzione r (coordinate del mondo). Restituisce quanto manca, in metri. */
export function afferra(F, i, P, r, raggio, w) {
  const s = i ? 1 : -1, k = F.g.scale.x, [c1, d] = F.br[i], H = F.ma[i], q = raggio / k, B = avvolgi(q); inv.copy(F.bu.matrixWorld).invert(); ig.copy(F.g.matrixWorld).invert();
  const p = P.clone().applyMatrix4(inv), asse = r.clone().transformDirection(inv), S = c1.position, polo = new T.Vector3(s * .6, -1, -.4), verso = r.clone().transformDirection(ig).dot(v1.set(-s * .35, .94, 0)) < 0 ? -1 : 1, zt = asse.multiplyScalar(verso);
  const E = new T.Vector3(S.x + s * .05, S.y - .24, S.z + .06), W = new T.Vector3(), f = new T.Vector3(), n = new T.Vector3(), u = new T.Vector3(), pe = new T.Vector3(); let manca = 0;
  for (let g = 0; g < 6; g++) {
    f.copy(p).sub(E); f.addScaledVector(zt, -f.dot(zt)); if (f.lengthSq() < 1e-5) f.set(0, 0, 1).addScaledVector(zt, -zt.z); f.normalize(); n.crossVectors(f, zt).multiplyScalar(s); // fuori dal palmo
    W.copy(p).addScaledVector(f, -B.f).addScaledVector(n, -B.n); u.copy(W).sub(S); const D = u.length(), mx = (SU + GIU) * .985, l = Math.min(D, mx); manca = Math.max(0, D - mx); u.multiplyScalar(1 / D); const ca = (SU * SU + l * l - GIU * GIU) / (2 * SU * l), sa = Math.sqrt(Math.max(0, 1 - ca * ca)); pe.copy(polo).addScaledVector(u, -polo.dot(u)).normalize(); E.copy(S).addScaledVector(u, SU * ca).addScaledVector(pe, SU * sa); W.copy(S).addScaledVector(u, l);
  }
  w *= 1 - Math.min(1, manca / .1); if (w <= 0) return manca;
  Y.copy(S).sub(E).normalize(); const av = W.clone().sub(E).normalize(); Z.copy(av).addScaledVector(Y, -av.dot(Y)); if (Z.lengthSq() < 1e-6) Z.copy(pe).negate(); Z.normalize(); X.crossVectors(Y, Z); const Q1 = base(X, Y, Z), th = Math.acos(Math.min(1, Math.max(-1, -av.dot(Y)))), Q2 = new T.Quaternion().setFromAxisAngle(v1.set(1, 0, 0), -th);
  const Qh = base(n.clone().multiplyScalar(-s), f.clone().negate(), zt), Ql = Q1.clone().multiply(Q2).invert().multiply(Qh);
  c1.quaternion.slerp(Q1, w); d.quaternion.slerp(Q2, w); H.g.quaternion.slerp(Ql, w); H.w = w; H.r = q; return manca;
}
