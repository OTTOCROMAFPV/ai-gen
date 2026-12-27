# Set virtuale: descrivi la scena, scegli l'inquadratura, esporta il playblast

"Set virtuale" è un nome provvisorio. Le voci segnate **[mia]** sono scelte del progettista, non richieste esplicite.

> **Cambio di direzione, 27 dicembre 2026.** Si lavora sull'app locale che l'utente ha già sul Mac, non su una pagina dentro Claude.
> Restano validi ottica, filtri, luci, testo e playblast. `set-virtuale/` è solo un prototipo da cui riprendere i pezzi.

## Intento

Decidere come inquadrare una scena prima di rifarla con l'AI o dal vero: camera, ottica, filtri, luci,
posizione dei soggetti, ambientazione, movimento. Riferimento visivo dell'utente: un post "Where is the camera?"
che analizza un piano di *1917*. In alto ciò che vede la camera, sotto il set 3D visto da fuori con camera, cono
di ripresa e supporto, in mezzo una linea del tempo (gru → a mano → camera car).

Chi la usa: un autore di video AI, da computer e da iPhone.

## Obiettivi

1. **Descrivere a parole** ciò che si vuole e vedere il set costruito.
2. Correggere tutto a mano o con altre frasi.
3. **L'output è un playblast**: un MP4 usabile come video di riferimento in un generatore, o come guida sul set.

**Fuori dalla prima versione:** generazione di immagini o video a pagamento; prompt e scheda tecnica scritta;
importazione di modelli 3D; montaggio di più inquadrature in un unico video; luci che cambiano nel tempo;
acrobazie e combattimenti; passate di profondità e scheletro.

**Sarebbe un fallimento se:** il playblast non corrispondesse al mirino; ottica e distanze fossero inventate; una frase
cancellasse lavoro non citato; servisse saper usare un programma 3D.

## Approcci

| Via | Pro | Contro |
|---|---|---|
| **Pagina privata su Claude (scelta [mia])** | Si apre da computer e telefono; capisce il testo con l'account Claude dell'utente; salva file e progetti | Funziona dentro Claude; ogni frase usa un po' del piano dell'utente |
| Sito proprio con server | Indipendente | Server da gestire e chiave a pagamento per capire il testo |
| Estensione per Blender | Immagini più realistiche | Legata al computer, più lenta, richiede di conoscere Blender |

## Schermata

Telefono, dall'alto: mirino, linea del tempo, set 3D, barra di testo, schede. Da computer: mirino e set affiancati,
linea del tempo sotto, barra di testo e schede a destra. Il set resta sempre visibile mentre si regola.

```
┌──────────────────────────────┐
│ MIRINO   35mm T2.8  fuoco 3 m│
├──────────────────────────────┤
│ ▶ ━━━◆━━━━━━◆━━━━━━━◆━━  10s │
│   GRU    A MANO     CAR      │
├──────────────────────────────┤
│ SET 3D: camera e cono verdi, │
│ soggetti colorati, supporto  │
├──────────────────────────────┤
│ "La camera parte più bassa…" ▸│
│ Camera Ottica Filtri Luci    │
│ Soggetti Ambiente  [Esporta] │
└──────────────────────────────┘
```

Nel set si gira con un dito, si trascinano gli elementi, si pizzica per lo zoom. Nel mirino si trascina per
panoramicare e si pizzica per avvicinare la camera: la focale cambia solo dalla scheda Ottica. Annulla e ripeti
valgono per ogni azione. Interfaccia in italiano, con i termini tecnici abituali.

## Descrizione a testo

Esempio: *"Soldato che corre in trincea verso di noi all'alba, nebbia. Partiamo dalla gru in alto, scendiamo davanti
a lui, poi a mano lo seguiamo di spalle. 35mm, 10 secondi."*

- **Prima frase:** costruisce ambiente, soggetti, luci, camera e movimento.
- **Frasi successive:** cambiano solo ciò che citano. "Più basso", "metti il 50", "aggiungi una donna alla finestra".
- **Risposta:** una riga su cosa è cambiato e cosa è stato deciso in autonomia ("Ho messo l'alba alle 6:30"). Se manca
  un dettaglio, l'app sceglie e lo dice, senza bloccarsi in domande.
