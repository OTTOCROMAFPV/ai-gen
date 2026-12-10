"""Shared helpers: colour transfer functions, image I/O and the web export format."""
from __future__ import annotations

import gzip
import json
from pathlib import Path

import cv2
import numpy as np

# Camera model shared with the web viewer (web/src/camera.ts).
FOCAL_35MM = 35.0          # equivalent focal length, mm (36 mm wide sensor)
CAMERA_HEIGHT = 0.86       # metres above the road


def srgb_to_linear(c: np.ndarray) -> np.ndarray:
    c = np.asarray(c, dtype=np.float64)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def linear_to_srgb(c: np.ndarray) -> np.ndarray:
    c = np.clip(np.asarray(c, dtype=np.float64), 0.0, 1.0)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055)


def read_srgb8(path: Path | str) -> np.ndarray:
    """RGB uint8 image (H, W, 3)."""
    img = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if img is None:
        raise FileNotFoundError(path)
    return cv2.cvtColor(img, cv2.COLOR_BGR2RGB)


def read_linear(path: Path | str) -> np.ndarray:
    """RGB float64 in linear light, [0, 1]."""
    return srgb_to_linear(read_srgb8(path) / 255.0)


def to_srgb8(lin: np.ndarray) -> np.ndarray:
    return np.round(linear_to_srgb(lin) * 255.0).astype(np.uint8)


def write_srgb8(path: Path | str, rgb8: np.ndarray) -> None:
    cv2.imwrite(str(path), cv2.cvtColor(rgb8, cv2.COLOR_RGB2BGR))


def write_linear(path: Path | str, lin: np.ndarray) -> None:
    write_srgb8(path, to_srgb8(lin))


def luminance(lin: np.ndarray) -> np.ndarray:
    return lin[..., 0] * 0.2126 + lin[..., 1] * 0.7152 + lin[..., 2] * 0.0722


def focal_px(width: int) -> float:
    return width * FOCAL_35MM / 36.0


def write_f16(path: Path | str, data: np.ndarray) -> dict:
    """Store an (H, W, C) float image as gzip-compressed little-endian RGBA float16.

    WebGPU has no 3-channel formats, so everything is padded to RGBA. Light layers are
    zero almost everywhere, which gzip squeezes to a few hundred KB.
    """
    h, w, c = data.shape
    rgba = np.zeros((h, w, 4), dtype=np.float16)
    rgba[..., :c] = data.astype(np.float16)
    if c < 4:
        rgba[..., 3] = 1.0
    with gzip.open(path, "wb", compresslevel=6) as f:
        f.write(rgba.astype("<f2").tobytes())
    return {"file": Path(path).name, "width": w, "height": h}


def read_f16_shape(path: Path | str, width: int, height: int) -> np.ndarray:
    with gzip.open(path, "rb") as f:
        buf = np.frombuffer(f.read(), dtype="<f2")
    return buf.reshape(height, width, 4).astype(np.float32)


def compose(P: np.ndarray, layers: list[np.ndarray], k: list[float]) -> np.ndarray:
    """Reference implementation of the viewer's display formula (no tint, no effects).

    Dimming happens in linear space: D = max(P + sum(min(k-1, 0) * L), 0).
    Brightening goes through a reversible Reinhard curve (K = 0.97) so the added light
    rolls off instead of clipping.
    """
    K = 0.97
    inv = lambda y: y / (1.0 - K * np.minimum(y, 1.0))  # display -> HDR
    fwd = lambda x: x / (1.0 + K * x)                    # HDR -> display
    D = P.copy()
    for L, ki in zip(layers, k):
        D += min(ki - 1.0, 0.0) * L
    D = np.maximum(D, 0.0)
    if all(ki <= 1.0 for ki in k):
        return D
    H = inv(D)
    invP = inv(P)
    for L, ki in zip(layers, k):
        if ki > 1.0:
            H += (ki - 1.0) * (invP - inv(np.maximum(P - L, 0.0)))
    return fwd(H)
