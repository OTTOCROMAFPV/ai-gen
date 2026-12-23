"""Un'aspirapolvere gigante risucchia la nebbia dell'alba in Val d'Orcia e scopre campi, cipressi e casali."""
import argparse, importlib.util, math, sys
from pathlib import Path
import bpy, numpy as np
from mathutils import Matrix, Vector
import colline as A
T = A.T; HERE = Path(__file__).parent; OUT = HERE / "out"
for d in ("cavatappi", "zip"): sys.path.append(str(HERE.parent / d))
_s = importlib.util.spec_from_file_location("zip_scene", HERE.parent / "zip/scene.py"); Z = importlib.util.module_from_spec(_s); _s.loader.exec_module(Z)
B = Z.B; B.HERE = HERE; B.SUN_AZ, B.SUN_EL = 28, 13; B.HAZE_START, B.HAZE_LEN = 38.0, 150
N, rgb, mesh = B.N, B.rgb, B.mesh
SIDE = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # profilo (y, z) estruso lungo x

# ---------- materiali ----------
def mat_fields():
    m = bpy.data.materials.new("campi"); n = N(m); P = n("ShaderNodeTexCoord").outputs["Object"]; sl = n("ShaderNodeAttribute", attribute_name="pendenza").outputs[2]; road = n("ShaderNodeAttribute", attribute_name="strada").outputs[2]
    w = n("ShaderNodeVectorMath", {0: P, 1: n("ShaderNodeVectorMath", {0: n("ShaderNodeTexNoise", {"Vector": P, "Scale": .35, "Detail": 3.0}).outputs[1], 1: (1.6, 1.6, 0)}, operation="MULTIPLY").outputs[0]}, operation="ADD").outputs[0]; flat = n("ShaderNodeMapping", {"Vector": w, "Scale": (1, .7, 0)}).outputs[0]
    vo = n("ShaderNodeTexVoronoi", {"Vector": flat, "Scale": .27}); ed = n("ShaderNodeTexVoronoi", {"Vector": flat, "Scale": .27}, feature="DISTANCE_TO_EDGE").outputs["Distance"]; q = n("ShaderNodeSeparateColor", {0: vo.outputs["Color"]}); a, b = q.outputs[0], q.outputs[1]
    c = rgb(.085, .165, .022)
    for lo, col in ((.22, (.20, .27, .040)), (.40, (.42, .34, .13)), (.55, (.12, .22, .030)), (.70, (.27, .17, .095)), (.84, (.36, .37, .08))): c = n.mix(n.ramp(a, lo - .003, lo + .003), c, rgb(*col))
    xy = n("ShaderNodeSeparateXYZ", {0: P}); ang = n.math("MULTIPLY", b, 6.283); u = n.math("ADD", n.math("MULTIPLY", xy.outputs[0], n.math("COSINE", ang)), n.math("MULTIPLY", xy.outputs[1], n.math("SINE", ang)))
    row = n.math("SINE", n.math("ADD", n.math("MULTIPLY", u, 24.0), n.math("MULTIPLY", n.noise(P, .6, 3), 5.0))); vine = n.math("MULTIPLY", n.ramp(row, -.1, .5), n.ramp(q.outputs[2], .35, .40)); far = n.math("SUBTRACT", 1.0, n.ramp(n("ShaderNodeCameraData").outputs["View Distance"], 30, 70))
    c = n.mix(n.math("MULTIPLY", n.math("MULTIPLY", vine, far), .55), c, rgb(.045, .095, .014)); fine = n.noise(P, 6, 8, .68); c = n.mix(n.math("MULTIPLY", n.ramp(fine, .4, .7), .4), c, rgb(.06, .085, .02))
    c = n.mix(n.math("SUBTRACT", 1.0, n.ramp(ed, .012, .030)), c, rgb(.035, .062, .014)); c = n.mix(n.ramp(n.math("ADD", sl, n.math("MULTIPLY", n.math("SUBTRACT", n.noise(P, .8, 6), .5), .5)), .42, .6), c, rgb(.040, .070, .016)); c = n.mix(road, c, rgb(.62, .54, .42))
    h = n.math("ADD", n.math("MULTIPLY", fine, .8), n.math("MULTIPLY", n.math("MULTIPLY", vine, far), .7)); n.out(n("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": .9, "Specular IOR Level": .15, "Normal": n("ShaderNodeBump", {"Height": h, "Strength": .55, "Distance": .10}).outputs[0]}).outputs[0]); return m

