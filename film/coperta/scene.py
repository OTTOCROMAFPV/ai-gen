"""Due mollette giganti ripiegano la neve dell'Engadina come una coperta: sotto c'e' l'estate."""
import argparse, importlib.util, math, sys
from pathlib import Path
import bpy, numpy as np
from mathutils import Matrix, Vector
import valle as A
T = A.T; HERE = Path(__file__).parent; OUT = HERE / "out"
for d in ("cavatappi", "zip"): sys.path.append(str(HERE.parent / d))
_s = importlib.util.spec_from_file_location("zip_scene", HERE.parent / "zip/scene.py"); Z = importlib.util.module_from_spec(_s); _s.loader.exec_module(Z)
B = Z.B; B.HERE = HERE; B.SUN_AZ, B.SUN_EL = 205, 33; B.HAZE_START, B.HAZE_LEN = 32.0, 240
N, rgb, mesh = B.N, B.rgb, B.mesh

# ---------- materiali ----------
def snow_color(n, P):
    drift = n.noise(n("ShaderNodeMapping", {"Vector": P, "Scale": (1, .5, 1)}).outputs[0], 1.4, 8, .6); grain = n.noise(P, 15, 6, .62)
    return n.mix(n.ramp(drift, .3, .7), rgb(.72, .79, .88), rgb(.88, .90, .93)), n.math("ADD", drift, n.math("MULTIPLY", grain, .25))

def mat_ground():
    m = bpy.data.materials.new("valle"); n = N(m); P = n("ShaderNodeTexCoord").outputs["Object"]; at = lambda k: n("ShaderNodeAttribute", attribute_name=k).outputs[2]
    a, b, c = n.noise(P, .30, 5), n.noise(P, 2.6, 8, .65), n.noise(P, 22, 5, .7)
    g = n.mix(n.ramp(b, .3, .7), rgb(.050, .125, .018), rgb(.150, .275, .042)); g = n.mix(n.math("MULTIPLY", n.ramp(a, .48, .66), .6), g, rgb(.29, .33, .075)); g = n.mix(n.math("MULTIPLY", n.ramp(c, .45, .75), .4), g, rgb(.03, .07, .012))
    # campi coltivati nel piano
    vo = n("ShaderNodeTexVoronoi", {"Vector": n("ShaderNodeMapping", {"Vector": P, "Scale": (1, .45, 0)}).outputs[0], "Scale": .62}, distance="CHEBYCHEV").outputs["Color"]; hue = n("ShaderNodeSeparateColor", {0: vo}).outputs[0]
    g = n.mix(n.math("MULTIPLY", at("piano"), .55), g, n.mix(n.ramp(hue, .3, .7), rgb(.10, .23, .03), rgb(.36, .38, .10)))
    fl = n("ShaderNodeTexVoronoi", {"Vector": P, "Scale": 9.0}); fh = n("ShaderNodeSeparateColor", {0: fl.outputs["Color"]}); col = n.mix(n.ramp(fh.outputs[0], .45, .5), rgb(.88, .58, .05), n.mix(n.ramp(fh.outputs[0], .72, .76), rgb(.70, .14, .36), rgb(.88, .87, .82)))
    g = n.mix(n.math("MULTIPLY", n.math("SUBTRACT", 1.0, n.ramp(fl.outputs["Distance"], .14, .28)), n.math("MULTIPLY", n.ramp(n.noise(P, .6, 4), .46, .60), n.ramp(fh.outputs[1], .35, .4))), g, col)
    rock = n.mix(n.ramp(n.noise(P, 1.6, 9, .68), .35, .65), rgb(.10, .092, .088), rgb(.29, .265, .24)); k = n.ramp(n.math("ADD", at("steep"), n.math("MULTIPLY", n.math("SUBTRACT", n.noise(P, 1.4, 9, .72), .5), 1.5)), .40, .60)
    snow, sh = snow_color(n, P); ns = n.ramp(n.math("ADD", at("neve"), n.math("MULTIPLY", n.math("SUBTRACT", n.noise(P, 2.4, 8, .7), .5), n.math("MULTIPLY", n.math("SUBTRACT", 1.0, at("neve")), 1.2))), .40, .58)
    col = n.mix(k, n.mix(ns, g, snow), rock); h = n.math("ADD", n.math("ADD", b, n.math("MULTIPLY", c, .5)), n.math("MULTIPLY", sh, .5))
    land = n("ShaderNodeBsdfPrincipled", {"Base Color": col, "Roughness": .82, "Specular IOR Level": .2, "Normal": n("ShaderNodeBump", {"Height": h, "Strength": .55, "Distance": .12}).outputs[0]}).outputs[0]
    rip = n("ShaderNodeBump", {"Height": n.noise(n("ShaderNodeMapping", {"Vector": P, "Scale": (1, .5, 1)}).outputs[0], 13, 5), "Strength": .22, "Distance": .035}).outputs[0]
    shore = n.ramp(at("lago"), .5, .98); water = n("ShaderNodeBsdfPrincipled", {"Base Color": n.mix(shore, rgb(.07, .33, .33), rgb(.014, .120, .175)), "Roughness": .07, "Normal": rip}).outputs[0]
    n.out(n("ShaderNodeMixShader", {0: n.math("MULTIPLY", n.ramp(at("lago"), .45, .52), n.math("SUBTRACT", 1.0, ns)), 1: land, 2: water}).outputs[0]); return m

