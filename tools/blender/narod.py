"""Narod oko tvrđave 1530: kmetovi, građani, vlastela, franjevac, čobanin, osmanska posada Tabora i kralj.

Tijela, lica, kosa i ruke su iz ljudi.py (MPFB/MakeHuman, CC0), a ovdje je kroj: platnena košulja, gunj, haljina, rubac,
ogrtač, kaftan, turban. Šta je potvrđeno a šta zamišljeno: docs/PODGRADJE-I-NAROD.md, dijelovi 5, 6 i 8."""
import math
import random

import numpy as np
from mathutils import Matrix, Vector, noise

import ljudi
from ljudi import coords, mesh, modify, normals, paint, setco, srgb

LAN, SUKNO, VUNA = 0xcfc3a8, 0x7b7062, 0xa39884


def tone(c):
    return tuple(srgb(c))


def dirt(ob, q, low, high, k=.45, seed=1):
    """Prašina i blato pri dnu, mrlje svuda."""
    t = np.clip((high - q[:, 2]) / max(high - low, .01), 0, 1) ** 2 * k
    n = np.array([noise.noise(Vector((p[0] * 7 + seed, p[1] * 7, p[2] * 5))) for p in q])
    paint(ob, ((1 - t) * (1 + n * .16))[:, None] * np.array([1, 1 - .02, 1 - .05]))


def upper(c, mat, tint, loose, sleeves=True, bottom=0., neckline=.02, seed=0, fold=.007, cuff=.0):
    """Gornji dio odjeće preko trupa i ruku; loose je razmak od tijela."""
    keep = lambda p: (c.hip + bottom < p[2] < c.neck + neckline and not (abs(p[0]) > c.J["upperarm01.L"][0] * 1.12 and not sleeves)) or (sleeves and c.on_arm(p) and abs(p[0]) < c.wrist - c.wear.get("zavrnuto", .03) - cuff)
    ob, q = c.cut(keep, mat, tint, 2)
    t = c.arm_t(q); arm = np.clip((np.abs(q[:, 0]) - c.J["upperarm01.L"][0] + .02) / .05, 0, 1) * (q[:, 2] > c.hip + .2)
    g = ob.vertex_groups.new(name="trup")
    for i in np.flatnonzero((arm < .6) & (q[:, 2] < c.neck)):
        g.add([int(i)], float(1 - arm[i]), "REPLACE")
    modify(ob, "SMOOTH", factor=.6, iterations=30, vertex_group="trup")
    waist = np.exp(-((q[:, 2] - c.hip - .13) / .05) ** 2)
    body = loose * (1 - .75 * waist) + c.folds(q, 6, (1, 1, .55), seed) * fold * 1.5 + .006
    hang = np.interp(t, [0, .3, .5, .9, 1], [.9, 1.1, 1.3, 1.0, .5]) * loose * 1.1
    sleeve = hang + c.folds(q, 11, (2.4, .8, .8), seed + 4) * fold * 1.6
    n = normals(ob); off = body * (1 - arm) + sleeve * arm
    v = coords(ob) + n * off[:, None]; v[:, 2] -= arm * loose * .35  # platno na ruci visi
    setco(ob, v)
    return ob, q


def lower(c, mat, tint, hem, loose, flare, seed=0, pleats=15, depth=.012, front=None, top=.15):
    """Donji dio: suknja košulje, haljine ili kaftana od pojasa do ruba hem (visina u početnom stavu)."""
    ob, q = c.cut(lambda p: hem < p[2] < c.hip + top, mat, tint, 2, "helper-skirt")
    ang = np.arctan2(q[:, 1], q[:, 0]); s = np.clip((c.hip + top - q[:, 2]) / (c.hip + top - hem), 0, 1)
    wild = np.array([noise.noise(Vector((math.cos(a) * 1.6 + seed, math.sin(a) * 1.6, z * .8))) for a, z in zip(ang, q[:, 2])])
    wave = np.sin(ang * pleats + wild * 5 + seed)
    off = loose + s ** .8 * flare + wave * depth * np.clip(s * 2.2, 0, 1) + c.folds(q, 5, (1, 1, .3), seed) * .006
    if front is not None:  # otvoren sprijeda
        off = off + np.exp(-((ang + math.pi / 2) / .10) ** 2) * -.012
    modify(ob, "SMOOTH", factor=.5, iterations=10)
    v = coords(ob) + normals(ob) * off[:, None]
    v[:, 2] += s ** 4 * wild * .03  # rub nije ravan
    setco(ob, v); paint(ob, (1 - .22 * np.clip(-wave, 0, 1) * s)[:, None] * np.ones(3))
    return ob, q


