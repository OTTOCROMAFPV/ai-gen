# Il ferro da stiro che spiana il mare

Un ferro da stiro gigante passa sul mare mosso davanti a Capri e lo lascia liscio come uno specchio. 8 secondi, 24 fps, 1280x720.

- `mare.py`: rilievo di Capri, corsa del ferro e zona stirata (`test_mare.py` li controlla)
- `vapore.py`: vapore in `data/vapore` (circa 1 minuto, 21 MB)
- `scene.py`: costruisce la scena Blender; le onde sono il modificatore Oceano, spianato da Geometry Nodes dove passa la piastra

I Faraglioni sono modellati: nel rilievo pubblico non ci sono.

    python fetch.py
    python vapore.py
    python scene.py --save out/ferro.blend
    python ../mac_pacco.py out/ferro.blend data/vapore out/ferro_mac.blend

Riprese: `macro_piastra` (0-87), `giro_alto` (88-143), `mare_specchio` (144-191); `giro_unico` e' una camera alternativa.
