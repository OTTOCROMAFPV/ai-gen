"""Rilievi del ghiacciaio dell'Aletsch (Konkordiaplatz) e cielo, in data/."""
import importlib.util, sys, urllib.request
from pathlib import Path
HERE = Path(__file__).parent; sys.path.append(str(HERE.parent / "cavatappi"))
_s = importlib.util.spec_from_file_location("fetch_base", HERE.parent / "cavatappi/fetch.py"); F = importlib.util.module_from_spec(_s); _s.loader.exec_module(F)

def main():
    F.LAT, F.LON = 46.5010, 8.0350; F.D = HERE / "data"; F.D.mkdir(exist_ok=True); F.dem()
    u = "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/8k/kloofendal_43d_clear_puresky_8k.hdr"
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=120) as r: (F.D / "sky.hdr").write_bytes(r.read())
if __name__ == "__main__": main()
