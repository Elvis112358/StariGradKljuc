"""Od proračuna iz peci.py pravi slike i mrežu za stranicu (public/film/tvrdjava/).
  python tools/film/peci_slike.py <radni folder>/pec <izlaz> <dio> [<dio> ...]

Boja ostaje linearna, zapisana kao korijen (veća preciznost u sjeni): vrijednost = (tačka/255)^2 * RASPON."""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

RASPON = 1.6
SUNCE = (0.3, 1.0)  # logaritam svjetla: ispod prvog je sjena, iznad drugog puno sunce
KRECNJAK = np.array([1.22, 1.11, .92], "f4")  # boja kamena u odnosu na svjetlinu snimka
SIVO = np.array([1.07, .99, .85], "f4")  # posivjelo drvo; zbir s težinama za svjetlinu je 1
DUBOKO = -1.75  # ispod ovog logaritma svjetla je duboka sjena
SJENA = np.array([1.52, 1.55, 1.63], "f4")
# koje predmete iz prizora snimljena ploha zamjenjuje i gdje (kao DIJELOVI u peci.py); "rub" je širina na kojoj se pretapa u živi model
STIJENE = "doksat|stijena2|gromade"
UMJESTO = {
    "kula": dict(ime="tvrdjava_", krug=[71, -48, 11.5]),
    "kula-stijena": dict(ime=STIJENE + "|tlo", okvir=[51, 91, -68, -28], rub=6),
    "grad": dict(ime="tvrdjava_"),
    "grad-dopuna": dict(ime="samo-dopuna"),
    "tabor": dict(ime="tabor_"),
    "ljubica": dict(ime="ljubica_", kasnije=True),
    "podgradje": dict(ime="podgradje_(?!slama|greda_oblo|gvozdje_oblo|lonac|zar)", dio=[82, 188, 97, 200], kasnije=True),  # kasnije: učita se poslije tvrđave, da prvi klik ne čeka
    "stijene": dict(ime=STIJENE, okvir=[40, 215, -110, 5], rub=6),
    "unutra": dict(ime="unutra_"),
    "litica": dict(ime="tlo", okvir=[42, 213, -123, 8], rub=9),
}
# koji snimak kamena ili drveta nosi materijal: iz njega stranica izbliza dodaje oštrinu koje u ispečenoj slici nema
SNIMAK = {"kamen": "kamen", "bedem": "bedem", "malter": "malter", "tesan": "malter", "simla": "simla", "crijep": "crijep", "sindra": "sindra", "daske": "daske", "vrata": "daske",
          "greda": "brvno", "brvno": "brvno", "brvno2": "brvno", "celo": "brvno", "slama": "slama"}
POSIVJELO = {"simla", "sindra", "greda", "brvno", "brvno2", "celo"}
DRVO = {"simla", "sindra", "daske", "greda", "vrata", "brvno", "brvno2", "celo", "slama"}
GUSTOCA = {"podgradje": 26, "unutra": 72}  # tačaka po metru, kao u peci.py; ostalo je 40
src, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)


def calm(c, a):
    """Boja se zagladi, a svjetlina ostaje oštra: nestaje šareno zrno iz proračuna, a sažimanje u BC1 ne pravi mrlje."""
    l = np.maximum(c @ np.array([.3, .6, .1], "f4"), 1e-4)
    w = np.minimum(l, 1.) * a
    blur = lambda x: cv2.GaussianBlur(x, (0, 0), 1.8)
    tint = blur(c / l[..., None] * w[..., None]) / np.maximum(blur(w), 1e-6)[..., None]
    return np.where((a > .5)[..., None], tint * l[..., None], c)


