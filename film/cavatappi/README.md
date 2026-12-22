# Il cavatappi e la montagna

Clip di 6 s (16:9, 24 fps) costruita tutta in codice con Blender Cycles.

## Preparazione (Python 3.13)
    cd film/cavatappi
    python3.13 -m venv venv && source venv/bin/activate
    pip install bpy numpy scipy pillow rasterio pytest
    python fetch.py                                            # rilievi, satellite, cielo
    python dust.py                                             # polvere
    python scene.py --save out/cavatappi.blend                 # scena

## Render (serve ffmpeg)
    python render.py out/cavatappi.blend --width 1920 --samples 96 --gpu --out out/finale

`--width 3840` per il 4K. Se si interrompe, rilancialo: salta i fotogrammi gia' fatti.
Anteprima veloce: `--width 512 --samples 8 --fast --step 2`.

## File
`motion.py` tempi e movimento · `terrain.py` montagna, tappo, crepe · `scene.py` materiali, luci, camera, rocce ·
`dust.py` polvere · `render.py` sequenza e mp4

## Fonti
Rilievi: AWS Terrain Tiles (Mapzen). Satellite: contiene dati Copernicus Sentinel 2023 modificati.
Cielo: Poly Haven, CC0.
