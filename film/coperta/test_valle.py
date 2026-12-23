import numpy as np
import valle as V

def test_pegs_move_without_jumps_and_fold_forward():
    for i in range(2):
        q = np.array([np.r_[V.peg(i, f)[0], V.peg(i, f)[1] / 20] for f in range(V.FRAMES + 1)]); assert np.linalg.norm(np.diff(q, axis=0), axis=1).max() < 2.6
        assert np.all(np.diff(q[V.CLAMP:, 1]) >= -1e-9) and q[-1, 1] > V.Y1 and V.peg(i, V.CLAMP)[2] == 0

def test_snow_is_full_outside_and_gone_inside():
    x = np.array([0., 20, -20, 0, 0]); y = np.array([-2., 0, 0, 30, -30]); s = V.snowpack(x, y); assert s[0] == 0 and np.all(s[1:] == 1)

def test_blanket_normals_point_up():
    X, Y = np.meshgrid(np.arange(5.), np.arange(4.)); n = V.normals(np.stack([X, Y, X * 0], -1).reshape(-1, 3), 5); assert np.allclose(n, [0, 0, 1])