def mat_top():
    m = bpy.data.materials.new("coperta_neve"); n = N(m); at = lambda k: n("ShaderNodeAttribute", attribute_name=k).outputs[2]; P = n("ShaderNodeCombineXYZ", {0: at("rx"), 1: at("ry"), 2: at("rz")}).outputs[0]
    c, h = snow_color(n, P); n.out(n("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": .62, "Specular IOR Level": .3, "Normal": n("ShaderNodeBump", {"Height": h, "Strength": .55, "Distance": .15}).outputs[0]}).outputs[0]); return m

def mat_lining():
    """Lana a quadri: panna, rosso e verde bosco."""
    m = bpy.data.materials.new("fodera"); n = N(m); at = lambda k: n("ShaderNodeAttribute", attribute_name=k).outputs[2]; x, y = at("rx"), at("ry"); P = n("ShaderNodeCombineXYZ", {0: x, 1: y}).outputs[0]
    def band(v, per, off, wid):
        q = n.math("ABSOLUTE", n.math("SUBTRACT", n.math("FRACT", n.math("ADD", n.math("DIVIDE", v, per), 50 + off)), .5)); return n.math("SUBTRACT", 1.0, n.ramp(q, wid / 2 - .008, wid / 2 + .008))
    tw = n("ShaderNodeTexWave", {"Vector": P, "Scale": 9.0}, bands_direction="DIAGONAL").outputs[1]; fz = n.noise(P, 18, 6, .7); c = rgb(.78, .70, .56)
    for v in (x, y): c = n.mix(n.math("MULTIPLY", band(v, 3.2, 0, .44), .72), c, rgb(.52, .022, .028), "MIX")
    for v in (x, y): c = n.mix(n.math("MULTIPLY", band(v, 3.2, .5, .09), .8), c, rgb(.02, .10, .055))
    for v in (x, y): c = n.mix(n.math("MULTIPLY", band(v, 3.2, 0, .045), .8), c, rgb(.85, .78, .62))
    c = n.mix(n.ramp(at("orlo"), .45, .52), rgb(.42, .014, .022), c); c = n.mix(n.math("MULTIPLY", tw, .16), c, rgb(.1, .06, .05))
    n.out(n("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": .9, "Sheen Weight": .35, "Normal": n("ShaderNodeBump", {"Height": n.math("ADD", tw, fz), "Strength": .35, "Distance": .05}).outputs[0]}).outputs[0]); return m

