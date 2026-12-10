"""Split the original photo into one light layer per lamp and export everything for the viewer.

Input folder (see make_synthetic.py for the format):
    original.png, off_<id>.png, normal.png, depth_mm.png, lights.json

Steps, per light:
  1. Register the "off" image to the original with skimage phase_cross_correlation
     (upsample_factor=50). cv2.phaseCorrelate over-estimates sub-pixel shifts by ~1.7x,
     so it is not used.
  2. Every edit darkens the whole picture by 3-5 %. Estimate a per-channel gain as the
     median of pixel-wise ratios original/off, over pixels the light does not reach,
     and undo it.
  3. L = max(P - off, 0) in linear light.
  4. Remove scattered speckles (details the editor redrew): threshold the layer, label
     connected components, and drop the components whose share of the layer's energy
     is tiny.
For lights listed with "core_fix" (the far white LED street lamp, whose bright core the
editor never removed) the core is inpainted out of the "off" image before step 3.
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import cv2
import numpy as np
from scipy import ndimage
from skimage.filters import window
from skimage.registration import phase_cross_correlation

from common import (CAMERA_HEIGHT, FOCAL_35MM, compose, focal_px, luminance, read_linear, read_srgb8,
                    srgb_to_linear, to_srgb8, write_f16, write_srgb8)

# ---------------------------------------------------------------- 1. alignment

def register(ref_lin: np.ndarray, mov_lin: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Return (aligned image, shift_yx). Correlate on gamma-encoded luminance: it weighs
    the dark structure (bricks, asphalt) instead of the few blown-out lamps."""
    win = window("hann", ref_lin.shape[:2])   # stops the image border from dominating
    a = np.sqrt(luminance(ref_lin)) * win
    b = np.sqrt(luminance(mov_lin)) * win
    shift, _, _ = phase_cross_correlation(a, b, upsample_factor=50, normalization=None)
    aligned = ndimage.shift(mov_lin, (shift[0], shift[1], 0), order=3, mode="nearest")
    return np.clip(aligned, 0, None), shift

# ---------------------------------------------------------------- 2. gain