- **Annulla** riporta esattamente a prima, con un solo tocco.
- **Elementi che non esistono in libreria:** un volume semplice con misure plausibili e l'etichetta, segnalato nella risposta.
- **Se Claude non è disponibile** o l'utente non dà il permesso: messaggio chiaro, il resto funziona a mano.

Come: il testo e lo stato attuale vanno a Claude (`sample.json`), che restituisce **un elenco di modifiche**, mai una
scena intera sostitutiva dopo la prima. Il modello non sceglie coordinate di camera: indica soggetto, taglio (campo lungo,
figura intera, piano americano, mezza figura, primo piano, dettaglio), lato, altezza, focale e istante. **La distanza la
calcola l'app** da focale, sensore e altezza del soggetto. Ogni modifica è controllata (nomi noti, valori nei limiti);
quelle non valide sono scartate e dichiarate, le altre applicate insieme come un'unica azione annullabile.
Chiamata solo su invio, pulsante per fermarla, nessun tentativo automatico.

## Contenuti

**Camera.** Super 16 (12,52×7,41 mm), Super 35 (24,89×18,66), full frame (36×24), large format 65 (54,12×25,58),
smartphone (9,8×7,3). Formati 16:9, 9:16, 1:1, 1.85, 2.39. ISO 100–6400. Otturatore fisso a 180°.

