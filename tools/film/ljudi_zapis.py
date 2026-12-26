"""Pretvara likove iz tools/blender/hod.py u public/film/ljudi/: po liku laka mreža za daljinu, detaljna za blizinu i popis.

  python -I tools/film/ljudi_zapis.py <folder s npz> <folder sa slikama> public/film/ljudi

Tačka zauzima 24 bajta: mjesto 3 × int16 (i jedan prazan), normala 3 × int8 i zaklonjenost, boja 3 × uint8 (korijen) i oznaka tkanine, 4 kosti i 4 težine.
Iza tačaka idu trouglovi (uint16 ili uint32), pa kosti za svaku sliku pokreta: 3 reda matrice, float32.
<ime>-blizu.bin nema kosti, a uz svaku tačku ima i mjesto na slici tkanja (2 × uint16); trouglovi su poredani po materijalu."""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

src, pics, out = map(Path, sys.argv[1:4])
out.mkdir(parents=True, exist_ok=True)
info, mats = {}, set()


def write(z, end=""):
    V, F = z["V" + end], z["F" + end]
    kind = z["K" + end][F[:, 0]]
    order = np.argsort(kind, kind="stable")
    F, kind = F[order], kind[order]
    # Dvostruke tačke na šavovima se ne spajaju: svaka ima svoju normalu. Neiskorištene se izbace.
    used = np.unique(F)
    at = np.full(len(V), -1)
    at[used] = np.arange(len(used))
    F = at[F]
    q = np.zeros(len(used), dtype=[("p", "<i2", 4), ("n", "i1", 3), ("a", "u1"), ("c", "u1", 4), ("b", "u1", 4), ("w", "u1", 4)] + ([("u", "<u2", 2)] if end else []))
    size = float(np.abs(V[used]).max()) * 1.001
    q["p"][:, :3] = np.round(V[used] / size * 32767)
    n = z["N" + end][used]
    q["n"] = np.round(n / np.maximum(np.linalg.norm(n, axis=1), 1e-6)[:, None] * 127)
    q["a"] = np.round(np.clip(z["A" + end][used], 0, 1) * 255)
    q["c"][:, :3] = np.round(np.sqrt(np.clip(z["C" + end][used], 0, 1)) * 255)
    cloth = np.array([str(m) in ("lan", "vuna", "barsun") for m in z["mats" + end]])
    q["c"][:, 3] = cloth[z["K" + end][used]] * 255  # samo tkanina mijenja boju kad se isti lik ponovi
    q["b"] = z["kost" + end][used]
    w = np.round(z["tezina" + end][used] * 255).astype(int)
    w[:, 0] += 255 - w.sum(1)
    q["w"] = w
    item = {"tacaka": len(used), "trouglova": len(F), "mjera": round(size, 6)}
    if end:
        names, uv, k = [str(m) for m in z["mats" + end]], z["U" + end][used], z["K" + end][used]
        item["dijelovi"] = []
        for i, name in enumerate(names):
            t = np.flatnonzero(kind == i)
            if not len(t):
                continue
            most = max(1., float(uv[k == i].max()))
            q["u"][k == i] = np.round(np.clip(uv[k == i], 0, None) / most * 65535)
            item["dijelovi"].append([name, int(t[0]), len(t), round(most, 5)])
            mats.add(name)
    tri = F.astype("<u4" if len(used) > 65535 else "<u2").tobytes()
    return item, q.tobytes() + tri + b"\0" * (-len(tri) % 4)


def neck(z):
    """Gdje se glava okreće: sredina prelaza između vrata i glave, i broj kosti glave."""
    head = [str(k) for k in z["imena"]].index("head")
    w = np.where(z["kost"] == head, z["tezina"], 0).sum(1)
    mid = z["V"][(w > .25) & (w < .75)]
    return [*(round(float(v), 4) for v in (mid.min(0) + mid.max(0)) / 2), head]


for p in sorted(src.glob("*.npz")):
    z = np.load(p)
    clips = [str(k) for k in z["klipovi"]]
    frames = [z[f"klip_{k}"].astype("<f4") for k in clips]
    item, data = write(z)
    (out / f"{p.stem}.bin").write_bytes(data + np.concatenate(frames).tobytes())
    first, list_ = 0, {}
    for k, f, t, go in zip(clips, frames, z["trajanje"], z["korak"]):
        list_[k] = {"od": first, "slika": len(f), "trajanje": round(float(t), 3), "korak": round(float(go), 3)}
        first += len(f)
    near, data = write(z, "_b")
    (out / f"{p.stem}-blizu.bin").write_bytes(data)
    info[p.stem] = item | {"kostiju": len(z["imena"]), "slika": first, "klipovi": list_, "vrat": neck(z), "blizu": near}
    print(p.stem, item["tacaka"], item["trouglova"], "blizu", near["tacaka"], near["trouglova"], [d[0] for d in near["dijelovi"]], *(round((out / f"{p.stem}{e}.bin").stat().st_size / 1024) for e in ("", "-blizu")), "KB")
for name in sorted(mats):
    for end in ("", "_n"):
        f = pics / f"{name}{end}.png"
        if f.exists():
            im = Image.open(f)
            if max(im.size) > 512 and not name.startswith("koza"):
                im = im.resize((512, 512), Image.LANCZOS)
            im.save(out / f"{name}{end}.webp", quality=90 if end else 86, method=6)
info["slike"] = sorted(f.stem for f in out.glob("*.webp"))
(out / "ljudi.json").write_text(json.dumps(info, indent=1), "utf8")
