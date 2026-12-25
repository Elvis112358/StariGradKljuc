"""Slike za logor: tkanine svedene na sivi crtež (boju daje model), koža, oči, i smanjene slike predmeta.
  python -I tkanine.py <ph/tex> <mpfb/sys> <izlaz>"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
PH, MH, OUT = map(Path, sys.argv[1:4]); OUT.mkdir(parents=True, exist_ok=True)
for name, src, contrast, size in (("vuna", "poly_wool_herringbone", .8, 512), ("lan", "rough_linen", 1., 512), ("kozac", "brown_leather", .9, 512), ("barsun", "velour_velvet", .7, 512), ("drvo", "weathered_planks", 1., 1024), ("kora", "bark_brown_02", 1., 512), ("stijena", "rock_boulder_dry", 1., 512)):
    im = Image.open(PH / src / "Diffuse.jpg").convert("RGB").resize((size, size), 3)
    if name not in ("drvo", "kora", "stijena"):
        a = np.asarray(im.convert("L"), "f4") / 255; a = np.clip(.84 + (a - a.mean()) / max(a.std(), .02) * .075 * contrast, 0, 1); im = Image.fromarray((a * 255).astype("u1")).convert("RGB")
    im.save(OUT / f"{name}.png"); Image.open(PH / src / "nor_gl.jpg").convert("RGB").resize((size, size), 3).save(OUT / f"{name}_n.png")
for i, d in enumerate(("middleage_caucasian_male", "old_caucasian_male", "young_caucasian_male", "middleage_caucasian_female", "young_caucasian_female", "old_caucasian_female"), 1):
    f = next((MH / f"skins/{d}").glob("*diffuse*")); Image.open(f).convert("RGB").resize((1024, 1024), 3).save(OUT / f"koza{i}.png")
Image.open(MH / "eyes/materials/brown_eye.png").convert("RGB").resize((256, 256), 3).save(OUT / "oko.png")
for n in ("eyebrow006", "eyebrow001"):
    a = np.array(Image.open(MH / f"eyebrows/{n}/{n}.png").convert("RGBA").resize((512, 512), 3)); a[..., :3] = 255; Image.fromarray(a).save(OUT / f"obrva_{n}.png")
