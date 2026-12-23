"""Valanga: neve polverosa che si stacca dai lembi e corre a valle; volumi OpenVDB in data/snow."""
import time
from pathlib import Path
import numpy as np
import bpy, sys
if bpy.app.module: sys.path.append(str(Path(bpy.utils.system_resource("SCRIPTS")).parent / f"python/lib/python{sys.version_info[0]}.{sys.version_info[1]}/site-packages"))
import openvdb as vdb
from scipy.ndimage import gaussian_filter
import zipmath as Z
T, M = Z.T, Z.np_m
DIR = Z.HERE / "data/snow"; VOX = .2; LO = np.array([-23., -10., -2.]); SHAPE = np.array([235, 215, 95])

def swirl(p, t, k=.38):
    e = .06; q = p * k; z = q[:, 2] - t * .5; A = lambda i, x, y, w: T.noise(x + 31.7 * i, y - 12.1 * i, w)
    d = lambda i, a: (A(i, q[:, 0] + e * (a == 0), q[:, 1] + e * (a == 1), z + e * (a == 2)) - A(i, q[:, 0] - e * (a == 0), q[:, 1] - e * (a == 1), z - e * (a == 2))) / (2 * e)
    return np.stack([d(2, 1) - d(1, 2), d(0, 2) - d(2, 0), d(1, 0) - d(0, 1)], 1)

def splat(p, w):
    q = (p - LO) / VOX - .5; i = np.floor(q).astype(int); fr = q - i; out = np.zeros(int(SHAPE.prod()))
    for c in np.ndindex(2, 2, 2):
        j = i + c; ok = ((j >= 0) & (j < SHAPE)).all(1); k = np.abs(1 - np.array(c) - fr).prod(1) * w
        out += np.bincount(np.ravel_multi_index(j[ok].T, SHAPE), k[ok], minlength=out.size)
    return out.reshape(SHAPE)

def simulate(G):
    DIR.mkdir(parents=True, exist_ok=True); g = np.random.default_rng(5); dt = 1 / 24
    p = np.zeros((0, 3)); v = p.copy(); w = np.zeros(0); life = w.copy(); age = w.copy()
    for f in range(Z.FRAMES):
        S, wide = Z.slider(f), Z.widen(f); new = []
        def add(x, y, vx, vy, vz, ww, l): new.append((np.c_[x, y, G.smooth(x, y) + .1], np.c_[vx, vy, vz], np.full(len(x), ww), g.uniform(.6, 1.3, len(x)) * l))
        if Z.START < f:
            # sbuffo al cursore e neve che frana dai lembi appena aperti
            n = 150 if f < Z.STOP else 0; sd = g.choice([-1, 1], n); y = Z.Y0 + S - g.uniform(-.8, 1.5, n)
            add(Z.center(M, y) + sd * g.uniform(.6, 1.6, n), y, sd * g.uniform(1, 5, n), g.uniform(0, 4, n), g.uniform(.5, 3, n), .55, .9)
            n = 330 if f < Z.STOP else int(330 * np.exp(-(f - Z.STOP) / 14)); sd = g.choice([-1, 1], n); s = S - g.uniform(1, 10, n); k = s > 0; sd, s = sd[k], s[k]; n = len(s)
            y = Z.Y0 + s; a = Z.opening(M, s, S, wide); add(Z.center(M, y) + sd * (a + g.uniform(.6, 2.6, n)), y, sd * g.uniform(1, 4, n), g.uniform(2, 6, n), g.uniform(0, 1.6, n), .75, 1.9)
        if 22 <= f < 118:   # distacco a lastroni sui due fianchi, su un fronte che si allarga
            q = (f - 22) / 96; n = int(1300 * min(1, (f - 21) / 34) * (1 - .65 * q)); sd = g.choice([-1, 1], n); y = Z.Y0 + S * g.uniform(.35, 1.0, n) + g.normal(0, .9, n); u = Z.opening(M, y - Z.Y0, S, wide) + .8 + g.random(n) ** 1.3 * (2.5 + 13 * float(T.sstep(24, 74, f)))  # nasce ai lembi, poi si allarga
            add(Z.center(M, y) + sd * u, y, sd * g.uniform(-.5, 1.5, n), g.uniform(4, 9, n), g.uniform(0, .6, n), .85, 2.3)
        if new: p, v, w, life = (np.concatenate([a] + [q[i] for q in new]) for i, a in enumerate((p, v, w, life))); age = np.r_[age, np.zeros(len(p) - len(age))]
        if len(p):
            e = .4; z0 = G.smooth(p[:, 0], p[:, 1]); gx = (G.smooth(p[:, 0] + e, p[:, 1]) - z0) / e; gy = (G.smooth(p[:, 0], p[:, 1] + e) - z0) / e
            up = p[:, 2] - z0; near = np.exp(-np.clip(up, 0, None) / 1.4)
            flow = np.c_[-gx * 9, -gy * 21 + 2.0, np.zeros(len(p))] * near[:, None]; flow[:, 2] = flow[:, 0] * gx + flow[:, 1] * gy + .28
            v += (flow + 1.9 * swirl(p, f / 24) - v) * (1 - np.exp(-2.4 * dt)); p += v * dt; age += dt
            z0 = G.smooth(p[:, 0], p[:, 1]); u = np.abs(p[:, 0] - Z.center(M, p[:, 1])); a = Z.opening(M, p[:, 1] - Z.Y0, S, wide)
            inside = u < a - .3; age += inside * dt * 3.5; p[:, 2] = np.maximum(p[:, 2], z0 + np.where(inside, -Z.THICK, .05)); k = age < life; p, v, w, life, age = p[k], v[k], w[k], life[k], age[k]
        d = np.zeros(SHAPE)
        if len(p):
            a = age / life; ww = w * T.sstep(0, .06, a) * (1 - a) ** 1.1
            for lo, hi, sg in ((0, .3, 1.1), (.3, .65, 1.9), (.65, 9, 3.0)):
                k = (a >= lo) & (a < hi)
                if k.any(): d += gaussian_filter(splat(p[k], ww[k]), sg, truncate=3)
        d = np.where(d > .006, d, 0).astype(np.float32); gr = vdb.FloatGrid(); gr.name = "density"; gr.gridClass = vdb.GridClass.FOG_VOLUME
        gr.copyFromArray(d, tolerance=0); gr.transform = vdb.createLinearTransform(VOX); gr.transform.postTranslate(tuple(LO + VOX / 2)); vdb.write(str(DIR / f"snow_{f:04d}.vdb"), grids=[gr])
        if f % 24 == 0: print("neve", f, len(p), round(float(d.max()), 2), "y max", round(float(p[:, 1].max()), 1) if len(p) else 0, flush=True)

if __name__ == "__main__": t = time.time(); simulate(Z.Ground()); print(round(time.time() - t), "s")
