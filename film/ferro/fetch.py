"""Rilievi di Capri e cielo di giorno, in data/."""
import importlib.util, urllib.request
from pathlib import Path
HERE = Path(__file__).parent
_s = importlib.util.spec_from_file_location("fetch_base", HERE.parent / "cavatappi/fetch.py"); F = importlib.util.module_from_spec(_s); _s.loader.exec_module(F)

def main():
    F.LAT, F.LON = 40.5480, 14.2350; F.D = HERE / "data"; F.D.mkdir(exist_ok=True); F.dem()
    u = "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/4k/kloofendal_48d_partly_cloudy_puresky_4k.hdr"
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=120) as r: (F.D / "sky.hdr").write_bytes(r.read())
if __name__ == "__main__": main()