**Ottiche.** Focali 14, 18, 21, 24, 28, 35, 40, 50, 65, 75, 85, 100, 135; zoom 24–70 e 70–200; valore libero 8–300.
T1.4–T22. Sferiche o anamorfiche 1,3× 1,5× 1,8× 2×. Nessun marchio.
- Area usata = il rettangolo più grande del formato scelto (diviso per l'anamorfosi in orizzontale) dentro il sensore.
- Campo = 2·atan(lato/(2·focale)); in orizzontale il lato è moltiplicato per l'anamorfosi.
- Profondità di campo dalle formule dell'iperfocale, cerchio di confusione = diagonale usata/1500.

**Filtri.** ND 0,3–2,1; polarizzatore (scurisce il cielo, riduce i riflessi); diffusione 1/8–1; graduato ND; CTO, CTB e
colorati. Combinabili fino a tre. L'effetto è indicativo.

**Esposizione.** "Auto" imposta una base; da lì diaframma, ISO e ND schiariscono o scuriscono in stop reali, con indicatore.

**Luci.** Sole (ora e direzione), cielo, softbox, fresnel, tubo neon, lampada pratica, fuoco. Ognuna con intensità,
temperatura 2000–10000 K, colore, posizione, puntamento, acceso/spento. Massimo 8 oltre a sole e cielo.

**Soggetti.** Manichini articolati, altezza 0,8–2,2 m, un colore ciascuno; comparse in grigio, fino a 30. Pose: in piedi,
seduto, accovacciato, in ginocchio, sdraiato, indica, braccia conserte. Sguardo verso un punto, un soggetto o la camera.
Movimenti: fermo, cammina, corre lungo un percorso, con piedi che non scivolano e passo legato alla velocità. Oggetti:
tavolo, sedia, letto, divano, porta, finestra, parete, muretto, auto, albero, roccia, lampione, cassa, volume libero.

**Ambientazioni.** Studio, stanza, strada, vicolo, bosco, deserto, trincea. Volumi semplici in scala reale. Meteo: sereno,
coperto, nebbia, pioggia, neve.

## Movimento

- Durata da 3 a 30 s, 24 fps di base (anche 25 e 30). Posizioni chiave per camera, puntamento, rollio, focale,
  fuoco e soggetti. Curva morbida che passa per ogni posizione senza fermarsi, salvo pausa voluta.
- Puntamento libero o agganciato a un soggetto; fuoco fisso o agganciato.
- **Supporto per ogni tratto**, con modello visibile nel set, limiti e carattere:

| Supporto | Limiti (valori di partenza [mia]) | Carattere |
|---|---|---|
| Treppiede | posizione fissa, 0,4–2 m | solo panoramica e rollio |
| A mano | 0,2–2,1 m, fino a 3 m/s | tremolio e passo |
| Steadicam | 0,4–2,1 m, fino a 4 m/s | oscillazione lenta |
| Dolly | 0,3–2,5 m, fino a 2 m/s | liscio |
| Gru | braccio fino a 9 m dalla base | liscio, ad arco |
| Camera car | 0,3–4 m, fino a 20 m/s | liscio, vibrazione lieve |
| Drone | 1–120 m, fino a 15 m/s | liscio, inclinazione in curva |

Fuori limite, o con la camera dentro muri o persone, l'app avvisa sul tratto ma non impedisce. Il tremolio è regolabile e
calcolato dal tempo, quindi identico in anteprima e nel file.

## Playblast

Esporta la ripresa del mirino fotogramma per fotogramma, quindi senza scatti anche su un telefono lento.

- **MP4 H.264, SDR, senza audio**, lato corto 720 o 1080 px, lati pari. Rientra nei limiti letti oggi dal connettore
  Kling: 3–30 s, lato corto da 700 px (720 per i modelli più vecchi), 24–60 fps, rapporto entro 2,5:1. I modelli Kling meno
  recenti accettano al massimo 10 s, il 4.0 Flash 20 s: l'app lo ricorda oltre queste durate.
- **Aspetto:**
  - **Neutro (predefinito [mia]):** set grigio, un colore per soggetto, luce uniforme, niente filtri né sfocatura. È il
    riferimento più sicuro, perché i generatori copiano anche luci e materiali di ciò che ricevono.
  - **Con luce:** luci, filtri, sfocatura e meteo come nel mirino.
- **Dati a schermo** (spento di base): timecode, focale, sensore, T, fuoco, altezza, supporto. Serve sul set e sostituisce
  la scheda tecnica; non va usato come riferimento AI.
- **Due viste** (facoltativo): mirino sopra e set sotto, come nell'esempio.

Barra di avanzamento e pulsante per annullare. Se il dispositivo non può creare H.264, lo dice e propone un altro browser.

## Progetti

Più scene; ogni scena contiene più inquadrature con miniatura, duplicabili, che condividono set e luci. Salvataggio
automatico privato (`db`, area dell'utente) su computer e telefono, con copia locale se manca la connessione.

## Costruzione

Cartella `set-virtuale/`, pagina composta da moduli JavaScript senza compilazione, three.js su WebGL2 e mediabunny per
l'MP4, versioni bloccate. Un unico stato della scena in JSON alimenta mirino, set, testo, salvataggi ed export. Moduli:
`stato`, `ottica`, `movimento`, `supporti`, `scena3d`, `aspetto`, `testo`, `export`, `interfaccia`. I primi quattro
sono calcolo puro. Permessi della pagina: `sample`, `downloads`, `db`, `user`.

Verificato: H.264 a 1720×720 è codificabile in Chromium; Safari su iPhone dichiara l'encoder video da iOS 16.4.
**Da provare per primo su un iPhone vero:** esportazione e salvataggio dell'MP4 dalla pagina. È il rischio maggiore; se non
funziona ci si ferma e se ne parla.

## Come si verifica

- Test automatici su campo visivo, profondità di campo, anamorfosi, distanza per taglio, percorsi, limiti dei supporti e
  controllo delle modifiche da testo.
- Un export reale controllato con ffprobe (codec, dimensioni, durata, numero di fotogrammi) e confrontato col mirino.
- Dieci frasi di prova, tra cui quella della trincea: scena sensata e nessun elemento non citato modificato.
- Schermate a misura di computer e di iPhone. Almeno 30 fps nell'anteprima su un iPhone recente, da confermare con l'utente.

## Ordine

1. Prova di export su iPhone. 2. Stato, ottica, mirino e set. 3. Movimento e supporti. 4. Playblast completo.
5. Testo. 6. Luci, filtri, altre ambientazioni. 7. Progetti salvati e rifinitura.
