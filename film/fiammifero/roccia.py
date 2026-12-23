"""Terreno, tempi e gesto del fiammifero, senza Blender. 1 unita' = 60 m, z = (quota-1560)/50, x est, y nord."""
import importlib.util, sys
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates, maximum_filter, minimum_filter
HERE = Path(__file__).parent
_s = importlib.util.spec_from_file_location("terrain", HERE.parent / "cavatappi/terrain.py"); T = importlib.util.module_from_spec(_s); sys.modules["terrain"] = T; _s.loader.exec_module(T)
T.D = HERE / "data"
FPS, FRAMES = 24, 192
TOCCO, ACCENDE, FINE = 50, 64, 68           # la capocchia tocca la roccia, prende fuoco, si stacca
DENTRO, TAGLIO = 106, 132                   # la camera e' nel cuore della fiamma; stacco sulla larga
STICK, HALF, HEAD = 25.0, .46, .74          # lunghezza e mezzo spessore del bastoncino, raggio della capocchia
SUN_AZ = 42.0
_a = np.radians(SUN_AZ); AVANTI, DESTRA, SU = np.array([np.cos(_a), np.sin(_a), 0]), np.array([np.sin(_a), -np.cos(_a), 0]), np.array([0, 0, 1.])
def rel(d, a, s): return d * DESTRA + a * AVANTI + s * SU       # destra, avanti, su rispetto alla corsa della camera
END = rel(.34, -.86, .40); END /= np.linalg.norm(END)           # dalla capocchia verso il fondo del bastoncino
R, NG = 76.0, 1900

# torrioni in piu' verso il sole: copie ruotate di forme vere (centro e raggio sorgente, distanza e azimut di arrivo, scala, rotazione, altezza)
MERRICK, OVEST, EST = (5.5, 0.0, 8.5), (-7.5, 18.5, 8.0), (30.5, 15.5, 8.5)
COPIE = ((EST, 62, 55, 1.15, 70, 1.25), (MERRICK, 92, 31, 1.5, 130, 1.35), (OVEST, 104, 47, 1.5, 200, 1.5), (MERRICK, 150, 60, 2.4, 20, 1.6), (EST, 165, 38.5, 2.0, 160, 1.7), (OVEST, 215, 26, 2.8, 90, 1.9), (MERRICK, 260, 50, 4.2, 250, 2.0), (EST, 300, 68, 4.0, 10, 2.2), (OVEST, 128, 74, 2.2, 300, 1.6), (EST, 122, 14, 2.0, 220, 1.5))

class Ground:
    def __init__(self):
        h = T.Height(); g = np.linspace(-R, R, NG); X, Y = np.meshgrid(g, g); self.h = h; a = gaussian_filter(self.dem(X, Y), 2.5); st = 2 * R / NG
        for _ in range(9):          # filtro d'urto: rende verticali le pareti che il rilievo pubblico ammorbidisce
            lap = gaussian_filter(np.gradient(np.gradient(a, axis=0), axis=0) + np.gradient(np.gradient(a, axis=1), axis=1), 2.0); s = gaussian_filter(np.hypot(*np.gradient(a)) / st, 3); k = T.sstep(.9, 1.6, s)
            a = a + k * np.where(lap < 0, maximum_filter(a, 3) - a, minimum_filter(a, 3) - a) * .8
        a = gaussian_filter(a, 1.1); self.map = a; self.steep = T.sstep(1.0, 2.0, gaussian_filter(np.hypot(*np.gradient(a)) / st, 1.5))
    def dem(self, x, y):
        v = [map_coordinates(h, [cy - y * 60 / m, cx + x * 60 / m], order=1, mode="nearest") for h, cx, cy, m in self.h.l]; w = T.sstep(64, 74, np.maximum(np.abs(x), np.abs(y))); return (v[0] * (1 - w) + v[1] * w - 1560) / 50
    def _at(self, m, x, y): q = lambda a: np.atleast_1d((a + R) / (2 * R) * (NG - 1)); return map_coordinates(m, [q(y), q(x)], order=1, mode="nearest").reshape(np.shape(x))
    def copie(self, x, y, m, base):
        """Contributo delle copie: quota sopra il piano (o ripidita') delle forme sorgente."""
        out = np.zeros(np.shape(x))
        for (cx, cy, r), d, az, k, rot, hs in COPIE:
            a = np.radians(az); X, Y = (x - 6 - d * np.cos(a)) / k, (y - d * np.sin(a)) / k; q = np.hypot(X, Y) < r
            if not q.any(): continue
            c, s = np.cos(np.radians(rot)), np.sin(np.radians(rot)); u, v = X[q] * c - Y[q] * s, X[q] * s + Y[q] * c; w = 1 - T.sstep(.62 * r, r, np.hypot(u, v)); p0 = float(np.percentile(self._at(self.map, cx + r * np.cos(np.arange(0, 6.2, .3)), cy + r * np.sin(np.arange(0, 6.2, .3))), 30)) if base else 0
            out[q] = np.maximum(out[q], np.maximum(0, self._at(m, cx + u, cy + v) - p0) * w * (hs * k if base else 1))
        return out
    def smooth(self, x, y): x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); return self.vero(x, y) + self.copie(x, y, self.map, True)
    def ripido(self, x, y): return np.maximum(self._at(self.steep, x, y) * (np.maximum(np.abs(x), np.abs(y)) < R - 2), self.copie(x, y, self.steep, False))
    def vero(self, x, y):
        x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); a = self._at(self.map, x, y); k = T.sstep(R - 9, R - 1, np.maximum(np.abs(x), np.abs(y)))
        return a * (1 - k) + self.dem(np.atleast_1d(x), np.atleast_1d(y)).reshape(x.shape) * k if np.any(k > 0) else a
    def __call__(self, x, y):
        """(quota, ripidita'): scanalature verticali e strati orizzontali sulle pareti."""
        wx, wy = (.75 * T.fbm(x * .55, y * .55, k, 6) for k in (3.1, 8.7)); s = self.ripido(x, y); k = s; h = self.smooth(x + wx * k, y + wy * k); s = np.maximum(s, self.ripido(x + wx, y + wy))
        for p, amp, c in ((.95, .55, 2.0), (.36, .5, 9.0)):
            q = h / p + .35 * T.fbm(x * .2, y * .2, c, 3); fr = q - np.floor(q); h = h + s * p * amp * (T.sstep(.25, .75, fr) - fr)
        return h + s * .22 * T.fbm(x * 1.8, y * 1.8, h * .5, 4) + (1 - s) * (.035 * T.fbm(x * .9, y * .9, 4, 5) + .02 * T.fbm(x * 5, y * 5, 2, 3)), s

