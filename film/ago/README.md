# L'ago sull'Aletsch

Clip di 6 s (16:9, 24 fps): un ago gigante ricuce con filo rosso un crepaccio del ghiacciaio dell'Aletsch,
poi tira il filo e lo chiude. Ambiente Python e fonti: vedi `../cavatappi/README.md`.

    cd film/ago
    python fetch.py                          # rilievi e cielo
    python neve.py                           # sbuffi di neve
    python scene.py --save out/ago.blend     # scena, con tre telecamere legate ai marcatori
    python ../mac_pacco.py out/ago.blend data/neve ago_mac.blend   # file unico per Blender sul Mac

`agomath.py` tempi e geometria (testati) · `scene.py` ghiacciaio, ago, filo, telecamere (`RIPRESE`; `giro_unico` e' senza stacchi).
Rilievi: AWS Terrain Tiles. Cielo: Poly Haven, CC0.
