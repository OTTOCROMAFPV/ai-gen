// Capisce le frasi più comuni in italiano senza alcun LLM e le traduce nelle stesse operazioni ("ops") che userebbe un LLM.
import * as L from './logica.js';
const LUOGHI = [['diga', /\bdig[ah]e?\b/], ['trincea', /\btrince[ae]\b/], ['vicolo', /\bvicol/], ['bosco', /\b(bosc|forest|giungla|sentiero|parco|giardino)/], ['deserto', /\b(desert|dun[ae]\b|spiaggia|mare\b|montagn|campagna|prato)/], ['stanza', /\b(stanz|camera da letto|salott|cucina|uffici|cas[ae]\b|bar\b|ristorant|intern[oi]\b|scuola|ospedal|chiesa|negozi|corridoio|appartament|treno)/], ['strada', /\b(strad|citta\b|marciapied|piazza|via\b)/], ['studio', /\b(studio|teatro di posa|fondale)\b/]];
const CASA = { stanza: /stanz|intern/, bosco: /bosc|forest/, deserto: /desert|dun/, strada: /strad|citta|marciapied/ };
const METEO = [['sabbia', /(tempest|torment|muro)\w* di sabbia|\btormenta\b/], ['pioggia', /\bpio(gg|v)|\btemporale/], ['neve', /\bnev(e|ic)/], ['nebbia', /\bnebbi/], ['coperto', /\bnuvol|\bcoperto\b/], ['sereno', /\bseren[oa]\b|\bsole\b|\bsoleggiat/]];
const ORE = [[6.3, 'alba', /\balba\b/], [18.8, 'tramonto', /\btramonto\b/], [23, 'notte', /\bnotte\b|\bnotturn/], [20.8, 'sera', /\bsera\b/], [12, 'mezzogiorno', /\bmezzogiorno\b/], [9, 'mattina', /\bmattin/], [15.5, 'pomeriggio', /\bpomeriggio\b/]];
const TAGLI = [['DT', /primissimo piano|\bdettaglio/], ['PP', /primo piano|\bvolto\b|\bviso\b/], ['MF', /mezza figura|mezzo busto|piano medio/], ['PA', /piano americano/], ['FI', /figura intera|piano intero/], ['CM', /campo medio/], ['CL', /campo lungo|campo totale|\btotale\b|panoramica/]];
const SUPP = [['drone', /\bdrone\b/], ['steadicam', /steadicam|steady/], ['mano', /\ba mano\b|a spalla/], ['dolly', /\bdolly\b|\bcarrell/], ['gru', /\bgru\b/], ['car', /camera car/], ['treppiede', /treppiede|cavalletto|camera (fissa|ferma|statica)|inquadratura (fissa|ferma|statica)/]];
const GENTE = [['Uomo', /uom(?:o|ini)/, 1.78], ['Donna', /donn[ae]/, 1.66], ['Ragazzo', /ragazz[oi]/, 1.72], ['Ragazza', /ragazz(?:a|e)/, 1.64], ['Bambino', /bambin[oi]/, 1.2], ['Bambina', /bambin[ae]/, 1.18], ['Soldato', /soldat[oi]/, 1.77], ['Poliziotto', /poliziott[oi]/, 1.8], ['Detective', /detective/, 1.78], ['Anziano', /anzian[oi]/, 1.68], ['Anziana', /anzian[ae]/, 1.58], ['Signore', /signor[ei]/, 1.75], ['Signora', /signor[ae]/, 1.64], ['Amico', /amic[oi]/, 1.75], ['Amica', /amic(?:a|he)/, 1.65], ['Attore', /attor[ei]/, 1.77], ['Attrice', /attric[ei]/, 1.68], ['Coppia', /copp?ia/, 1.72], ['Persona', /person[ae]|personaggi[o]?/, 1.74]];
const COSE = [['tavolo', /\btavol[oi]\b/], ['sedia', /\bsedi[ae]\b/], ['letto', /\bun letto\b|\bsul letto\b/], ['divano', /\bdivan[oi]\b/], ['porta', /\buna porta\b/], ['muro', /\bmurett/], ['auto', /\bautomobil|\bun'?auto\b|\bauto\b|\bmacchina\b(?! da presa)/], ['albero', /\balber[oi]\b/], ['roccia', /\brocci[ae]\b|\bmass[oi]\b/], ['lampione', /\blampion[ei]\b/], ['cassa', /\bcass[ae]\b|\bscatol/]];
const AZ = [['corre', /\b(corr(?:e|ono|endo)|di corsa|scapp|fugg|insegu)/], ['cammina', /\b(cammin|passeggi|avanza|si avvia|entra\b|attravers)/], ['seduto', /\b(sedut|sied|a tavola)/], ['sdraiato', /\bsdraiat|\bdorm/], ['ginocchio', /\bin ginocchio|\binginocchiat/], ['accovacciato', /\baccovacciat|\bsi nascond/], ['indica', /\bindica\b/], ['piedi', /\bin piedi|\bferm[oaie]\b|\baspetta|\bguard/]];
const NUM = { un: 1, uno: 1, una: 1, due: 2, tre: 3, quattro: 4, cinque: 5, sei: 6 };
const VERBI = { corre: 'corre', cammina: 'cammina', seduto: 'sedut_', sdraiato: 'sdraiat_', ginocchio: 'in ginocchio', accovacciato: 'accovacciat_', indica: 'indica', piedi: 'in piedi' };
const TINTE = [['#ff4fa3', /\bros[ae]\b/], ['#ff3b30', /\bross[aio]\b/], ['#3d7bff', /\bblu\b/], ['#35c46a', /\bverd[ei]\b/], ['#9b5cff', /\bviol/], ['#ffb347', /\barancio/]];
const PLUR = /^(uomini|donne|ragazz[ie]|bambin[ie]|soldati|poliziotti|anzian[ie]|signori|amici|amiche|attori|attrici|persone|personaggi)$/;
const primo = (T, f) => T.find(v => v.at(-1).test(f)) || null, cl = L.cl;

function gente(f) {
  const R = new RegExp(`(?:\\b(un altr[oa]|un'|uno|una|un|due|tre|quattro|cinque|sei|\\d)\\s*)?(?:(?:giovane|giovani|vecchi[oa]|piccol[oa]|grande|ultim[oa]|solo|sola)\\s+)?\\b(${GENTE.map(g => g[1].source).join('|')})\\b`, 'g'), out = [], visti = new Set(); let m;
  while ((m = R.exec(f))) {
    const g = GENTE.find(g => new RegExp(`^(?:${g[1].source})$`).test(m[2])), n = !m[1] ? (visti.has(g[0]) ? 0 : PLUR.test(m[2]) ? 2 : 1) : /altr/.test(m[1]) || m[1] === "un'" ? 1 : NUM[m[1]] || cl(+m[1], 1, 6); visti.add(g[0]);
    if (n) out.push({ nome: g[0] === 'Coppia' ? 'Persona' : g[0], h: g[2], n: g[0] === 'Coppia' ? 2 : n, da: m.index, a: R.lastIndex });
  }
  out.forEach((p, i) => { const seg = f.slice(p.a, out[i + 1]?.da ?? f.length); p.az = primo(AZ, seg)?.[0]; p.unito = seg.trim().length < 5; }); for (let i = out.length - 2; i >= 0; i--) if (!out[i].az && out[i].unito) out[i].az = out[i + 1].az;
  const L_ = []; for (const p of out) for (let i = 0; i < p.n && L_.length < 6; i++) L_.push({ ...p }); const q = {}; for (const p of L_) q[p.nome] = (q[p.nome] || 0) + 1; const k = {}; for (const p of L_) if (q[p.nome] > 1) p.nome += ' ' + (k[p.nome] = (k[p.nome] || 0) + 1); return L_;
}

/** → { ops, capito: [parole], note: [avvertenze] }. Se non capisce niente, ops è vuoto. */
export function capisci(testo, S) {
  const f = ' ' + testo.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/’/g, "'").replace(/\s+/g, ' ') + ' ', ops = [], capito = [], note = [];
  const lg = primo(LUOGHI, f), amb = lg?.[0], mt = primo(METEO, f)?.[0], or = primo(ORE, f), hh = /\balle (\d{1,2})(?:[:.,](\d{2}))?\b/.exec(f), ora = hh && +hh[1] < 25 ? +hh[1] + (+hh[2] || 0) / 60 : or?.[0];
  const aggiungi = /\baggiung|\bmett(i|ere)\b/.test(f), azione = primo(AZ, f)?.[0], traversa = /\battravers\w*\s+(?:(?:la|una|le|sulle|sulla)\s+|l'|un')?(?:strad|via\b|strisce|incrocio|carreggiata|vicolo|piazza)/.test(f), corregge = !amb && !(traversa || (azione && gente(f).some(p => p.az) && !/\b(piu|meno)\b/.test(f))) && /\b(piu|meno|camera|inquadratura|abbass|alza|avvicina|allarg|string|allontan)/.test(f);
  // «i personaggi…», «la donna…»: se ci sono già, si cambiano loro e la scena resta
  const gia = S.sogg.filter(s => !s.comp), tutti = /\b(?:i|dei|tutti|entrambi|loro|le|quei|questi)\s+(?:(?:due|tre|quattro|miei)\s+)?(?:personagg|protagonist|soggett|person)|\b(?:entrambi|loro due|i due|tutti e due|tutti)\b/.test(f), indef = new RegExp(`\\b(un|uno|una|un'|due|tre|quattro|cinque|sei|\\d)\\s*(${GENTE.map(g => g[1].source).join('|')})\\b`).test(f) && !/\b(i|le|quei|questi) (due|tre|quattro)\b/.test(f);
  const citati = gia.filter(s => { const b = s.nome.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, ''); return b && new RegExp(`\\b${b.replace(/[^a-z0-9 ]/g, '.')}\\b`).test(f); }), presi = aggiungi || indef || corregge || !azione && !traversa ? [] : tutti ? (gia.length > 1 ? gia.slice(0, 6) : []) : citati, stessi = presi.length > 0;
  const P = corregge && !aggiungi ? [] : stessi ? presi.map(s => ({ nome: s.nome, h: s.h, id: s.id })) : gente(f); if (stessi) for (const p of P) p.az = azione || 'cammina'; if (traversa) for (const p of P) if (p.az !== 'corre') p.az = 'cammina';
  const nuova = P.length > 0 && !aggiungi && !stessi, A = amb || S.amb, E = L.AMB[A];
  if (amb || mt || ora !== undefined) ops.push({ op: 'ambiente', ...(amb && { tipo: amb }), ...((mt || (nuova && amb)) && { meteo: mt || 'sereno' }), ...(ora !== undefined ? { ora } : nuova && amb ? { ora: 11 } : {}) });
  if (amb) { capito.push(E.nome.toLowerCase()); if (CASA[amb] && !CASA[amb].test(f)) note.push(`Questo luogo non c’è ancora: uso ${E.nome}.`); } if (ora !== undefined) capito.push(hh ? `ore ${Math.floor(ora)}${ora % 1 ? '.' + String(Math.round(ora % 1 * 60)).padStart(2, '0') : ''}` : or[1]); if (mt) capito.push(L.METEO[mt].toLowerCase());

  const muove = P.some(p => p.az === 'corre' || p.az === 'cammina'), ds = /\b(\d{1,2}) ?(?:secondi|sec\b|s\b)/.exec(f), rifai = nuova || (stessi && muove), dur = ds ? cl(+ds[1], 3, 30) : nuova ? (traversa ? 8 : muove ? 10 : 8) : S.dur, fm = /\bvertical/.test(f) ? '9:16' : /\bquadrat/.test(f) ? '1:1' : /cinemascope|2[.,]39/.test(f) ? '2.39' : /\b16:9\b|orizzontal/.test(f) ? '16:9' : null;
  if (ds || nuova || fm) ops.push({ op: 'formato', durata: dur, ...(fm && { rapporto: fm }) }); if (ds) capito.push(`${dur} secondi`); if (fm) capito.push('formato ' + fm);
  const dia = /\b[tf] ?\/? ?(\d{1,2}(?:[.,]\d)?)\b/.exec(f), sfoc = /sfocat/.test(f), tr = /\btremol|\bmoss[ao]\b/.test(f) ? (/\b(meno|senza|niente)\b/.test(f) ? 0 : 2) : null; if (dia || sfoc || tr !== null) { ops.push({ op: 'camera', ...((dia || sfoc) && { T: dia ? +dia[1].replace(',', '.') : 1.4 }), ...(tr !== null && { tremolio: tr ? S.trem + .7 : /senza|niente/.test(f) ? 0 : S.trem * .4 }) }); capito.push(...[(dia || sfoc) && 'profondità di campo', tr !== null && (tr ? 'più tremolio' : 'meno tremolio')].filter(Boolean)); }
  const tinta = /\bcald[oa]\b/.test(f) ? .5 : /\bfredd[oa]\b/.test(f) ? -.5 : null; if (tinta) { ops.push({ op: 'filtri', tinta }); capito.push(tinta > 0 ? 'tono caldo' : 'tono freddo'); }

  // persone e oggetti
  const cose = COSE.filter(c => c.at(-1).test(f) && !(A === 'bosco' && c[0] === 'albero')).map(c => c[0]), parlano = P.length > 1 && /\b(parl|discut|litig|chiacchier|si guard|faccia a faccia|cena|cenano|mangia|bev)/.test(f), aTavolo = (parlano || P.some(p => p.az === 'seduto')) && cose.includes('tavolo'), ids = [];
  if (nuova) for (const x of [...S.sogg, ...S.ogg, ...S.luci]) ops.push({ op: 'togli', id: x.id });
  const usati = new Set(nuova ? [] : S.sogg.map(s => s.id)), id = () => { let i = 1; while (usati.has('p' + i)) i++; usati.add('p' + i); return 'p' + i; }, mx = Math.min(E.x - .35, 3), z0 = A === 'diga' ? 12 : 0;
  const insegue = P.length > 1 && /\binsegu/.test(f); if (insegue) for (const p of P) p.az = 'corre'; const sede = P.some(p => p.az === 'seduto') && cose.includes('divano') ? 'divano' : null;
  P.forEach((p, i) => {
    const o = { op: 'soggetto', id: p.id || id(), nome: p.nome, h: p.h }, vel = p.az === 'corre' ? (/a mano\b|a spalla/.test(f) ? 2.6 : 3.3) : 1.35; ids.push(o.id);
    if (traversa) { o.azione = p.az; o.percorso = L.traversata(A, i, P.length, dur, p.az === 'corre', /\boppost|\bincroci(?:ano|andosi|arsi)|\bincontr/.test(f), z0); }
    else if (p.az === 'corre' || p.az === 'cammina') {
      const fila = insegue ? 0 : i, meta = Math.min(vel * dur / 2, Math.min(E.z - 3, 55)), x = cl(insegue ? 0 : (i % 2 ? 1 : -1) * Math.ceil(fila / 2) * .9, -mx, mx), z = A === 'diga' ? -30 : 0, d = insegue ? (P.length - 1 - i) * 4 : (i % 2) * .5; o.azione = p.az; o.percorso = [{ t: 0, x, z: z - meta - d }, { t: dur, x, z: z + meta - d }];
    } else {
      const n = P.length, posa = aTavolo ? 'seduto' : p.az || 'piedi', lato = i % 2 ? 1 : -1; o.azione = 'fermo'; o.posa = posa; if (stessi) { const s = S.sogg.find(s => s.id === p.id), [x, , z] = L.sPos(S, s, 0); if (posa === 'seduto') ops.push({ op: 'oggetto', tipo: 'sedia', x, z, rot: s.dir || 0 }); ops.push(o); return; }
      if (n > 1 && (parlano || aTavolo)) { o.x = cl(lato * (aTavolo ? .85 : .6), -mx, mx); o.z = z0 + Math.floor(i / 2) * .8; o.dir = lato < 0 ? 90 : -90; } else { o.x = cl(aggiungi ? 1.1 * (S.sogg.length + i) : (i - (n - 1) / 2) * .9, -mx, mx); o.z = z0; o.dir = 0; }
      if (posa === 'seduto' && !sede) ops.push({ op: 'oggetto', tipo: 'sedia', x: o.x, z: o.z, rot: o.dir });
    } ops.push(o);
  });
  for (const o of ops) if (o.op === 'soggetto' && o.posa === 'sdraiato' && cose.includes('letto')) o.y = .5;
  const dove = P.map(p => p.nome.replace(/ \d$/, '').toLowerCase() + (p.az ? ' ' + VERBI[p.az].replace('_', /a$|Attrice/.test(p.nome.replace(/ \d$/, '')) ? 'a' : 'o') : '')); if (P.length) capito.push(...(P.length > 2 || new Set(dove).size < P.length ? [`${P.length} persone`] : dove)); if (parlano) capito.push('si parlano'); if (traversa && P.length) capito.push(P.length > 1 ? 'attraversano la strada' : 'attraversa la strada');
  if (/\bfolla\b|\bgente\b/.test(f)) { for (let i = 0; i < 12; i++) ops.push({ op: 'soggetto', nome: 'Comparsa', comparsa: true, x: cl((i % 4 - 1.5) * 1.4, -mx, mx), z: z0 - 3 - Math.floor(i / 4) * 1.5, dir: i * 47 % 360 }); capito.push('folla'); }
  if (P.length || aggiungi) cose.forEach((t, i) => { if (t === 'sedia' && P.some(p => p.az === 'seduto')) return; const g = (t === 'tavolo' && aTavolo) || t === sede || (t === 'letto' && P.some(p => p.az === 'sdraiato')); ops.push({ op: 'oggetto', tipo: t, x: g ? 0 : cl(1.9 + i * 1.3, -mx, mx), z: g ? z0 : z0 - 1.6 }); capito.push(L.OGG[t].toLowerCase()); });

  // luci
  const lampade = [['neon', /\bneon\b/, 5600], ['lampada', /\blampad[ae]\b/, 2900], ['faro', /\bfar[oi]\b|\bfarett/, 5600], ['pannello', /\bpannell|\bsoftbox/, 5600]].filter(l => l[1].test(f)), tn = primo(TINTE, f)?.[0];
  lampade.forEach(([t, , K], i) => { ops.push({ op: 'luce', tipo: t, x: cl(1.6 - i * 3, -mx, mx), y: t === 'lampada' ? 1.9 : 2.2, z: z0 + .8, K, potenza: 60, ...(tn && { colore: tn }), ...(ids[0] && { s: ids[0] }) }); capito.push(L.LUCI[t].toLowerCase()); });

  // camera
  const tg = TAGLI.map(([k, r]) => [k, f.search(r)]).filter(v => v[1] >= 0 && !(v[0] === 'PP' && /primissimo piano/.test(f) && !/primo piano|volto|viso/.test(f))).sort((a, b) => a[1] - b[1]).map(v => v[0]), sp = primo(SUPP, f)?.[0], ob = /\b(\d{2,3}) ?mm\b/.exec(f), mm = ob ? +ob[1] : /grandangol/.test(f) ? 21 : /teleobiettiv|\btele\b/.test(f) ? 100 : null;
  const giro = /\b(gira|giro|ruota|orbita)\b.{0,14}(intorno|attorno|a lui|a lei)|\bintorno a\b|\borbita\b/.test(f), avanti = /\b[sc]i avvicin|\bavvicinandosi|\bin avanti\b|\bstringe\b|\bstringendo/.test(f), indietro = /\b[sc]i allontan|\ballontanandosi|\bci allarghiamo|\bindietreggia|\barretra|\bsi allarga|\bsi alza\b.{0,10}\b(camera|drone)|\b(camera|drone)\b.{0,10}\bsi alza\b/.test(f);
  const basso = /\bdal basso\b/.test(f), alto = /\bdall'alto\b|\bvista aerea|\baere[oa]\b/.test(f), lato = /\bdi spalle\b|\bda dietro\b|\balle spalle\b/.test(f) ? 180 : /\bdi profilo\b|\bdi lato\b|\blateral/.test(f) ? 90 : /\bfrontal|\bdi fronte\b|\bda davanti\b/.test(f) ? 0 : /\btre quarti\b/.test(f) ? 40 : null, NT = k => L.TAGLI[k][0].toLowerCase();
  if (rifai && traversa && !giro && !avanti && !indietro && tg.length < 2 && (!sp || sp === 'treppiede')) { // chi attraversa si vede di lato: camera ferma sulla strada, che segue girando
    const taglio = tg[0] || (P.length > 1 ? 'CM' : 'FI'), t = dur / 2, sup = alto ? 'gru' : 'treppiede'; ops.push({ op: 'inquadrature', posizioni: [{ t: Math.min(t, 3.8), s: ids[ids.length >> 1], sup, taglio, lato: lato ?? 90, mm: mm || 35, alt: basso ? .45 : alto ? 4.5 : 1.5 }] }); capito.push(NT(taglio), lato === null ? 'di lato' : 'dal lato che hai chiesto', L.SUPP[sup][0].toLowerCase());
  } else if (rifai) {
    let sup = sp || (alto ? 'gru' : muove || giro ? 'steadicam' : avanti || indietro || tg.length > 1 ? 'dolly' : 'treppiede'); if (sup === 'treppiede' && (muove || giro || avanti || indietro || tg.length > 1) && !sp) sup = 'dolly';
    const base = tg[0] || (sup === 'drone' ? 'CM' : P.length > 2 ? 'CM' : muove ? 'FI' : P.length === 2 ? 'PA' : 'MF'), K = tg.length > 1 ? tg : avanti ? ['FI', tg[0] || 'PP'] : indietro ? [tg[0] || 'MF', 'CL'] : [base, base], l0 = lato ?? (parlano ? (P.length === 2 ? -90 : 0) : muove ? 25 : 20), n = giro ? 5 : K.length, alt = basso ? (sup === 'drone' ? 1.1 : .45) : alto ? (sup === 'drone' ? 9 : 4.5) : sup === 'drone' ? 2.5 : P.some(p => p.az === 'sdraiato') ? 1.3 : undefined, su = indietro && /\bin alto\b|\bsi alza\b/.test(f);
    const fisso = sup === 'treppiede' && !muove, pos = Array.from({ length: fisso ? 1 : n }, (_, i) => ({ t: dur * i / Math.max(1, n - 1), s: insegue ? ids.at(-1) : ids[0], sup, taglio: insegue && !tg.length ? 'CM' : giro ? base : K[i], ...(P.some(p => p.az === 'sdraiato') && !tg.length && !avanti && !indietro && { taglio: undefined, dist: 3.4 }), lato: giro && P.length > 1 && !muove ? 40 + i * 25 : l0 + (giro ? i * 60 : 0), mm: mm || (sup === 'drone' ? 24 : 35), ...(su && i ? { alt: sup === 'drone' ? 12 : 3 } : alt !== undefined && { alt }) })); ops.push({ op: 'inquadrature', posizioni: pos });
    capito.push([...new Set(insegue && !tg.length ? ['CM'] : K)].map(NT).join(' → '), L.SUPP[sup][0].toLowerCase()); if (giro) capito.push('giro intorno'); if (avanti) capito.push('si avvicina'); if (indietro) capito.push('si allontana');
  } else {
    const o = {}, dc = /\b(abbassa|piu (?:in )?bass)/.test(f) ? -.5 : /\b(alza\b|piu (?:in )?alt)/.test(f) ? .8 : 0, k = /\b(avvicina|piu vicin|piu strett|string)/.test(f) ? .68 : /\b(allarga|allontana|piu larg|piu lontan)/.test(f) ? 1.45 : 0;
    if (tg[0]) { o.taglio = tg[0]; capito.push(NT(tg[0])); } if (lato !== null) { o.lato = lato; capito.push(lato === 180 ? 'da dietro' : lato === 90 ? 'di profilo' : lato ? 'tre quarti' : 'di fronte'); } if (mm) { o.mm = mm; capito.push(mm + ' mm'); } if (sp) { o.sup = sp; capito.push(L.SUPP[sp][0].toLowerCase()); }
    if (basso) { o.alt = .45; capito.push('dal basso'); } else if (alto) { o.alt = 4.5; if (!sp) o.sup = 'gru'; capito.push('dall’alto'); } else if (dc) { const g = Math.min(...S.cam.map(c => c.p[1] - E.g(c.p[0], c.p[2]))); o.alt_piu = dc < 0 ? Math.max(dc, .45 - g) : dc; capito.push(dc < 0 ? 'camera più bassa' : 'camera più alta'); }
    if (Object.keys(o).length) ops.push({ op: 'tutte', ...o }); if (k && !tg[0]) { for (const c of S.cam) { const D = L.descrivi(S, c); if (D.dist) ops.push({ op: 'posizione', t: c.t, dist: D.dist * k }); } capito.push(k < 1 ? 'più vicino' : 'più largo'); }
  }
  return { ops, capito, note };
}
