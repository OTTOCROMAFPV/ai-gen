// Aspetto del set e modo di disegnare le persone si scelgono separati; ogni coppia ha il suo nome
export const ASPETTI = { colori: 'Colori', clay: 'Clay', neutro: 'Neutro', sketch: 'Disegno', depth: 'Depth map' }, CORPI = { scheletro: 'scheletro', pillola: 'pillola', figura: 'figura intera' };
const NOTI = { colori: { figura: 'luce', pillola: 'pillolecol' }, neutro: { figura: 'neutro', pillola: 'pillole' }, sketch: { figura: 'inchiostro' }, depth: { figura: 'profondita' } };
export const unisci = (a, c) => NOTI[a]?.[c] || `${a}_${c}`;
export const PARTI = Object.fromEntries(Object.keys(ASPETTI).flatMap(a => Object.keys(CORPI).map(c => [unisci(a, c), [a, c]])));
export const parti = st => PARTI[st] || ['', st === 'scheletro' ? 'scheletro' : 'figura'];
