"""Un ago gigante ricuce con filo rosso un crepaccio dell'Aletsch."""
import argparse, importlib.util, math, sys
from pathlib import Path
import bpy, numpy as np
from mathutils import Vector
import agomath as A
T, NP = A.T, A.np_m
HERE = Path(__file__).parent; OUT = HERE / "out"
sys.path.append(str(HERE.parent / "cavatappi"))
_s = importlib.util.spec_from_file_location("scene_base", HERE.parent / "cavatappi/scene.py"); B = importlib.util.module_from_spec(_s); _s.loader.exec_module(B)
B.HERE = HERE; B.SUN_AZ, B.SUN_EL = 212, 27; B.HAZE_START, B.HAZE_LEN = 26.0, 210
N, rgb, mesh = B.N, B.rgb, B.mesh

class V:
    """Operatori sui nodi, per riusare le formule di agomath."""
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
    exp = staticmethod(lambda x: V.op("EXPONENT", x)); clip = staticmethod(lambda x: V.op("ADD", x, 0, True))

def seam_nodes():
    t = bpy.data.node_groups.new("crepaccio", "GeometryNodeTree"); V.t = t; new, link = t.nodes.new, t.links.new
    for io in ("INPUT", "OUTPUT"): t.interface.new_socket("Geometry", in_out=io, socket_type="NodeSocketGeometry")
    gi, go = new("NodeGroupInput"), new("NodeGroupOutput")
    def attr(k): n = new("GeometryNodeInputNamedAttribute"); n.data_type = "FLOAT"; n.inputs[0].default_value = k; return V(n.outputs[0])
    def value(name): n = new("ShaderNodeValue"); n.name = name; return V(n.outputs[0])
    S, P = value("fronte"), value("tiro"); u, x, side, shp, puck, vee = map(attr, ("u", "rx", "side", "shape", "puck", "vee"))
    dy = side * A.width(node_m, shp, x, S, P) * A.fall(node_m, u) * vee; dz = A.lift(node_m, u, shp, puck, P) * vee
    c = new("ShaderNodeCombineXYZ"); link(dy.k, c.inputs[1]); link(dz.k, c.inputs[2])
    sp = new("GeometryNodeSetPosition"); link(gi.outputs[0], sp.inputs["Geometry"]); link(c.outputs[0], sp.inputs["Offset"]); link(sp.outputs[0], go.inputs[0])
    for f in range(A.FRAMES + 1):
        for k, q in (("fronte", A.front(f)), ("tiro", A.pull(f))):
            o = t.nodes[k].outputs[0]; o.default_value = q; o.keyframe_insert("default_value", frame=f)
    return t

