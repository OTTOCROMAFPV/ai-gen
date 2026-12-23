"""Terreno polare attorno alla Cima Grande: anello esterno, foro e tappo combaciano per costruzione.
Unita' = 100 m, x est, y nord, z = (quota-2000)/100."""
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates, median_filter

D = Path(__file__).parent / "data"
CORK_DEPTH = 3.2
_rng = np.random.default_rng(7)
_P = np.tile(_rng.permutation(256), 3)
_G = _rng.normal(size=(256, 3)); _G /= np.linalg.norm(_G, axis=1, keepdims=True)

def noise(x, y, z=0.0):
    """Perlin 3D vettoriale, circa -1..1."""
    x, y, z = np.broadcast_arrays(np.asarray(x, float), y, z)
    i, j, k = (np.floor(a).astype(int) for a in (x, y, z)); fx, fy, fz = x - i, y - j, z - k
    i, j, k = i & 255, j & 255, k & 255
    u, v, w = (t * t * t * (t * (t * 6 - 15) + 10) for t in (fx, fy, fz))
    out = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                g = _G[_P[_P[_P[i + a] + j + b] + k + c]]
                d = g[..., 0] * (fx - a) + g[..., 1] * (fy - b) + g[..., 2] * (fz - c)
                out = out + d * (u if a else 1 - u) * (v if b else 1 - v) * (w if c else 1 - w)
    return out * 1.5

def fbm(x, y, z=0.0, octaves=5, ridged=False):
    s, a, n = 0, 1, 0
    for o in range(octaves):
        v = noise(x * 2 ** o + 17.3 * o, y * 2 ** o - 9.1 * o, z * 2 ** o)
        s = s + a * ((1 - 2 * np.abs(v)) if ridged else v); n += a; a *= 0.5
    return s / n

def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

class Height:
    def __init__(self):
        self.l = []
        for z, s in ((14, 2.0), (12, 0.8)):
            d = np.load(D / f"dem{z}.npz")
            self.l.append((gaussian_filter(median_filter(d["h"], 5 if z == 14 else 3), s), float(d["cx"]), float(d["cy"]), float(d["mpp"])))

    def _dem(self, x, y):
        v = []
        for h, cx, cy, m in self.l:
            v.append(map_coordinates(h, [cy - y * 100 / m, cx + x * 100 / m], order=1, mode="nearest"))
        w = sstep(26, 34, np.maximum(np.abs(x), np.abs(y)))
        return v[0] * (1 - w) + v[1] * w

    def _fast(self, x, y):
        """Quota approssimata da griglia precalcolata, per la simulazione."""
        if not hasattr(self, "g"):
            a = np.linspace(-14, 14, 561); X, Y = np.meshgrid(a, a); self.g = self(X, Y)[0]
        return map_coordinates(self.g, [(y + 14) * 20, (x + 14) * 20], order=1, mode="nearest")

    def __call__(self, x, y):
        # bordi delle pareti irregolari: si deforma il dominio prima di leggere il rilievo
        r = np.hypot(x, y); near = 1 - sstep(25, 60, r)
        wx = 0.35 * fbm(x * .9, y * .9, 3.1, 4) * near; wy = 0.35 * fbm(x * .9, y * .9, 8.7, 4) * near
        h = self._dem(x + wx, y + wy); e = 0.15
        g = np.hypot(self._dem(x + wx + e, y + wy) - h, self._dem(x + wx, y + wy + e) - h) / (e * 100)
        # il rilievo pubblico spiana le torri: pareti piu' ripide, cima a 2999 m
        tow = 1 - sstep(8, 12, r)
        t = np.clip((h - 2470) / 300, 0, 1.25)
        h2 = np.where(h > 2470, 2470 + 529 * (0.55 * sstep(0, .75, t) + 0.45 * t), h)
        h = h + (h2 - h) * tow
        steep = np.clip(sstep(.45, 1.1, g) + tow * sstep(2480, 2560, h) * .8, 0, 1)
        flute = .6 * fbm(x * 1.05, y * 1.05, 0, 4, ridged=True) + .4 * fbm(x * 2.6 + 5, y * 2.6, 3, 3)
        h = h + steep * (flute - .2) * 80
        h = h + (1 - near) * 130 * (fbm(x * .22, y * .22, 7, 6, ridged=True) - .3) * sstep(1500, 2100, h)
        # cenge della dolomia: poche, di spessore variabile e interrotte, mai a scaglie regolari
        for p, amp, k in ((104, .62, 2.0), (39, .38, 13.0)):
            q = h / p + 1.1 * fbm(x * .35, y * .35, k, 3) + .30 * noise(x * 1.7, y * 1.7, k + 4); fr = q - np.floor(q)
            broken = sstep(-.12, .30, fbm(x * .8 + k, y * .8, h / 210 + k, 3))
            h = h + steep * broken * p * amp * (sstep(.2, .8, fr) - fr)
        h = h + (1 - steep) * 7 * fbm(x * 1.6, y * 1.6, 4, 6) + steep * 11 * fbm(x * 4.3, y * 4.3, h / 60, 4) * near
        return (h - 2000) / 100, steep

