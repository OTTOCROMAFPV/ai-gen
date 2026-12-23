"""Un ferro da stiro gigante spiana il mare mosso davanti a Capri."""
import argparse, importlib.util, math, sys
from pathlib import Path
import bpy, numpy as np
from mathutils import Vector
import mare as A
T = A.T; HERE = Path(__file__).parent
for d in ("cavatappi", "zip"): sys.path.append(str(HERE.parent / d))
_s = importlib.util.spec_from_file_location("zip_scene", HERE.parent / "zip/scene.py"); Z = importlib.util.module_from_spec(_s); _s.loader.exec_module(Z)
B = Z.B; B.HERE = HERE; B.SUN_AZ, B.SUN_EL = 158, 30; B.HAZE_START, B.HAZE_LEN = 45.0, 330
N, rgb, mesh = B.N, B.rgb, B.mesh

def mat(name, col, rough=.3, metal=0.0, coat=0.0, bump=.03, scale=3, **kw):
    m = bpy.data.materials.new(name); n = N(m); P = n("ShaderNodeTexCoord").outputs["Object"]; x = n.noise(P, scale, 8, .65)
    n.out(n("ShaderNodeBsdfPrincipled", {"Base Color": rgb(*col), "Metallic": metal, "Roughness": n("ShaderNodeMapRange", {"Value": x, "From Min": .3, "From Max": .7, "To Min": rough * .7, "To Max": rough * 1.4}).outputs[0], "Coat Weight": coat, "Coat Roughness": .05, "Normal": n("ShaderNodeBump", {"Height": x, "Strength": bump, "Distance": .05}).outputs[0], **kw}).outputs[0]); return m

# ---------- mare ----------
def mat_water():
    m = bpy.data.materials.new("mare"); n = N(m); P = n("ShaderNodeNewGeometry").outputs["Position"]; at = lambda k: n("ShaderNodeAttribute", attribute_name=k); flat = at("piatto").outputs[2]; z = n("ShaderNodeSeparateXYZ", {0: P}).outputs[2]
    rough_ = n.math("SUBTRACT", 1.0, flat); far = n.math("SUBTRACT", 1.0, n.ramp(n("ShaderNodeCameraData").outputs["View Distance"], 25, 140)); rip = n.math("ADD", n.noise(P, 1.3, 9, .66), n.math("MULTIPLY", n.noise(P, 6.0, 6, .6), .25)); small = n.noise(n("ShaderNodeMapping", {"Vector": P, "Scale": (.5, 1.4, 1)}).outputs[0], .8, 4)
    h = n.math("ADD", n.math("MULTIPLY", n.math("MULTIPLY", rip, rough_), 1.0), n.math("MULTIPLY", n.math("MULTIPLY", small, flat), .035)); c = n.mix(n.ramp(z, -.5, 1.0), rgb(.004, .030, .052), rgb(.018, .160, .180)); c = n.mix(flat, c, rgb(.004, .042, .060))
    tex = n.noise(P, 2.2, 10, .74); lace = n("ShaderNodeTexVoronoi", {"Vector": n("ShaderNodeVectorMath", {0: P, 1: n("ShaderNodeVectorMath", {0: n("ShaderNodeTexNoise", {"Vector": P, "Scale": 1.6}).outputs[1], "Scale": .7}, operation="SCALE").outputs[0]}, operation="ADD").outputs[0], "Scale": 2.6}, feature="DISTANCE_TO_EDGE").outputs["Distance"]; web = n.math("SUBTRACT", 1.0, n.ramp(lace, .02, .16))
    f1 = n.math("MULTIPLY", at("schiuma").outputs[2], rough_); foam = n.ramp(n.math("ADD", n.math("MULTIPLY", f1, 1.1), n.math("MULTIPLY", n.math("SUBTRACT", tex, .5), .9)), .42, .72); f2 = at("bordo").outputs[2]; edge = n.ramp(n.math("ADD", f2, n.math("ADD", n.math("MULTIPLY", n.math("SUBTRACT", tex, .5), 1.1), n.math("MULTIPLY", web, .18))), .50, .80); foam = n.math("MAXIMUM", foam, edge)
    c = n.mix(foam, c, rgb(.84, .88, .90)); ro = n("ShaderNodeMapRange", {"Value": foam, "To Min": .045, "To Max": .75}).outputs[0]
    n.out(n("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": ro, "IOR": 1.33, "Specular IOR Level": .6, "Normal": n("ShaderNodeBump", {"Height": n.math("MULTIPLY", h, n.math("ADD", .25, n.math("MULTIPLY", far, .75))), "Strength": .6, "Distance": .16}).outputs[0]}).outputs[0]); return m

