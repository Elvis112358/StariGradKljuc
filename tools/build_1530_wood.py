"""Drvo i slama od fotografski snimljenih materijala (Poly Haven, CC0), za računar.

  python tools/build_1530_wood.py FOLDER

U folderu je za svaki materijal podfolder sa slikama od 2K, preuzetim 25.12.2026. s https://polyhaven.com
(Diffuse.jpg, nor_gl.jpg):
  rough_wood          Rob Tuytel, CC0   cijepana šindra, brvna
  old_planks_02       Rob Tuytel, CC0   daske, dio šindre
  wood_planks_grey    Rob Tuytel, CC0   dio šindre
  thatch_roof_angled  Rob Tuytel i Dimitrios Savva, CC0   slama
Slike drže isti raspored kao ranije računate (tools/build_1530_terrain.py): 2 × 2 m, osam uspravnih traka,
a `sindra` šest redova po devet daščica, pa se mreža i njene koordinate ne mijenjaju. Srednja boja ostaje ista.
Telefon i dalje koristi računate slike iz `public/tex/lako/`.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

TEX = Path(__file__).resolve().parent.parent / "public/tex"
S = 2048
W = np.array([.3, .6, .1], "f4")


def load(folder, name, kind, metres, share=1.0):
    """Slika smanjena na 1024 tačke po metru."""
    size = round(metres * 1024)
    im = Image.open(folder / name / f"{kind}.jpg").convert("RGB")
    return np.asarray(im.resize((size, size), Image.LANCZOS), "f4")


def strip(col, nor, x, wide, mirror=False, down=0):
    """Traka drveta uspravnih godova, `wide` široka, ponovljena do pune visine."""
    n = col.shape[0]
    rows, cols = (np.arange(S) + down) % n, (np.arange(256) * wide / 256 + x).astype(int) % col.shape[1]
    a, b = col[np.ix_(rows, cols)], nor[np.ix_(rows, cols)].copy()
    if mirror:
        a, b = a[:, ::-1], b[:, ::-1].copy()
        b[..., 0] = 255 - b[..., 0]
    return a, b


def toned(a, mean, keep, contrast=1.0, flat=0):
    """Srednja boja kakvu prizor već ima; od boje snimka ostaje `keep`, a zrno je cijelo."""
    grey = (a @ W)[..., None]
    if flat:  # velike mrlje se povuku, da svaka daščica ne bude napola tamna
        from PIL import ImageFilter
        low = np.asarray(Image.fromarray(np.clip(grey[..., 0], 0, 255).astype("u1")).filter(ImageFilter.GaussianBlur(flat)), "f4")[..., None]
        a = a * (grey.mean() / np.maximum(low, 8)) ** .7
        grey = (a @ W)[..., None]
    own = a / np.maximum(grey, 1) / (a.mean((0, 1)) / grey.mean())
    level = grey.mean()
    g = np.clip(1 + (grey / level - 1) * contrast, .12, 2.2)
    return g * np.asarray(mean, "f4") * (own * keep + 1 - keep)


def edges(depth=.55, soft=9):
    """Fuga između dvije trake."""
    d = np.minimum(np.arange(256), 255 - np.arange(256)) / soft
    return (1 - depth * np.exp(-d * d))[None, :, None]


def save(name, col, nor, size=1024):
    """Šindra se gleda izbliza, pa boja ostaje na 2048; ostalo je 1024, da ne zauzme memoriju grafike."""
    half = lambda a, n: Image.fromarray(np.clip(a, 0, 255).astype("u1")).resize((n, n), Image.LANCZOS)
    half(col, size).save(TEX / f"{name}.webp", quality=84, method=6)
    n = nor / 127.5 - 1
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-3)
    half(n * 127.5 + 127.5, 1024).save(TEX / f"{name}_n.webp", quality=88, method=6)
    print(name, col.mean((0, 1)).round(), [(TEX / f"{name}{e}.webp").stat().st_size // 1024 for e in ("", "_n")], "KB")


def main(folder):
    wood = {n: [load(folder, n, k, m) for k in ("Diffuse", "nor_gl")] for n, m in (("rough_wood", .5), ("old_planks_02", 2.), ("wood_planks_grey", 1.5))}
    rnd = np.random.default_rng(7)
    rough, old, grey = wood["rough_wood"], wood["old_planks_02"], wood["wood_planks_grey"]
    plank = S / 7  # old_planks_02 ima sedam dasaka na 2 m, wood_planks_grey pet na 1,5 m
    grau = 1536 / 5

    # Cijepana šindra: četiri trake ispucalog drveta i četiri od dasaka, svaka svog tona
    pick = [(rough, 118, 230, 0), (old, plank * 2 + 26, 236, 0), (rough, 180, 230, 1), (grey, grau * 1 + 26, 250, 0), (rough, 250, 230, 0), (old, plank * 4 + 26, 236, 1), (rough, 276, 230, 1), (grey, grau * 3 + 26, 250, 1)]  # čvor je na 40 do 110
    tone = np.array([1.06, .9, .84, 1.02, 1.12, 1.08, .96, .86])
    simla = [strip(*w, x, wide, bool(m), int(rnd.integers(0, 2048))) for w, x, wide, m in pick]
    simla = [(toned(a, np.array([121, 118, 111]) * t, .7, 1.25 if i % 2 == 0 else 1.5, 60), b) for i, ((a, b), t) in enumerate(zip(simla, tone))]
    save("simla", np.concatenate([a for a, _ in simla], 1), np.concatenate([b for _, b in simla], 1), S)

    # Šindra u redovima, za krovove koji nemaju pojedinačne daščice
    R, C = 6, 9
    col, nor = np.zeros((S, S, 3), "f4"), np.full((S, S, 3), (127.5, 127.5, 255), "f4")
    side, deep = S / C, S / R
    for r in range(R):
        shift, y0, y1 = rnd.random() * side, round(r * deep), round((r + 1) * deep)
        for c in range(C):
            x0, x1 = round(shift + c * side), round(shift + (c + 1) * side)
            a, b = simla[int(rnd.integers(0, 8))]
            top, at = int(rnd.integers(0, S - (y1 - y0))), (np.arange(x1 - x0) * 255 / (x1 - x0)).astype(int)
            a, b = a[top:top + y1 - y0][:, at] * rnd.uniform(.82, 1.16), b[top:top + y1 - y0][:, at].copy()
            fx = np.minimum(np.arange(x1 - x0), np.arange(x1 - x0)[::-1]) / 7
            low = y1 - y0 - 10 - int(rnd.integers(0, 16))  # donja ivica nije u jednoj crti
            fy = np.arange(y1 - y0)
            shade = (1 - .72 * np.exp(-fx ** 2))[None, :] * np.where(fy < low, 1., .22)[:, None] * (.8 + .2 * np.clip(fy / 60, 0, 1))[:, None]
            b[..., 0] += (np.exp(-fx ** 2) * np.where(np.arange(x1 - x0) < (x1 - x0) / 2, -70, 70))[None, :]
            b[np.abs(fy - low) < 7, :, 1] -= 80
            xs = np.arange(x0, x1) % S
            col[y0:y1, xs], nor[y0:y1, xs] = a * shade[..., None], b
    save("sindra", col * (np.array([117, 113, 107]) / col.mean((0, 1))), nor)

    # Daske: osam na 2 m, s fugom
    planks = [strip(*old, plank * (k % 7) + 22, 248, k == 7, int(rnd.integers(0, 2048))) for k in range(8)]
    tone = np.array([1.08, .92, 1.0, 1.12, .86, 1.04, .95, 1.03])
    col = np.concatenate([toned(a, np.array([118, 95, 72]) * t, .8, 1.5, 120) * edges() for (a, _), t in zip(planks, tone)], 1)
    bend = np.where(np.arange(256) < 128, -60, 60) * np.exp(-(np.minimum(np.arange(256), 255 - np.arange(256)) / 7) ** 2)
    nor = [b.copy() for _, b in planks]
    for b in nor:
        b[..., 0] += bend
    save("daske", col, np.concatenate(nor, 1))

    # Brvna: ispucalo drvo bez fuga, dva puta krupnije i ispremještano, da se čvorovi ne ponavljaju
    big = [np.asarray(Image.open(folder / "rough_wood" / f"{k}.jpg").convert("RGB").resize((1024, 1024), Image.LANCZOS), "f4") for k in ("Diffuse", "nor_gl")]
    one = [np.tile(x, (2, 2, 1)) for x in big]
    two = [np.roll(x[:, ::-1], (390, 270), (0, 1)) for x in one]
    two[1] = two[1].copy()
    two[1][..., 0] = 255 - two[1][..., 0]
    y, x = np.mgrid[0:S, 0:S] / S * 2 * np.pi
    f = sum(np.sin(a * x + b * y + p) / (abs(a) + abs(b)) for a, b, p in ((2, 1, .3), (3, -1, 1.7), (5, 1, 2.9), (4, 2, 4.4), (1, 1, 5.2)))
    f = f * 2.2 + .5
    spot = lambda u, v: np.exp(-(((np.arange(S)[None, :] - u + S / 2) % S - S / 2) ** 2 + (((np.arange(S)[:, None] - v + S / 2) % S - S / 2) * .8) ** 2) / 150 ** 2)
    for i, (u, v) in enumerate(((150, 560), (1174, 560), (150, 1584), (1174, 1584))):  # od osam velikih čvorova ostaju dva
        f -= 5 * spot(u, v) * (i > 0)
        f += 5 * spot((1023 - u + 270) % S, v + 390) * (i > 0)
    f = np.clip(f, 0, 1)[..., None]
    save("brvno", toned(one[0] * f + two[0] * (1 - f), (118, 104, 86), .75, 1.2, 160), one[1] * f + two[1] * (1 - f))

    # Slama: prava trska, osam traka
    reed = [load(folder, "thatch_roof_angled", k, .54) for k in ("Diffuse", "nor_gl")]
    reed = [strip(*reed, int(rnd.integers(0, 540)), 250, bool(k % 2), int(rnd.integers(0, 540))) for k in range(8)]
    save("slama", np.concatenate([toned(a, np.array([166, 150, 116]) * t, .5, .8, 90) for (a, _), t in zip(reed, (1.05, .92, 1.1, .97, 1.02, .88, 1.08, .98))], 1), np.concatenate([b for _, b in reed], 1))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
