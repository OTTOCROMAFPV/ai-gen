"""La zip sulla Marmolada: telo di neve deformato con Geometry Nodes, primavera sotto, valanga."""
import argparse, importlib.util, math, sys
from pathlib import Path
import bpy, numpy as np
from mathutils import Vector
import zipmath as Z
T, NP = Z.T, Z.np_m
HERE = Path(__file__).parent; OUT = HERE / "out"
sys.path.append(str(HERE.parent / "cavatappi"))
_s = importlib.util.spec_from_file_location("scene_base", HERE.parent / "cavatappi/scene.py"); B = importlib.util.module_from_spec(_s); _s.loader.exec_module(B)
B.HERE = HERE; B.SUN_AZ, B.SUN_EL = 14, 29
N, rgb, mesh = B.N, B.rgb, B.mesh

# ---------- le formule di zipmath dentro i nodi ----------
class V:
    t = None
    def __init__(s, k): s.k = k
    @staticmethod
    def op(o, a, b=None, clamp=False):
        n = V.t.nodes.new("ShaderNodeMath"); n.operation = o; n.use_clamp = clamp
        for i, x in enumerate((a, b)):
            if isinstance(x, V): V.t.links.new(x.k, n.inputs[i])
            elif x is not None: n.inputs[i].default_value = float(x)
        return V(n.outputs[0])
    def __add__(s, o): return V.op("ADD", s, o)
    def __sub__(s, o): return V.op("SUBTRACT", s, o)
    def __rsub__(s, o): return V.op("SUBTRACT", o, s)
    def __mul__(s, o): return V.op("MULTIPLY", s, o)
    __radd__ = __add__; __rmul__ = __mul__
class node_m:
    sin = staticmethod(lambda x: V.op("SINE", x)); exp = staticmethod(lambda x: V.op("EXPONENT", x)); clip = staticmethod(lambda x: V.op("ADD", x, 0, True))

def zip_nodes(img):
    t = bpy.data.node_groups.new("apertura", "GeometryNodeTree"); V.t = t; new, link = t.nodes.new, t.links.new
    for io in ("INPUT", "OUTPUT"): t.interface.new_socket("Geometry", in_out=io, socket_type="NodeSocketGeometry")
    gi, go = new("NodeGroupInput"), new("NodeGroupOutput")
    def attr(k): n = new("GeometryNodeInputNamedAttribute"); n.data_type = "FLOAT"; n.inputs[0].default_value = k; return V(n.outputs[0])
    def value(name): n = new("ShaderNodeValue"); n.name = name; return V(n.outputs[0])
    S, wide = value("S"), value("wide"); u, s, side, rx, ry = map(attr, ("u", "s", "side", "rx", "ry"))
    lat, lift = Z.shift(node_m, u, s, S, wide); dx = side * lat
    def height(x, y):
        c = new("ShaderNodeCombineXYZ"); link(((x + Z.HALF) * (1 / (2 * Z.HALF))).k, c.inputs[0]); link(((y + Z.HALF) * (1 / (2 * Z.HALF))).k, c.inputs[1])
        i = new("GeometryNodeImageTexture"); i.inputs["Image"].default_value = img; i.extension = "EXTEND"; i.interpolation = "Linear"; link(c.outputs[0], i.inputs["Vector"])
        q = new("FunctionNodeSeparateColor"); link(i.outputs[0], q.inputs[0]); return V(q.outputs[0])
    dz = height(rx + dx, ry) - height(rx, ry) + lift
    c = new("ShaderNodeCombineXYZ"); link(dx.k, c.inputs[0]); link(dz.k, c.inputs[2])
    sp = new("GeometryNodeSetPosition"); link(gi.outputs[0], sp.inputs["Geometry"]); link(c.outputs[0], sp.inputs["Offset"]); link(sp.outputs[0], go.inputs[0])
    for f in range(Z.FRAMES + 1):
        for k, x in (("S", Z.slider(f)), ("wide", Z.widen(f))):
            o = t.nodes[k].outputs[0]; o.default_value = x; o.keyframe_insert("default_value", frame=f)
    return t

