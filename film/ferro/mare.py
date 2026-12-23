"""Capri, corsa del ferro e zona stirata, senza Blender. 1 unita' = 100 m, x est, y nord, z = 0 sul mare."""
import importlib.util, sys
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
HERE = Path(__file__).parent
_s = importlib.util.spec_from_file_location("terrain", HERE.parent / "cavatappi/terrain.py"); T = importlib.util.module_from_spec(_s); sys.modules["terrain"] = T; _s.loader.exec_module(T)
T.D = HERE / "data"
FPS, FRAMES = 24, 192
SOUTH, RELIEF = 60.0, 1.55             # Capri e' SOUTH unita' a nord della corsa; rilievo aumentato
LEN, WIDE = 12.0, 7.4                  # piastra: punta a +x, centro nell'origine
QUOTA = .30                            # sotto della piastra sul mare spianato

class Island:
    def __init__(self): self.h = [(gaussian_filter(h, s), cx, cy, m) for (h, cx, cy, m), s in zip(T.Height().l, (1.2, .5))]
    def smooth(self, x, y):
        x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); h, cx, cy, m = self.h[0]; a = map_coordinates(h, [np.atleast_1d(cy - (y - SOUTH) * 100 / m), np.atleast_1d(cx + x * 100 / m)], order=1, mode="constant", cval=-20).reshape(x.shape); return np.where(a > 1.5, a, -20) / 100 * RELIEF
    def __call__(self, x, y):
        wx, wy = .45 * T.fbm(x * .7, y * .7, 3.1, 5), .45 * T.fbm(x * .7, y * .7, 8.7, 5); h = self.smooth(x + wx, y + wy); e = .25; s = np.hypot(self.smooth(x + wx + e, y + wy) - h, self.smooth(x + wx, y + wy + e) - h) / e; st = T.sstep(.7, 1.6, s) * (h > 0)
        q = h / .8 + .5 * T.fbm(x * .3, y * .3, 2, 3); fr = q - np.floor(q); return h + (h > .05) * (st * (.35 * T.fbm(x * 1.4, y * 1.4, h * .5, 5, ridged=True) + .3 * (T.sstep(.2, .8, fr) - fr)) + .10 * T.fbm(x * 1.2, y * 1.2, 4, 5)), st

def outline(k=1.0, n=160):
    """Contorno della piastra: punta davanti, fianchi pieni, coda tonda (senso antiorario)."""
    t = np.linspace(0, 1, n // 2); x = -LEN / 2 + LEN * (1 - np.cos(np.pi * t)) / 2; u = (x + LEN / 2) / LEN; w = WIDE / 2 * np.sqrt(1 - (1 - (u / .26).clip(0, 1)) ** 2) * (1 - np.clip((u - .30) / .70, 0, 1) ** 1.75) ** .80
    return np.r_[np.c_[x, -w], np.c_[x, w][::-1][1:-1]] * k

# fotogramma, x, y: passata in avanti, ritorno all'indietro spostandosi, seconda passata
KEYS = ((-30, -31, 0), (0, -23, 0), (40, -8, .2), (78, 9, 0), (98, 16.5, -.4), (106, 17.0, -1.2), (140, -7, -7.4), (150, -10, -7.8), (158, -9.5, -7.8), (192, 9, -7.6), (222, 24, -7.6))
from scipy.interpolate import PchipInterpolator
_k = np.array(KEYS, float); _p = PchipInterpolator(_k[:, 0], _k[:, 1:])
def pos(f): return _p(np.clip(f, -30, 222))
def yaw(f): return .055 * np.sin(f * .045) + .05 * float(T.sstep(100, 125, f)) * (1 - float(T.sstep(140, 160, f)))
def pitch(f): return -.035 * float(T.sstep(100, 112, f)) * (1 - float(T.sstep(146, 158, f)))      # punta alzata nel ritorno
def to_local(x, y, f): c, s = np.cos(yaw(f)), np.sin(yaw(f)); p = pos(f); u, v = x - p[0], y - p[1]; return u * c + v * s, -u * s + v * c
def to_world(u, v, f): c, s = np.cos(yaw(f)), np.sin(yaw(f)); p = pos(f); return p[0] + u * c - v * s, p[1] + u * s + v * c

def half_width(u): q = (np.asarray(u, float) + LEN / 2) / LEN; return np.where((q < 0) | (q > 1), -1.0, WIDE / 2 * np.sqrt(1 - (1 - (q / .26).clip(0, 1)) ** 2) * (1 - np.clip((q - .30) / .70, 0, 1) ** 1.75) ** .80)

def arrival(x, y):
    """Fotogramma in cui la piastra arriva a 1,3 unita' da ogni punto (999 = mai) e distanza dal bordo stirato."""
    t = np.full(np.shape(x), 999.0); depth = np.full(np.shape(x), -9.0)
    for f in range(-30, FRAMES + 1):
        u, v = to_local(x, y, f); over = np.maximum(np.abs(u) - LEN / 2, 0); d = np.where(over > 0, -over - np.abs(v), half_width(np.clip(u, -LEN / 2, LEN / 2)) - np.abs(v)); t = np.where((d > -1.3) & (t > 900), f, t); depth = np.maximum(depth, d)
    return t, depth