def mat_solid(name, col, rough=.35, metal=0.0, coat=0.0):
    m = bpy.data.materials.new(name); n = N(m); P = n("ShaderNodeTexCoord").outputs["Object"]; x = n.noise(P, 3, 8, .65)
    n.out(n("ShaderNodeBsdfPrincipled", {"Base Color": rgb(*col), "Metallic": metal, "Roughness": n("ShaderNodeMapRange", {"Value": x, "From Min": .3, "From Max": .7, "To Min": rough * .7, "To Max": rough * 1.35}).outputs[0], "Coat Weight": coat, "Coat Roughness": .06}).outputs[0]); return m

# ---------- valle ----------
def road_pts():
    s = np.linspace(-1, 1, 500); return np.stack([4 + 4.2 * np.sin(s * 5.2) + 2.5 * s, s * 24], 1)

def terrain(G, q):
    xs = Z.spacing(-190, 190, int(950 * q), lambda x: 1 / (1 + np.maximum(0, np.abs(x) - 22) * .09)); ys = Z.spacing(-190, 190, int(1050 * q), lambda y: 1 / (1 + np.maximum(0, np.abs(y + 2) - 26) * .09)); x, y = np.meshgrid(xs, ys); z = G(x, y); e = .5
    sl = np.hypot(G.smooth(x + e, y) - G.smooth(x, y), G.smooth(x, y + e) - G.smooth(x, y)) / e; r = road_pts(); from scipy.spatial import cKDTree; d = cKDTree(r).query(np.c_[x.ravel(), y.ravel()], distance_upper_bound=2)[0].reshape(x.shape)
    mesh("colline", np.stack([x, y, z], -1).reshape(-1, 3), Z.quads(len(ys), len(xs)), mat_fields(), (("pendenza", sl.ravel()), ("strada", (1 - T.sstep(.10, .17, d)).ravel())))

def once(v, F, m): o = mesh("m", v, F, m, smooth=False); me = o.data; bpy.data.objects.remove(o); return me

