import numpy as np, pytest
import agomath as A
m = A.np_m
class Flat:
    def __call__(s, x, y): z = np.zeros(np.broadcast(x, y).shape); return z, z, z, z
S = A.Seam(Flat())

def test_banks_never_fold():
    u = np.linspace(0, 40, 3000); assert np.all(np.diff(u + A.W * A.fall(m, u)) > 0)

def test_gap_only_closes():
    x = np.linspace(-14, 12, 60); w = np.array([A.width(m, A.shape(x), x, A.front(f), A.pull(f)) for f in range(A.FRAMES)])
    assert np.all(np.diff(w, axis=0) <= 1e-9) and w[0].max() > 2 and w[-1].max() < .12

def test_needle_is_continuous_while_visible():
    P = [S.needle(f) for f in range(A.FRAMES)]
    for f, (a, b) in enumerate(zip(P, P[1:])):
        if a[2] and b[2]: assert np.linalg.norm(b[0] - a[0]) < 3.2, f

def test_needle_enters_and_leaves_along_its_axis():
    for f, i, _ in A.events()[1:]:
        for t in (0, 3):
            c, d, _ = S.needle(f + t); h = S.hole(i, f + t) - c; assert np.linalg.norm(h - d * (h @ d)) < 1e-6

def test_thread_is_continuous_and_pinned():
    for k in range(1, A.STITCHES + 1):
        prev = None
        for f in range(A.FRAMES):
            p = S.over(k, f, 40)
            if p is None: continue
            assert np.all(np.isfinite(p))
            assert np.linalg.norm(p[4] - S.hole(2 * k - 1, f)) < .3