# ---------- materiali ----------
def mat_snow():
    m = bpy.data.materials.new("neve"); n = N(m); P = n("ShaderNodeTexCoord").outputs["Object"]; at = lambda k: n("ShaderNodeAttribute", attribute_name=k).outputs[2]
    drift = n.noise(n("ShaderNodeMapping", {"Vector": P, "Scale": (1, .45, 1)}).outputs[0], 1.6, 8, .6); grain = n.noise(P, 16, 6, .6)
    snow = n.mix(n.ramp(drift, .3, .7), rgb(.74, .80, .88), rgb(.88, .90, .92))
    z = n("ShaderNodeSeparateXYZ", {0: P}).outputs[2]; lay = n.noise(n("ShaderNodeCombineXYZ", {2: n.math("MULTIPLY", z, 7.0)}).outputs[0], 1.0, 4)
    snow = n.mix(n.ramp(at("skirt"), .05, .3), snow, n.mix(n.ramp(lay, .4, .6), rgb(.50, .66, .82), rgb(.78, .86, .92)))
    rock = n.mix(n.ramp(n.noise(P, 2.2, 8, .65), .35, .65), rgb(.10, .092, .088), rgb(.27, .235, .205))
    k = n.ramp(n.math("ADD", at("steep"), n.math("MULTIPLY", n.math("SUBTRACT", n.noise(P, 1.9, 8, .7), .5), 1.5)), .42, .60)
    b = n("ShaderNodeBump", {"Height": n.math("ADD", drift, n.math("MULTIPLY", grain, .22)), "Strength": .55, "Distance": .16}).outputs[0]
    n.out(n("ShaderNodeBsdfPrincipled", {"Base Color": n.mix(k, snow, rock), "Roughness": .62, "Specular IOR Level": .3, "Normal": b}).outputs[0]); return m

def mat_spring():
    m = bpy.data.materials.new("prato"); n = N(m); P = n("ShaderNodeTexCoord").outputs["Object"]
    a, b, c = n.noise(P, .55, 5), n.noise(P, 3.5, 8, .65), n.noise(P, 24, 5, .7)
    g = n.mix(n.ramp(b, .3, .7), rgb(.055, .135, .018), rgb(.17, .30, .045)); g = n.mix(n.math("MULTIPLY", n.ramp(a, .52, .70), .6), g, rgb(.30, .34, .07)); g = n.mix(n.math("MULTIPLY", n.ramp(c, .45, .75), .45), g, rgb(.03, .07, .012))
    vo = n("ShaderNodeTexVoronoi", {"Vector": P, "Scale": 11.0}); hue = n("ShaderNodeSeparateColor", {0: vo.outputs["Color"]})
    col = n.mix(n.ramp(hue.outputs[0], .30, .34), rgb(.90, .55, .04), n.mix(n.ramp(hue.outputs[0], .64, .68), rgb(.75, .12, .32), rgb(.88, .86, .80)))
    fl = n.math("MULTIPLY", n.math("SUBTRACT", 1.0, n.ramp(vo.outputs["Distance"], .16, .30)), n.math("MULTIPLY", n.ramp(n.noise(P, .8, 4), .46, .58), n.ramp(hue.outputs[1], .35, .4)))
    g = n.mix(fl, g, col); st = n("ShaderNodeAttribute", attribute_name="stream").outputs[2]; g = n.mix(n.ramp(st, .10, .45), g, rgb(.24, .22, .18))
    bu = n("ShaderNodeBump", {"Height": n.math("ADD", b, n.math("MULTIPLY", c, .5)), "Strength": .7, "Distance": .12}).outputs[0]
    earth = n("ShaderNodeBsdfPrincipled", {"Base Color": g, "Roughness": .9, "Specular IOR Level": .15, "Normal": bu}).outputs[0]
    wb = n("ShaderNodeBump", {"Height": n.noise(n("ShaderNodeMapping", {"Vector": P, "Scale": (1, .35, 1)}).outputs[0], 9, 5), "Strength": .5, "Distance": .06}).outputs[0]
    foam = n.ramp(n.noise(n("ShaderNodeMapping", {"Vector": P, "Scale": (1, .3, 1)}).outputs[0], 7, 6, .7), .55, .68)
    water = n("ShaderNodeBsdfPrincipled", {"Base Color": n.mix(foam, rgb(.03, .16, .20), rgb(.8, .86, .88)), "Roughness": .08, "Normal": wb}).outputs[0]
    n.out(n("ShaderNodeMixShader", {0: n.ramp(st, .5, .62), 1: earth, 2: water}).outputs[0]); return m

