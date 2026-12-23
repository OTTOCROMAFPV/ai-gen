"""Un fiammifero gigante si strofina su una mesa della Monument Valley e accende l'alba."""
import argparse, importlib.util, math, sys
from pathlib import Path
import bpy, numpy as np
from mathutils import Vector
import roccia as A
T = A.T; HERE = Path(__file__).parent
for d in ("cavatappi", "zip"): sys.path.append(str(HERE.parent / d))
_s = importlib.util.spec_from_file_location("zip_scene", HERE.parent / "zip/scene.py"); Z = importlib.util.module_from_spec(_s); _s.loader.exec_module(Z)
B = Z.B; N, rgb, mesh = B.N, B.rgb, B.mesh
HAZE_N, HAZE_D = (.020, .034, .075), [.60, .36, .27]

def key(sock, fn, frames=range(A.FRAMES)):
    """Chiavi lineari su un ingresso di nodo o una proprieta' (oggetto, nome)."""
    o, p = sock if isinstance(sock, tuple) else (sock, "default_value")
    for f in frames: setattr(o, p, fn(f)); o.keyframe_insert(p, frame=f)
    B.linear(o.id_data)

def shared(name, fn):
    """Valore animato condiviso da piu' materiali."""
    g = bpy.data.node_groups.get(name)
    if not g:
        g = bpy.data.node_groups.new(name, "ShaderNodeTree"); g.interface.new_socket("v", in_out="OUTPUT", socket_type="NodeSocketFloat"); v = g.nodes.new("ShaderNodeValue"); o = g.nodes.new("NodeGroupOutput"); g.links.new(v.outputs[0], o.inputs[0]); key(v.outputs[0], fn)
    return g
def val(n, name, fn): x = n("ShaderNodeGroup"); x.node_tree = shared(name, fn); return x.outputs[0]

def out(s, sh, haze=True):
    if haze:
        d = s("ShaderNodeCameraData").outputs["View Distance"]; cam = s("ShaderNodeLightPath").outputs["Is Camera Ray"]; f = s.math("SUBTRACT", 1.0, s.math("EXPONENT", s.math("MULTIPLY", s.math("MAXIMUM", s.math("SUBTRACT", d, 28.0), 0.0), -1 / 420))); c = s.mix(val(s, "alba", A.dawn), rgb(*HAZE_N), rgb(*HAZE_D))
        sh = s("ShaderNodeMixShader", {0: s.math("MULTIPLY", s.math("MULTIPLY", f, .92), cam), 1: sh, 2: s("ShaderNodeEmission", {"Color": c}).outputs[0]}).outputs[0]
    s("ShaderNodeOutputMaterial", {"Surface": sh})
N.out = out

def sun_dir(f, el=None): e = math.radians(A.sun_el(f) if el is None else el); a = math.radians(A.SUN_AZ); return Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))

