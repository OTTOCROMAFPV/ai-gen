// Prompt per Seedance (in inglese) da usare insieme al playblast e alle immagini di personaggi e luogo. Calcolo puro, niente rete.
import * as L from './logica.js';
import { NUOVI } from './luoghi.js';
import { CAMERE, FILTRI, montati } from './corredo.js';
const TAGLI = { CL: 'wide shot', CM: 'medium-wide shot', FI: 'full shot', PA: 'knees-up shot', MF: 'medium shot', PP: 'close-up', DT: 'extreme close-up' };
const SUPP = { treppiede: 'locked-off tripod', mano: 'handheld, light natural shake', steadicam: 'smooth Steadicam', dolly: 'smooth dolly', gru: 'crane', car: 'camera car', drone: 'low, agile drone' };
const POSE = { piedi: 'stands', seduto: 'sits', ginocchio: 'kneels', accovacciato: 'crouches', sdraiato: 'lies down', indica: 'stands and points', conserte: 'stands with arms crossed', braccia: 'raises both arms', cavo: 'holds a taut rope with both hands', aggrappa: 'grips the railing with both hands', guida: 'sits at the wheel, driving', guardia: 'stands in a fighting guard', pugno: 'throws a punch', calcio: 'throws a kick', colpito: 'recoils from the hit', salto: 'hangs in mid-air, jumping', vola: 'flies, body horizontal, arms forward', cade: 'falls backwards' };
const OGG = { tavolo: 'table', sedia: 'chair', letto: 'bed', divano: 'sofa', porta: 'door', muro: 'low wall', auto: 'car', albero: 'tree', roccia: 'rock', lampione: 'street lamp', cassa: 'crate', furgone: 'van', moto: 'motorcycle', statua: 'statue', bottiglia: 'bottle', schermo: 'window', varco: 'open doorway', astronave: 'spaceship', palazzo: 'building', esplosione: 'explosion', volume: 'object' };
const LUCI = { pannello: 'soft panel light', faro: 'hard spotlight', neon: 'neon tube', lampada: 'practical lamp' };
const AMB = {
  trincea: ['a First World War trench', 'wet mud walls, rough timber planks, sandbags', 'muffled distant wind, mud underfoot'],
  strada: ['a city street', 'worn asphalt, sidewalks, real building facades', 'distant traffic, city ambience'],
  vicolo: ['a narrow alley between buildings', 'damp brick and plaster, metal pipes, worn paving', 'quiet alley echo, distant city'],
  stanza: ['a lived-in room', 'painted plaster, wood, fabric', 'quiet room tone'],
  bosco: ['a forest', 'bark, moss, fallen leaves, soft undergrowth', 'leaves in the wind, birds'],
  deserto: ['an open desert', 'fine sand, wind ripples, dry rock', 'dry desert wind'],
  diga: ['a huge concrete dam in a barren desert', 'weathered cracked concrete, rusted railings and lamp posts, dry canyon rock, dusty desert floor', 'desert wind'],
  studio: ['a clean photo studio', 'seamless backdrop, smooth floor', 'quiet studio room tone']
};
for (const [k, v] of Object.entries(NUOVI)) AMB[k] = v.en;
const METEO = { sereno: 'clear sky', coperto: 'overcast sky, soft flat light', nebbia: 'fog that softens the distance', pioggia: 'steady rain, wet surfaces', neve: 'falling snow', uragano: 'hurricane: violent wind, driving horizontal rain, spray, dark storm clouds, hair and clothes whipped by the wind', sabbia: 'a towering wall of sand and dust closing in, airborne grit and haze' };
const COL = { cyan: [60, 196, 232], 'golden yellow': [242, 178, 50], pink: [226, 85, 127], green: [122, 199, 79], purple: [154, 123, 234], orange: [240, 127, 60], red: [215, 40, 40], blue: [50, 90, 220], brown: [120, 75, 45], white: [240, 240, 240], gray: [130, 130, 130], black: [20, 20, 20] };
export const RATIO = { '16:9': '16:9', '9:16': '9:16', '1:1': '1:1', '1.85': '16:9', '2.39': '21:9' };

