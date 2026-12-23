"""Da eseguire in Blender (scheda Scripting, tasto play), dopo aver salvato il .blend in una cartella.
Estrae accanto al .blend la sequenza VDB contenuta nel file, sceglie la GPU e avvia il render dell'mp4."""
import io, tarfile
from pathlib import Path
import bpy


def prepara():
    if not bpy.data.filepath: raise RuntimeError("Salva prima il file .blend in una cartella")
    base = Path(bpy.data.filepath).parent; s = bpy.context.scene; nome = s["volume_cartella"]
    dati = bytes(bpy.data.images["sequenza_vdb"].packed_file.data)
    with tarfile.open(fileobj=io.BytesIO(dati)) as t:
        for m in t.getmembers():
            p = base / nome / Path(m.name).name
            if not p.exists() or p.stat().st_size != m.size:
                p.parent.mkdir(exist_ok=True); p.write_bytes(t.extractfile(m).read())
    for v in bpy.data.volumes:
        v.filepath = f"//{nome}/{Path(v.filepath.replace(chr(92), '/')).name}"; v.grids.load()
        print("VOLUME", v.name, v.grids.is_loaded, v.grids.error_message)
    pref = bpy.context.preferences.addons["cycles"].preferences; s.cycles.device = "CPU"
    for k in ("METAL", "OPTIX", "CUDA", "HIP", "ONEAPI"):
        try: pref.compute_device_type = k
        except TypeError: continue
        pref.get_devices()
        if any(d.type == k for d in pref.devices):
            for d in pref.devices: d.use = d.type == k
            s.cycles.device = "GPU"; break
    print("DISPOSITIVO", s.cycles.device, pref.compute_device_type); s.frame_set(s.frame_current)


prepara()
if not bpy.app.background: bpy.ops.render.render("INVOKE_DEFAULT", animation=True)
