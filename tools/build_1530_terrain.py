"""Gusti teren (3 m) i teksture za prikaz 1530.

Polazi od public/data/terrain.bin (Copernicus GLO-30) i dodaje ono što satelitski
model od 30 m ne vidi: stjenoviti greben pod tvrđavom, zaravni pod zgradama, put i
riječnu obalu. Dodaci su zaključeni sa fotografija i drvoreza, nisu izmjereni.
Pokretanje: python tools/build_1530_terrain.py
"""
import json
import sys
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

    # Ljubica: strma prema tvrđavi i gradu, blaga prema sjeverozapadu.
    pd, ps, (plev, pwid) = along(e, n, [a[:2] for a in L["peak"]], [a[2:] for a in L["peak"]])
    pf = np.where(ps > 0, 22.0, 75.0)
    pk = 1 - smooth(0, 1, np.clip((pd + wob - pwid) / pf, 0, 1))
    h = h + (np.maximum(plev, h) - h) * pk
    crag = np.maximum(crag, np.where(pd > pwid, pk, 0))

    # Pojedinačne kamene glavice duž grebena (na fotografijama strše iznad bedema).
    for ce, cn, r, up in [(52, -28, 9, 3), (172, -52, 9, 4), (205, -66, 8, -4), (30, -18, 7, 2.5)]:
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

    for name, at, r in (("keep", (70.5, -47.6), 5), ("palas", (147, -66.3), 9)):  # ravna osnova pod zgradom
        levels[name] = pad(at, r, None, 4)

    # Put: blago usječen, poprečno ravan.
    path_d, _, _ = along(e, n, L["path"])
    lane_d, _, _ = along(e, n, L["lane"])
    # Posljednji dio, uz stijenu do kapije, usječen je kao polica (put uz zid opisuje Zavod USK).
    last = L["path"][-L["bench"]:]
    at = [float(h[round((p["north"] - q[1]) / step), round((q[0] - p["west"]) / step)]) for q in last]
    bench_d, _, (bench,) = along(e, n, last, [[z] for z in at])
    h = h + (bench - h) * (1 - smooth(2.2, 7, bench_d))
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
    calm = np.minimum(free, smooth(0, 30, edge))
    build_insets(np.round(h * 50) / 50, rocky * calm, p)
    (DATA / "terrain1530.json").write_text(json.dumps({
        **p, "scale": 0.02, "insets": L["insets"], "river": [[*q, round(w - 0.35, 2)] for q, w in zip(sana, water)],
        "levels": {a: round(b, 2) for a, b in levels.items()}}), "utf8")

    # Maska: R put, G stijena, B naselje/gažena zemlja, 1 piksel = 1 čvor
    town = np.zeros_like(h)
    for q in L["houses"]:
        town = np.maximum(town, 1 - smooth(6, 15, np.hypot(e - q["at"][0], n - q["at"][1])))
    camp = L["pads"][-1]
    town = np.maximum(town, 0.55 * (1 - smooth(8, 22, np.hypot(e - camp["at"][0], n - camp["at"][1]))))
    town = np.maximum(town, 0.8 * (1 - smooth(-3, 2, d - width)))
    mask = np.dstack([(1 - smooth(1.4, 3.6, way)) * (1 - smooth(.7, 1.2, slope)), rocky, town])
    Image.fromarray((mask * 255).astype("u1")).save(DATA / "mask1530.png")
    print("patch", h.min().round(1), h.max().round(1), levels)