def uncover(light, b, a, dark=-3.0, reach=70):
    """Gdje se dvije plohe skoro poklapaju (zubac i zid ispod njega), svjetlo je ispečeno crno iako se ploha vidi.
    Takvo mjesto dobija svjetlo svog vidljivog dijela; boja kamena ostaje njegova. Crni otvori se ne diraju."""
    w = np.array([.3, .6, .1], "f4")
    inside = a > .5
    low = cv2.blur(np.where(inside[..., None], light, 0), (3, 3)) @ w / np.maximum(cv2.blur(inside.astype("f4"), (3, 3)), 1e-3)
    bad = cv2.dilate(((low < dark) & inside & (cv2.blur(b @ w, (9, 9)) > .03)).astype("u1"), np.ones((7, 7), "u1")).astype(bool) & inside
    half = lambda x: x[::2, ::2].copy()
    good, todo = half(inside & ~bad), half(bad)
    c, k = half(light) * good[..., None], np.ones((3, 3), "f4")
    for _ in range(reach):
        n = cv2.filter2D(good.astype("f4"), -1, k, borderType=cv2.BORDER_CONSTANT)
        new = todo & (n > 0)
        if not new.any():
            break
        c[new] = cv2.filter2D(c, -1, k, borderType=cv2.BORDER_CONSTANT)[new] / n[new][:, None]
        good |= new
        todo &= ~new
    size = (a.shape[1], a.shape[0])
    c, got = cv2.resize(c, size, interpolation=cv2.INTER_NEAREST), cv2.resize(good.astype("u1"), size, interpolation=cv2.INTER_NEAREST).astype(bool)
    return np.where((bad & got)[..., None], c, light)


