"""Geometria e tempi della zip, senza Blender. 1 unita' = 100 m, x est, y nord (= valle), z=(quota-2000)/100.
Le formule usano solo operatori e la classe di funzioni `m`, cosi' valgono sia per numpy sia per i nodi."""
import importlib.util, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).parent
_s = importlib.util.spec_from_file_location("terrain", HERE.parent / "cavatappi/terrain.py"); T = importlib.util.module_from_spec(_s); sys.modules["terrain"] = T; _s.loader.exec_module(T)
T.D = HERE / "data"

FPS, FRAMES = 24, 144
Y0, LENGTH = -6.8, 24.5            # inizio in cresta, lunghezza della corsa
START, STOP = 8, 112               # corsa del cursore
W, FALL, THICK = 7.6, 30.0, 1.15   # semiapertura, estensione del telo che scorre, spessore della neve
HALF, NPX = 48.0, 1600             # mappa delle quote: +-48 unita'

class np_m:
    sin = staticmethod(np.sin); exp = staticmethod(np.exp)
    clip = staticmethod(lambda x: np.clip(x, 0, 1))

def ss(m, a, b, x):
    t = m.clip((x - a) * (1 / (b - a))); return t * t * (3 - t * 2)

def center(m, y): return m.sin(y * .17 + .4) * 1.5

def slider(f):
    u = min(1, max(0, (f - START) / (STOP - START)))
    return LENGTH * (.25 * u + .75 * (u * u * (3 - 2 * u)))

def widen(f): return .85 + .3 * float(ss(np_m, 60, 143, f))

def opening(m, s, S, wide):
    """Semiapertura alla distanza s dalla cima quando il cursore e' in S."""
    return ss(m, .6, 13.0, S - s) * ss(m, -.2, 9.0, s) * W * wide

def shift(m, u, s, S, wide):
    """(spostamento laterale, sollevamento) di un punto del telo a distanza u dalla cerniera."""
    w = opening(m, s, S, wide); k = m.clip(1 - u * (1 / FALL))
    return w * k * k, m.exp(u * -.62) * w * .17

class Ground:
    """Pendio liscio (mappa) piu' dettaglio."""
    def __init__(self):
        g = np.linspace(-HALF, HALF, NPX); X, Y = np.meshgrid(g, g); h = T.Height()._dem(X, Y)
        u = np.abs(X - center(np_m, Y)); from scipy.ndimage import gaussian_filter
        k = (1 - T.sstep(12, 22, u)) * T.sstep(-10, -5, Y) * (1 - T.sstep(17, 24, Y))
        px = NPX / (2 * HALF); hs = gaussian_filter(h, (.8 * px, 2.6 * px)); h = h * (1 - k) + hs * k
        self.map = (h - 2000) / 100 * 1.18
        self.far = T.Height()
    def smooth(self, x, y):
        from scipy.ndimage import map_coordinates
        q = lambda a: (np.asarray(a, float) + HALF) / (2 * HALF) * (NPX - 1)
        a = map_coordinates(self.map, [q(y), q(x)], order=1, mode="nearest"); r = np.maximum(np.abs(x), np.abs(y)); k = T.sstep(HALF - 8, HALF - 1, r)
        if np.any(k > 0): a = a * (1 - k) + (self.far._dem(x, y) - 2000) / 100 * 1.18 * k
        return a
    def __call__(self, x, y):
        z = self.smooth(x, y); e = .3; g = np.hypot(self.smooth(x + e, y) - z, self.smooth(x, y + e) - z) / e
        u = np.abs(x - center(np_m, y)); calm = (1 - T.sstep(13, 24, u)) * T.sstep(-9.5, -6.5, y) * (1 - T.sstep(19, 26, y))
        st = T.sstep(.72, 1.15, g + .22 * T.fbm(x * .5, y * .5, 1, 4)) * (1 - calm)
        rid = T.fbm(x * .55, y * .55, 3, 6, ridged=True) - .3
        z = z + st * 1.0 * rid + (1 - st) * (1 - calm) * .35 * rid + st * .3 * T.fbm(x * 2.4, y * 2.4, z, 4)
        z = z + (1 - st) * (.13 + .06 * (1 - calm)) * T.fbm(x * .7, y * .42, 9, 5) + (1 - st) * .035 * T.fbm(x * 4.2, y * 1.5, 4, 4, ridged=True)
        return z, st