def mat_plain(name, c1, c2, scale=4, rough=.8, bump=.4, haze=True, **kw):
    m = bpy.data.materials.new(name); n = N(m); P = n("ShaderNodeTexCoord").outputs["Object"]; x = n.noise(P, scale, 7, .65)
    r = n("ShaderNodeObjectInfo").outputs["Random"]; c = n.mix(n.math("ADD", n.math("MULTIPLY", n.ramp(x, .35, .65), .65), n.math("MULTIPLY", r, .35)), rgb(*c1), rgb(*c2))
    n.out(n("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": rough, "Normal": n("ShaderNodeBump", {"Height": x, "Strength": bump, "Distance": .1}).outputs[0], **kw}).outputs[0], haze); return m

def mat_tape():
    m = bpy.data.materials.new("cimosa"); n = N(m); P = n("ShaderNodeTexCoord").outputs["Object"]
    w = n("ShaderNodeTexWave", {"Vector": P, "Scale": 5.5, "Distortion": .3}, bands_direction="DIAGONAL").outputs[1]
    c = n.mix(w, rgb(.30, .012, .014), rgb(.62, .035, .03)); u = n("ShaderNodeAttribute", attribute_name="u").outputs[2]
    st = n.math("MULTIPLY", n.ramp(u, 1.18, 1.21), n.math("SUBTRACT", 1.0, n.ramp(u, 1.27, 1.30))); c = n.mix(st, c, rgb(.85, .78, .66))
    n.out(n("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": .85, "Sheen Weight": .3, "Normal": n("ShaderNodeBump", {"Height": w, "Strength": .5, "Distance": .05}).outputs[0]}).outputs[0]); return m

# ---------- geometria ----------
def quads(nr, nc, flip=False):
    i = np.arange(nr - 1)[:, None] * nc; j = np.arange(nc - 1)[None]; f = np.stack([i + j, i + j + 1, i + nc + j + 1, i + nc + j], -1).reshape(-1, 4); return f[:, ::-1] if flip else f

def spacing(a, b, n, dense):
    """n punti fra a e b, fitti dove dense(x) e' alta."""
    x = np.linspace(a, b, 40000); c = np.cumsum(dense(x)); return np.interp(np.linspace(c[0], c[-1], n), c, x)

def sheet(G, q, mat, mod):
    ys = spacing(-170, 90, int(1150 * q), lambda y: 1 / (1 + np.maximum(0, np.abs(y - 9) - 18) * .16))
    us = spacing(0, 150, int(560 * q), lambda u: 1 / (1 + np.maximum(0, u - 1) * .11)); sk = np.linspace(-1, 0, 14)[:-1]
    for side in (-1, 1):
        U = np.r_[np.zeros(13), us]; u, y = np.meshgrid(U, ys); x = Z.center(NP, y) + side * u; z, st = G(x, y); K = np.r_[-sk, us * 0]
        rag = T.fbm(y * 1.3, K[None] * 4 + side, 2, 4); cut = T.sstep(-.4, .3, y - Z.Y0) * (1 - T.sstep(Z.LENGTH + .3, Z.LENGTH + 1.2, y - Z.Y0))  # niente taglio fuori dalla cerniera
        z = z - K[None] * (Z.THICK + 1.7) * cut; x = x + side * cut * (K[None] > 0) * np.minimum(K[None] * 6, 1) * (.10 + .22 * np.abs(rag)); ok = np.ones(x.size)
        mod(mesh(f"neve{side}", np.stack([x, y, z], -1).reshape(-1, 3), quads(len(ys), len(U), side < 0), mat,
                 (("u", u.ravel()), ("s", (y - Z.Y0).ravel()), ("side", ok * side), ("rx", (Z.center(NP, y) + side * u).ravel()), ("ry", y.ravel()), ("steep", st.ravel()), ("skirt", np.broadcast_to(K, x.shape).ravel()))))

