"""Terreno, tempi e mollette, senza Blender. 1 unita' = 100 m; y locale = lungo la valle verso nord-est, z=(quota-lago)/100 (0 = lago)."""
import importlib.util, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).parent
_s = importlib.util.spec_from_file_location("terrain", HERE.parent / "cavatappi/terrain.py"); T = importlib.util.module_from_spec(_s); sys.modules["terrain"] = T; _s.loader.exec_module(T)
T.D = HERE / "data"
FPS, FRAMES = 24, 144
ROT, ORG = np.radians(52), (-2.6, -.6)     # asse della valle e origine, rispetto al centro dei rilievi
HX, Y0, Y1 = 14.0, -20.0, 16.0             # la coperta: |x| < HX, Y0 < y < Y1
THICK = .42
PEGS = (-6.6, 6.6)
CLAMP, START, END = 15, 19, 122            # le mollette stringono, tirano, si fermano

class Ground:
    def __init__(self):
        from scipy.ndimage import gaussian_filter
        self.h = T.Height(); g = np.linspace(-45, 45, 1200); X, Y = np.meshgrid(g, g); self.raw = self._dem(X, Y); self.lake_map = gaussian_filter((np.abs(self.raw - LAKE) < .9).astype(float), 2.0)
        self.map = gaussian_filter(self.raw, 5)
    def _dem(self, x, y):
        c, s = np.cos(ROT), np.sin(ROT); return self.h._dem(ORG[0] + y * c + x * s, ORG[1] + y * s - x * c)
    def _get(self, m, x, y):
        from scipy.ndimage import map_coordinates
        q = lambda a: (np.asarray(a, float) + 45) / 90 * 1199; return map_coordinates(m, [np.atleast_1d(q(y)), np.atleast_1d(q(x))], order=1, mode="nearest").reshape(np.shape(x))
    def lake(self, x, y): x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); return T.sstep(.35, .65, self._get(self.lake_map, x, y)) * (np.maximum(np.abs(x), np.abs(y)) < 44)
    def smooth(self, x, y):
        x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); a = self._get(self.map, x, y); k = T.sstep(38, 44, np.maximum(np.abs(x), np.abs(y)))
        if np.any(k > 0): a = a * (1 - k) + self._dem(x, y) * k
        return (a - LAKE) / 100 * 1.15
    def __call__(self, x, y):
        """(quota, ripido, lago) del terreno estivo."""
        z = self.smooth(x, y); e = .35; g = np.hypot(self.smooth(x + e, y) - z, self.smooth(x, y + e) - z) / e; lk = self.lake(x, y)
        st = T.sstep(.62, 1.0, g + .22 * T.fbm(x * .45, y * .45, 1, 4) + .25 * T.sstep(6, 11, z)); far = 1 - T.sstep(12, 22, np.maximum(np.abs(x), np.abs(y))) * .0
        rid = T.fbm(x * .42, y * .42, 3, 7, ridged=True) - .3; out = T.sstep(HX, HX + 8, np.abs(x)) + T.sstep(Y1 + 1, Y1 + 9, y) + T.sstep(-Y0 + 1, -Y0 + 9, -y); out = np.minimum(out, 1)
        z = z + (1 - lk) * (.12 * T.fbm(x * .6, y * .6, 9, 5) + out * (.25 + 1.1 * st) * rid + st * out * .3 * T.fbm(x * 2.2, y * 2.2, z, 4)); return z * (1 - lk) + -.02 * lk, st, lk

LAKE = 1785.5   # quota del lago nei rilievi

def edge_dist(x, y):
    """Distanza con segno dal bordo della coperta (positiva dentro), angoli arrotondati."""
    qx = np.abs(x) - (HX - 2); cy, hy = (Y0 + Y1) / 2, (Y1 - Y0) / 2; qy = np.abs(y - cy) - (hy - 2); return 2 - (np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0))

def snowpack(x, y):
    """Neve che resta a terra: piena fuori dalla coperta, sfrangiata appena dentro."""
    d = edge_dist(x, y); n = T.fbm(x * .5, y * .5, 21, 5); return 1 - T.sstep(-.05, 2.2, d - 1.6 * n * T.sstep(.1, 1.0, d))

def normals(P, nx):
    """Normali per vertice della griglia (verso l'alto a riposo)."""
    q = P.reshape(-1, nx, 3); n = np.cross(np.gradient(q, axis=1), np.gradient(q, axis=0)); return (n / (np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9)).reshape(-1, 3)

def peg(i, f):
    """(punta, angolo delle ganasce, apertura): angolo 0 = verso +y, -90 = in giu', -180 = verso -y."""
    x = PEGS[i]; lag = 2.0 * i; k = np.interp(f, (0, CLAMP - 3), (0, 1)); k = k * k * (3 - 2 * k); base = np.array([x, Y0 + .35, 0.])
    u = np.clip((f - START - lag * .6) / (END - START), 0, 1); e = .35 * u + .65 * u * u * (3 - 2 * u); y = Y0 + .35 + 53 * e; up = float(T.sstep(0, .30, u)); dn = float(T.sstep(.66, 1.0, u))
    z = 9.2 * up * (1 - .74 * dn) + .35 * np.sin(f * .21 + i * 1.7) * up * (1 - dn)
    a = -12 - 78 * float(T.sstep(0, .28, u)) - 78 * float(T.sstep(.30, .85, u)); op = 1 - float(T.sstep(CLAMP - 3, CLAMP, f))
    tip = np.array([x + .7 * np.sin(f * .13 + i * 2.4) * up * (1 - dn) - np.sign(x) * 1.0 * up, y, z]); tip += (1 - k) * np.array([np.sign(x) * 2.0, -7.0, 15.0]); return tip, a - 28 * (1 - k), op
