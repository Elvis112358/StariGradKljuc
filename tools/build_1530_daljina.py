"""Cijela dolina i planine za prikaz 1530. na računaru: Sana cijelim tokom, teren do 3 km i horizont do 24 km.

    pip install -r tools/requirements.txt
    python tools/build_1530_daljina.py [folder za preuzete podatke]

Izvori su isti kao u build_geodata.py: Copernicus DEM GLO-30 i OpenStreetMap (ODbL). Širina Sane je iz OSM poligona
vode, a tok iz OSM ose. I jedno i drugo je današnje stanje; da je rijeka 1530. tekla isto, pretpostavka je.
Šuma, livade i njive su izmišljene po nagibu i blizini rijeke.
"""
import json
import math
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path

os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_1530_terrain as terrain  # noqa: E402
from build_1530_terrain import L, META, OSM, along, bicubic, fbm, smooth  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / "public/data"
CACHE = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / ".cache/kljuc1530"
DEM = "https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N44_00_E0{0}_00_DEM/Copernicus_DSM_COG_10_N44_00_E0{0}_00_DEM.tif"
H0 = META["origin"]["h"]
MID = dict(half=3000, step=10)
FAR = dict(half=24000, step=120)


def dem(name, half, step, tiles):
    """Visine iznad h0 na pravilnoj mreži, od sjevera ka jugu."""
    path = CACHE / f"{name}.npy"
    if path.exists():
        return np.load(path) - H0
    import rasterio
    from rasterio.transform import from_origin
    from rasterio.warp import Resampling, reproject
    n = 2 * half // step + 1
    out = np.full((n, n), np.nan, "f4")
    for lon in tiles:
        with rasterio.open("/vsicurl/" + DEM.format(lon)) as src:
            part = np.full((n, n), np.nan, "f4")
            reproject(rasterio.band(src, 1), part, dst_transform=from_origin(-half - step / 2, half + step / 2, step, step), dst_crs=META["crs"],
                      resampling=Resampling.average if step > 60 else Resampling.cubic_spline, dst_nodata=np.nan)
            out = np.where(np.isnan(out), part, out)
    CACHE.mkdir(parents=True, exist_ok=True)
    np.save(path, out)
    return out - H0


def banks():
    """Obale Sane iz OSM poligona vode, tačke na najviše 4 m."""
    path = CACHE / "sana-poligon.json"
    if not path.exists():
        query = "[out:json][timeout:60];(relation(1271019);relation(1271032);way(77239500););out geom;"
        req = urllib.request.Request("https://overpass-api.de/api/interpreter", urllib.parse.urlencode({"data": query}).encode(), {"User-Agent": "terrain-tool/1.0"})
        CACHE.mkdir(parents=True, exist_ok=True)
        path.write_bytes(urllib.request.urlopen(req, timeout=90).read())
    kx, ky = math.cos(math.radians(META["origin"]["lat"])) * 111320, 111132
    pts = []
    for el in json.loads(path.read_text("utf8"))["elements"]:
        for ring in [el["geometry"]] if el["type"] == "way" else [m["geometry"] for m in el.get("members", []) if m.get("geometry")]:
            q = np.array([((p["lon"] - META["origin"]["lon"]) * kx, (p["lat"] - META["origin"]["lat"]) * ky) for p in ring if p])
            for a, b in zip(q, q[1:]):
                n = max(1, int(math.dist(a, b) / 4))
                pts += [a + (b - a) * i / n for i in range(n)]
    return np.array(pts)


def river():
    """[istok, sjever, visina vode, polovina širine] na svakih 25 m, nizvodno. Kraj tvrđave ostaje onako kako je u terrain1530.json."""
    axis = np.array(OSM["sana"]["en"], float)
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(axis, axis=0).T))])
    u = np.arange(0, s[-1], 25.0)
    p = np.stack([np.interp(u, s, axis[:, i]) for i in (0, 1)], 1)
    p = p[(np.abs(p) < 2960).all(1)]
    level = np.minimum.accumulate(bicubic(p[:, 0], p[:, 1])) - .35
    local = np.array(json.loads((DATA / "terrain1530.json").read_text("utf8"))["river"])
    d, _, (known,) = along(p[:, 0], p[:, 1], [q[:2] for q in local], [[q[2]] for q in local])
    q = L["patch"]
    size = (q["size"] - 1) * q["step"]
    inside = (p[:, 0] > q["west"] - 60) & (p[:, 0] < q["west"] + size + 60) & (p[:, 1] < q["north"] + 60) & (p[:, 1] > q["north"] - size - 60) & (d < 5)
    level = np.where(inside, known, level)
    first, last = np.flatnonzero(inside)[[0, -1]]
    level[:first] = np.maximum(level[:first], level[first])
    level[last:] = np.minimum(level[last:], level[last])
    for _ in range(60):  # satelitski reljef pada stepenasto, a voda teče ravnomjerno
        w = np.pad(level, 1, "edge")
        level = np.where(inside, level, (w[:-2] + 2 * level + w[2:]) / 4)
    shore = banks()
    half = np.array([np.sqrt(((shore - c) ** 2).sum(1).min()) for c in p])
    half = np.clip(np.convolve(np.pad(half, 3, "edge"), np.ones(7) / 7, "valid"), 8, 24)
    return np.column_stack([p, level, half])


def nearest(e, n, sana):
    """Udaljenost od ose, nivo vode i polovina širine na najbližem mjestu."""
    from scipy.spatial import cKDTree
    dense = np.concatenate([sana[:-1] + (sana[1:] - sana[:-1]) * t for t in (0, .25, .5, .75)])
    d, i = cKDTree(dense[:, :2]).query(np.stack([e.ravel(), n.ravel()], 1))
    return d.reshape(e.shape), dense[i, 2].reshape(e.shape), dense[i, 3].reshape(e.shape)


