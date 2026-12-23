"""Un'aspirapolvere gigante risucchia la nebbia dell'alba e scopre una metropoli."""
import argparse, importlib.util, math, sys
from pathlib import Path
import bpy, numpy as np
import citta as A
HERE = Path(__file__).parent; OUT = HERE / "out"
_s = importlib.util.spec_from_file_location("scena_nebbia", HERE.parent / "nebbia/scene.py"); M = importlib.util.module_from_spec(_s); _s.loader.exec_module(M)
M.A = A; M.HERE = HERE; Z, B, N, rgb, mesh, T = M.Z, M.B, M.N, M.rgb, M.mesh, M.T
B.HERE = HERE; B.SUN_AZ, B.SUN_EL = 6, 16; B.HAZE_START, B.HAZE_LEN = 40.0, 95

M.FOG_DENSITY = 6.0
M.RIPRESE = (
    ("bocchettone", (0, 95), 0, 0, 0, 0, 0, 0, 27),   # segue PERCORSO
    ("giro_basso", (96, 143), (-5, -1), (2, 1), (-62, -122), (20, 22), (11.5, 12.5), (5.4, 5.0), 24),
    ("giro_citta", (144, 191), (3, 0), (1, 2), (-126, -70), (29, 34), (14, 16.5), (3.6, 3.4), 25),
)
M.UNICO = ("giro_unico", (0, 191), (0, 0), (0, 2), (-120, -68), (37, 36), (16, 17), (4.2, 3.6), 25)
_h = A.head(0); _d = np.array([0, math.cos(A.TILT), math.sin(A.TILT)]); _t = A.wand_top(0); _v = lambda *k: np.array(k, float)
PERCORSO = (      # fotogramma, posizione, bersaglio: bocchettone, corsa lungo il tubo, tutta la scena
    (0, _h + _v(-5.0, -7.0, .7), _h + _v(-.6, 0, .55)), (14, _h + _v(-2.6, -7.2, 1.7), _h + _v(.1, .4, 1.2)), (32, _h + _v(3.6, -3.0, 8.2), _h + _d * 8.5 + _v(0, .6, .6)),
    (47, _t + _v(5.0, -9.0, 2.6), _t + _v(1.5, 3.5, 1.0)), (63, _v(1, -17, 23), _v(-1, 18, 10)), (82, _v(0, -38, 19), _v(0, 4, 6.4)), (95, _v(-1, -39, 18.5), _v(0, 3, 6.0)))
from scipy.interpolate import Akima1DInterpolator
_f = [p[0] for p in PERCORSO]; _pos, _tgt = (Akima1DInterpolator(_f, np.array([p[i] for p in PERCORSO])) for i in (1, 2)); _posa = M.posa
def posa(r, f):
    if r[0] != "bocchettone": return _posa(r, f)
    q = min(95, max(0, f)); return M.Vector(_pos(q)), M.Vector(_tgt(q))
M.posa = posa

def attr(n, k): return n("ShaderNodeAttribute", attribute_name=k).outputs[2]