# ---------- materiali ----------
def mat_glacier():
    m = bpy.data.materials.new("ghiacciaio"); n = N(m); P = n("ShaderNodeTexCoord").outputs["Object"]; at = lambda k: n("ShaderNodeAttribute", attribute_name=k).outputs[2]
    drift = n.noise(n("ShaderNodeMapping", {"Vector": P, "Scale": (.5, 1.2, 1)}).outputs[0], 1.5, 8, .6); grain = n.noise(P, 15, 6, .62)
    snow = n.mix(n.ramp(drift, .3, .7), rgb(.70, .77, .86), rgb(.88, .90, .93))
    bare = n.mix(n.ramp(n.noise(P, 5, 7, .7), .35, .65), rgb(.42, .56, .68), rgb(.72, .80, .86))
    snow = n.mix(n.math("MULTIPLY", n.math("MULTIPLY", n.ramp(n.noise(P, .33, 6, .6), .50, .64), at("ice")), .7), snow, bare)
    snow = n.mix(at("cr"), snow, rgb(.10, .26, .40))
    dirt = n.math("MULTIPLY", n.ramp(n.math("ADD", at("moraine"), n.math("MULTIPLY", n.math("SUBTRACT", n.noise(P, 3.2, 9, .72), .5), 2.6)), .30, 1.15), .72)
    snow = n.mix(dirt, snow, n.mix(n.ramp(n.noise(P, 22, 5, .7), .35, .65), rgb(.12, .115, .11), rgb(.36, .35, .34)))
    rock = n.mix(n.ramp(n.noise(P, 1.6, 9, .68), .35, .65), rgb(.085, .078, .075), rgb(.25, .22, .20))
    k = n.ramp(n.math("ADD", at("steep"), n.math("MULTIPLY", n.math("SUBTRACT", n.noise(P, 1.4, 9, .72), .5), 1.6)), .40, .60)
    top = n.mix(k, snow, rock)
    # pareti del crepaccio: neve, strati annuali, ghiaccio sempre piu' blu
    d = at("depth"); xyz = n("ShaderNodeSeparateXYZ", {0: P})
    lay = n.noise(n("ShaderNodeCombineXYZ", {0: n.math("MULTIPLY", xyz.outputs[0], .12), 2: n.math("ADD", n.math("MULTIPLY", xyz.outputs[2], 3.4), n.math("MULTIPLY", n.noise(P, .8, 4), .9))}).outputs[0], 1.0, 5, .6)
    ice = n.mix(n.ramp(lay, .38, .62), rgb(.10, .36, .58), rgb(.42, .70, .84)); ice = n.mix(n.ramp(d, .08, .55), ice, rgb(.012, .085, .20)); wall = n.mix(n.ramp(n.math("ADD", d, n.math("MULTIPLY", n.math("SUBTRACT", drift, .5), .08)), .03, .10), snow, ice)
    isw = n.ramp(d, .002, .012); col = n.mix(isw, top, wall); glow = n.math("MULTIPLY", n.math("MULTIPLY", n.ramp(d, .03, .12), n.math("SUBTRACT", 1.0, n.ramp(d, .15, .8))), .17)
    h = n.math("ADD", drift, n.math("ADD", n.math("MULTIPLY", grain, .22), n.math("MULTIPLY", n.math("MULTIPLY", lay, isw), 1.2)))
    b = n("ShaderNodeBump", {"Height": h, "Strength": .6, "Distance": .15}).outputs[0]
    n.out(n("ShaderNodeBsdfPrincipled", {"Base Color": col, "Roughness": n("ShaderNodeMapRange", {"Value": isw, "To Min": .62, "To Max": .22}).outputs[0], "Specular IOR Level": .4, "Normal": b, "Emission Color": rgb(.06, .40, .75), "Emission Strength": glow}).outputs[0]); return m

def mat_thread():
    m = bpy.data.materials.new("filo"); n = N(m); g = n("ShaderNodeAttribute", attribute_name="solco").outputs[2]; P = n("ShaderNodeTexCoord").outputs["Object"]; fz = n.noise(P, 26, 5, .7)
    c = n.mix(g, rgb(.22, .004, .008), rgb(.74, .022, .028)); c = n.mix(n.math("MULTIPLY", n.ramp(fz, .5, .75), .4), c, rgb(.9, .10, .08))
    n.out(n("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": .62, "Sheen Weight": .5, "Normal": n("ShaderNodeBump", {"Height": fz, "Strength": .4, "Distance": .03}).outputs[0]}).outputs[0]); return m

def mat_needle():
    m = bpy.data.materials.new("ago"); n = N(m); P = n("ShaderNodeTexCoord").outputs["Object"]; z = n("ShaderNodeSeparateXYZ", {0: P}).outputs[2]
    sc = n.noise(n("ShaderNodeMapping", {"Vector": P, "Scale": (12, 12, .5)}).outputs[0], 3, 6); gold = n.ramp(z, -2.55, -2.45)     # cruna dorata, come gli aghi da ricamo
    n.out(n("ShaderNodeBsdfPrincipled", {"Base Color": n.mix(gold, rgb(.92, .60, .20), rgb(.72, .73, .76)), "Metallic": 1.0, "Roughness": n("ShaderNodeMapRange", {"Value": sc, "From Min": .3, "From Max": .7, "To Min": .10, "To Max": .26}).outputs[0]}).outputs[0]); return m

# ---------- geometria ----------
def quads(nr, nc, flip=False):
    i = np.arange(nr - 1)[:, None] * nc; j = np.arange(nc - 1)[None]; f = np.stack([i + j, i + j + 1, i + nc + j + 1, i + nc + j], -1).reshape(-1, 4); return f[:, ::-1] if flip else f

def spacing(a, b, n, dense):
    x = np.linspace(a, b, 60000); c = np.cumsum(dense(x)); return np.interp(np.linspace(c[0], c[-1], n), c, x)