def flatten(o):
    """Geometry Nodes: dove e' passata la piastra l'onda torna in piano; davanti si gonfia, sul bordo fa schiuma."""
    g = bpy.data.node_groups.new("stiratura", "GeometryNodeTree"); g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); new, L = g.nodes.new, g.links.new
    def node(kind, _in=None, **kw):
        n = new(kind)
        for k, v in kw.items(): setattr(n, k, v)
        for k, v in (_in or {}).items():
            if isinstance(v, bpy.types.NodeSocket): L(v, n.inputs[k])
            else: n.inputs[k].default_value = v
        return n
    M = lambda op, a, b=0.0: node("ShaderNodeMath", {0: a, 1: b}, operation=op).outputs[0]; at = lambda k: node("GeometryNodeInputNamedAttribute", {"Name": k}, data_type="FLOAT").outputs[0]; ramp = lambda x, a, b: node("ShaderNodeMapRange", {"Value": x, "From Min": a, "From Max": b}, interpolation_type="SMOOTHSTEP").outputs[0]; gauss = lambda x, s: M("EXPONENT", M("MULTIPLY", M("POWER", M("ABSOLUTE", M("DIVIDE", x, s)), 2.0), -1.0))
    I, O = new("NodeGroupInput"), new("NodeGroupOutput"); F = node("GeometryNodeInputSceneTime").outputs["Frame"]; age = M("SUBTRACT", F, at("arrivo")); dep = at("dentro"); on = ramp(age, -7.0, 0.0); flat = M("MULTIPLY", on, ramp(dep, -.55, .55)); p = node("ShaderNodeSeparateXYZ", {0: node("GeometryNodeInputPosition").outputs[0]}); q = M("SUBTRACT", 1.0, flat)
    mixv = lambda a, b: M("ADD", M("MULTIPLY", a, q), M("MULTIPLY", b, flat)); bow = M("MULTIPLY", M("MULTIPLY", gauss(M("ADD", age, 9.0), 4.0), ramp(dep, -1.2, .8)), .75); lip = M("MULTIPLY", M("MULTIPLY", gauss(M("ADD", dep, .75), .45), on), M("ADD", .05, M("MULTIPLY", M("EXPONENT", M("MULTIPLY", M("MAXIMUM", age, 0.0), -.05)), .14)))
    z = M("ADD", M("ADD", M("MULTIPLY", p.outputs[2], q), bow), lip); sp = node("GeometryNodeSetPosition", {"Geometry": I.outputs[0], "Position": node("ShaderNodeCombineXYZ", {0: mixv(p.outputs[0], at("ox")), 1: mixv(p.outputs[1], at("oy")), 2: z}).outputs[0]}).outputs[0]
    s1 = node("GeometryNodeStoreNamedAttribute", {"Geometry": sp, "Name": "piatto", "Value": flat}, data_type="FLOAT", domain="POINT").outputs[0]; fresh = M("ADD", .30, M("MULTIPLY", M("EXPONENT", M("MULTIPLY", M("MAXIMUM", age, 0.0), -.035)), .62)); edge = M("MAXIMUM", M("MULTIPLY", M("MULTIPLY", gauss(M("ADD", dep, .45), .62), on), fresh), M("MULTIPLY", bow, .95))
    s2 = node("GeometryNodeStoreNamedAttribute", {"Geometry": s1, "Name": "bordo", "Value": edge}, data_type="FLOAT", domain="POINT").outputs[0]; L(node("GeometryNodeSetShadeSmooth", {0: s2}).outputs[0], O.inputs[0]); o.modifiers.new("stiratura", "NODES").node_group = g

