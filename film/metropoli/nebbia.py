"""Nebbia della metropoli: stesso risucchio di ../nebbia, piu' alta e senza colline. Volumi in data/nebbia."""
import importlib.util, sys, time
import citta as V
_s = importlib.util.spec_from_file_location("nebbia_base", V.HERE.parent / "nebbia/nebbia.py"); K = importlib.util.module_from_spec(_s); _s.loader.exec_module(K)
K.V = V; K.DIR = V.HERE / "data/nebbia"
if __name__ == "__main__": t = time.time(); K.simulate(); print(round(time.time() - t), "s", sum(p.stat().st_size for p in K.DIR.glob("*.vdb")) // 2**20, "MB")