def world():
    w = bpy.data.worlds.new("cielo"); bpy.context.scene.world = w; n = N(w); P = n("ShaderNodeTexCoord").outputs["Generated"]; tex = []
    for name, lev in (("notte", .060), ("alba", .20)):
        im = bpy.data.images.load(str(HERE / f"data/{name}.hdr")); W, H = im.size; px = np.empty(W * H * 4, np.float32); im.pixels.foreach_get(px); sm = px.reshape(H, W, 4)[::4, ::4, :3]; lum = sm.mean(2); h = lum.shape[0]; j, i = np.unravel_index(lum.argmax(), lum.shape); u = (i + .5) / lum.shape[1]; el = ((j + .5) / h - .5) * 180; st = lev / np.minimum(sm[h // 2:], 4).mean()
        rot = -(u - .5) * 2 * math.pi - math.radians(A.SUN_AZ) if name == "alba" else 1.9; print("CIELO", name, "sole a", round(el, 1), "gradi, forza", round(float(st), 3)); im.pack()
        if name == "alba":
            uv = (.5 - (-(u - .5) * 2 * math.pi - .55) / (2 * math.pi)) % 1; c = sm[int(h * .505):int(h * .53), int(uv * sm.shape[1] * .97):int(uv * sm.shape[1] * .97) + 60].reshape(-1, 3).mean(0) * st; c = c * (1.0, .74, .58); HAZE_D[:] = [float(v) for v in c]; print("FOSCHIA", np.round(c, 3))
        e = n("ShaderNodeTexEnvironment", {"Vector": n("ShaderNodeMapping", {"Vector": P, "Rotation": (0, 0, rot)}).outputs[0]}); e.image = im; q = n("ShaderNodeVectorMath", {0: e.outputs[0], 1: (3, 3, 3) if name == "alba" else (40, 40, 40)}, operation="MINIMUM").outputs[0]; tex.append(n("ShaderNodeVectorMath", {0: q, "Scale": float(st)}, operation="SCALE").outputs[0])
    vo = n("ShaderNodeTexVoronoi", {"Vector": P, "Scale": 150.0}); bright = n("ShaderNodeSeparateColor", {0: vo.outputs["Color"]}).outputs[0]; stars = n.math("MULTIPLY", n.math("MULTIPLY", n.math("LESS_THAN", vo.outputs["Distance"], n.math("ADD", .03, n.math("MULTIPLY", bright, .07))), n.math("POWER", bright, 9.0)), n.math("MULTIPLY", n("ShaderNodeLightPath").outputs["Is Camera Ray"], 9.0))
    D = val(n, "alba", A.dawn); tint = lambda x, k: n("ShaderNodeVectorMath", {0: x, 1: k}, operation="MULTIPLY").outputs[0]; c = n.mix(D, n("ShaderNodeVectorMath", {0: tint(tex[0], (.42, .75, 1.45)), 1: n("ShaderNodeVectorMath", {0: (.8, .9, 1.0), "Scale": n.math("MULTIPLY", stars, n.math("SUBTRACT", 1.0, n.ramp(D, 0.0, .10)))}, operation="SCALE").outputs[0]}, operation="ADD").outputs[0], tint(tex[1], (1.12, .92, .80))); sd = n("ShaderNodeCombineXYZ")
    for k in range(3): key(sd.inputs[k], lambda f, k=k: sun_dir(f)[k])
    d = n("ShaderNodeVectorMath", {0: P, 1: sd.outputs[0]}, operation="DOT_PRODUCT").outputs["Value"]; zz = n("ShaderNodeSeparateXYZ", {0: P}).outputs[2]; g = lambda k, s: n.math("MULTIPLY", n.math("EXPONENT", n.math("MULTIPLY", n.math("SUBTRACT", d, 1.0), k)), s)
    glow = n.math("ADD", n.math("ADD", g(12.0, .42), g(220.0, 2.2)), n.math("MULTIPLY", n.ramp(d, math.cos(math.radians(1.25)), math.cos(math.radians(1.1))), 60.0)); glow = n.math("MULTIPLY", n.math("MULTIPLY", glow, n("ShaderNodeLightPath").outputs["Is Camera Ray"]), n.math("MULTIPLY", n.ramp(D, 0, .25), n.ramp(zz, -.012, .004)))
    c = n("ShaderNodeVectorMath", {0: c, 1: n("ShaderNodeVectorMath", {0: (1.0, .50, .17), "Scale": glow}, operation="SCALE").outputs[0]}, operation="ADD").outputs[0]
    n("ShaderNodeOutputWorld", {"Surface": n("ShaderNodeBackground", {"Color": c, "Strength": 1.0}).outputs[0]})
    def lamp(name, col, ang): l = bpy.data.lights.new(name, "SUN"); l.color = col; l.angle = math.radians(ang); o = bpy.data.objects.new(name, l); bpy.context.collection.objects.link(o); return o
    s = lamp("sole", (1, .56, .27), 1.0); s.rotation_mode = "QUATERNION"
    key((s, "rotation_quaternion"), lambda f: sun_dir(f, max(1.2, A.sun_el(f) + 1.5)).to_track_quat("Z", "Y")); key((s.data, "energy"), lambda f: 6.0 * float(T.sstep(DENTRO_LUCE, 165, f)))
    m = lamp("luna", (.27, .48, 1.0), .6); a, e = math.radians(200), math.radians(38); m.rotation_euler = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))).to_track_quat("Z", "Y").to_euler(); key((m.data, "energy"), lambda f: 2.8 * (1 - A.dawn(f)))