def mat_building():
    """Facciate con finestre; il tipo (0-1) sceglie vetro, pietra o mattone, il seme quali stanze sono accese."""
    m = bpy.data.materials.new("edifici"); n = N(m); g = n("ShaderNodeNewGeometry"); P = n("ShaderNodeSeparateXYZ", {0: g.outputs["Position"]}); nr = n("ShaderNodeSeparateXYZ", {0: g.outputs["True Normal"]}); seme, tipo = attr(n, "seme"), attr(n, "tipo")
    side = n.math("GREATER_THAN", n.math("ABSOLUTE", nr.outputs[0]), .5); roof = n.math("GREATER_THAN", nr.outputs[2], .5); u = n.math("ADD", n.math("MULTIPLY", P.outputs[1], side), n.math("MULTIPLY", P.outputs[0], n.math("SUBTRACT", 1.0, side))); z = P.outputs[2]
    fu, fz = n.math("MULTIPLY", u, 14.0), n.math("MULTIPLY", z, 11.0); a, b = n.math("FRACT", n.math("ADD", fu, 500)), n.math("FRACT", fz); glass = n.math("GREATER_THAN", .42, tipo)
    box = lambda v, lo, hi: n.math("MULTIPLY", n.math("GREATER_THAN", v, lo), n.math("LESS_THAN", v, hi)); wide = n.math("ADD", n.math("MULTIPLY", glass, .15), .0)
    win = n.math("MULTIPLY", n.math("MULTIPLY", n.math("GREATER_THAN", n.math("ADD", a, wide), .22), n.math("LESS_THAN", n.math("SUBTRACT", a, wide), .78)), n.math("MULTIPLY", box(b, .20, .84), n.math("SUBTRACT", 1.0, roof)))
    cell = n("ShaderNodeCombineXYZ", {0: n.math("FLOOR", n.math("ADD", fu, 500)), 1: n.math("FLOOR", fz), 2: n.math("MULTIPLY", seme, 977.0)}).outputs[0]; w = n("ShaderNodeTexWhiteNoise", {"Vector": cell}, noise_dimensions="3D"); lit = n.math("MULTIPLY", win, n.math("LESS_THAN", w.outputs[0], n.math("ADD", .015, n.math("MULTIPLY", n.math("MULTIPLY", seme, seme), .13))))
    wall = n.mix(n.ramp(tipo, .42, .44), rgb(.20, .25, .30), rgb(.62, .55, .44)); wall = n.mix(n.ramp(tipo, .66, .68), wall, rgb(.44, .20, .12)); wall = n.mix(n.ramp(tipo, .84, .86), wall, rgb(.76, .74, .70)); wall = n.mix(.22, wall, n.mix(seme, rgb(.12, .12, .13), rgb(.62, .58, .52)))
    dirt = n.noise(n("ShaderNodeMapping", {"Vector": g.outputs["Position"], "Scale": (3, 3, .5)}).outputs[0], 3, 5); wall = n.mix(n.math("MULTIPLY", n.ramp(dirt, .45, .75), .3), wall, rgb(.08, .075, .07)); wall = n.mix(n.math("MULTIPLY", roof, .75), wall, rgb(.30, .29, .275))
    soft = n.math("MULTIPLY", win, n.math("SUBTRACT", 1.0, n.math("MULTIPLY", n.ramp(n("ShaderNodeCameraData").outputs["View Distance"], 30, 60), .55)))   # da lontano le finestre si confondono con la facciata
    c = n.mix(soft, wall, n.mix(n.math("MULTIPLY", w.outputs[0], .5), rgb(.030, .050, .070), rgb(.10, .15, .19)))
    ro = n("ShaderNodeMapRange", {"Value": win, "To Min": .75, "To Max": .09}).outputs[0]; bump = n("ShaderNodeBump", {"Height": n.math("SUBTRACT", 1.0, win), "Strength": .3, "Distance": .012}).outputs[0]
    warm = n.mix(n("ShaderNodeSeparateColor", {0: w.outputs[1]}).outputs[1], rgb(1.0, .56, .22), rgb(1.0, .82, .56))
    n.out(n("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": ro, "Specular IOR Level": .6, "Normal": bump, "Emission Color": warm, "Emission Strength": n.math("MULTIPLY", lit, 1.3)}).outputs[0]); return m

def mat_ground():
    m = bpy.data.materials.new("strade"); n = N(m); P = n("ShaderNodeTexCoord").outputs["Object"]; s = n("ShaderNodeSeparateXYZ", {0: P}); x, y = s.outputs[0], s.outputs[1]; fine = n.noise(P, 5, 8, .65); c = n.mix(fine, rgb(.040, .041, .044), rgb(.085, .083, .080))
    def lane(v, w, per): f = n.math("ABSOLUTE", n.math("SUBTRACT", n.math("FRACT", n.math("ADD", n.math("DIVIDE", v, per), 100.5)), .5)); ln = n.math("LESS_THAN", f, .006 / per * 1.6); return n.math("MULTIPLY", ln, n.math("GREATER_THAN", n.math("FRACT", n.math("ADD", n.math("MULTIPLY", w, 6.0), 600)), .45))
    c = n.mix(n.math("MAXIMUM", lane(x, y, A.PX), lane(y, x, A.PY)), c, rgb(.72, .70, .62)); green = attr(n, "verde"); g = n.mix(n.ramp(n.noise(P, 2.2, 7, .65), .35, .65), rgb(.035, .085, .014), rgb(.12, .19, .035)); c = n.mix(green, c, g)
    land = n("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": .8, "Normal": n("ShaderNodeBump", {"Height": fine, "Strength": .3, "Distance": .04}).outputs[0]}).outputs[0]; rip = n("ShaderNodeBump", {"Height": n.noise(P, 9, 5), "Strength": .25, "Distance": .03}).outputs[0]
    n.out(n("ShaderNodeMixShader", {0: attr(n, "acqua"), 1: land, 2: n("ShaderNodeBsdfPrincipled", {"Base Color": rgb(.018, .050, .062), "Roughness": .08, "Normal": rip}).outputs[0]}).outputs[0]); return m