NW = 26
def banks(G, q, mat, tree):
    xs = spacing(-190, 190, int(1300 * q), lambda x: 1 / (1 + np.maximum(0, np.abs(x + 1) - 15) * .11)); us = spacing(0, 190, int(620 * q), lambda u: 1 / (1 + np.maximum(0, u - 1.5) * .10)); dep = np.linspace(1, 0, NW)[:-1] ** 1.4
    for side in (-1, 1):
        U = np.r_[np.zeros(NW - 1), us]; K = np.r_[dep, us * 0]; u, x = np.meshgrid(U, xs); sh = A.shape(x); cut = T.sstep(0, .12, sh)
        # il bordo si sbreccia un poco, solo dove c'e' il crepaccio
        rag = .16 * np.clip(T.fbm(x * 1.6, side * 5, 2, 5), -.2, 1) + .30 * T.fbm(x * .8, K[None] * 5 + side * 3, 4, 5) * (K[None] > 0) * np.minimum(K[None] * 8, 1)
        off = cut * np.where(K[None] > 0, np.maximum(rag, -.05), np.maximum(rag, 0) * np.exp(-u * 3)); y = A.center(x) + side * (u + off)
        z, st, ice, cr = G(x, y); z = z - K[None] * A.DEPTH * cut - .10 * cut * np.exp(-u * 5) * (K[None] == 0); one = np.ones(x.size)
        o = mesh(f"lembo{side}", np.stack([x, y, z], -1).reshape(-1, 3), quads(len(xs), len(U), side > 0), mat, (("u", u.ravel()), ("rx", x.ravel()), ("side", one * side), ("shape", sh.ravel()), ("puck", A.pucker(x).ravel()), ("vee", (1 - np.broadcast_to(K, x.shape) ** 1.6).ravel()),
                 ("steep", st.ravel()), ("ice", ice.ravel()), ("cr", cr.ravel()), ("depth", (np.broadcast_to(K, x.shape) * cut).ravel()), ("moraine", A.moraine(x, y).ravel())))
        o.modifiers.new("crepaccio", "NODES").node_group = tree

def needle_object(mat):
    L = A.LEN; z = np.r_[np.linspace(-L / 2, -L / 2 + 2.4, 90), np.linspace(-L / 2 + 2.45, L / 2, 90)]; r = .30 * np.sqrt(np.clip((z + L / 2) / .35, 0, 1) * (2 - np.clip((z + L / 2) / .35, 0, 1))); r *= 1 - np.clip((z - .3) / (L / 2 - .3), 0, 1) ** 1.7 * .985; r = np.maximum(r, .004)
    e = np.exp(-(((z + L / 2 - 1.0) / .75) ** 4)); a = np.linspace(0, 2 * np.pi, 56, endpoint=False); v = np.stack([(r * (1 + .38 * e))[:, None] * np.cos(a), (r * (1 - .18 * e))[:, None] * np.sin(a), np.repeat(z[:, None], 56, 1)], -1)
    f = T.grid_faces(len(z), 56)[:, ::-1]; o = mesh("ago", v.reshape(-1, 3), f, mat); me = o.data
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.holes_fill(bm, edges=[x for x in bm.edges if x.is_boundary], sides=0); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    h = [(.17 * math.cos(t), -L / 2 + 1.0 + (.48 if math.sin(t) > 0 else -.48) + .17 * math.sin(t)) for t in np.linspace(0, 2 * np.pi, 40, endpoint=False)]; n = len(h)
    hv = [(x, s, zz) for s in (-1, 1) for x, zz in h]; cut = bpy.data.meshes.new("c"); cut.from_pydata(hv, [], [list(range(n)), list(range(2 * n - 1, n - 1, -1))] + [[(i + 1) % n, i, n + i, n + (i + 1) % n] for i in range(n)])
    bm = bmesh.new(); bm.from_mesh(cut); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(cut); bm.free(); c = bpy.data.objects.new("c", cut); bpy.context.collection.objects.link(c)
    b = o.modifiers.new("cruna", "BOOLEAN"); b.object = c; b.operation = "DIFFERENCE"; b.solver = "EXACT"; bv = o.modifiers.new("smusso", "BEVEL"); bv.width = .035; bv.segments = 3; bv.limit_method = "ANGLE"; bv.angle_limit = math.radians(50)
    dg = bpy.context.evaluated_depsgraph_get(); new = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = new; bpy.data.objects.remove(c)
    new.shade_smooth(); new.set_sharp_from_angle(angle=math.radians(40)); print("AGO", len(new.vertices), "vertici", flush=True); return o

