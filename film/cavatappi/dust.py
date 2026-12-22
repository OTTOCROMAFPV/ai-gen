"""Polvere: particelle con attrito, vento e vortici, trasformate in volumi OpenVDB (uno per fotogramma)."""
import sys, time
from pathlib import Path
import numpy as np
import bpy
if bpy.app.module:  # col pacchetto pip openvdb sta dentro bpy
    sys.path.append(str(Path(bpy.utils.system_resource('SCRIPTS')).parent / f'python/lib/python{sys.version_info[0]}.{sys.version_info[1]}/site-packages'))
import openvdb as vdb
from scipy.ndimage import gaussian_filter
import motion as M, terrain as T

DIR = Path(__file__).parent / "data/dust"
VOX, LO, HI = .13, np.array([-10., -8., -1.5]), np.array([10., 9., 17.])
SHAPE = np.ceil((HI - LO) / VOX).astype(int)

def swirl(p, t, k=.55):
    """Rotore di un potenziale di rumore: vortici senza divergenza."""
    e = .05; q = p * k; z = q[:, 2] - t * .5
    A = lambda i, x, y, w: T.noise(x + 31.7 * i, y - 12.1 * i, w)
    d = lambda i, a: (A(i, q[:, 0] + e * (a == 0), q[:, 1] + e * (a == 1), z + e * (a == 2)) - A(i, q[:, 0] - e * (a == 0), q[:, 1] - e * (a == 1), z - e * (a == 2))) / (2 * e)
    return np.stack([d(2, 1) - d(1, 2), d(0, 2) - d(2, 0), d(1, 0) - d(0, 1)], 1)

def emit(f, g, H, meta):
    P, V, W, L = [], [], [], []
    def add(p, v, w, life): P.append(p); V.append(v); W.append(np.full(len(p), w)); L.append(g.uniform(.6, 1.3, len(p)) * life)
    ring = lambda n, r, th=None: (lambda a: (np.stack([r * np.cos(a), r * np.sin(a)], 1), a))(g.uniform(0, 2 * np.pi, n) if th is None else th)
    rate = M.penetration(f) - M.penetration(f - 1) if f > 0 else 0
    if M.TOUCH <= f <= M.SEATED:           # la vite morde la vetta
        n = int(170 * min(1.3, rate / .11)); xy, a = ring(n, g.uniform(.55, 1.1, n)); z = H(xy[:, 0], xy[:, 1])[0]
        s = g.uniform(.4, 2.6, n) * (2.2 if f < M.TOUCH + 5 else 1)
        add(np.c_[xy, z], np.c_[np.cos(a) * s, np.sin(a) * s, g.uniform(.2, 1.8, n)], .55, 1.5)
    if f >= M.SEATED:                       # il bordo cede, poi scoppia
        u = (f - M.POP) / 24; n = int(120 + 260 * M.smooth(M.SEATED, M.POP, f)) if u < 0 else int(4200 * np.exp(-u * 7) + 420 * np.exp(-u * .9))
        a = g.uniform(0, 2 * np.pi, n); r = T.rim(a) * g.uniform(.97, 1.05, n); xy = np.c_[r * np.cos(a), r * np.sin(a)]; z = H(xy[:, 0], xy[:, 1])[0]
        s = g.gamma(2, .35, n) if u < 0 else g.gamma(2, .35 + 2.3 * np.exp(-u * 5), n)
        add(np.c_[xy, z], np.c_[np.cos(a) * s, np.sin(a) * s, g.uniform(.1, .7, n) + (5 * np.exp(-u * 5) if u >= 0 else 0) * g.random(n)], .6 if u < 0 else 1.0, 2.4)
    if f > M.POP:                           # il tappo perde polvere mentre sale
        n = int(420 * np.exp(-(f - M.POP) / 22)); a = g.uniform(0, 2 * np.pi, n); v = g.random(n) ** .6
        r = T.rim(a) * (1 - .07 * v) * 1.03; zt = H(T.rim(a) * np.cos(a), T.rim(a) * np.sin(a))[0]; z = zt * (1 - v) + meta["bottom"] * v + M.plug_z(f)
        add(np.c_[r * np.cos(a), r * np.sin(a), z], np.c_[np.cos(a) * .3, np.sin(a) * .3, -g.uniform(.3, 1.8, n)], .4, 1.4)
    if not P: return None
    return np.concatenate(P), np.concatenate(V), np.concatenate(W), np.concatenate(L)

def splat(p, w):
    q = (p - LO) / VOX - .5; i = np.floor(q).astype(int); fr = q - i; out = np.zeros(int(SHAPE.prod()))
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                j = i + (a, b, c); ok = ((j >= 0) & (j < SHAPE)).all(1)
                k = np.abs(1 - np.array([a, b, c]) - fr).prod(1) * w
                out += np.bincount(np.ravel_multi_index(j[ok].T, SHAPE), k[ok], minlength=out.size)
    return out.reshape(SHAPE)

def simulate(H, meta, sub=2):
    DIR.mkdir(parents=True, exist_ok=True); g = np.random.default_rng(11); dt = 1 / 24 / sub
    p = np.zeros((0, 3)); v = np.zeros((0, 3)); w = np.zeros(0); life = np.zeros(0); age = np.zeros(0)
    for f in range(M.FRAMES):
        for s in range(sub):
            e = emit(f + s / sub, g, H, meta)
            if e:
                k = slice(None, None, sub); p = np.r_[p, e[0][k]]; v = np.r_[v, e[1][k]]; w = np.r_[w, e[2][k]]; life = np.r_[life, e[3][k]]; age = np.r_[age, np.zeros(len(e[0][k]))]
            if len(p):
                air = np.array([.75, -.15, .22]) + 1.1 * swirl(p, f / 24); v += (air - v) * min(1, 2.6 * dt); p += v * dt; age += dt
                gz = H._fast(p[:, 0], p[:, 1]); out = np.hypot(p[:, 0], p[:, 1]) > T.rim(np.arctan2(p[:, 1], p[:, 0])); low = out & (p[:, 2] < gz + .08); p[low, 2] = gz[low] + .08
                keep = age < life; p, v, w, life, age = p[keep], v[keep], w[keep], life[keep], age[keep]
        d = np.zeros(SHAPE)
        if len(p):
            a = age / life; ww = w * T.sstep(0, .08, a) * (1 - a) ** 1.3
            for lo, hi, sg in ((0, .25, 1.0), (.25, .6, 1.9), (.6, 9, 3.2)):
                m = (a >= lo) & (a < hi)
                if m.any(): d += gaussian_filter(splat(p[m], ww[m]), sg, truncate=3)
        d = np.where(d > .004, d, 0).astype(np.float32); gr = vdb.FloatGrid(); gr.name = "density"; gr.gridClass = vdb.GridClass.FOG_VOLUME
        gr.copyFromArray(d, tolerance=0); gr.transform = vdb.createLinearTransform(VOX); gr.transform.postTranslate(tuple(LO + VOX / 2))
        vdb.write(str(DIR / f"dust_{f:04d}.vdb"), grids=[gr])
        if f % 24 == 0: print("polvere", f, len(p), round(float(d.max()), 2), flush=True)

if __name__ == "__main__":
    t = time.time(); H = T.Height(); simulate(H, T.build(600, 200, H)["meta"]); print(round(time.time() - t), "s")
