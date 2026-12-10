# Vicolo dopo la pioggia: riaccendere le luci di una foto

Una sola foto di un vicolo bagnato, divisa in uno strato per ogni lampada. Poi ogni luce si
spegne, si attenua o si potenzia in tempo reale, con sfere di luce aggiunte, pioggia,
pozzanghere, nebbia ed effetti della fotocamera.

- **Preprocessing**: Python (numpy, OpenCV, scikit-image), cartella `preprocess/`
- **Viewer**: three.js r181 (`WebGPURenderer` + TSL), Vite, TypeScript, cartella `web/`

```
preprocess/
  make_synthetic.py   scena sintetica che sostituisce le immagini di Nano Banana (per i test)
  separate_lights.py  allineamento, guadagno, sottrazione, macchioline, LED -> web/public/scene
  compare_web.py      confronta i render del browser con i riferimenti offline
  common.py           sRGB <-> lineare, I/O, formula di composizione di riferimento
web/
  src/composite.ts    shader TSL: formula di visualizzazione, sfere, pioggia, pozzanghere, nebbia
  src/post.ts         modalità fotocamera: originale / foto / sorveglianza
  src/lights.ts       comportamento delle lampade (incandescenza, sodio, fluorescente, insegna, LED)
  src/ui.ts           pannello di controllo
  scripts/verify.mjs  render alla risoluzione nativa per i controlli bit a bit
  scripts/record.mjs  video a passo fisso (30 fps, 1080p) -> ffmpeg
```

## Avvio rapido

```bash
pip install numpy opencv-python-headless scikit-image scipy
cd preprocess
python3 make_synthetic.py      # oppure metti le tue immagini in preprocess/input/
python3 separate_lights.py     # scrive web/public/scene/

cd ../web
npm install
npm run dev                    # http://127.0.0.1:5173
npm run verify                 # controllo di esattezza
npm run record -- --out demo.mp4
```

## Le tue immagini

Metti in `preprocess/input/`:

| file | contenuto |
|---|---|
| `original.png` | la foto con tutte le luci accese (es. 2720×1530) |
| `off_<id>.png` | una per luce: «spegni solo questa luce, non cambiare nient'altro». Ogni richiesta parte da una nuova diramazione della chat, dalla prima risposta |
| `normal.png` | normali in spazio camera, RGB = n·0,5+0,5, +Z verso la camera |
| `depth_mm.png` | profondità z in millimetri, PNG a 16 bit (da una mappa in metri: `m * 1000`) |
| `lights.json` | `[{"id": "sodium", "name": "Lampione al sodio", "type": "sodium"}, ...]` |

`type` può essere `incandescent`, `sodium`, `fluorescent`, `sign` o `led`. Campi facoltativi:
`"pos": [x, y, z]` in metri, se la profondità sotto la lampada non è affidabile (ad esempio una
lampada sospesa davanti al cielo); `"color": [r, g, b]`; `"core_fix": true` e
`"core_hint_px": [x, y]` per una lampada il cui nucleo luminoso non sparisce dall'immagine
«spenta» (vedi sotto). Per immagini grandi conviene `--geom-scale 2`.

## Separazione delle luci (`separate_lights.py`)

Per ogni luce, in spazio lineare:

1. **Allineamento**: `skimage.registration.phase_cross_correlation(upsample_factor=50)` sulla
   radice della luminanza, con finestra di Hann. `cv2.phaseCorrelate` sovrastima i piccoli
   spostamenti di circa 1,7 volte. Sul set sintetico l'errore è di circa 0,1 px.
2. **Guadagno**: ogni modifica scurisce tutta l'immagine del 3–5%. Una luce può solo aggiungere,
   quindi P/O è sopra il guadagno vero dove la luce arriva, e coincide con esso dove non arriva.
   La zona non illuminata è il 15% più basso della mappa dei rapporti (leggermente sfocata):
   lì si prende la mediana dei rapporti pixel per pixel, canale per canale.
3. **Strato**: `L = max(P − O·gain, 0)`.
4. **Macchioline**: componenti connesse del residuo passa-alto. Si eliminano quelle con una
   quota trascurabile dell'energia dello strato ma che sporgono molto dal livello locale
   (rapporto energetico).
5. **Nuclei saturi**: dove P è bruciato (=1), lo scurimento del 3–5% «desatura» l'altra
   immagine, e ogni errore residuo diventerebbe un anello. Si azzerano i pixel saturi in
   entrambe le immagini e i nuclei delle *altre* lampade, più un margine di 3 px.