def trousers(c, tint, low, wide, mat="lan", seed=0):
    ob, q = c.cut(lambda p: low < p[2] < c.hip + .12 and not c.on_arm(p), mat, tone(tint), 2)
    u = np.clip((c.hip - q[:, 2]) / (c.hip - low), 0, 1)
    off = .010 + wide * np.interp(u, [0, .25, .5, .8, 1], [0, .15, .9, 1, .35]) + c.folds(q, 7, (1, 1, 1.4), seed) * .010
    inner = np.clip(np.abs(q[:, 0]) / .06, .25, 1)
    setco(ob, coords(ob) + normals(ob) * (off * inner)[:, None])
    dirt(ob, q, low, c.hip, .35, seed)
    return ob


def wraps(c, tint, high, seed=0):
    """Obojci: platno omotano oko lista, s kožnim kaišem opanka."""
    ob, q = c.cut(lambda p: c.ankle + .01 < p[2] < high and not c.on_arm(p), "lan", tone(tint), 2)
    a = np.arctan2(q[:, 1], np.abs(q[:, 0]) - c.J["foot.L"][0]); k = (q[:, 2] * 17 + a / (2 * math.pi)) % 1
    setco(ob, coords(ob) + normals(ob) * (.007 + .006 * k + c.folds(q, 14, (1, 1, 2), seed) * .002)[:, None])
    strap = (np.abs((q[:, 2] * 9 - a / (2 * math.pi)) % 1 - .5) < .07) | (np.abs((q[:, 2] * 9 + a / (2 * math.pi)) % 1 - .5) < .07)
    paint(ob, np.where(strap[:, None], np.array([.16, .10, .06]), (.72 + .28 * k)[:, None] * np.ones(3)))
    return ob


def scarf(c, tint, seed=0, drape=.10, mat="lan"):
    """Rubac preko kose, omotan ispod brade, krajevi na ramenima."""
    lips = c.rest[list(c.group["lips"])]; ears = c.rest[list(c.group["ears"])]; ly, lz = lips[:, 1].min(), lips[:, 2].mean(); brow = lz + .098; ey = ears[:, 1].mean()
    def keep(p):
        face = p[1] < ey - .022 and lz - .036 < p[2] < brow and abs(p[0]) < .066
        return p[2] > c.neck - drape and not face and abs(p[0]) < .17
    ob, q = c.cut(keep, mat, tone(tint), 1, "body")
    modify(ob, "SMOOTH", factor=.7, iterations=34)
    head = np.clip((q[:, 2] - lz) / .06, 0, 1); back = np.clip((q[:, 1] - ey) / .05, 0, 1); low = np.clip((c.neck + .05 - q[:, 2]) / .1, 0, 1)
    off = .017 + .012 * head * back + .020 * back * (1 - head) + .012 * low + c.folds(q, 9, (1.2, 1.2, .5), seed) * .006
    setco(ob, coords(ob) + normals(ob) * off[:, None]); modify(ob, "SMOOTH", factor=.4, iterations=3)
    modify(ob, "SOLIDIFY", thickness=.003, offset=0)
    return ob


