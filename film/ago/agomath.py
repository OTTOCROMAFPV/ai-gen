"""Geometria e tempi dell'ago, senza Blender. 1 unita' = 100 m, x est (= lungo il crepaccio), y nord, z=(quota-2750)/100.
A riposo il ghiacciaio e' chiuso: il crepaccio si ottiene spostando i due lembi. Le formule valgono per numpy e per i nodi."""
import importlib.util, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).parent
_s = importlib.util.spec_from_file_location("terrain", HERE.parent / "cavatappi/terrain.py"); T = importlib.util.module_from_spec(_s); sys.modules["terrain"] = T; _s.loader.exec_module(T)
T.D = HERE / "data"

FPS, FRAMES = 24, 144
X0, X1 = -13.5, 11.5               # estremi del crepaccio
W, FALL, DEPTH = 2.5, 22.0, 8.0    # semiapertura, estensione del lembo che scorre, profondita'
LEN, TILT = 9.0, np.radians(62)    # ago: lunghezza e inclinazione all'ingresso e all'uscita
HOLE = 1.9                         # distanza dei fori dal bordo
HOLES = [(-10.4, 1)] + [(-8.4 + 2.05 * i, 1 if i % 2 else -1) for i in range(9)]   # il primo e' il nodo, poi uscita, entrata, ...
STITCHES = 4
PIERCE0, FIRST, PERIOD = 13, 26, 23   # la punta tocca, prima uscita, durata di un punto
OUT_F, FLIP_F, IN_F = 6, 6, 6
LAST = FIRST + PERIOD * STITCHES      # ultima uscita: l'ago sale e tira
PULL = (LAST + 4, LAST + 19)

class np_m:
    exp = staticmethod(np.exp); clip = staticmethod(lambda x: np.clip(x, 0, 1))

def ss(m, a, b, x):
    t = m.clip((x - a) * (1 / (b - a))); return t * t * (3 - t * 2)

def center(x):
    """Linea del crepaccio, spezzata come il ghiaccio."""
    x = np.asarray(x, float); return .55 * np.sin(x * .42 + 1) + .55 * T.fbm(x * .45, 3.3, 1, 4) - .4

def shape(x): return T.sstep(X0, X0 + 7, x) * (1 - T.sstep(X1 - 6, X1, x))

def exit_f(k): return FIRST + PERIOD * (k - 1)                       # k = 1..STITCHES+1
def entry_f(k): return exit_f(k) + OUT_F + FLIP_F

def front(f):
    """Fin dove i punti gia' tirati hanno accostato i lembi."""
    s = -18.0
    for k in range(1, STITCHES + 1): s += ((HOLES[2 * k][0] + 1.2) - (HOLES[2 * k - 2][0] + 1.2 if k > 1 else -18)) * float(T.sstep(entry_f(k) + 5, entry_f(k) + 15, f))
    return s

def pull(f):
    u = float(T.sstep(*PULL, f)); return .965 * u

def width(m, shp, x, S, P):
    """Semiapertura del crepaccio."""
    return shp * W * (1 - ss(m, -4.0, 4.0, S - x) * .42) * (1 - P)

def fall(m, u):
    k = m.clip(1 - u * (1 / FALL)); return k * k

def lift(m, u, shp, puck, P):
    """Orlo che si arriccia quando la cucitura tira."""
    return m.exp(u * -.75) * shp * puck * P * 1.15

def pucker(x):
    """1 fra un punto e l'altro, meno dove passa il filo."""
    x = np.asarray(x, float); p = np.ones_like(x)
    for a in range(1, 2 * STITCHES + 1, 2): p = p - .65 * np.exp(-(((x - (HOLES[a][0] + HOLES[a + 1][0]) / 2) / .55) ** 2))
    return p

class Ground:
    """Ghiacciaio liscio su griglia, montagne con dettaglio."""
    def __init__(self):
        self.h = T.Height(); g = np.linspace(-40, 40, 1200); X, Y = np.meshgrid(g, g); from scipy.ndimage import gaussian_filter
        h = self.h._dem(X, Y); hs = gaussian_filter(h, 24); k = 1 - T.sstep(9, 17, np.hypot((X + 1) * .72, Y)); self.map = h * (1 - k) + hs * k
    def smooth(self, x, y):
        from scipy.ndimage import map_coordinates
        x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); q = lambda a: (a + 40) / 80 * 1199
        a = map_coordinates(self.map, [q(y), q(x)], order=1, mode="nearest"); k = T.sstep(33, 39, np.maximum(np.abs(x), np.abs(y)))
        if np.any(k > 0): a = a * (1 - k) + self.h._dem(x, y) * k
        return (a - 2750) / 100 * 1.15
    def __call__(self, x, y):
        z = self.smooth(x, y); e = .35; g = np.hypot(self.smooth(x + e, y) - z, self.smooth(x, y + e) - z) / e
        ice = 1 - T.sstep(.16, .42, g + .06 * T.fbm(x * .3, y * .3, 5, 3)); st = T.sstep(.62, 1.05, g + .25 * T.fbm(x * .45, y * .45, 1, 4)) * (1 - ice)
        rid = T.fbm(x * .42, y * .42, 3, 7, ridged=True) - .3
        z = z + (1 - ice) * (.45 + 1.3 * st) * rid + st * .3 * T.fbm(x * 2.2, y * 2.2, z, 4)
        # ghiacciaio: dossi di neve e crepacci minori, lontano dalla cucitura
        near = 1 - T.sstep(4, 9, np.abs(y - center(np.clip(x, X0, X1)))) * 1.0; near = near * T.sstep(X0 - 5, X0 - 1, x) * (1 - T.sstep(X1 + 1, X1 + 5, x))
        q = np.abs(T.fbm(x * .16 + .12 * y, y * .9, 6, 4)); cr = (1 - T.sstep(.0, .035, q)) * T.sstep(.0, .28, T.fbm(x * .11, y * .11, 2, 3)) * ice * (1 - near)
        z = z + ice * (.14 * T.fbm(x * .5, y * .5, 9, 5) + .05 * T.fbm(x * 2.2, y * 3.4, 4, 4, ridged=True)) - .55 * cr
        return z, st, ice, cr

