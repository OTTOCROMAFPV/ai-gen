"""Terreno, tempi e corsa della spazzola, senza Blender. 1 unita' = 100 m in pianta, rilievo x2,2, z=(quota-270)/45."""
import importlib.util, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).parent
_s = importlib.util.spec_from_file_location("terrain", HERE.parent / "cavatappi/terrain.py"); T = importlib.util.module_from_spec(_s); sys.modules["terrain"] = T; _s.loader.exec_module(T)
T.D = HERE / "data"
FPS, FRAMES = 24, 144
ORG = (16.0, 2.0); FOG = 1.9          # quota media del mare di nebbia
ON, OFF = 15, 128                     # l'aspirazione parte e finisce
STROKES = ((0, -13, 22), (15, -12, 13), (43, -8.5, -13), (72, .5, 13), (100, 8.5, -12), (126, 13, 11), (150, 12, 24))   # fotogramma, x, y
LIFT = 13.0                          # quanto si alza alla fine
DROP = True                           # la spazzola scende dal cielo all'inizio
WIDE, WAND, TILT = 8.4, 15.0, np.radians(52)      # larghezza della spazzola, tubo rigido e sua inclinazione
BIN = (9.0, 43.0)                                 # dove sta il bidone

class Ground:
    def __init__(self):
        from scipy.ndimage import gaussian_filter
        self.h = T.Height(); g = np.linspace(-60, 60, 1500); X, Y = np.meshgrid(g, g); self.map = gaussian_filter(self.h._dem(X + ORG[0], Y + ORG[1]), 7)
    def smooth(self, x, y):
        from scipy.ndimage import map_coordinates
        x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); q = lambda a: np.atleast_1d((a + 60) / 120 * 1499); a = map_coordinates(self.map, [q(y), q(x)], order=1, mode="nearest").reshape(x.shape)
        k = T.sstep(52, 59, np.maximum(np.abs(x), np.abs(y)))
        if np.any(k > 0): a = a * (1 - k) + self.h._dem(np.atleast_1d(x + ORG[0]), np.atleast_1d(y + ORG[1])).reshape(x.shape) * k
        return (a - 270) / 45
    def __call__(self, x, y): return self.smooth(x, y) + .10 * T.fbm(x * .5, y * .5, 9, 4)

def head(f, G=None):
    """Centro della bocca della spazzola."""
    t, x, y = np.array(STROKES, float).T; i = int(np.clip(np.searchsorted(t, f, "right") - 1, 0, len(t) - 2)); u = np.clip((f - t[i]) / (t[i + 1] - t[i]), 0, 1); e = .25 * u + .75 * u * u * (3 - 2 * u)
    dn = (float(T.sstep(0, 14, f)) if DROP else 1.0) * (1 - float(T.sstep(OFF - 1, OFF + 17, f))); return np.array([x[i] + (x[i + 1] - x[i]) * e, y[i] + (y[i + 1] - y[i]) * e, 2.75 + LIFT * (1 - dn) + .10 * np.sin(f * .5)])

def power(f): return float(T.sstep(ON - 3, ON + 5, f)) * (1 - float(T.sstep(OFF - 2, OFF + 6, f)))

def wand_top(f):
    h = head(f); return h + np.array([0, np.cos(TILT), np.sin(TILT)]) * WAND + [0, 1.2, .6]