def sea(q):
    xs = Z.spacing(-1500, 1500, int(1500 * q), lambda x: 1 / (1 + np.maximum(0, np.abs(x) - 34) * .10)); ys = Z.spacing(-900, 1800, int(1150 * q), lambda y: 1 / (1 + np.maximum(0, np.abs(y + 4) - 22) * .10)); x, y = np.meshgrid(xs, ys); near = (np.abs(x) < 55) & (np.abs(y) < 32); t = np.full(x.shape, 999.); d = np.full(x.shape, -9.); t[near], d[near] = A.arrival(x[near], y[near])
    print("MARE passo vicino", round(float(np.diff(xs).min()), 3), round(float(np.diff(ys).min()), 3)); o = mesh("mare", np.stack([x, y, x * 0], -1).reshape(-1, 3), Z.quads(len(ys), len(xs)), mat_water(), (("arrivo", t.ravel()), ("dentro", d.ravel()), ("ox", x.ravel()), ("oy", y.ravel())))
    m = o.modifiers.new("onde", "OCEAN"); m.geometry_mode = "DISPLACE"; m.resolution = m.viewport_resolution = 16; m.spatial_size = 46; m.size = 1; m.wave_scale = 1.15; m.choppiness = 1.15; m.wind_velocity = 8.2; m.wave_alignment = .35; m.wave_direction = math.radians(200); m.wave_scale_min = .02; m.random_seed = 3; m.use_foam = True; m.foam_layer_name = "schiuma"; m.foam_coverage = .42
    for f, v in ((0, 2.0), (A.FRAMES, 2.0 + A.FRAMES / 24 * 1.5)): m.time = v; m.keyframe_insert("time", frame=f)
    B.linear(o); flatten(o); return o

# ---------- Capri ----------
def mat_island():
    m = bpy.data.materials.new("capri"); n = N(m); P = n("ShaderNodeTexCoord").outputs["Object"]; st = n("ShaderNodeAttribute", attribute_name="ripido").outputs[2]; z = n("ShaderNodeSeparateXYZ", {0: P}).outputs[2]; a, b = n.noise(P, .5, 9, .66), n.noise(P, 4.0, 9, .7)
    rock = n.mix(n.ramp(n.noise(n("ShaderNodeMapping", {"Vector": P, "Scale": (1.4, 1.4, .3)}).outputs[0], 1.6, 9, .68), .32, .68), rgb(.50, .46, .40), rgb(.23, .20, .17)); green = n.mix(n.ramp(b, .35, .65), rgb(.030, .055, .016), rgb(.115, .135, .045)); k = n.ramp(n.math("ADD", st, n.math("MULTIPLY", n.math("SUBTRACT", a, .5), 1.1)), .25, .55); c = n.mix(k, green, rock); c = n.mix(n.math("SUBTRACT", 1.0, n.ramp(z, .06, .22)), c, rgb(.11, .10, .09))
    n.out(n("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": .9, "Specular IOR Level": .2, "Normal": n("ShaderNodeBump", {"Height": n.math("ADD", b, n.math("MULTIPLY", n.noise(P, 14, 6), .4)), "Strength": .8, "Distance": .14}).outputs[0]}).outputs[0]); return m

