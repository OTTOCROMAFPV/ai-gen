# Set virtuale: prototipo

Prova da cui riprendere i pezzi, non un prodotto finito. Si apre servendo la cartella, oppure come file unico con un doppio clic:
`node pacchetto.mjs <node_modules con three 0.181.2, mediabunny 1.25.0, esbuild> "Set virtuale.html"`.
Fuori da Claude il testo passa dal modello collegato con «+ Aggiungi LLM»; senza collegamento passa dagli appunti: l'app copia la richiesta,
si incolla in una chat e si riporta la risposta. Per il file unico serve anche `@anthropic-ai/sdk` 1.25.0 in node_modules.

- `logica.js`: calcolo puro, senza dipendenze. Sensori, focali, anamorfiche, profondità di campo, esposizione in stop,
  distanza della camera a partire dal taglio, supporti con limiti e tremolio, avvisi, modifiche da testo controllate (`applica`, `istruzioni`).
- `llm.js`: collegamento facoltativo a Claude, OpenAI, Gemini o un servizio compatibile (anche locale) con la chiave di chi usa l'app.
  La chiave sta in sessionStorage, o in localStorage in chiaro se si sceglie di ricordarla; non entra nella scena, nella richiesta o negli errori.
  L'elenco dei modelli arriva dal servizio. Claude usa l'SDK ufficiale, Opus 5.6 se disponibile (conserva i dati 30 giorni) e il ripiego
  automatico su un altro modello Claude se una richiesta viene rifiutata.
- Scene: ognuna ha una voce in localStorage e si salva da sola a ogni modifica. «Salva» fissa il punto a cui torna «Reset scena».
  Si possono anche salvare e aprire come file JSON; i file aperti passano da `pulisci`, che accetta solo valori previsti.
- `seedance.js`: scrive il prompt per Seedance dalla scena (playblast come `@Video1`, immagini di personaggi e luogo come `@ImageN`).
- `immagini.js`: immagini di riferimento in IndexedDB (la scena tiene solo i codici) e zip con playblast, immagini e prompt.
- `parole.js`: senza LLM capisce le frasi più comuni in italiano e crea la scena.
- `memoria.js`: localStorage, con una memoria di riserva dove è vietato (anteprime).
- `luoghi.js`: 30 luoghi aggiunti (compresi la barca e il mare aperto, con onde che seguono il meteo), le parole che li richiamano e il testo inglese; `luoghi3d.js`: le loro forme.
- `scheletro.js`: ossa e giunti per lo stile Scheletro, agganciati allo stesso manichino.
- `stili.js`: gli otto stili del playblast (pillole, pillole col set a colori, scheletro, matita, inchiostro, fantasmi, set vuoto, depth map).
- `modelli.js`: 68 modelli pronti (scene, azione, piani sequenza, prodotto); `modelli/`: le anteprime animate, 12 fotogrammi in una griglia 4×3.
  Ogni modello apre una scena nuova. Dopo una modifica a un modello la sua anteprima va rifatta.
- `mani.js`: mani snodate e braccia che raggiungono la presa. Un luogo dichiara dove ci si può aggrappare in `userData.prese`
  (cavi e ringhiere); senza un cavo vicino, chi lo tiene ne ha uno suo.
- `mosse.js`: le mosse di camera pronte per tutta la scena.
- `corredo.js`: camere e filtri tra cui scegliere, con testo inglese ed effetto nel mirino.
- `scena.js`: three.js. Ambienti, manichini, luci, meteo, sfocatura e filtri, aspetto neutro o con luce.
- `diga.js`: diga che crolla e tormenta di sabbia, calcolate solo dal tempo.
- `app.js`, `index.html`: interfaccia sullo schema del Blockout editor di Studio AI (3D, Final Shot, pianta, timeline a tracce) ed export MP4 con WebCodecs e mediabunny.
  Rispetto all'originale mancano: velocità modificabile dal grafico, livelli e invio a Studio AI.

Provato: calcoli sulla scena iniziale, 38 ambienti, 30 camere, 47 filtri, otto stili, 24 mosse pronte, 68 modelli, stacchi, foglio di schizzi, modifiche applicate con risposte simulate, annulla, export neutro
(H.264, 1280×720, 24 fps, 72 fotogrammi per 3 s).
Provato anche come file unico aperto dal disco in Chromium. Non provato: frasi vere con Claude, Safari, Mac, telefono.
LLM: provati con risposte simulate collegamento, «Migliora prompt», «Crea», errori e cancellazione della chiave per i quattro servizi; con i server veri
di Claude, OpenAI e Gemini solo il rifiuto di una chiave finta. Non provato: una risposta vera e un modello locale.