def life(G):
    K = Z.tree_meshes(); mx = next(n for n in bpy.data.materials["foglie"].node_tree.nodes if n.type == "MIX"); mx.inputs[6].default_value, mx.inputs[7].default_value = rgb(.045, .075, .025), rgb(.13, .17, .06)
    g = np.random.default_rng(8); col = bpy.data.collections.new("campagna"); bpy.context.scene.collection.children.link(col); z1 = lambda x, y: float(G(np.array([x]), np.array([y]))[0]); cnt = [0, 0, 0]
    def cyp(x, y, s): o = Z.inst(col, "cipresso", K[int(g.integers(3))], (x, y, z1(x, y) - .03), s, g.uniform(0, 6.3)); o.scale = (s * .52, s * .52, s * 1.35); cnt[0] += 1
    wall, roof = Z.mat_plain("pietra", (.50, .38, .25), (.70, .58, .42)), Z.mat_plain("coppi", (.38, .13, .06), (.55, .24, .13), 9)
    hv = np.array([[a, b, c] for a in (-.5, .5) for b in (-.32, .32) for c in (-.4, .42)]); hF = np.array([[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [1, 5, 7, 3]]); rv = np.array([[a, b, c] for a in (-.58, .58) for b, c in ((-.42, .36), (0, .62), (.42, .36), (.42, .31), (0, .56), (-.42, .31))]); rF = np.array([[0, 6, 7, 1], [1, 7, 8, 2], [3, 9, 10, 4], [4, 10, 11, 5], [0, 1, 4, 5], [1, 2, 3, 4], [6, 11, 10, 7], [7, 10, 9, 8]])
    H = (once(hv, hF, wall), once(rv, rF, roof)); tw = hv * (.42, .62, 1) ; tw[:, 2] = np.where(tw[:, 2] > 0, 1.55, -.4); tv = rv * (.45, .62, .7); tv[:, 2] += 1.30; W = (once(tw, hF, wall), once(tv, rF, roof))
    def house(x, y, s, r, me=H):
        for k in me: Z.inst(col, "casale", k, (x, y, z1(x, y)), s, r)
        cnt[1] += 1
    r = road_pts()
    for i in range(6, 494, 6):        # viale di cipressi lungo la strada bianca
        t = r[i + 1] - r[i - 1]; t /= np.linalg.norm(t)
        if 40 < i < 470 and (i // 60) % 3 != 1: [cyp(*(r[i] + np.array([-t[1], t[0]]) * sd * .34), g.uniform(.62, .85)) for sd in (-1, 1)]
    # borgo sul colle piu' alto del centro, casali sulle cime minori
    X, Y = np.meshgrid(np.linspace(-19, 19, 77), np.linspace(-15, 22, 75)); H0 = G.smooth(X, Y); from scipy.ndimage import maximum_filter; pk = [(H0[i, j], X[i, j], Y[i, j]) for i, j in zip(*np.where((maximum_filter(H0, 9) == H0) & (H0 > .55)))]; pk = [p for p in sorted(pk, reverse=True) if np.min(np.hypot(r[:, 0] - p[1], r[:, 1] - p[2])) > .7][:15]
    for k, (h, x, y) in enumerate(pk):
        if k == 0:
            house(x, y, 1.0, .4, W)
            for _ in range(26): a = g.uniform(0, 6.283); q = .55 + 1.5 * g.random(); house(x + q * math.cos(a), y + q * math.sin(a), g.uniform(.42, .62), a + 1.57)
        else:
            a = g.uniform(0, 3.1); house(x, y, g.uniform(.62, .85), a)
            if k % 2: house(x + .8 * math.cos(a + .5), y + .8 * math.sin(a + .5), .5, a + 1.57)
            for q in np.linspace(.9, 2.3, 6): cyp(x + q * math.cos(a + 2.2), y + q * math.sin(a + 2.2), g.uniform(.6, .85))
            for q in range(4): cyp(x + g.normal(0, .8), y + .7 + g.normal(0, .3), g.uniform(.55, .8))
    x, y = g.uniform(-46, 46, 9000), g.uniform(-40, 60, 9000); sl = np.hypot(G.smooth(x + .5, y) - G.smooth(x, y), G.smooth(x, y + .5) - G.smooth(x, y)) / .5; dn = T.fbm(x * .2, y * .2, 4, 4) + .9 * T.sstep(.12, .45, sl)
    for a, b, d in zip(x, y, dn):
        if d < g.uniform(.25, .75) or np.min(np.abs(r[:, 0] - a) + np.abs(r[:, 1] - b)) < .45 or np.hypot(a - A.BIN[0], b - A.BIN[1]) < 9: continue
        Z.inst(col, "bosco", K[3], (a, b, z1(a, b) - .04), g.uniform(.38, .72), g.uniform(0, 6.3)); cnt[2] += 1
    return cnt

# ---------- aspirapolvere ----------
def side_plate(name, prof, x0, x1, mat, parent, bevel=.12):
    p = Z.plate(name, prof, x0, x1, mat, bevel=bevel); p.location = (0, 0, 0); p.matrix_local = Matrix.Translation(((x0 + x1) / 2, 0, 0)) @ SIDE; p.parent = parent; p.matrix_parent_inverse = Matrix(); return p

def pipe(name, a, b, r, mat, parent, n=30, ns=40): a, b = np.array(a, float), np.array(b, float); o = mesh(name, *B.tube(a + (b - a) * np.linspace(0, 1, n)[:, None], np.broadcast_to(r, n), ns), mat); o.parent = parent; return o

def hose(f, port, t):
    """Linea del tubo corrugato, dalla cima del tubo rigido all'attacco del bidone."""
    d = np.array([0, math.cos(A.TILT), math.sin(A.TILT)]); p0 = A.wand_top(f); sw = .5 * math.sin(f * .16); L = np.linalg.norm(port - p0); p1 = p0 + d * L * .34 + [sw, 0, 0]; p2 = port + np.array([-sw, -L * .42, -.6])
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t * t * p2 + t ** 3 * port

def vacuum(G):
    red, black, rubber, chrome = mat_solid("rosso", (.55, .012, .014), .22, 0, .9), mat_solid("nero", (.022, .023, .026), .38, 0, .25), mat_solid("gomma", (.03, .031, .034), .6), mat_solid("cromo", (.80, .81, .83), .10, 1.0)
    e = lambda k: (bpy.data.objects.new(k, None)); root = e("spazzola"); can = e("bidone")
    for o in (root, can): bpy.context.collection.objects.link(o)
    w = A.WIDE / 2; side_plate("scocca", [(-1.45, .10), (-1.62, .42), (-1.25, .86), (-.2, 1.30), (.9, 1.34), (1.5, .95), (1.62, .40), (1.45, .10)], -w, w, black, root, .14)
    p = Z.plate("paraurti", Z.super_ring(0, 0, w + .16, 1.86, 7), .10, .46, red, bevel=.09); p.parent = root
    p = Z.plate("setole", Z.super_ring(0, 0, w - .15, 1.45, 7), -.42, .12, rubber, [Z.super_ring(0, 0, w - .6, .75, 7)], bevel=.03); p.parent = root
    for sd in (-1, 1): side_plate("inserto", [(-.9, 1.06), (-.2, 1.40), (.85, 1.44), (.85, 1.2), (-.2, 1.2)], sd * 2.6 - 1.0, sd * 2.6 + 1.0, red, root, .05)
    led = bpy.data.materials.new("luce"); n = N(led); n("ShaderNodeOutputMaterial", {"Surface": n("ShaderNodeEmission", {"Color": rgb(1, .90, .74), "Strength": 2.6}).outputs[0]}); side_plate("faro", [(-1.72, .56), (-1.60, .72), (-1.50, .72), (-1.50, .56)], -w + .7, w - .7, led, root, .02)
    side_plate("cornice", [(-1.70, .50), (-1.50, .80), (-1.35, .80), (-1.35, .50)], -w + .5, w - .5, chrome, root, .02)
    for i in range(-6, 7): side_plate("griglia", [(-.95, .98), (-.35, 1.30), (-.30, 1.24), (-.90, .92)], i * .22 - .06, i * .22 + .06, chrome, root, .015)
    d = np.array([0, math.cos(A.TILT), math.sin(A.TILT)]); j = np.array([0, 1.2, .6]); pipe("snodo", j - d * .3, j + d * 2.2, .72 - .10 * np.linspace(0, 1, 30) + .05 * np.cos(np.linspace(0, 1, 30) * 2 * np.pi * 7), rubber, root); pipe("perno", (-1.0, 1.15, 1.0), (1.0, 1.15, 1.0), .62, black, root)
    pipe("tubo", j + d * 2.0, j + d * (A.WAND - 1.5), .43, chrome, root)
    for t in (2.3, 7.4, 7.9): pipe("ghiera", j + d * t, j + d * (t + .35), .53, black, root)
    pipe("impugnatura", j + d * (A.WAND - 3.2), j + d * A.WAND, .60, black, root); pipe("fascia", j + d * (A.WAND - 3.5), j + d * (A.WAND - 3.25), .64, red, root)
    for f in range(A.FRAMES + 1): root.location = A.head(f); root.keyframe_insert("location", frame=f)
    B.linear(root)
    # bidone con ruote, in attesa sul colle
    bx, by = A.BIN; gz = max(float(G(np.array([bx + a]), np.array([by + b]))[0]) for a in (-4, 0, 4) for b in (-5, 0, 4)); prof = [(-6.0, 1.7), (-6.4, 2.8), (-5.4, 4.3), (-2.6, 5.7), (1.0, 6.3), (4.6, 5.9), (6.4, 4.4), (6.7, 2.6), (6.2, 1.7)]
    side_plate("corpo", prof, -3.5, 3.5, red, can, .75); side_plate("telaio", [(-6.2, .9), (-6.6, 1.5), (-6.2, 2.1), (6.4, 2.1), (6.9, 1.5), (6.3, .9)], -3.75, 3.75, black, can, .22); side_plate("banda", [(a * 1.012, b + .06) for a, b in prof], -.55, .55, black, can, .2)
    for sd in (-1, 1):
        for y, r_, x in ((3.6, 2.35, 4.1), (-4.4, 1.15, 3.6)):
            o = B.lathe_x([(sd * (x - .55), .001), (sd * (x - .55), r_ - .15), (sd * (x - .4), r_), (sd * (x + .4), r_), (sd * (x + .55), r_ - .15), (sd * (x + .55), r_ * .55), (sd * (x + .42), r_ * .5), (sd * (x + .42), .001)][::sd], rubber, "ruota"); o.location = (0, y, r_); o.parent = can
            o = B.lathe_x([(sd * (x + .40), .001), (sd * (x + .40), r_ * .5), (sd * (x + .60), r_ * .42), (sd * (x + .66), .001)][::sd], chrome, "mozzo"); o.location = (0, y, r_); o.parent = can
    a = np.linspace(0, np.pi, 40); o = mesh("maniglia", *B.tube(np.stack([a * 0, 1.0 - 2.6 * np.cos(a), 5.9 + 1.5 * np.sin(a) ** .7], -1), np.full(40, .32), 20), black); o.parent = can
    pipe("attacco", (0, -5.6, 3.3), (0, -7.0, 3.1), .85, chrome, can)
    for f in range(A.FRAMES + 1): k = A.power(f); can.location = (bx + .03 * k * math.sin(f * 2.3), by + .03 * k * math.sin(f * 1.7 + 1), gz + .05 * k * abs(math.sin(f * 1.35))); s = 1 + .012 * k * math.sin(f * .9); can.scale = (s, 1, s); can.keyframe_insert("location", frame=f); can.keyframe_insert("scale", frame=f)
    B.linear(can); port = np.array([bx, by - 7.0, gz + 3.1])
    # tubo corrugato: una chiave di forma per fotogramma
    n, ns = 620, 16; t = np.linspace(0, 1, n)[:, None]; rad = .52 + .075 * np.cos(t[:, 0] * 2 * np.pi * 104); K = []
    for f in range(A.FRAMES + 1):
        c = hose(f, port, t)
        lo = G.smooth(c[:, 0], c[:, 1]) + .55; c[:, 2] = np.maximum(c[:, 2], lo); v, F = B.tube(c, rad, ns); K.append(v)
    o = mesh("tubo_corrugato", K[0], F, rubber); o.shape_key_add(name="b")
    for v in K[1:]: k = o.shape_key_add(name="k", from_mix=False); k.points.foreach_set("co", v.astype(np.float32).ravel())
    sk = o.data.shape_keys; sk.use_relative = False; fr = [k.frame for k in sk.key_blocks]
    for k in sk.key_blocks: k.interpolation = "KEY_LINEAR"
    for i, x in enumerate(fr): sk.eval_time = x; sk.keyframe_insert("eval_time", frame=i)
    B.linear(sk)

FOG_DENSITY = 4.2
def fog():
    d = HERE / "data/nebbia"
    if not (d / f"nebbia_{A.FRAMES - 1:04d}.vdb").exists(): return print("nebbia assente: esegui nebbia.py")
    v = bpy.data.volumes.new("nebbia"); v.filepath = str(d / "nebbia_0000.vdb"); v.is_sequence = True; v.frame_start = 0; v.frame_offset = -1; v.frame_duration = A.FRAMES
    o = bpy.data.objects.new("nebbia", v); bpy.context.scene.collection.objects.link(o); m = bpy.data.materials.new("nebbia"); n = N(m); P = n("ShaderNodeTexCoord").outputs["Object"]
    a = n("ShaderNodeAttribute", attribute_name="density").outputs[2]; k = n.math("MULTIPLY", n.math("MULTIPLY", a, a), n.math("MULTIPLY", n.ramp(n.noise(P, .9, 6, .62), .22, .66), FOG_DENSITY))
    n("ShaderNodeOutputMaterial", {"Volume": n("ShaderNodeVolumePrincipled", {"Color": rgb(.975, .975, .98), "Density": k, "Density Attribute": "", "Anisotropy": .25, "Emission Color": rgb(1.0, .86, .74), "Emission Strength": n.math("MULTIPLY", k, .022)}).outputs[0]}); v.materials.append(m)
    w = bpy.data.volumes.new("nebbia_lontana"); w.filepath = str(d / "lontana.vdb"); bpy.context.scene.collection.objects.link(bpy.data.objects.new("nebbia_lontana", w)); w.materials.append(m)

# ---------- telecamere: nome, fotogrammi, centro iniziale e finale, azimut (0 = x, 90 = y), distanza, quota, quota del bersaglio, focale ----------
RIPRESE = (
    ("larga_arrivo", (0, 47), (0, 0), (-3, 0), (-104, -86), (45, 29), (17, 9.5), (4.0, 4.5), 25),
    ("giro_basso", (48, 95), (-6, -2), (2, 0), (-50, -128), (21, 22), (6.0, 7.5), (3.2, 3.6), 24),
    ("giro_colline", (96, 143), (3, 0), (1, 2), (-128, -72), (27, 32), (11, 14), (3.0, 3.0), 25),
)
UNICO = ("giro_unico", (0, 143), (0, 0), (0, 2), (-120, -65), (36, 34), (13, 14), (3.5, 3.0), 25)

def posa(r, f):
    _, (a, b), c0, c1, az, d, z, zt, _l = r; u = (f - a) / (b - a); e = u * u * (3 - 2 * u) if 0 <= u <= 1 else float(u > 1); m = lambda p, k: p[0] + (p[1] - p[0]) * k
    t = math.radians(m(az, u)); q = m(d, e); cx, cy = m((c0[0], c1[0]), u), m((c0[1], c1[1]), u); return Vector((cx + q * math.cos(t), cy + q * math.sin(t), m(z, e))), Vector((cx, cy, m(zt, e)))

def cameras(G):
    s = bpy.context.scene
    for r in RIPRESE + (UNICO,):
        o = bpy.data.objects.new(r[0], bpy.data.cameras.new(r[0])); s.collection.objects.link(o); o.data.lens = r[8]; o.data.clip_end = 1000; prec = None; low = 99
        for f in range(r[1][0] - 1, r[1][1] + 2):
            p, t = posa(r, f); low = min(low, p.z - float(G.smooth(p.x, p.y))); q = (t - p).to_track_quat("-Z", "Y"); e = q.to_euler("XYZ", prec) if prec else q.to_euler(); o.location = p; o.rotation_euler = prec = e; o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)
        print("CAMERA", r[0], "altezza minima dal suolo", round(low, 1))
        if r is not UNICO: s.timeline_markers.new(r[0], frame=r[1][0]).camera = o
    s.camera = bpy.data.objects[RIPRESE[0][0]]

def build(q=1.0):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.fps = A.FPS; s.frame_start = 0; s.frame_end = A.FRAMES - 1
    B.world(.30); bpy.data.lights["sole"].energy = 5.4; bpy.data.lights["sole"].color = (1, .72, .46); G = A.Ground(); terrain(G, q); print("VIVA cipressi, casali, bosco", life(G)); vacuum(G); fog(); cameras(G)
    r = s.render; r.engine = "CYCLES"; r.use_persistent_data = True; r.use_motion_blur = True; r.motion_blur_shutter = .4; c = s.cycles; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.use_adaptive_sampling = True; c.adaptive_threshold = .04
    c.max_bounces = 6; c.diffuse_bounces = 2; c.glossy_bounces = 3; c.volume_bounces = 2; c.volume_step_rate = 2; c.caustics_reflective = c.caustics_refractive = False; s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - High Contrast"; s.view_settings.exposure = -.1

if __name__ == "__main__":
    import time
    ap = argparse.ArgumentParser(); ap.add_argument("--quality", type=float, default=1); ap.add_argument("--save", default=""); a = ap.parse_args(); t = time.time(); build(a.quality); print("SCENA", round(time.time() - t, 1), "s", flush=True)
    s = bpy.context.scene; s.render.resolution_x = 1280; s.render.resolution_y = 720; s.cycles.samples = 48
    if a.save: Path(a.save).parent.mkdir(parents=True, exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=str(Path(a.save).resolve()), compress=True)