def mat_pine():
    m = bpy.data.materials.new("faggio"); n = N(m); P = n("ShaderNodeTexCoord").outputs["Object"]; g = n.noise(n("ShaderNodeMapping", {"Vector": P, "Scale": (.35, 5, 5)}).outputs[0], 2.2, 7, .6)
    n.out(n("ShaderNodeBsdfPrincipled", {"Base Color": n.mix(n.ramp(g, .35, .68), rgb(.60, .40, .20), rgb(.36, .20, .085)), "Roughness": .48, "Normal": n("ShaderNodeBump", {"Height": g, "Strength": .25, "Distance": .05}).outputs[0]}).outputs[0]); return m

# ---------- geometria ----------
def terrain(G, q, mat):
    xs = Z.spacing(-190, 190, int(1150 * q), lambda x: 1 / (1 + np.maximum(0, np.abs(x) - 17) * .11)); ys = Z.spacing(-190, 190, int(1350 * q), lambda y: 1 / (1 + np.maximum(0, np.abs(y + 2) - 23) * .10)); x, y = np.meshgrid(xs, ys)
    z, st, lk = G(x, y); sn = A.snowpack(x, y); e = .4; sl = np.hypot(G.smooth(x + e, y) - G.smooth(x, y), G.smooth(x, y + e) - G.smooth(x, y)) / e
    z = z + sn * (A.THICK + .05 + .10 * T.fbm(x * .7, y * .4, 9, 5)); pl = (1 - T.sstep(.05, .16, sl)) * (1 - T.sstep(.8, 2, z))
    return mesh("valle", np.stack([x, y, z], -1).reshape(-1, 3), Z.quads(len(ys), len(xs)), mat, (("steep", st.ravel()), ("lago", lk.ravel()), ("neve", sn.ravel()), ("piano", pl.ravel())))

def blanket(C, nx, top, lining):
    """Due strati e orlo; una chiave di forma per fotogramma."""
    nv = C.shape[1]; ny = nv // nx; R = C[0]; gy, gx = np.divmod(np.arange(nv), nx); edge = np.minimum(np.minimum(gx, nx - 1 - gx), np.minimum(gy, ny - 1 - gy)) * .25
    th = A.THICK * (.35 + .65 * np.sqrt(np.clip(edge / .75, 0, 1))) + .10 * T.fbm(R[:, 0] * .7, R[:, 1] * .4, 9, 5) * np.clip(edge, 0, 1); q = Z.quads(ny, nx)
    ring = np.r_[np.arange(nx), np.arange(1, ny) * nx + nx - 1, (ny - 1) * nx + np.arange(nx - 2, -1, -1), np.arange(ny - 2, 0, -1) * nx]; r2 = np.roll(ring, -1); rim = np.stack([ring, r2, r2 + nv, ring + nv], 1)
    F = np.concatenate([q[:, ::-1], q + nv, rim]); full = lambda P: np.r_[P, P + A.normals(P, nx) * th[:, None]]
    o = mesh("coperta", full(C[0]), F, lining, (("rx", R[:, 0].tolist() * 2), ("ry", R[:, 1].tolist() * 2), ("rz", R[:, 2].tolist() * 2), ("orlo", edge.tolist() * 2))); me = o.data; me.materials.append(top)
    me.polygons.foreach_set("material_index", np.r_[np.zeros(len(q)), np.ones(len(q) + len(rim))].astype(np.int32)); o.shape_key_add(name="b")
    for P in C[1:]: k = o.shape_key_add(name="k", from_mix=False); k.points.foreach_set("co", full(P).astype(np.float32).ravel())
    sk = me.shape_keys; sk.use_relative = False; fr = [k.frame for k in sk.key_blocks]
    for k in sk.key_blocks: k.interpolation = "KEY_LINEAR"
    for i, x in enumerate(fr): sk.eval_time = x; sk.keyframe_insert("eval_time", frame=i)
    B.linear(sk); s = o.modifiers.new("liscia", "SUBSURF"); s.levels = 0; s.render_levels = 1; return o

