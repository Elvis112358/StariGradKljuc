"""Pretvara likove iz tools/blender/hod.py u public/film/ljudi/: jedna binarna datoteka po liku i popis.

  python -I tools/film/ljudi_zapis.py <folder s npz> public/film/ljudi

Tačka zauzima 24 bajta: mjesto 3 × int16 (i jedan prazan), normala 3 × int8 i zaklonjenost, boja 3 × uint8 (korijen) i jedan prazan, 4 kosti i 4 težine.
Iza tačaka idu trouglovi (uint16 ili uint32), pa kosti za svaku sliku pokreta: 3 reda matrice, float32."""
import json
import sys
from pathlib import Path

import numpy as np

src, out = map(Path, sys.argv[1:3])
out.mkdir(parents=True, exist_ok=True)
info = {}
for p in sorted(src.glob("*.npz")):
    z = np.load(p)
    V, F, clips = z["V"], z["F"], [str(k) for k in z["klipovi"]]
    # Dvostruke tačke na šavovima se ne spajaju: svaka ima svoju normalu. Neiskorištene se izbace.
    used = np.unique(F)
    at = np.full(len(V), -1)
    at[used] = np.arange(len(used))
    F = at[F]
    q = np.zeros(len(used), dtype=[("p", "<i2", 4), ("n", "i1", 3), ("a", "u1"), ("c", "u1", 4), ("b", "u1", 4), ("w", "u1", 4)])
    size = float(np.abs(V[used]).max()) * 1.001
    q["p"][:, :3] = np.round(V[used] / size * 32767)
    n = z["N"][used]
    q["n"] = np.round(n / np.maximum(np.linalg.norm(n, axis=1), 1e-6)[:, None] * 127)
    q["a"] = np.round(np.clip(z["A"][used], 0, 1) * 255)
    q["c"][:, :3] = np.round(np.sqrt(np.clip(z["C"][used], 0, 1)) * 255)
    q["b"] = z["kost"][used]
    w = np.round(z["tezina"][used] * 255).astype(int)
    w[:, 0] += 255 - w.sum(1)
    q["w"] = w
    wide = len(used) > 65535
    tri = F.astype("<u4" if wide else "<u2").tobytes()
    tri += b"\0" * (-len(tri) % 4)
    frames = [z[f"klip_{k}"].astype("<f4") for k in clips]
    (out / f"{p.stem}.bin").write_bytes(q.tobytes() + tri + np.concatenate(frames).tobytes())
    first, list_ = 0, {}
    for k, f, t, go in zip(clips, frames, z["trajanje"], z["korak"]):
        list_[k] = {"od": first, "slika": len(f), "trajanje": round(float(t), 3), "korak": round(float(go), 3)}
        first += len(f)
    info[p.stem] = {"tacaka": len(used), "trouglova": len(F), "kostiju": len(z["imena"]), "slika": first, "mjera": round(size, 6), "klipovi": list_}
    print(p.stem, info[p.stem], round((out / f"{p.stem}.bin").stat().st_size / 1024), "KB")
(out / "ljudi.json").write_text(json.dumps(info, indent=1), "utf8")
