"""Gradi public/data/ iz otvorenih izvora. Vidi docs/GEODATA.md.

    pip install -r tools/requirements.txt
    python tools/build_geodata.py

Izvori: Copernicus DEM GLO-30 (AWS Open Data) i OpenStreetMap API 0.6 (ODbL).
"""
import datetime
import json
import os
import urllib.request
from concurrent.futures import ThreadPoolExecutor

os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
import numpy as np
import rasterio
from pyproj import Transformer
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject

LAT0, LON0 = 44.53768, 16.78582
CRS = f"+proj=tmerc +lat_0={LAT0} +lon_0={LON0} +k=1 +x_0=0 +y_0=0 +ellps=WGS84 +units=m +no_defs"
HALF, STEP = 3000, 20  # pola stranice i razmak mreže, m
N = 2 * HALF // STEP + 1
DEM = ("https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N44_00_E016_00_DEM/"
       "Copernicus_DSM_COG_10_N44_00_E016_00_DEM.tif")
OSM = "https://api.openstreetmap.org/api/0.6/"
WALLS, LJUBICA, GATE = 786532920, 1281928852, 1074648362
TOWERS = [1074648360, 1074648361, 1074648363, 1074648364]
SANA_WAY, SANA_WATER = 40425015, 1271019
OUT = os.path.join(os.path.dirname(__file__), "..", "public", "data")
to_local = Transformer.from_crs("EPSG:4326", CRS, always_xy=True)


def fetch(path):
    req = urllib.request.Request(OSM + path, headers={"User-Agent": "terrain-research/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)["elements"]


def terrain():
    # Čvor mreže je centar piksela, pa je rub pomaknut za pola koraka.
    grid = from_origin(-HALF - STEP / 2, HALF + STEP / 2, STEP, STEP)
    dst = np.full((N, N), np.nan, "float32")
    with rasterio.open("/vsicurl/" + DEM) as src:
        reproject(rasterio.band(src, 1), dst, dst_transform=grid, dst_crs=CRS,
                  dst_nodata=np.nan, resampling=Resampling.cubic)
    assert np.isfinite(dst).all(), "rupe u DEM-u"
    return dst


def carve_river(h, centre):
    """Spušta korito Sane: DEM u tjesnacu ispod tvrđave razmazuje liticu preko rijeke.

    Nivo je najniža visina DEM-a u krugu 60 m, uz uslov da nizvodno ne raste. Čvorovi do 14 m
    od ose dobijaju nivo rijeke, a dalje je dozvoljen uspon obale 1,5:1. Teren se samo spušta.
    """
    line = np.array(centre)
    dist = np.r_[0, np.cumsum(np.hypot(*np.diff(line, axis=0).T))]
    t = np.arange(0, dist[-1], 5)
    pts = np.c_[np.interp(t, dist, line[:, 0]), np.interp(t, dist, line[:, 1])]
    pts = pts[(np.abs(pts) <= HALF).all(1)]
    axis = np.arange(-HALF, HALF + 1, STEP)
    east, north = np.meshgrid(axis, axis[::-1])
    out, level = h.copy(), np.inf
    for e, n in pts:  # OSM linija teče nizvodno
        d = np.hypot(east - e, north - n)
        level = min(level, h[d < 60].min())
        near = d < 60
        out[near] = np.minimum(out[near], level + np.maximum(0, d[near] - 14) * 1.5)
    drop = h - out
    print(f"korito: spušteno {int((drop > 1).sum())} čvorova > 1 m, najviše {drop.max():.1f} m, "
          f"nivo na izlazu {level:.1f} m")
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    ids = ",".join(map(str, [WALLS, LJUBICA, GATE, *TOWERS]))
    with ThreadPoolExecutor(4) as pool:
        dem = pool.submit(terrain)
        jobs = [pool.submit(fetch, p) for p in
                [f"way/{SANA_WAY}/full.json", f"relation/{SANA_WATER}/full.json",
                 "map.json?bbox=16.780,44.534,16.792,44.542", f"ways.json?ways={ids}"]]
        parts = [j.result() for j in jobs]
        h = dem.result()
    nodes, ways, rels = {}, {}, {}
    for el in (e for p in parts for e in p):
        {"node": nodes, "way": ways, "relation": rels}[el["type"]][el["id"]] = el

    def xy(n):
        e, north = to_local.transform(n["lon"], n["lat"])
        return [round(e, 1), round(north, 1)]

    def line(way_id):
        return [xy(nodes[n]) for n in ways[way_id]["nodes"]]

    def feature(way_id, name):
        return {"osm": f"way/{way_id}", "name": name, "en": line(way_id)}

    near = lambda p, r=HALF + 300: abs(p[0]) < r and abs(p[1]) < r
    members = [m for m in rels[SANA_WATER]["members"] if m["type"] == "way"]
    centre = line(SANA_WAY)
    h = carve_river(h, centre)
    np.round(h * 10).astype("<i2").tofile(os.path.join(OUT, "terrain.bin"))
    inside = [i for i, p in enumerate(centre) if near(p)]
    osm = {
        "attribution": "© OpenStreetMap contributors, ODbL 1.0",
        "sana": {"osm": f"way/{SANA_WAY}", "en": centre[inside[0]:inside[-1] + 1]},
        "sanaWater": {"osm": f"relation/{SANA_WATER}",
                      "outer": [line(m["ref"]) for m in members if m["role"] == "outer"],
                      "inner": [line(m["ref"]) for m in members if m["role"] == "inner"]},
        "walls": feature(WALLS, "Tvrđava Ključ"),
        "ljubica": feature(LJUBICA, "Kula Ljubica"),
        "gate": feature(GATE, "Kapija"),
        "towers": [feature(t, f"Kula {i + 1}") for i, t in enumerate(TOWERS)],
        "cliffs": [line(w["id"]) for w in ways.values()
                   if w.get("tags", {}).get("natural") == "cliff" and all(n in nodes for n in w["nodes"])],
    }
    c = N // 2
    meta = {
        "crs": CRS, "origin": {"lat": LAT0, "lon": LON0, "h": round(float(h[c, c]), 1)},
        "size": N, "step": STEP, "half": HALF, "scale": 0.1, "verticalDatum": "EGM2008",
        "order": "redovi od sjevera ka jugu, kolone od zapada ka istoku, int16 LE",
        "min": round(float(h.min()), 1), "max": round(float(h.max()), 1),
        "source": "Copernicus DEM GLO-30, korito Sane spušteno prema osi iz OSM-a", "retrieved": datetime.date.today().isoformat(),
    }
    for name, data in (("osm.json", osm), ("terrain.json", meta)):
        with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as f:
            json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    print(meta)
    print({k: len(v["en"]) for k, v in osm.items() if isinstance(v, dict) and "en" in v})
    w = np.array(osm["walls"]["en"])
    print("bedemi E/N min-max", w.min(0), w.max(0), "| stijene", len(osm["cliffs"]))
    o = np.array(osm["sanaWater"]["outer"][0])
    print("Sana poligon", o.min(0), o.max(0), "osa", np.array(osm["sana"]["en"]).min(0), np.array(osm["sana"]["en"]).max(0))
    for f in [osm["ljubica"], osm["gate"], *osm["towers"]]:
        a = np.array(f["en"])
        print(f["name"], f["osm"], a.mean(0).round(), "dim", (a.max(0) - a.min(0)).round(1))


if __name__ == "__main__":
    main()