def rim(th):
    c, s = np.cos(th), np.sin(th)
    return 2.75 * (1 + .09 * fbm(c * 1.3, s * 1.3, 2, 3) + .035 * noise(c * 9, s * 9, 6))

def crack_fields(x, y):
    """(intensita', raggio di arrivo) delle crepe radiali che partono dal tappo."""
    r = np.hypot(x, y); th = np.arctan2(y, x) + .22 * fbm(x * .8, y * .8, 9, 4)
    a = th / (2 * np.pi) * 17; k = np.floor(a); d = np.abs(a - k - .5) * 2 * np.pi / 17 * r
    reach = 3.6 + 3.2 * ((np.sin(k * 12.9898) * 43758.5453) % 1)
    w = .075 * np.clip(1 - r / reach, 0, 1) ** .7
    return np.where(r < reach, 1 - sstep(w * .5, w + 1e-4, d), 0), r

def grid_faces(nr, nt, flip=False):
    i = np.arange(nr - 1)[:, None] * nt; j = np.arange(nt)[None]; k = (j + 1) % nt
    f = np.stack([i + j, i + nt + j, i + nt + k, i + k], -1).reshape(-1, 4)
    return f[:, ::-1] if flip else f

def angles(n, toward=np.pi / 2):
    """Piu' suddivisioni nel settore verso la camera e in quello opposto."""
    u = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return toward + u - .22 * np.sin(2 * u) * 1.6

def build(nt=2600, nr=950, H=None):
    H = H or Height(); th = angles(nt); R = rim(th); c, s = np.cos(th), np.sin(th)
    k = np.linspace(0, 1, nr)[:, None]
    rad = R[None] * np.exp(k ** 1.12 * np.log(225 / R[None]))
    x, y = rad * c, rad * s; z, st = H(x, y); ci, cr = crack_fields(x, y)
    out = {"ground": (np.stack([x, y, z], -1).reshape(-1, 3), grid_faces(nr, nt), st.ravel(), ci.ravel(), cr.ravel())}
    top = z[0]; bot = top.min() - CORK_DEPTH
    def wall(sign, n=220):
        v = np.linspace(0, 1, n)[:, None]; zz = top[None] * (1 - v) + bot * v
        rough = .16 * fbm(c * 5, s * 5, zz * .9, 5) + .10 * fbm(c * 1.5, s * 1.5, zz * 3.2, 3)
        r = R[None] * (1 - .07 * v) + (rough * sstep(0, .03, v)) - (.03 * sstep(0, .02, v) if sign < 0 else -.03 * sstep(0, .02, v))
        return np.stack([r * c, r * s, zz], -1)
    def cap(p, n=40):
        v = np.linspace(1, 0.002, n)[1:, None, None]; q = p[None] * np.array([1, 1, 0]) * v
        q[..., 2] = p[None, :, 2] + .35 * fbm(q[..., 0] * 1.4, q[..., 1] * 1.4, 1, 5) * (1 - v[..., 0]) ** .3
        return q
    hole = wall(+1); hole = np.concatenate([hole, cap(hole[-1])])
    out["hole"] = (hole.reshape(-1, 3), grid_faces(len(hole), nt), np.ones(hole.size // 3), None, None)
    side = wall(-1); side = np.concatenate([side, cap(side[-1])])
    out["side"] = (side.reshape(-1, 3), grid_faces(len(side), nt), np.ones(side.size // 3), None, None)
    n = 340; kk = np.linspace(1, .001, n)[:, None]; xx, yy = R * c * kk, R * s * kk
    zz, st = H(xx, yy); zz[0] = top; ci, cr = crack_fields(xx, yy)
    out["top"] = (np.stack([xx, yy, zz], -1).reshape(-1, 3), grid_faces(n, nt), st.ravel(), ci.ravel() * 0, cr.ravel())
    out["meta"] = {"summit": float(zz[-20:].max()), "rim_min": float(top.min()), "rim_max": float(top.max()), "bottom": float(bot)}
    return out

if __name__ == "__main__":
    import time; t = time.time(); b = build(1200, 500); print(b["meta"], round(time.time() - t, 1), "s")
