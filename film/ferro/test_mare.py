"""Controlli rapidi: python -m pytest test_mare.py"""
import numpy as np
import mare as A

def test_la_piastra_arriva_quando_ci_passa_sopra():
    for f in (20, 60, 120, 180):
        x, y = A.to_world(np.array([0.]), np.array([0.]), f); t, d = A.arrival(x, y); assert t[0] <= f and d[0] > 2

def test_fuori_dalla_corsa_il_mare_resta_mosso():
    t, d = A.arrival(np.array([0., 0.]), np.array([12., -20.])); assert (t > 900).all() and (d < -1).all()

def test_corsa_fluida_e_lontana_dalla_costa():
    p = np.array([A.pos(f) for f in range(A.FRAMES)]); assert np.linalg.norm(np.diff(p, axis=0), axis=1).max() < 1.2
    G = A.Island(); assert (G.smooth(p[:, 0], p[:, 1]) < 0).all() and G.smooth(np.array([-12.]), np.array([A.SOUTH + 2.]))[0] > 3

def test_coordinate_locali_e_mondo_coincidono():
    u, v = A.to_local(*A.to_world(np.array([3.]), np.array([-1.]), 120), 120); assert np.allclose([u[0], v[0]], [3, -1])

def test_davanti_alla_punta_il_mare_e_ancora_da_stirare():
    for v in (0., .2, 1.):
        x, y = A.to_world(np.array([A.LEN / 2 + 4]), np.array([v]), 40); t, _ = A.arrival(x, y); assert 42 < t[0] < 900
