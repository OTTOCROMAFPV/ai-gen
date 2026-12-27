// Memoria del browser, con una di riserva quando è vietata (anteprime di app e posta): lì tutto funziona, ma si perde alla chiusura.
const finta = () => { const m = new Map(); return { get length() { return m.size; }, key: i => [...m.keys()][i] ?? null, getItem: k => m.get(k) ?? null, setItem: (k, v) => { m.set(k, String(v)); }, removeItem: k => { m.delete(k); } }; };
const prendi = n => { try { const s = window[n]; s.getItem('set-virtuale'); return [s, true]; } catch { return [finta(), false]; } };
export const [locale, resta] = prendi('localStorage'), [sessione] = prendi('sessionStorage');