def cap(c, tint, brim=.055, puff=.012, point=0., mat="vuna", roll=True):
    """Filcana kapa; point je visina šiljka nagnutog unazad."""
    top = c.H; z0 = top - brim
    ob, q = c.cut(lambda p: p[2] > z0, mat, tone(tint), 2, "body")
    modify(ob, "SMOOTH", factor=.5, iterations=8)
    u = np.clip((q[:, 2] - z0) / brim, 0, 1)
    v = coords(ob) + normals(ob) * (.010 + puff * np.sin(u * math.pi * .8) + c.folds(q, 16, (1, 1, 1), 3) * .0015)[:, None]
    up = c.head_m.to_3x3() @ c.head_r.to_3x3().inverted()
    if point:
        ax = np.array(up @ Vector((0, .45, 1)).normalized()); mid = np.array((0, float(q[:, 1].mean()), 0)); r = np.hypot(q[:, 0], q[:, 1] - mid[1]); k = np.clip(1 - r / .085, 0, 1) ** 1.5 * u
        c0 = v[u > .9].mean(0); v = v + (ax[None] * point * k[:, None]); v += (c0 - v) * (k * .55)[:, None] * np.array([1, 1, 0])
    setco(ob, v); modify(ob, "SOLIDIFY", thickness=.005, offset=0)
    return ob


def turban(c, tint, size=1., cone=0x7a2430, seed=0):
    """Turban: platno u više krugova oko niske kape."""
    r = random.Random(seed); A = c.head_m @ c.head_r.inverted(); sc = c.rest[list(c.group["scalp"])]; mid = Vector((0, float(sc[:, 1].mean()) - .004, c.H - .036)); out = []
    n, V, F, U = 64, [], [], []
    for k in range(9):  # krugovi se preklapaju i blago naginju
        lev = k / 8; R = (.088 + .034 * math.sin(math.pi * (lev * .8 + .18))) * (1 + .22 * (size - 1)); h = (-.022 + lev * .100) * size; tx, ty = r.uniform(-.24, .24), r.uniform(-.2, .2); w = (.021 + .006 * math.sin(math.pi * lev)) * size; at = len(V)
        for i in range(n):
            a = 2 * math.pi * i / n; d = Vector((math.cos(a) * .92, math.sin(a) * 1.1, 0)); c0 = mid + d * R + Vector((0, 0, h + R * (tx * math.cos(a) + ty * math.sin(a))))
            for j in range(10):
                b = 2 * math.pi * j / 10; q = w * (1 + .16 * math.sin(a * 5 + j * 2 + k) + .10 * math.sin(a * 13 + j + k * 3)); V.append(A @ (c0 + d.normalized() * math.cos(b) * q * .8 + Vector((0, 0, math.sin(b) * q * 1.15)))); U.append((a, b))
        F += [(at + i * 10 + j, at + ((i + 1) % n) * 10 + j, at + ((i + 1) % n) * 10 + (j + 1) % 10, at + i * 10 + (j + 1) % 10) for i in range(n) for j in range(10)]
    out.append(mesh(c.name + "_turban", V, F, "lan", tone(tint)))
    V, F = [], []; prof = [(.095, -.01), (.092, .04), (.075, .085), (.045, .112), (.012, .122), (.001, .123)]
    for a, h in prof: V += [A @ (mid + Vector((math.cos(2 * math.pi * i / 24) * a * .95, math.sin(2 * math.pi * i / 24) * a * 1.08, h * size))) for i in range(24)]
    F = [(j * 24 + i, j * 24 + (i + 1) % 24, j * 24 + 24 + (i + 1) % 24, j * 24 + 24 + i) for j in range(len(prof) - 1) for i in range(24)]
    out.append(mesh(c.name + "_tarkan", V, F, "vuna", tone(cone)))
    return out


