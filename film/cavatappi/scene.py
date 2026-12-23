"""Costruisce la scena Blender (materiali, cavatappi, rocce, luci, camera, animazione) e la salva in out/."""
import argparse, math, sys
from pathlib import Path
import bpy, numpy as np
from mathutils import Vector
import motion as M, terrain as T

SUN_AZ, SUN_EL = 18, 15  # gradi: 0 = est, 90 = nord (verso camera)
HAZE = [.6, .62, .68]
HAZE_START, HAZE_LEN = 18.0, 120  # inizio e lunghezza caratteristica della foschia
HERE = Path(__file__).parent; OUT = HERE / "out"

# ---------- nodi ----------
class N:
    def __init__(s, mat): mat.use_nodes = True; s.t = mat.node_tree; s.t.nodes.clear()
    def __call__(s, kind, _in=None, **kw):
        n = s.t.nodes.new(kind)
        for k, v in kw.items(): setattr(n, k, v)
        for k, v in (_in or {}).items():
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, n.inputs[k])
            else: n.inputs[k].default_value = v
        return n
    def math(s, op, a, b=0.0, clamp=False):
        return s("ShaderNodeMath", {0: a, 1: b}, operation=op, use_clamp=clamp).outputs[0]
    def ramp(s, x, a, b):
        return s("ShaderNodeMapRange", {"Value": x, "From Min": a, "From Max": b}, interpolation_type="SMOOTHSTEP").outputs[0]
    def mix(s, f, a, b, mode="MIX"):
        n = s("ShaderNodeMix", data_type="RGBA", blend_type=mode)
        for i, v in ((0, f), (6, a), (7, b)):
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, n.inputs[i])
            else: n.inputs[i].default_value = v
        return n.outputs[2]
    def noise(s, vec, scale, detail=6, rough=.55):
        return s("ShaderNodeTexNoise", {"Vector": vec, "Scale": scale, "Detail": detail, "Roughness": rough}).outputs[0]
    def out(s, sh, haze=True):
        if haze:  # prospettiva aerea in funzione della distanza
            d = s("ShaderNodeCameraData").outputs["View Distance"]
            cam = s("ShaderNodeLightPath").outputs["Is Camera Ray"]
            f = s.math("SUBTRACT", 1.0, s.math("EXPONENT", s.math("MULTIPLY", s.math("MAXIMUM", s.math("SUBTRACT", d, HAZE_START), 0.0), -1 / HAZE_LEN)))
            f = s.math("MULTIPLY", s.math("MULTIPLY", f, .93), cam)
            e = s("ShaderNodeEmission", {"Color": (*HAZE, 1), "Strength": 1.0}).outputs[0]
            sh = s("ShaderNodeMixShader", {0: f, 1: sh, 2: e}).outputs[0]
        s("ShaderNodeOutputMaterial", {"Surface": sh})

def rgb(*c): return (*c, 1)

def sat_image():
    d = np.load(HERE / "data/sat.npz")["rgb"]; n = d.shape[0]
    g = (np.arange(n) + .5) / n * 240 - 120; x, y = np.meshgrid(g, -g)
    h = T.Height()._dem(x, y); lum = d.mean(2)
    # le ombre fotografate dal satellite in quota diventano ghiaione illuminato
    sh = T.sstep(2150, 2300, h) * (1 - T.sstep(.10, .19, lum)); k = sh[..., None]
    d = d * (1 - k) + np.array([.30, .275, .235]) * k
    veg = 1 - T.sstep(.05, .15, lum); d = d * (1 + veg[..., None] * np.array([.9, .75, .5]))
    im = bpy.data.images.new("sat", n, n, float_buffer=True); im.colorspace_settings.name = "Linear Rec.709"
    px = np.ones((n, n, 4), np.float32); px[..., :3] = np.clip(d * .8, 0, .44)[::-1]
    im.pixels.foreach_set(px.ravel()); im.pack(); return im