PITCH = .56
def teeth_and_tape(G, brass, tape, mod):
    box = np.array([[a, b, c] for a in (0, 1) for b in (0, 1) for c in (0, 1)], float); faces = np.array([[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]])
    for side in (-1, 1):
        ss = np.arange(.2, Z.LENGTH + 1.5, PITCH) + (PITCH / 2 if side > 0 else 0); v, f, U, S_, X, Y = [], [], [], [], [], []
        for i, s in enumerate(ss):
            u = -.27 + .85 * box[:, 0]; nar = np.where(box[:, 0] > .5, .72, 1); y = Z.Y0 + s + (box[:, 1] - .5) * .34 * nar; yc = Z.Y0 + s; cx = float(Z.center(NP, yc)); x = cx + side * u
            v.append(np.c_[x, y, G.smooth(x, y) + .02 + box[:, 2] * .36]); f.append(faces + 8 * i); U += [.1] * 8; S_ += [s] * 8; X += [cx + side * .1] * 8; Y += [yc] * 8
        F = np.concatenate(f); o = mesh(f"denti{side}", np.concatenate(v), F if side > 0 else F[:, ::-1], brass, (("u", U), ("s", S_), ("side", np.full(len(U), side)), ("rx", X), ("ry", Y)), False); mod(o)
        b = o.modifiers.new("smusso", "BEVEL"); b.width = .05; b.segments = 2
        ys = np.linspace(Z.Y0 - .1, Z.Y0 + Z.LENGTH + 1.8, 500); us = np.linspace(.12, 1.5, 16); u, y = np.meshgrid(us, ys); x = Z.center(NP, y) + side * u
        z = G(x, y)[0] + .075 - .09 * T.sstep(1.4, 1.5, u)
        mod(mesh(f"cimosa{side}", np.stack([x, y, z], -1).reshape(-1, 3), quads(500, 16, side < 0), tape, (("u", u.ravel()), ("s", (y - Z.Y0).ravel()), ("side", np.full(u.size, side)), ("rx", x.ravel()), ("ry", y.ravel()))))

def plate(name, pts, z0, z1, mat, holes=(), bevel=.07):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "2D"; cu.fill_mode = "BOTH"; cu.extrude = (z1 - z0) / 2 - bevel; cu.bevel_depth = bevel; cu.bevel_resolution = 4; cu.offset = -bevel
    for ring in (pts, *holes):
        sp = cu.splines.new("POLY"); sp.points.add(len(ring) - 1); sp.use_cyclic_u = True
        for p, (x, y) in zip(sp.points, ring): p.co = (x, y, 0, 1)
    cu.materials.append(mat); o = bpy.data.objects.new(name, cu); bpy.context.collection.objects.link(o); o.location.z = (z0 + z1) / 2; return o

def super_ring(cx, cy, rx, ry, e=2.0, n=72):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False); c, s = np.cos(a), np.sin(a); return list(zip(cx + rx * np.sign(c) * np.abs(c) ** (2 / e), cy + ry * np.sign(s) * np.abs(s) ** (2 / e)))

def slider(steel, brass):
    root = bpy.data.objects.new("cursore", None); bpy.context.collection.objects.link(root); parts = []
    y = np.linspace(-1.75, 1.75, 60); t = (y + 1.75) / 3.5; w = (1.42 - .42 * t) * np.sqrt(np.clip(1 - np.abs(2 * t - 1) ** 5, .0, 1)); prof = list(zip(w, y)) + list(zip(-w[::-1], y[::-1]))
    parts.append(plate("piastra", prof, .50, .82, brass)); wl = np.where(np.abs(2 * t - 1) < .8, 1, .9)
    for sd in (-1, 1): parts.append(plate(f"guida{sd}", [(sd * a, b) for a, b in list(zip(w * wl, y))[6:-6] + list(zip((w * wl - .24), y))[6:-6][::-1]], .06, .62, steel, bevel=.05))
    a = np.linspace(0, np.pi, 40); arch = np.stack([a * 0, -np.cos(a) * .95, .78 + np.sin(a) * .62], -1); parts.append(mesh("ponte", *B.tube(arch, np.full(40, .17), 24), brass))
    pull = bpy.data.objects.new("tirante", None); bpy.context.collection.objects.link(pull); pull.location = (0, .62, 1.12); pull.parent = root
    p1 = plate("anello", super_ring(0, .62, .62, .85, 2.6), -.11, .11, steel, [super_ring(0, .55, .34, .52, 2.4)], .05); yy = np.linspace(0, 1, 40)
    ww = .46 + .30 * T.sstep(0, .9, yy); ww *= np.sqrt(np.clip(1 - np.clip((yy - .85) / .15, 0, 1) ** 2, 0, 1)) * .9 + .1; body = [(a, 1.15 + 3.5 * b) for a, b in zip(ww, yy)] + [(-a, 1.15 + 3.5 * b) for a, b in zip(ww[::-1], yy[::-1])]
    p2 = plate("linguetta", body, -.13, .13, brass, [super_ring(0, 3.85, .36, .42)], .06); p3 = plate("rilievo", super_ring(0, 2.35, .30, .78, 5), .10, .21, steel, bevel=.03)
    for p in (p1, p2, p3): p.parent = pull
    for p in parts: p.parent = root
    root.scale = (1.12,) * 3; return root, pull