def moraine(x, y):
    """Strisce di detrito trascinate dal ghiaccio, secondo il flusso verso sud-est."""
    out = np.zeros(np.broadcast(x, y).shape); br = .75 + .7 * T.fbm(x * .35, y * .35, 11, 4); wx = x + 1.1 * T.fbm(x * .25, y * .25, 3, 4); wy = y + .8 * T.fbm(x * .25, y * .25, 7, 4)
    for wid, line in ((1.25, ((1, 24), (4.5, 10), (9.5, 0), (15.5, -10), (25, -22), (34, -40), (36, -62))), (.95, ((3, 26), (9, 9), (13, 1), (20, -9), (28.5, -21), (37.5, -39), (40, -62))), (.8, ((13.5, -14), (21, -24), (29, -41), (31, -62)))):
        d = np.full(out.shape, 1e9)
        for (ax, ay), (bx, by) in zip(line, line[1:]):
            t = np.clip(((wx - ax) * (bx - ax) + (wy - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2), 0, 1); d = np.minimum(d, np.hypot(wx - ax - t * (bx - ax), wy - ay - t * (by - ay)))
        out = np.maximum(out, np.exp(-((d / wid) ** 2)))
    return out * br

class Seam:
    """Posizione nel mondo dei fori, dell'ago e del filo a ogni fotogramma."""
    def __init__(self, G):
        self.G = G; self.hz = [float(G(np.array([x]), np.array([float(center(x)) + sd * HOLE]))[0][0]) for x, sd in HOLES]
    def hole(self, i, f):
        x, sd = HOLES[i]; S, P = front(f), pull(f); sh = float(shape(x)); w = width(np_m, sh, x, S, P)
        return np.array([x, float(center(x)) + sd * (HOLE + w * fall(np_m, HOLE)), self.hz[i] + float(lift(np_m, HOLE, sh, float(pucker(x)), P))])
    def ground(self, p, f):
        """Quota del suolo aperto sotto i punti p; -inf sopra il vuoto."""
        S, P = front(f), pull(f); c = center(p[:, 0]); t = np.abs(p[:, 1] - c); sd = np.sign(p[:, 1] - c); sh = shape(p[:, 0]); w = width(np_m, sh, p[:, 0], S, P); u = np.maximum(t - w, 0)
        for _ in range(12): u = np.maximum(t - w * fall(np_m, u), 0)
        z = self.G(p[:, 0], c + sd * u)[0] + lift(np_m, u, sh, pucker(p[:, 0]), P); return np.where((t < w) & (w > .3), -1e9, z)
    def axes(self, i, j, f):
        a, b = self.hole(i, f), self.hole(j, f); h = (b - a) * (1, 1, 0); h /= np.linalg.norm(h); z = np.array([0, 0, 1.])
        return a, b, h * np.cos(TILT) + z * np.sin(TILT), h * np.cos(TILT) - z * np.sin(TILT), h, z
    def needle(self, f):
        """(centro, direzione della punta, visibile)."""
        L = LEN; half = L / 2
        if f < FIRST:   # cade dal cielo e si pianta nel primo foro
            b = self.hole(0, f); d = np.array([.16, .30, -1.]); d /= np.linalg.norm(d); v = L / IN_F; t = f - PIERCE0
            return b + d * (v * t - half if t > -4 else v * -4 - half - 1.05 * v * (-4 - t) * .62), d, t < IN_F + 1
        k = min(STITCHES + 1, int((f - FIRST) // PERIOD) + 1); t = f - exit_f(k)
        if k == STITCHES + 1:   # ultima uscita: sale e tira il filo
            a = self.hole(2 * k - 1, f); d = np.array([.10, .16, 1.]); d /= np.linalg.norm(d)
            r = L * min(t, OUT_F) / OUT_F * 1.0 - half + 3.6 * float(T.sstep(OUT_F - 3, OUT_F + 16, t)) + .12 * np.exp(-max(0, f - PULL[1]) / 5) * np.sin(max(0, f - PULL[1]) * 1.9)
            return a + d * r, d, True
        a, b, d0, d1, h, z = self.axes(2 * k - 1, 2 * k, f)
        if t <= OUT_F: return a + d0 * (L * t / OUT_F - half), d0, True
        if t <= OUT_F + FLIP_F:
            u = (t - OUT_F) / FLIP_F; c0, c1 = a + d0 * half, b - d1 * half; m = L * FLIP_F / OUT_F
            c = (2 * u**3 - 3 * u**2 + 1) * c0 + (u**3 - 2 * u**2 + u) * m * d0 + (3 * u**2 - 2 * u**3) * c1 + (u**3 - u**2) * m * d1
            g = TILT * (1 - 2 * u * u * (3 - 2 * u)); return c, h * np.cos(g) + z * np.sin(g), True
        q = t - OUT_F - FLIP_F; return b + d1 * (L * q / IN_F - half), d1, q <= IN_F + .5
    def eye(self, f): c, d, _ = self.needle(f); return c - d * (LEN / 2 - 1.0)

    def over(self, k, f, n):
        """Filo sopra il crepaccio per il punto k: segue la cruna, poi si posa e si tende. None se non e' ancora uscito."""
        t = f - exit_f(k); up = OUT_F - 1
        if t < up - .5: return None
        a = self.hole(2 * k - 1, f); q = f - entry_f(k); u = np.linspace(0, 1, n)[:, None]
        if k == STITCHES + 1:
            e = self.eye(f); p = a + (e - a) * u; w = .10 * np.exp(-max(0, f - PULL[0]) / 7); p[:, 0] += w * np.sin(u[:, 0] * np.pi * 2) * np.sin(f * 1.7) * np.sin(np.pi * u[:, 0]); return self._tail(p, a, None)
        b = self.hole(2 * k, f); sunk = q > IN_F - 1; e = b if sunk else self.eye(f); L = np.linalg.norm(e - a)
        amp = 1.9 * float(T.sstep(up, up + 8, t)); 
        if sunk: s = q - IN_F + 1; amp = .38 + (amp - .38) * np.exp(-s / 3.2) * (1 + .25 * np.sin(s * 1.6)); amp = amp * (1 - .55 * pull(f)) 
        p = a + (e - a) * u; p[:, 2] += amp * np.sin(np.pi * u[:, 0]) ** .8 * min(1, L / 4)
        if sunk: g = self.ground(p, f) + .16; k_ = g > -100; p[k_, 2] = np.maximum(p[k_, 2], g[k_]); p[1:-1, 2] = (p[:-2, 2] + p[1:-1, 2] * 2 + p[2:, 2]) / 4
        return self._tail(p, a, b if sunk else None)
    def under(self, k, f, n):
        """Filo nel crepaccio fra l'entrata del punto k e l'uscita del successivo."""
        if f < exit_f(k + 1) - 2: return None
        a, b = self.hole(2 * k, f), self.hole(2 * k + 1, f); u = np.linspace(0, 1, n)[:, None]; p = a + (b - a) * u; p[:, 2] -= 1.7 * np.clip(np.sin(np.pi * u[:, 0]) * 2.2, 0, 1) ** .7 + .15; return p
    def _tail(self, p, a, b):
        dn = np.linspace(1, .25, 4)[:, None] * (0, 0, -.9); p = np.r_[a + dn, p]; return p if b is None else np.r_[p, b + dn[::-1]]
    def trail(self, f, n, length=10.0):
        """Coda del filo dietro l'ago in caduta, fino al nodo."""
        c, d, _ = self.needle(min(f, FIRST - 1)); b = self.hole(0, f); a = np.linspace(length, 0, n)[:, None]; e = c - d * (LEN / 2 - 1.0); p = e - d * a
        h = np.clip((p[:, 2] - b[2]) / 6, 0, 1); w = h * np.linspace(1, 0, n) ** .8; p[:, 0] += w * 1.5 * np.sin(a[:, 0] * .75 + f * .42); p[:, 1] += w * 1.1 * np.cos(a[:, 0] * .6 + f * .35); p[:, 2] = np.where(h > 0, p[:, 2], p[:, 2])
        lo = p[:, 2] < b[2] - 1.2
        if p[0, 2] < b[2] + .25 or f >= FIRST: s = np.linspace(0, 1, n)[:, None]; p = b + np.array([0, 0, .25 - 1.5 * 1]) * s + (0, 0, .25) * (1 - s)     # il nodo si ferma sul foro
        else: p[lo] = b - (0, 0, 1.2)
        return p

def events():
    """(fotogramma, foro, verso) di ogni perforazione; +1 = entra, -1 = esce."""
    ev = [(PIERCE0, 0, 1)]
    for k in range(1, STITCHES + 1): ev += [(exit_f(k), 2 * k - 1, -1), (entry_f(k), 2 * k, 1)]
    return ev + [(LAST, 2 * STITCHES + 1, -1)]