def _curve(k): from scipy.interpolate import PchipInterpolator; return PchipInterpolator([a[0] for a in k], np.array([a[1:] for a in k], float))
# mentre sfrega, la quota segue il profilo della cima
_head = _curve(((0, 2.4, .4, 10.8), (28, 3.1, .5, 9.0), (42, 3.65, .52, 7.35), (TOCCO, 3.8, .5, 6.62), (54, 4.3, .5, 6.80), (57, 4.8, .48, 6.96), (60, 5.4, .45, 7.10), (ACCENDE, 6.3, .4, 7.20), (FINE, 7.0, .38, 7.28), (80, 6.9, .36, 8.7), (100, 6.6, .3, 9.6), (132, 6.2, .2, 10.0), (191, 5.8, .5, 11.0)))
def head(f): f = np.clip(f, 0, FRAMES - 1); return _head(f) + np.array([0, 0, .02 * np.sin(f * 2.4)]) * (TOCCO < f < FINE)

def fire(f):
    """Forza della fiamma: vampata all'accensione, poi regime."""
    return 0.0 if f < ACCENDE - 1 else float(T.sstep(ACCENDE - 1, ACCENDE + 3, f)) * (1 + 1.1 * np.exp(-((f - ACCENDE - 4) / 5.0) ** 2))
def dawn(f): return float(T.sstep(DENTRO - 2, 172, f))
def sun_el(f): return -2.2 + 8.7 * float(T.sstep(DENTRO - 6, FRAMES + 20, f))

# telecamera macro: fotogramma, posizione e bersaglio relativi alla capocchia (destra, avanti, su)
_e = np.array([.34, -.86, .40]) / np.linalg.norm([.34, -.86, .40])
_P = [(0, *(_e * 24 + [-1.05, 0, 1.15]), *(_e * 15)), (9, *(_e * 17.0 + [-1.1, 0, 1.15]), *(_e * 8.5)), (18, *(_e * 10.6 + [-1.25, 0, 1.2]), *(_e * 3.2)), (28, *(_e * 6.0 + [-1.6, 0, 1.3]), *(_e * 1.0)), (42, -1.7, -3.7, 1.35, *(_e * .5)), (56, -1.35, -3.3, .85, .1, 0, .15), (68, -1.2, -3.5, .95, .1, 0, .5), (82, -.9, -4.9, 2.5, 0, 0, 1.9), (95, -.35, -2.7, 2.6, 0, 2, 2.35),
      (DENTRO, 0, 0, 2.5, 0, 6, 2.5), (117, .1, 5.0, 2.7, .2, 14, 2.5), (TAGLIO, .3, 9.5, 3.3, .5, 40, 1.5)]
_cam = _curve(_P); _soft = gaussian_filter(np.array([_head(min(f, FRAMES - 1)) for f in range(FRAMES + 1)]), (3, 0), mode="nearest")
def camera(f):
    k = min(TAGLIO, max(0, f)); c = _cam(k); h = _soft[int(np.clip(round(k), 0, FRAMES))]; return h + rel(*c[:3]), h + rel(*c[3:])