DENTRO_LUCE = A.DENTRO

# ---------- valle ----------
def strike(): f = np.linspace(A.TOCCO, A.FINE, 90); return f, np.array([A.head(v) for v in f])

def mat_rock():
    m = bpy.data.materials.new("roccia"); n = N(m); P = n("ShaderNodeTexCoord").outputs["Object"]; xyz = n("ShaderNodeSeparateXYZ", {0: P}); at = lambda k: n("ShaderNodeAttribute", attribute_name=k).outputs[2]; st = at("ripido"); z = n.math("ADD", xyz.outputs[2], n.math("MULTIPLY", n.noise(P, .35, 4), .55))
    lay = n.noise(n("ShaderNodeCombineXYZ", {0: 0.0, 1: 0.0, 2: z}).outputs[0], 3.2, 8, .7); wall = n.mix(n.ramp(lay, .30, .70), rgb(.27, .080, .036), rgb(.50, .185, .082)); streak = n.noise(n("ShaderNodeMapping", {"Vector": P, "Scale": (1.3, 1.3, .22)}).outputs[0], 1.3, 9, .7); wall = n.mix(n.math("MULTIPLY", n.ramp(streak, .50, .75), .5), wall, rgb(.075, .030, .020))
    sand = n.mix(n.ramp(n.noise(P, .22, 8, .62), .35, .65), rgb(.40, .165, .075), rgb(.25, .095, .045)); vo = n("ShaderNodeTexVoronoi", {"Vector": P, "Scale": 3.4}); q = n("ShaderNodeSeparateColor", {0: vo.outputs["Color"]}).outputs[0]; bush = n.math("MULTIPLY", n.math("LESS_THAN", vo.outputs["Distance"], n.math("MULTIPLY", q, .26)), n.math("GREATER_THAN", n.noise(P, .30, 4), n.math("ADD", .36, n.math("MULTIPLY", q, .12))))
    sand = n.mix(bush, sand, rgb(.050, .060, .028)); sand = n.mix(at("strada"), sand, rgb(.56, .30, .17)); fine = n.noise(P, 3.0, 10, .70); c = n.mix(st, sand, wall); c = n.mix(n.math("MULTIPLY", n.ramp(fine, .45, .72), .45), c, rgb(.10, .035, .018))
    # striscia lasciata dalla capocchia: brucia dove passa, poi resta nera
    g = n.math("SUBTRACT", val(n, "strofinio", lambda f: float(np.clip((f - A.TOCCO) / (A.FINE - A.TOCCO), -.2, 9))), at("corsa")); done = n.math("GREATER_THAN", g, 0.0); band = n.math("MULTIPLY", n.math("MULTIPLY", at("striscia"), n.ramp(n.noise(P, 7, 6, .7), .34, .55)), done); c = n.mix(n.math("MULTIPLY", band, .88), c, rgb(.016, .010, .010)); hot = n.math("MULTIPLY", band, n.math("EXPONENT", n.math("MULTIPLY", g, -7.0)))
    h = n.math("ADD", n.math("MULTIPLY", fine, .65), n.math("MULTIPLY", n.noise(P, 14, 8, .7), .30)); n.out(n("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": .92, "Specular IOR Level": .2, "Normal": n("ShaderNodeBump", {"Height": h, "Strength": .75, "Distance": .16}).outputs[0], "Emission Color": rgb(1, .25, .04), "Emission Strength": n.math("MULTIPLY", hot, 9.0)}).outputs[0]); return m

def road(): s = np.linspace(-1, 1, 700); return np.stack([14 + 30 * s + 4 * np.sin(s * 9), 11 + 9 * np.sin(s * 4.2 + .5) + 14 * s], 1)

