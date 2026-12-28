// Collegamento facoltativo a un modello linguistico con la chiave di chi usa l'app. La chiave resta nel browser e va solo al servizio scelto.
import { locale, sessione } from './memoria.js';
const ORA = 'set-virtuale-llm';
export const PROV = {
  claude: { nome: 'Claude', dove: 'https://platform.claude.com/settings/keys', es: 'sk-ant-…' },
  openai: { nome: 'ChatGPT (OpenAI)', dove: 'https://platform.openai.com/api-keys', es: 'sk-…' },
  gemini: { nome: 'Gemini (Google)', dove: 'https://aistudio.google.com/apikey', es: 'Chiave di Google AI Studio' },
  altro: { nome: 'Altro o sul tuo Mac', es: 'Solo se il servizio la richiede', base: 'http://localhost:11434/v1' }
};
const no = (code, msg) => Object.assign(Error(msg || code), { code });

// ---------- memoria: di norma solo fino alla chiusura della scheda, sul disco soltanto se richiesto
const leggi = d => { try { return JSON.parse(d.getItem(ORA)) || {}; } catch { return {}; } }, scrivi = (d, o) => { try { d.setItem(ORA, JSON.stringify(o)); } catch { } };
export function config(p) { const a = leggi(locale), b = leggi(sessione), q = p || b.att || a.att, c = b[q] || a[q]; return c && PROV[q] ? { ...c, prov: q, ricorda: !b[q] } : null; }
export function collega({ prov, ricorda, ...c }) { scollega(prov); for (const d of [locale, sessione]) { const o = leggi(d); if ((d === locale) === !!ricorda) o[prov] = c; if (d === sessione || ricorda) o.att = prov; scrivi(d, o); } }
export function scollega(prov) { for (const d of [locale, sessione]) { const o = leggi(d); delete o[prov]; if (o.att === prov) delete o.att; scrivi(d, o); } }

// ---------- chiamate
const LOCALE = /^(localhost|127\.0\.0\.1|\[::1\]|[\w-]+\.local|10\.[\d.]+|192\.168\.[\d.]+)$/;
function base(c) { let u; try { u = new URL(c.base); } catch { throw no('indirizzo'); } if (u.protocol !== 'https:' && !(u.protocol === 'http:' && LOCALE.test(u.hostname))) throw no('indirizzo'); return u.href.replace(/\/+$/, ''); }
async function http(url, { chiave, testa = {}, corpo, signal }) {
  let r; try { r = await fetch(url, { method: corpo ? 'POST' : 'GET', headers: { ...(corpo && { 'content-type': 'application/json' }), ...testa }, body: corpo && JSON.stringify(corpo), signal, referrerPolicy: 'no-referrer', credentials: 'omit' }); } catch (e) { throw signal?.aborted ? no('cancelled') : no('rete'); }
  let j; try { j = await r.json(); } catch { if (signal?.aborted) throw no('cancelled'); if (r.ok) throw no('forma'); } if (r.ok) return j;
  const e = (Array.isArray(j) ? j[0] : j)?.error || {}; throw errore(r.status, [e.code, e.type, e.status, ...(Array.isArray(e.details) ? e.details : []).map(d => d.reason)].join(' '), e.message, chiave);
}
function errore(stato, tipo, msg, chiave) {
  if (stato === 401 || /API_KEY_INVALID|invalid_api_key/.test(tipo)) return no('chiave'); if (stato === 402 || /insufficient_quota|billing_error/.test(tipo)) return no('credito'); if (stato === 429) return no('limite');
  if (stato === 403) return no('permesso'); if (stato === 404) return no('modello'); if (stato >= 500) return no('occupato');
  let m = String(msg || 'errore ' + stato); if (chiave) m = m.split(chiave).join('•••'); return no('http', m.slice(0, 220));
}
const aut = c => c.chiave ? { authorization: 'Bearer ' + c.chiave } : {}, G = 'https://generativelanguage.googleapis.com/v1beta/', O = 'https://api.openai.com/v1/';
async function claude(c, f, signal) {
  const { default: A } = await import('@anthropic-ai/sdk'), k = new A({ apiKey: c.chiave, authToken: null, dangerouslyAllowBrowser: true, maxRetries: 1 });
  try { return await f(k); } catch (e) {
    if (e?.code && !(e instanceof A.APIError)) throw e; if (e instanceof A.APIUserAbortError || signal?.aborted) throw no('cancelled'); if (e instanceof A.APIConnectionError) throw no('rete');
    if (e instanceof A.APIError) { const x = e.error?.error || {}; throw errore(e.status || 500, x.type || '', x.message, c.chiave); } throw e;
  }
}