def tree_meshes():
    g = np.random.default_rng(2); K = []
    gre = mat_plain("abete", (.012, .04, .014), (.045, .10, .03), 6); fol = [mat_plain(k, *c, 5) for k, c in (("foglie", ((.07, .17, .02), (.20, .34, .05))), ("ciliegio", ((.55, .20, .28), (.85, .55, .60))), ("melo", ((.62, .58, .52), (.88, .85, .80))))]; bark = mat_plain("corteccia", (.05, .03, .02), (.12, .08, .05))
    def cone(r0, r1, z0, z1, n=14, jag=.0):
        a = np.linspace(0, 2 * np.pi, n, endpoint=False); r = r0 * (1 + jag * g.uniform(-1, 1, n)); lo = np.c_[r * np.cos(a), r * np.sin(a), z0 + g.uniform(-.04, .04, n) * (jag > 0)]; hi = np.c_[r1 * np.cos(a), r1 * np.sin(a), np.full(n, z1)]; return np.r_[lo, hi], T.grid_faces(2, n)[:, ::-1]
    def join(ps, mats, name):
        V_, F, I, o = [], [], [], 0
        for v, f, i in ps: V_.append(v); F.append(f + o); I += [i] * len(f); o += len(v)
        ob = mesh(name, np.concatenate(V_), np.concatenate(F), mats[0], smooth=False); me = ob.data
        for x in mats[1:]: me.materials.append(x)
        me.polygons.foreach_set("material_index", np.array(I, np.int32)); bpy.data.objects.remove(ob); return me
    for k in range(3):
        ps = [(*cone(.04, .03, -.1, .2, 6), 1)] + [(*cone(.27 * (1 - i / 7.5), .03, .12 + i * .125, .36 + i * .13, 14, .28), 0) for i in range(7)]; K.append(join(ps, (gre, bark), f"abete{k}"))
    for m in fol:
        ps = [(*cone(.05, .03, -.1, .45, 7), 1)]
        for _ in range(8):
            c = g.normal(size=3) * (.15, .15, .10) + (0, 0, .62); r = g.uniform(.15, .24); th, ph = np.linspace(.02, np.pi - .02, 8), np.linspace(0, 2 * np.pi, 11, endpoint=False); q = np.stack([np.sin(th)[:, None] * np.cos(ph), np.sin(th)[:, None] * np.sin(ph), np.cos(th)[:, None] * np.ones(11)], -1).reshape(-1, 3)
            ps.append((q * r * (1 + .3 * T.noise(q[:, 0] * 3 + c[0] * 9, q[:, 1] * 3, q[:, 2] * 3)[:, None]) + c, T.grid_faces(8, 11)[:, ::-1], 0))
        K.append(join(ps, (m, bark), m.name + "_albero"))
    return K

def inst(col, name, me, loc, scale, rot): o = bpy.data.objects.new(name, me); col.objects.link(o); o.location = loc; o.rotation_euler = (0, 0, rot); o.scale = (scale,) * 3; return o

def stream_x(y): return Z.center(NP, y) + 1.0 * np.sin(y * .62) + .45 * np.sin(y * 1.45 + 1)

