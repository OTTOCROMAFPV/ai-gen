"""Coreografia pura (niente Blender): tutto in funzione del fotogramma. Unita' = 100 m."""
import math
FPS, FRAMES = 24, 144
TOUCH, SEATED, POP, LAND = 10, 80, 92, 112
PITCH, DEPTH, HOVER, RISE = 1.6, 8.0, 1.6, 6.6

def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)

def plug_z(f):
    """Quota del tappo: ferma, tremito di tensione, strappo con molla smorzata."""
    if f <= SEATED: return 0.0
    z = 0.12 * smooth(SEATED, POP, f)
    if f <= POP: return z
    u = (f - POP) / FPS
    return z + RISE * (1 - math.exp(-3.6 * u) * (math.cos(5.5 * u) + 0.55 * math.sin(5.5 * u)))

def penetration(f):
    """Quanto la punta e' sotto la vetta, nel riferimento del tappo."""
    if f <= TOUCH: return -HOVER * (1 - f / TOUCH)
    u = (f - TOUCH) / (SEATED - TOUCH)
    # partenza con la stessa velocita' della discesa, arrivo da fermo
    if u >= 1: return DEPTH
    v0 = HOVER / TOUCH * (SEATED - TOUCH) / DEPTH
    return DEPTH * ((v0 - 2) * u ** 3 + (3 - 2 * v0) * u ** 2 + v0 * u)

def screw_angle(f):
    """Rotazione legata al passo: l'elica scorre sempre nel proprio canale."""
    return -2 * math.pi * penetration(f) / PITCH

def tremble(f):
    a = 0.035 * smooth(SEATED, POP, f) * (1 - smooth(POP, POP + 8, f))
    return a * math.sin(f * 2.9), a * math.cos(f * 2.3)

def crack(f):
    return 0.35 * smooth(TOUCH, SEATED, f) + 0.65 * smooth(SEATED - 4, POP + 2, f)
