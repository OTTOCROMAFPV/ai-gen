"""Controlli rapidi: python -m pytest test_citta.py"""
import numpy as np
import citta as A

def test_spazzola_sopra_la_nebbia():
    assert min(A.head(f)[2] for f in range(A.FRAMES)) > A.FOG + 1

def test_aspira_solo_nella_seconda_parte():
    assert A.power(20) == 0 and A.power(110) > .9 and A.power(A.FRAMES - 1) < .1

def test_edifici_sotto_il_limite_e_fuori_da_fiume_e_parco():
    cap = A.Cap(); cap.disc((0, 12), 6, 2.0); L, _ = A.lots(cap)
    assert len(L) > 5000
    for x0, x1, y0, y1, h, _t in L:
        assert x1 > x0 and y1 > y0 and not A.inside(A.PARK, x0, x1, y0, y1)
        assert min(abs(y - float(A.river((x0 + x1) / 2))) for y in (y0, y1)) > A.RIVER_W
        assert h <= max(.25, cap.at(x0, x1, y0, y1)) + 1e-6

def test_tubo_continuo():
    p = np.array([A.wand_top(f) for f in range(A.FRAMES)]); assert np.linalg.norm(np.diff(p, axis=0), axis=1).max() < 2.5
