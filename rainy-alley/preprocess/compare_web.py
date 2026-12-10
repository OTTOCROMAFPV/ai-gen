"""Compare the browser renders saved by web/scripts/verify.mjs with the offline references."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

from common import read_srgb8

WEB = Path(__file__).parent.parent / "web"
SCENE = WEB / "public" / "scene"
OUT = WEB / "verify-out"

CASES = [
    ("web_all_on.png", SCENE / "original.png", 0, "all lights k=1 vs original"),
    ("web_all_off.png", SCENE / "ref_all_off.png", 1, "all lights off vs offline render"),
    ("web_mixed.png", SCENE / "ref_mixed.png", 1, "mixed k vs offline render"),
]


def main() -> int:
    backend = (OUT / "backend.txt").read_text() if (OUT / "backend.txt").exists() else "?"
    print(f"backend: {backend}")
    ok = True
    for web, ref, tol, label in CASES:
        a = read_srgb8(OUT / web).astype(int)
        b = read_srgb8(ref).astype(int)
        if a.shape != b.shape:
            print(f"FAIL {label}: size {a.shape} vs {b.shape}")
            ok = False
            continue
        d = np.abs(a - b)
        passed = d.max() <= tol
        ok &= passed
        print(f"{'PASS' if passed else 'FAIL'} {label}: max {d.max()}/255, "
              f"pixels off: {(d.max(-1) > 0).mean() * 100:.3f}%, beyond tolerance: {(d.max(-1) > tol).sum()}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