def valley(G, q):
    from scipy.spatial import cKDTree
    xs = Z.spacing(-900, 900, int(1900 * q), lambda x: np.where(np.abs(x - 5) < 5, 3.0, 1 / (1 + np.maximum(0, np.abs(x - 5) - 22) * np.where(x > 0, .022, .10)))); ys = Z.spacing(-900, 900, int(1900 * q), lambda y: np.where(np.abs(y) < 4.5, 3.0, 1 / (1 + np.maximum(0, np.abs(y - 6) - 22) * np.where(y > 0, .022, .10)))); x, y = np.meshgrid(xs, ys); z, st = G(x, y); far = T.sstep(300, 420, np.hypot(x, y)); z = z * (1 - far) - 3 * far
    r = road(); d = cKDTree(r).query(np.c_[x.ravel(), y.ravel()], distance_upper_bound=2)[0]; f, p = strike(); k, i = cKDTree(p[:, :2]).query(np.c_[x.ravel(), y.ravel()], distance_upper_bound=2); i = np.minimum(i, len(p) - 1); band = np.where(k < 2, 1 - T.sstep(.18, .50, np.minimum(k, 2)), 0) * (z.ravel() > 5.4)
    mesh("valle", np.stack([x, y, z], -1).reshape(-1, 3), Z.quads(len(ys), len(xs)), mat_rock(), (("ripido", st.ravel()), ("strada", 1 - T.sstep(.05, .11, np.minimum(d, 2))), ("striscia", band), ("corsa", np.linspace(0, 1, len(p))[i])))
    # auto nella notte: fari minuscoli che danno la scala
    m = bpy.data.materials.new("fari"); n = N(m); n("ShaderNodeOutputMaterial", {"Surface": n("ShaderNodeEmission", {"Color": rgb(1, .85, .6), "Strength": 30.0}).outputs[0]}); zr = G(r[:, 0], r[:, 1])[0]
    for i0, v in ((60, .5), (170, -.4), (300, .45), (420, -.5), (560, .4)):
        o = mesh("auto", np.array([[a, b, c] for a in (-.05, .05) for b in (-.03, .03) for c in (.03, .07)]), np.array([[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [1, 5, 7, 3], [0, 2, 6, 4]]), m, smooth=False)
        def pos(f): i = i0 + v * f; return (np.interp(i, range(700), r[:, 0]), np.interp(i, range(700), r[:, 1]), np.interp(i, range(700), zr))
        key((o, "location"), pos, range(0, A.FRAMES, 12))

# ---------- fiammifero ----------
def basis(): e = A.END; u = np.cross(e, [0, 0, 1.]); u /= np.linalg.norm(u); return e, u, np.cross(u, e)

def mat_wood():
    m = bpy.data.materials.new("legno_fiammifero"); n = N(m); at = lambda k: n("ShaderNodeAttribute", attribute_name=k).outputs[2]; s = at("s"); P = n("ShaderNodeCombineXYZ", {0: s, 1: at("a"), 2: at("b")}).outputs[0]; M = lambda k: n("ShaderNodeMapping", {"Vector": P, "Scale": k}).outputs[0]
    ring = n.noise(M((.10, 1.6, 1.6)), 2.2, 6, .6); fib = n.noise(M((.55, 11, 11)), 2.4, 9, .72); pore = n.noise(M((1.6, 30, 30)), 1.5, 5, .6); c = n.mix(n.ramp(ring, .35, .65), rgb(.74, .50, .27), rgb(.60, .36, .17)); c = n.mix(n.math("MULTIPLY", n.ramp(fib, .46, .70), .55), c, rgb(.38, .20, .085)); c = n.mix(n.math("MULTIPLY", n.ramp(pore, .60, .72), .5), c, rgb(.20, .10, .045))
    dye = n.math("SUBTRACT", 1.0, n.ramp(n.math("ADD", s, n.math("MULTIPLY", n.noise(P, 1.5, 6), 1.2)), 1.3, 2.3)); c = n.mix(n.math("MULTIPLY", dye, .55), c, rgb(.42, .10, .05))
    e = n.math("SUBTRACT", val(n, "carbone", lambda f: float(np.interp(f, (0, A.ACCENDE, 90, 191), (-3, -.6, 1.3, 4.6)))), n.math("ADD", s, n.math("MULTIPLY", n.math("SUBTRACT", n.noise(P, 1.6, 7), .5), 1.7))); burnt = n.ramp(e, -.45, .25); c = n.mix(burnt, c, n.mix(fib, rgb(.008, .007, .007), rgb(.045, .038, .035))); rim = n.math("MULTIPLY", n.math("MULTIPLY", n.ramp(e, -.12, .05), n.math("SUBTRACT", 1.0, n.ramp(e, .06, .40))), n.ramp(fib, .40, .62))
    h = n.math("ADD", n.math("MULTIPLY", fib, .7), n.math("MULTIPLY", pore, .35)); n("ShaderNodeOutputMaterial", {"Surface": n("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": .62, "Subsurface Weight": .08, "Subsurface Radius": (.2, .08, .03), "Normal": n("ShaderNodeBump", {"Height": h, "Strength": .5, "Distance": .035}).outputs[0], "Emission Color": rgb(1, .22, .03), "Emission Strength": n.math("MULTIPLY", rim, 5.0)}).outputs[0]}); return m