6. **LED lontano**: Nano Banana toglie solo l'alone, mai il nucleo. Lo script trova il nucleo
   saturo più vicino al centro dell'alone sparito e lo ricostruisce (inpainting) nell'immagine
   «spenta», così lo strato contiene anche il nucleo.

Gli strati vengono salvati in float16 RGBA compressi gzip (`.f16z`, quasi tutti zeri: da 0,5 a
1,5 MB ciascuno). Esporta anche gli aloni sfocati (atlas a 1/8), profondità+normali e due
render di riferimento offline.

## Formula di visualizzazione (`web/src/composite.ts`)

P = foto, L_i = strati, k_i = luminosità (0–2), t_i = tinta della lampada.

- Spegnimento/attenuazione, in lineare: `D = max(P + Σ (min(k_i,1)·t_i − 1)·L_i, 0)`
- Potenziamento, in HDR con Reinhard reversibile (K = 0,97):
  `toHDR(y) = y / (1 − K·y)`, `toDisplay(x) = x / (1 + K·x)`
  `out = toDisplay( toHDR(D) + Σ max(k_i−1, 0)·t_i·(toHDR(P) − toHDR(max(P − L_i, 0))) )`

Sommare le differenze di *spegnimento* in HDR sottrae troppo dove le luci si sovrappongono e
annerisce quelle zone: per questo lo spegnimento resta in lineare.

### Controlli (`npm run verify`)

Il viewer viene renderizzato alla risoluzione della foto e confrontato pixel per pixel:

| caso | risultato |
|---|---|
| tutte le luci a k = 1 vs `original.png` | **0/255** su ogni pixel |
| tutte spente vs render offline (`compose()` in Python) | entro **±1/255** |
| k misti (`testK`) vs render offline | entro **±1/255** |

Due dettagli necessari per arrivarci:
- la foto è caricata come texture sRGB, con decodifica hardware e uscita senza tone mapping;
- alla risoluzione nativa i texel vengono letti senza filtro: vicino al bianco la curva Reinhard
  inversa ha pendenza ~1000, e il filtro bilineare introduce errori visibili.

## Effetti

- **Sfere di luce**: posizione 3D di ogni pixel ricostruita dalla profondità (35 mm equivalenti,
  camera a 0,86 m). Diffusa + GGX (strada bagnata con rugosità 0,09) + ombre di contatto
  tracciate in 18 passi nella mappa di profondità, più un riflesso allungato verticalmente
  sulla strada. Clic su «Aggiungi sfera», poi sulla foto; si trascinano col mouse.
- **Pioggia**: 8 strati di striature da 1,5 a 16 m. Con otturatore a 1/50 s e 5,5–9,5 m/s le
  striature sono lunghe 11–19 cm. Sfocatura a lente sottile attorno al piano focale (6 m):
  più spesse, più tenui e più morbide. Ogni luce le illumina con la funzione di fase di
  Henyey-Greenstein (g = 0,75), quindi brillano solo le gocce controluce.
- **Pozzanghere**: increspature ad anelli che deformano le coordinate UV della foto.
- **Nebbia**: `1 − exp(−densità·profondità)`, mescolata con l'alone sfocato di ogni luce.
- **Foto**: bloom con soglia, vignettatura cos⁴, rumore di scatto (√segnale) + rumore di lettura
  in lineare. **Sorveglianza**: 640×360, distorsione a botte, bassa saturazione, linee di
  scansione, OSD.
- **Lampade**: l'incandescenza diventa più rossastra quando si attenua (Planck, 2700 K → ~1700 K);
  il sodio parte rosso e diventa arancione in ~3 s; fluorescenti e insegne lampeggiano qualche
  volta all'accensione (sequenza deterministica). A k = 1 la tinta vale esattamente (1, 1, 1).

## Video (`npm run record`)

Un fotogramma alla volta con passo fisso (30 fps, 1920×1080), PNG passati a ffmpeg (x264,
CRF 17). Pannello e cursore sono l'interfaccia reale, con eventi del puntatore reali. Solo il
percorso del cursore è prestabilito (`TIMELINE` in `scripts/record.mjs`).

In Chromium headless WebGPU gira su SwiftShader e il canvas WebGPU non compare negli
screenshot, quindi `verify` e `record` usano il backend WebGL2 di `WebGPURenderer` (stesso
shader TSL). Su una macchina con GPU usa `--webgpu`.