BOX = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]], float); BF = np.array([[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7], [4, 5, 6, 7]])
def boxes(name, q, mat, attrs=()):
    """Tutte le scatole (x0, x1, y0, y1, z0, z1) in un'unica mesh."""
    q = np.asarray(q, float); lo, hi = q[:, [0, 2, 4]], q[:, [1, 3, 5]]; v = lo[:, None] + BOX[None] * (hi - lo)[:, None]; f = BF[None] + 8 * np.arange(len(q))[:, None, None]
    return mesh(name, v.reshape(-1, 3), f.reshape(-1, 4), mat, [(k, np.repeat(a, 8)) for k, a in attrs], smooth=False)

def clearance(G):
    c = A.Cap(); port = np.array([A.BIN[0], A.BIN[1] - 7.0, 3.1]); t = np.linspace(0, 1, 60)[:, None]
    for f in range(0, A.FRAMES + 1, 2):
        h = A.head(f)
        for dx in (-3.6, -1.2, 1.2, 3.6): c.disc(h + [dx, 0, 0], 2.6, h[2] - .95)
        for p in np.r_[np.linspace(h + [0, 1, 1], A.wand_top(f), 14), M.hose(f, port, t)]: c.disc(p, 1.6, p[2] - 1.2)
        for r in M.RIPRESE + (M.UNICO,):
            if not r[1][0] <= f <= r[1][1]: continue
            p, b = (np.array(v) for v in M.posa(r, f)); c.disc(p, 3.0, p[2] - 2.5)
            for u in np.linspace(.04, .86, 34): q = p + (b - p) * u; c.disc(q, 1.0 + 6.5 * u, q[2] - .5 - 1.0 * u)
    return c

