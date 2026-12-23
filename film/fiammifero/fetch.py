"""Rilievi della Monument Valley, cielo stellato e cielo dell'alba, in data/."""
import importlib.util, urllib.request
from pathlib import Path
HERE = Path(__file__).parent
_s = importlib.util.spec_from_file_location("fetch_base", HERE.parent / "cavatappi/fetch.py"); F = importlib.util.module_from_spec(_s); _s.loader.exec_module(F)

def main():
    F.LAT, F.LON = 36.9800, -110.0900; F.D = HERE / "data"; F.D.mkdir(exist_ok=True); F.dem()
    for name, sky, res in (("notte", "qwantani_night_puresky", "4k"), ("alba", "qwantani_sunrise_puresky", "4k")):
        u = f"https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/{res}/{sky}_{res}.hdr"
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=120) as r: (F.D / f"{name}.hdr").write_bytes(r.read())
if __name__ == "__main__": main()
