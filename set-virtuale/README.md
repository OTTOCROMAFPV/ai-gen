# Set virtuale: prototipo

Prova da cui riprendere i pezzi, non un prodotto finito. Si apre servendo la cartella, oppure come file unico con un doppio clic:
`node pacchetto.mjs <node_modules con three 0.181.2, mediabunny 1.25.0, esbuild> "Set virtuale.html"`.
Fuori da Claude il testo passa dagli appunti: l'app copia la richiesta, si incolla in una chat e si riporta la risposta.

- `logica.js`: calcolo puro, senza dipendenze. Sensori, focali, anamorfiche, profondità di campo, esposizione in stop,
  distanza della camera a partire dal taglio, supporti con limiti e tremolio, avvisi, modifiche da testo controllate (`applica`, `istruzioni`).
- `scena.js`: three.js. Ambienti, manichini, luci, meteo, sfocatura e filtri, aspetto neutro o con luce.
- `diga.js`: diga che crolla e tormenta di sabbia, calcolate solo dal tempo.
- `app.js`, `index.html`: interfaccia sullo schema del Blockout editor di Studio AI (3D, Final Shot, pianta, timeline a tracce) ed export MP4 con WebCodecs e mediabunny.
  Rispetto all'originale mancano: tagli, velocità modificabile dal grafico, livelli e invio a Studio AI.

Provato: calcoli sulla scena iniziale, sette ambienti, modifiche applicate con risposte simulate, annulla, export neutro
(H.264, 1280×720, 24 fps, 72 fotogrammi per 3 s).
Provato anche come file unico aperto dal disco in Chromium. Non provato: frasi vere con Claude, Safari, Mac, telefono.