def mat_rock(name, img=None, cracks=False):
    m = bpy.data.materials.new(name); n = N(m); P = n("ShaderNodeTexCoord").outputs["Object"]
    sx = n("ShaderNodeSeparateXYZ", {0: P}); z = sx.outputs[2]
    warp = n.noise(P, .7, 4)
    strata = n.noise(n("ShaderNodeCombineXYZ", {0: n.math("MULTIPLY", sx.outputs[0], .08), 1: n.math("MULTIPLY", sx.outputs[1], .08),
                     2: n.math("ADD", n.math("MULTIPLY", z, 2.6), n.math("MULTIPLY", warp, 1.4))}).outputs[0], 1.7, 6, .65)
    streak = n.noise(n("ShaderNodeMapping", {"Vector": P, "Scale": (1, 1, .10)}).outputs[0], 3.2, 7, .62)
    c = n.mix(n.math("MULTIPLY", n.ramp(strata, .34, .66), n.ramp(n.noise(P, .45, 4), .32, .60)), rgb(.40, .325, .255), rgb(.54, .465, .385))
    c = n.mix(n.math("MULTIPLY", n.ramp(streak, .50, .68), .65), c, rgb(.155, .14, .135))
    c = n.mix(n.math("MULTIPLY", n.ramp(n.noise(P, 1.1, 3), .54, .70), .55), c, rgb(.60, .38, .20))
    if img:
        uv = n("ShaderNodeMapping", {"Vector": P, "Scale": (1 / 240,) * 3, "Location": (.5, .5, 0)}).outputs[0]
        jit = n("ShaderNodeVectorMath", {0: uv, 1: n("ShaderNodeVectorMath", {0: n("ShaderNodeTexNoise", {"Vector": P, "Scale": 9.0, "Detail": 4.0}).outputs[1], 1: (.0009,) * 3}, operation="MULTIPLY").outputs[0]}, operation="ADD").outputs[0]
        s = n("ShaderNodeTexImage", {"Vector": jit}, image=img, interpolation="Cubic").outputs[0]
        fine = n("ShaderNodeMapRange", {"Value": n.noise(P, 14, 9, .68), "From Min": .3, "From Max": .7, "To Min": .45, "To Max": 1.55}).outputs[0]
        s = n.mix(1.0, s, n("ShaderNodeCombineColor", {0: fine, 1: fine, 2: fine}).outputs[0], "MULTIPLY")
        c = n.mix(n.ramp(n("ShaderNodeAttribute", attribute_name="steep").outputs[2], .25, .6), s, n.mix(n.math("MULTIPLY", n.ramp(n("ShaderNodeCameraData").outputs["View Distance"], 40, 90), .45), c, s))
    if cracks:
        pr = n("ShaderNodeValue"); pr.name = "crack"
        a = n("ShaderNodeAttribute", attribute_name="crack").outputs[2]; r = n("ShaderNodeAttribute", attribute_name="crack_r").outputs[2]
        k = n.math("MULTIPLY", a, n.ramp(n.math("SUBTRACT", n.math("ADD", n.math("MULTIPLY", pr.outputs[0], 5.5), 2.0), r), 0, .5))
        c = n.mix(k, c, rgb(.008, .006, .005))
    hgt = n.math("ADD", n.math("MULTIPLY", n.noise(P, 7, 10, .68), .8), n.math("ADD", n.math("MULTIPLY", strata, .5), n.math("MULTIPLY", streak, .4)))
    b = n("ShaderNodeBump", {"Height": hgt, "Strength": .9, "Distance": .22}).outputs[0]
    n.out(n("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": .93, "Specular IOR Level": .15, "Normal": b}).outputs[0])
    return m