def mat_head():
    m = bpy.data.materials.new("capocchia"); n = N(m); P = n("ShaderNodeTexCoord").outputs["Object"]; g1, g2 = n.noise(P, 9, 8, .72), n("ShaderNodeTexVoronoi", {"Vector": P, "Scale": 17.0}).outputs["Distance"]; c = n.mix(n.ramp(g1, .32, .68), rgb(.30, .010, .008), rgb(.62, .040, .022)); c = n.mix(n.math("MULTIPLY", n.ramp(g2, .38, .10), .35), c, rgb(.72, .20, .13))
    b = n.ramp(n.math("ADD", val(n, "bruciata", lambda f: float(np.interp(f, (0, A.TOCCO, A.ACCENDE, 84, 191), (-1, -1, -.55, 1.2, 1.6)))), n.math("MULTIPLY", n.math("SUBTRACT", n.noise(P, 2.2, 6), .5), 1.2)), -.1, .35); c = n.mix(b, c, n.mix(g1, rgb(.006, .005, .005), rgb(.06, .052, .050))); crack = n("ShaderNodeTexVoronoi", {"Vector": n("ShaderNodeVectorMath", {0: P, 1: n("ShaderNodeVectorMath", {0: n("ShaderNodeTexNoise", {"Vector": P, "Scale": 3.0}).outputs[1], "Scale": .35}, operation="SCALE").outputs[0]}, operation="ADD").outputs[0], "Scale": 3.6}, feature="DISTANCE_TO_EDGE").outputs["Distance"]
    hot = val(n, "brace", lambda f: float(np.interp(f, (0, A.TOCCO + 4, A.ACCENDE - 1, A.ACCENDE + 3, 90, 191), (0, 0, .25, 1, .75, .35)))); glow = n.math("ADD", n.math("MULTIPLY", n.math("MULTIPLY", n.math("SUBTRACT", 1.0, n.ramp(crack, .006, .05)), n.math("MULTIPLY", b, n.ramp(n.noise(P, 1.9, 5), .46, .66))), 4.5), n.math("MULTIPLY", n.math("MULTIPLY", n.math("SUBTRACT", 1.0, b), n.ramp(g1, .42, .66)), 4.0)); h = n.math("ADD", n.math("ADD", n.math("MULTIPLY", g1, .8), n.math("MULTIPLY", g2, -.5)), n.math("MULTIPLY", n.math("MULTIPLY", n.ramp(crack, 0, .10), b), .7))
    n("ShaderNodeOutputMaterial", {"Surface": n("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": n("ShaderNodeMapRange", {"Value": g1, "To Min": .35, "To Max": .75}).outputs[0], "Normal": n("ShaderNodeBump", {"Height": h, "Strength": .8, "Distance": .06}).outputs[0], "Emission Color": rgb(1, .26, .035), "Emission Strength": n.math("MULTIPLY", glow, hot)}).outputs[0]}); return m

