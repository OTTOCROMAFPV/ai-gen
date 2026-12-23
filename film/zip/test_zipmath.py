import numpy as np
import zipmath as Z
m = Z.np_m

def test_closed_below_slider_and_before_start():
    s = np.linspace(-5, 30, 200); assert np.all(Z.opening(m, s, 0, 1) == 0)
    assert np.all(Z.opening(m, s[s > 12], 12, 1) == 0)

def test_sheet_never_folds_over_itself():
    u = np.linspace(0, 40, 2000)
    for s in np.linspace(0, 24, 9):
        x = u + Z.shift(m, u, s, Z.LENGTH, 1.15)[0]; assert np.all(np.diff(x) > 0)

def test_slider_only_descends_and_arrives():
    p = [Z.slider(f) for f in range(Z.FRAMES)]; assert all(b >= a for a, b in zip(p, p[1:])); assert p[0] == 0 and abs(p[-1] - Z.LENGTH) < 1e-9