def mat_steel():
    m = bpy.data.materials.new("acciaio"); n = N(m); P = n("ShaderNodeTexCoord").outputs["Object"]
    sm = n.noise(P, 1.5, 5); fi = n.noise(n("ShaderNodeMapping", {"Vector": P, "Scale": (1, 1, 6)}).outputs[0], 9, 6)
    ro = n("ShaderNodeMapRange", {"Value": n.math("ADD", n.math("MULTIPLY", sm, .6), n.math("MULTIPLY", fi, .4)), "From Min": .35, "From Max": .7, "To Min": .12, "To Max": .38}).outputs[0]
    b = n("ShaderNodeBump", {"Height": fi, "Strength": .06, "Distance": .03}).outputs[0]
    n.out(n("ShaderNodeBsdfPrincipled", {"Base Color": rgb(.66, .66, .68), "Metallic": 1.0, "Roughness": ro, "Normal": b}).outputs[0]); return m

def mat_brass():
    m = bpy.data.materials.new("ottone"); n = N(m)
    n.out(n("ShaderNodeBsdfPrincipled", {"Base Color": rgb(.78, .52, .20), "Metallic": 1.0, "Roughness": .24}).outputs[0]); return m

def mat_wood():
    m = bpy.data.materials.new("noce"); n = N(m); P = n("ShaderNodeTexCoord").outputs["Object"]
    q = n("ShaderNodeMapping", {"Vector": P, "Scale": (.16, 1, 1)}).outputs[0]
    rings = n("ShaderNodeTexWave", {"Vector": q, "Scale": 2.2, "Distortion": 5.0, "Detail": 4.0, "Detail Scale": 1.6}, bands_direction="Z").outputs[1]
    g = n.noise(n("ShaderNodeMapping", {"Vector": P, "Scale": (.5, 14, 14)}).outputs[0], 2.5, 6)
    c = n.mix(n.ramp(rings, .1, .95), rgb(.13, .046, .017), rgb(.25, .095, .034)); c = n.mix(n.math("MULTIPLY", n.ramp(g, .5, .7), .6), c, rgb(.04, .014, .006))
    b = n("ShaderNodeBump", {"Height": g, "Strength": .12, "Distance": .04}).outputs[0]
    n.out(n("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": .42, "Coat Weight": .7, "Coat Roughness": .12, "Normal": b}).outputs[0]); return m

# ---------- geometria ----------
def mesh(name, v, f, mat, attrs=(), smooth=True):
    me = bpy.data.meshes.new(name); v = np.asarray(v, np.float32); f = np.asarray(f, np.int32)
    me.vertices.add(len(v)); me.vertices.foreach_set("co", v.ravel())
    me.loops.add(f.size); me.loops.foreach_set("vertex_index", f.ravel())
    me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(0, f.size, f.shape[1], dtype=np.int32))
    for k, a in attrs:
        if a is not None: me.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", np.asarray(a, np.float32))
    me.update(calc_edges=True); me.shade_smooth() if smooth else me.shade_flat()
    me.materials.append(mat); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); return o

def tube(path, rad, ns=28):
    p = np.asarray(path, float); t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]
    u = np.zeros_like(p); a = np.array([1., 0, 0]) if abs(t[0][0]) < .9 else np.array([0, 1., 0])
    for i in range(len(p)):  # trasporto parallelo: niente torsioni
        a = a - t[i] * a.dot(t[i]); a /= np.linalg.norm(a); u[i] = a
    w = np.cross(t, u); s = np.linspace(0, 2 * np.pi, ns, endpoint=False)
    v = p[:, None] + (u[:, None] * np.cos(s)[None, :, None] + w[:, None] * np.sin(s)[None, :, None]) * np.asarray(rad)[:, None, None]
    return v.reshape(-1, 3), T.grid_faces(len(p), ns, True)

def lathe_x(prof, mat, name, ns=96):
    """Solido tornito attorno all'asse X; prof = [(x, raggio)]."""
    pr = np.array(prof, float); s = np.linspace(0, 2 * np.pi, ns, endpoint=False)
    v = np.stack([np.repeat(pr[:, :1], ns, 1), pr[:, 1:] * np.cos(s), pr[:, 1:] * np.sin(s)], -1)
    return mesh(name, v.reshape(-1, 3), T.grid_faces(len(pr), ns), mat)

