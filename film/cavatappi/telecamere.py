"""Aggiunge alla scena del cavatappi le telecamere che girano attorno al soggetto.
In Blender: con la scena aperta, Scripting > Open > questo file > Run Script.
Da riga di comando: python telecamere.py out/cavatappi.blend out/cavatappi_giro.blend
La prima e' una larga che arriva sul soggetto, le altre due gli girano attorno; si susseguono con i marcatori.
In piu', `giro_unico` gli gira attorno per tutta la durata senza stacchi.
Il settore 145-230 gradi e' escluso: li' una cima vicina copre il soggetto."""
import math, sys
import bpy
from mathutils import Vector

POP = 92  # il tappo salta
# nome, fotogrammi, azimut in gradi (0 = est, 90 = nord), distanza, quota, quota del bersaglio, focale. Unita' = 100 m.
RIPRESE = (
    ("larga_arrivo", (0, 47), (288, 316), (82, 29), (34, 17), (11.5, 13), 28),
    ("giro_basso", (48, 87), (330, 392), (21, 19.5), (6.5, 7.5), (11.5, 10), 28),
    ("giro_strappo", (88, 143), (400, 500), (26, 36), (12, 15.5), (10, 13.8), 32),
)
UNICO = ("giro_unico", (0, 143), (238, 500), (33, 36), (19, 15), (13.5, 13), 30)

def morbido(t): t = min(1, max(0, t)); return t * t * (3 - 2 * t)

def posa(ripresa, f):
    """(posizione, bersaglio): velocita' angolare costante, il resto accompagna."""
    nome, (a, b), az, d, z, zt, _ = ripresa; u = (f - a) / (b - a); e = morbido(u)
    if nome == "giro_strappo": e = morbido((f - POP + 2) / 17)  # arretra insieme allo strappo
    m = lambda p, k: p[0] + (p[1] - p[0]) * k
    t = math.radians(m(az, u)); r = m(d, e); bers = Vector((0, 0, m(zt, e)))
    if f >= POP:
        k = .06 * math.exp(-(f - POP) / 9); bers += Vector((k * math.sin(f * 1.9), 0, k * math.cos(f * 2.5)))
    return Vector((r * math.cos(t), r * math.sin(t), m(z, e))), bers

def aggiungi(s):
    for n in [r[0] for r in RIPRESE] + [UNICO[0]]:
        if n in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[n])
        for k in [k for k in s.timeline_markers if k.name == n]: s.timeline_markers.remove(k)
    for r in RIPRESE + (UNICO,):
        o = bpy.data.objects.new(r[0], bpy.data.cameras.new(r[0])); s.collection.objects.link(o)
        o.data.lens = r[6]; o.data.clip_start = .1; o.data.clip_end = 1000; prec = None
        for f in range(r[1][0] - 1, r[1][1] + 2):  # un fotogramma in piu' per lato, per il mosso
            p, b = posa(r, f); e = (b - p).to_track_quat("-Z", "Y").to_euler("XYZ", prec) if prec else (b - p).to_track_quat("-Z", "Y").to_euler()
            o.location = p; o.rotation_euler = prec = e
            o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)
        if r is not UNICO: s.timeline_markers.new(r[0], frame=r[1][0]).camera = o
    s.camera = bpy.data.objects[RIPRESE[0][0]]; s.frame_set(s.frame_start)

if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1].endswith(".blend"):
        from pathlib import Path
        bpy.ops.wm.open_mainfile(filepath=str(Path(sys.argv[1]).resolve())); aggiungi(bpy.context.scene)
        bpy.ops.wm.save_as_mainfile(filepath=str(Path(sys.argv[2]).resolve()), compress=True)
    else: aggiungi(bpy.context.scene)
    print("TELECAMERE OK")