def pegs(G):
    wood, steel = mat_pine(), B.mat_steel(); prof = [(.75, .20), (.05, .20), (-.25, .44), (-.6, .44), (-.9, .20), (-2.7, .22), (-6.3, 1.05), (-6.55, 1.22), (-6.45, 1.42), (-3.2, 1.10), (-1.0, .98), (.35, .82), (.80, .52)]
    M = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    for i in range(2):
        root = bpy.data.objects.new(f"molletta{i}", None); bpy.context.collection.objects.link(root); legs = []
        for sg in (1, -1):
            piv = bpy.data.objects.new(f"leva{i}{sg}", None); bpy.context.collection.objects.link(piv); piv.parent = root; piv.location = (0, -2.6, 0); pr = [(a + 2.6, sg * h) for a, h in prof]
            p = Z.plate(f"legno{i}{sg}", pr, -.72, .72, wood, bevel=.08); p.location = (0, 0, 0); p.matrix_local = M; p.parent = piv; p.matrix_parent_inverse = Matrix(); legs.append((piv, sg))
        t = np.linspace(0, 5.5 * 2 * np.pi, 260); coil = np.stack([np.linspace(-.92, .92, 260), -2.6 + .40 * np.sin(t), .40 * np.cos(t)], -1); w = np.concatenate([[[-.92, -1.3, .75], [-.92, -1.9, .72]], coil, [[.92, -1.9, -.72], [.92, -1.3, -.75]]])
        arm = [np.array([[sx * .92, -2.6, sz * .40], [sx * .90, -1.9, sz * .92], [sx * .84, -1.35, sz * 1.12], [0, -1.3, sz * 1.10]]) for sx, sz in ((-1, 1), (1, -1))]
        for path in [coil] + [np.stack([np.interp(np.linspace(0, 3, 50), range(4), a[:, k]) for k in range(3)], 1) for a in arm]: mesh("molla", *B.tube(path, np.full(len(path), .095), 14), steel).parent = root
        gz = float(G.smooth(np.array([A.PEGS[i]]), np.array([A.Y0 + .5]))[0]) + .05 + A.THICK / 2
        for f in range(A.FRAMES + 1):
            tip, a, op = A.peg(i, f); root.location = (tip[0], tip[1], tip[2] + gz); root.rotation_euler = (math.radians(a), 0, 0); root.keyframe_insert("location", frame=f); root.keyframe_insert("rotation_euler", frame=f)
            for piv, sg in legs: piv.rotation_euler.x = sg * math.radians(2 + 13 * op); piv.keyframe_insert("rotation_euler", frame=f)
        B.linear(root); [B.linear(p) for p, _ in legs]

class Cover:
    """Quando ogni punto della valle resta scoperto."""
    def __init__(self, C, G):
        from scipy.ndimage import minimum_filter
        self.nx, self.ny = 92, 160; last = np.full((self.ny, self.nx), -1); first = np.full((self.ny, self.nx), 999)
        for f in range(0, A.FRAMES + 1):
            P = C[f]; m = np.full((self.ny, self.nx), 99.); i = ((P[:, 0] + 23) / .5).astype(int); j = ((P[:, 1] + 25) / .5).astype(int); k = (i >= 0) & (i < self.nx) & (j >= 0) & (j < self.ny)
            np.minimum.at(m, (j[k], i[k]), P[k, 2] - G.smooth(P[k, 0], P[k, 1])); low = minimum_filter(m, 3) < 1.0; last[low] = f; first[low & (first == 999)] = f
        self.last, self.first = last, first
    def frame(self, x, y): i, j = int((x + 23) / .5), int((y + 25) / .5); f = int(self.last[j, i]) + 1; return f if f < A.FRAMES - 4 else None
    def buried(self, x, y): i, j = int((x + 23) / .5), int((y + 25) / .5); return int(self.first[j, i]) if 0 <= i < self.nx and 0 <= j < self.ny else 999

