"""Crea un .blend unico per il Mac: python mac_pacco.py scena.blend cartella_vdb uscita.blend"""
import io, sys, tarfile
from pathlib import Path
import bpy
src, vdb, dst = (Path(x).resolve() for x in sys.argv[1:4])
bpy.ops.wm.open_mainfile(filepath=str(src)); s = bpy.context.scene
b = io.BytesIO()
with tarfile.open(fileobj=b, mode="w") as t:
    for p in sorted(vdb.glob("*.vdb")): t.add(p, arcname=p.name)
im = bpy.data.images.new("sequenza_vdb", 1, 1); im.pack(data=b.getvalue(), data_len=b.tell()); im.use_fake_user = True
s["volume_cartella"] = vdb.name
s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 1280, 720, 100; s.cycles.samples = 48; s.frame_set(0)
r = s.render; r.image_settings.media_type = "VIDEO"; r.ffmpeg.format = "MPEG4"; r.ffmpeg.codec = "H264"; r.ffmpeg.constant_rate_factor = "HIGH"
r.filepath = f"//{dst.stem}.mp4"; r.use_file_extension = False
x = bpy.data.texts.new("AVVIA_RENDER"); x.write((Path(__file__).parent / "mac_avvia.py").read_text()); x.use_fake_user = True
bpy.ops.wm.save_as_mainfile(filepath=str(dst), compress=True, copy=True); print("PACCO", dst, dst.stat().st_size // 2**20, "MB")
