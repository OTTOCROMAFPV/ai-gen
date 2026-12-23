"""Vapore che esce dal bordo della piastra; volumi OpenVDB in data/vapore."""
import importlib.util, sys, time
import numpy as np
import mare as A
sys.path.insert(0, str(A.HERE.parent / "ago"))
_s = importlib.util.spec_from_file_location("neve_ago", A.HERE.parent / "ago/neve.py"); K = importlib.util.module_from_spec(_s); _s.loader.exec_module(K)
T = A.T; DIR = A.HERE / "data/vapore"; K.VOX, K.LO, K.SHAPE = .24, np.array([-40., -21., -.3]), np.array([300, 150, 52])

PESO = 1.15 - .95 * A.T.sstep(-3, 5, A.outline()[:, 0]); PESO /= PESO.sum()      # poco vapore in punta: la piastra resta visibile

def simulate():
    DIR.mkdir(parents=True, exist_ok=True); g = np.random.default_rng(4); dt = 1 / 24; p = np.zeros((0, 3)); v = p.copy(); w = np.zeros(0); life = w.copy(); age = w.copy(); O = A.outline(); n0 = np.roll(O, -1, 0) - np.roll(O, 1, 0); n0 = np.c_[n0[:, 1], -n0[:, 0]] / np.linalg.norm(n0, axis=1)[:, None]
    for f in range(-24, A.FRAMES):
        n = int(420 * (1 + .7 * np.sin(f * .55) + 1.6 * (f % 48 < 9))); i = g.choice(len(O), n, p=PESO); q = O[i] + n0[i] * .05; x, y = A.to_world(q[:, 0], q[:, 1], f); c, s = np.cos(A.yaw(f)), np.sin(A.yaw(f)); sp = g.gamma(2.2, 1.0, n); ve = (A.pos(f + .5) - A.pos(f - .5)) * 24 * .35
        p = np.r_[p, np.c_[x, y, g.uniform(.15, .5, n)]]; v = np.r_[v, np.c_[ve[0] + sp * (n0[i, 0] * c - n0[i, 1] * s), ve[1] + sp * (n0[i, 0] * s + n0[i, 1] * c), g.uniform(.2, 1.6, n)]]; w = np.r_[w, np.full(n, .55)]; life = np.r_[life, g.uniform(.6, 2.3, n)]; age = np.r_[age, np.zeros(n)]
        v += (np.array([-.7, .5, 1.5]) + 1.6 * K.swirl(p, f / 24, .45) - v) * (1 - np.exp(-2.2 * dt)); p = p + v * dt; p[:, 2] = np.maximum(p[:, 2], .12); age = age + dt
        # il vapore scorre attorno al corpo del ferro
        u, b = A.to_local(p[:, 0], p[:, 1], f); hw = A.half_width(u) * (1 - .10 * np.clip(p[:, 2], 0, 4)); k = (np.abs(b) < hw) & (p[:, 2] < 4); b = np.where(k, np.where(b < 0, -1, 1) * hw, b); p[:, 0], p[:, 1] = A.to_world(u, b, f); k = age < life; p, v, w, life, age = p[k], v[k], w[k], life[k], age[k]
        if f < 0: continue
        a = age / life; ww = w * T.sstep(0, .06, a) * (1 - a) ** 1.3; d = np.zeros(K.SHAPE)
        for lo, hi, sg in ((0, .3, .8), (.3, .65, 1.4), (.65, 9, 2.3)):
            k = (a >= lo) & (a < hi)
            if k.any(): d += K.gaussian_filter(K.splat(p[k], ww[k]), sg, truncate=3)
        d = np.where(d > .008, d, 0).astype(np.float32); d[0, 0, 0] = 1e-4; gr = K.vdb.FloatGrid(); gr.name = "density"; gr.gridClass = K.vdb.GridClass.FOG_VOLUME; gr.saveFloatAsHalf = True; gr.copyFromArray(d, tolerance=0); gr.transform = K.vdb.createLinearTransform(K.VOX); gr.transform.postTranslate(tuple(K.LO + K.VOX / 2)); K.vdb.write(str(DIR / f"vapore_{f:04d}.vdb"), grids=[gr])
        if f % 24 == 0: print("vapore", f, len(p), round(float(d.max()), 2), flush=True)
if __name__ == "__main__": t = time.time(); simulate(); print(round(time.time() - t), "s", sum(q.stat().st_size for q in DIR.glob("*.vdb")) // 2**20, "MB")
