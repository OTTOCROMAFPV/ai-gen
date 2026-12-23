# Il fiammifero che accende l'alba

Un fiammifero gigante si strofina di notte sul Merrick Butte (Monument Valley), prende fuoco in macro, la camera entra nella fiamma e ne esce all'alba. 8 secondi, 24 fps, 1280x720.

- `roccia.py`: rilievo, gesto del fiammifero, tempi e camera macro (`test_roccia.py` li controlla)
- `fiamma.py`: fiamma e fumo in `data/fiamma` (circa 7 minuti, 54 MB)
- `scene.py`: costruisce la scena Blender

I rilievi vicini sono veri; i torrioni all'orizzonte sono copie ruotate di quelli veri, aggiunte per comporre l'alba.

    python fetch.py
    python fiamma.py
    python scene.py --save out/fiammifero.blend
    python ../mac_pacco.py out/fiammifero.blend data/fiamma out/fiammifero_mac.blend

Riprese: `macro_fiamma` (0-131, lungo il bastoncino, capocchia in macro, dentro la fiamma e fuori), `alba_larga` (132-191); `giro_unico` e' una camera alternativa.