def city(G):
    g = np.random.default_rng(21); L, walk = A.lots(clearance(G)); W = []; K = []
    def add(x0, x1, y0, y1, z0, z1, s, t): W.append((x0, x1, y0, y1, z0, z1)); K.append((s, t))
    for x0, x1, y0, y1, h, tp in L:
        s = g.random(); t = [.15, .30, .52, .75, .93][tp if h < 2.2 else int(g.choice([0, 1, 2, 4], p=[.4, .28, .2, .12]))]; w, d = x1 - x0, y1 - y0; near = max(abs(x0), abs(y0)) < 48
        if h > 1.6 and min(w, d) > .5:   # torri a gradoni
            z = 0; k = int(g.integers(1, 4)); cuts = np.sort(g.uniform(.25, .92, k)) * h; a, b = 0., 0.
            for zz in (*cuts, h): add(x0 + a, x1 - a, y0 + b, y1 - b, z, zz, s, t); z = zz; a = min(a + w * g.uniform(.04, .11), w * .33); b = min(b + d * g.uniform(.04, .13), d * .36)
            if h > 3.6 and g.random() < .55: cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; add(cx - .10, cx + .10, cy - .10, cy + .10, h, h + .35, s, .9); add(cx - .022, cx + .022, cy - .022, cy + .022, h, h + h * g.uniform(.18, .3), s, .9)
        else: add(x0, x1, y0, y1, 0, h, s, t)
        if near:
            for _ in range(int(g.integers(1, 4))): rw, rd = g.uniform(.06, .16, 2); m = .33 * min(w, d) if h > 1.6 else .08; ax, ay = g.uniform(x0 + m, max(x0 + m + .01, x1 - m - rw)), g.uniform(y0 + m, max(y0 + m + .01, y1 - m - rd)); add(ax, ax + rw, ay, ay + rd, h - .02, h + g.uniform(.03, .10), s, .9)
    K = np.array(K); boxes("edifici", W, mat_building(), (("seme", K[:, 0]), ("tipo", K[:, 1]))); boxes("marciapiedi", [(*q, 0, .018) for q in walk], Z.mat_plain("marciapiede", (.24, .235, .225), (.36, .35, .33), 7))
    # terreno, parco, fiume
    xs = Z.spacing(-190, 190, 700, lambda x: 1 / (1 + np.maximum(0, np.abs(x) - 40) * .06)); ys = Z.spacing(-190, 190, 900, lambda y: 1 / (1 + np.maximum(0, np.abs(y) - 40) * .06)); x, y = np.meshgrid(xs, ys); z = G(x, y); rv = A.river(x); far = T.sstep(80, 90, np.hypot(x, y)); ins = lambda b: (x > b[0]) & (x < b[1]) & (y > b[2]) & (y < b[3])
    green = np.maximum(np.maximum(ins(A.PARK), ins(A.YARD)) * 1.0, far); mesh("terreno", np.stack([x, y, z], -1).reshape(-1, 3), Z.quads(len(ys), len(xs)), mat_ground(), (("verde", green.ravel()), ("acqua", (x * 0).ravel())), smooth=False)
    rx = np.linspace(-88, 88, 1200); ry_ = A.river(rx); strip = lambda name, a, b, z0, mat, at=(): mesh(name, np.stack([np.stack([rx, ry_ + v, rx * 0 + z0], -1) for v in (a, b)], 1).reshape(-1, 3), Z.quads(len(rx), 2), mat, at)
    strip("fiume", -A.RIVER_W, A.RIVER_W, .012, mat_ground(), (("acqua", np.ones(2 * len(rx))), ("verde", np.zeros(2 * len(rx))))); bank = Z.mat_plain("argine", (.30, .28, .25), (.44, .41, .37), 7)
    for sd in (-1, 1): a, b = sorted((sd * (A.RIVER_W - .02), sd * (A.RIVER_W + .30))); strip("argine", a, b, .05, bank); mesh("muro", np.stack([np.stack([rx, ry_ + sd * (A.RIVER_W - .02), rx * 0 + z_], -1) for z_ in (0, .05)], 1).reshape(-1, 3), Z.quads(len(rx), 2), bank)
    # ponti sospesi
    steel = M.mat_solid("ponte", (.42, .10, .055), .45); br = []
    for i in (-9, 3, 13):
        cx = i * A.PX; ry = float(A.river(cx)); a, b = ry - A.RIVER_W - .7, ry + A.RIVER_W + .7; br += [(cx - .20, cx + .20, a, b, .10, .17)]
        for yy in (ry - 1.35, ry + 1.35): br += [(cx + sx * .22 - .035, cx + sx * .22 + .035, yy - .05, yy + .05, -.3, 1.45) for sx in (-1, 1)] + [(cx - .22, cx + .22, yy - .035, yy + .035, zz, zz + .06) for zz in (.75, 1.3)]
        for sx in (-1, 1):
            t = np.linspace(-1, 1, 40); mid = .28 + 1.12 * np.abs(t) ** 2; mesh("cavo", *B.tube(np.stack([t * 0 + cx + sx * .22, ry + 1.35 * t, mid], -1), np.full(40, .016), 8), steel)
            for e in (-1, 1): mesh("cavo", *B.tube(np.stack([np.full(12, cx + sx * .22), ry + e * np.linspace(1.35, A.RIVER_W + .65, 12), np.linspace(1.40, .15, 12)], -1), np.full(12, .016), 8), steel)
            br += [(cx + sx * .22 - .006, cx + sx * .22 + .006, ry + 1.35 * q - .006, ry + 1.35 * q + .006, .15, .28 + 1.12 * q * q) for q in np.linspace(-.9, .9, 15)]
    boxes("ponti", br, steel)
    # alberi nei parchi e lungo il fiume
    T_ = Z.tree_meshes(); mx = next(n for n in bpy.data.materials["foglie"].node_tree.nodes if n.type == "MIX"); mx.inputs[6].default_value, mx.inputs[7].default_value = rgb(.030, .075, .016), rgb(.11, .17, .035); col = bpy.data.collections.new("alberi"); bpy.context.scene.collection.children.link(col); nt = 0
    for b, k in ((A.PARK, 420), (A.YARD, 260)):
        for _ in range(k):
            px, py = g.uniform(b[0] + .1, b[1] - .1), g.uniform(b[2] + .1, b[3] - .1)
            if T.fbm(px * .5, py * .5, 2, 3) < -.12 or (b is A.YARD and abs(px - A.BIN[0]) < 6 and abs(py - A.BIN[1]) < 8.4): continue
            Z.inst(col, "albero", T_[3], (px, py, 0), g.uniform(.20, .36), g.uniform(0, 6.3)); nt += 1
    for px in np.arange(-44, 44, .55):
        for sd in (-1, 1): Z.inst(col, "albero", T_[3], (px, float(A.river(px)) + sd * (A.RIVER_W + .17), 0), g.uniform(.16, .24), px); nt += 1
    # traffico: fari davanti, stop dietro
    def lamp(name, c, e): m = bpy.data.materials.new(name); n = N(m); n("ShaderNodeOutputMaterial", {"Surface": n("ShaderNodeEmission", {"Color": rgb(*c), "Strength": e}).outputs[0]}); return m
    body = [M.mat_solid(f"auto{i}", c, .25, 0, .6) for i, c in enumerate(((.6, .6, .6), (.05, .05, .06), (.75, .45, .03)))]; hl, tl = lamp("fari", (1, .88, .66), 14), lamp("stop", (1, .05, .02), 9); cars = []
    for mt in body:
        o = boxes("auto", [(-.022, .022, -.05, .05, .02, .05), (-.019, .019, -.03, .022, .05, .07), (-.021, .021, .05, .053, .026, .042), (-.021, .021, -.053, -.05, .03, .044)], mt); me = o.data; me.materials.append(hl); me.materials.append(tl); me.polygons.foreach_set("material_index", np.r_[np.zeros(10), np.ones(5), np.full(5, 2)].astype(np.int32)); cars.append(me); bpy.data.objects.remove(o)
    cc = bpy.data.collections.new("traffico"); bpy.context.scene.collection.children.link(cc); na = 0
    for _ in range(1500):
        ver = g.random() < .6; sd = g.choice([-1, 1]); p = g.uniform(-30, 30); sp = g.uniform(1.6, 3.4) * sd
        if ver: q = round(g.uniform(-26, 26) / A.PX) * A.PX + sd * .075; a, b, r = (q, p - sp, .0), (q, p + sp, .0), (0 if sd > 0 else math.pi); hit = [min(a[1], b[1]), max(a[1], b[1])]; bad = (A.PARK[0] < q < A.PARK[1] and hit[1] > A.PARK[2] and hit[0] < A.PARK[3]) or (hit[0] < float(A.river(q)) + A.RIVER_W + .3 and hit[1] > float(A.river(q)) - A.RIVER_W - .3)
        else: q = round(g.uniform(-20, 30) / A.PY) * A.PY - sd * .075; a, b, r = (p - sp, q, .0), (p + sp, q, .0), (-math.pi / 2 if sd > 0 else math.pi / 2); hit = [min(a[0], b[0]), max(a[0], b[0])]; bad = (A.PARK[2] < q < A.PARK[3] and hit[1] > A.PARK[0] and hit[0] < A.PARK[1]) or min(abs(q - float(A.river(v))) for v in hit) < A.RIVER_W + .6
        if bad: continue
        o = Z.inst(cc, "auto", cars[int(g.integers(3))], a, 1.25, r); na += 1
        for f, v in ((0, a), (A.FRAMES, b)): o.location = v; o.keyframe_insert("location", frame=f)
        B.linear(o)
    return len(L), nt, na