def match():
    e, u, w = basis(); root = bpy.data.objects.new("fiammifero", None); bpy.context.collection.objects.link(root); s = np.r_[np.linspace(.15, 4, 160), np.linspace(4.05, A.STICK, 260)]; th = np.linspace(0, 2 * np.pi, 96, endpoint=False); S_, TH = np.meshgrid(s, th, indexing="ij"); k = 5.5
    rr = A.HALF / (np.abs(np.cos(TH)) ** k + np.abs(np.sin(TH)) ** k) ** (1 / k); rr = rr * (1 + .035 * T.fbm(S_ * .25, np.cos(TH) * 2.5, np.sin(TH) * 2.5, 4) + .014 * T.fbm(S_ * .8, np.cos(TH) * 12, np.sin(TH) * 12, 3)); a, b = rr * np.cos(TH), rr * np.sin(TH)
    v = S_[..., None] * e + a[..., None] * u + b[..., None] * w; tip = np.stack([s[-1] * e + q * (v[-1] - s[-1] * e) for q in (.96, .6, .01)]); V = np.concatenate([v, tip]); at = lambda x: np.r_[x.ravel(), np.repeat(x[-1][None], 3, 0).ravel()]
    o1 = mesh("bastoncino", V.reshape(-1, 3), T.grid_faces(len(V), 96, True), mat_wood(), (("s", at(S_)), ("a", at(a)), ("b", at(b))))
    t = np.linspace(0, 1, 220); S2, TH = np.meshgrid(-.98 + 2.75 * t, np.linspace(0, 2 * np.pi, 260, endpoint=False), indexing="ij"); x = S2; r = np.where(x < 0, A.HEAD * np.sqrt(np.clip(1 - (x / .98) ** 2, 1e-5, 1)), A.HEAD + (A.HALF * 1.16 - A.HEAD) * T.sstep(0, 1.45, x)); sq = 1 / (np.abs(np.cos(TH)) ** 5.5 + np.abs(np.sin(TH)) ** 5.5) ** (1 / 5.5); r = r * (1 + (sq - 1) * T.sstep(-.2, 1.5, x)); r = r * (1 - .30 * T.sstep(1.45, 1.77, x + .22 * T.fbm(np.cos(TH) * 1.6, np.sin(TH) * 1.6, 3, 3)))
    p = x[..., None] * e + (r * np.cos(TH))[..., None] * u + (r * np.sin(TH))[..., None] * w; r = r + np.minimum(1, r / .2) * (.075 * T.fbm(p[..., 0] * 1.7, p[..., 1] * 1.7, p[..., 2] * 1.7, 4) + .040 * T.fbm(p[..., 0] * 7, p[..., 1] * 7, p[..., 2] * 7, 4)); p = x[..., None] * e + (r * np.cos(TH))[..., None] * u + (r * np.sin(TH))[..., None] * w
    o2 = mesh("capocchia", p.reshape(-1, 3), T.grid_faces(len(p), 260, True), mat_head())
    for o in (o1, o2): o.parent = root
    key((root, "location"), A.head, range(A.FRAMES + 1)); return root

def flame(root):
    d = HERE / "data/fiamma"
    if not (d / f"fiamma_{A.FRAMES - 1:04d}.vdb").exists(): return print("fiamma assente: esegui fiamma.py")
    v = bpy.data.volumes.new("fiamma"); v.filepath = str(d / "fiamma_0000.vdb"); v.is_sequence = True; v.frame_start = 0; v.frame_offset = -1; v.frame_duration = A.FRAMES; o = bpy.data.objects.new("fiamma", v); bpy.context.collection.objects.link(o); o.parent = root
    m = bpy.data.materials.new("fiamma"); n = N(m); a = n("ShaderNodeAttribute", attribute_name="flame").outputs[2]; sm = n("ShaderNodeAttribute", attribute_name="smoke").outputs[2]; z = n("ShaderNodeSeparateXYZ", {0: n("ShaderNodeTexCoord").outputs["Object"]}).outputs[2]
    c = n.mix(n.ramp(a, .10, .55), rgb(1, .11, .0), rgb(1, .29, .006)); c = n.mix(n.ramp(a, .50, 1.05), c, rgb(1, .49, .045)); low = n.math("SUBTRACT", 1.0, n.ramp(z, -.7, .35)); c = n.mix(n.math("MULTIPLY", low, .8), c, rgb(.10, .22, 1.0)); e = n.math("MULTIPLY", n.math("POWER", a, 3.0), n.math("SUBTRACT", 2.1, n.math("MULTIPLY", low, 1.75)))
    em = n("ShaderNodeEmission", {"Color": c, "Strength": e}).outputs[0]; ab = n("ShaderNodeVolumePrincipled", {"Color": rgb(.62, .60, .60), "Density": n.math("MULTIPLY", sm, 1.1), "Density Attribute": ""}).outputs[0]; n("ShaderNodeOutputMaterial", {"Volume": n("ShaderNodeAddShader", {0: em, 1: ab}).outputs[0]}); v.materials.append(m)