HELIX_R, WIRE = .80, .165
def corkscrew():
    root = bpy.data.objects.new("cavatappi", None); bpy.context.collection.objects.link(root)
    steel, brass, wood = mat_steel(), mat_brass(), mat_wood(); hl = M.DEPTH + .9
    a = np.linspace(0, hl / M.PITCH, 900); R = HELIX_R * (.35 + .65 * T.sstep(0, .45, a)) * (1 - T.sstep(a[-1] - .45, a[-1], a))
    z = a * M.PITCH; pts = np.stack([R * np.cos(a * 2 * np.pi), R * np.sin(a * 2 * np.pi), z], -1)
    rad = WIRE * np.clip(a / .38, .02, 1) ** .8
    zs = np.linspace(hl + .05, hl + 2.1, 40)[:, None]; pts = np.concatenate([pts, np.concatenate([zs * 0, zs * 0, zs], 1)])
    rad = np.concatenate([rad, WIRE + .10 * T.sstep(hl, hl + .5, zs[:, 0])])
    for _ in range(12): pts[880:930] = (pts[879:929] + 2 * pts[880:930] + pts[881:931]) / 4
    parts = [mesh("elica", *tube(pts, rad), steel)]; top = hl + 2.35
    # manico tornito a T
    x = np.linspace(-3.5, 3.5, 240); u = np.abs(x) / 3.5
    r = .50 + .16 * np.cos(u * np.pi * 1.25) + .15 * np.exp(-((u - .84) / .13) ** 2); r *= np.sqrt(np.clip(1 - T.sstep(.93, 1.0, u) ** 2 * .96, .0009, 1))
    for g in (.27, .31, .66, .70): r -= .035 * np.exp(-((u - g) / .008) ** 2)
    parts.append(lathe_x(list(zip(x, r)), wood, "manico"))
    for sgn in (-1, 1): parts.append(lathe_x([(sgn * 3.40, .001), (sgn * 3.40, .24), (sgn * 3.52, .24), (sgn * 3.58, .17), (sgn * 3.60, .001)][::sgn], brass, f"tappo{sgn}"))
    parts.append(lathe_x([(-.34, .5), (-.34, .70), (-.30, .74), (.30, .74), (.34, .70), (.34, .5)], brass, "fascia"))
    for p in parts[1:]: p.location.z = top
    zc = np.linspace(top - 1.0, top - .5, 20); parts.append(mesh("collare", *tube(np.stack([zc * 0, zc * 0, zc], -1), .30 + .14 * T.sstep(top - .9, top - .6, zc), 48), brass))
    for p in parts: p.parent = root
    return root