def life(G, cov):
    """Alberi, case e barche spuntano appena la coperta passa; fuori, bosco invernale."""
    K = Z.tree_meshes(); mx = next(n for n in bpy.data.materials["foglie"].node_tree.nodes if n.type == "MIX"); mx.inputs[6].default_value, mx.inputs[7].default_value = rgb(.028, .085, .014), rgb(.085, .17, .028); g = np.random.default_rng(8); col = bpy.data.collections.new("valle_viva"); bpy.context.scene.collection.children.link(col); cnt = [0, 0, 0, 0]; e = .4
    slope = lambda x, y: np.hypot(G.smooth(x + e, y) - G.smooth(x, y), G.smooth(x, y + e) - G.smooth(x, y)) / e
    def pop(o, sc, f):
        for df, k in ((0, 0), (6, 1.12), (11, 1.0)): o.scale = (sc * k,) * 3; o.keyframe_insert("scale", frame=f + df)
    x, y = g.uniform(-14, 14, 13000), g.uniform(-20, 16, 13000); z, st, lk = G(x, y); sl = slope(x, y); dens = T.fbm(x * .22, y * .22, 11, 4) * 1.7 + .62 * T.sstep(.12, .42, sl) - .50; ed = A.edge_dist(x, y); wall, roof = Z.mat_plain("assi", (.55, .48, .38), (.80, .76, .68)), Z.mat_plain("tetto", (.26, .06, .035), (.42, .12, .07))
    vil = [(8.6, -1.5), (-6.5, -15.5), (6.0, -16.5)]; hv = np.array([[a, b, c] for a in (-.42, .42) for b in (-.32, .32) for c in (-.3, .42)]); hF = np.array([[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [1, 5, 7, 3]]); rv = np.array([[a, b, c] for a in (-.52, .52) for b, c in ((-.46, .36), (0, .80), (.46, .36), (.46, .30), (0, .72), (-.46, .30))]); rF = np.array([[0, 6, 7, 1], [1, 7, 8, 2], [3, 9, 10, 4], [4, 10, 11, 5], [0, 1, 4, 5], [1, 2, 3, 4], [6, 11, 10, 7], [7, 10, 9, 8]])
    def once(v, F, m): o = mesh("m", v, F, m, smooth=False); me = o.data; bpy.data.objects.remove(o); return me
    H1, H2 = once(hv, hF, wall), once(rv, rF, roof); tv = np.array([[a, b, c] for a in (-.2, .2) for b in (-.2, .2) for c in (-.3, 1.5)]); T1 = once(tv, hF, wall); T2 = once(np.array([[-.26, -.26, 1.5], [.26, -.26, 1.5], [.26, .26, 1.5], [-.26, .26, 1.5], [0, 0, 2.7]]), np.array([[0, 1, 4, 4], [1, 2, 4, 4], [2, 3, 4, 4], [3, 0, 4, 4]])[:, :3], roof)
    houses = []
    for i in np.argsort([min((a - p) ** 2 + (b - q) ** 2 for p, q in vil) for a, b in zip(x, y)]):
        if len(houses) >= 60: break
        if lk[i] > .02 or sl[i] > .16 or ed[i] < 1.8 or any((x[i] - a) ** 2 + (y[i] - b) ** 2 < .95 for a, b in houses): continue
        f = cov.frame(x[i], y[i])
        if f is None: continue
        ch = len(houses) in (0, 25); s = g.uniform(.55, .78) * (1.3 if ch else 1); r = g.choice([0, math.pi / 2]) + g.normal(0, .15) + .3; houses.append((x[i], y[i]))
        for me in ((T1, T2) if ch else (H1, H2)): pop(Z.inst(col, "casa", me, (x[i], y[i], z[i]), s, r), s, f + 1); cnt[1] += 1
    hh = np.array(houses) if houses else np.zeros((1, 2)) + 99
    for i in range(len(x)):
        if lk[i] > .02 or st[i] > .4 or dens[i] < g.uniform(-.05, .55) or ed[i] < .8 or np.min(((hh - (x[i], y[i])) ** 2).sum(1)) < .35: continue
        f = cov.frame(x[i], y[i])
        if f is None: continue
        broad = g.random() < .13; s = g.uniform(.5, .95); pop(Z.inst(col, "albero", K[3] if broad else K[int(g.integers(3))], (x[i], y[i], z[i] - .03), s, g.uniform(0, 6.3)), s, f + int(g.integers(0, 4))); cnt[0] += 1
    hull, sail = Z.mat_plain("scafo", (.8, .8, .8), (.9, .9, .9)), [Z.mat_plain(f"vela{i}", c, c, rough=.6, bump=0) for i, c in enumerate(((.9, .9, .88), (.75, .05, .04), (.95, .55, .05)))]
    h0 = once(np.array([[-.12, -.35, 0], [.12, -.35, 0], [.12, .1, 0], [0, .5, 0], [-.12, .1, 0], [-.15, -.37, .12], [.15, -.37, .12], [.15, .1, .12], [0, .55, .14], [-.15, .1, .12]]), np.array([[0, 1, 6, 5], [1, 2, 7, 6], [2, 3, 8, 7], [3, 4, 9, 8], [4, 0, 5, 9], [5, 6, 7, 9]]), hull); sv = [once(np.array([[0, .12, .2], [.10, -.32, .22], [0, .10, 1.25], [0, .16, .2], [.06, .48, .2], [0, .14, 1.05]]), np.array([[0, 1, 2], [3, 4, 5]]), m) for m in sail]; bt = []
    for a, b in zip(g.uniform(-9, 9, 900), g.uniform(-14, 8, 900)):
        if len(bt) >= 13: break
        if min(float(G.lake(a + dx, b + dy)) for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))) < .98 or any((a - p) ** 2 + (b - q) ** 2 < 3 for p, q in bt): continue
        f = cov.frame(a, b)
        if f is None: continue
        bt.append((a, b)); r = g.normal(.5, .4); s = g.uniform(.65, .9)
        for me in (h0, sv[len(bt) % 3]):
            o = Z.inst(col, "barca", me, (a, b, 0), s, r); pop(o, s, f + 2); d = Vector((-math.sin(r), math.cos(r), 0)) * .8
            for ff, k in ((0, -1), (A.FRAMES, 1)): o.location = Vector((a, b, -.02)) + d * k * .5; o.keyframe_insert("location", frame=ff)
            cnt[2] += 1
    x, y = g.uniform(-52, 52, 15000), g.uniform(-62, 62, 15000); z, st, lk = G(x, y); sl = slope(x, y); dn = T.fbm(x * .16, y * .16, 4, 4)
    for i in range(len(x)):
        if A.edge_dist(x[i], y[i]) > -.5 or lk[i] > .02 or st[i] > .35 or z[i] > 6 or dn[i] + .5 * float(T.sstep(.08, .3, sl[i])) < g.uniform(.1, .7): continue
        sc = g.uniform(.5, .9); o = Z.inst(col, "inverno", K[int(g.integers(3))], (x[i], y[i], z[i] + A.THICK - .05), sc, g.uniform(0, 6.3)); cnt[3] += 1; b = cov.buried(x[i], y[i])
        if b < 999:   # la coperta ci si posa sopra: l'albero si piega sotto
            for f, k in ((max(b - 5, 0), sc), (b + 1, 0)): o.scale = (k,) * 3; o.keyframe_insert("scale", frame=f)
    return cnt