def island(q):
    G = A.Island(); mt = mat_island(); x, y = np.meshgrid(np.linspace(-38, 32, int(900 * q)), np.linspace(A.SOUTH - 16, A.SOUTH + 20, int(520 * q))); z, st = G(x, y); z = np.where(z < .02, -3.0, z); mesh("capri", np.stack([x, y, z], -1).reshape(-1, 3), Z.quads(*x.shape), mt, (("ripido", st.ravel()),))
    for k, (px, py, r, h) in enumerate(((14.5, -8.5, .95, 2.6), (16.4, -10.4, .85, 2.0), (18.2, -12.4, .80, 2.4))):       # i Faraglioni, assenti nel rilievo pubblico
        u, th = np.meshgrid(np.linspace(0, 1, 90), np.linspace(0, 2 * np.pi, 140, endpoint=False), indexing="ij"); rr = r * (1.05 - .55 * u ** 1.6) * np.sqrt(np.clip(1 - u ** 7, 0, 1)); X, Y, H = rr * np.cos(th), rr * .72 * np.sin(th), -.3 + (h + .3) * u; w = 1 + .55 * T.fbm(X * 1.4 + k * 7, Y * 1.4, H * .8, 5) + .22 * T.fbm(X * 5, Y * 5, H * 2.5, 4); mesh("faraglione", np.stack([X * w + px, Y * w + A.SOUTH + py, H + .25 * T.fbm(X * 2, Y * 2, k, 3) * u], -1).reshape(-1, 3), T.grid_faces(90, 140, True), mt, (("ripido", np.ones(u.size)),))
    g = np.random.default_rng(5); X, Y = g.normal(3.5, 5.0, 2600), g.normal(A.SOUTH + 4, 3.4, 2600); X[1700:] = g.normal(-17, 4.5, 900); Y[1700:] = g.normal(A.SOUTH + 6, 3, 900); hz, hs = G(X, Y); ok = (hz > .15) & (hs < .35); W = [(a - s, a + s, b - s * .8, b + s * .8, c - .3, c + s * 1.3) for a, b, c, s in zip(X[ok], Y[ok], hz[ok], g.uniform(.05, .12, ok.sum()))]
    w = np.array(W); lo, hi = w[:, [0, 2, 4]], w[:, [1, 3, 5]]; U = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]], float); mesh("case", (lo[:, None] + U[None] * (hi - lo)[:, None]).reshape(-1, 3), (np.array([[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7], [4, 5, 6, 7]])[None] + 8 * np.arange(len(w))[:, None, None]).reshape(-1, 4), Z.mat_plain("case", (.78, .74, .67), (.90, .87, .82)), smooth=False); return len(W)

def boats():
    hull, sail = Z.mat_plain("scafo", (.75, .75, .75), (.9, .9, .9)), [Z.mat_plain(f"vela{i}", c, c, rough=.6, bump=0) for i, c in enumerate(((.92, .92, .90), (.80, .10, .05)))]
    hv, hF = np.array([[-.12, -.35, 0], [.12, -.35, 0], [.12, .1, 0], [0, .5, 0], [-.12, .1, 0], [-.15, -.37, .12], [.15, -.37, .12], [.15, .1, .12], [0, .55, .14], [-.15, .1, .12]]), np.array([[0, 1, 6, 5], [1, 2, 7, 6], [2, 3, 8, 7], [3, 4, 9, 8], [4, 0, 5, 9], [5, 6, 7, 9]]); sv, sF = np.array([[0, .12, .2], [.10, -.32, .22], [0, .10, 1.25], [0, .16, .2], [.06, .48, .2], [0, .14, 1.05]]), np.array([[0, 1, 2], [3, 4, 5]])
    for i, (x0, x1, y, s) in enumerate(((-34, -21, 1.6, 1.25), (-37, -26, -.9, 1.0), (-30, -14.5, .2, 1.1))):          # navigano sulla scia gia' stirata
        for v, F, m in ((hv, hF, hull), (sv, sF, sail[i % 2])):
            o = mesh("barca", v, F, m, smooth=False); o.scale = (s,) * 3; o.rotation_euler = (0, 0, -math.pi / 2)
            for f, x in ((0, x0), (A.FRAMES, x1)): o.location = (x, y, -.01); o.keyframe_insert("location", frame=f)
            B.linear(o)

