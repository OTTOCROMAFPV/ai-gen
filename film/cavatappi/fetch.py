"""Scarica rilievi (AWS Terrain Tiles) e satellite (Sentinel-2 L2A) delle Tre Cime in data/."""
import io, math, os, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image

LAT, LON = 46.6187, 12.3028
D = Path(__file__).parent / "data"
S2 = "https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/32/T/QS/"
SCENE = "2023/9/S2A_32TQS_20230910_0_L2A"  # giornata limpida

def tile_xy(z):
    n = 2 ** z
    return (LON + 180) / 360 * n, (1 - math.asinh(math.tan(math.radians(LAT))) / math.pi) / 2 * n

def dem_tile(a):
    url = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/%d/%d/%d.png" % a
    i = np.asarray(Image.open(io.BytesIO(urllib.request.urlopen(url, timeout=40).read())).convert("RGB")).astype(float)
    return i[..., 0] * 256 + i[..., 1] + i[..., 2] / 256 - 32768

def sky():
    """Cielo HDRI CC0 di Poly Haven."""
    url = "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/8k/kloppenheim_06_puresky_8k.hdr"
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=120) as r:
        (D / "sky.hdr").write_bytes(r.read())

def dem():
    for z, r in ((14, 2), (12, 3)):
        cx, cy = tile_xy(z); x0, y0 = int(cx) - r, int(cy) - r; n = 2 * r + 1
        with ThreadPoolExecutor(8) as p:
            t = list(p.map(dem_tile, [(z, x0 + i, y0 + j) for j in range(n) for i in range(n)]))
        h = np.vstack([np.hstack(t[j * n:(j + 1) * n]) for j in range(n)])
        np.savez_compressed(D / f"dem{z}.npz", h=h, cx=(cx - x0) * 256, cy=(cy - y0) * 256,
                            mpp=156543.034 * math.cos(math.radians(LAT)) / 2 ** z)

def satellite(half=1200):
    """Riflettanza lineare RGB (B04,B03,B02), +-12 km a 10 m/px centrata su LAT, LON."""
    os.environ["GDAL_DISABLE_READDIR_ON_OPEN"] = "EMPTY_DIR"
    import rasterio
    from rasterio.warp import transform
    from rasterio.windows import Window
    def band(b):
        with rasterio.open(f"{S2}{SCENE}/{b}.tif") as d:
            (x,), (y,) = transform("EPSG:4326", d.crs, [LON], [LAT]); r, c = d.index(x, y)
            return d.read(1, window=Window(c - half, r - half, 2 * half, 2 * half), boundless=True)
    with ThreadPoolExecutor(3) as p:
        return np.dstack(list(p.map(band, ("B04", "B03", "B02")))).astype(np.float32) / 10000

if __name__ == "__main__":
    D.mkdir(exist_ok=True)
    sky(); dem(); np.savez_compressed(D / "sat.npz", rgb=satellite())
