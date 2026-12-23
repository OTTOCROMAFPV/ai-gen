"""Simulazione della coperta (XPBD su griglia): appoggia sul rilievo, si ripiega, non si attraversa. Scrive data/tela.npz."""
import time
import numpy as np
from scipy.spatial import cKDTree
import valle as V
T = V.T; H = .25; SUB = 26

def simulate():
    G = V.Ground(); nx, ny = int(2 * V.HX / H) + 1, int((V.Y1 - V.Y0) / H) + 1; gx, gy = np.linspace(-V.HX, V.HX, nx), np.linspace(V.Y0, V.Y1, ny); X, Y = np.meshgrid(gx, gy)
    d = V.edge_dist(X, Y); bad = d < 0; cy = (V.Y0 + V.Y1) / 2      # angoli arrotondati: si tirano dentro i vertici
    for _ in range(40):
        e = .01; ex, ey = (V.edge_dist(X + e, Y) - V.edge_dist(X - e, Y)) / (2 * e), (V.edge_dist(X, Y + e) - V.edge_dist(X, Y - e)) / (2 * e); q = np.minimum(V.edge_dist(X, Y), 0); X, Y = X - ex * q, Y - ey * q
    n2 = 720; ax = np.linspace(-26, 26, n2), np.linspace(-32, 50, n2); MX, MY = np.meshgrid(*ax); MAP = G(MX, MY)[0] + (V.THICK + .16) * (1 - T.sstep(-.7, .05, V.edge_dist(MX, MY)))   # fuori dal suo posto la coperta poggia sulla neve
    from scipy.ndimage import map_coordinates
    ground = lambda x, y: map_coordinates(MAP, [(y + 32) / 82 * (n2 - 1), (x + 26) / 52 * (n2 - 1)], order=1, mode="nearest")
    P = np.stack([X, Y, ground(X, Y) + .05], -1); P0 = P.copy(); Ve = np.zeros_like(P); L0 = {}
    links = []      # vincoli a scacchiera: strutturali, diagonali, piega, lunga portata
    for (dy, dx), al in (((0, 1), 0), ((1, 0), 0), ((1, 1), 2e-4), ((1, -1), 2e-4), ((0, 2), 4e-3), ((2, 0), 4e-3), ((0, 8), 0), ((8, 0), 0), ((32, 0), 0)):
        sy, sx = max(1, dy), max(1, abs(dx)); far = max(dy, abs(dx)) >= 8
        for col in (0, 1):
            iy, ix = np.mgrid[0:ny - dy, max(0, -dx):nx - max(0, dx)]; m = ((iy // sy) if dy else (ix // sx)) % 2 == col; a = (iy * nx + ix)[m]; b = ((iy + dy) * nx + ix + dx)[m]
            r = np.linalg.norm(P0.reshape(-1, 3)[a] - P0.reshape(-1, 3)[b], axis=1); links.append((a, b, r, al, far))
    P = P.reshape(-1, 3); Ve = Ve.reshape(-1, 3); w = np.ones(len(P)); pins = []
    for i, px in enumerate(V.PEGS):
        k = np.where((np.abs(P[:, 0] - px) < .85) & (P[:, 1] < V.Y0 + .85))[0]; off = P[k] - [px, V.Y0 + .35, 0]; off[:, 2] = P[k][:, 2]; pins.append((k, off)); w[k] = 0
    ids = np.arange(len(P)); gridy, gridx = ids // nx, ids % nx; dt = 1 / 24 / SUB; out = []; pairs = None
    for f in range(V.FRAMES + 1):
        out.append(P.astype(np.float32).copy()); t0 = f
        for sbs in range(SUB):
            fs = f + (sbs + 1) / SUB
            if f >= V.START - 2:
                Ve[:, 2] -= 7.0 * dt; Ve *= 1 - 1.1 * dt; sp = np.linalg.norm(Ve, axis=1, keepdims=True); Ve *= np.minimum(1, 34 / np.maximum(sp, 1e-6)); Q = P + Ve * dt * w[:, None]
            else: Q = P.copy()
            for i, (k, off) in enumerate(pins):
                tip, a, _ = V.peg(i, max(fs, V.CLAMP)); a = np.radians(a + 12); c, s = np.cos(a), np.sin(a); Q[k] = np.array([tip[0], tip[1], tip[2]]) + np.c_[off[:, 0], off[:, 1] * c - (off[:, 2] - off[:, 2].mean()) * s, off[:, 1] * s + (off[:, 2] - off[:, 2].mean()) * c] + [0, 0, off[:, 2].mean()]
            if f >= V.START - 2:
                for a, b, r, al, far in links:
                    e = Q[a] - Q[b]; L = np.sqrt((e * e).sum(1)) + 1e-9; C = L - r
                    C = np.maximum(C - .02 * r, 0) if far else C
                    ws = w[a] + w[b]; g = (C / (ws + al / (dt * dt) + 1e-9) / L)[:, None] * e; Q[a] -= g * w[a][:, None]; Q[b] += g * w[b][:, None]
                if sbs % 9 == 0:
                    pairs = cKDTree(Q).query_pairs(.62, output_type="ndarray"); pairs = pairs[np.maximum(np.abs(gridy[pairs[:, 0]] - gridy[pairs[:, 1]]), np.abs(gridx[pairs[:, 0]] - gridx[pairs[:, 1]])) > 5]
                if len(pairs):
                    a, b = pairs.T; e = Q[a] - Q[b]; L = np.sqrt((e * e).sum(1)) + 1e-9; C = np.minimum(L - .5, 0); g = (C / L / np.maximum(w[a] + w[b], 1) * .5)[:, None] * e
                    np.add.at(Q, a, -g * w[a][:, None]); np.add.at(Q, b, g * w[b][:, None])
                z = ground(Q[:, 0], Q[:, 1]) + .05; hit = (Q[:, 2] < z) & (w > 0); Q[hit, 2] = z[hit]; Q[hit, :2] -= (Q[hit, :2] - P[hit, :2]) * .55   # attrito
            Ve = (Q - P) / dt; P = Q
        if f % 12 == 0: L = np.linalg.norm(P[links[2][0]] - P[links[2][1]], axis=1) / links[2][2]; print("tela", f, "z max", round(float(P[:, 2].max()), 1), "stiramento", round(float(np.percentile(L, 99)), 3), "coppie", 0 if pairs is None else len(pairs), flush=True)
    np.savez_compressed(V.HERE / "data/tela.npz", P=np.array(out, np.float32), nx=nx, ny=ny)

if __name__ == "__main__": t = time.time(); simulate(); print(round(time.time() - t), "s")
