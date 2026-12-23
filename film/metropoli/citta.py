"""Metropoli inventata sotto il mare di nebbia: strade, isolati, altezze e corsa della spazzola. 1 unita' = 100 m, z = 0 in strada."""
import importlib.util, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).parent
_s = importlib.util.spec_from_file_location("colline", HERE.parent / "nebbia/colline.py"); C = importlib.util.module_from_spec(_s); sys.modules["colline"] = C; _s.loader.exec_module(C)
C.FRAMES, C.ON, C.OFF, C.DROP, C.LIFT = 192, 48, 172, False, 3.5      # 8 secondi: prima il bocchettone e il tubo, poi si aspira
C.STROKES = ((0, -12, 13), (54, -12, 13), (84, -8.5, -13), (114, .5, 13), (142, 8.5, -12), (168, 13, 11), (198, 12, 24))
T, FPS, FRAMES, ON, OFF, STROKES, WIDE, WAND, TILT, power = C.T, C.FPS, C.FRAMES, C.ON, C.OFF, C.STROKES, C.WIDE, C.WAND, C.TILT, C.power
FOG, HEAD, BIN = 3.75, 7.5, (8.0, 45.0)
PX, PY, STREET = 1.75, 2.45, .36                      # passo degli isolati e larghezza delle strade
PARK, YARD = (-5.07, 1.57, -2.27, 9.62), (1.93, 15.57, 36.93, 53.72)   # parco centrale e spiazzo del bidone

def river(x): return -9.6 + 3.6 * np.sin(np.asarray(x, float) * .075 + .6)
RIVER_W = 2.3

class Ground:
    """Piana ; colline vere solo all'orizzonte."""
    def __init__(self): self.far = C.Ground()
    def smooth(self, x, y):
        x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); k = T.sstep(75, 125, np.hypot(x, y)); z = np.zeros(x.shape)
        return z + (k * (self.far.smooth(x, y) * 1.6 + 1.0) if np.any(k > 0) else 0)
    def __call__(self, x, y): return self.smooth(x, y)

def head(f, G=None): h = C.head(f); h[2] += HEAD - 2.75; return h

def wand_top(f): return head(f) + np.array([0, np.cos(TILT), np.sin(TILT)]) * WAND + [0, 1.2, .6]

class Cap:
    """Altezza massima ammessa per gli edifici: libera la corsa della spazzola, il tubo e la vista delle telecamere."""
    CELL = .5; HALF = 60
    def __init__(self): n = int(2 * self.HALF / self.CELL); self.m = np.full((n, n), 99.); g = (np.arange(n) + .5) * self.CELL - self.HALF; self.X, self.Y = np.meshgrid(g, g)
    def disc(self, p, r, z):
        i = [int((p[k] + self.HALF) / self.CELL) for k in (0, 1)]; w = int(r / self.CELL) + 2; sl = tuple(slice(max(0, i[k] - w), max(0, i[k] + w + 1)) for k in (1, 0)); X, Y, m = self.X[sl], self.Y[sl], self.m[sl]; k = np.hypot(X - p[0], Y - p[1]) < r; m[k] = np.minimum(m[k], z)
    def at(self, x0, x1, y0, y1):
        a = [int(np.clip((v + self.HALF) / self.CELL, 0, self.m.shape[0] - 1)) for v in (x0, x1, y0, y1)]; return float(self.m[a[2]:a[3] + 1, a[0]:a[1] + 1].min()) if max(abs(x0), abs(x1), abs(y0), abs(y1)) < self.HALF else 99.

def inside(b, x0, x1, y0, y1): return x1 > b[0] and x0 < b[1] and y1 > b[2] and y0 < b[3]

def lots(cap, seed=11):
    """(x0, x1, y0, y1, altezza, tipo) di ogni edificio e rettangoli dei marciapiedi."""
    g = np.random.default_rng(seed); out, walk = [], []
    for i in range(int(-88 / PX), int(88 / PX)):
        for j in range(int(-80 / PY), int(100 / PY)):
            x0, x1, y0, y1 = i * PX + STREET / 2, (i + 1) * PX - STREET / 2, j * PY + STREET / 2, (j + 1) * PY - STREET / 2; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; r = np.hypot(cx, cy)
            if r > 84 or inside(PARK, x0, x1, y0, y1) or inside(YARD, x0, x1, y0, y1) or np.min(np.abs(np.array([y0, y1]) - river(cx))) < RIVER_W + .35 or abs(cy - river(cx)) < RIVER_W + .5: continue
            walk.append((x0, x1, y0, y1))
            if g.random() < .025: continue
            core = np.exp(-(((cx + 25) / 8) ** 2 + ((cy - 6) / 15) ** 2)) + np.exp(-(((cx - 26) / 8) ** 2 + ((cy - 2) / 15) ** 2)) + .95 * np.exp(-(((cx + 3) / 24) ** 2 + ((cy - 27) / 7) ** 2)) + .55 * np.exp(-((r / 17) ** 2)); core = core + .35 * max(0, float(T.fbm(cx * .09, cy * .09, 3, 3)))
            nx, ny = (1, 1) if g.random() < .28 + .3 * core else (int(g.integers(1, 3)), int(g.integers(2, 4))); ex, ey = np.linspace(x0 + .03, x1 - .03, nx + 1), np.linspace(y0 + .03, y1 - .03, ny + 1)
            for a in range(nx):
                for b in range(ny):
                    q = (ex[a], ex[a + 1] - .03 * (nx > 1), ey[b], ey[b + 1] - .03 * (ny > 1)); h = .28 + .75 * g.random() ** 1.6 + (7.6 if nx * ny == 1 else 4.4) * core * g.random() ** 1.5; h = min(h, 9.5); c = cap.at(*q); h = min(h, max(.25, c * g.uniform(.82, 1.0) if h > c else h))
                    if r > 45: h = h * .8
                    out.append((*q, h, int(g.integers(0, 5))))
    return out, walk