def rocks(H, meta, mats, count=420, seed=3):
    """Traiettorie balistiche con rimbalzo sul terreno, cotte in fotogrammi chiave."""
    g = np.random.default_rng(seed); kinds = []
    for k in range(9):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1); o = bpy.context.object; me = o.data
        v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
        for _ in range(9):  # tagli piani: massi spigolosi
            d = g.normal(size=3); d /= np.linalg.norm(d); q = v @ d; v -= np.clip(q - g.uniform(.45, .8), 0, None)[:, None] * d
        v += .06 * T.fbm(v[:, 0] * 3 + k, v[:, 1] * 3, v[:, 2] * 3)[:, None] * v; me.vertices.foreach_set("co", (v * g.uniform(.7, 1.2, 3)).astype(np.float32).ravel())
        me.shade_flat(); me.materials.append(mats); kinds.append(me); bpy.data.objects.remove(o)
    dt = 1 / 24; tracks = []
    for i in range(count):
        late = i > count * .3; th = g.uniform(0, 2 * math.pi) if g.random() < .35 else g.normal(math.pi / 2, .8)
        size = .035 + .15 * g.random() ** 3.5
        if late:  # dal bordo del tappo durante e dopo lo strappo
            f0 = int(M.POP + g.gamma(1.6, 6)); R = float(T.rim(np.array([th]))[0]); rr = R * 1.0
            zt = float(H(np.array([rr * math.cos(th)]), np.array([rr * math.sin(th)]))[0][0])
            z0 = zt - g.uniform(0, 5) * (f0 > M.POP + 6) + M.plug_z(f0); sp = g.uniform(.5, 3.2) * math.exp(-(f0 - M.POP) / 16) + .25
            vel = [sp * math.cos(th), sp * math.sin(th), g.uniform(.5, 4.5) * math.exp(-(f0 - M.POP) / 10)]; pos = [rr * 1.02 * math.cos(th), rr * 1.02 * math.sin(th), z0]
        else:     # schegge attorno alla vite
            f0 = int(g.uniform(M.TOUCH + 1, M.SEATED - 6)); rr = g.uniform(.75, 1.05); size *= .55
            zt = float(H(np.array([rr * math.cos(th)]), np.array([rr * math.sin(th)]))[0][0]); sp = g.uniform(.6, 2.4)
            pos = [rr * math.cos(th), rr * math.sin(th), zt]; vel = [sp * math.cos(th), sp * math.sin(th), g.uniform(1, 3.4)]
        if f0 < M.FRAMES - 2: tracks.append([f0, size, np.array(pos), np.array(vel, float), g.normal(size=3) * 3, g.integers(9)])
    P = np.array([t[2] for t in tracks]); V = np.array([t[3] for t in tracks]); F0 = np.array([t[0] for t in tracks]); sz = np.array([t[1] for t in tracks])
    path = np.repeat(P[None], M.FRAMES + 1, 0)
    for f in range(1, M.FRAMES + 1):
        on = f > F0; V[on, 2] -= 5.2 * dt; P[on] += V[on] * dt  # gravita' rallentata: scala monumentale
        gz = H(P[:, 0], P[:, 1])[0]; out = np.hypot(P[:, 0], P[:, 1]) > T.rim(np.arctan2(P[:, 1], P[:, 0]))
        hit = on & (P[:, 2] < gz + sz * .5) & (out | (f < M.POP)); P[hit, 2] = gz[hit] + sz[hit] * .5
        V[hit, 2] = np.abs(V[hit, 2]) * .3; V[hit, :2] *= .72; path[f] = P
    par = bpy.data.collections.new("rocce"); bpy.context.scene.collection.children.link(par)
    for i, (f0, size, *_x, spin, kind) in enumerate(tracks):
        o = bpy.data.objects.new(f"roccia{i}", kinds[kind]); par.objects.link(o)
        for f in range(f0, M.FRAMES + 1, 2):
            o.location = path[f, i]; o.keyframe_insert("location", frame=f); o.rotation_euler = spin * (f - f0) * dt; o.keyframe_insert("rotation_euler", frame=f)
        for f, s in ((f0 - 1, 0), (f0, size)): o.scale = (s,) * 3; o.keyframe_insert("scale", frame=f)
    return len(tracks)

def linear(o):
    ad = o.animation_data
    for layer in ad.action.layers:
        for st in layer.strips:
            for bag in st.channelbags:
                for c in bag.fcurves:
                    for k in c.keyframe_points: k.interpolation = "LINEAR"