def cloak(c, tint, hem, spread=2.3, mat="vuna", seed=0, lining=None, fur=None, off=.050, open_=0.):
    """Ogrtač s ramena: prati leđa i ramena u stvarnom stavu, pa slobodno pada u naborima. spread je pola ugla oko leđa."""
    pts = c.P[[i for i in c.group["helper-tights"] if not (abs(c.rest[i][0]) > c.J["lowerarm01.L"][0] + .02 and c.rest[i][2] > c.hip + .2)]]
    sk = c.P[list(c.group["helper-skirt"])] if "helper-skirt" in c.group else pts; allp = np.concatenate([pts, sk])
    neck = np.array(c.bones["neck01"]); mid = np.array(c.bones["spine05"]); front = np.array((c.rig_m @ Vector((0, -1, 0))))
    base = math.atan2(-front[1], -front[0]); na, nz = 76, 46; z1, z0 = neck[2] + .015, hem; V, U, C = [], [], []; col, lin = np.array(srgb(tint)), np.array(srgb(lining or tint)); prev = np.zeros(na)
    for j in range(nz):
        s = j / (nz - 1); z = z1 + (z0 - z1) * s ** 1.05; near = allp[np.abs(allp[:, 2] - z) < .035]; cen = np.array([neck[0], neck[1]]) * (1 - min(1, s * 4)) + mid[:2] * min(1, s * 4)
        for i in range(na):
            u = i / (na - 1) * 2 - 1; a = base + u * spread * (1 - .12 * (s < .08)); d = np.array((math.cos(a), math.sin(a))); R = (((near[:, :2] - cen) @ d).max() if len(near) else 0) + off if len(near) else prev[i]
            R = max(R, .075 if s < .03 else 0, prev[i] - .004 + .0016 * s); R = min(R, prev[i] + .05) if j else .078; prev[i] = R
        for _ in range(3): prev = np.convolve(np.pad(prev, 2, "edge"), [.1, .2, .4, .2, .1], "valid")
        for i in range(na):
            u = i / (na - 1) * 2 - 1; a = base + u * spread * (1 - .12 * (s < .08)); w = math.sin(u * 19 + 2.2 * noise.noise(Vector((u * 2.2, s * .9, seed)))) * .024 * s ** .8 + noise.noise(Vector((u * 5, s * 3, seed + 4))) * .016 * s
            R = prev[i] + w + .035 * s + .075 * s * s; V.append((cen[0] + math.cos(a) * R, cen[1] + math.sin(a) * R, z + noise.noise(Vector((u * 3, 0, seed))) * .025 * s)); U.append((u * .9, s * 1.4))
            C.append(col * (1 - .25 * max(0, -math.sin(u * 19)) * s) * (1 - .35 * max(0, s - .85) / .15))
    F = [(j * na + i, j * na + i + 1, (j + 1) * na + i + 1, (j + 1) * na + i) for j in range(nz - 1) for i in range(na - 1)]
    ob = mesh(c.name + "_ogrtac", V, F, mat, uv=U, tints=np.array(C)); modify(ob, "SMOOTH", factor=.5, iterations=3); modify(ob, "SOLIDIFY", thickness=.007, offset=0); out = [ob]
    if fur:  # krzneni rub niz prednje ivice i oko vrata
        r = random.Random(seed); S = []; me = ob.data; q = coords(ob); rows = [[Vector(q[j * na + e]) for j in range(nz)] for e in (0, na - 1)] + [[Vector(q[i]) for i in range(na)]]; cen = Vector((mid[0], mid[1], 0)); TV, TF = [], []
        for row in rows:
            at = len(TV)
            for i, p in enumerate(row):
                d = (row[min(i + 1, len(row) - 1)] - row[max(i - 1, 0)]).normalized(); a1 = Vector((p.x - cen.x, p.y - cen.y, 0)).normalized(); a1 = (a1 - d * a1.dot(d)).normalized(); b1 = d.cross(a1); R = .021 * (1 + .18 * noise.noise(p * 22))
                ringv = [p + (a1 * math.cos(2 * math.pi * k / 10) * .8 + b1 * math.sin(2 * math.pi * k / 10) * 1.25) * R for k in range(10)]; TV += ringv
                nxt = row[min(i + 1, len(row) - 1)] - p
                for _ in range(int(nxt.length * 9000)):  # kratko gusto krzno, polegnuto naniže
                    g = r.uniform(0, 2 * math.pi); n = a1 * math.cos(g) * .8 + b1 * math.sin(g) * 1.25; b0 = p + nxt * r.random() + n * R * .92; L = r.uniform(.007, .014); h = (n.normalized() * .55 + Vector((r.gauss(0, .3), r.gauss(0, .3), -.75))).normalized()
                    S.append(([b0, b0 + (n.normalized() + h).normalized() * L * .5, b0 + (n.normalized() + h).normalized() * L * .5 + h * L * .5], n))
            TF += [(at + i * 10 + k, at + i * 10 + (k + 1) % 10, at + (i + 1) * 10 + (k + 1) % 10, at + (i + 1) * 10 + k) for i in range(len(row) - 1) for k in range(10)]
        base_ = mesh(c.name + "_rub", TV, TF, "vuna", tuple(x * .55 for x in srgb(fur))); out.append(base_)
        out.append(ljudi.ribbons(S, .0012, "kosa", srgb(fur), .3, seed))
    return out