def chunks(C, nx, G, mat):
    """Zolle di neve che scivolano dalla coperta quando si rovescia."""
    g = np.random.default_rng(4); ks = []
    for k in range(6):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1); o = bpy.context.object; me = o.data; v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
        for _ in range(8): d = g.normal(size=3); d /= np.linalg.norm(d); v -= np.clip(v @ d - g.uniform(.45, .8), 0, None)[:, None] * d
        me.vertices.foreach_set("co", v.ravel()); me.shade_flat(); me.materials.append(mat); ks.append(me); bpy.data.objects.remove(o)
    nz = np.array([A.normals(P, nx)[:, 2] for P in C[:A.FRAMES]]); first = np.argmax(nz < .35, 0); ok = np.where((nz.min(0) < .35) & (first > A.START) & (first < A.FRAMES - 10))[0]; pick = g.choice(ok, min(420, len(ok)), replace=False); F0 = first[pick]; n = len(pick); dt = 1 / 24
    sz = .04 + .24 * g.random(n) ** 3; P = np.array([C[f, i] + A.normals(C[f], nx)[i] * .5 for f, i in zip(F0, pick)]); Ve = np.array([(C[f + 1, i] - C[f, i]) / dt * .5 for f, i in zip(F0, pick)]) + g.normal(0, .8, (n, 3)); path = np.repeat(P[None], A.FRAMES + 1, 0)
    for f in range(1, A.FRAMES + 1):
        on = f > F0; Ve[on, 2] -= 7 * dt; P[on] += Ve[on] * dt; z0 = G.smooth(P[:, 0], P[:, 1]); hit = on & (P[:, 2] < z0 + sz * .5); P[hit, 2] = z0[hit] + sz[hit] * .5; Ve[hit, 2] = np.abs(Ve[hit, 2]) * .25; Ve[hit, :2] *= .7; path[f] = P
    col = bpy.data.collections.new("zolle"); bpy.context.scene.collection.children.link(col)
    for i in range(n):
        o = bpy.data.objects.new("z", ks[i % 6]); col.objects.link(o); sp = g.normal(size=3) * 4; f0 = int(F0[i])
        for f in range(f0, A.FRAMES + 2, 2): f_ = min(f, A.FRAMES); o.location = path[f_, i]; o.rotation_euler = sp * min(f_ - f0, 40) * dt; o.keyframe_insert("location", frame=f_); o.keyframe_insert("rotation_euler", frame=f_)
        gone = f0 + 34     # la neve caduta sull'erba si scioglie
        for f, k in ((f0 - 1, 0), (f0, sz[i]), (gone, sz[i]), (gone + 22, 0)): o.scale = (k,) * 3; o.keyframe_insert("scale", frame=f)
    return n