def dust():
    """Sequenza OpenVDB prodotta da dust.py."""
    d = HERE / "data/dust"
    if not (d / "dust_0000.vdb").exists(): return print("polvere assente: esegui dust.py")
    v = bpy.data.volumes.new("polvere"); v.filepath = str(d / "dust_0000.vdb"); v.is_sequence = True; v.frame_start = 0; v.frame_offset = -1; v.frame_duration = M.FRAMES
    o = bpy.data.objects.new("polvere", v); bpy.context.scene.collection.objects.link(o); m = bpy.data.materials.new("polvere"); n = N(m)
    P = n("ShaderNodeTexCoord").outputs["Object"]; a = n("ShaderNodeAttribute", attribute_name="density").outputs[2]
    t = n("ShaderNodeValue"); t.outputs[0].default_value = 0; t.outputs[0].keyframe_insert("default_value", frame=0); t.outputs[0].default_value = 2.2; t.outputs[0].keyframe_insert("default_value", frame=M.FRAMES)
    nz = n("ShaderNodeTexNoise", {"Vector": P, "W": t.outputs[0], "Scale": 1.5, "Detail": 6.0, "Roughness": .62}, noise_dimensions="4D").outputs[0]
    k = n.math("MULTIPLY", n.math("POWER", a, .8), n.math("MULTIPLY", n.ramp(nz, .38, .68), 9.0))
    vol = n("ShaderNodeVolumePrincipled", {"Color": rgb(.88, .79, .67), "Density": k, "Density Attribute": "", "Anisotropy": .25}).outputs[0]
    n("ShaderNodeOutputMaterial", {"Volume": vol}); v.materials.append(m)

def camera(meta):
    s = bpy.context.scene; cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera")); s.collection.objects.link(cam); s.camera = cam
    cam.data.lens = 34; cam.data.clip_end = 1000; cam.data.clip_start = .1
    for f in range(M.FRAMES + 1):
        u = f / M.FRAMES; e = M.smooth(0, M.FRAMES, f); az = math.radians(80 + 9 * u); d = 31 - 5.0 * M.smooth(0, M.POP, f) + 9.5 * M.smooth(M.POP - 6, M.POP + 15, f)
        p = Vector((d * math.cos(az), d * math.sin(az), 15.5 - .5 * e))
        tgt = Vector((0, 0, 11.6 - 1.7 * M.smooth(6, 72, f) + 3.0 * M.smooth(M.POP - 2, M.POP + 13, f)))
        k = .06 * math.exp(-max(0, f - M.POP) / 9) * (f >= M.POP) + .012 * M.smooth(M.SEATED, M.POP, f) * (f < M.POP) + .003
        tgt += Vector((k * math.sin(f * 1.9), 0, k * math.cos(f * 2.5)))
        cam.location = p; cam.rotation_euler = (tgt - p).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f)

def world(level=.30):
    """Cielo HDRI ruotato perche' il suo sole coincida con la luce solare; ne ricava il colore della foschia."""
    im = bpy.data.images.load(str(HERE / "data/sky.hdr")); W, Hh = im.size; px = np.empty(W * Hh * 4, np.float32); im.pixels.foreach_get(px)
    px = px.reshape(Hh, W, 4)[..., :3]; small = px[::4, ::4]; lum = small.mean(2); us = lum[lum.shape[0] // 2:].max(0); k = 41
    us = np.convolve(np.r_[us[-k:], us, us[:k]], np.ones(k) / k, "same")[k:-k].argmax() / small.shape[1]
    ths = -(us - .5) * 2 * math.pi; up = np.minimum(small[small.shape[0] // 2:], 4); st = level / up.mean()
    uv = (.5 - (ths + math.radians(265 - SUN_AZ)) / (2 * math.pi)) % 1; w = small.shape[1]
    cols = (np.arange(int((uv - .07) * w), int((uv + .07) * w)) % w); rows = slice(int(small.shape[0] * .505), int(small.shape[0] * .53))
    HAZE[:] = [float(v) for v in small[rows][:, cols].reshape(-1, 3).mean(0) * st]
    print("cielo: sole u", round(float(us), 3), "forza", round(float(st), 3), "foschia", [round(h, 3) for h in HAZE])
    w = bpy.data.worlds.new("cielo"); bpy.context.scene.world = w; w.use_nodes = True; t = w.node_tree; t.nodes.clear(); n = t.nodes.new
    co, mp, en, bg, o = n("ShaderNodeTexCoord"), n("ShaderNodeMapping"), n("ShaderNodeTexEnvironment"), n("ShaderNodeBackground"), n("ShaderNodeOutputWorld")
    mp.inputs["Rotation"].default_value[2] = ths - math.radians(SUN_AZ); en.image = im; bg.inputs[1].default_value = float(st); im.pack()
    cl = n("ShaderNodeVectorMath"); cl.operation = "MINIMUM"; cl.inputs[1].default_value = (6, 6, 6)  # il sole lo fa la lampada
    for a, b in ((co.outputs["Generated"], mp.inputs[0]), (mp.outputs[0], en.inputs[0]), (en.outputs[0], cl.inputs[0]), (cl.outputs[0], bg.inputs[0]), (bg.outputs[0], o.inputs[0])): t.links.new(a, b)
    l = bpy.data.lights.new("sole", "SUN"); l.energy = 8.2; l.angle = math.radians(.6); l.color = (1, .72, .46)
    s = bpy.data.objects.new("sole", l); bpy.context.collection.objects.link(s); a, e = math.radians(SUN_AZ), math.radians(SUN_EL)
    s.rotation_euler = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))).to_track_quat("Z", "Y").to_euler()