def spring(G, q):
    ys = np.linspace(Z.Y0 - 1, Z.Y0 + Z.LENGTH + 3, int(1300 * q)); us = np.linspace(-13.5, 13.5, int(1000 * q)); u, y = np.meshgrid(us, ys); x = Z.center(NP, y) + u
    def H(x, y):
        d = np.abs(x - stream_x(y)); w = .20 + .010 * (y - Z.Y0); st = 1 - T.sstep(w * .6, w * 1.9, d)
        return G.smooth(x, y) - Z.THICK - .28 * np.exp(-((d / 1.3) ** 2)) + .30 * T.fbm(x * .38, y * .38, 2, 4) * T.sstep(.3, 2, d) + .05 * T.fbm(x * 2, y * 2, 5, 3) - .06 * st, st
    z, st = H(x, y); mesh("primavera", np.stack([x, y, z], -1).reshape(-1, 3), quads(len(ys), len(us)), mat_spring(), (("stream", st.ravel()),)); return H

def reveal(u, s):
    """Primo fotogramma in cui il punto resta scoperto."""
    for f in range(Z.FRAMES):
        if Z.opening(NP, s, Z.slider(f), Z.widen(f)) > u + .25: return f

def forest(G, H, K):
    g = np.random.default_rng(8); col = bpy.data.collections.new("alberi"); bpy.context.scene.collection.children.link(col); n = 0
    for _ in range(5200):
        s = g.uniform(1, Z.LENGTH + 1); u = g.uniform(-9.3, 9.3); y = Z.Y0 + s; x = float(Z.center(NP, y)) + u
        if abs(x - stream_x(y)) < .62 or T.fbm(x * .33, y * .33, 11, 3) < g.uniform(-.12, .5): continue
        f = reveal(abs(u), s)
        if f is None: continue
        broad = g.random() < .42; sc = g.uniform(.55, 1.05); o = inst(col, "p", K[3 + int(g.choice(3, p=[.45, .33, .22]))] if broad else K[int(g.integers(3))], (x, y, float(H(np.array([x]), np.array([y]))[0][0]) - .02), sc, g.uniform(0, 6.3)); n += 1
        for df, k in ((0, .12), (7, 1.12), (12, 1.0)): o.scale = (sc * k,) * 3; o.keyframe_insert("scale", frame=f + df)
    m = 0
    P = np.c_[g.uniform(-45, 45, 9000), g.uniform(19.5, 44, 9000)]; far = np.abs(P[:, 0]) > 0; dens = T.fbm(P[:, 0] * .12, P[:, 1] * .12, 4, 4); z, st = G(P[:, 0], P[:, 1]); lake = np.hypot(G.smooth(P[:, 0] + .4, P[:, 1]) - G.smooth(P[:, 0], P[:, 1]), G.smooth(P[:, 0], P[:, 1] + .4) - G.smooth(P[:, 0], P[:, 1])) < .012
    for (x, y), d, zz, s_, lk in zip(P, dens, z, st, lake):
        if d > g.uniform(-.05, .35) and s_ < .3 and not lk and zz < 5: inst(col, "q", K[int(g.integers(3))], (x, y, zz - .03), g.uniform(.45, .85), g.uniform(0, 6.3)); m += 1
    # baita col tetto rosso
    y = 9.2; x = float(stream_x(y)) + 1.5; hz = float(H(np.array([x]), np.array([y]))[0][0]); wood, roof = mat_plain("assi", (.12, .06, .03), (.25, .13, .06)), mat_plain("tetto", (.32, .05, .03), (.50, .10, .05))
    v = np.array([[a, b, c] for a in (-.42, .42) for b in (-.32, .32) for c in (-.2, .42)]); F = np.array([[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [1, 5, 7, 3]]); r = np.array([[a, b, c] for a in (-.52, .52) for b, c in ((-.46, .36), (0, .80), (.46, .36), (.46, .30), (0, .72), (-.46, .30))]); R = np.array([[0, 6, 7, 1], [1, 7, 8, 2], [3, 9, 10, 4], [4, 10, 11, 5], [0, 1, 4, 5], [1, 2, 3, 4], [6, 11, 10, 7], [7, 10, 9, 8]])
    for o in (mesh("baita", v, F, wood, smooth=False), mesh("tetto", r, R, roof, smooth=False)): o.location = (x, y, hz + .1); o.rotation_euler.z = .5
    return n, m

def blocks(G, mat, count=520):
    g = np.random.default_rng(4); ks = []
    for k in range(6):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1); o = bpy.context.object; me = o.data; v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
        for _ in range(8): d = g.normal(size=3); d /= np.linalg.norm(d); v -= np.clip(v @ d - g.uniform(.45, .8), 0, None)[:, None] * d
        me.vertices.foreach_set("co", v.ravel()); me.shade_flat(); me.materials.append(mat); ks.append(me); bpy.data.objects.remove(o)
    f0 = g.integers(14, 116, count); sd = g.choice([-1, 1], count); S = np.array([Z.slider(f) for f in f0]); s = np.clip(S - g.uniform(1, 9, count), .3, None); y = Z.Y0 + s
    a = np.array([Z.opening(NP, *q) for q in zip(s, S, [Z.widen(f) for f in f0])]); x = Z.center(NP, y) + sd * (a + g.uniform(.3, 3.5, count)); sz = .07 + .42 * g.random(count) ** 3
    P = np.c_[x, y, G.smooth(x, y) + sz]; Ve = np.c_[sd * g.uniform(.5, 3, count), g.uniform(2, 6, count), g.uniform(1, 4, count)]; path = np.repeat(P[None], Z.FRAMES + 1, 0); dt = 1 / 24
    for f in range(1, Z.FRAMES + 1):
        on = f > f0; Ve[on, 2] -= 7 * dt; P[on] += Ve[on] * dt; z0 = G.smooth(P[:, 0], P[:, 1]); gy = (G.smooth(P[:, 0], P[:, 1] + .3) - z0) / .3; hit = on & (P[:, 2] < z0 + sz * .5)
        P[hit, 2] = z0[hit] + sz[hit] * .5; Ve[hit, 2] = np.abs(Ve[hit, 2]) * .32 + Ve[hit, 1] * gy[hit] * .5; Ve[hit, 1] = Ve[hit, 1] * .97 - gy[hit] * 1.6; Ve[hit, 0] *= .97; path[f] = P
    col = bpy.data.collections.new("blocchi"); bpy.context.scene.collection.children.link(col)
    for i in range(count):
        o = inst(col, "b", ks[i % 6], path[f0[i], i], 0, 0); sp = g.normal(size=3) * 4
        for f in range(f0[i], Z.FRAMES + 2, 2): f_ = min(f, Z.FRAMES); o.location = path[f_, i]; o.rotation_euler = sp * (f_ - f0[i]) * dt; o.keyframe_insert("location", frame=f_); o.keyframe_insert("rotation_euler", frame=f_)
        for f, k in ((f0[i] - 1, 0), (f0[i], sz[i])): o.scale = (k,) * 3; o.keyframe_insert("scale", frame=int(f))

