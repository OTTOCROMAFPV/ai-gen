# Il cavatappi e la montagna

**Scopo.** Clip di 6 s (16:9, 24 fps, 144 fotogrammi): un cavatappi gigante si avvita
nella Cima Grande di Lavaredo e la stappa. Tutto in codice Python + Blender Cycles, senza Higgsfield.

**Vincoli.** Render locale 720p su CPU; versione finale 1080p/4K sulla GPU dell'utente, dallo stesso progetto.
Idea originale: nessun logo o scena copiata dal video di riferimento.

**Approcci.** (1) Codice + Cycles: scelto, controllo totale e nessun costo. (2) Video generativo: scartato,
fisica e continuita' non controllabili. (3) Eevee: scartato, serve comunque una GPU.

**Azione.** 0-10 discesa · 10-80 avvitamento (un passo d'elica per giro) · 80-92 tensione, crepe ·
92-112 strappo · 112-144 il tappo resta sospeso, cadono rocce e polvere.

**Passi.** 1 `fetch.py` rilievi e satellite → 2 `motion.py` + test → 3 `terrain.py` → 4 `scene.py` →
5 `dust.py` → 6 fotogrammi di prova e anteprima, da approvare → 7 render lungo.

**Decisioni mie.** Tre Cime viste da nord con luce serale; cavatappi a T in acciaio e legno; 1 unita' = 100 m;
quote oltre 2450 m riscalate perche' il rilievo pubblico appiattisce le torri.
