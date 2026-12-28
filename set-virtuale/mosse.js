// Mosse di camera pronte per tutta la scena. Ogni posizione: [quando 0-1, { taglio, lato, alt, mm, sup, … }]; distanze e punti li calcola l'app sul soggetto.
const giro = (da, a, n, o) => Array.from({ length: n + 1 }, (_, i) => [i / n, { ...o, lato: da + (a - da) * i / n }]);
export const PRONTE = {
  orbita: ['Giro completo intorno', 'Intorno', giro(0, 355, 6, { sup: 'steadicam', taglio: 'FI', mm: 32, alt: 1.4 })],
  mezza: ['Mezzo giro, da davanti a dietro', 'Intorno', giro(10, 175, 3, { sup: 'steadicam', taglio: 'PA', mm: 35, alt: 1.5 })],
  bullet: ['Bullet time', 'Intorno', [[0, { taglio: 'FI', lato: -60, mm: 28, alt: 1.2, sup: 'dolly' }], [.25, { taglio: 'FI', lato: -40, mm: 28, alt: 1.1, sup: 'dolly' }], [.4, { taglio: 'FI', lato: 50, mm: 26, alt: 1, sup: 'dolly' }], [.55, { taglio: 'FI', lato: 140, mm: 26, alt: 1, sup: 'dolly' }], [.7, { taglio: 'FI', lato: 230, mm: 26, alt: 1.1, sup: 'dolly' }], [1, { taglio: 'FI', lato: 260, mm: 28, alt: 1.3, sup: 'dolly' }]]],
  spirale: ['Spirale che scende sul volto', 'Intorno', [[0, { taglio: 'CL', lato: 160, mm: 24, alt: 6, sup: 'drone' }], [.35, { taglio: 'CM', lato: 100, mm: 28, alt: 3.6, sup: 'drone' }], [.7, { taglio: 'MF', lato: 45, mm: 35, alt: 2, sup: 'drone' }], [1, { taglio: 'PP', lato: 12, mm: 50, alt: 1.6, sup: 'drone' }]]],
  arco: ['Arco lento sul primo piano', 'Intorno', giro(-40, 40, 2, { sup: 'dolly', taglio: 'PP', mm: 65, alt: 1.6 })],
  spinta: ['Avvicinamento lento al volto', 'Avanti e indietro', [[0, { taglio: 'MF', lato: 8, mm: 40, sup: 'dolly' }], [1, { taglio: 'PP', lato: 8, mm: 40, sup: 'dolly' }]]],
  corsa: ['Entrata veloce', 'Avanti e indietro', [[0, { taglio: 'CL', lato: 20, mm: 24, alt: .8, sup: 'steadicam' }], [.3, { taglio: 'CL', lato: 18, mm: 24, alt: .8, sup: 'steadicam' }], [.5, { taglio: 'MF', lato: 8, mm: 24, alt: 1.4, sup: 'steadicam' }], [1, { taglio: 'PP', lato: 5, mm: 28, alt: 1.5, sup: 'steadicam' }]]],
  lascia: ['Si allontana e lo lascia solo', 'Avanti e indietro', [[0, { taglio: 'PP', lato: 0, mm: 35, sup: 'dolly' }], [.3, { taglio: 'MF', lato: 0, mm: 35, sup: 'dolly' }], [1, { taglio: 'CL', lato: 0, mm: 28, alt: 2.4, sup: 'dolly' }]]],
  vertigo: ['Effetto Vertigo', 'Avanti e indietro', [[0, { taglio: 'MF', lato: 5, mm: 85, sup: 'dolly' }], [1, { taglio: 'MF', lato: 5, mm: 21, sup: 'dolly' }]]],
  zoom: ['Zoom lento', 'Avanti e indietro', [[0, { taglio: 'FI', lato: 15, mm: 28, sup: 'treppiede' }], [1, { taglio: 'FI', lato: 15, mm: 85, sup: 'treppiede', zoom: 1 }]]],
  spalle: ['Lo segue di spalle', 'Segui', [[0, { taglio: 'PA', lato: 172, mm: 32, alt: 1.6, sup: 'steadicam' }], [1, { taglio: 'MF', lato: 176, mm: 32, alt: 1.6, sup: 'steadicam' }]]],
  precede: ['Lo precede guardandolo', 'Segui', [[0, { taglio: 'FI', lato: 6, mm: 35, alt: 1.4, sup: 'steadicam' }], [1, { taglio: 'MF', lato: 4, mm: 35, alt: 1.5, sup: 'steadicam' }]]],
  fianco: ['Di fianco, stesso passo', 'Segui', [[0, { taglio: 'FI', lato: 90, mm: 40, alt: 1.3, sup: 'dolly' }], [1, { taglio: 'FI', lato: 90, mm: 40, alt: 1.3, sup: 'dolly' }]]],
  supera: ['Da dietro lo supera e si gira', 'Segui', [[0, { taglio: 'PA', lato: 175, mm: 30, alt: 1.6, sup: 'steadicam' }], [.45, { taglio: 'MF', lato: 110, mm: 30, alt: 1.6, sup: 'steadicam' }], [.75, { taglio: 'MF', lato: 40, mm: 32, alt: 1.6, sup: 'steadicam' }], [1, { taglio: 'PP', lato: 8, mm: 40, alt: 1.6, sup: 'steadicam' }]]],
  basso: ['Raso terra, all’inseguimento', 'Segui', [[0, { taglio: 'FI', lato: 160, mm: 21, alt: .3, sup: 'steadicam' }], [1, { taglio: 'PA', lato: 130, mm: 21, alt: .35, sup: 'steadicam' }]]],
  nervosa: ['A mano, dentro l’azione', 'Segui', [[0, { taglio: 'MF', lato: 40, mm: 32, sup: 'mano' }], [.35, { taglio: 'PP', lato: 15, mm: 32, sup: 'mano' }], [.65, { taglio: 'MF', lato: -35, mm: 32, sup: 'mano' }], [1, { taglio: 'PP', lato: -10, mm: 32, sup: 'mano' }]]],
  gruSu: ['Gru che sale e rivela il luogo', 'In verticale', [[0, { taglio: 'MF', lato: 160, mm: 28, alt: 1.5, sup: 'gru' }], [.35, { taglio: 'PA', lato: 165, mm: 28, alt: 2.4, sup: 'gru' }], [1, { taglio: 'CL', lato: 175, mm: 24, alt: 6.5, sup: 'gru' }]]],
  gruGiu: ['Gru che scende sul soggetto', 'In verticale', [[0, { taglio: 'CL', lato: 25, mm: 24, alt: 6, sup: 'gru' }], [1, { taglio: 'MF', lato: 10, mm: 35, alt: 1.6, sup: 'gru' }]]],
  gruFrusta: ['Gru, segue, frustata finale', 'In verticale', [[0, { taglio: 'CL', lato: 175, mm: 24, alt: 6, sup: 'gru' }], [.35, { taglio: 'PA', lato: 170, mm: 28, alt: 1.8, sup: 'steadicam' }], [.7, { taglio: 'MF', lato: 160, mm: 30, alt: 1.6, sup: 'steadicam' }], [.78, { taglio: 'MF', lato: 80, mm: 30, alt: 1.6, sup: 'steadicam' }], [.86, { taglio: 'MF', lato: 5, mm: 32, alt: 1.6, sup: 'steadicam' }], [1, { taglio: 'PP', lato: 0, mm: 35, alt: 1.6, sup: 'steadicam' }]]],
  piedi: ['Dai piedi al volto', 'In verticale', [[0, { taglio: 'MF', lato: 20, mm: 40, alt: .25, inclina: -28, sup: 'dolly' }], [1, { taglio: 'MF', lato: 12, mm: 40, alt: 1.6, sup: 'dolly' }]]],
  eroe: ['Dal basso, eroico', 'In verticale', [[0, { taglio: 'PA', lato: 25, mm: 24, alt: .3, sup: 'dolly' }], [1, { taglio: 'MF', lato: 8, mm: 24, alt: .5, sup: 'dolly' }]]],
  drone: ['Drone che arriva da lontano', 'In verticale', [[0, { taglio: 'CL', lato: 30, mm: 21, alt: 12, dist: 24, sup: 'drone' }], [.6, { taglio: 'CL', lato: 15, mm: 24, alt: 5, dist: 11, sup: 'drone' }], [1, { taglio: 'FI', lato: 5, mm: 28, alt: 2, sup: 'drone' }]]],
  storto: ['Orizzonte che si inclina', 'Tensione', [[0, { taglio: 'MF', lato: 25, mm: 32, rollio: 0, sup: 'dolly' }], [1, { taglio: 'PP', lato: 5, mm: 32, rollio: 18, sup: 'dolly' }]]],
  lontano: ['Spiato da lontano', 'Tensione', [[0, { taglio: 'FI', lato: 60, mm: 135, sup: 'mano' }], [1, { taglio: 'PA', lato: 50, mm: 135, sup: 'mano' }]]]
};
/** Le posizioni pronte per l'operazione «inquadrature». */
export const posizioni = (id, dur, s) => PRONTE[id][2].map(([u, o]) => { const { zoom, ...k } = o; return { ...k, s, t: +(u * dur).toFixed(2) }; });
