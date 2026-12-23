# La coperta di neve in Engadina

Clip di 6 s (16:9, 24 fps): due mollette da bucato giganti pizzicano la neve e la ripiegano come una coperta;
sotto, una fodera a quadri e la valle estiva col lago di Silvaplana. Ambiente Python e fonti: vedi `../cavatappi/README.md`.

    cd film/coperta
    python fetch.py                             # rilievi e cielo
    python tessuto.py                           # simulazione della coperta (circa 2 minuti)
    python neve.py                              # neve in volo
    python scene.py --save out/coperta.blend    # scena, con tre telecamere legate ai marcatori
    python ../mac_pacco.py out/coperta.blend data/neve coperta_mac.blend

`valle.py` terreno, tempi e mollette (testati) · `tessuto.py` tessuto XPBD · `scene.py` materiali, alberi, case, barche, telecamere.
Usa funzioni di `../zip` e `../ago`. Rilievi: AWS Terrain Tiles. Cielo: Poly Haven, CC0.
