"""Gusti teren (3 m i 0,5 m) i proceduralne teksture za prikaz 1530.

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

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stijena import relief, smooth  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DATA, TEX = ROOT / "public/data", ROOT / "public/tex"
TEX.mkdir(exist_ok=True)
L = json.loads((ROOT / "tools/layout_1530.json").read_text("utf8"))
META = json.loads((DATA / "terrain.json").read_text("utf8"))
OSM = json.loads((DATA / "osm.json").read_text("utf8"))
COARSE = np.fromfile(DATA / "terrain.bin", "<i2").reshape(META["size"], -1) * META["scale"] - META["origin"]["h"]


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
        # sinus ugla prema liniji: uz nju je ±1, a oko krajeva prelazi postepeno, pa padina nema skoka
        side = np.where(hit, (dx * (n - ay) - dy * (e - ax)) / (np.hypot(dx, dy) * d + 1e-9), side)
        for k in range(len(out)):
            out[k] = np.where(hit, values[i - 1][k] + (values[i][k] - values[i - 1][k]) * t, out[k])
    return best, side, out


def polygon(e, n, ring, values):
    """Udaljenost od ruba (− unutra) i vrijednosti interpolirane duž njega."""
    pts = [q[:2] for q in ring]
    d, _, out = along(e, n, pts + pts[:1], values + values[:1])
    inside = np.zeros(e.shape, bool)
    for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
        cross = (ay > n) != (by > n)
        inside ^= cross & (e < (bx - ax) * (n - ay) / ((by - ay) or 1e-9) + ax)
    return np.where(inside, -d, d), out


def shelf(e, n, h, wob, q):
    """Stijena pod zidom: ravno unutar ruba, uz rub stjenovita ivica, pa strm pad do prirodnog tla."""
    d, (foot, fall) = polygon(e, n, q["rub"], [v[2:] for v in q["rub"]])
    _, _, (floor,) = along(e, n, [v[:2] for v in q["pod"]], [v[2:] for v in q["pod"]])
    inner = foot + (floor - foot) * smooth(-1.2, -3.2, d)
    t = np.clip((d + wob * smooth(1, 9, d) * .5 - .7) / fall, 0, 1)
    k = 1 - (t * .35 + smooth(0, 1, t) * .65)  # vrh padine je oštar, dno se smiri
    return np.where(d < 0, inner, h + (np.maximum(foot, h) - h) * k), np.where(d > .3, k, 0), d


def surface(e, n, step, known=None):
    """Oblik tla u tačkama mreže. `known` prenosi visine zaravni s grube mreže na finu."""
    levels = {} if known is None else known
    h = bicubic(e, n)
    wob = (fbm(e, n, 26, 3) - 0.5) * 8

    # Sedlo između Tabora i osmougaone kule, pa stijena pod gradom i pod Taborom.
    d, side, (level, width) = along(e, n, [q[:2] for q in L["sedlo"]], [q[2:] for q in L["sedlo"]])
    fall = np.where(side < 0, 14.0, 26.0)
    k = 1 - smooth(0, 1, np.clip((d + wob * smooth(0, 6, d - width) - width) / fall, 0, 1))
    h = h + (np.where(d < width, level, np.maximum(level, h)) - h) * k
    crag = np.where(d > width, k, 0)
    h, c1, dt = shelf(e, n, h, wob, L["tabor"])
    h, c2, dg = shelf(e, n, h, wob, L["grad"])
    crag = np.maximum.reduce([crag * (np.minimum(dt, dg) > 0), c1 * (dg > 0), c2])

    # Ljubica: strma prema tvrđavi i gradu, blaga prema sjeverozapadu.
    pd, ps, (plev, pwid) = along(e, n, [a[:2] for a in L["peak"]], [a[2:] for a in L["peak"]])
    pf = 75.0 - 53.0 * smooth(-.75, .55, ps)
    pk = 1 - smooth(0, 1, np.clip((pd + wob - pwid) / pf, 0, 1))
    h = h + (np.maximum(plev, h) - h) * pk
    crag = np.maximum(crag, np.where(pd > pwid, pk, 0))

    # Kamen koji na maketi viri iz tla unutar zidova
    for ce, cn, r, up in L["gromade"]:
        dd = np.hypot(e - ce, n - cn) + (fbm(e, n, 6, 40) - 0.5) * 4
        bump = 1 - smooth(r * 0.45, r * 1.25, dd)
        h, crag = h + up * bump, np.maximum(crag, bump)

    # Terase i zaravni
    def pad(name, at, r, lev, blend, k=1.0):
        nonlocal h
        dd = np.hypot(e - at[0], n - at[1])
        if known is None:
            levels[name] = float(h[np.unravel_index(np.argmin(dd), dd.shape)]) if lev is None else lev
        h = h + (levels[name] - h) * (1 - smooth(r, r + blend, dd)) * k

    for q in L["pads"]:
        pad(q["name"], q["at"], q["r"], q["level"], q["blend"])
    for i, q in enumerate(L["houses"]):
        # Kuće s ostavom ulaze u padinu, pa im teren ostaje kos; brvnare i staje stoje na zaravni
        pad(f"house{i}", q["at"], max(q["size"]) * 0.55, None, 5, .38 if q["tip"] in "AD" else .8)

    # Put: blago usječen, poprečno ravan. Posljednji dio, uz stijenu do kapije, usječen je kao polica.
    path_d, _, _ = along(e, n, L["path"])
    lane_d, _, _ = along(e, n, L["lane"])
    walk_d, _, _ = along(e, n, L["staza"])
    for name, last, r0, r1 in (("bench", L["path"][-L["bench"]:], 1.7, 5.5), ("staza", L["staza"], 1.1, 4)):
        if known is None:
            p = L["patch"]
            z = [float(h[round((p["north"] - q[1]) / step), round((q[0] - p["west"]) / step)]) for q in last]
            for _ in range(3):  # bez naglih stepenica
                z = [z[0], *[(a + 2 * b + c) / 4 for a, b, c in zip(z, z[1:], z[2:])], z[-1]]
            levels[name] = z
        bd, _, (bz,) = along(e, n, last, [[z] for z in levels[name]])
        h = h + (bz - h) * (1 - smooth(r0, r1, bd)) * (np.minimum(dt, dg) > .4)
    way = np.minimum.reduce([path_d, lane_d + 0.6, walk_d + 0.8])
    h -= 0.5 * (1 - smooth(1.5, 5, way)) * (np.minimum(dt, dg) > 4)

    # Rijeka: korito 1,6 m ispod vode, obale se spajaju s terenom.
    rd, _, (wl,) = along(e, n, SANA, [[w] for w in WATER])
    bank = rd + (fbm(e, n, 18, 9) - 0.5) * 5
    target = wl - 1.6 + 3.1 * smooth(11, 19, bank)
    h = target + (h - target) * smooth(14, 95, bank) ** 0.8

    gy, gx = np.gradient(h, step)
    slope = np.hypot(gx, gy)
    near = 1 - smooth(16, 46, np.minimum(dt, dg))  # oko grada je na maketi gola stijena
    rocky = np.clip(smooth(0.75, 1.25, slope) + crag * smooth(0.35, 0.7, slope) + near * smooth(.1, .4, slope), 0, 1)
    rocky *= np.where(n > 60, smooth(90, 150, rd), smooth(22, 40, rd))
    free = smooth(.2, 1.8, np.minimum(dt, dg)) * smooth(1.7, 4.2, way)
    for q in L["pads"] + L["houses"]:
        r = q.get("r") or max(q["size"]) * 0.7
        free = free * smooth(r, r + 5, np.hypot(e - q["at"][0], n - q["at"][1]))
    for q in L["houses"]:  # među kućama je gažena zemlja, ne stijena
        rocky = rocky * smooth(10, 26, np.hypot(e - q["at"][0], n - q["at"][1]))
    h += rocky * free * (fbm(e, n, 17, 21, 4, ridged=True) - 0.55) * 7
    h += free * smooth(20, 40, rd) * (fbm(e, n, 34, 31) - 0.5) * 2.4
    return h, dict(levels=levels, rocky=rocky, crag=crag, free=free, way=way, slope=slope, dt=dt, dg=dg, rd=rd)


SANA = [q for q in OSM["sana"]["en"] if -500 < q[0] < 900 and -600 < q[1] < 900]
WATER = np.minimum.accumulate([float(bicubic(np.array(q[0]), np.array(q[1]))) for q in SANA]).tolist()  # Sana teče ka sjeveru: nivo ne raste


def build_patch():
    p = L["patch"]
    size, step = p["size"], p["step"]
    e, n = np.meshgrid(p["west"] + np.arange(size) * step, p["north"] - np.arange(size) * step)
    e, n = e.astype(float), n.astype(float)
    h, f = surface(e, n, step)
    levels = f["levels"]

    # Na rubu se vraća na grubu mrežu, bez pukotine prema daljem terenu.
    edge = np.minimum.reduce([e - e.min(), e.max() - e, n - n.min(), n.max() - n])
    # Korito Sane ostaje do samog ruba, inače tamo nestane voda (isto radi build_1530_daljina.py s druge strane).
    river = smooth(30, 19, along(e, n, SANA, [[w] for w in WATER])[0])
    h = bicubic(e, n) + (h - bicubic(e, n)) * np.maximum(smooth(0, 45, edge), river)
    h = np.round(h * 50) / 50
    np.round(h * 50).astype("<i2").tofile(DATA / "terrain1530.bin")
    for q in L["insets"]:
        build_inset(q, h, levels, p)
    (DATA / "terrain1530.json").write_text(json.dumps({
        **p, "scale": 0.02, "insets": L["insets"], "river": [[*q, round(w - 0.35, 2)] for q, w in zip(SANA, WATER)],
        "levels": {a: round(b, 2) for a, b in levels.items() if isinstance(b, float) or isinstance(b, int)}}), "utf8")

    # Maska: R put, G stijena, B naselje/gažena zemlja, 1 piksel = 1 čvor
    town = np.zeros_like(h)
    for q in L["houses"]:
        town = np.maximum(town, 1 - smooth(6, 15, np.hypot(e - q["at"][0], n - q["at"][1])))
    camp = L["pads"][-1]
    town = np.maximum(town, 0.55 * (1 - smooth(8, 22, np.hypot(e - camp["at"][0], n - camp["at"][1]))))
    town = np.maximum(town, 0.8 * (1 - smooth(-3, 1, f["dg"])) * smooth(108, 124, e))
    town = np.maximum(town, 0.75 * (1 - smooth(-3, 1, f["dt"])))
    bare = np.zeros_like(h)  # dvorišta: gola, ugažena zemlja nepravilnog ruba
    for x, y, r in L["dvorista"]:
        bare = np.maximum(bare, 1 - smooth(r * .55, r * 1.1, np.hypot(e - x, n - y) + (fbm(e, n, 7, 77) - .5) * r * .9))
    mask = np.dstack([np.maximum((1 - smooth(1.4, 3.6, f["way"])) * (1 - smooth(.8, 1.3, f["slope"])), bare * .9), f["rocky"], town])
    Image.fromarray((mask * 255).astype("u1")).save(DATA / "mask1530.png")
    print("patch", h.min().round(1), h.max().round(1), levels)


def build_inset(q, coarse, levels, p):
    """Fina mreža oko tvrđave i Ljubice: lomljene plohe, pukotine i police krečnjaka.

    Zapis po čvoru: pomak istok, visina, pomak sjever, udubljenost (cm, odnosno 0–1000).
    Uz punu mrežu ide i prorijeđena, dvostruko grublja, za telefon.
    """
    st = q["step"]
    e, n = np.meshgrid(q["west"] + np.arange(q["cols"]) * st, q["north"] - np.arange(q["rows"]) * st)
    e, n = e.astype(float), n.astype(float)
    c, r = (e - p["west"]) / p["step"], (p["north"] - n) / p["step"]
    c0, r0 = np.floor(c).astype(int), np.floor(r).astype(int)
    u, v = c - c0, r - r0
    flat = (coarse[r0, c0] * (1 - u) + coarse[r0, c0 + 1] * u) * (1 - v) + (coarse[r0 + 1, c0] * (1 - u) + coarse[r0 + 1, c0 + 1] * u) * v
    fine, f = surface(e, n, st, levels)
    rim = np.minimum.reduce([e - e.min(), e.max() - e, n - n.min(), n.max() - n])
    base = flat + (fine - flat) * smooth(0, 6, rim)
    gy, gx = np.gradient(base, st)
    steep = np.hypot(gx, gy)
    size = np.sqrt(gx**2 + gy**2 + 1)
    ne, nn, nz = -gx / size, gy / size, 1 / size  # redovi idu ka jugu
    k = np.maximum(f["rocky"] * smooth(0.12, 0.55, steep) * f["free"], f["crag"] * .55 * (np.minimum(f["dt"], f["dg"]) < 0)) * smooth(0, 7, rim)
    d, hollow = (x.reshape(e.shape) for x in relief(np.stack([e, n, base], -1).reshape(-1, 3)))
    d = d * k
    for _ in range(14):  # gdje bi se mreža presavila sama preko sebe, pomak se smanjuje dok ne legne
        x, y = e + d * ne, n + d * nn
        ex, ey, sx, sy = np.diff(x, axis=1), np.diff(y, axis=1), np.diff(x, axis=0), np.diff(y, axis=0)
        bad = np.zeros(e.shape, bool)
        for a, b in ((ex[:-1] * -sy[:, :-1] + ey[:-1] * sx[:, :-1], 0), (ex[1:] * -sy[:, 1:] + ey[1:] * sx[:, 1:], 1)):
            low = a < -.12 * st * st
            for i in (0, 1):
                for j in (0, 1):
                    bad[i:e.shape[0] - 1 + i, j:e.shape[1] - 1 + j] |= low
        if not bad.any():
            break
        d = np.where(bad, d * .6, d)
    print(q["name"], "presavijeno:", int(bad.sum()))
    out = np.dstack([d * ne * 100, (base + d * nz) * 100, d * nn * 100, (.5 + (hollow - .5) * k) * 1000])
    out = np.round(out).astype("<i2")
    out.tofile(DATA / f"stijena-{q['name']}.bin")
    out[::2, ::2].tofile(DATA / f"stijena-{q['name']}-lako.bin")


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


def save(name, colour, height, strength, size_out):
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength
    nrm = np.dstack([-dx, dy, np.ones_like(dx)])
    nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
    for suffix, arr in (("", np.clip(colour, 0, 255)), ("_n", nrm * 127.5 + 127.5)):
        if suffix and name == "zemlja":  # teren reljef računa u šejderu
            continue
        # Drvo za računar je sa snimaka (build_1530_wood.py); računato ide samo telefonu.
        out = TEX / "lako" if name in ("sindra", "daske", "simla") else TEX
        out.mkdir(exist_ok=True)
        Image.fromarray(arr.astype("u1")).resize((size_out, size_out), Image.LANCZOS).save(out / f"{name}{suffix}.webp", quality=84, method=6)


def mix(a, b, t):
    return np.asarray(a, float) * (1 - t[..., None]) + np.asarray(b, float) * t[..., None]


def textures():
    S = 768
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

    # Zemlja
    a, b = tile_fbm(S, 8, 50, 6), tile_noise(S, 256, 55) * 0.6 + tile_noise(S, 128, 57) * 0.4
    save("zemlja", mix([116, 94, 68], [176, 152, 116], a) * (0.72 + 0.5 * b)[..., None], a * 1.4 + b * 0.6, 3, 512)

    # Crijep na krovovima Tabora: pečena glina, tamnija od starosti
    save("crijep", mix([104, 58, 44], [158, 92, 66], a) * (0.7 + 0.45 * b)[..., None] * (0.8 + 0.4 * tile_fbm(S, 4, 71))[..., None], b * .7 + a * .5, 3, 512)


if __name__ == "__main__":
    if "teksture" not in sys.argv:
        build_patch()
    if "teren" not in sys.argv:
        textures()