def hue(light, lum, inside, own=.35, wide=36):
    """Boja svjetla bez zrna: prosjek za istu jačinu svjetla, uz malo razlike po mjestu (odsjaj tla i susjednog zida)."""
    on = inside > .5
    d = np.clip(light - lum[..., None], -.6, .6)
    bins = np.linspace(-4, 1.6, 29)
    at = np.clip(np.digitize(lum[on], bins), 1, 28) - 1
    n = np.bincount(at, minlength=28) + 1e-3
    mean = np.stack([np.bincount(at, d[..., i][on], 28) / n for i in range(3)], -1)
    keep = n > 500
    mid = (bins[:-1] + bins[1:]) / 2
    flat = np.stack([np.interp(lum, mid[keep], mean[keep, i]) for i in range(3)], -1).astype("f4")
    size = (lum.shape[1] // 4, lum.shape[0] // 4)
    low = lambda x: cv2.GaussianBlur(cv2.resize(x, size, interpolation=cv2.INTER_AREA), (0, 0), wide / 4)
    near = low((d - flat) * inside[..., None]) / np.maximum(low(inside), 1e-3)[..., None]
    return flat + own * cv2.resize(near, (lum.shape[1], lum.shape[0]), interpolation=cv2.INTER_LINEAR)


def clean(c, albedo, a, wood, old):
    """Zrno iz proračuna je u svjetlu, a ne u boji kamena: svjetlo se izdvoji, u sjeni zagladi i vrati na oštru boju.
    Na suncu ostaje kako je, jer tu zrna nema, a reljef kamena se vidi.
    Uz to se kamen sa snimka, koji je smeđ, približi svijetlom krečnjaku tvrđave, a sjena dobije hladnije svjetlo neba, kako je i oko vidi."""
    b = np.maximum(albedo, .004)
    light = np.log(np.clip(c / b, 1e-3, 1e3)).astype("f4")
    light = uncover(light, b, a)
    light[a < .5] = -30  # susjedni komad se ne miješa
    soft = light
    for near_, wide in ((1.4, 2.5), (.5, 3.)):
        soft = cv2.bilateralFilter(soft, 13, near_, wide)
    lum = soft @ np.array([.3, .6, .1], "f4")
    inside = (a > .5).astype("f4")
    tint = hue(soft, lum, inside)  # šarene mrlje su zrno i razlika između dva proračuna na ivici mahovine
    lum = np.where(lum < DUBOKO, DUBOKO + (lum - DUBOKO) * .62, lum)  # oko se u hladu privikne: najdublja sjena se malo podigne
    soft = lum[..., None] + tint
    light = (light @ np.array([.3, .6, .1], "f4"))[..., None] + tint
    sun = np.clip((lum - SUNCE[0]) / (SUNCE[1] - SUNCE[0]), 0, 1)[..., None]
    own = b[..., 0] / b[..., 1]  # crijep i daske su mnogo crveniji od kamena, pa se o njima odlučuje tačku po tačku
    even = cv2.GaussianBlur(b * (inside * (own < 1.7))[..., None], (0, 0), 9)  # a o kamenu za cijeli komad, da ne ostane šaren
    red = np.where(own < 1.7, even[..., 0] / np.maximum(even[..., 1], 1e-5), own)
    stone = np.clip((1.42 - red) / .12, 0, 1)[..., None] * (1 - wood[..., None])  # crijep ostaje crven, a posivjelo drvo drvo
    level = (b @ np.array([.3, .6, .1], "f4"))[..., None]
    b = b + (level * (SIVO + (b / level - SIVO) * .3) - b) * old[..., None]  # na 40 tačaka po metru boje pojedinih daščica izgledaju kao mrlje
    grey = level * KRECNJAK
    b = b + (b * .45 + grey * .55 - b) * stone
    tone = b @ np.array([.3, .6, .1], "f4")  # na punom suncu kamen ne smije izblijediti: malo tamniji i s jačim fugama
    even = cv2.GaussianBlur(tone * inside, (0, 0), 30) / np.maximum(cv2.GaussianBlur(inside, (0, 0), 30), 1e-4)
    b = b * (1 + (.74 * np.clip(tone / np.maximum(even, 1e-4), .3, 2.) ** .5 - 1)[..., None] * stone * sun)
    b = b * (1 - .2 * wood[..., None] * sun)
    return np.where((a > .5)[..., None], np.exp(soft + (light - soft) * sun) * b * (1 + (SJENA - 1) * (1 - sun)), c)


def indoors(c, albedo, a, open_):
    """Soba: na suncu je sto puta svjetlije nego u uglu. Oko se u sobi privikne, pa se svjetlo iz sjene podigne, a sunčana mrlja i svjetlo kroz vrata ostaju.
    `open_` (0 do 1) su plohe pod vedrim nebom, stepenice kapije: tu je dizanje manje, da se slože sa zidovima izvana."""
    b, w = np.maximum(albedo, .004), np.array([.3, .6, .1], "f4")
    light = np.log(np.clip(c / b, 1e-4, 1e3)).astype("f4")
    light[a < .5] = -30
    soft = light
    for near_, wide in ((1.6, 3.), (.6, 4.)):
        soft = cv2.bilateralFilter(soft, 15, near_, wide)
    e, sharp = np.exp(soft), np.exp(light @ w)
    lum = e @ w
    inside = (a > .5).astype("f4")
    n = np.maximum(cv2.GaussianBlur(inside, (0, 0), 7), 1e-3)
    tint = np.stack([cv2.GaussianBlur(np.where(a > .5, e[..., i] / np.maximum(lum, 1e-6), 0), (0, 0), 7) / n for i in range(3)], -1)
    tint = 1 + (tint - 1) * .72  # topla vatra, ali zid ne smije postati narandžast
    sun = np.clip((np.log(np.maximum(lum, 1e-6)) - .2) / .8, 0, 1)
    lum = lum + (np.minimum(sharp, 6) - lum) * sun
    up = .95 * (1 - np.exp(-lum * (6.5 - 4.5 * open_) / .95)) * np.exp(-lum * .9)
    return np.where((a > .5)[..., None], b * (lum + up * (1 - .6 * open_))[..., None] * tint, c)


def fill(c, a):
    """Prazno između komada popuni bojom susjeda, da umanjena slika ne dobije tamne rubove."""
    levels = [(c * a[..., None], a)]
    while min(levels[-1][1].shape) > 4:
        p, w = levels[-1]
        size = ((p.shape[1] + 1) // 2, (p.shape[0] + 1) // 2)
        levels.append((cv2.resize(p, size, interpolation=cv2.INTER_AREA), cv2.resize(w, size, interpolation=cv2.INTER_AREA)))
    p, w = levels.pop()
    low = p / np.maximum(w, 1e-6)[..., None]
    while levels:
        p, w = levels.pop()
        low = cv2.resize(low, (p.shape[1], p.shape[0]), interpolation=cv2.INTER_LINEAR)
        k = np.clip(w * 4, 0, 1)[..., None]
        low = p / np.maximum(w, 1e-6)[..., None] * k + low * (1 - k)
    return low


def surface(c, solid, dark=.006, reach=40):
    """Dio plohe koji je zakopan u zid ispekao se crno; dobija boju svog vidljivog dijela, a ne crnu crtu uz ivicu.
    Širi se samo po punim tačkama, pa ne prelazi na susjedni komad."""
    good = (solid > .5) & (c.max(-1) > dark)
    todo = (solid > .5) & ~good
    c = c * good[..., None]
    k = np.ones((3, 3), "f4")
    for _ in range(reach):
        w = cv2.filter2D(good.astype("f4"), -1, k, borderType=cv2.BORDER_CONSTANT)
        new = todo & (w > 0)
        if not new.any():
            break
        v = cv2.filter2D(c, -1, k, borderType=cv2.BORDER_CONSTANT)
        c[new] = v[new] / w[new][:, None]
        good |= new
        todo &= ~new
    return c


info_path = out / f"{out.name}.json"
info = json.loads(info_path.read_text("utf8")) if info_path.exists() else {}
for name in sys.argv[3:]:
    d = np.load(src / f"{name}.npz")
    P, uv, page = d["tocke"], d["uv"], d["strana"]
    uv = np.stack([uv[..., 0], 1 - uv[..., 1]], -1)  # slika počinje gornjim redom
    pages = int(page.max()) + 1
    skip = np.zeros(len(P), bool)
    if (src / f"{name}-mimo.npz").exists():  # ove plohe dolaze u dopuni, okrenute na pravu stranu
        key = lambda x: np.round(x * 200).astype("i8") @ np.array([1, 1 << 20, 1 << 40])
        skip = np.isin(key(P.mean(1)), key(np.load(src / f"{name}-mimo.npz")["sredine"]))
        print(name, "u dopuni", int(skip.sum()))
    for k in range(pages):
        a = np.load(src / f"{name}-{k}.npy").astype("f4")
        solid = (a[..., 3] > .5).astype("f4")
        c = np.clip(a[..., :3], 0, None)
        # Kad se promijeni samo materijal, svjetlo ostaje: slika se preračuna s boje pri kojoj je ispečena na novu.
        if (src / f"{name}-boja-stara-{k}.npy").exists():
            c = c * np.clip(np.load(src / f"{name}-boja-{k}.npy")[..., :3].astype("f4") / np.maximum(np.load(src / f"{name}-boja-stara-{k}.npy")[..., :3].astype("f4"), .004), 0, 8)
        if not (src / f"{name}-boja-{k}.npy").exists():
            c = surface(c, solid)
        else:
            def drawn(which):
                m = np.zeros(a.shape[:2], "u1")
                for t in uv[(page == k) & which]:
                    cv2.fillConvexPoly(m, np.round(t * [a.shape[1], a.shape[0]]).astype("i4"), 1)
                return cv2.dilate(m, np.ones((3, 3), "u1")).astype("f4")
            painted = lambda kinds: drawn(np.array([str(x).split(".")[0] in kinds for x in d["mat"]])[d["vrsta"]])
            if name == "unutra":
                mid = P.mean(1)
                c = indoors(c, np.load(src / f"{name}-boja-{k}.npy")[..., :3].astype("f4"), solid, drawn((mid[:, 1] < -48) & (mid[:, 1] > -60) & (mid[:, 0] > 111) & (mid[:, 0] < 122) & (mid[:, 2] < -8)))
            else:
                c = clean(c, np.load(src / f"{name}-boja-{k}.npy")[..., :3].astype("f4"), solid, painted(DRVO), painted(POSIVJELO))
        c = fill(calm(c, solid), solid)
        im = np.sqrt(np.clip(c / RASPON, 0, 1)) * 255
        Image.fromarray((im + .5).astype("u1")).save(out / f"{name}-{k}.webp", quality=84, method=5)
        print(name, k, a.shape[:2], "popunjeno", round(float(solid.mean()), 2), "preko raspona", round(float((c.max(-1) > RASPON).mean()), 4), (out / f"{name}-{k}.webp").stat().st_size // 1024, "KB")
    for k in range(pages):
        f = src / f"{name}-maska-{k}.npy"
        if f.exists():
            m = np.clip(np.load(f)[..., 0].astype("f4"), 0, 1)
            Image.fromarray((m * 255 + .5).astype("u1")).save(out / f"{name}-{k}-m.webp", quality=60, method=5)
            print("maska", k, (out / f"{name}-{k}-m.webp").stat().st_size // 1024, "KB")
    lo = P.reshape(-1, 3).min(0)
    step = float((P.reshape(-1, 3).max(0) - lo).max() / 65535)
    q = np.round((P - lo) / step).astype("u2")
    t = np.round(uv * 65535).astype("u2")
    tile = d["uvt"].astype("f8") * 256
    names = [str(m).split(".")[0] for m in d["mat"]]
    kind = d["vrsta"]
    edge, span = np.linalg.norm(P[:, 1] - P[:, 0], axis=1), np.linalg.norm(tile[:, 1] - tile[:, 0], axis=1)
    groups = {}
    for i, m in enumerate(names):
        pick = kind == i
        snap = SNIMAK.get(m)
        size = round(float(np.median(edge[pick & (span > .01)] / span[pick & (span > .01)])), 1) if snap and (pick & (span > .01)).any() else 0
        for k in range(pages):
            hit = pick & (page == k) & ~skip
            if hit.any():
                groups.setdefault((k, snap if size else None, size), []).append(np.flatnonzero(hit))
    # snimak se ponavlja, pa se cijeli brojevi mogu oduzeti: ostaje mali raspon koji staje u 16 bita
    tile -= np.floor(tile.min(1, keepdims=True) / 8) * 8
    top = float(tile.max()) + 1e-6
    w = np.round(tile / top * 65535).astype("u2")
    parts, V, I = [], [], []
    for (k, snap, size), rows in sorted(groups.items(), key=lambda g: (g[0][0], str(g[0][1]), g[0][2])):
        rows = np.concatenate(rows)
        v = np.concatenate([q[rows], t[rows], w[rows] if snap else w[rows] * 0], -1).reshape(-1, 7)
        u, inv = np.unique(v, axis=0, return_inverse=True)
        tri = inv.ravel().reshape(-1, 3)
        tri = tri[(tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2])]
        # redoslijed vrhova po prvoj upotrebi: manja datoteka i brže crtanje
        first = np.full(len(u), 1 << 30)
        np.minimum.at(first, tri.ravel(), np.arange(tri.size))
        rank = np.argsort(first, kind="stable")
        back = np.empty(len(u), int)
        back[rank] = np.arange(len(u))
        V.append(u[rank])
        I.append(back[tri])
        parts.append(dict(slika=k, tacaka=len(u), trouglova=len(tri), **(dict(snimak=snap, metara=size) if snap else {})))
    raw = b"".join(x.astype("<u2").tobytes() for x in V) + b"\0" * ((-sum(x.size for x in V) * 2) % 4) + b"".join(x.astype("<u4").tobytes() for x in I)
    (out / f"{name}.bin").write_bytes(raw)
    info[name] = dict(slika=pages, maska=(out / f"{name}-0-m.webp").exists(), gustoca=GUSTOCA.get(name, 40), ponavljanje=top, od=[round(float(x), 4) for x in lo], korak=step, dijelovi=parts, raspon=RASPON, umjesto=UMJESTO[name])
    print(name, parts, len(raw) // 1024, "KB")
info_path.write_text(json.dumps(info, indent=1), "utf8")
