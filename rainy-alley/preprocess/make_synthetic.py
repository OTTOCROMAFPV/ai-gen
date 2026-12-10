"""Generate a synthetic stand-in for the Nano Banana material.

It writes the same files you would collect from Gemini, so the whole pipeline can run
without them:

    original.png            the alley with all lights on
    off_<id>.png            one per light, that light switched off
    normal.png              camera-space normals (RGB = n * 0.5 + 0.5, +Z towards camera)
    depth_mm.png            16-bit z-depth in millimetres
    lights.json             names and types of the lights (you write this by hand)
    truth_nolights.png      ground truth with every light off (only the synthetic set has it)

and it imitates the defects of image editing: every "off" image is shifted by a
sub-pixel amount, 3-5 % darker overall, has small regenerated speckles, and the far
white LED keeps its bright core (only its halo disappears).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from scipy import ndimage

from common import CAMERA_HEIGHT, focal_px, to_srgb8, write_srgb8

LIGHTS = [
    # id, name, type, world position (x right, y up, z forward), colour, power, emitter radius
    dict(id="wall_lamp", name="Lanterna a muro", type="incandescent", pos=(-1.62, 2.2, 6.5), color=(1.0, 0.60, 0.30), power=3.0, radius=0.09),
    dict(id="sodium", name="Lampione al sodio", type="sodium", pos=(1.75, 3.6, 13.0), color=(1.0, 0.52, 0.14), power=16.0, radius=0.14, reach=13.0),
    dict(id="tube", name="Neon a tubo", type="fluorescent", pos=(-1.68, 2.1, 16.0), color=(0.78, 0.95, 1.0), power=5.0, radius=0.10),
    dict(id="sign", name="Insegna", type="sign", pos=(1.88, 2.7, 8.0), color=(1.0, 0.16, 0.42), power=3.5, radius=0.16),
    dict(id="led", name="Lampione LED lontano", type="led", pos=(0.35, 5.6, 30.0), color=(0.92, 0.96, 1.0), power=45.0, radius=0.18, reach=16.0),
    dict(id="window", name="Finestra", type="incandescent", pos=(-1.72, 3.4, 10.0), color=(1.0, 0.74, 0.42), power=2.5, radius=0.22, reach=7.0),
]

WALL_L, WALL_R, BACK_Z, ROOF = -1.8, 2.0, 38.0, 7.5


def value_noise(x: np.ndarray, y: np.ndarray, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    grid = rng.random((257, 257))
    xi, yi = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - xi, y - yi
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    g = lambda a, b: grid[a % 257, b % 257]
    return (g(xi, yi) * (1 - fx) * (1 - fy) + g(xi + 1, yi) * fx * (1 - fy)
            + g(xi, yi + 1) * (1 - fx) * fy + g(xi + 1, yi + 1) * fx * fy)


def build_geometry(w: int, h: int):
    f = focal_px(w)
    px, py = np.meshgrid(np.arange(w) + 0.5, np.arange(h) + 0.5)
    dx, dy = (px - w / 2) / f, -(py - h / 2) / f      # ray direction with z = 1
    t = np.full((h, w), BACK_Z)                       # t == z-depth because dir.z == 1
    surf = np.zeros((h, w), dtype=np.int8)            # 0 back wall, 1 ground, 2 left, 3 right, 4 sky
    with np.errstate(divide="ignore", invalid="ignore"):
        for sid, tt in ((1, np.where(dy < 0, CAMERA_HEIGHT / -dy, np.inf)),
                        (2, np.where(dx < 0, WALL_L / dx, np.inf)),
                        (3, np.where(dx > 0, WALL_R / dx, np.inf))):
            hit = tt < t
            t, surf = np.where(hit, tt, t), np.where(hit, sid, surf)
    X, Y, Z = dx * t, CAMERA_HEIGHT + dy * t, t
    sky = Y > ROOF
    t = np.where(sky, 80.0, t)
    surf = np.where(sky, 4, surf)
    X, Y, Z = dx * t, CAMERA_HEIGHT + dy * t, t
    n = np.zeros((h, w, 3))
    n[surf == 0] = (0, 0, -1)
    n[surf == 1] = (0, 1, 0)
    n[surf == 2] = (1, 0, 0)
    n[surf == 3] = (-1, 0, 0)
    n[surf == 4] = (0, 0, -1)
    return dict(X=X, Y=Y, Z=Z, depth=t, surf=surf, n=n, dx=dx, dy=dy, f=f)


def build_material(g):
    X, Y, Z, surf = g["X"], g["Y"], g["Z"], g["surf"]
    h, w = surf.shape
    albedo = np.zeros((h, w, 3))
    rough = np.full((h, w), 0.7)
    # Brick walls: 0.22 x 0.07 m courses with mortar and per-brick tint.
    u = np.where(surf == 0, X, Z)
    row = np.floor(Y / 0.075)
    col = np.floor(u / 0.23 + 0.5 * (row % 2))
    rnd = np.sin(row * 12.9898 + col * 78.233) * 43758.5453
    rnd = rnd - np.floor(rnd)
    mortar = (((Y / 0.075) % 1) < 0.12) | (((u / 0.23 + 0.5 * (row % 2)) % 1) < 0.05)
    brick = np.stack([0.30 + 0.12 * rnd, 0.14 + 0.05 * rnd, 0.10 + 0.04 * rnd], -1)
    wall = np.where(mortar[..., None], 0.22, brick)
    grime = value_noise(u * 1.3, Y * 1.3, 3)[..., None] * 0.5 + 0.5
    wall = wall * grime
    albedo[surf >= 2] = wall[surf >= 2]
    albedo[surf == 0] = wall[surf == 0] * 0.9
    # Wet asphalt with puddles.
    asph = 0.05 + 0.04 * value_noise(X * 9, Z * 9, 5)
    puddle = value_noise(X * 0.9 + 3, Z * 0.45, 9) > 0.55
    ground = surf == 1
    albedo[ground] = (np.stack([asph, asph, asph * 1.05], -1))[ground]
    rough[ground] = np.where(puddle, 0.04, 0.09)[ground]
    albedo[surf == 4] = 0.0
    return albedo, rough


def ggx_spec(n, l, v, rough, f0=0.02):
    hvec = l + v
    hvec /= np.linalg.norm(hvec, axis=-1, keepdims=True) + 1e-9
    nh = np.clip((n * hvec).sum(-1), 0, 1)
    nl = np.clip((n * l).sum(-1), 0, 1)
    nv = np.clip((n * v).sum(-1), 1e-4, 1)
    a2 = (rough ** 2) ** 2
    d = a2 / (np.pi * (nh * nh * (a2 - 1) + 1) ** 2)
    k = rough ** 2 / 2
    gs = (nl / (nl * (1 - k) + k)) * (nv / (nv * (1 - k) + k))
    vh = np.clip((v * hvec).sum(-1), 0, 1)
    fr = f0 + (1 - f0) * (1 - vh) ** 5
    return d * gs * fr / (4 * nv + 1e-4)


def light_contribution(g, albedo, rough, light, part="all"):
    """Linear radiance added by one light. part: 'all' | 'surface' | 'core'."""
    h, w = g["surf"].shape
    P = np.stack([g["X"], g["Y"], g["Z"]], -1)
    n = g["n"].copy()
    lp = np.array(light["pos"])
    col = np.array(light["color"])
    out = np.zeros((h, w, 3))
    if part in ("all", "surface"):
        d = lp - P
        dist2 = (d * d).sum(-1)
        l = d / np.sqrt(dist2)[..., None]
        v = np.array([0, CAMERA_HEIGHT, 0]) - P
        v /= np.linalg.norm(v, axis=-1, keepdims=True)
        nl = np.clip((n * l).sum(-1), 0, 1)
        # lamps hang on the walls: give them a soft cone so they don't light their own wall flatly
        diff = albedo * nl[..., None] / np.pi
        spec = ggx_spec(n, l, v, rough)[..., None] * (g["surf"] == 1)[..., None]
        # fixtures are shaded: windowed inverse-square falloff with a finite reach
        reach = light.get("reach", 9.0)
        window = np.clip(1 - (dist2 / reach ** 2) ** 2, 0, 1) ** 2
        # (a puddle mirrors the lamp itself, so the reach limit only applies to diffuse light)
        out += (diff * window[..., None] + spec) * col * light["power"] / np.maximum(dist2, 0.05)[..., None]
        out[g["surf"] == 4] = 0
    # Emitter as seen by the camera, plus a soft atmospheric halo.
    f = g["f"]
    cx, cy = w / 2 + lp[0] / lp[2] * f, h / 2 - (lp[1] - CAMERA_HEIGHT) / lp[2] * f
    yy, xx = np.mgrid[0:h, 0:w] + 0.5
    r = np.hypot(xx - cx, yy - cy)
    rad_px = light["radius"] / lp[2] * f
    core = np.clip(1.5 - r / max(rad_px, 0.8), 0, 1)
    if part in ("all", "core"):
        out += core[..., None] * col / col.max() * 12.0
    if part in ("all", "surface"):
        halo_r = rad_px * 6 + 6
        out += np.exp(-(r / halo_r) ** 2)[..., None] * col * light["power"] * 0.0016
    return out


def ambient(g, albedo):
    sky = np.array([0.010, 0.013, 0.022])
    a = albedo * sky * 2.0
    a[g["surf"] == 4] = sky * 1.4
    return a


def edit_artifacts(lin: np.ndarray, rng: np.random.Generator, darken: float, speckles: int) -> np.ndarray:
    """What an image editor does to a picture it 'only changed a little'."""
    h, w, _ = lin.shape
    shift = rng.uniform(-1.4, 1.4, size=2)
    out = ndimage.shift(lin, (shift[0], shift[1], 0), order=3, mode="nearest")
    out *= 1.0 - darken
    # regenerated micro-detail: small blobs a bit brighter or darker
    mask = np.zeros((h, w), np.float32)
    for _ in range(speckles):
        x, y = rng.integers(0, w), rng.integers(0, h)
        cv2.circle(mask, (int(x), int(y)), int(rng.integers(1, 4)), float(rng.choice([-1, 1]) * rng.uniform(0.15, 0.5)), -1)
    mask = cv2.GaussianBlur(mask, (0, 0), 0.8)
    out *= 1.0 + mask[..., None]
    return out, shift


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=Path(__file__).parent / "input")
    ap.add_argument("--width", type=int, default=1360)
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()
    w, h = args.width, round(args.width * 1530 / 2720)
    args.out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(args.seed)

    g = build_geometry(w, h)
    albedo, rough = build_material(g)
    amb = ambient(g, albedo)
    contrib = [light_contribution(g, albedo, rough, L) for L in LIGHTS]
    original = amb + sum(contrib)
    noise = lambda: rng.normal(0, 0.0004, original.shape)
    write_srgb8(args.out / "original.png", to_srgb8(original))
    write_srgb8(args.out / "truth_nolights.png", to_srgb8(amb))

    shifts = {}
    for i, L in enumerate(LIGHTS):
        others = amb + sum(c for j, c in enumerate(contrib) if j != i)
        if L["type"] == "led":
            # the editor only ever removes the LED's glow; its bright core stays
            others = others + light_contribution(g, albedo, rough, L, part="core")
        edited, shift = edit_artifacts(np.clip(others, 0, 1), rng, rng.uniform(0.03, 0.05), 260)
        shifts[L["id"]] = shift.tolist()
        write_srgb8(args.out / f"off_{L['id']}.png", to_srgb8(edited + noise()))

    ncam = g["n"] * np.array([1, 1, -1])
    write_srgb8(args.out / "normal.png", np.round((ncam * 0.5 + 0.5) * 255).astype(np.uint8))
    cv2.imwrite(str(args.out / "depth_mm.png"), np.clip(g["depth"] * 1000, 0, 65535).astype(np.uint16))
    meta = [{k: L[k] for k in ("id", "name", "type")} for L in LIGHTS]
    (args.out / "lights.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False))
    (args.out / "synthetic_truth.json").write_text(json.dumps(
        {"shifts_yx": shifts, "lights": LIGHTS}, indent=2, ensure_ascii=False))
    print(f"wrote synthetic set {w}x{h} to {args.out}")


if __name__ == "__main__":
    main()