def build():
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.fps = A.FPS; s.frame_start = 0; s.frame_end = A.FRAMES - 1
    B.world(.34); bpy.data.lights["sole"].energy = 6.2; bpy.data.lights["sole"].color = (1, .70, .44); G = A.Ground(); print("CITTA edifici, alberi, auto", city(G)); M.vacuum(G); M.fog(); M.cameras(G)
    r = s.render; r.engine = "CYCLES"; r.use_persistent_data = True; r.use_motion_blur = True; r.motion_blur_shutter = .4; c = s.cycles; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.use_adaptive_sampling = True; c.adaptive_threshold = .04; c.use_light_tree = False
    c.max_bounces = 6; c.diffuse_bounces = 2; c.glossy_bounces = 3; c.volume_bounces = 2; c.volume_step_rate = 2; c.caustics_reflective = c.caustics_refractive = False; s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - High Contrast"; s.view_settings.exposure = 0

if __name__ == "__main__":
    import time
    ap = argparse.ArgumentParser(); ap.add_argument("--save", default=""); a = ap.parse_args(); t = time.time(); build(); print("SCENA", round(time.time() - t, 1), "s", flush=True)
    s = bpy.context.scene; s.render.resolution_x = 1280; s.render.resolution_y = 720; s.cycles.samples = 48
    if a.save: Path(a.save).parent.mkdir(parents=True, exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=str(Path(a.save).resolve()), compress=True)