def tuck(c, under, cape):
    """Odjeća na leđima i ramenima ostaje ispod ogrtača: tačka koja bi virila vrati se tik ispod njega."""
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromPolygons([v.co.copy() for v in cape.data.vertices], [tuple(p.vertices) for p in cape.data.polygons]); mid = Vector(c.bones["spine05"]); up = Vector(c.bones["neck01"])
    for ob in under:
        v = coords(ob); hit = False
        for i in np.flatnonzero((v[:, 2] > up.z - .42) & (v[:, 1] > up.y - .075)):
            q = Vector(v[i]); loc, n, _, d = tree.find_nearest(q, .075)
            if loc is None: continue
            out = loc - Vector((mid.x, mid.y, min(loc.z, up.z) - .12)); n = n if n.dot(out) > 0 else -n
            if (q - loc).dot(n) > -.010: v[i] = loc - n * .013; hit = True
        if hit: setco(ob, v)


def lay_over(c, ob, under, gap=.012):
    """Rubac leži preko odjeće: tačka koja bi potonula izdigne se tik iznad nje."""
    from mathutils.bvhtree import BVHTree
    trees = [BVHTree.FromPolygons([v.co.copy() for v in u.data.vertices], [tuple(p.vertices) for p in u.data.polygons]) for u in under]; v = coords(ob); mid = Vector(c.bones["spine05"]); up = Vector(c.bones["neck01"])
    for tree in trees:
        for i in np.flatnonzero(v[:, 2] < up.z + .06):
            q = Vector(v[i]); loc, n, _, d = tree.find_nearest(q, .06)
            if loc is None: continue
            out = loc - Vector((mid.x, mid.y, min(loc.z, up.z) - .12)); n = n if n.dot(out) > 0 else -n
            if (q - loc).dot(n) < gap: v[i] = q + n * (gap - (q - loc).dot(n))
    setco(ob, v); return ob


def apron(c, tint, hem, mat="lan", wide=.95, seed=0, bib=False):
    ob, q = c.cut(lambda p: hem < p[2] < c.hip + .15 and p[1] < 0 and abs(math.atan2(p[0], -p[1])) < wide, mat, tone(tint), 2, "helper-skirt")
    s = np.clip((c.hip + .15 - q[:, 2]) / (c.hip + .15 - hem), 0, 1); modify(ob, "SMOOTH", factor=.5, iterations=12)
    setco(ob, coords(ob) + normals(ob) * (.046 + .055 * s ** .8 + c.folds(q, 6, (1, 1, .25), seed) * .010)[:, None]); modify(ob, "SOLIDIFY", thickness=.004, offset=0)
    out = [ob]
    if bib:
        b, q = c.cut(lambda p: c.hip + .10 < p[2] < c.shoulder - .08 and p[1] < 0 and abs(p[0]) < .125, mat, tone(tint), 2); modify(b, "SMOOTH", factor=.6, iterations=20); setco(b, coords(b) + normals(b) * .040); modify(b, "SOLIDIFY", thickness=.004, offset=0); out.append(b)
    return out


def vest(c, tint, hem, seed=0, mat="vuna"):
    """Gunj ili haljetak bez rukava. Bez ruba (hem) završava u pojasu, ispod pregače."""
    a, q = upper(c, mat, tone(tint), .030, sleeves=False, bottom=.10, neckline=-.005, seed=seed, fold=.006); v = coords(a) + normals(a) * .012; setco(a, v)
    if hem is None:
        modify(a, "SOLIDIFY", thickness=.006, offset=0)
        return [a]
    b, q2 = lower(c, mat, tone(tint), hem, .048, .075, seed, 9, .008)
    dirt(b, q2, hem, c.hip, .25, seed)
    for o in (a, b): modify(o, "SOLIDIFY", thickness=.006, offset=0)
    return [a, b]


