"""Controlli rapidi: python -m pytest test_roccia.py"""
import numpy as np
import pytest
import roccia as A

@pytest.fixture(scope="module")
def G(): return A.Ground()

def test_capocchia_tocca_la_roccia_solo_mentre_sfrega(G):
    luce = lambda f: A.head(f)[2] - A.HEAD - float(G.smooth(*A.head(f)[:2]))
    assert all(-.45 < luce(f) < .25 for f in range(A.TOCCO, A.ACCENDE + 1)); assert luce(30) > 1 and luce(100) > 1

def test_fuoco_dopo_lo_sfregamento_e_alba_dopo_la_fiamma():
    assert A.fire(A.ACCENDE - 2) == 0 and A.fire(90) > .95
    assert A.dawn(A.DENTRO - 3) == 0 and A.dawn(A.FRAMES - 1) == 1 and A.sun_el(100) < 0 < A.sun_el(150)

def test_camera_alla_capocchia_quando_si_accende_e_poi_nella_fiamma():
    d = lambda f: np.linalg.norm(A.camera(f)[0] - A.head(f)); assert d(0) > 20 and d(A.ACCENDE) < 4.2
    p = A.camera(A.DENTRO)[0] - A.head(A.DENTRO); assert np.hypot(*p[:2]) < .5 and 1 < p[2] < 4

def test_camera_non_attraversa_il_legno():
    for f in range(A.TAGLIO):
        p = A.camera(f)[0] - A.head(f); k = np.clip(p @ A.END, 0, A.STICK); assert np.linalg.norm(p - k * A.END) > A.HALF * 1.6, f