def match_gain(P: np.ndarray, O: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Median of pixel-wise ratios P/O over the pixels the light does not reach.

    A light only ever adds, so wherever it contributes the ratio P/O is above the true
    gain, and where it contributes nothing the ratio equals the gain. The unlit zone is
    therefore the low end of the ratio distribution: keep the lowest 15 % of a
    lightly blurred ratio map (blur averages out noise and redrawn detail) and take the
    per-channel median there.
    """
    blur = lambda x: cv2.GaussianBlur(x.astype(np.float32), (0, 0), 2.0)
    Pb, Ob = blur(P), blur(O)
    lp, lo = luminance(Pb), luminance(Ob)
    valid = (lp > 0.004) & (lp < 0.85) & (lo > 0.003)
    ratio = lp / np.maximum(lo, 1e-6)
    mask = valid & (ratio <= np.quantile(ratio[valid], 0.15))
    gain = np.array([np.median(Pb[..., c][mask] / np.maximum(Ob[..., c][mask], 1e-6)) for c in range(3)])
    return O * gain, gain


# ---------------------------------------------------------------- 4. speckles

def despeckle(L: np.ndarray, max_share: float = 2e-4, min_ratio: float = 0.6) -> tuple[np.ndarray, int]:
    """Remove the scattered specks that come from the editor redrawing fine detail.

    A speck is a small blob that sticks out of the layer's local level, up or down.
    For each connected component of the high-pass residual we compare two energies:
      share = |residual energy| / total layer energy   (is it negligible for the light?)
      ratio = |residual energy| / local smooth energy  (does it stick out locally?)
    Negligible-but-salient components are noise: they are replaced by the smooth level.
    Emitter cores and glints are salient too, but carry a real share of the energy.
    """
    lum = luminance(L).astype(np.float32)
    smooth = ndimage.median_filter(lum, size=9)
    resid = lum - smooth
    sigma = 1.4826 * np.median(np.abs(resid - np.median(resid))) + 1e-7
    salient = np.abs(resid) > np.maximum(4 * sigma, 0.25 * smooth)
    n, labels = cv2.connectedComponents(salient.astype(np.uint8), connectivity=8)
    if n <= 1:
        return L, 0
    idx = np.arange(n)
    e_res = ndimage.sum(np.abs(resid), labels, idx)
    e_loc = ndimage.sum(smooth, labels, idx) + 1e-7
    total = lum.sum() + 1e-7
    drop = idx[(e_res / total < max_share) & (e_res / e_loc > min_ratio)]
    drop = drop[drop != 0]
    kill = cv2.dilate(np.isin(labels, drop).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    out = L.copy()
    scale = np.where(lum > 1e-7, smooth / np.maximum(lum, 1e-7), 0.0)
    # keep the layer's local colour, bring its level back to the median-filtered one
    chroma = cv2.GaussianBlur(L.astype(np.float32), (0, 0), 3.0)
    chroma_l = np.maximum(luminance(chroma), 1e-7)[..., None]
    out[kill] = (chroma / chroma_l * smooth[..., None])[kill]
    return np.maximum(out, 0), int(len(drop))


# ---------------------------------------------------------------- LED core fix

def remove_core(P: np.ndarray, O: np.ndarray, hint_xy: tuple[float, float]) -> np.ndarray:
    """The editor erased only the LED's glow. Find the core (saturated blob present in both
    images) and inpaint it out of the "off" image so the layer contains the core too."""
    lum_p = luminance(P)
    hot = (lum_p > 0.85).astype(np.uint8)
    n, labels, stats, cent = cv2.connectedComponentsWithStats(hot)
    if n <= 1:
        return O
    idx = int(np.argmin([np.hypot(*(cent[i] - np.asarray(hint_xy))) if i else 1e9 for i in range(n)]))
    mask = cv2.dilate((labels == idx).astype(np.uint8), np.ones((7, 7), np.uint8), iterations=2)
    srgb = to_srgb8(O)
    filled = cv2.inpaint(srgb, mask, 9, cv2.INPAINT_TELEA)
    out = O.copy()
    soft = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 2.0)[..., None]
    out = out * (1 - soft) + srgb_to_linear(filled / 255.0) * soft
    return out

# ---------------------------------------------------------------- geometry & metadata

def light_anchor(L: np.ndarray, depth: np.ndarray) -> dict:
    """Where the lamp is: centroid of the brightest 0.05 % of the layer, lifted to 3D."""
    lum = luminance(L)
    h, w = lum.shape
    thr = np.quantile(lum, 0.9995)
    ys, xs = np.nonzero(lum >= thr)
    wts = lum[ys, xs]
    x, y = float((xs * wts).sum() / wts.sum()), float((ys * wts).sum() / wts.sum())
    f = focal_px(w)
    d = float(np.median(depth[ys, xs]))
    pos = [(x - w / 2) / f * d, CAMERA_HEIGHT - (y - h / 2) / f * d, d]
    # colour from the glow right around the core: the core itself is clipped to white
    core_r = max(np.sqrt(len(xs) / np.pi), 2.0)
    yy, xx = np.mgrid[0:h, 0:w]
    near = (xx - x) ** 2 + (yy - y) ** 2 < (core_r * 3 + 6) ** 2
    ring = near & (lum < thr) & (L.max(-1) < 0.95) & (lum > 0.05 * lum[near].max())
    col = L[ring].mean(0) if ring.sum() > 10 else L[ys, xs].mean(0)
    col = (col / max(col.max(), 1e-6)).tolist()
    return {"uv": [x / w, y / h], "pos": pos, "color": col, "energy": float(lum.sum() / (h * w))}


def halo_tile(L: np.ndarray, scale: int) -> np.ndarray:
    h, w, _ = L.shape
    small = cv2.resize(L.astype(np.float32), (w // scale, h // scale), interpolation=cv2.INTER_AREA)
    return cv2.GaussianBlur(small, (0, 0), small.shape[1] / 40)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", type=Path, default=Path(__file__).parent / "input")
    ap.add_argument("--out", type=Path, default=Path(__file__).parent.parent / "web" / "public" / "scene")
    ap.add_argument("--geom-scale", type=int, default=1, help="downscale depth/normal for the web")
    ap.add_argument("--halo-scale", type=int, default=8)
    args = ap.parse_args()
    inp, out = args.input, args.out
    out.mkdir(parents=True, exist_ok=True)

    lights = json.loads((inp / "lights.json").read_text())
    P = read_linear(inp / "original.png")
    h, w, _ = P.shape
    depth = cv2.imread(str(inp / "depth_mm.png"), cv2.IMREAD_UNCHANGED).astype(np.float64) / 1000.0
    depth = cv2.resize(depth, (w, h), interpolation=cv2.INTER_NEAREST) if depth.shape != (h, w) else depth
    normal = read_srgb8(inp / "normal.png") / 255.0 * 2 - 1
    normal = cv2.resize(normal, (w, h)) if normal.shape[:2] != (h, w) else normal

    layers, report = [], []
    for L in lights:
        O = read_linear(inp / f"off_{L['id']}.png")
        O, shift = register(P, O)
        O, gain = match_gain(P, O)
        if L.get("core_fix") or L["type"] == "led":
            glow = light_anchor(np.maximum(P - O, 0), depth)   # the glow did disappear: it marks the lamp
            hint = L.get("core_hint_px") or (glow["uv"][0] * w, glow["uv"][1] * h)
            O = remove_core(P, O, hint)
        layer = np.maximum(P - O, 0)
        # Blown-out pixels: P is clipped at 1 and the edit's darkening pulled O just below
        # it, so P - O would leave a ring of fake light in every lamp core. Where both are
        # (near) saturated nothing actually changed.
        layer[(P >= 0.995) & (O >= 0.93)] = 0
        # Near white the viewer's inverse Reinhard curve has a slope of up to ~1000, so when
        # a light is brightened, a faint residue of it inside another lamp's blown-out core
        # would explode into coloured rings. Light that faint cannot be told apart from the
        # noise there anyway: drop it.
        near_white = P.max(-1) >= 0.9
        layer[near_white & (luminance(layer) < 0.03)] = 0
        # Other lamps' cores are blown out in both images. Their hard edges turn any
        # residual registration error (~0.1 px) into a bright fringe: mask them out.
        other_cores = near_white & (O.max(-1) >= 0.85)
        other_cores = cv2.dilate(other_cores.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool)
        layer[other_cores] = 0
        layer, removed = despeckle(layer)
        layer = layer.astype(np.float16).astype(np.float64)  # exactly what the browser receives
        layers.append(layer)
        info = light_anchor(layer, depth)
        report.append({"id": L["id"], "shift_yx": [round(float(s), 3) for s in shift],
                       "gain_rgb": [round(float(g), 4) for g in gain], "speckles_removed": removed})
        for key, value in info.items():   # a hand-measured "pos" in lights.json wins
            L.setdefault(key, value)
        print(f"{L['id']:>10}: shift {shift.round(3)}  gain {gain.round(4)}  speckles {removed}")

    # ---- export for the viewer
    shutil.copy(inp / "original.png", out / "original.png")
    files = []
    for L, layer in zip(lights, layers):
        files.append(write_f16(out / f"layer_{L['id']}.f16z", layer)["file"])
        L["layer"] = files[-1]
    halos = np.concatenate([halo_tile(layer, args.halo_scale) for layer in layers], axis=0)  # stacked vertically
    halo_meta = write_f16(out / "halos.f16z", halos)
    s = args.geom_scale
    geom = np.concatenate([normal, depth[..., None]], -1)
    if s > 1:
        geom = cv2.resize(geom.astype(np.float32), (w // s, h // s), interpolation=cv2.INTER_NEAREST)
    geom_meta = write_f16(out / "geometry.f16z", geom)

    # offline reference renders the browser output is checked against
    write_srgb8(out / "ref_all_off.png", to_srgb8(compose(P, layers, [0.0] * len(layers))))
    k_test = [0.0, 1.6, 0.4, 1.0, 1.3, 0.7][: len(layers)]
    write_srgb8(out / "ref_mixed.png", to_srgb8(compose(P, layers, k_test)))

    scene = {
        "width": w, "height": h,
        "camera": {"focal35mm": FOCAL_35MM, "height": CAMERA_HEIGHT, "focusDistance": 6.0},
        "original": "original.png",
        "geometry": geom_meta,
        "halos": {**halo_meta, "tiles": len(layers)},
        "lights": lights,
        "testK": k_test,
    }
    (out / "scene.json").write_text(json.dumps(scene, indent=2, ensure_ascii=False))
    (inp / "separation_report.json").write_text(json.dumps(report, indent=2))

    truth = inp / "truth_nolights.png"
    if truth.exists():
        a = read_srgb8(truth).astype(int)
        b = to_srgb8(compose(P, layers, [0.0] * len(layers))).astype(int)
        d = np.abs(a - b)
        print(f"all lights off vs ground truth: mean {d.mean():.2f}/255, p99 {np.percentile(d, 99):.0f}/255")
    print(f"exported to {out}")


if __name__ == "__main__":
    main()