# ---------- krojevi ----------
def peasant(boje, rub=.30, gunj=None, noge=.05, pregaca=None, kapa=None, kozna=None, vrh=0., prljavo=.35, haljina=False):
    """Košulja do koljena, gaće, obojci; gunj, pregača i kapa po potrebi. rub je visina ruba iznad koljena (haljina: iznad gležnja)."""
    def cloth(c):
        c.rig_m = Matrix.Identity(3)
        hem = c.ankle + rub if haljina else c.knee + rub; mat = "vuna" if haljina == "sukno" else "lan"
        coat, q = upper(c, mat, tone(boje[0]), .017, True, .08, .015, c.seed); out = []
        dirt(coat, q, c.hip, c.neck, prljavo * .4, c.seed)
        sk, q = lower(c, mat, tone(boje[0]), hem, .022, .11 if haljina else .030, c.seed, 13, .016 if haljina else .009); dirt(sk, q, hem, c.hip, prljavo, c.seed); out.append(sk)
        if not haljina:
            out += [trousers(c, boje[1], c.knee - .10, .030, "lan", c.seed)]
            if not c.wear.get("bos"): out.append(wraps(c, boje[2], c.knee - .02, c.seed))
        if gunj: out += vest(c, gunj, None if haljina else c.knee + .22, c.seed)
        if pregaca: out += apron(c, pregaca, hem + .06, seed=c.seed)
        if kozna: out += apron(c, kozna, c.knee + .05, "kozac", .85, c.seed, True)
        if kapa: out.append(cap(c, kapa, c.wear.get("obod", .055), .010, vrh))
        if c.wear.get("rubac"): out.append(lay_over(c, scarf(c, c.wear["rubac"], c.seed), [coat]))
        if c.wear.get("ogrtac"): out += cloak(c, c.wear["ogrtac"], c.wear.get("ogrtac_do", .62), c.wear.get("ogrtac_oko", 1.9), "vuna", c.seed)
        return coat, c.hip + .13, out
    return cloth


def gown(boja, rub, siroko=.05, hlace=0x3a3230, mat="vuna", krzno=None, ogrtac=None, kapa=None, postava=None, porub=None, obrub=None):
    """Gonela, haljina ili habit od sukna; uz nju ogrtač s krznom."""
    def cloth(c):
        c.rig_m = Matrix.Identity(3); hem = c.ankle + rub; coat, q = upper(c, mat, tone(boja), .016, True, .08, .022, c.seed, .005); out = []
        sk, q2 = lower(c, mat, tone(boja), hem, .020, siroko, c.seed, 17, .017); dirt(sk, q2, hem, c.hip - .2, .22, c.seed); out.append(sk)
        if obrub:  # tkani ili krzneni rub na donjoj ivici, vratu i rukavima
            for o, r_ in ((sk, q2), (coat, q)):
                t = c.arm_t(r_); band = (r_[:, 2] < hem + .035) if o is sk else ((t > .90) & (np.abs(r_[:, 0]) > c.J["upperarm01.L"][0])) | (r_[:, 2] > c.neck + .002)
                paint(o, np.where(band[:, None], np.array(srgb(obrub)) / np.maximum(np.array(srgb(boja)), .004), 1.))
        if rub > .12: h, qh = c.cut(lambda p: c.ankle + .03 < p[2] < c.knee + .20 and not c.on_arm(p), "vuna", tone(hlace), 1); setco(h, coords(h) + normals(h) * (.004 + c.folds(qh, 9, (1, 1, 2.6), 2) * .0015)[:, None]); out.append(h)
        if ogrtac: cape = cloak(c, ogrtac, c.wear.get("ogrtac_do", .14), c.wear.get("ogrtac_oko", 2.15), c.wear.get("ogrtac_od", "vuna"), c.seed, postava, krzno); tuck(c, [coat, sk], cape[0]); out += cape
        if kapa: out.append(cap(c, kapa, c.wear.get("obod", .055), .016))
        if c.wear.get("rubac"): out.append(lay_over(c, scarf(c, c.wear["rubac"], c.seed, .07, "lan"), [coat]))
        if c.wear.get("kapuljaca"):  # spuštena kapuljača habita
            nb = c.bones["neck01"]; V, F, n = [], [], 40
            for i in range(n):
                a = 2 * math.pi * i / n; back = max(0, math.sin(a)); R = .088 + .035 * back; m = nb + Vector((math.cos(a) * R * 1.05, math.sin(a) * R + .012, -.022 - .030 * back + .012 * math.cos(a * 2)))
                for j in range(10): b = 2 * math.pi * j / 10; w = .024 + .026 * back; V.append(m + Vector((math.cos(a), math.sin(a), 0)) * math.cos(b) * w + Vector((0, 0, math.sin(b) * w * (1 + .5 * back))))
            F = [(i * 10 + j, ((i + 1) % n) * 10 + j, ((i + 1) % n) * 10 + (j + 1) % 10, i * 10 + (j + 1) % 10) for i in range(n) for j in range(10)]; out.append(mesh(c.name + "_kapuljaca", V, F, "vuna", tone(boja)))
        return coat, c.hip + .13, out
    return cloth


