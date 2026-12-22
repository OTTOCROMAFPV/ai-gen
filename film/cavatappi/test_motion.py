import math
import motion as m

def test_plug_still_until_tension():
    assert all(m.plug_z(f) == 0 for f in range(m.SEATED + 1))

def test_screw_never_backs_out_and_follows_pitch():
    p = [m.penetration(f) for f in range(m.FRAMES)]
    assert all(b >= a - 1e-9 for a, b in zip(p, p[1:]))
    assert abs(p[m.TOUCH]) < 1e-9 and p[m.SEATED] == m.DEPTH
    assert math.isclose(m.screw_angle(m.SEATED), -2 * math.pi * m.DEPTH / m.PITCH)

def test_motion_has_no_jumps():
    for fn, lim in ((m.plug_z, 1.2), (m.penetration, 0.3)):
        assert all(abs(fn(f + 1) - fn(f)) < lim for f in range(m.FRAMES))

def test_cork_is_out_at_the_end():
    assert m.plug_z(m.FRAMES - 1) > 4.5