// Elenco dei modelli che la chiave può usare: serve anche da prova del collegamento e non genera nulla.
export async function modelli(c, signal) {
  let l = [], pref;
  if (c.prov === 'claude') { await claude(c, async k => { for await (const m of k.models.list({ limit: 100 }, { signal })) l.push(m.id); }, signal); pref = l.find(m => m === 'claude-opus-5-6') || l.find(m => m.includes('opus')); }
  else if (c.prov === 'openai') {
    const j = await http(O + 'models', { chiave: c.chiave, testa: aut(c), signal }); l = (j.data || []).filter(m => /^(gpt-|o\d|chatgpt)/.test(m.id) && !/audio|realtime|transcribe|tts|image|search|instruct|live|embed|codex/.test(m.id)).sort((a, b) => b.created - a.created).map(m => m.id);
    pref = l.find(m => /^gpt-/.test(m) && !/mini|nano|pro|preview|\d{4}/.test(m));
  } else if (c.prov === 'gemini') {
    const j = await http(G + 'models?pageSize=1000', { chiave: c.chiave, testa: { 'x-goog-api-key': c.chiave }, signal }), v = m => parseFloat(m.match(/gemini-([\d.]+)/)?.[1]) || 0;
    l = (j.models || []).filter(m => m.supportedGenerationMethods?.includes('generateContent')).map(m => m.name.replace(/^models\//, '')).filter(m => /^gemini-/.test(m) && !/image|tts|audio|live|embed|robotics|computer/.test(m)).sort((a, b) => v(b) - v(a) || a.length - b.length);
    pref = l.find(m => !/preview|exp|lite|latest|-\d{3}$/.test(m));
  } else l = ((await http(base(c) + '/models', { chiave: c.chiave, testa: aut(c), signal })).data || []).map(m => m.id);
  if (!l.length) throw no('vuotom'); return { lista: l, pref: pref || l[0] };
}

// Una domanda, una risposta di testo.
export async function chiedi(c, testo, { signal, onText = () => { }, img = null } = {}) {
  let t = '', fine = ''; const tipo = img?.type, b64 = img && await new Promise((ok, ko) => { const f = new FileReader(); f.onload = () => ok(String(f.result).split(',')[1]); f.onerror = ko; f.readAsDataURL(img); }), url = img && `data:${tipo};base64,${b64}`;
  if (c.prov === 'claude') await claude(c, async k => {
    const s = k.beta.messages.stream({ model: c.modello, max_tokens: 32000, betas: ['server-side-fallback-2026-07-01'], fallbacks: 'default', messages: [{ role: 'user', content: img ? [{ type: 'image', source: { type: 'base64', media_type: tipo, data: b64 } }, { type: 'text', text: testo }] : testo }], ...(/^claude-(opus|sonnet|haiku|fable)-(5|4-[678])/.test(c.modello) && { output_config: { effort: 'medium' } }) }, { signal });
    s.on('text', d => onText(t += d)); const m = await s.finalMessage(); t = m.content.filter(b => b.type === 'text').map(b => b.text).join(''); fine = m.stop_reason;
  }, signal);
  else if (c.prov === 'openai') { const j = await http(O + 'responses', { chiave: c.chiave, testa: aut(c), corpo: { model: c.modello, input: img ? [{ role: 'user', content: [{ type: 'input_text', text: testo }, { type: 'input_image', image_url: url }] }] : testo, store: false }, signal }), p = (j.output || []).filter(o => o.type === 'message').flatMap(o => o.content || []); t = p.map(x => x.text || '').join(''); fine = p.some(x => x.type === 'refusal') ? 'refusal' : j.status === 'incomplete' ? (j.incomplete_details?.reason === 'content_filter' ? 'refusal' : 'length') : ''; }
  else if (c.prov === 'gemini') { const j = await http(`${G}models/${encodeURIComponent(c.modello)}:generateContent`, { chiave: c.chiave, testa: { 'x-goog-api-key': c.chiave }, corpo: { contents: [{ role: 'user', parts: [...(img ? [{ inlineData: { mimeType: tipo, data: b64 } }] : []), { text: testo }] }] }, signal }), a = j.candidates?.[0]; t = (a?.content?.parts || []).filter(p => !p.thought).map(p => p.text || '').join(''); fine = j.promptFeedback?.blockReason ? 'refusal' : a?.finishReason || ''; }
  else { const j = await http(base(c) + '/chat/completions', { chiave: c.chiave, testa: aut(c), corpo: { model: c.modello, messages: [{ role: 'user', content: img ? [{ type: 'text', text: testo }, { type: 'image_url', image_url: { url } }] : testo }], stream: false }, signal }), a = j.choices?.[0]; t = a?.message?.content || ''; fine = a?.finish_reason || ''; }
  if (/refusal|SAFETY|PROHIBITED|BLOCKLIST|content_filter/.test(fine)) throw no('refused'); if (/max_tokens|MAX_TOKENS|length|context_window/.test(fine)) throw no('tagliato'); if (!t.trim()) throw no('forma'); return t.trim();
}
export function json(t) { try { return JSON.parse(t.slice(t.indexOf('{'), t.lastIndexOf('}') + 1)); } catch { throw no('forma'); } }
