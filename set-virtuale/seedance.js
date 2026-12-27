// Prompt per Seedance (in inglese) da usare insieme al playblast e alle immagini di personaggi e luogo. Calcolo puro, niente rete.
import * as L from './logica.js';
const TAGLI = { CL: 'wide shot', CM: 'medium-wide shot', FI: 'full shot', PA: 'knees-up shot', MF: 'medium shot', PP: 'close-up', DT: 'extreme close-up' };
const SUPP = { treppiede: 'locked-off tripod', mano: 'handheld, light natural shake', steadicam: 'smooth Steadicam', dolly: 'smooth dolly', gru: 'crane', car: 'camera car', drone: 'low, agile drone' };
const POSE = { piedi: 'stands', seduto: 'sits', ginocchio: 'kneels', accovacciato: 'crouches', sdraiato: 'lies down', indica: 'stands and points', conserte: 'stands with arms crossed' };
const OGG = { tavolo: 'table', sedia: 'chair', letto: 'bed', divano: 'sofa', porta: 'door', muro: 'low wall', auto: 'car', albero: 'tree', roccia: 'rock', lampione: 'street lamp', cassa: 'crate', volume: 'object' };
const LUCI = { pannello: 'soft panel light', faro: 'hard spotlight', neon: 'neon tube', lampada: 'practical lamp' };
const SENS = { s16: 'Super 16', s35: 'Super 35', ff: 'full frame', lf: 'large format', tel: 'smartphone sensor' };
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
const METEO = { sereno: 'clear sky', coperto: 'overcast sky, soft flat light', nebbia: 'fog that softens the distance', pioggia: 'steady rain, wet surfaces', neve: 'falling snow', sabbia: 'a towering wall of sand and dust closing in, airborne grit and haze' };
const COL = { cyan: [60, 196, 232], 'golden yellow': [242, 178, 50], pink: [226, 85, 127], green: [122, 199, 79], purple: [154, 123, 234], orange: [240, 127, 60], red: [215, 40, 40], blue: [50, 90, 220], brown: [120, 75, 45], white: [240, 240, 240], gray: [130, 130, 130], black: [20, 20, 20] };
export const RATIO = { '16:9': '16:9', '9:16': '9:16', '1:1': '1:1', '1.85': '16:9', '2.39': '21:9' };

const colore = h => { const c = [1, 3, 5].map(i => parseInt(String(h).slice(i, i + 2), 16)); return Object.entries(COL).map(([n, v]) => [n, v.reduce((a, x, i) => a + (x - c[i]) ** 2, 0)]).sort((a, b) => a[1] - b[1])[0][0]; };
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
const vista = (S, k) => { const d = L.descrivi(S, k); return d.taglio ? `${TAGLI[d.taglio]} ${lato(d.lato)}${quota(d.alt)}` : 'view of the location'; };
const s1 = t => t.toFixed(1);
const elenca = a => a.length < 2 ? a.join('') : a.slice(0, -1).join(', ') + ' and ' + a.at(-1);