def build_insets(h, rocky, p):
    """Mreža od 1 m oko tvrđave i Ljubice: žlijebovi, pukotine i police krečnjaka.

    Satelitski reljef ih ne vidi; oblik je izmišljen po izgledu stijene na fotografijama.
    Zapis po čvoru: pomak istok, visina, pomak sjever, udubljenost (cm, odnosno 0–1000).
    """
    step = p["step"]

    def sample(grid, c, r, cubic):
        c0, r0 = np.clip(np.floor(c).astype(int), 1, p["size"] - 3), np.clip(np.floor(r).astype(int), 1, p["size"] - 3)
        u, v = c - c0, r - r0
        w = (lambda t: [(-t + 2*t**2 - t**3) / 2, (2 - 5*t**2 + 3*t**3) / 2, (t + 4*t**2 - 3*t**3) / 2, (t**3 - t**2) / 2]) if cubic else (lambda t: [0 * t, 1 - t, t, 0 * t])
        wu, wv = w(u), w(v)
        return sum(wv[j] * sum(wu[i] * grid[r0 + j - 1, c0 + i - 1] for i in range(4)) for j in range(4))

    for q in L["insets"]:
        e, n = np.meshgrid(q["west"] + np.arange(q["cols"]), q["north"] - np.arange(q["rows"]))
        e, n = e.astype(float), n.astype(float)
        c, r = (e - p["west"]) / step, (p["north"] - n) / step
        flat, soft = sample(h, c, r, False), sample(h, c, r, True)
        rim = np.minimum.reduce([e - e.min(), e.max() - e, n - n.min(), n.max() - n])
        base = flat + (soft - flat) * smooth(0, 6, rim)
        gy, gx = np.gradient(base)
        steep = np.hypot(gx, gy)
        k = np.clip(sample(rocky, c, r, False), 0, 1) * smooth(0.35, 0.95, steep) * smooth(0, 7, rim)
        size = np.sqrt(gx**2 + gy**2 + 1)
        ne, nn, nz = -gx / size, gy / size, 1 / size  # redovi idu ka jugu
        # Uz stijenu se mjeri i visina, da se žlijebovi ne razvuku po strmini.
        a, b = e * 0.8 + n * 0.6, n * 0.8 - e * 0.6
        flute = fbm(a + base * 0.12, b * 0.25 + base * 0.16, 7.5, 61, 4, ridged=True)
        block = fbm(a + base * 0.35, b + base * 0.5, 5.5, 71, 3)
        cleft = smooth(0.0, 0.16, np.abs(2 * fbm(a, b * 0.4 + base * 0.1, 15, 81, 3) - 1))
        shelf = np.abs(((base + 5 * fbm(e, n, 22, 91)) / 6.5) % 1 - 0.5) * 2
        d = k * ((flute - 0.5) * 2.4 + (block - 0.5) * 2.2 - (1 - cleft) * 2.1 + (shelf - 0.5) * 0.9)
        z = base + d * nz
        wide = z.copy()
        for _ in range(14):
            pad = np.pad(wide, 1, "edge")
            wide = (pad[:-2, 1:-1] + pad[2:, 1:-1] + pad[1:-1, :-2] + pad[1:-1, 2:]) / 4
        hollow = np.clip(0.5 + (wide - z) * 0.45 + (1 - cleft) * k * 0.3, 0, 1)
        out = np.dstack([d * ne * 100, z * 100, d * nn * 100, hollow * 1000])
        np.round(out).astype("<i2").tofile(DATA / f"stijena-{q['name']}.bin")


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
        Image.fromarray(arr.astype("u1")).resize((size_out, size_out), Image.LANCZOS).save(TEX / f"{name}{suffix}.webp", quality=84, method=6)


def mix(a, b, t):
    return np.asarray(a, float) * (1 - t[..., None]) + np.asarray(b, float) * t[..., None]


