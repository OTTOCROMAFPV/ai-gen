"""Mare di nebbia risucchiato dalla spazzola: si trasportano all'indietro le coordinate di partenza, cosi' il dettaglio si stira senza sfocarsi.
Volumi OpenVDB in data/nebbia."""
import importlib.util, sys, time
import numpy as np
from scipy.ndimage import map_coordinates
import colline as V
T = V.T; sys.path.append(str(V.HERE.parent / "ago"))
_s = importlib.util.spec_from_file_location("neve_ago", V.HERE.parent / "ago/neve.py"); K = importlib.util.module_from_spec(_s); _s.loader.exec_module(K); vdb = K.vdb
DIR = V.HERE / "data/nebbia"; VOX = .46; LO = np.array([-50., -44., -.6]); SHAPE = (218, 232, 19)

def start(G, lo=LO, vox=VOX, shape=SHAPE, far=False):
    X, Y, Z = np.meshgrid(*(lo[i] + vox * (np.arange(shape[i]) + .5) for i in range(3)), indexing="ij"); x, y = X[..., 0], Y[..., 0]
    top = V.FOG + .8 * T.fbm(x * .11, y * .11, 3, 3) + 1.5 * np.abs(T.fbm(x * .20, y * .20, 5, 4)) - .25 ; gr = G.smooth(x, y)
    d = 1 - T.sstep(-.35, .40, Z - top[..., None]); n = T.fbm(X * .55, Y * .55, Z * .9, 4); d = d * np.clip(.80 + 1.0 * n, .12, 1.6)
    ed = np.minimum(np.minimum(x - LO[0], -x - LO[0]), np.minimum(y - LO[1], LO[1] + VOX * SHAPE[1] - y)) + 4 * T.fbm(x * .15, y * .15, 8, 3); k = T.sstep(1, 8, ed)[..., None]; d = d * ((1 - k) * (1 - T.sstep(105, 122, np.hypot(x, y)))[..., None] if far else k)
    return X, Y, Z, d.astype(np.float32), gr

def write(d, path, lo=LO, vox=VOX):
    d = np.where(d > .02, np.round(d * 32) / 32, 0).astype(np.float32); g = vdb.FloatGrid(); g.name = "density"; g.gridClass = vdb.GridClass.FOG_VOLUME; g.saveFloatAsHalf = True
    g.copyFromArray(d, tolerance=0); g.transform = vdb.createLinearTransform(vox); g.transform.postTranslate(tuple(lo + vox / 2)); vdb.write(str(path), grids=[g])

def distant(G):
    """Nebbia ferma fino all'orizzonte, complementare al riquadro animato."""
    lo = np.array([-125., -125., -.6]); write(start(G, lo, .8, (312, 312, 11), True)[3], DIR / "lontana.vdb", lo, .8)

def velocity(p, f):
    """Tre pozzi lungo la bocca, un vortice attorno e un limite di velocita'."""
    h = V.head(f); w = V.power(f); v = np.zeros_like(p)
    if w <= 0: return v
    for s in (-1, 0, 1):
        r = p - (h + [s * V.WIDE * .32, 0, -.35]); q = np.sqrt((r * r).sum(-1)); v -= (w * 300 * np.exp(-((q / 15) ** 2)) / (q ** 3 + 5))[..., None] * r
    r = p - h; q = np.hypot(r[..., 0], r[..., 1]); a = w * 9 * np.exp(-((q / 5.5) ** 2)) / (1 + q); v[..., 0] -= a * r[..., 1]; v[..., 1] += a * r[..., 0]
    m = np.sqrt((v * v).sum(-1)); return v * (np.minimum(1, 24 / np.maximum(m, 1e-6)))[..., None]

