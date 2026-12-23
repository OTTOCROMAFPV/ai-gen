"""Rilievi della Val d'Orcia e cielo dell'alba, in data/."""
import importlib.util, sys, urllib.request
from pathlib import Path
HERE = Path(__file__).parent; sys.path.append(str(HERE.parent / "cavatappi"))
_s = importlib.util.spec_from_file_location("fetch_base", HERE.parent / "cavatappi/fetch.py"); F = importlib.util.module_from_spec(_s); _s.loader.exec_module(F)

def main():
    F.LAT, F.LON = 43.0560, 11.6250; F.D = HERE / "data"; F.D.mkdir(exist_ok=True); F.dem()
    u = "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/8k/kloppenheim_06_puresky_8k.hdr"
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=120) as r: (F.D / "sky.hdr").write_bytes(r.read())
if __name__ == "__main__": main()