def masonry(name, seed, metres, courses, width, smear, light, dark, mortar):
    """Zid od lomljenog kamena u približnim redovima; pločica pokriva `metres` metara."""
    n, rng = 1024, np.random.default_rng(seed)
    y, x = np.mgrid[0:n, 0:n] * metres / n
    wave = lambda cells, k, amp: (tile_fbm(n, cells, seed * 10 + k, 4) - 0.5) * amp
    y2, x2 = (y + wave(5, 1, .22) + wave(22, 2, .07)) % metres, (x + wave(6, 3, .16) + wave(24, 4, .06)) % metres
    h = rng.uniform(.65, 1.45, courses)
    top = np.concatenate([[0], np.cumsum(h / h.sum() * metres)])
    row = np.clip(np.searchsorted(top, y2, "right") - 1, 0, courses - 1)
    edge, tone, hue, lift, tx, ty = (np.zeros((n, n)) for _ in range(6))
    warm = np.zeros((n, n))
    for r in range(courses):
        w = []
        while sum(w) < metres:
            w.append(rng.uniform(*width) * (0.75 + 0.5 * h[r]))
        w = np.array(w) * metres / sum(w)
        cut = np.concatenate([[0], np.cumsum(w)])
        m = row == r
        lean = (y2[m] - top[r]) * rng.uniform(-.25, .25)
        xs = (x2[m] + rng.uniform(0, metres) + lean) % metres
        i = np.clip(np.searchsorted(cut, xs, "right") - 1, 0, len(w) - 1)
        k = len(w)
        # Neka mjesta u redu imaju dva tanja kamena jedan na drugom
        split = np.where(rng.random(k) < .22, rng.uniform(.38, .62, k), 2.0)
        t = (y2[m] - top[r]) / (top[r + 1] - top[r])
        low = t > split[i]
        y0 = np.where(low, split[i], 0) * (top[r + 1] - top[r])
        y1 = np.where(low | (split[i] > 1), 1, split[i]) * (top[r + 1] - top[r])
        cx, cy = (cut[i] + cut[i + 1]) / 2, (y0 + y1) / 2
        hx, hy = (cut[i + 1] - cut[i]) / 2, (y1 - y0) / 2
        rad = np.minimum(hx, hy) * .62
        dx, dy = np.abs(xs - cx) - hx + rad, np.abs(y2[m] - top[r] - cy) - hy + rad
        edge[m] = rad - np.hypot(np.maximum(dx, 0), np.maximum(dy, 0)) - np.minimum(np.maximum(dx, dy), 0)
        pick = lambda: np.where(low, rng.random(k)[i], rng.random(k)[i])
        tone[m], hue[m], lift[m], warm[m] = pick(), pick(), pick(), pick()
        tx[m], ty[m] = (pick() - .5) * (xs - cx) / hx, (pick() - .5) * (y2[m] - top[r] - cy) / hy
    grain, pits = tile_fbm(n, 90, seed + 7, 4), tile_fbm(n, 30, seed + 8, 5)
    body = smooth(0, .045, edge + (pits - .5) * .03)
    height = body * (.62 + .25 * lift + .3 * tx + .3 * ty) + body * ((pits - .5) * .5 + (grain - .5) * .22)
    level = .30 + smear * .42 + (tile_fbm(n, 7, seed + 9, 5) - .5) * (.5 + smear * .55) + (grain - .5) * .12
    cover = smooth(-.05, .07, level - height)  # malter prekriva sve što je niže od njega
    height = np.maximum(height, level)
    stone = mix(dark, light, np.clip(.32 + .62 * tone + (pits - .5) * .7, 0, 1))
    stone *= 1 + (hue[..., None] - .5) * np.array([.05, .01, -.09])
    stone = np.where((warm > .84)[..., None], stone * [1.02, .95, .85], stone)
    col = stone * (.80 + .4 * grain)[..., None] * (1 - cover[..., None]) + np.asarray(mortar, float) * (.78 + .22 * grain + .25 * (pits - .5))[..., None] * cover[..., None]
    pit = height.copy()
    for s in (2, 4, 7):  # gruba zaklonjenost spojnica
        pit += sum(np.roll(height, d, a) for d, a in ((s, 0), (-s, 0), (s, 1), (-s, 1)))
    shade = np.clip(1 + (height - pit / 13) * 1.15, .45, 1.12)
    stain = tile_fbm(n, 4, seed + 11, 5)
    save(name, col * shade[..., None] * (.86 + .28 * stain)[..., None], height, 7, 1024)