# ---------- ferro ----------
def loft(name, lev, m, cap=True):
    """Pelle del ferro: contorno della piastra scalato quota per quota (z, scala x, spostamento, scala y)."""
    from scipy.interpolate import PchipInterpolator
    l = np.array(lev, float); u = np.linspace(l[0, 0], l[-1, 0], 90); f = PchipInterpolator(l[:, 0], l[:, 1:])(u); O = A.outline(n=240); v = np.stack([np.c_[O[:, 0] * a + b, O[:, 1] * c, np.full(len(O), z)] for z, (a, b, c) in zip(u, f)])
    if cap: e = v[-1]; m0 = e.mean(0); v = np.concatenate([v, np.stack([m0 + (e - m0) * k for k in (.9, .5, .01)])])
    return mesh(name, v.reshape(-1, 3), T.grid_faces(len(v), v.shape[1], True), m)

def sweep(name, path, a, b, m, ns=40):
    """Tubo a sezione ellittica nel piano xz: a in larghezza (y), b in altezza."""
    p = np.asarray(path, float); t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; y = np.array([0, 1., 0]); w = np.cross(t, y); s = np.linspace(0, 2 * np.pi, ns, endpoint=False); a, b = (np.broadcast_to(k, len(p))[:, None, None] for k in (a, b)); v = p[:, None] + y * np.cos(s)[None, :, None] * a + w[:, None] * np.sin(s)[None, :, None] * b; v = np.concatenate([p[:1, None] + (v[:1] - p[:1, None]) * .01, v, p[-1:, None] + (v[-1:] - p[-1:, None]) * .01]); return mesh(name, v.reshape(-1, 3), T.grid_faces(len(v), ns, False), m)

def iron():
    steel, white, teal, black, red = mat("piastra", (.78, .79, .81), .10, 1.0, scale=5), mat("bianco", (.86, .85, .82), .22, 0, .8), mat("petrolio", (.010, .16, .21), .20, 0, 1.0), mat("gomma", (.022, .023, .026), .5), mat("rosso", (.65, .03, .02), .25, 0, .6)
    root = bpy.data.objects.new("ferro", None); bpy.context.collection.objects.link(root); P = []; add = lambda o: (P.append(o), o)[1]
    add(loft("piastra", ((0, .965, 0, .955), (.05, .995, 0, .993), (.10, 1, 0, 1), (.30, 1, 0, 1), (.36, .985, 0, .98)), steel)); add(loft("guscio_basso", ((.36, .955, -.02, .945), (.42, .972, -.02, .965), (1.0, .962, -.04, .965), (1.25, .945, -.08, .945)), teal)); add(loft("filetto", ((1.22, .952, -.08, .955), (1.27, .960, -.08, .965), (1.36, .955, -.10, .962), (1.42, .940, -.12, .945)), steel))
    add(loft("guscio_alto", ((1.40, .930, -.13, .935), (1.9, .875, -.32, .885), (2.5, .780, -.62, .760), (3.0, .665, -.95, .600), (3.35, .54, -1.22, .43), (3.52, .42, -1.42, .28)), white))
    a = np.linspace(0, 1, 160); ctrl = np.array([[2.5, 0, 2.2], [3.5, 0, 5.2], [1.6, 0, 6.35], [-1.6, 0, 6.35], [-5.0, 0, 6.3], [-6.0, 0, 5.2], [-4.9, 0, 2.2]]); from scipy.interpolate import CubicSpline; c = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ctrl, axis=0), axis=1) ** .5)]; cs = CubicSpline(c / c[-1], ctrl); add(sweep("manico", cs(a), .62 + .14 * np.abs(2 * a - 1) ** 3, .50 + .12 * np.abs(2 * a - 1) ** 3, white)); b = np.linspace(.36, .72, 120); add(sweep("impugnatura", cs(b), .70 + .018 * np.cos(np.linspace(0, 2 * np.pi * 26, 120)), .58 + .018 * np.cos(np.linspace(0, 2 * np.pi * 26, 120)), black))
    def cyl(name, base, axis, r, h, m, n=60): ax = np.array(axis, float); ax /= np.linalg.norm(ax); return add(mesh(name, *B.tube(np.array(base) + ax * (np.array([0, .001, .06, .94, 1, 1.001]) * h)[:, None], np.array([.001, .94, 1, 1, .94, .001]) * r, n), m, smooth=False))
    cyl("rotella", (-1.6, 0, 3.45), (0, 0, 1), 1.05, .30, teal); cyl("rotella2", (-1.6, 0, 3.74), (0, 0, 1), .72, .28, white); add(sweep("tacca", [(-1.6, 0, 4.03), (-1.0, 0, 4.03)], .06, .03, red, 12)); cyl("tasto1", cs(.29) + [0, .0, .30], (.35, 0, 1), .30, .38, red); cyl("tasto2", cs(.335) + [0, 0, .30], (.1, 0, 1), .26, .34, teal); cyl("ugello", (3.0, 0, 2.55), (1, 0, .25), .24, .55, steel); cyl("spia", (-3.9, 0, 3.20), (-.25, 0, 1), .20, .2, red); cyl("passacavo", (-5.9, 0, 5.0), (-1, 0, .5), .42, 1.3, black)
    t = np.linspace(0, 1, 500)[:, None]; k = [np.array(q, float) for q in ((-6.9, 0, 5.5), (-13, 0, 9), (-17, 5, 20), (-34, 26, 58))]; path = (1 - t) ** 3 * k[0] + 3 * (1 - t) ** 2 * t * k[1] + 3 * (1 - t) * t * t * k[2] + t ** 3 * k[3]; cm = bpy.data.materials.new("cavo_tessuto"); n = N(cm); at = n("ShaderNodeAttribute", attribute_name="treccia").outputs[2]; n.out(n("ShaderNodeBsdfPrincipled", {"Base Color": n.mix(n.math("GREATER_THAN", at, 0.0), rgb(.75, .73, .68), rgb(.012, .13, .17)), "Roughness": .8}).outputs[0]); v, F = B.tube(path, np.full(500, .22), 24); th = np.tile(np.linspace(0, 2 * np.pi, 24, endpoint=False), 500); s = np.repeat(np.arange(500) * .55, 24); add(mesh("cavo", v, F, cm, (("treccia", np.sin(2 * th + s) * np.sin(2 * th - s)),)))
    for o in P: o.parent = root
    root.rotation_mode = "XYZ"
    for f in range(-1, A.FRAMES + 1): p = A.pos(f); root.location = (p[0], p[1], A.QUOTA + .035 * math.sin(f * .5) + A.LEN / 2 * abs(A.pitch(f)) * .9); root.rotation_euler = (.006 * math.sin(f * .37), A.pitch(f) + .004 * math.sin(f * .6), A.yaw(f)); root.keyframe_insert("location", frame=f); root.keyframe_insert("rotation_euler", frame=f)
    B.linear(root)