def light(h, wood, half=MID["half"], step=MID["step"]):
    """Sunčana mjesta ujutro i u zalazak (uglovi kao LIGHT u scene1530.js) i otvorenost prema nebu, za teren izvan karte sjena."""
    from scipy.ndimage import gaussian_filter, map_coordinates
    q = L["patch"]
    fine = np.fromfile(DATA / "terrain1530.bin", "<i2").reshape(q["size"], -1) * .02
    k = h.shape[0]
    r, c = np.mgrid[0:k, 0:k].astype("f4")
    e, n = c * step - half, half - r * step
    pc, pr = (e - q["west"]) / q["step"], (q["north"] - n) / q["step"]
    ins = (pc >= 0) & (pr >= 0) & (pc <= q["size"] - 1) & (pr <= q["size"] - 1)
    top = np.where(ins, map_coordinates(fine, [pr, pc], order=1, mode="nearest"), h + wood * 13)

    def horizon(az, steps):
        a, best = math.radians(az), np.full(h.shape, -1.0)
        for s in steps:
            t = map_coordinates(top, [r - math.cos(a) * s / step, c + math.sin(a) * s / step], order=1, mode="nearest")
            best = np.maximum(best, (t - top) / s)
        return best
    out = []
    for az, el in ((128, 39), (296, 15)):
        t = math.tan(math.radians(el))
        out.append(gaussian_filter(smooth(t + .03, t - .03, horizon(az, [15 * 1.06 ** i for i in range(80)])), .6))
    sky = np.mean([1 - np.sin(np.arctan(np.maximum(horizon(az, [20 * 1.35 ** i for i in range(13)]), 0))) for az in range(0, 360, 30)], 0)
    Image.fromarray((np.dstack([*out, sky]) * 255).clip(0, 255).astype("u1")).save(DATA / "svjetlo1530.png", optimize=True)


def main():
    sana = river()
    k = 2 * MID["half"] // MID["step"] + 1
    a = np.arange(k) * MID["step"] - MID["half"]
    e, n = np.meshgrid(a, -a)
    e, n = e.astype(float), n.astype(float)
    raw, q = dem("mid", MID["half"], MID["step"], ("16",)), L["patch"]
    size = (q["size"] - 1) * q["step"]
    out = np.maximum.reduce([q["west"] - e, e - q["west"] - size, n - q["north"], q["north"] - size - n])
    base = bicubic(np.clip(e, -2960, 2960), np.clip(n, -2960, 2960))
    h = base + (raw - base) * smooth(20, 260, out)  # uz rub finog terena vrijedi mreža na koju se on naslanja
    d, level, half = nearest(e, n, sana)
    bank = d + (fbm(e, n, 60, 9) - .5) * 9
    bed = level - 1.7 + 3.3 * smooth(half - 3, half + 7, bank)
    keep = np.maximum(smooth(0, 90, out), smooth(half + 15, half + 4, bank))  # korito se ne prekida uz finiji teren
    carved = bed + (np.maximum(h, level + .8) - bed) * smooth(half + 5, half + 105, bank) ** .8
    h = h + (carved - h) * keep
    gy, gx = np.gradient(h, MID["step"])
    slope = np.hypot(gx, gy)
    np.round(h * 10).astype("<i2").tofile(DATA / "dolina1530.bin")

    # Pokrov: R šuma, G udio četinara, B njive i livade uz rijeku
    above = h - level
    wild = fbm(e, n, 420, 60) * .6 + fbm(e, n, 90, 61) * .4
    farm = smooth(75, 18, above) * smooth(.2, .09, slope) * smooth(1500, 700, d)
    wood = smooth(.56, .66, wild + smooth(.10, .32, slope) * .30 + smooth(40, 160, above) * .12 - farm * .55)
    wood *= smooth(half + 9, half + 24, bank)
    alder = smooth(half + 6, half + 10, bank) * smooth(half + 40, half + 22, bank) * smooth(.46, .56, fbm(e, n, 70, 62))
    wood = np.maximum(wood, alder * .9)  # vrbe i johe uz vodu
    fir = smooth(.5, .66, fbm(e, n, 300, 63) + smooth(120, 330, above) * .22) * (1 - alder)
    Image.fromarray((np.dstack([wood, fir, farm]) * 255).astype("u1")).save(DATA / "pokrov1530.png", optimize=True)

    light(h, wood)

    far = dem("far", FAR["half"], FAR["step"], ("16", "17"))
    np.round(far * 4).astype("<i2").tofile(DATA / "planine1530.bin")
    (DATA / "daljina1530.json").write_text(json.dumps({
        "dolina": {"size": k, "step": MID["step"], "half": MID["half"], "scale": .1},
        "planine": {"size": far.shape[0], "step": FAR["step"], "half": FAR["half"], "scale": .25},
        "sana": [[round(float(x), 2) for x in row] for row in sana],
        "izvor": "Copernicus DEM GLO-30; © OpenStreetMap contributors, ODbL 1.0"}), "utf8")
    print("Sana", len(sana) * 25, "m, širina", np.percentile(sana[:, 3] * 2, [5, 50, 95]).round(1), "nivo", sana[[0, -1], 2].round(1), "šuma", (wood > .5).mean().round(2), "visine", h.min().round(), h.max().round(), far.max().round())


if __name__ == "__main__":
    main()
