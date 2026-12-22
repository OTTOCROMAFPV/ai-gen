"""Rende la sequenza dal .blend salvato, saltando i fotogrammi gia' fatti, e monta l'mp4.
python render.py out/cavatappi.blend --width 1920 --samples 96 [--gpu]"""
import argparse, subprocess, sys, time
from pathlib import Path
import bpy

ap = argparse.ArgumentParser(); ap.add_argument("blend"); ap.add_argument("--width", type=int, default=1280); ap.add_argument("--samples", type=int, default=48)
ap.add_argument("--out", default="out/frames"); ap.add_argument("--step", type=int, default=1); ap.add_argument("--gpu", action="store_true"); ap.add_argument("--fast", action="store_true")
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None)
out = Path(a.out).resolve(); out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(Path(a.blend).resolve())); s = bpy.context.scene
s.render.resolution_x = a.width; s.render.resolution_y = a.width * 9 // 16; s.cycles.samples = a.samples
if a.fast: s.render.use_motion_blur = False; s.cycles.max_bounces = 2; s.cycles.volume_step_rate = 5
if a.gpu:
    p = bpy.context.preferences.addons["cycles"].preferences
    for k in ("OPTIX", "CUDA", "METAL", "HIP", "ONEAPI"):
        try: p.compute_device_type = k
        except TypeError: continue
        p.get_devices()
        if any(d.type == k for d in p.devices):
            for d in p.devices: d.use = d.type == k
            s.cycles.device = "GPU"; print("GPU:", k); break
    else: sys.exit("nessuna GPU trovata")
for f in range(s.frame_start, s.frame_end + 1, a.step):
    q = out / f"{f:04d}.png"
    if q.exists(): continue
    t = time.time(); s.frame_set(f); s.render.filepath = str(out / "tmp.png"); bpy.ops.render.render(write_still=True)
    (out / "tmp.png").replace(q); print("FRAME", f, round(time.time() - t, 1), "s", flush=True)
subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(s.render.fps / a.step), "-pattern_type", "glob", "-i", str(out / "[0-9]*.png"),
                "-c:v", "libx264", "-crf", "15", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out) + ".mp4"], check=True); print("FATTO")