def kaftan(boja, rub, turban_=0xe9e2d0, velik=1., salvare=0x8a7a5c, preko=None, kape=0x7a2430, kopce=0xc79a3e):
    """Kaftan s kopčama, šalvare i turban, po čovjeku s drvoreza Kamengrada iz iste knjige."""
    def cloth(c):
        c.rig_m = Matrix.Identity(3); hem = c.ankle + rub; coat, q = upper(c, "vuna", tone(boja), .018, True, .08, .020, c.seed, .005); out = []
        sk, q2 = lower(c, "vuna", tone(boja), hem, .022, .07, c.seed, 11, .018, 1); dirt(sk, q2, hem, c.hip - .2, .2, c.seed); out.append(sk)
        out.append(trousers(c, salvare, c.ankle + .05, .040, "lan", c.seed))
        v, n_ = coords(coat), normals(coat); fr = np.flatnonzero((np.abs(q[:, 0]) < .016) & (q[:, 1] < 0) & (q[:, 2] > c.hip + .12) & (q[:, 2] < c.neck)); V, F = [], []
        for h in np.linspace(c.hip + .16, c.neck - .01, 9):  # poprečne pletene kopče
            i = fr[np.argmin(np.abs(q[fr, 2] - h) + np.abs(q[fr, 0]) * 3)]; p, d = Vector(v[i]), Vector(n_[i]); x = Vector((1, 0, 0)); x = (x - d * x.dot(d)).normalized(); z = d.cross(x); at = len(V)
            for k in range(9):
                u = k / 8 * 2 - 1; m = p + x * u * .052 + d * (.006 - .010 * u * u)
                for s, w in ((-1, .0035), (1, .0035)): V += [m + z * s * w, m + d * .005 + z * s * w * .6]
            F += [(at + k * 4 + a, at + k * 4 + b, at + k * 4 + 4 + b, at + k * 4 + 4 + a) for k in range(8) for a, b in ((0, 1), (1, 3), (3, 2))]
        out.append(mesh(c.name + "_kopce", V, F, "vuna", tone(kopce)))
        if preko: out += cloak(c, preko, hem + .08, 2.45, "vuna", c.seed, None, None, .05)
        out += turban(c, turban_, velik, kape, c.seed)
        return coat, c.hip + .13, out
    return cloth


# ---------- stavovi ----------
def arm(s, up, lo, hand=None): return [(f"upperarm01.{s}+upperarm02.{s}", up), (f"lowerarm01.{s}+lowerarm02.{s}", lo), (f"wrist.{s}", hand or lo)]
def leg(s, up, lo): return [(f"upperleg01.{s}+upperleg02.{s}", up), (f"lowerleg01.{s}+lowerleg02.{s}", lo)]
def stand(a=.10, b=-.16): return [*leg("L", (a, -.05, -1), (.04, .06, -1)), *leg("R", (b, .02, -1), (-.12, .08, -1))]
def step(k=.32): return [*leg("L", (.05, -k, -1), (.03, -.02, -1)), *leg("R", (-.06, k * .45, -1), (-.05, k * 1.35, -1))]
def fist(s, a=70): return (s, (a - 6, a, a + 4, a + 6))


HANGL, HANGR = arm("L", (.24, .06, -1), (.12, -.30, -1)), arm("R", (-.24, .06, -1), (-.12, -.30, -1))