def steam():
    d = HERE / "data/vapore"
    if not (d / f"vapore_{A.FRAMES - 1:04d}.vdb").exists(): return print("vapore assente: esegui vapore.py")
    v = bpy.data.volumes.new("vapore"); v.filepath = str(d / "vapore_0000.vdb"); v.is_sequence = True; v.frame_start = 0; v.frame_offset = -1; v.frame_duration = A.FRAMES; o = bpy.data.objects.new("vapore", v); bpy.context.collection.objects.link(o); m = bpy.data.materials.new("vapore"); n = N(m); P = n("ShaderNodeTexCoord").outputs["Object"]; a = n("ShaderNodeAttribute", attribute_name="density").outputs[2]
    k = n.math("MULTIPLY", n.math("POWER", a, .9), n.math("MULTIPLY", n.ramp(n.noise(P, 1.1, 7, .64), .34, .62), 2.0)); n("ShaderNodeOutputMaterial", {"Volume": n("ShaderNodeVolumePrincipled", {"Color": rgb(.98, .98, .985), "Density": k, "Density Attribute": "", "Anisotropy": .2, "Emission Color": rgb(.80, .88, 1.0), "Emission Strength": n.math("MULTIPLY", k, .10)}).outputs[0]}); v.materials.append(m)

# ---------- telecamere ----------
from scipy.interpolate import PchipInterpolator
_K = np.array([(0, 8.8, -3.0, 1.45, 3.6, -.3, .75), (16, 5.2, -6.0, 1.7, 1.6, -1.0, .95), (36, -2.6, -8.6, 2.5, -1.2, -.5, 1.7), (58, -12.0, -11.5, 6.0, -1.5, 0, 2.2), (87, -17, -17.5, 11.5, 1.0, 2.0, 2.0)], float); _c = PchipInterpolator(_K[:, 0], _K[:, 1:])
def macro(f): k = _c(np.clip(f, 0, 87)); p = A.pos(np.clip(f, 0, 87)); q = np.array([p[0], p[1], 0]); return q + k[:3], q + k[3:]
def orbit(az, d, z, tgt, a, b):
    def fn(f): u = np.clip((f - a) / (b - a), 0, 1); e = u * u * (3 - 2 * u); t = math.radians(az[0] + (az[1] - az[0]) * u); m = lambda k: k[0] + (k[1] - k[0]) * e; c = np.array(tgt[0]) + (np.array(tgt[1]) - tgt[0]) * e; return np.array([c[0] + m(d) * math.cos(t), c[1] + m(d) * math.sin(t), m(z)]), c
    return fn