const colore = h => { const c = [1, 3, 5].map(i => parseInt(String(h).slice(i, i + 2), 16)); return Object.entries(COL).map(([n, v]) => [n, v.reduce((a, x, i) => a + (x - c[i]) ** 2, 0)]).sort((a, b) => a[1] - b[1])[0][0]; };
// Come appaiono le persone in ogni stile del playblast: [nome della figura, che cosa ignorare]. $ = colore.
const FIGURE = { pillole: ['$ striped capsule (white dot = front)', 'capsule bodies, stripes, white dots, gray surfaces'], scheletro: ['$ pose skeleton (nose point = front, paler limbs = left side)', 'bones, joints, skeleton colors, dark gray surfaces'], pillolecol: ['$ striped capsule (white dot = front)', 'capsule bodies, stripes, white dots, flat colors, low-poly shapes'], matita: ['white outlined figure', 'white fills, black outlines, gray surfaces'], inchiostro: ['white outlined figure in the line drawing', 'drawing lines, white fills, floor grid'], fantasmi: ['soft gray ghost silhouette', 'ghost silhouettes, blur, gray surfaces'], vuoto: ['', 'gray surfaces, low-poly shapes'], profondita: ['human silhouette in the depth map', 'grayscale values, flat shading, soft edges'] };
const testo = (v, n) => String(v ?? '').replace(/[\s"]+/g, ' ').trim().slice(0, n);
const frase = v => v && !/[.!?]$/.test(v) ? v + '.' : v;
const codici = v => (Array.isArray(v) ? v : []).filter(x => /^i_[0-9a-f]{16}$/.test(x)).slice(0, 3);
export const VISTE = [['figura intera', 'primo piano del volto', 'un’altra vista'], ['vista principale', 'un’altra vista', 'un’altra vista']];
/** Riferimenti della scena, sempre completi e puliti: { p: { id: { img: [codici], descr } }, luogo: { img, descr }, descr } */
export function rif(S) {
  const r = S.rif || {}, uno = o => ({ img: codici(o?.img), descr: testo(o?.descr, 300) });
  return { p: Object.fromEntries(S.sogg.filter(s => !s.comp).map(s => [s.id, uno(Object.hasOwn(r.p || {}, s.id) ? r.p[s.id] : null)])), luogo: uno(r.luogo), descr: testo(r.descr, 500) };
}
const lato = a => { a = Math.abs(a); return a < 25 ? 'from the front' : a < 65 ? 'from a front three-quarter angle' : a < 115 ? 'in profile' : a < 160 ? 'from a rear three-quarter angle' : 'from behind'; };
const quota = a => a > 6 ? ', high above' : a > 2.6 ? ', slightly above' : a < .8 ? ', low near the ground' : '';
const nomeCosa = g => { const q = testo(g.nome, 28); return q && q !== L.OGG[g.tipo] ? `"${q}"` : OGG[g.tipo]; };
const vista = (S, k) => { const d = L.descrivi(S, k), g = S.ogg.find(o => o.id === k.s); return d.taglio ? `${TAGLI[d.taglio]}${g ? ` of the ${nomeCosa(g)}` : ''} ${lato(d.lato)}${quota(d.alt)}` : 'view of the location'; };
// Da che parte arriva una luce, vista dalla camera all'inizio dell'inquadratura.
const daDove = (c, v) => { const x = v[0] * Math.cos(c.yaw) - v[2] * Math.sin(c.yaw), z = v[0] * Math.sin(c.yaw) + v[2] * Math.cos(c.yaw), a = Math.atan2(x, z) * 57.2958, l = a < 0 ? 'left' : 'right', q = Math.abs(a); return q < 22 ? 'frontal, from the camera side' : q < 68 ? `three-quarter key from camera ${l}` : q < 112 ? `side light from camera ${l}` : q < 158 ? `rim light from behind, camera ${l}` : 'backlight from behind the subject'; };
const sorgente = (S, l) => {
  const c = L.cam({ ...S, trem: 0 }, 0), m = L.miraLuce(S, L.diretta(l) ? l : { s: l.s }), y = L.AMB[S.amb].g(l.x, l.z) + l.y, h = y - m[1], K = l.colore ? `${colore(l.colore)} gel` : `${l.K < 3500 ? 'warm' : l.K < 4600 ? 'warm-neutral' : l.K <= 6500 ? 'daylight' : 'cool blue'} ${Math.round(l.K / 100) * 100}K`;
  return `${LUCI[l.tipo]}, ${K}, ${l.pot < 25 ? 'dim' : l.pot < 60 ? 'medium intensity' : 'strong'}, ${daDove(c, [l.x - m[0], 0, l.z - m[2]])}, ${h > .9 ? 'from above' : h < -.5 ? 'from below' : 'at subject height'}, ${L.diretta(l) && l.m ? `aimed at a point ${posto(S, m, 0)}, ${Math.max(0, l.m[1]).toFixed(1)} m high, ` : ''}${Math.hypot(l.x - m[0], h, l.z - m[2]).toFixed(1)} m away`;
};
// Dove sta un punto nell'immagine e quanto è lontano dalla camera, al tempo t.
const posto = (S, p, t) => {
  const c = L.cam({ ...S, trem: 0 }, t), x = p[0] - c.p[0], z = p[2] - c.p[2], f = -(x * Math.sin(c.yaw) + z * Math.cos(c.yaw)), l = x * Math.cos(c.yaw) - z * Math.sin(c.yaw), m = Math.hypot(x, z).toFixed(1), u = f > .05 ? l / f / Math.tan(L.hfov(S, c.mm) * Math.PI / 360) : 9;
  return f <= .05 ? `behind the camera, ${m} m away` : `${u < -1 ? 'off frame left' : u < -.3 ? 'frame left' : u < .3 ? 'center frame' : u <= 1 ? 'frame right' : 'off frame right'}, ${m} m from camera`;
};
const verso = (S, p, dir, t) => { const c = L.cam({ ...S, trem: 0 }, t), a = Math.atan2(c.p[0] - p[0], c.p[2] - p[2]), d = ((dir - a) * 57.2958 % 360 + 540) % 360 - 180, q = Math.abs(d); return q < 20 ? 'facing the camera' : q > 160 ? 'back to the camera' : `turned ${Math.round(q / 5) * 5}° to camera ${d > 0 ? 'right' : 'left'}`; };
const s1 = t => t.toFixed(1);
const elenca = a => a.length < 2 ? a.join('') : a.slice(0, -1).join(', ') + ' and ' + a.at(-1);

/** o: { aspetto: 'neutro' | 'luce', crollo: [inizio, fine] | null } → { carica: [[tag, cosa, codice immagine]], avvisi, durata, rapporto, testo } */
export function prompt(S, o = {}) {
  const R = rif(S), P = S.sogg.filter(s => !s.comp), extra = S.sogg.length - P.length, A = AMB[S.amb], pil = o.aspetto === 'pillole' || o.aspetto === 'pillolecol', neutro = o.aspetto !== 'luce' && o.aspetto !== 'pillolecol', ST = FIGURE[o.aspetto], dur = Math.max(4, Math.min(30, Math.round(S.dur)));
  let n = 0; const tag = k => Array.from({ length: k }, () => '@Image' + ++n), carica = [o.foglio ? [tag(1)[0], 'il foglio di schizzi di questa scena'] : ['@Video1', 'il playblast di questa scena']], avvisi = [];
  const chi = P.map((s, i) => { const r = R.p[s.id], T = tag(r.img.length), nome = testo(s.nome, 28); T.forEach((t, j) => carica.push([t, `${nome}: ${VISTE[0][j]}`, r.img[j]])); if (!T.length && !r.descr) avvisi.push(`${nome} non ha né immagine né descrizione: Seedance deciderà l’aspetto.`); return { s, r, T, C: `Character ${i + 1}`, nome, col: colore(s.colore) }; });
  const TL = tag(R.luogo.img.length); TL.forEach((t, j) => carica.push([t, `location: ${VISTE[1][j]}`, R.luogo.img[j]]));
  if (S.dur !== dur) avvisi.push(S.dur < 4 ? 'Seedance parte da 4 secondi: allunga la scena.' : `Seedance usa secondi interi: imposta la scena a ${dur} s.`);
  if ((!ST || pil || o.aspetto === 'scheletro') && new Set(chi.map(c => c.col)).size < chi.length) avvisi.push('Due personaggi hanno colori simili: cambiali nella scheda Soggetti, così Seedance non li confonde.');
  const di = s => chi.find(c => c.s.id === s), dove = p => S.amb === 'diga' ? (p[2] < 0 ? ' along the top of the dam' : ' across the open desert floor') : '';
  const fa = (s, t) => { const v = L.sMoto(S, s, t)[1]; const G = L.posaAl(s, t); if (s.azione === 'sposta' || (s.azione !== 'fermo' && G)) return POSE[G] || POSE.piedi; return (v > 4 ? 'sprints' : v > 2 ? 'runs' : v > .15 ? 'walks' : POSE[G || 'piedi']) + (v > .15 ? dove(L.sPos(S, s, t)) : ''); };

  const mappa = o.aspetto === 'vuoto' ? chi.map(c => `not visible in @Video1: add ${c.C} ("${c.nome}") following POSITIONS and TIMELINE${c.T.length ? ', ' + c.T.join(' + ') : ''}`) : ST ? chi.map(c => `${ST[0].replace('$', c.col)}${chi.length > 1 && !pil ? `, ${posto(S, L.sPos(S, c.s, 0), 0)} at the start` : ''} → ${c.C} ("${c.nome}")${c.T.length ? ', ' + c.T.join(' + ') : ', described below'}`) : chi.map(c => `${neutro ? `${c.col} mannequin` : `mannequin in ${c.col}`} → ${c.C} ("${c.nome}")${c.T.length ? ', ' + c.T.join(' + ') : ', described below'}`);
  if (extra) mappa.push(ST ? `${o.aspetto === 'vuoto' ? 'not visible in @Video1: add' : 'all other figures →'} ${extra} background extra${extra > 1 ? 's, each a different real person' : ', a real person'} fitting the location` : extra > 1 ? `${extra} khaki mannequins → background extras, each a different real person fitting the location` : '1 khaki mannequin → a background extra, a real person fitting the location');
  mappa.push(`${neutro ? 'gray set geometry' : 'simple 3D set'} → ${TL.length ? 'the location in ' + TL.join(' + ') : A[0] + ', described below'}`);
  const og = {}; for (const g of S.ogg) { const b = OGG[g.tipo], it = L.OGG[g.tipo], q = testo(g.nome, 28), k = q && q !== it ? `${g.tipo === 'volume' ? 'block' : b} → "${q}"` : `${b} shape → a real ${b}`; og[k] = (og[k] || 0) + 1; }
  for (const [k, q] of Object.entries(og)) mappa.push(k + (q > 1 ? ` (${q} of them)` : ''));
  if (o.crollo) mappa.push('breaking blocks and dust → the dam really collapsing: concrete slabs, rebar, dust plumes');
  if (S.meteo === 'sabbia') mappa.push(o.aspetto === 'inchiostro' || o.aspetto === 'profondita' ? 'not visible in @Video1: add the dark rolling sandstorm front' : 'dark rolling cloud mass → the sandstorm front');

  const rifer = [`@Video1 — ${neutro ? 'an untextured gray 3D previs' : 'a rough 3D previs with simple lighting'}, used only for camera path, framing, blocking, body action and timing. Follow these exactly. Ignore its ${ST ? ST[1] : 'surfaces, flat colors, mannequin bodies, low-poly shapes'} and lighting.`]; if (o.foglio) rifer[0] = '@Image1 — a storyboard contact sheet: numbered line drawings of a 3D previs in reading order, each with its time in seconds. Use it only for the order of the shots, framing, camera side and height, blocking, body action and timing; TIMELINE says what happens between the drawings. Do not render the sheet, its panels, borders, numbers or drawn lines.'; else if (ST) rifer[0] = rifer[0].replace(/an untextured gray 3D previs/, { inchiostro: 'a black and white line drawing of a 3D previs', vuoto: 'an untextured gray 3D previs of the empty set', profondita: 'a depth map (near is white, far is black)', scheletro: 'a pose-skeleton pass over a dark gray 3D previs' }[o.aspetto] || 'an untextured gray 3D previs').replace('body action and timing', { pillole: 'facing direction and timing', pillolecol: 'facing direction and timing', vuoto: 'and timing' }[o.aspetto] || 'body action and timing').replace('blocking, and', 'and');
  for (const c of chi) if (c.T.length) rifer.push(`${c.T[0]} — ${c.C}: face, hair, build and wardrobe match this image 100%.` + (c.T[1] ? ` ${c.T[1]} — the same person's face, used for closer framings.` : '') + (c.T[2] ? ` ${c.T[2]} — another view of the same person.` : ''));
  if (TL.length) rifer.push(`${TL.join(', ')} — the location: take architecture, materials, textures and colors. Layout, distances and framing come from @Video1; the light follows LIGHT AND LOOK.`);

  const genere = n => { const v = [[/^(uomo|signore|padre|marito|protagonista uomo)\b/, 'a natural-looking real man'], [/^(donna|signora|madre|moglie|ragazza madre)\b/, 'a natural-looking real woman'], [/^ragazzo\b/, 'a natural-looking real young man'], [/^ragazza\b/, 'a natural-looking real young woman'], [/^soldato\b/, 'a natural-looking real soldier']].find(([r]) => r.test(String(n || '').toLowerCase())); return v ? v[1] : 'a natural-looking real person'; };
  const mondo = chi.map(c => `${c.C}${c.T.length ? ` is the person in ${c.T[0]}` : ''}${c.r.descr ? `${c.T.length ? '; ' : ': '}${c.r.descr}` : c.T.length ? '' : ` is ${genere(c.s?.nome ?? c.nome)} dressed for the setting`}`).map(frase);
  mondo.push(frase(`Location: ${R.luogo.descr || A[0]}${TL.length ? '' : `; ${A[1]}`}`));
  if (R.descr) mondo.push(frase(R.descr));

  const occhi = (s, t) => { const p = L.sPos(S, s, t); return `${posto(S, p, t)}, ${verso(S, p, L.sMoto(S, s, t)[0], t)}`; }, blocchi = chi.map(c => { const a = occhi(c.s, 0), b = occhi(c.s, S.dur), n = Math.round(c.s.h * 100); return `${c.C} (${n} cm tall): ${a === b ? a : `starts ${a}; ends ${b}`}.`; });
  for (const g of S.ogg.slice(0, 12)) { const b = nomeCosa(g), rot = Math.round(((g.rot || 0) % 360 + 360) % 360), mis = ['volume', 'cassa', 'muro', 'roccia'].includes(g.tipo) ? `, ${[g.w, g.h, g.d].map(v => (+v || 1).toFixed(1)).join(' x ')} m` : ''; blocchi.push(`${b[0].toUpperCase() + b.slice(1)}${mis}: ${posto(S, [g.x, 0, g.z], 0)}${rot ? `, rotated ${rot}°` : ''}${g.y > .05 ? `, raised ${g.y.toFixed(1)} m` : ''}.`); }
  const K = S.cam, tagli = K.filter(k => k.stacco).map(k => k.t), tempi = [0]; for (const k of K) { if (k.stacco && tempi.at(-1) > 0 && k.t - tempi.at(-1) < .5 && !tagli.includes(tempi.at(-1))) tempi.pop(); if (k.stacco || (k.t - tempi.at(-1) >= 2.4 && S.dur - k.t >= 1.5 && !tagli.some(t => t > k.t && t - k.t < 1.5))) tempi.push(k.t); } tempi.push(S.dur);
  const nelPezzo = (t, a) => { const [Q] = L.pezzo(K, a); return Q.reduce((a, b) => Math.abs(b.t - t) < Math.abs(a.t - t) ? b : a); }, scena = tempi.slice(0, -1).map((a, i) => {
    const b = tempi[i + 1], ka = nelPezzo(a, a), kb = nelPezzo(b, a), va = vista(S, ka), vb = vista(S, kb), c = di(ka.s) || (S.ogg.some(g => g.id === ka.s) ? null : chi[0]), out = [(tagli.includes(a) ? 'HARD CUT. ' : '') + (va === vb ? `${va[0].toUpperCase()}${va.slice(1)}.` : `Opens as ${/^e/.test(va) ? 'an' : 'a'} ${va}; ends as ${/^e/.test(vb) ? 'an' : 'a'} ${vb}.`)];
    if (c) { const f = [.12, .3, .5, .7, .88].map(u => fa(c.s, a + (b - a) * u)), g = f.filter((x, j) => x !== f[j - 1]); out.push(`${c.C} ${g.join(', then ')}.`); }
    if (o.crollo) { const [p, q] = o.crollo; if (p >= a && p < b) out.push(`At ${s1(p)}s the dam starts to collapse behind ${c ? c.C : 'the camera'}, section by section.`); else if (p < a && q > a) out.push(q <= b ? `The last sections of the dam fall by ${s1(q)}s.` : 'The collapse keeps chasing from behind.'); }
    for (const x of chi) if (x !== c && x.s.gesti) { const f = x.s.gesti.filter(q => q.t >= a && q.t < b && q.posa !== 'via').map(q => `${POSE[q.posa]} at ${s1(q.t)}s`); if (f.length) out.push(`${x.C} ${f.join(', ')}.`); }
    for (const g of S.ogg) if (g.tipo === 'esplosione' && (g.t0 || 0) >= a && (g.t0 || 0) < b) out.push(`At ${s1(g.t0 || 0)}s the explosion erupts.`); else if (g.keys?.length > 1 && g.keys.at(-1).t > a && g.keys[0].t < b) out.push(`The ${nomeCosa(g)} moves ${[posto(S, L.sPos(S, L.bersaglio(S, g.id), a + .05), a + .05), posto(S, L.sPos(S, L.bersaglio(S, g.id), b - .1), b - .1)].filter((x, j, Q) => x !== Q[j - 1]).join(' to ')}.`);
    if (ka.fu !== kb.fu) out.push(`Rack focus${kb.fu ? ` to ${di(kb.fu)?.C || (S.ogg.some(g => g.id === kb.fu) ? 'the ' + nomeCosa(S.ogg.find(g => g.id === kb.fu)) : 'the background')}` : ' back to the framed subject'}.`);
    for (const x of chi) if (x.s.volta && x.s.volta[0] >= a && x.s.volta[0] < b) out.push(`${x.C} glances back over the shoulder at ${s1(x.s.volta[0])}s.`);
    if (S.meteo === 'sabbia' && i === tempi.length - 2) out.push('The sandstorm front fills the background and closes in.');
    return `${s1(a)}–${s1(b)}s: ${out.join(' ')}`;
  });
  const altri = chi.filter(c => !K.some(k => k.s === c.s.id) && chi.length > 1).map(c => `${c.C} ${fa(c.s, S.dur / 2)} throughout, as in @Video1.`);

  const mm = K.map(k => Math.round(k.mm)), a = Math.min(...mm), b = Math.max(...mm), sup = [...new Set(K.map(k => SUPP[k.sup]))];
  const M = CAMERE[S.sens], ora0 = L.descrivi(S, K[0]), oraN = L.descrivi(S, K.at(-1)), T1 = v => v.toFixed(1), tl = t => { const q = Math.round(L.cam({ ...S, trem: 0 }, t).pit * 57.2958); return Math.abs(q) < 3 ? ', level' : `, tilted ${q > 0 ? 'up' : 'down'} ${Math.abs(q)}°`; }, sta = d => `${d.dist ? `${T1(d.dist)} m from the subject, ` : ''}lens ${T1(Math.max(.1, d.alt))} m above the ground${tl(d === ora0 ? 0 : S.dur)}`, pa = sta(ora0), pb = sta(oraN), st = L.stop(S) - (S.base ?? L.stop(S)), rol = Math.max(...K.map(k => Math.abs(k.roll || 0)));
  const camera = [
    (tagli.length ? `${tagli.length + 1} shots with hard cuts at ${elenca(tagli.map(t => s1(t) + 's'))}; keep every cut exactly there, no dissolves, no extra cuts.` : 'One continuous take, no cuts.') + ' Camera path, speed, height and framing follow @Video1 frame by frame.', `Shot on ${M[4]}.`, `Lens: ${a === b ? a : `${a}–${b}`}mm at T${S.T}${S.ana > 1 ? `, ${S.ana}x anamorphic, oval bokeh and horizontal flares` : ', spherical'}; ${S.T <= 2.8 ? 'shallow' : S.T < 5.6 ? 'moderate' : 'deep'} depth of field, ${S.fuoco ? `focus fixed at ${T1(S.fuoco)} m` : 'focus follows the subject'}.`,
    pa === pb ? `Camera position: ${pa}.` : `Camera starts ${pa}; ends ${pb}.`, `Movement: ${sup.join(', then ')}${S.trem > 1.4 ? ', with pronounced shake' : S.trem < .3 ? ', perfectly steady' : ''}${rol >= 4 ? `, tilted horizon up to ${Math.round(rol)}°` : ''}.`,
    `ISO ${S.iso}${S.iso >= 3200 ? ', visible noise in the shadows' : ''}${S.nd ? `, ND ${S.nd.toFixed(1)}` : ''}, ${S.fps} fps${Math.abs(st) >= .4 ? `, ${st > 0 ? 'over' : 'under'}exposed by ${T1(Math.abs(st))} stops` : ''}.${S.fmt === '1.85' ? ' Composed for 1.85:1.' : S.fmt === '2.39' ? ' Composed for 2.39:1 widescreen.' : ''}`
  ].join(' ');
  const h = S.ora, ora = h < 5 || h >= 20.5 ? 'Night' : h < 7 ? 'Dawn, low cool light' : h < 10 ? 'Morning light' : h < 15 ? 'Midday, high sun' : h < 17.5 ? 'Late afternoon, low warm sun' : 'Sunset into dusk', F = S.filtri;
  const luce = [ora + (L.dentro(S.amb) ? ', interior' : ', ' + METEO[S.meteo])];
  if (!L.dentro(S.amb) && (S.meteo === 'sereno' || S.meteo === 'sabbia')) { const az = ((h - 6) / 12 * 180 - 90 + S.soleDir) * Math.PI / 180, notte = ora === 'Night'; luce.push(`${notte ? 'Moonlight' : 'Sunlight'}: ${daDove(L.cam({ ...S, trem: 0 }, 0), [Math.sin(az), 0, Math.cos(az)])}`); }
  if (S.luci.length) luce.push(...S.luci.map((l, i) => `Light ${i + 1}: ${sorgente(S, l)}`));
  const quanto = v => v < .35 ? 'subtle ' : v > .8 ? 'strong ' : '', fil = []; if (F.diff >= .05) fil.push(quanto(F.diff) + 'soft diffusion, gentle glow on highlights'); if (F.pola >= .05) fil.push(quanto(F.pola) + 'polarizer, fewer reflections and deeper sky'); if (F.grad >= .05) fil.push(quanto(F.grad) + 'graduated ND, darkened sky'); if (Math.abs(F.tinta) >= .05) fil.push(`${quanto(Math.abs(F.tinta))}${F.tinta > 0 ? 'warm' : 'cool'} color grade`);
  for (const [k, v] of montati(S)) fil.push(quanto(v) + FILTRI[k][2]);
  luce.push('Photoreal live-action film image, light rebuilt from scratch, real skin, fabric and surface texture, fine grain');
  const audio = [A[2]]; if (S.meteo === 'pioggia') audio.push('rain'); if (S.meteo === 'uragano') audio.push('howling hurricane wind, lashing rain, crashing water'); if (S.ogg.some(g => g.tipo === 'esplosione')) audio.push('a huge explosion with a deep shockwave'); if (S.ogg.some(g => ['auto', 'furgone', 'moto'].includes(g.tipo) && g.keys)) audio.push('roaring engines'); if (S.sogg.some(s => s.gesti?.some(g => g.posa === 'pugno' || g.posa === 'calcio'))) audio.push('body impacts and heavy breathing'); if (S.meteo === 'sabbia') audio.push('deep roar of the approaching sandstorm'); if (o.crollo) audio.push('cracking concrete and heavy rumbling collapse'); if (P.some(s => s.azione === 'corre')) audio.push('running footsteps and hard breathing'); else if (P.some(s => s.azione === 'cammina')) audio.push('footsteps');

  const B = (t, l) => `${t}\n${[].concat(l).join('\n')}`;
  const finito = t => o.foglio ? t.replace('Use @Video1 only as a motion and camera reference.', 'Use @Image1 only as a storyboard for framing, blocking and timing; never show it.').replace('follow @Video1 frame by frame', 'go through the drawings in @Image1 in order, as one continuous motion inside each shot').replace(/the action and timing of @Video1/, 'the action of the drawings and the timing of TIMELINE').replace('human silhouette in the line drawing', 'figure in the drawings').replaceAll('@Video1', '@Image1') : t;
  return { carica, avvisi, durata: dur, rapporto: RATIO[S.fmt], testo: finito([
    `Generate a new ${dur}-second ${RATIO[S.fmt]} photoreal live-action ${S.cam.some(k => k.stacco) ? 'sequence' : 'shot'}. Use @Video1 only as a motion and camera reference.`,
    B('WHAT THE PREVIS STANDS FOR', mappa), B('REFERENCES', rifer), B('SUBJECT AND WORLD', mondo), ...(blocchi.length ? [B('POSITIONS', blocchi)] : []), B('TIMELINE', [...scena, ...altri]), B('CAMERA', camera), B('LIGHT AND LOOK', luce.join('. ') + '.'), ...(fil.length ? [B('FILTERS AND COLOR', fil.map(x => '- ' + x[0].toUpperCase() + x.slice(1) + '.'))] : []),
    B('MOVEMENT', pil || o.aspetto === 'vuoto' ? 'Positions, speed, facing and timing follow the previs and TIMELINE; the body performance is free and natural: real weight, foot contact, breathing, moving cloth and hair.' : 'Keep the action and timing of @Video1, performed by real bodies: natural weight, foot contact, breathing, moving cloth and hair. Do not copy stiff mannequin limbs.'),
    B('AUDIO', `${audio.join(', ')}. No music, no dialogue.`.replace(/^./, c => c.toUpperCase())),
    B('CONSTRAINTS', `${P.length ? `Exactly ${P.length} main character${P.length > 1 ? 's' : ''}${extra ? ` plus ${extra} extra${extra > 1 ? 's' : ''}` : ', nobody else'}. Stable identity from first to last frame. ` : extra ? '' : 'No people. '}${montati(S).some(([k]) => FILTRI[k][1] === 'Bianco e nero') ? 'Black and white image, real materials' : 'Full color and real materials'} everywhere: no gray clay, no mannequins${ST ? `, no ${{ pillole: 'capsules or stripes', pillolecol: 'capsules or stripes', scheletro: 'visible bones, joints or stick figures', matita: 'outlined figures', inchiostro: 'drawn lines or grids', fantasmi: 'ghost shapes', vuoto: 'empty gray set', profondita: 'grayscale or depth-map look' }[o.aspetto]}` : ''}. Stable textures. No text, no watermark.`)
  ].join('\n\n')) };
}
