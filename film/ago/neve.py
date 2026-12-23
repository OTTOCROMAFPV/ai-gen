"""Sbuffi di neve a ogni perforazione e lungo la chiusura; volumi OpenVDB in data/neve."""
import time
import numpy as np
import bpy, sys
from pathlib import Path
if bpy.app.module: sys.path.append(str(Path(bpy.utils.system_resource("SCRIPTS")).parent / f"python/lib/python{sys.version_info[0]}.{sys.version_info[1]}/site-packages"))
import openvdb as vdb
from scipy.ndimage import gaussian_filter
import agomath as A
T = A.T; DIR = A.HERE / "data/neve"; VOX = .14; LO = np.array([-17., -9.5, -3.]); SHAPE = np.array([225, 136, 86])

def swirl(p, t, k=.55):
    e = .06; q = p * k; z = q[:, 2] - t * .5; F = lambda i, x, y, w: T.noise(x + 31.7 * i, y - 12.1 * i, w)
    d = lambda i, a: (F(i, q[:, 0] + e * (a == 0), q[:, 1] + e * (a == 1), z + e * (a == 2)) - F(i, q[:, 0] - e * (a == 0), q[:, 1] - e * (a == 1), z - e * (a == 2))) / (2 * e)
    return np.stack([d(2, 1) - d(1, 2), d(0, 2) - d(2, 0), d(1, 0) - d(0, 1)], 1)

def splat(p, w):
    q = (p - LO) / VOX - .5; i = np.floor(q).astype(int); fr = q - i; out = np.zeros(int(SHAPE.prod()))
    for c in np.ndindex(2, 2, 2):
        j = i + c; ok = ((j >= 0) & (j < SHAPE)).all(1); k = np.abs(1 - np.array(c) - fr).prod(1) * w; out += np.bincount(np.ravel_multi_index(j[ok].T, SHAPE), k[ok], minlength=out.size)
    return out.reshape(SHAPE)

def simulate():
    DIR.mkdir(parents=True, exist_ok=True); G = A.Ground(); S = A.Seam(G); g = np.random.default_rng(5); dt = 1 / 24; ev = A.events()
    p = np.zeros((0, 3)); v = p.copy(); w = np.zeros(0); life = w.copy(); age = w.copy()
    for f in range(A.FRAMES):
        new = []
        def add(q, vel, ww, l): new.append((q, vel, np.full(len(q), ww), g.uniform(.5, 1.3, len(q)) * l))
        for f0, i, kind in ev:
            t = f - f0
            if 0 <= t < 7:
                n = int((900 if f0 == A.PIERCE0 else 520) * np.exp(-t / 2.2)); a = g.uniform(0, 2 * np.pi, n); r = .3 + .5 * g.random(n); sp = g.gamma(2.2, 1.35, n) * (1.35 if f0 == A.PIERCE0 else 1); h = S.hole(i, f)
                add(h + np.c_[r * np.cos(a), r * np.sin(a), g.uniform(-.1, .3, n)], np.c_[sp * np.cos(a) * .75, sp * np.sin(a) * .75, sp * g.uniform(.7, 1.9, n) * (1.2 if kind < 0 else 1)], .55, 1.0)
        dw = (A.width(A.np_m, 1, HX, A.front(f - 1), A.pull(f - 1)) - A.width(A.np_m, 1, HX, A.front(f), A.pull(f))) * A.shape(HX)   # quanto si chiude ora
        n = int(min(900, 7000 * dw.sum() / len(HX)))
        if n > 5:
            x = g.choice(HX, n, p=np.maximum(dw, 0) / np.maximum(dw, 0).sum()) + g.uniform(-.1, .1, n); sd = g.choice([-1, 1], n); W_ = A.width(A.np_m, A.shape(x), x, A.front(f), A.pull(f)); y = A.center(x) + sd * W_ * g.uniform(.6, 1.05, n)
            late = A.pull(f); add(np.c_[x, y, G.smooth(x, y) + g.uniform(-.5, .2, n)], np.c_[g.normal(0, .8, n), sd * g.uniform(0, 2.2, n) * late, g.uniform(.4, 1.8, n) + 3.2 * late * g.random(n)], .42, .85)
        if new: p, v, w, life = (np.concatenate([a] + [q[i] for q in new]) for i, a in enumerate((p, v, w, life))); age = np.r_[age, np.zeros(len(p) - len(age))]
        if len(p):
            v += (np.array([.9, .3, -.55]) + 1.7 * swirl(p, f / 24) - v) * (1 - np.exp(-2.6 * dt)); p = p + v * dt; age = age + dt
            gap = np.abs(p[:, 1] - A.center(p[:, 0])) < A.width(A.np_m, A.shape(p[:, 0]), p[:, 0], A.front(f), A.pull(f)); z0 = G.smooth(p[:, 0], p[:, 1]) + .05
            p[:, 2] = np.where(gap, p[:, 2], np.maximum(p[:, 2], z0)); k = age < life; p, v, w, life, age = p[k], v[k], w[k], life[k], age[k]
        d = np.zeros(SHAPE)
        if len(p):
            a = age / life; ww = w * T.sstep(0, .05, a) * (1 - a) ** 1.2
            for lo, hi, sg in ((0, .3, 1.1), (.3, .65, 1.8), (.65, 9, 2.8)):
                k = (a >= lo) & (a < hi)
                if k.any(): d += gaussian_filter(splat(p[k], ww[k]), sg, truncate=3)
        d = np.where(d > .006, d, 0).astype(np.float32); gr = vdb.FloatGrid(); gr.name = "density"; gr.gridClass = vdb.GridClass.FOG_VOLUME
        if not d.any(): d[0, 0, 0] = 1e-4
        gr.copyFromArray(d, tolerance=0); gr.transform = vdb.createLinearTransform(VOX); gr.transform.postTranslate(tuple(LO + VOX / 2)); vdb.write(str(DIR / f"neve_{f:04d}.vdb"), grids=[gr])
        if f % 12 == 0: print("neve", f, len(p), round(float(d.max()), 2), flush=True)

HX = np.linspace(A.X0, A.X1, 200)
if __name__ == "__main__": t = time.time(); simulate(); print(round(time.time() - t), "s")