def fire_light(root):
    l = bpy.data.lights.new("luce_fiamma", "POINT"); l.color = (1, .46, .15); l.shadow_soft_size = .7; o = bpy.data.objects.new("luce_fiamma", l); bpy.context.collection.objects.link(o); o.parent = root; g = np.random.default_rng(3); r = np.convolve(g.normal(size=A.FRAMES + 8), np.ones(4) / 4, "same")
    def e(f): sp = 110 * max(0, 1 + 1.2 * r[f]) * float(T.sstep(A.TOCCO, A.ACCENDE - 4, f)) * (f < A.ACCENDE); return sp + 620 * A.fire(f) ** 1.2 * (1 + .16 * r[f]) * (1 - .55 * A.dawn(f))
    key((l, "energy"), e); key((o, "location"), lambda f: (0, 0, -.25) if f < A.ACCENDE - 1 else (0, 0, 2.3)); o.location = (0, 0, 2.3)

def sparks():
    g = np.random.default_rng(12); F0 = np.r_[np.sort(A.TOCCO + 1 + (A.ACCENDE - A.TOCCO) * g.random(2200) ** .6), A.ACCENDE - 1 + 4 * g.random(1700)]; n = len(F0); d = A.head(A.ACCENDE) - A.head(A.TOCCO); d /= np.linalg.norm(d); P0 = np.array([A.head(f) for f in F0]); burst = F0 > A.ACCENDE - 1; P0[:, 2] -= np.where(burst, 0, .62); P0 += g.normal(0, .16, (n, 3)) * [1, 1, .3]
    V = d * g.uniform(-7, 9, n)[:, None] + g.normal(0, 3.2, (n, 3)); V[:, 2] = np.abs(V[:, 2]) * 1.1 + g.uniform(0, 5, n); q = g.normal(size=(n, 3)); q /= np.linalg.norm(q, axis=1)[:, None]; V[burst] = (q * g.uniform(4, 15, n)[:, None])[burst] + [0, 0, 3]; life = g.uniform(.22, .85, n) * 24; sz = .0022 + .006 * g.random(n) ** 3; fr = range(A.TOCCO, A.ACCENDE + 28); K = []
    O = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1.]]); Fa = np.array([[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]])
    for f in fr:
        t = (f - F0) / 24; on = (t >= 0) & (t * 24 < life); t = np.maximum(t, 0); dr = 1.6; c = P0 + V * ((1 - np.exp(-dr * t)) / dr)[:, None]; c[:, 2] -= 5.5 * t * t; ve = V * np.exp(-dr * t)[:, None]; ve[:, 2] -= 11 * t; sp = np.linalg.norm(ve, axis=1); a = ve / np.maximum(sp, 1e-6)[:, None]; b = np.cross(a, [.3, .5, .81]); b /= np.linalg.norm(b, axis=1)[:, None]; e = np.cross(a, b); s = sz * on * (1 - (t * 24 / life).clip(0, 1) ** 2)
        K.append(c[:, None] * np.where(on, 1, 0)[:, None, None] + np.where(on, 0, -30)[:, None, None] * np.array([0, 0, 1.]) + s[:, None, None] * (O[None, :, :1] * a[:, None] * (1 + sp * 2.4)[:, None, None] + O[None, :, 1:2] * b[:, None] + O[None, :, 2:] * e[:, None]))
    m = bpy.data.materials.new("scintille"); nn = N(m); nn("ShaderNodeOutputMaterial", {"Surface": nn("ShaderNodeEmission", {"Color": rgb(1, .42, .02), "Strength": 9.0}).outputs[0]}); o = mesh("scintille", K[0].reshape(-1, 3), (Fa[None] + 6 * np.arange(n)[:, None, None]).reshape(-1, 3), m, smooth=False); o.shape_key_add(name="b")
    for v in K[1:]: k = o.shape_key_add(name="k", from_mix=False); k.points.foreach_set("co", v.astype(np.float32).ravel())
    sk = o.data.shape_keys; sk.use_relative = False; x = [k.frame for k in sk.key_blocks]
    for k in sk.key_blocks: k.interpolation = "KEY_LINEAR"
    for f, v in zip(fr, x): sk.eval_time = v; sk.keyframe_insert("eval_time", frame=f)
    B.linear(sk); o.visible_diffuse = o.visible_shadow = False
    for f, h in ((0, True), (A.TOCCO, False), (A.ACCENDE + 27, True)): o.hide_render = h; o.keyframe_insert("hide_render", frame=f)

