# Aspirapolvere sulla metropoli

Un'aspirapolvere gigante risucchia un mare di nebbia all'alba e scopre una metropoli inventata. 8 secondi, 24 fps, 1280x720.

- `citta.py`: strade, isolati, altezze degli edifici, corsa della spazzola (`test_citta.py` la controlla)
- `nebbia.py`: calcola i volumi della nebbia in `data/nebbia` (circa 3 minuti, 200 MB)
- `scene.py`: costruisce la scena Blender

Riusa aspirapolvere, simulazione e terreno di `../nebbia` (la prima versione, sulle colline della Val d'Orcia).

    python ../nebbia/fetch.py     # rilievi e cielo; copiare ../nebbia/data/sky.hdr in data/
    python nebbia.py
    python scene.py --save out/metropoli.blend
    python ../mac_pacco.py out/metropoli.blend data/nebbia out/metropoli_mac.blend

Riprese: `bocchettone` (0-95, dal bocchettone lungo il tubo fino alla scena intera), `giro_basso` (96-143), `giro_citta` (144-191); `giro_unico` e' una camera alternativa.