def powder():
    d = HERE / "data/snow"
    if not (d / "snow_0000.vdb").exists(): return print("valanga assente: esegui avalanche.py")
    v = bpy.data.volumes.new("valanga"); v.filepath = str(d / "snow_0000.vdb"); v.is_sequence = True; v.frame_start = 0; v.frame_offset = -1; v.frame_duration = Z.FRAMES
    o = bpy.data.objects.new("valanga", v); bpy.context.scene.collection.objects.link(o); m = bpy.data.materials.new("polverosa"); n = N(m); P = n("ShaderNodeTexCoord").outputs["Object"]
    a = n("ShaderNodeAttribute", attribute_name="density").outputs[2]; nz = n.noise(P, 1.15, 7, .64)
    k = n.math("MULTIPLY", n.math("POWER", a, .85), n.math("MULTIPLY", n.ramp(nz, .40, .55), 26.0)); em = n.math("MULTIPLY", k, .055)
    n("ShaderNodeOutputMaterial", {"Volume": n("ShaderNodeVolumePrincipled", {"Color": rgb(.97, .975, .985), "Density": k, "Density Attribute": "", "Anisotropy": 0.0, "Emission Color": rgb(.80, .87, 1.0), "Emission Strength": em}).outputs[0]}); v.materials.append(m)