# ---------- telecamere ----------
def wide(f, az=(-150, -122), d=(33, 29), z=(13.5, 16.5), a=A.TAGLIO, b=A.FRAMES - 1):
    u = (f - a) / (b - a); e = u * u * (3 - 2 * u) if 0 <= u <= 1 else float(u > 1); t = math.radians(az[0] + (az[1] - az[0]) * u); q = d[0] + (d[1] - d[0]) * e; return np.array([6 + q * math.cos(t), q * math.sin(t), z[0] + (z[1] - z[0]) * e]), np.array([7.5, 1.5, 9.6])

def cameras(G):
    s = bpy.context.scene
    for name, (a, b), fn, lens, foc in (("macro_fiamma", (0, A.TAGLIO - 1), A.camera, 28, True), ("alba_larga", (A.TAGLIO, A.FRAMES - 1), wide, 27, False), ("giro_unico", (0, A.FRAMES - 1), lambda f: wide(f, (-165, -115), (31, 31), (12, 16), 0), 27, False)):
        o = bpy.data.objects.new(name, bpy.data.cameras.new(name)); s.collection.objects.link(o); c = o.data; c.lens = lens; c.clip_start = .03; c.clip_end = 4000; prev = None; low = 99
        for f in range(a - 1, b + 2):
            p, t = fn(f); low = min(low, p[2] - float(G.smooth(p[0], p[1]))); q = Vector(t - p).to_track_quat("-Z", "Y"); e = q.to_euler("XYZ", prev) if prev else q.to_euler(); o.location = p; o.rotation_euler = prev = e; o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)
        print("CAMERA", name, "altezza minima dal suolo", round(low, 2)); B.linear(o)
        if foc:
            c.dof.use_dof = True; dist = lambda f: float(np.linalg.norm(fn(f)[0] - A.head(f))); e_ = A.END
            def focus(f): p = fn(f)[0] - A.head(f); k = np.clip(p @ e_ - 3.2, 0, A.STICK); near = float(np.linalg.norm(p - k * e_)); return near + (60 - near) * float(T.sstep(92, 108, f))
            key((c.dof, "focus_distance"), focus); key((c.dof, "aperture_fstop"), lambda f: .55 + 4 * float(T.sstep(92, 112, f)))
        if name != "giro_unico": s.timeline_markers.new(name, frame=a).camera = o
    s.camera = bpy.data.objects["macro_fiamma"]

def build(q=1.0):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.fps = A.FPS; s.frame_start = 0; s.frame_end = A.FRAMES - 1; world(); G = A.Ground(); valley(G, q); r = match(); flame(r); fire_light(r); sparks(); cameras(G)
    r = s.render; r.engine = "CYCLES"; r.use_persistent_data = True; r.use_motion_blur = True; r.motion_blur_shutter = .45; c = s.cycles; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.use_adaptive_sampling = True; c.adaptive_threshold = .04; c.use_light_tree = False
    c.max_bounces = 5; c.diffuse_bounces = 2; c.glossy_bounces = 2; c.volume_bounces = 0; c.volume_step_rate = 1.5; c.caustics_reflective = c.caustics_refractive = False; s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - Punchy"; s.view_settings.exposure = .45

if __name__ == "__main__":
    import time
    ap = argparse.ArgumentParser(); ap.add_argument("--quality", type=float, default=1); ap.add_argument("--save", default=""); a = ap.parse_args(); t = time.time(); build(a.quality); print("SCENA", round(time.time() - t, 1), "s", flush=True); s = bpy.context.scene; s.render.resolution_x = 1280; s.render.resolution_y = 720; s.cycles.samples = 48
    if a.save: Path(a.save).parent.mkdir(parents=True, exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=str(Path(a.save).resolve()), compress=True)
