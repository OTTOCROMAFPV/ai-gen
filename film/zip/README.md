# La zip sulla Marmolada

Clip di 6 s (16:9, 24 fps): una zip gigante scende dalla cresta innevata, apre la neve come un telo,
stacca una valanga e scopre la primavera. Ambiente Python e fonti: vedi `../cavatappi/README.md`.

    cd film/zip
    python fetch.py                          # rilievi e cielo
    python avalanche.py                      # valanga
    python scene.py --save out/zip.blend     # scena
    python ../cavatappi/render.py out/zip.blend --width 1920 --samples 96 --gpu --out out/finale

`zipmath.py` tempi e geometria dell'apertura (testati) · `scene.py` telo, cursore, prato, alberi, luci, camera ·
`avalanche.py` neve polverosa. Rilievi: AWS Terrain Tiles. Cielo: Poly Haven, CC0.