def powder():
    d = HERE / "data/neve"
    if not (d / "neve_0000.vdb").exists(): return print("neve assente: esegui neve.py")
    v = bpy.data.volumes.new("neve"); v.filepath = str(d / "neve_0000.vdb"); v.is_sequence = True; v.frame_start = 0; v.frame_offset = -1; v.frame_duration = A.FRAMES
    o = bpy.data.objects.new("neve", v); bpy.context.scene.collection.objects.link(o); m = bpy.data.materials.new("polverosa"); n = N(m); P = n("ShaderNodeTexCoord").outputs["Object"]
    a = n("ShaderNodeAttribute", attribute_name="density").outputs[2]; k = n.math("MULTIPLY", n.math("POWER", a, .85), n.math("MULTIPLY", n.ramp(n.noise(P, 1.3, 7, .64), .36, .58), 6.0))
    n("ShaderNodeOutputMaterial", {"Volume": n("ShaderNodeVolumePrincipled", {"Color": rgb(.97, .975, .985), "Density": k, "Density Attribute": "", "Emission Color": rgb(.75, .85, 1.0), "Emission Strength": n.math("MULTIPLY", k, .09)}).outputs[0]}); v.materials.append(m)

# ---------- telecamere: nome, fotogrammi, centro iniziale e finale, azimut (0 = x, 90 = lungo la valle), distanza, quota, quota del bersaglio, focale ----------
RIPRESE = (
    ("larga_arrivo", (0, 47), (0, -12), (0, -14), (-106, -98), (44, 21), (14, 6.5), (2.5, 3.0), 26),
    ("giro_basso", (48, 93), (0, -6), (0, 3), (-128, -70), (24, 27), (5.0, 8.0), (5.6, 5.2), 22),
    ("giro_valle", (94, 143), (0, 0), (0, 4), (-60, -108), (27, 29), (11, 12.5), (2.5, 2.2), 25),
)
UNICO = ("giro_unico", (0, 143), (0, -12), (0, 3), (-135, -80), (32, 34), (12, 15), (2.5, 2), 25)

