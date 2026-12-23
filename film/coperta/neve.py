"""Neve che scivola dalla coperta mentre si ripiega; volumi OpenVDB in data/neve."""
import importlib.util, sys, time
import numpy as np
import valle as V
sys.path.append(str(V.HERE.parent / "ago"))
_s = importlib.util.spec_from_file_location("neve_ago", V.HERE.parent / "ago/neve.py"); K = importlib.util.module_from_spec(_s); _s.loader.exec_module(K)
K.VOX = .24; K.LO = np.array([-18., -25., -1.]); K.SHAPE = np.array([150, 250, 66]); DIR = V.HERE / "data/neve"; vdb, gaussian_filter, T = K.vdb, K.gaussian_filter, V.T

def simulate():
    DIR.mkdir(parents=True, exist_ok=True); G = V.Ground(); d = np.load(V.HERE / "data/tela.npz"); C = d["P"]; nx = int(d["nx"]); g = np.random.default_rng(5); dt = 1 / 24
    p = np.zeros((0, 3)); v = p.copy(); life = np.zeros(0); age = life.copy(); left = np.ones(C.shape[1])
    for f in range(V.FRAMES):
        n = V.normals(C[f], nx); vel = (C[f + 1] - C[f]) / dt; up = C[f][:, 2] - G.smooth(C[f][:, 0], C[f][:, 1])
        k = (n[:, 2] < .45) & (up > .5); rate = k * left * .045; m = g.random(len(rate)) < rate; left[m] -= .25; new = C[f][m] + n[m] * .5
        nv = vel[m] * .35 + g.normal(0, .7, (m.sum(), 3)); reps = 2; p = np.r_[p, np.repeat(new, reps, 0) + g.normal(0, .2, (len(new) * reps, 3))]; v = np.r_[v, np.repeat(nv, reps, 0)]
        for i in range(2):   # sbuffo quando le mollette mordono
            if 0 <= f - V.CLAMP < 5: q = 160; a = g.uniform(0, 6.283, q); r = g.gamma(2, .8, q); t = V.peg(i, f)[0]; p = np.r_[p, t + np.c_[np.cos(a) * .7, np.sin(a) * .7, g.uniform(.3, .8, q) + G.smooth(t[0], t[1])]]; v = np.r_[v, np.c_[r * np.cos(a), r * np.sin(a), r * .9]]
        z = len(p) - len(life); life = np.r_[life, g.uniform(.5, 1.3, z) * .85]; age = np.r_[age, np.zeros(z)]
        if len(p):
            v += (np.array([.4, 1.0, -3.2]) + 1.8 * K.swirl(p, f / 24, .4) - v) * (1 - np.exp(-2.2 * dt)); p = p + v * dt; age = age + dt; p[:, 2] = np.maximum(p[:, 2], G.smooth(p[:, 0], p[:, 1]) + .05); k = age < life; p, v, life, age = p[k], v[k], life[k], age[k]
        D = np.zeros(K.SHAPE)
        if len(p):
            a = age / life; w = .5 * T.sstep(0, .06, a) * (1 - a) ** 1.2
            for lo, hi, sg in ((0, .35, .9), (.35, .7, 1.5), (.7, 9, 2.3)):
                k = (a >= lo) & (a < hi)
                if k.any(): D += gaussian_filter(K.splat(p[k], w[k]), sg, truncate=3)
        D = np.where(D > .006, D, 0).astype(np.float32); gr = vdb.FloatGrid(); gr.name = "density"; gr.gridClass = vdb.GridClass.FOG_VOLUME
        if not D.any(): D[0, 0, 0] = 1e-4
        gr.copyFromArray(D, tolerance=0); gr.transform = vdb.createLinearTransform(K.VOX); gr.transform.postTranslate(tuple(K.LO + K.VOX / 2)); vdb.write(str(DIR / f"neve_{f:04d}.vdb"), grids=[gr])
        if f % 24 == 0: print("neve", f, len(p), round(float(D.max()), 2), flush=True)

if __name__ == "__main__": t = time.time(); simulate(); print(round(time.time() - t), "s")
