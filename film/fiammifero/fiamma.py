"""Fiamma e fumo del fiammifero, in coordinate della capocchia; volumi OpenVDB in data/fiamma."""
import sys, time
from pathlib import Path
import numpy as np
import bpy
if bpy.app.module: sys.path.append(str(Path(bpy.utils.system_resource("SCRIPTS")).parent / f"python/lib/python{sys.version_info[0]}.{sys.version_info[1]}/site-packages"))
import openvdb as vdb
import roccia as A
T = A.T; DIR = A.HERE / "data/fiamma"; VOX = .085; LO = np.array([-3.4, -3.4, -1.5]); SHAPE = (80, 80, 112); RISE = .42      # la fiamma sale di RISE unita' a fotogramma

def field(f):
    X, Y, Z = np.meshgrid(*(LO[i] + VOX * (np.arange(SHAPE[i]) + .5) for i in range(3)), indexing="ij"); a = A.fire(f)
    if a <= 0: return None, None
    # la fiamma resta indietro rispetto alla capocchia che si muove
    zz = LO[2] + VOX * (np.arange(SHAPE[2]) + .5); h0 = A.head(f); lag = np.array([(A.head(f - max(0, z) / RISE * .55) - h0)[:2] for z in zz]); lag *= np.minimum(1, 1.9 / np.maximum(1e-6, np.linalg.norm(lag, axis=1)))[:, None]
    x, y = X - lag[:, 0], Y - lag[:, 1]; up = np.clip((Z + .4) / 4, 0, 1.6); t = f * RISE
    x = x + up * .75 * T.fbm(x * .42, y * .42, Z * .40 - t * .40, 3) + .10 * np.sin(f * .31) * up; y = y + up * .75 * T.fbm(x * .42 + 9, y * .42, Z * .40 - t * .40 + 5, 3); r = np.hypot(x, y)
    flare = max(0., a - 1); H = 5.4 * min(1, a) + .5 * np.sin(f * .47) * min(1, a) + 1.0 * flare; s = np.clip((Z + 1.05) / (H + 1.05), 0, 1); R = (1.42 + .75 * flare) * min(1, .3 + a) * 1.75 * s ** .55 * (1 - s) ** .72
    edge = r + (.10 + .30 * flare) * (1 + up) * T.fbm(X * 1.1, Y * 1.1, Z * .75 - t * .75, 4); body = np.clip(1 - edge / np.maximum(R, 1e-3), 0, 1) * (s < 1)
    fil = T.fbm(x * 1.5, y * 1.5, Z * .42 - t * .42, 4, ridged=True); flame = T.sstep(0, .42, body) * (.40 + .85 * np.clip(fil * 1.25, 0, 1)) * (.55 + .45 * T.sstep(-.4, 1.6, Z))
    # vampata: palla di fuoco turbolenta nei primi fotogrammi
    b = np.exp(-((f - A.ACCENDE - 3) / 3.6) ** 2); q = np.sqrt(X ** 2 + Y ** 2 + (Z - .5) ** 2) / (1.0 + .20 * max(0, f - A.ACCENDE + 1)); ball = np.clip(1.15 - q + .75 * T.fbm(X * .9, Y * .9, Z * .9 - t * .5, 5), 0, 1) * b; flame = np.maximum(flame, T.sstep(.05, .8, ball))
    rs = np.hypot(x, y) / (.7 + .30 * np.clip(Z, 0, 9)); smoke = np.clip(T.fbm(x * .8, y * .8, Z * .5 - t * .5, 5) * 1.6 + .25, 0, 1) * np.exp(-rs ** 2) * T.sstep(.6, 3.2, Z) * (1 - T.sstep(6.2, 7.8, Z)) * (.16 + 1.1 * np.exp(-((f - A.ACCENDE - 9) / 8.) ** 2)); lim = np.maximum(np.abs(X), np.abs(Y)); fade = 1 - T.sstep(2.7, 3.35, lim)
    return flame * fade, smoke * fade

def write(path, grids):
    out = []
    for name, d in grids:
        d = np.zeros(SHAPE, np.float32) if d is None else np.where(d > .012, d, 0).astype(np.float32)
        if not d.any(): d[0, 0, 0] = 1e-4
        g = vdb.FloatGrid(); g.name = name; g.gridClass = vdb.GridClass.FOG_VOLUME; g.saveFloatAsHalf = True; g.copyFromArray(d, tolerance=0); g.transform = vdb.createLinearTransform(VOX); g.transform.postTranslate(tuple(LO + VOX / 2)); out.append(g)
    vdb.write(str(path), grids=out)

def one(f): write(DIR / f"fiamma_{f:04d}.vdb", list(zip(("flame", "smoke"), field(f))))
if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    t = time.time(); DIR.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(3) as p: list(p.map(one, range(A.FRAMES), chunksize=8))
    print(round(time.time() - t), "s", sum(p.stat().st_size for p in DIR.glob("*.vdb")) // 2**20, "MB")