/** o: { aspetto: 'neutro' | 'luce', crollo: [inizio, fine] | null } → { carica: [[tag, cosa, codice immagine]], avvisi, durata, rapporto, testo } */
export function prompt(S, o = {}) {
  const R = rif(S), P = S.sogg.filter(s => !s.comp), extra = S.sogg.length - P.length, A = AMB[S.amb], neutro = o.aspetto !== 'luce', dur = Math.max(4, Math.min(30, Math.round(S.dur)));
  let n = 0; const tag = k => Array.from({ length: k }, () => '@Image' + ++n), carica = [['@Video1', 'il playblast di questa scena']], avvisi = [];
  const chi = P.map((s, i) => { const r = R.p[s.id], T = tag(r.img.length), nome = testo(s.nome, 28); T.forEach((t, j) => carica.push([t, `${nome}: ${VISTE[0][j]}`, r.img[j]])); if (!T.length && !r.descr) avvisi.push(`${nome} non ha né immagine né descrizione: Seedance deciderà l’aspetto.`); return { s, r, T, C: `Character ${i + 1}`, nome, col: colore(s.colore) }; });
  const TL = tag(R.luogo.img.length); TL.forEach((t, j) => carica.push([t, `location: ${VISTE[1][j]}`, R.luogo.img[j]]));
  if (S.dur !== dur) avvisi.push(S.dur < 4 ? 'Seedance parte da 4 secondi: allunga la scena.' : `Seedance usa secondi interi: imposta la scena a ${dur} s.`);
  if (new Set(chi.map(c => c.col)).size < chi.length) avvisi.push('Due personaggi hanno colori simili: cambiali nella scheda Soggetti, così Seedance non li confonde.');
  const di = s => chi.find(c => c.s.id === s), dove = p => S.amb === 'diga' ? (p[2] < 0 ? ' along the top of the dam' : ' across the open desert floor') : '';
  const fa = (s, t) => { const v = L.sMoto(S, s, t)[1]; return (v > 4 ? 'sprints' : v > 2 ? 'runs' : v > .15 ? 'walks' : POSE[s.azione === 'fermo' ? s.posa : 'piedi']) + (v > .15 ? dove(L.sPos(S, s, t)) : ''); };

  const mappa = chi.map(c => `${neutro ? `${c.col} mannequin` : `mannequin in ${c.col}`} → ${c.C} ("${c.nome}")${c.T.length ? ', ' + c.T.join(' + ') : ', described below'}`);
  if (extra) mappa.push(extra > 1 ? `${extra} khaki mannequins → background extras, each a different real person fitting the location` : '1 khaki mannequin → a background extra, a real person fitting the location');
  mappa.push(`${neutro ? 'gray set geometry' : 'simple 3D set'} → ${TL.length ? 'the location in ' + TL.join(' + ') : A[0] + ', described below'}`);
  const og = {}; for (const g of S.ogg) { const b = OGG[g.tipo], it = L.OGG[g.tipo], q = testo(g.nome, 28), k = q && q !== it ? `${g.tipo === 'volume' ? 'block' : b} → "${q}"` : `${b} shape → a real ${b}`; og[k] = (og[k] || 0) + 1; }
  for (const [k, q] of Object.entries(og)) mappa.push(k + (q > 1 ? ` (${q} of them)` : ''));
  if (o.crollo) mappa.push('breaking blocks and dust → the dam really collapsing: concrete slabs, rebar, dust plumes');
  if (S.meteo === 'sabbia') mappa.push('dark rolling cloud mass → the sandstorm front');

  const rifer = [`@Video1 — ${neutro ? 'an untextured gray 3D previs' : 'a rough 3D previs with simple lighting'}, used only for camera path, framing, blocking, body action and timing. Follow these exactly. Ignore its surfaces, flat colors, mannequin bodies, low-poly shapes and lighting.`];
  for (const c of chi) if (c.T.length) rifer.push(`${c.T[0]} — ${c.C}: face, hair, build and wardrobe match this image 100%.` + (c.T[1] ? ` ${c.T[1]} — the same person's face, used for closer framings.` : '') + (c.T[2] ? ` ${c.T[2]} — another view of the same person.` : ''));
  if (TL.length) rifer.push(`${TL.join(', ')} — the location: take architecture, materials, textures and colors. Layout, distances and framing come from @Video1; the light follows LIGHT AND LOOK.`);

  const mondo = chi.map(c => `${c.C}${c.T.length ? ` is the person in ${c.T[0]}` : ''}${c.r.descr ? `${c.T.length ? '; ' : ': '}${c.r.descr}` : c.T.length ? '' : ' is a natural-looking real person dressed for the setting'}`).map(frase);
  mondo.push(frase(`Location: ${R.luogo.descr || A[0]}${TL.length ? '' : `; ${A[1]}`}`));
  if (R.descr) mondo.push(frase(R.descr));

  const K = S.cam, tempi = [0]; for (const k of K) if (k.t - tempi.at(-1) >= 2.4 && S.dur - k.t >= 1.5) tempi.push(k.t); tempi.push(S.dur);
  const vicina = t => K.reduce((a, b) => Math.abs(b.t - t) < Math.abs(a.t - t) ? b : a), scena = tempi.slice(0, -1).map((a, i) => {
    const b = tempi[i + 1], ka = vicina(a), kb = vicina(b), va = vista(S, ka), vb = vista(S, kb), c = di(ka.s) || chi[0], out = [va === vb ? `${va[0].toUpperCase()}${va.slice(1)}.` : `Opens as ${/^e/.test(va) ? 'an' : 'a'} ${va}; ends as ${/^e/.test(vb) ? 'an' : 'a'} ${vb}.`];
    if (c) { const f = [.15, .5, .85].map(u => fa(c.s, a + (b - a) * u)), g = f.filter((x, j) => x !== f[j - 1]); out.push(`${c.C} ${g.join(', then ')}.`); }
    if (o.crollo) { const [p, q] = o.crollo; if (p >= a && p < b) out.push(`At ${s1(p)}s the dam starts to collapse behind ${c ? c.C : 'the camera'}, section by section.`); else if (p < a && q > a) out.push(q <= b ? `The last sections of the dam fall by ${s1(q)}s.` : 'The collapse keeps chasing from behind.'); }
    for (const x of chi) if (x.s.volta && x.s.volta[0] >= a && x.s.volta[0] < b) out.push(`${x.C} glances back over the shoulder at ${s1(x.s.volta[0])}s.`);
    if (S.meteo === 'sabbia' && i === tempi.length - 2) out.push('The sandstorm front fills the background and closes in.');
    return `${s1(a)}–${s1(b)}s: ${out.join(' ')}`;
  });
  const altri = chi.filter(c => !K.some(k => k.s === c.s.id) && chi.length > 1).map(c => `${c.C} ${fa(c.s, S.dur / 2)} throughout, as in @Video1.`);

  const mm = K.map(k => Math.round(k.mm)), a = Math.min(...mm), b = Math.max(...mm), sup = [...new Set(K.map(k => SUPP[k.sup]))];
  const camera = `One continuous take, no cuts. Camera path, speed, height and framing follow @Video1 frame by frame. Feel: ${sup.join(', then ')}. Lens: ${a === b ? a : `${a}–${b}`}mm on ${SENS[S.sens]}${S.ana > 1 ? ', anamorphic, oval bokeh and horizontal flares' : ''}; ${S.T <= 2.8 ? 'shallow' : S.T < 5.6 ? 'moderate' : 'deep'} depth of field.`;
  const h = S.ora, ora = h < 5 || h >= 20.5 ? 'Night' : h < 7 ? 'Dawn, low cool light' : h < 10 ? 'Morning light' : h < 15 ? 'Midday, high sun' : h < 17.5 ? 'Late afternoon, low warm sun' : 'Sunset into dusk', F = S.filtri;
  const luce = [ora + (S.amb === 'stanza' || S.amb === 'studio' ? ', interior' : ', ' + METEO[S.meteo])];
  if (S.luci.length) luce.push('Extra sources: ' + elenca(S.luci.map(l => `${l.K < 4000 ? 'warm' : l.K > 6500 ? 'cool' : 'neutral'} ${LUCI[l.tipo]}${l.colore ? ` (${colore(l.colore)})` : ''}`)));
  if (F.diff >= .2) luce.push('Soft diffusion, gentle glow on highlights'); if (F.tinta >= .2) luce.push('Warm grade'); if (F.tinta <= -.2) luce.push('Cool grade'); if (F.pola >= .3) luce.push('Polarized look: fewer reflections, deeper sky'); if (F.grad >= .3) luce.push('Slightly darkened sky');
  luce.push('Photoreal live-action film image, light rebuilt from scratch, real skin, fabric and surface texture, fine grain');
  const audio = [A[2]]; if (S.meteo === 'pioggia') audio.push('rain'); if (S.meteo === 'sabbia') audio.push('deep roar of the approaching sandstorm'); if (o.crollo) audio.push('cracking concrete and heavy rumbling collapse'); if (P.some(s => s.azione === 'corre')) audio.push('running footsteps and hard breathing'); else if (P.some(s => s.azione === 'cammina')) audio.push('footsteps');

  const B = (t, l) => `${t}\n${[].concat(l).join('\n')}`;
  return { carica, avvisi, durata: dur, rapporto: RATIO[S.fmt], testo: [
    `Generate a new ${dur}-second ${RATIO[S.fmt]} photoreal live-action shot. Use @Video1 only as a motion and camera reference.`,
    B('WHAT THE PREVIS STANDS FOR', mappa), B('REFERENCES', rifer), B('SUBJECT AND WORLD', mondo), B('TIMELINE', [...scena, ...altri]), B('CAMERA', camera), B('LIGHT AND LOOK', luce.join('. ') + '.'),
    B('MOVEMENT', 'Keep the action and timing of @Video1, performed by real bodies: natural weight, foot contact, breathing, moving cloth and hair. Do not copy stiff mannequin limbs.'),
    B('AUDIO', `${audio.join(', ')}. No music, no dialogue.`.replace(/^./, c => c.toUpperCase())),
    B('CONSTRAINTS', `${P.length ? `Exactly ${P.length} main character${P.length > 1 ? 's' : ''}${extra ? ` plus ${extra} extra${extra > 1 ? 's' : ''}` : ', nobody else'}. Stable identity from first to last frame. ` : extra ? '' : 'No people. '}Full color and real materials everywhere: no gray clay, no mannequins. Stable textures. No text, no watermark.`)
  ].join('\n\n') };
}