def posa(r, f):
    _, (a, b), c0, c1, az, d, z, zt, _l = r; u = (f - a) / (b - a); e = u * u * (3 - 2 * u) if 0 <= u <= 1 else float(u > 1); m = lambda p, k: p[0] + (p[1] - p[0]) * k
    t = math.radians(m(az, u)); q = m(d, e); cx, cy = c0[0] + (c1[0] - c0[0]) * u, c0[1] + (c1[1] - c0[1]) * u; j = .04 * math.exp(-(f - A.CLAMP) / 4) if f >= A.CLAMP else 0
    return Vector((cx + q * math.cos(t), cy + q * math.sin(t), m(z, e))), Vector((cx + j * math.sin(f * 1.9), cy, m(zt, e) + j * math.cos(f * 2.5)))

def cameras(G):
    s = bpy.context.scene
    for r in RIPRESE + (UNICO,):
        o = bpy.data.objects.new(r[0], bpy.data.cameras.new(r[0])); s.collection.objects.link(o); o.data.lens = r[8]; o.data.clip_end = 1000; prec = None; low = 99
        for f in range(r[1][0] - 1, r[1][1] + 2):
            p, t = posa(r, f); low = min(low, p.z - float(G.smooth(np.array([p.x]), np.array([p.y]))[0])); q = (t - p).to_track_quat("-Z", "Y"); e = q.to_euler("XYZ", prec) if prec else q.to_euler(); o.location = p; o.rotation_euler = prec = e; o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)
        print("CAMERA", r[0], "altezza minima dal suolo", round(low, 1))
        if r is not UNICO: s.timeline_markers.new(r[0], frame=r[1][0]).camera = o
    s.camera = bpy.data.objects[RIPRESE[0][0]]

def build(q=1.0):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.fps = A.FPS; s.frame_start = 0; s.frame_end = A.FRAMES - 1
    B.world(.36); bpy.data.lights["sole"].energy = 5.0; bpy.data.lights["sole"].color = (1, .90, .76); G = A.Ground(); d = np.load(HERE / "data/tela.npz"); C, nx = d["P"], int(d["nx"])
    terrain(G, q, mat_ground()); top = mat_top(); blanket(C, nx, top, mat_lining()); pegs(G); print("VIVA alberi, case, barche, inverno", life(G, Cover(C, G)), "zolle", chunks(C, nx, G, Z.mat_plain("zolla", (.80, .85, .91), (.90, .92, .94), 3))); powder(); cameras(G)
    r = s.render; r.engine = "CYCLES"; r.use_persistent_data = True; r.use_motion_blur = True; r.motion_blur_shutter = .4; c = s.cycles; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.use_adaptive_sampling = True; c.adaptive_threshold = .04
    c.max_bounces = 6; c.diffuse_bounces = 3; c.glossy_bounces = 3; c.volume_bounces = 2; c.volume_step_rate = 2; c.caustics_reflective = c.caustics_refractive = False; s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - High Contrast"; s.view_settings.exposure = -.25

if __name__ == "__main__":
    import time
    ap = argparse.ArgumentParser(); ap.add_argument("--quality", type=float, default=1); ap.add_argument("--save", default=""); a = ap.parse_args(); t = time.time(); build(a.quality); print("SCENA", round(time.time() - t, 1), "s", flush=True)
    s = bpy.context.scene; s.render.resolution_x = 1280; s.render.resolution_y = 720; s.cycles.samples = 48
    if a.save: Path(a.save).parent.mkdir(parents=True, exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=str(Path(a.save).resolve()), compress=True)