def textures():
    S = 768
    rng = np.random.default_rng(5)
    # Kula: sitan lomljen krečnjak, malter razmazan preko spojnica. Bedem: veći sivi kamen, duboke spojnice.
    masonry("kamen", 5, 4.0, 19, (0.16, 0.46), 0.30, [222, 217, 205], [150, 143, 129], [205, 198, 183])
    masonry("bedem", 9, 4.0, 13, (0.22, 0.62), 0.16, [186, 181, 168], [116, 110, 98], [150, 141, 122])

    # Šindra: 6 redova na 2 m, cijepana i posivjela
    y, x = np.mgrid[0:S, 0:S] / S
    R, C = 6, 9
    row = np.floor(y * R).astype(int)
    fy = y * R - row
    cx = x * C + np.random.default_rng(1).random(R)[row]
    col = np.floor(cx).astype(int) % C
    fx = cx - np.floor(cx)
    t = np.random.default_rng(2).random((R, C))[row, col]
    fibre = tile_fbm(S, 8, 11)[:, :] * 0.4 + np.tile(tile_noise(S, 128, 12)[:1], (S, 1)) * 0.6
    gap = smooth(0.0, 0.07, np.minimum(fx, 1 - fx)) * smooth(0, 0.1, 1 - fy + (t - .5) * .12)
    col3 = mix([112, 107, 101], [178, 172, 163], t) * (0.62 + 0.62 * fibre)[..., None] * (0.3 + 0.7 * gap)[..., None]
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

    # Cijepana šindra na kulama: isto drvo, posivjelo od kiše
    save("simla", mix([104, 101, 96], [170, 165, 156], t) * (0.6 + 0.7 * fibre)[..., None] * (0.25 + 0.75 * gap)[..., None],
         gap + fibre * 0.5, 4, 512)

    # Krečni malter
    g1, g2 = tile_fbm(S, 6, 20), tile_fbm(S, 64, 21, 3)
    save("malter", np.array([226, 214, 190]) * (0.72 + 0.34 * g1 + 0.12 * g2)[..., None], g2 * 0.6 + g1 * 0.6, 3, 512)

    # Stijena: svijetli krečnjak, okomiti žlijebovi od vode, oštre pukotine, topli i tamni zalivi
    n = 1024
    a = tile_fbm(n, 4, 30, 7)
    yy, xx = np.mgrid[0:n, 0:n]
    wx = (xx + (tile_fbm(n, 5, 38) - 0.5) * 260).astype(int) % n
    wy = (yy + (tile_fbm(n, 4, 39) - 0.5) * 200).astype(int) % n
    stretch = (yy // 4 + (tile_fbm(n, 4, 37) * 90).astype(int)) % n
    flute = tile_fbm(n, 9, 36, 6)[stretch, wx]
    ridge = sum((1 - np.abs(2 * tile_fbm(n, 4 * 2**o, 44 + o, 5 - min(o, 3))[(wy, wx) if o < 2 else (yy, xx)] - 1)) * .42**o for o in range(3)) / 1.6
    # Oštro lomljene plohe
    f1, f2, idx = voronoi(256, np.random.default_rng(46).random((90, 2)), .55)
    big = lambda m, how: np.array(Image.fromarray(m.astype("f4")).resize((n, n), how))
    pick = np.random.default_rng(47).random((90, 3))
    jx, jy = (xx + (tile_fbm(n, 22, 50, 5) - .5) * 90).astype(int) % n, (yy + (tile_fbm(n, 22, 51, 5) - .5) * 90).astype(int) % n
    cell = big(idx, Image.NEAREST).astype(int)[jy, jx]
    seam = big(f2 - f1, Image.BICUBIC)[jy, jx]
    plane = pick[cell, 0] + (pick[cell, 1] - .5) * .5 * np.sin(xx * 6.283 / n * 4) + (pick[cell, 2] - .5) * .5 * np.sin(yy * 6.283 / n * 4)
    chip, grain = tile_fbm(n, 26, 47, 5), tile_noise(n, 512, 48) * .5 + tile_noise(n, 256, 49) * .5
    crack = smooth(0, .02, seam) * .5 + .5
    height = flute * .9 + ridge * 1.1 + plane * .42 + chip * .45 + grain * .04 - (1 - crack) * .5
    pit = height.copy()
    for d in (6, 14, 30):
        pit += sum(np.roll(height, k, ax) for k, ax in ((d, 0), (-d, 0), (d, 1), (-d, 1)))
    cavity = np.clip(.98 + (height - pit / 13) * 1.25, .45, 1.16)
    rock = mix([156, 155, 149], [205, 202, 193], np.clip(a * 1.8 - 0.4, 0, 1))
    rock = rock * (1 - 0.20 * smooth(0.56, 0.80, tile_fbm(n, 5, 49, 5))[..., None] * np.array([0.10, 0.45, 1.0]))
    rock = rock * (1 - 0.34 * smooth(0.55, 0.78, tile_fbm(n, 6, 52, 6)[stretch, xx])[..., None])
    save("stijena", rock * (cavity * (.94 + .12 * grain))[..., None], height, 6, 1024)

    # Trava i zemlja
    a, b = tile_fbm(S, 8, 50, 6), tile_noise(S, 256, 55) * 0.6 + tile_noise(S, 128, 57) * 0.4
    dry = np.clip(tile_fbm(S, 5, 58) * 1.7 - 0.4, 0, 1)
    save("trava", mix(mix([64, 78, 34], [118, 128, 60], a), mix([112, 104, 58], [168, 152, 92], a), dry * 0.5) * (0.55 + 0.8 * b)[..., None],
         b + a * 0.5, 3, 768)
    save("zemlja", mix([116, 94, 68], [176, 152, 116], a) * (0.72 + 0.5 * b)[..., None], a * 1.4 + b * 0.6, 3, 512)


if __name__ == "__main__":
    if "teksture" not in sys.argv:
        build_patch()
    if "teren" not in sys.argv:
        textures()
