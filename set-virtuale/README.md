# Set virtuale: prototipo

Prova da cui riprendere i pezzi, non un prodotto finito. Si apre servendo la cartella (`npx serve set-virtuale`).

- `logica.js`: calcolo puro, senza dipendenze. Sensori, focali, anamorfiche, profondità di campo, esposizione in stop,
  distanza della camera a partire dal taglio, supporti con limiti e tremolio, avvisi, modifiche da testo controllate (`applica`, `istruzioni`).
- `scena.js`: three.js. Ambienti, manichini, luci, meteo, sfocatura e filtri, aspetto neutro o con luce.
- `app.js`: interfaccia ed export MP4 con WebCodecs e mediabunny.

Provato: calcoli sulla scena iniziale, sette ambienti, modifiche applicate con risposte simulate, annulla, export neutro
(H.264, 1280×720, 24 fps, 72 fotogrammi per 3 s).
Non provato: frasi vere con Claude, telefono, iPhone. Difetto noto: in strada e vicolo la vista del set può finire dentro i palazzi.
