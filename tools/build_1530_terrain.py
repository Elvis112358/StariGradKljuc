"""Gusti teren (3 m) i teksture za prikaz 1530.

Polazi od public/data/terrain.bin (Copernicus GLO-30) i dodaje ono što satelitski
model od 30 m ne vidi: stjenoviti greben pod tvrđavom, zaravni pod zgradama, put i
riječnu obalu. Dodaci su zaključeni sa fotografija i drvoreza, nisu izmjereni.
Pokretanje: python tools/build_1530_terrain.py
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
DATA, TEX = ROOT / "public/data", ROOT / "public/tex"
TEX.mkdir(exist_ok=True)
L = json.loads((ROOT / "tools/layout_1530.json").read_text("utf8"))
META = json.loads((DATA / "terrain.json").read_text("utf8"))
OSM = json.loads((DATA / "osm.json").read_text("utf8"))
COARSE = np.fromfile(DATA / "terrain.bin", "<i2").reshape(META["size"], -1) * META["scale"] - META["origin"]["h"]


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def bicubic(e, n):
    """Catmull-Rom preko grube mreže: bez vidljivih trouglova od 20 m."""
    c, r = (e + META["half"]) / META["step"], (META["half"] - n) / META["step"]
    c0, r0 = np.floor(c).astype(int), np.floor(r).astype(int)
    u, v = c - c0, r - r0

    def w(t):
        return [(-t + 2 * t**2 - t**3) / 2, (2 - 5 * t**2 + 3 * t**3) / 2, (t + 4 * t**2 - 3 * t**3) / 2, (t**3 - t**2) / 2]
    wu, wv = w(u), w(v)
    return sum(wv[j] * sum(wu[i] * COARSE[r0 + j - 1, c0 + i - 1] for i in range(4)) for j in range(4))


def value_noise(e, n, scale, seed):
    rng = np.random.default_rng(seed)
    g = rng.random((256, 256))
    x, y = e / scale + 100, n / scale + 100
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    u, v = x - x0, y - y0
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    at = lambda i, j: g[(y0 + j) % 256, (x0 + i) % 256]
    return (at(0, 0) * (1 - u) + at(1, 0) * u) * (1 - v) + (at(0, 1) * (1 - u) + at(1, 1) * u) * v


def fbm(e, n, scale, seed, octaves=4, ridged=False):
    total, amp, norm = 0, 1, 0
    for o in range(octaves):
        s = value_noise(e, n, scale / 2**o, seed + o)
        total = total + amp * (1 - np.abs(2 * s - 1) if ridged else s)
        norm += amp
        amp *= 0.5
    return total / norm


def along(e, n, pts, values=None):
    """Udaljenost do linije, strana (+ lijevo) i interpolirane vrijednosti u najbližoj tački."""
    best = np.full(e.shape, 1e9)
    side = np.zeros(e.shape)
    out = [np.zeros(e.shape) for _ in (values[0] if values else [])]
    for i in range(1, len(pts)):
        (ax, ay), (bx, by) = pts[i - 1], pts[i]
        dx, dy = bx - ax, by - ay
        t = np.clip(((e - ax) * dx + (n - ay) * dy) / (dx * dx + dy * dy + 1e-9), 0, 1)
        d = np.hypot(e - ax - t * dx, n - ay - t * dy)
        hit = d < best
        best = np.where(hit, d, best)
        side = np.where(hit, np.sign(dx * (n - ay) - dy * (e - ax)), side)
        for k in range(len(out)):
            out[k] = np.where(hit, values[i - 1][k] + (values[i][k] - values[i - 1][k]) * t, out[k])
    return best, side, out


def build_patch():
    p = L["patch"]
    size, step = p["size"], p["step"]
    e, n = np.meshgrid(p["west"] + np.arange(size) * step, p["north"] - np.arange(size) * step)
    e, n = e.astype(float), n.astype(float)
    base = bicubic(e, n)
    h = base.copy()

    # Greben: plato pod tvrđavom, litica na jugu i istoku, blaži stjenoviti pad na sjeveru.
    pts = [a[:2] for a in L["axis"]]
    d, side, (level, width) = along(e, n, pts, [a[2:] for a in L["axis"]])
    wob = (fbm(e, n, 26, 3) - 0.5) * 8
    fall = np.where(side < 0, 15.0, 34.0)
    fall = np.where(e > 192, 16.0, fall)
    k = 1 - smooth(0, 1, np.clip((d + wob * smooth(0, 6, d - width) - width) / fall, 0, 1))
    raised = np.maximum(level, base)
    h = h + (np.where(d < width, level, raised) - h) * k
    crag = np.where(d > width, k, 0)

    # Pojedinačne kamene glavice duž grebena (na fotografijama strše iznad bedema).
    for ce, cn, r, up in [(98, -38, 10, 5), (52, -28, 9, 4), (172, -52, 9, 4), (205, -66, 8, -4), (30, -18, 7, 2.5), (150, -46, 7, 3)]:
        dd = np.hypot(e - ce, n - cn) + (fbm(e, n, 9, 40) - 0.5) * 6
        h += up * (1 - smooth(r * 0.55, r * 1.25, dd))

    # Terase i zaravni
    def pad(at, r, lev, blend):
        nonlocal h
        dd = np.hypot(e - at[0], n - at[1])
        if lev is None:
            lev = float(h[np.unravel_index(np.argmin(dd), dd.shape)])
        h = h + (lev - h) * (1 - smooth(r, r + blend, dd))
        return lev

    levels = {q["name"]: pad(q["at"], q["r"], q["level"], q["blend"]) for q in L["pads"]}
    for i, q in enumerate(L["houses"]):
        levels[f"house{i}"] = pad(q["at"], max(q["size"]) * 0.55, None, 6)

    # Put: blago usječen, poprečno ravan.
    path_d, _, _ = along(e, n, L["path"])
    lane_d, _, _ = along(e, n, L["lane"])
    way = np.minimum(path_d, lane_d + 0.6)
    h -= 0.7 * (1 - smooth(1.5, 5, way))

    # Rijeka: korito 1,6 m ispod vode, obale se spajaju s terenom.
    sana = [q for q in OSM["sana"]["en"] if -500 < q[0] < 900 and -600 < q[1] < 900]
    water = [float(bicubic(np.array(q[0]), np.array(q[1]))) for q in sana]
    water = np.minimum.accumulate(water).tolist()  # Sana teče ka sjeveru: nivo ne raste
    rd, _, (wl,) = along(e, n, sana, [[w] for w in water])
    bank = rd + (fbm(e, n, 18, 9) - 0.5) * 5
    target = wl - 1.6 + 3.1 * smooth(11, 19, bank)
    h = target + (h - target) * smooth(14, 95, bank) ** 0.8

    gy, gx = np.gradient(h, step)
    slope = np.hypot(gx, gy)
    rocky = np.clip(smooth(0.75, 1.25, slope) + crag * smooth(0.5, 0.9, slope), 0, 1)
    rocky *= np.where(n > 60, smooth(90, 150, rd), smooth(22, 40, rd))
    free = smooth(0, 5, d - width + 3) * smooth(3, 7, way)
    for q in L["pads"] + L["houses"]:
        r = q.get("r") or max(q["size"]) * 0.7
        free = free * smooth(r, r + 5, np.hypot(e - q["at"][0], n - q["at"][1]))
    for q in L["houses"]:  # među kućama je gažena zemlja, ne stijena
        rocky = rocky * smooth(10, 26, np.hypot(e - q["at"][0], n - q["at"][1]))
    h += rocky * free * (fbm(e, n, 17, 21, 4, ridged=True) - 0.55) * 11
    h += free * smooth(20, 40, rd) * (fbm(e, n, 34, 31) - 0.5) * 2.4

    # Na rubu se vraća na grubu mrežu, bez pukotine prema daljem terenu.
    edge = np.minimum.reduce([e - e.min(), e.max() - e, n - n.min(), n.max() - n])
    h = bicubic(e, n) + (h - bicubic(e, n)) * smooth(0, 45, edge)

    np.round(h * 50).astype("<i2").tofile(DATA / "terrain1530.bin")
    (DATA / "terrain1530.json").write_text(json.dumps({
        **p, "scale": 0.02, "river": [[*q, round(w - 0.35, 2)] for q, w in zip(sana, water)],
        "levels": {a: round(b, 2) for a, b in levels.items()}}), "utf8")

    # Maska: R put, G stijena, B naselje/gažena zemlja, 1 piksel = 1 čvor
    town = np.zeros_like(h)
    for q in L["houses"]:
        town = np.maximum(town, 1 - smooth(6, 15, np.hypot(e - q["at"][0], n - q["at"][1])))
    camp = L["pads"][-1]
    town = np.maximum(town, 0.55 * (1 - smooth(8, 22, np.hypot(e - camp["at"][0], n - camp["at"][1]))))
    town = np.maximum(town, 0.8 * (1 - smooth(-3, 2, d - width)))
    mask = np.dstack([1 - smooth(1.4, 3.6, way), rocky, town])
    Image.fromarray((mask * 255).astype("u1")).save(DATA / "mask1530.png")
    print("patch", h.min().round(1), h.max().round(1), levels)


# ---------- Teksture (vlastite, proceduralne, bezšavne) ----------
def tile_noise(size, cells, seed):
    g = np.random.default_rng(seed).random((cells, cells))
    x = np.arange(size) * cells / size
    i = x.astype(int)
    f = x - i
    f = f * f * (3 - 2 * f)
    a, b = i % cells, (i + 1) % cells
    top = g[np.ix_(a, a)] * (1 - f) + g[np.ix_(a, b)] * f
    low = g[np.ix_(b, a)] * (1 - f) + g[np.ix_(b, b)] * f
    return top * (1 - f[:, None]) + low * f[:, None]


def tile_fbm(size, cells, seed, octaves=5):
    return sum(tile_noise(size, cells * 2**o, seed + o) * 0.5**o for o in range(octaves)) / (2 - 0.5 ** (octaves - 1))


def voronoi(size, pts, stretch=1.0):
    y, x = np.mgrid[0:size, 0:size] / size
    f1, f2, idx = np.full((size, size), 9.0), np.full((size, size), 9.0), np.zeros((size, size), int)
    for i, (px, py) in enumerate(pts):
        dx, dy = np.abs(x - px), np.abs(y - py)
        d = np.hypot(np.minimum(dx, 1 - dx), np.minimum(dy, 1 - dy) * stretch)
        near = d < f1
        f2 = np.where(near, f1, np.minimum(f2, d))
        idx = np.where(near, i, idx)
        f1 = np.where(near, d, f1)
    return f1, f2, idx


def save(name, colour, height, strength, size_out):
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength
    nrm = np.dstack([-dx, dy, np.ones_like(dx)])
    nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
    for suffix, arr in (("", np.clip(colour, 0, 255)), ("_n", nrm * 127.5 + 127.5)):
        if suffix and name in ("stijena", "trava", "zemlja"):  # teren reljef računa u šejderu
            continue
        Image.fromarray(arr.astype("u1")).resize((size_out, size_out), Image.LANCZOS).save(TEX / f"{name}{suffix}.jpg", quality=82)


def mix(a, b, t):
    return np.asarray(a, float) * (1 - t[..., None]) + np.asarray(b, float) * t[..., None]


def textures():
    S = 768
    rng = np.random.default_rng(5)
    # Lomljeni krečnjak u malteru, približni redovi. Pločica = 3 m
    rows, pts = 13, []
    for r in range(rows):
        k = rng.integers(7, 11)
        pts += [((i + rng.uniform(-.28, .28) + (r % 2) / 2) / k % 1, (r + 0.5 + rng.uniform(-.22, .22)) / rows) for i in range(k)]
    f1, f2, idx = voronoi(S, pts, 1.6)
    warp = tile_fbm(S, 24, 2)
    joint = smooth(0.004, 0.017, f2 - f1 + (warp - 0.5) * 0.012)
    tone = rng.random(len(pts))[idx]
    grain = tile_fbm(S, 48, 7, 4)
    stone = mix([158, 150, 132], [212, 204, 184], tone) * (0.72 + 0.55 * grain)[..., None]
    warm = (rng.random(len(pts)) > 0.7)[idx]
    stone[warm] *= [1.0, 0.95, 0.87]
    mortar = np.array([176, 164, 140]) * (0.68 + 0.4 * grain)[..., None]
    stain = tile_fbm(S, 5, 90)[..., None]
    save("kamen", (mortar * (1 - joint[..., None]) + stone * joint[..., None]) * (0.78 + 0.42 * stain),
         joint * (0.8 + 0.35 * tone) + grain * 0.5, 5, 768)

    # Šindra: 8 redova na 2 m
    y, x = np.mgrid[0:S, 0:S] / S
    R, C = 8, 14
    row = np.floor(y * R).astype(int)
    fy = y * R - row
    cx = x * C + np.random.default_rng(1).random(R)[row]
    col = np.floor(cx).astype(int) % C
    fx = cx - np.floor(cx)
    t = np.random.default_rng(2).random((R, C))[row, col]
    fibre = tile_fbm(S, 8, 11)[:, :] * 0.4 + np.tile(tile_noise(S, 128, 12)[:1], (S, 1)) * 0.6
    gap = smooth(0.0, 0.07, np.minimum(fx, 1 - fx)) * smooth(0, 0.1, 1 - fy + (t - .5) * .12)
    col3 = mix([122, 114, 104], [186, 177, 164], t) * (0.62 + 0.62 * fibre)[..., None] * (0.3 + 0.7 * gap)[..., None]
    save("sindra", col3 * (0.82 + 0.35 * tile_fbm(S, 4, 60))[..., None], fy * 0.9 * gap + fibre * 0.35 + t * 0.2, 5, 512)

    # Daske, uspravne: 8 na 2 m
    C = 8
    cx = x * C
    col = np.floor(cx).astype(int)
    fx = cx - col
    t = np.random.default_rng(3).random(C)[col]
    fibre = np.tile(tile_noise(S, 160, 14)[:1], (S, 1)) * 0.55 + np.roll(tile_fbm(S, 6, 15), 90, 1) * 0.45
    gap = smooth(0, 0.06, np.minimum(fx, 1 - fx))
    save("daske", mix([104, 74, 48], [156, 118, 80], t) * (0.6 + 0.7 * fibre)[..., None] * (0.25 + 0.75 * gap)[..., None],
         gap + fibre * 0.5, 4, 512)

    # Krečni malter
    g1, g2 = tile_fbm(S, 6, 20), tile_fbm(S, 64, 21, 3)
    save("malter", np.array([226, 214, 190]) * (0.72 + 0.34 * g1 + 0.12 * g2)[..., None], g2 * 0.6 + g1 * 0.6, 3, 512)

    # Stijena: uspravno razvučeni grebeni i pukotine
    a = tile_fbm(S, 5, 30, 6)
    tall = np.array(Image.fromarray(np.tile(tile_fbm(S, 6, 36, 6), (1, 2))).resize((2 * S, S)))[:, ::2]
    wx = (np.arange(S)[None, :] + (tile_fbm(S, 6, 38) - 0.5) * 160).astype(int) % S
    tall = np.take_along_axis(tall, wx, 1)
    crack = smooth(0.0, 0.10, np.abs(2 * tall - 1)) * smooth(0, 0.05, np.abs(2 * tile_fbm(S, 7, 44, 5) - 1))
    fine = tile_fbm(S, 40, 47, 4)
    save("stijena", mix([150, 148, 140], [222, 218, 206], np.clip(a * 1.6 - 0.3, 0, 1)) * (0.7 + 0.3 * crack)[..., None] * (0.72 + 0.5 * fine)[..., None],
         a * 2.2 + crack * 0.45 + fine * 0.7, 6, 768)

    # Trava i zemlja
    a, b = tile_fbm(S, 8, 50, 6), tile_noise(S, 256, 55) * 0.6 + tile_noise(S, 128, 57) * 0.4
    dry = np.clip(tile_fbm(S, 5, 58) * 1.7 - 0.4, 0, 1)
    save("trava", mix(mix([64, 78, 34], [118, 128, 60], a), mix([112, 104, 58], [168, 152, 92], a), dry * 0.5) * (0.55 + 0.8 * b)[..., None],
         b + a * 0.5, 3, 768)
    save("zemlja", mix([116, 94, 68], [176, 152, 116], a) * (0.72 + 0.5 * b)[..., None], a * 1.4 + b * 0.6, 3, 512)


if __name__ == "__main__":
    build_patch()
    textures()
