"""Materijali svijeta za računar od snimljenih podloga (Poly Haven, CC0): slojevi tla, nebo i atlas drveća.

  python tools/build_1530_svijet.py FOLDER_PH FOLDER_EXR

FOLDER_PH ima tex/<ime>/{Diffuse,nor_gl,AO,Displacement}.jpg i hdri/<ime>_4k.hdr, a FOLDER_EXR slike iz tools/blender/drvece.py.
Popis izvora je u docs/REKONSTRUKCIJA-1530.md. Izvorne slike nisu u repozitoriju.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parent.parent / "public/tex/svijet"
S = 1024
#        izvor                  koliko boje ostaje, srednja boja, kontrast, zaklonjenost u boji
LAYERS = [
    ("trava", "leafy_grass", .75, (92, 98, 52), .95, .5),
    ("livada", "aerial_grass_rock", .7, (100, 104, 58), .9, .3),
    ("put", "grass_path_2", .7, (142, 122, 94), .95, .4),
    ("stijena", "marble_cliff_05", .35, (150, 148, 141), 1.1, .5),
    ("lom", "marble_cliff_06", .28, (146, 142, 132), .8, .5),
    ("sljunak", "ganges_river_pebbles", .75, (128, 122, 112), 1.0, .6),
    ("listinac", "forest_leaves_03", .8, (84, 70, 50), .95, .6),
    ("kamenjar", "aerial_rocks_02", .6, (118, 118, 92), .9, .5),
]


def read(folder, name, kind, grey=False):
    p = next((folder / "tex" / name).glob(kind + ".*"))
    im = Image.open(p)
    if im.mode.startswith("I"):  # visina od 16 bita
        im = Image.fromarray((np.asarray(im, "f4") / 257).clip(0, 255).astype("u1"))
    return np.asarray(im.convert("L" if grey else "RGB").resize((S, S), Image.LANCZOS), "f4")


def save(arr, name, q):
    Image.fromarray(np.clip(arr, 0, 255).astype("u1")).save(OUT / f"{name}.webp", quality=q, method=6)


def ground(folder):
    for out, name, keep, mean, contrast, shade in LAYERS:
        mean = np.asarray(mean, "f4")
        col, ao = read(folder, name, "Diffuse"), read(folder, name, "AO", True)[..., None] / 255
        grey = col.mean(2, keepdims=True)
        col = grey * mean / mean.mean() * (1 - keep) + col * keep
        col *= mean / col.mean((0, 1))
        col = (col - mean) * contrast + mean
        col *= 1 - shade + shade * ao / ao.mean()
        h = read(folder, name, "Displacement", True)
        lo, hi = np.percentile(h, (1, 99))
        nor = read(folder, name, "nor_gl")
        save(col, out, 84)
        save(np.dstack([nor[..., 0], nor[..., 1], (h - lo) / (hi - lo) * 255]), out + "_n", 90)
        print(out, col.mean((0, 1)).round())


def exr(path):
    import OpenEXR
    r = {}
    for p in OpenEXR.File(str(path)).parts:
        for k, v in p.channels.items():
            r[k.split("ViewLayer.")[-1]] = np.asarray(v.pixels, "f4")
    n = np.dstack([r["Normal.X"], r["Normal.Y"], r["Normal.Z"]])
    pos = np.dstack([r["Position.X"], r["Position.Y"], r["Position.Z"]]) if "Position.X" in r else None
    return r["Combined"][..., 3], r["Diffuse Color"][..., :3], n, r["Ambient Occlusion"][..., 0], pos


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x < .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055) * 255


def bleed(col, a, steps=24):
    """Boja lišća se proširi u prazno, da se na rubu krošnje ne vidi crna."""
    from scipy.ndimage import distance_transform_edt
    i = distance_transform_edt(a < .35, return_distances=False, return_indices=True)
    return col[tuple(i)]


def sky(folder):
    import cv2
    for out, name, warm in (("nebo-jutro", "table_mountain_2_puresky", (1, 1, 1)), ("nebo-zalazak", "kloppenheim_06_puresky", (1.0, .93, .84))):
        a = cv2.imread(str(folder / f"hdri/{name}_4k.hdr"), cv2.IMREAD_UNCHANGED)[..., ::-1].astype("f4")
        h, w = a.shape[:2]
        light = a @ np.array([.2126, .7152, .0722], "f4")
        y, x = np.unravel_index(light.argmax(), light.shape)
        up = a[: h // 2 + 8]
        up = up / np.median(up[: h // 2] @ np.array([.2126, .7152, .0722], "f4")) * np.asarray(warm, "f4")
        # zapis: korijen, do 8 puta svjetlije od srednjeg neba; sunce crta šejder
        v = np.sqrt(np.clip(up, 0, 8) / 8) * 255
        # Sunce u prizoru stoji više nego na snimku: njegov krug se ukloni, a sjaj oko njega ostaje
        yy, xx = np.mgrid[0:v.shape[0], 0:w]
        disc = np.hypot(xx - x, yy - y) < w / 360 * 3.2
        v = np.dstack([cv2.inpaint(v[..., i].clip(0, 255).astype("u1"), disc.astype("u1"), 9, cv2.INPAINT_TELEA).astype("f4") * disc + v[..., i] * ~disc for i in range(3)])
        v += np.random.default_rng(1).uniform(-.5, .5, v.shape)
        save(v, out, 90)
        print(out, "sunce u =", round((x + .5) / w, 4), "visina", round(90 - 180 * (y + .5) / h, 1), v.shape)


KINDS = ["tree_small_02_LOD0", "island_tree_01_LOD0", "fir_tree_01_a_LOD0", "fir_tree_01_b_LOD0"]
SHRUBS = ["searsia_lucida_a_LOD0", "searsia_lucida_c_LOD0"]


def atlas(folder, kinds, out, px, tint):
    """Red po vrsti i visini pogleda, 8 kolona po uglu. Alfa je u posebnoj slici, da je sažimanje ne ošteti."""
    W, H = 8 * px, 2 * len(kinds) * px
    col, nor, alpha, info = np.zeros((H, W, 3), "f4"), np.zeros((H, W, 3), "f4"), np.zeros((H, W), "f4"), []
    for k, name in enumerate(kinds):
        info.append(json.loads((folder / f"{name}.json").read_text()))
        for e, el in enumerate((6, 42)):
            for a in range(8):
                al, c, n, ao, _ = exr(folder / f"{name}_{e}{a}.exr")
                t, q = 2 * np.pi * a / 8, np.radians(el)
                back = np.array([np.cos(t) * np.cos(q), np.sin(t) * np.cos(q), np.sin(q)])
                right = np.array([-np.sin(t), np.cos(t), 0])
                up = np.cross(back, right)
                c, n, ao = c / np.maximum(al, .02)[..., None], n / np.maximum(np.linalg.norm(n, axis=2), 1e-3)[..., None], ao / np.maximum(al, .02)
                v = np.dstack([n @ right, n @ up])
                flip = (n @ back) < 0  # list se vidi i s poleđine
                v[flip] *= -1
                c, v, ao = bleed(c, al), bleed(v, al), bleed(ao[..., None], al)[..., 0]
                f = al.shape[0] // px
                box = lambda x: x.reshape(px, f, px, f, -1).mean((1, 3)).squeeze()
                y, x = (2 * k + e) * px, a * px
                alpha[y:y + px, x:x + px] = box(al)
                col[y:y + px, x:x + px] = srgb(box(c) * np.asarray(tint[k]))
                nor[y:y + px, x:x + px] = np.dstack([box(v) * 127.5 + 127.5, np.clip(box(ao), 0, 1) * 255])
    # Naličje prozirnosti: u daljini se tanko lišće inače istopi
    save(col, out, 86)
    save(nor, out + "_n", 88)
    Image.fromarray((np.clip(alpha, 0, 1) * 255).astype("u1")).save(OUT / f"{out}_a.webp", quality=88, method=6)
    return [{k: round(v, 3) for k, v in q.items()} for q in info]


def canopy(folder):
    for kind, tint in (("lisce", (.95, 1.0, .75)), ("cetina", (.9, 1.0, .9))):
        al, c, n, ao, pos = exr(folder / f"krosnje_{kind}.exr")
        a = np.maximum(al, .02)[..., None]
        c, n = c / a, n / np.maximum(np.linalg.norm(n, axis=2), 1e-3)[..., None]
        z = np.where(al > .3, pos[..., 2] / a[..., 0], 0)
        ao = np.where(al > .3, ao / a[..., 0], 0)
        n[n[..., 2] < 0] *= -1
        shade = (.25 + .75 * ao) * (.35 + .65 * np.clip(z / np.percentile(z, 95), 0, 1))
        save(srgb(c * np.asarray(tint) * np.where(al > .3, shade, .12)[..., None]), "krosnje-" + kind, 84)
        save(np.dstack([n[..., 0] * 127.5 + 127.5, n[..., 1] * 127.5 + 127.5, np.clip(z / z.max(), 0, 1) * 255]), f"krosnje-{kind}_n", 88)


def main(ph, renders):
    OUT.mkdir(parents=True, exist_ok=True)
    what = set(sys.argv[3:]) or {"tlo", "nebo", "drvece", "krosnje"}
    if "tlo" in what:
        ground(ph)
    if "nebo" in what:
        sky(ph)
    if "krosnje" in what:
        canopy(renders)
    if "drvece" in what:
        trees = atlas(renders, KINDS, "drvece", 256, [(1, 1, .8), (.95, 1, .8), (1, 1, 1), (1, 1, 1)])
        shrubs = atlas(renders, SHRUBS, "grmlje", 256, [(1, 1, .8), (1, 1, .8)])
        (OUT / "drvece.json").write_text(json.dumps({"drvece": trees, "grmlje": shrubs}), "utf8")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
