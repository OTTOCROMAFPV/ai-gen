"""Rilievi dell'Engadina (lago di Silvaplana) e cielo, in data/."""
import importlib.util, sys, urllib.request
from pathlib import Path
HERE = Path(__file__).parent; sys.path.append(str(HERE.parent / "cavatappi"))
_s = importlib.util.spec_from_file_location("fetch_base", HERE.parent / "cavatappi/fetch.py"); F = importlib.util.module_from_spec(_s); _s.loader.exec_module(F)

def main():
    F.LAT, F.LON = 46.4500, 9.7950; F.D = HERE / "data"; F.D.mkdir(exist_ok=True); F.dem()
    u = "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/8k/kloofendal_48d_partly_cloudy_puresky_8k.hdr"
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=120) as r: (F.D / "sky.hdr").write_bytes(r.read())
if __name__ == "__main__": main()