def camera():
    s = bpy.context.scene; c = bpy.data.objects.new("camera", bpy.data.cameras.new("camera")); s.collection.objects.link(c); s.camera = c; c.data.lens = 30; c.data.clip_end = 1000
    key = lambda a, b, k: Vector(a).lerp(Vector(b), k)
    for f in range(Z.FRAMES + 1):
        k = float(T.sstep(4, 112, f)); p = key((6.5, 17, 19.5), (3.5, 48.5, 24), k); t = key((-.6, -4.5, 12.0), (.2, 9.7, 3.9), k)
        a = .035 * float(T.sstep(26, 60, f)) + .003; t += Vector((a * math.sin(f * 1.7), 0, a * math.cos(f * 2.3)))
        c.location = p; c.rotation_euler = (t - p).to_track_quat("-Z", "Y").to_euler(); c.keyframe_insert("location", frame=f); c.keyframe_insert("rotation_euler", frame=f)

def build(q=1.0):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.fps = Z.FPS; s.frame_start = 0; s.frame_end = Z.FRAMES - 1
    B.world(.30); bpy.data.lights["sole"].energy = 5.6; bpy.data.lights["sole"].color = (1, .84, .64); G = Z.Ground()
    im = bpy.data.images.new("quote", Z.NPX, Z.NPX, float_buffer=True, is_data=True); px = np.ones((Z.NPX, Z.NPX, 4), np.float32); px[..., :3] = G.map[..., None]; im.pixels.foreach_set(px.ravel()); im.pack()
    tree = zip_nodes(im)
    def mod(o): m = o.modifiers.new("apertura", "NODES"); m.node_group = tree
    snow, brass, steel = mat_snow(), B.mat_brass(), B.mat_steel(); sheet(G, q, snow, mod); teeth_and_tape(G, brass, mat_tape(), mod); H = spring(G, q); n = forest(G, H, tree_meshes()); blocks(G, snow); powder(); camera()
    root, pull = slider(steel, brass)
    for f in range(Z.FRAMES + 1):
        y = Z.Y0 + Z.slider(f); x = float(Z.center(NP, y)); e = .8; h = lambda a: float(G.smooth(np.array([float(Z.center(NP, a))]), np.array([a]))[0]); go = min(1, max(0, (f - Z.START) / 8)) * (1 - float(T.sstep(Z.STOP - 6, Z.STOP + 8, f)))
        root.location = (x, y, h(y) + .05); root.rotation_euler = (math.atan2(h(y + e) - h(y - e), 2 * e), 0, -math.atan2(float(Z.center(NP, y + e) - Z.center(NP, y - e)), 2 * e)); pull.rotation_euler = (.10 + .42 * go + .05 * go * math.sin(f * .9), 0, .10 * math.sin(f * .33) * go)
        root.keyframe_insert("location", frame=f); root.keyframe_insert("rotation_euler", frame=f); pull.keyframe_insert("rotation_euler", frame=f)
    r = s.render; r.engine = "CYCLES"; r.use_persistent_data = True; r.use_motion_blur = True; r.motion_blur_shutter = .5; c = s.cycles; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.use_adaptive_sampling = True; c.adaptive_threshold = .04
    c.max_bounces = 6; c.diffuse_bounces = 2; c.glossy_bounces = 3; c.volume_bounces = 3; c.volume_step_rate = 2; c.caustics_reflective = c.caustics_refractive = False; s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - Medium High Contrast"; s.view_settings.exposure = -.3
    return n

if __name__ == "__main__":
    import time
    ap = argparse.ArgumentParser(); ap.add_argument("--quality", type=float, default=1); ap.add_argument("--frames", default=""); ap.add_argument("--width", type=int, default=1280); ap.add_argument("--samples", type=int, default=48); ap.add_argument("--save", default=""); ap.add_argument("--out", default=str(OUT / "still")); a = ap.parse_args()
    t = time.time(); print("ALBERI", build(a.quality), round(time.time() - t, 1), "s", flush=True); s = bpy.context.scene; s.render.resolution_x = a.width; s.render.resolution_y = a.width * 9 // 16; s.cycles.samples = a.samples
    if a.save: Path(a.save).parent.mkdir(parents=True, exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=str(Path(a.save).resolve()), compress=True)
    for f in filter(None, a.frames.split(",")): t = time.time(); s.frame_set(int(f)); s.render.filepath = f"{a.out}_{int(f):04d}.png"; bpy.ops.render.render(write_still=True); print("FRAME", f, round(time.time() - t, 1), "s", flush=True)