def mirror(f): u = np.clip((f - 144) / 47, 0, 1); e = u * u * (3 - 2 * u); return np.array([-25 - 4 * e, -2.0 - 13.0 * e, 2.4 + 12.6 * e]), np.array([-4 + 7 * e, 4.6 - 1.4 * e, 2.6 - .4 * e])
RIPRESE = (("macro_piastra", (0, 87), macro, 26), ("giro_alto", (88, 143), orbit((-116, -84), (39, 35), (17, 13), ((4, -1, 1.5), (0, -2, 2.0)), 88, 143), 26), ("mare_specchio", (144, 191), mirror, 24), ("giro_unico", (0, 191), orbit((-125, -80), (42, 38), (15, 17), ((-4, -1, 1.5), (0, -3, 2.0)), 0, 191), 26))

def cameras():
    s = bpy.context.scene
    for name, (a, b), fn, lens in RIPRESE:
        o = bpy.data.objects.new(name, bpy.data.cameras.new(name)); s.collection.objects.link(o); o.data.lens = lens; o.data.clip_start = .05; o.data.clip_end = 5000; prev = None
        for f in range(a, b + 1): p, t = fn(f); e = Vector(t - p).to_track_quat("-Z", "Y").to_euler("XYZ", prev) if prev else Vector(t - p).to_track_quat("-Z", "Y").to_euler(); o.location = p; o.rotation_euler = prev = e; o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)
        B.linear(o)
        if name != "giro_unico": s.timeline_markers.new(name, frame=a).camera = o
    s.camera = bpy.data.objects["macro_piastra"]

def build(q=1.0):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.fps = A.FPS; s.frame_start = 0; s.frame_end = A.FRAMES - 1; B.world(.55); l = bpy.data.lights["sole"]; l.energy = 5.0; l.color = (1, .90, .76); sea(q); print("CASE", island(q)); boats(); iron(); steam(); cameras()
    r = s.render; r.engine = "CYCLES"; r.use_persistent_data = True; r.use_motion_blur = True; r.motion_blur_shutter = .4; c = s.cycles; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.use_adaptive_sampling = True; c.adaptive_threshold = .04; c.max_bounces = 6; c.diffuse_bounces = 2; c.glossy_bounces = 4; c.volume_bounces = 1; c.volume_step_rate = 2; c.caustics_reflective = c.caustics_refractive = False; s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - Medium High Contrast"; s.view_settings.exposure = 0

if __name__ == "__main__":
    import time
    ap = argparse.ArgumentParser(); ap.add_argument("--quality", type=float, default=1); ap.add_argument("--save", default=""); a = ap.parse_args(); t = time.time(); build(a.quality); print("SCENA", round(time.time() - t, 1), "s", flush=True); s = bpy.context.scene; s.render.resolution_x = 1280; s.render.resolution_y = 720; s.cycles.samples = 48
    if a.save: Path(a.save).parent.mkdir(parents=True, exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=str(Path(a.save).resolve()), compress=True)