def build(quality=1.0, with_rocks=True):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene
    s.render.fps = M.FPS; s.frame_start = 0; s.frame_end = M.FRAMES - 1
    world(); H = T.Height(); b = T.build(int(2600 * quality), int(950 * quality), H); meta = b.pop("meta"); img = sat_image()
    ground, inner = mat_rock("terreno", img, True), mat_rock("parete")
    ob = {k: mesh(k, v, f, ground if k in ("ground", "top") else inner, (("steep", st), ("crack", c), ("crack_r", r))) for k, (v, f, st, c, r) in b.items()}
    cork = bpy.data.objects.new("tappo_monte", None); s.collection.objects.link(cork)
    ob["side"].parent = ob["top"].parent = cork; scr = corkscrew(); val = ground.node_tree.nodes["crack"].outputs[0]
    for f in range(M.FRAMES + 1):
        z = M.plug_z(f); tx, ty = M.tremble(f)
        cork.location = (tx, ty, z); cork.keyframe_insert("location", frame=f)
        scr.location = (tx, ty, meta["summit"] - M.penetration(f) + z); scr.rotation_euler = (0, 0, M.screw_angle(f) + .25)
        scr.keyframe_insert("location", frame=f); scr.keyframe_insert("rotation_euler", frame=f)
        val.default_value = M.crack(f); val.keyframe_insert("default_value", frame=f)
    linear(cork); linear(scr); camera(meta)
    dust()
    if with_rocks: meta["rocks"] = rocks(H, meta, inner)
    r = s.render; r.engine = "CYCLES"; r.use_persistent_data = True; r.use_motion_blur = True; r.motion_blur_shutter = .5
    c = s.cycles; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.use_adaptive_sampling = True; c.adaptive_threshold = .04
    c.max_bounces = 5; c.diffuse_bounces = 2; c.glossy_bounces = 3; c.volume_bounces = 1; c.volume_step_rate = 2.0; c.caustics_reflective = c.caustics_refractive = False
    s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - Medium High Contrast"
    return meta

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--quality", type=float, default=1); ap.add_argument("--frames", default="")
    ap.add_argument("--width", type=int, default=1280); ap.add_argument("--samples", type=int, default=48); ap.add_argument("--save", default=""); ap.add_argument("--out", default=str(OUT / "still"))
    a = ap.parse_args(); print("META", build(a.quality), flush=True); s = bpy.context.scene
    s.render.resolution_x = a.width; s.render.resolution_y = a.width * 9 // 16; s.cycles.samples = a.samples
    if a.save: Path(a.save).parent.mkdir(parents=True, exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=str(Path(a.save).resolve()), compress=True)
    import time
    for f in filter(None, a.frames.split(",")):
        t = time.time(); s.frame_set(int(f)); s.render.filepath = f"{a.out}_{int(f):04d}.png"; bpy.ops.render.render(write_still=True); print("FRAME", f, round(time.time() - t, 1), "s", flush=True)
