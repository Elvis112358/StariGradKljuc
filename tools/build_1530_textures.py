"""Teksture kamena, stijene i trave od fotografski snimljenih materijala (Poly Haven, CC0).

  python tools/build_1530_textures.py FOLDER_S_JPG

U folderu su slike od 2K, preuzete 22.12.2026. s https://polyhaven.com (ime_Diffuse.jpg, ime_nor_gl.jpg, ime_arm.jpg):
  medieval_blocks_05      Rob Tuytel, CC0   kule
  castle_wall_varriation  Rob Tuytel, CC0   bedemi
  marble_cliff_01         Amal Kumar, CC0   stijena
  aerial_grass_rock       Rob Tuytel, CC0   trava među kamenom
Boje su približene svijetlom krečnjaku oko Ključa. Izvorne slike nisu u repozitoriju.
Punu veličinu (2048) koristi računar, a `lako/` (1024) telefon.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

TEX = Path(__file__).resolve().parent.parent / "public/tex"
#        izvor                      koliko boje ostaje, željena srednja boja, kontrast, jačina zaklonjenosti u boji
SETS = {
    "kamen": ("medieval_blocks_05", .62, (176, 158, 130), .84, .4),
    "bedem": ("castle_wall_varriation", .55, (164, 150, 126), 1.0, .5),
    "stijena": ("marble_cliff_01", .4, (150, 146, 136), .86, .5),
    "trava": ("aerial_grass_rock", .6, (98, 100, 60), 1.0, .3),
}


def load(folder, name, kind):
    return np.asarray(Image.open(folder / f"{name}_{kind}.jpg").convert("RGB"), "f4")


def main(folder):
    (TEX / "lako").mkdir(exist_ok=True)
    for out, (name, keep, mean, contrast, shade) in SETS.items():
        col, nor, ao = load(folder, name, "Diffuse"), load(folder, name, "nor_gl"), load(folder, name, "arm")[..., :1] / 255
        grey = col.mean(2, keepdims=True)
        tint = np.asarray(mean, "f4") / np.mean(mean)
        col = grey * tint * (1 - keep) + col * keep
        col = col / col.mean((0, 1)) * np.asarray(mean, "f4")
        level = np.mean(mean)
        col = (col - level) * contrast + level
        col *= 1 - shade + shade * ao / ao.mean()
        if out == "trava":  # svijetlo kamenje bi se na padini razvuklo u pruge
            col = np.minimum(col, level + (col - level) * .35)
        images = {out: col, out + "_n": nor}
        for key, arr in images.items():
            full = Image.fromarray(np.clip(arr, 0, 255).astype("u1"))
            q = 90 if key.endswith("_n") else 82
            full.save(TEX / f"{key}.webp", quality=q, method=6)
            full.resize((1024, 1024), Image.LANCZOS).save(TEX / "lako" / f"{key}.webp", quality=q - 4, method=6)
        print(out, col.mean((0, 1)).round())


if __name__ == "__main__":
    main(Path(sys.argv[1]))