def funnel(X, Y, Z, f):
    """Vortice a cono fra la nebbia e la bocca: strisce che girano e salgono."""
    h = V.head(f); H = h[2] - V.FOG + .6; out = np.zeros(SHAPE, np.float32); i, j = (int((h[k] - LO[k]) / VOX) for k in (0, 1)); b = (slice(max(0, i - 20), i + 21), slice(max(0, j - 16), j + 17)); x, y, s = X[b] - h[0], Y[b] - h[1], (h[2] - .35 - Z[b]) / H
    R = 1.25 + 3.4 * np.clip(s, 0, 1) ** 1.9; sx = 1 + 1.3 * np.clip(1 - s, 0, 1); r = np.hypot(x / sx, y); a = -f * .42 - 2.6 * s; c, q = np.cos(a), np.sin(a); u, v = (x / sx) * c - y * q, (x / sx) * q + y * c
    n = T.fbm(u * 1.15, v * 1.15, s * 1.1 - f * .10, 4); d = np.exp(-(((r - .55 * R) / (.50 * R)) ** 2)) * np.clip(.42 + 1.9 * n, 0, 1.5) * T.sstep(-.06, .04, s) * (1 - T.sstep(.80, 1.12, s)); out[b] = d; return out * V.power(f)

def crater(X, Y, Z, f):
    """Avvallamento attorno al vortice: la nebbia si abbassa verso la bocca e la colonna resta leggibile."""
    h = V.head(f); r = np.hypot((X - h[0]) / 1.35, Y - h[1]); top = V.FOG + .9 - 2.9 * np.exp(-((r / 5.2) ** 2)) * V.power(f)
    return 1 - T.sstep(-.35, .45, Z - top) * T.sstep(0, .2, V.power(f)) * np.exp(-((r / 9) ** 4))

def simulate():
    DIR.mkdir(parents=True, exist_ok=True); G = V.Ground(); distant(G); X, Y, Z, D0, gr = start(G); P = np.stack([X, Y, Z], -1).astype(np.float32); C = P.copy(); M = np.ones(SHAPE, np.float32); dt = 1 / 24
    solid = Z > gr[..., None] - .45; idx = lambda q: [(q[..., i] - LO[i]) / VOX - .5 for i in range(3)]; smp = lambda a, i, **k: map_coordinates(a, i, order=1, mode="nearest", **k)
    zz = P.copy(); zz[..., 2] = np.maximum(P[..., 2], gr[..., None] + .02)
    for f in range(V.FRAMES):
        d = (smp(D0, idx(C)) if f else D0) * M * solid; d = np.maximum(d * crater(X, Y, Z, f), funnel(X, Y, Z, f)) if V.power(f) > 0 else d; write(d, DIR / f"nebbia_{f:04d}.vdb")
        if f % 16 == 0: print("nebbia", f, "resta", round(float(d.sum() / D0.sum()), 3), flush=True)
        w = V.power(f)
        if w > 0:
            v = velocity(P, f + .5); v[..., 2] = np.where(Z < gr[..., None] + .5, np.maximum(v[..., 2], 0), v[..., 2]); B = P - .5 * dt * v; v = velocity(B, f + .5); B = (P - dt * v).astype(np.float32); i = idx(B)
            C = np.stack([smp(C[..., k], i) for k in range(3)], -1); M = smp(M, i); h = V.head(f + .5); r = np.sqrt(((X - h[0]) / 1.45) ** 2 + (Y - h[1]) ** 2); up = Z - h[2]
            rate = 4.6 * np.exp(-((r / 5.8) ** 2)) * (1 - .92 * np.exp(-((r / 2.7) ** 2))) + 60 * ((r < 2.8) & (up > -.25)) + 1.1 * float(T.sstep(V.OFF - 44, V.OFF - 6, f)) * np.exp(-(((X - 1) / 27) ** 4) - (((Y - 1) / 25) ** 4)); M = (M * np.exp(-dt * w * rate)).astype(np.float32)

if __name__ == "__main__": t = time.time(); simulate(); print(round(time.time() - t), "s", sum(p.stat().st_size for p in DIR.glob("*.vdb")) // 2**20, "MB")