R_THREAD, NS = .19, 20
def rope(name, path, n, mat, end_from_last=True):
    """Filo ritorto: una chiave di forma per fotogramma, letta in modo assoluto."""
    frames = [path(f) for f in range(A.FRAMES + 1)]; ok = [f for f, p in enumerate(frames) if p is not None]; f0, f1 = ok[0], ok[-1]; a = np.linspace(0, 2 * np.pi, NS, endpoint=False); K = []; ref = None
    for f in range(f0, f1 + 1):
        p = frames[f]; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; q = np.linspace(0, s[-1], n); p = np.stack([np.interp(q, s, p[:, i]) for i in range(3)], 1); ph = (q[-1] - q if end_from_last else q) * 3.4
        g = np.abs(np.cos(1.5 * (a[None] - ph[:, None]))); v, F = B.tube(p, np.ones(n), NS); v = v.reshape(n, NS, 3); v = p[:, None] + (v - p[:, None]) * (R_THREAD * (.80 + .28 * g))[..., None]; K.append((v.reshape(-1, 3), g))
    o = mesh(name, K[0][0], F, mat, (("solco", K[len(K) // 2][1].ravel()),)); o.shape_key_add(name="b")
    for v, _ in K[1:]: k = o.shape_key_add(name="k", from_mix=False); k.points.foreach_set("co", v.astype(np.float32).ravel())
    sk = o.data.shape_keys; sk.use_relative = False; fr = [k.frame for k in sk.key_blocks]
    for k in sk.key_blocks: k.interpolation = "KEY_LINEAR"
    for i, x in enumerate(fr): sk.eval_time = x; sk.keyframe_insert("eval_time", frame=f0 + i)
    B.linear(sk); visible(o, lambda f: f0 <= f <= f1); return o

def visible(o, fn):
    prev = None
    for f in range(A.FRAMES + 1):
        h = not fn(f)
        if h != prev: o.hide_render = o.hide_viewport = h; o.keyframe_insert("hide_render", frame=f); o.keyframe_insert("hide_viewport", frame=f); prev = h

def sewing(S):
    red = mat_thread(); mn = mat_needle(); ago = needle_object(mn); ago.rotation_mode = "QUATERNION"; prev = None
    for f in range(A.FRAMES + 1):
        c, d, _ = S.needle(f); q = Vector(d).to_track_quat("Z", "Y")
        if prev and prev.dot(q) < 0: q.negate()
        prev = q; ago.location = c; ago.rotation_quaternion = q; ago.keyframe_insert("location", frame=f); ago.keyframe_insert("rotation_quaternion", frame=f)
    B.linear(ago); visible(ago, lambda f: S.needle(f)[2])
    rope("filo_nodo", lambda f: S.trail(f, 90), 150, red)
    for k in range(1, A.STITCHES + 2): rope(f"punto{k}", lambda f, k=k: S.over(k, f, 70), 130, red)
    for k in range(1, A.STITCHES + 1): rope(f"sotto{k}", lambda f, k=k: S.under(k, f, 50), 80, red)
    # cappio nella cruna e nodo di partenza
    a = np.linspace(0, 2 * np.pi, 60); loop = np.stack([.05 * np.sin(a), .30 * np.cos(a), -A.LEN / 2 + .72 + .26 * np.sin(a)], -1); lo = mesh("cappio", *B.tube(loop, np.full(60, R_THREAD * .95), 16), red); lo.parent = ago; visible(lo, lambda f: S.needle(f)[2])
    a = np.linspace(0, 2 * np.pi, 240); kn = np.stack([(np.sin(a) + 2 * np.sin(2 * a)), (np.cos(a) - 2 * np.cos(2 * a)), -np.sin(3 * a)], -1) * (.15, .15, .18); nodo = mesh("nodo", *B.tube(kn, np.full(240, .175), 16), red)
    for f in range(A.FRAMES + 1): p = S.trail(f, 90)[0]; nodo.location = p; nodo.keyframe_insert("location", frame=f)
    B.linear(nodo); return ago

def chunks(G, S, mat):
    """Blocchi di neve e ghiaccio lanciati dai fori e dai lembi che si chiudono."""
    g = np.random.default_rng(4); ks = []
    for k in range(6):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1); o = bpy.context.object; me = o.data; v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
        for _ in range(8): d = g.normal(size=3); d /= np.linalg.norm(d); v -= np.clip(v @ d - g.uniform(.45, .8), 0, None)[:, None] * d
        me.vertices.foreach_set("co", v.ravel()); me.shade_flat(); me.materials.append(mat); ks.append(me); bpy.data.objects.remove(o)
    P, Ve, F0, sz = [], [], [], []
    for f0, i, kind in A.events():
        h = S.hole(i, f0)
        for _ in range(70 if f0 == A.PIERCE0 else 34): a = g.uniform(0, 6.283); sp = g.gamma(2.5, .9); P.append(h + (.4 * math.cos(a), .4 * math.sin(a), .05)); Ve.append((sp * math.cos(a), sp * math.sin(a), g.uniform(1.5, 5.5))); F0.append(f0 + int(g.integers(0, 3))); sz.append(.03 + .20 * g.random() ** 3)
    for _ in range(170): f0 = int(g.integers(A.PULL[0] + 1, A.PULL[1])); x = g.uniform(A.X0 + 3, A.X1 - 2.5); sd = g.choice([-1, 1]); w = float(A.width(NP, A.shape(x), x, A.front(f0), A.pull(f0))); y = float(A.center(x)) + sd * (w + .15); P.append(np.array([x, y, float(G.smooth(np.array([x]), np.array([y]))[0]) + .1])); Ve.append((g.normal(0, .7), sd * g.uniform(.3, 2.2), g.uniform(1.2, 4.2))); F0.append(f0); sz.append(.03 + .24 * g.random() ** 3)
    P, Ve, F0, sz = np.array(P), np.array(Ve, float), np.array(F0), np.array(sz); path = np.repeat(P[None], A.FRAMES + 1, 0); dt = 1 / 24
    for f in range(1, A.FRAMES + 1):
        on = f > F0; Ve[on, 2] -= 7 * dt; P[on] += Ve[on] * dt; z0 = S.ground(P, f); hit = on & (P[:, 2] < z0 + sz * .5); P[hit, 2] = z0[hit] + sz[hit] * .5; Ve[hit, 2] = np.abs(Ve[hit, 2]) * .28; Ve[hit, :2] *= .75; path[f] = P
    col = bpy.data.collections.new("blocchi"); bpy.context.scene.collection.children.link(col)
    for i in range(len(P)):
        o = bpy.data.objects.new("b", ks[i % 6]); col.objects.link(o); sp = g.normal(size=3) * 4; f0 = int(F0[i])
        for f in range(f0, A.FRAMES + 2, 2): f_ = min(f, A.FRAMES); o.location = path[f_, i]; o.rotation_euler = sp * (min(f_ - f0, 40)) * dt; o.keyframe_insert("location", frame=f_); o.keyframe_insert("rotation_euler", frame=f_)
        for f, k in ((f0 - 1, 0), (f0, sz[i])): o.scale = (k,) * 3; o.keyframe_insert("scale", frame=f)

def powder():
    d = HERE / "data/neve"
    if not (d / "neve_0000.vdb").exists(): return print("neve assente: esegui neve.py")
    v = bpy.data.volumes.new("neve"); v.filepath = str(d / "neve_0000.vdb"); v.is_sequence = True; v.frame_start = 0; v.frame_offset = -1; v.frame_duration = A.FRAMES
    o = bpy.data.objects.new("neve", v); bpy.context.scene.collection.objects.link(o); m = bpy.data.materials.new("polverosa"); n = N(m); P = n("ShaderNodeTexCoord").outputs["Object"]
    a = n("ShaderNodeAttribute", attribute_name="density").outputs[2]; k = n.math("MULTIPLY", n.math("POWER", a, .85), n.math("MULTIPLY", n.ramp(n.noise(P, 1.7, 7, .64), .36, .58), 20.0))
    n("ShaderNodeOutputMaterial", {"Volume": n("ShaderNodeVolumePrincipled", {"Color": rgb(.97, .975, .985), "Density": k, "Density Attribute": "", "Emission Color": rgb(.75, .85, 1.0), "Emission Strength": n.math("MULTIPLY", k, .09)}).outputs[0]}); v.materials.append(m)

# ---------- telecamere: nome, fotogrammi, azimut (0 = est, 90 = nord), distanza, quota, bersaglio iniziale e finale, focale ----------
RIPRESE = (
    ("larga_arrivo", (0, 48), (-54, -38), (50, 22), (13, 7.5), (-1, 0, 2.5), (-5, 0, 2.2), 28),
    ("giro_basso", (49, 94), (-30, 32), (20, 19), (4.6, 7.0), (-2, 0, 1.6), (1, 0, 1.6), 26),
    ("giro_strappo", (95, 143), (40, 112), (18, 18), (8, 7), (3, 0, 2.6), (1.5, 0, 4.2), 25),
)
UNICO = ("giro_unico", (0, 143), (-55, 118), (34, 26), (14, 11), (-3, 0, 2), (1, 0, 2.6), 28)

def posa(r, f):
    _, (a, b), az, d, z, t0, t1, _l = r; u = (f - a) / (b - a); e = u * u * (3 - 2 * u) if 0 <= u <= 1 else float(u > 1); m = lambda p, k: p[0] + (p[1] - p[0]) * k
    t = math.radians(m(az, u)); q = m(d, e); tg = Vector(t0).lerp(Vector(t1), e); sh = Vector()
    for f0, _i, k in A.events():
        if f >= f0: j = (.07 if f0 == A.PIERCE0 else .025) * math.exp(-(f - f0) / 4); sh += Vector((j * math.sin(f * 1.9), 0, j * math.cos(f * 2.5)))
    return Vector((q * math.cos(t) - 1, q * math.sin(t), m(z, e))), tg + sh

def cameras():
    s = bpy.context.scene
    for r in RIPRESE + (UNICO,):
        o = bpy.data.objects.new(r[0], bpy.data.cameras.new(r[0])); s.collection.objects.link(o); o.data.lens = r[7]; o.data.clip_end = 1000; prec = None
        for f in range(r[1][0] - 1, r[1][1] + 2):
            p, t = posa(r, f); q = (t - p).to_track_quat("-Z", "Y"); e = q.to_euler("XYZ", prec) if prec else q.to_euler(); o.location = p; o.rotation_euler = prec = e; o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)
        if r is not UNICO: s.timeline_markers.new(r[0], frame=r[1][0]).camera = o
    s.camera = bpy.data.objects[RIPRESE[0][0]]

def build(q=1.0):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.fps = A.FPS; s.frame_start = 0; s.frame_end = A.FRAMES - 1
    B.world(.33); bpy.data.lights["sole"].energy = 5.2; bpy.data.lights["sole"].color = (1, .87, .70); G = A.Ground(); S = A.Seam(G)
    ice = mat_glacier(); banks(G, q, ice, seam_nodes()); sewing(S); chunks(G, S, B_plain()); powder(); cameras()
    r = s.render; r.engine = "CYCLES"; r.use_persistent_data = True; r.use_motion_blur = True; r.motion_blur_shutter = .4; c = s.cycles; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.use_adaptive_sampling = True; c.adaptive_threshold = .04
    c.max_bounces = 6; c.diffuse_bounces = 3; c.glossy_bounces = 3; c.volume_bounces = 2; c.volume_step_rate = 2; c.caustics_reflective = c.caustics_refractive = False; s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - High Contrast"; s.view_settings.exposure = -.3

def B_plain():
    m = bpy.data.materials.new("blocchi"); n = N(m); P = n("ShaderNodeTexCoord").outputs["Object"]; r = n("ShaderNodeObjectInfo").outputs["Random"]
    n.out(n("ShaderNodeBsdfPrincipled", {"Base Color": n.mix(n.ramp(r, .55, .8), rgb(.84, .88, .93), rgb(.35, .62, .80)), "Roughness": .5, "Normal": n("ShaderNodeBump", {"Height": n.noise(P, 3, 6), "Strength": .4, "Distance": .1}).outputs[0]}).outputs[0]); return m

if __name__ == "__main__":
    import time
    ap = argparse.ArgumentParser(); ap.add_argument("--quality", type=float, default=1); ap.add_argument("--frames", default=""); ap.add_argument("--width", type=int, default=1280); ap.add_argument("--samples", type=int, default=48); ap.add_argument("--save", default=""); ap.add_argument("--out", default=str(OUT / "still")); ap.add_argument("--cam", default=""); a = ap.parse_args()
    t = time.time(); build(a.quality); print("SCENA", round(time.time() - t, 1), "s", flush=True); s = bpy.context.scene; s.render.resolution_x = a.width; s.render.resolution_y = a.width * 9 // 16; s.cycles.samples = a.samples
    if a.save: Path(a.save).parent.mkdir(parents=True, exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=str(Path(a.save).resolve()), compress=True)
    for f in filter(None, a.frames.split(",")): t = time.time(); s.frame_set(int(f)); s.render.filepath = f"{a.out}_{int(f):04d}.png"; bpy.ops.render.render(write_still=True); print("FRAME", f, round(time.time() - t, 1), "s", flush=True)
