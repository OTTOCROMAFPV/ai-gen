// Stile «Scheletro»: ossa e giunti agganciati allo stesso manichino, quindi seguono pose, gesti e prese.
// Misure per una persona di 1,75 m, come in scena.js. Il lato sinistro è più chiaro, così si legge da che parte è girata.
import * as T from 'three';
import { dita } from './mani.js';
const SU = new T.Vector3(0, 1, 0), geo = {}, mat = new Map();
const tinta = (c, bianco) => { const n = c + bianco; if (!mat.has(n)) { const k = new T.Color(c), h = k.getHSL({}); k.setHSL(h.h, Math.max(.75, h.s), Math.min(.62, Math.max(.45, h.l))).lerp(new T.Color('#fff'), bianco); mat.set(n, new T.MeshBasicMaterial({ color: k })); } return mat.get(n); };
/** Costruisce le ossa di una figura (una volta sola) e restituisce l'elenco dei pezzi. */
export function ossa(F, colore) {
  const L = [], sf = geo.s ||= new T.SphereGeometry(1, 14, 10), D = tinta(colore, 0), S = tinta(colore, .42), N = tinta(colore, .6);
  const pezzo = (su, m, r) => { const x = new T.Mesh(sf, m); x.userData.m = { neutro: m, luce: m }; x.raycast = () => {}; x.userData.r = r; su.add(x); L.push(x); return x; };
  const osso = (su, a, b, m, r = .026) => { const A = new T.Vector3(...a), d = new T.Vector3(...b).sub(A), l = d.length(), x = pezzo(su, m, r); x.position.copy(A).addScaledVector(d, .5); x.quaternion.setFromUnitVectors(SU, d.divideScalar(l)); x.userData.l = l / 2; };
  const nodo = (su, p, r = .033, m = N) => { pezzo(su, m, r).position.set(...p); };
  const { co, bu, te } = F, C = [0, 0, 0];
  osso(co, C, [-.095, 0, 0], D); osso(co, C, [.095, 0, 0], S); nodo(co, C); osso(bu, C, [0, .28, 0], D); osso(bu, [0, .28, 0], [0, .55, 0], D); nodo(bu, [0, .28, 0]); nodo(bu, [0, .55, 0]);
  osso(bu, [0, .55, 0], [-.205, .53, 0], D); osso(bu, [0, .55, 0], [.205, .53, 0], S);
  osso(te, [0, -.07, 0], [0, .1, 0], D); const testa = pezzo(te, D, .078); testa.position.set(0, .18, 0); testa.userData.l = .108; // cranio con naso e occhi: la punta dice dove guarda
  osso(te, [0, .17, .07], [0, .155, .135], N, .017); nodo(te, [0, .155, .135], .022); nodo(te, [-.034, .205, .068], .017); nodo(te, [.034, .205, .068], .017);
  for (const i of [0, 1]) {
    const m = i ? S : D, [a, b] = F.ga[i], [c, d] = F.br[i], P = [0, -.405, 0];
    osso(a, C, [0, -.43, 0], m, .03); osso(b, C, P, m, .028); osso(b, P, [0, -.43, .16], m, .02); nodo(a, C); nodo(b, C); nodo(b, P, .028); nodo(b, [0, -.43, .16], .02);
    osso(c, C, [0, -.28, 0], m); osso(d, C, [0, -.255, 0], m, .023); nodo(c, C); nodo(d, C, .03); nodo(d, [0, -.255, 0], .022);
    dita(F.ma[i], (su, p, q) => osso(su, p, q, m, .0075), (su, p) => nodo(su, p, .0095));
  }
  return L;
}
/** Da lontano le ossa si ingrossano, per restare leggibili: `minimo` è il raggio minimo in metri. */
export function spessore(L, minimo) { const f = Math.min(3, Math.max(1, minimo / .026)); for (const x of L) { const q = x.userData.r, r = q * (q < .012 ? Math.min(f, 1.5) : q > .05 ? 1 : f); x.scale.set(r, x.userData.l ?? r, r); } }
