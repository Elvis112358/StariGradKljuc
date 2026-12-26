"""Narod u podgrađu, tvrđavi i Taboru 1530: ko je gdje i šta radi (docs/PODGRADJE-I-NAROD.md, dijelovi 5 i 6).

  blender -b -P tools/blender/selo.py -- <ph/model> <mpfb/sys> <slike> <konj.blend> <izlaz.blend> [ko,ko,...]

Osobe, lica, boje i mjesta su zamišljeni; odjeća ide prema izvorima navedenim u dokumentu."""
import math
import random
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
ARG = sys.argv[sys.argv.index("--") + 1:]
PH, MH, IMG, KONJ, OUT = ARG[:5]
import konji  # noqa: E402
import ljudi  # noqa: E402
import podgradje  # noqa: E402
from build_1530_model import L, ground  # noqa: E402
from ljudi import boxuv, coords, mesh, srgb  # noqa: E402
from narod import HANGL, HANGR, LAN, SUKNO, VUNA, arm, fist, gown, kaftan, leg, peasant, stand, step  # noqa: E402

ljudi.ASSETS = MH
ALL, r = [], random.Random(1446)
g = lambda x, y, up=0.: Vector((x, y, ground(x, y) + up))


def place(obs, at, rot):
    low = min(coords(o)[:, 2].min() for o in obs)
    M = Matrix.Translation(Vector(at)) @ Matrix.Rotation(rot, 4, "Z") @ Matrix.Translation((0, 0, -low))
    for o in obs:
        o.data.transform(M)
        ALL.append(o)
    return M


def tube(pts, rad, mat, tint, n=8):
    V = []
    pts = [Vector(p) for p in pts]
    rad = rad if isinstance(rad, (list, tuple)) else [rad] * len(pts)
    a = None
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        a = (a - d * a.dot(d)).normalized() if a else d.orthogonal().normalized()
        b = d.cross(a)
        V += [p + (a * math.cos(2 * math.pi * k / n) + b * math.sin(2 * math.pi * k / n)) * rad[i] for k in range(n)]
    F = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(pts) - 1) for k in range(n)]
    F += [tuple(range(n))[::-1], tuple((len(pts) - 1) * n + k for k in range(n))]
    o = mesh("cijev", V, F, mat, tint)
    boxuv(o, .5 if mat != "lan" else .22)
    ALL.append(o)
    return o


def blob(c, size, mat, tint, seed=0, rough=.25, n=18, m=12, turn=None):
    """Nepravilno tijelo: kamen, vuna, vreća."""
    V = []
    for j in range(m + 1):
        for k in range(n):
            p, q = math.pi * j / m, 2 * math.pi * k / n
            d = Vector((math.sin(p) * math.cos(q), math.sin(p) * math.sin(q), math.cos(p)))
            e = 1 + rough * noise.noise(d * 1.7 + Vector((seed * 5, 0, 0))) + rough * .35 * noise.noise(d * 6 + Vector((seed, 0, 0)))
            v = Vector((d.x * size[0], d.y * size[1], d.z * size[2])) * e
            V.append(Vector(c) + ((turn @ v) if turn else v))
    o = mesh("tijelo", V, [(j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k) for j in range(m) for k in range(n)], mat, tint)
    boxuv(o, .5)
    ALL.append(o)
    return o


def person(name, at, face, look, pose, wear, seed):
    """face: tačka prema kojoj gleda."""
    if WHO and name not in WHO:
        return None, None
    t = time.time()
    obs, bones = ljudi.man(name, look, pose, wear, seed)
    M = place(obs, g(*at), math.atan2(face[1] - at[1], face[0] - at[0]) + math.pi / 2)
    print("OSOBA", name, round(time.time() - t, 1), flush=True)
    return {k: M @ v for k, v in bones.items()}, M


def grip(b, s):
    return b[f"finger3-1.{s}"].lerp(b[f"finger3-3.{s}"], .4)


def spear(p, length=2.3, tilt=(.03, .02), tip=True):
    d = Vector((*tilt, 1)).normalized()
    base = p - d * ((p.z - ground(p.x, p.y)) / d.z)
    tube([base + d * length * k / 6 for k in range(7)], [.016, .017, .018, .018, .017, .016, .014], "drvo", srgb(0x9a7c58), 10)
    if not tip:
        return
    top, s = base + d * length, d.orthogonal().normalized()
    b, V = d.cross(s), []
    prof = [(0, .012, .012), (.12, .016, .014), (.16, .010, .010), (.20, .030, .007), (.27, .036, .008), (.42, .016, .006), (.50, .001, .001)]
    for h, w, t in prof:
        V += [top + d * (h - .06) + s * w, top + d * (h - .06) + b * t, top + d * (h - .06) - s * w, top + d * (h - .06) - b * t]
    ALL.append(mesh("vrh", V, [(j * 4 + i, j * 4 + (i + 1) % 4, j * 4 + 4 + (i + 1) % 4, j * 4 + 4 + i) for j in range(len(prof) - 1) for i in range(4)], "gvozdje", (.42, .41, .40), smooth=False))


def blade(M, bones, curved=False, tilt=60):
    """Mač ravan, sablja zakrivljena; o lijevom boku u kožnim koricama."""
    X, F = (M.to_3x3() @ Vector((1, 0, 0))).normalized(), (M.to_3x3() @ Vector((0, -1, 0))).normalized()
    a = math.radians(tilt)
    d = (F * -math.cos(a) + Vector((0, 0, -math.sin(a)))).normalized()
    p = bones["upperleg01.L"] + X * .175 + F * .10 + Vector((0, 0, .10))
    w = d.cross(X).normalized()
    n = 12
    pts = [p + d * (.82 * i / n) - w * ((.17 * (i / n) ** 2) if curved else 0) * (1 if w.z < 0 else -1) for i in range(n + 1)]
    V = []
    for i, q in enumerate(pts):
        k = 1 - .45 * i / n if i < n else .1
        V += [q + w * math.cos(j * math.pi / 5) * .026 * k + X * math.sin(j * math.pi / 5) * .011 * k for j in range(10)]
    ALL.append(mesh("korice", V, [(i * 10 + j, i * 10 + (j + 1) % 10, i * 10 + 10 + (j + 1) % 10, i * 10 + 10 + j) for i in range(n) for j in range(10)], "kozac", srgb(0x241812)))
    boxuv(ALL[-1], .3)
    iron = (.36, .35, .33)
    tube([p, p - d * .11], [.013, .015], "kozac", srgb(0x4a2a18), 10)
    tube([p - d * .11, p - d * .13, p - d * .15], [.012, .024 if not curved else .017, .006], "gvozdje", iron, 12)
    tube([p - w * (.07 if curved else .11), p, p + w * (.07 if curved else .11)], [.009, .009, .009], "gvozdje", iron, 8)


def shield(p, n, size=.30, tint=0x7a2d22):
    """Okrugli štit s drvoreza Kamengrada: pleteno platno i gvozdeno ispupčenje u sredini."""
    n = Vector(n).normalized()
    a = n.orthogonal().normalized()
    b, V, C = n.cross(a), [], []
    prof = [(1., 0), (.97, .02), (.75, .055), (.45, .080), (.24, .09), (.22, .115), (.10, .15), (.01, .16)]
    for k, h in prof:
        for i in range(32):
            t = 2 * math.pi * i / 32
            V.append(Vector(p) + (a * math.cos(t) + b * math.sin(t)) * size * k + n * h * size * 1.6)
            C.append((.34, .32, .29) if k < .23 else [x * (1 if int(k * 9) % 2 else .6) for x in srgb(tint)])
    ALL.append(mesh("stit", V, [(j * 32 + i, j * 32 + (i + 1) % 32, j * 32 + 32 + (i + 1) % 32, j * 32 + 32 + i) for j in range(len(prof) - 1) for i in range(32)], "kozac", tints=C))
    boxuv(ALL[-1], .3)


def bucket(p, size=.30):
    """Drveno vedro s drškom; p je ruka."""
    c = Vector(p) - Vector((0, 0, .46))
    prof = [(.80, 0), (.84, .01), (1., 1.), (.93, 1.), (.80, .12), (.01, .12)]
    V, C = [], []
    for k, h in prof:
        for i in range(28):
            t = 2 * math.pi * i / 28
            V.append(c + Vector((math.cos(t) * k * size * .5, math.sin(t) * k * size * .5, h * size)))
            C.append([x * (.72 if i % 4 == 0 else 1) for x in srgb(0x9a7f5c)] if h < 1 or k > .95 else srgb(0x8a7050))
    ALL.append(mesh("vedro", V, [(j * 28 + i, j * 28 + (i + 1) % 28, j * 28 + 28 + (i + 1) % 28, j * 28 + 28 + i) for j in range(len(prof) - 1) for i in range(28)], "drvo", tints=C))
    boxuv(ALL[-1], .5)
    for h in (.25, .78):
        tube([c + Vector((math.cos(t) * size * .5 * (.85 + .16 * h), math.sin(t) * size * .5 * (.85 + .16 * h), h * size)) for t in np.linspace(0, 2 * math.pi, 25)], .006, "kora", (.6, .5, .4), 6)
    tube([c + Vector((math.cos(t) * size * .48, 0, size * .95 + math.sin(t) * (.46 - size * .95))) for t in np.linspace(0, math.pi, 13)], .008, "lan", srgb(0x8a7550), 6)
    ALL.append(mesh("voda", [c + Vector((math.cos(2 * math.pi * i / 20) * size * .45, math.sin(2 * math.pi * i / 20) * size * .45, size * .86)) for i in range(20)], [tuple(range(20))], "staklo", (.03, .04, .04)))


def sheep(at, turn, seed, lamb=1.):
    """Ovca pramenka: dugo runo u pramenovima, uska tamna glava."""
    q = random.Random(seed)
    k = lamb * q.uniform(.92, 1.06)
    R = Matrix.Rotation(turn, 3, "Z")
    o = g(*at)
    up = lambda x, y, z: o + R @ Vector((x * k, y * k, z * k))
    col = srgb(q.choice((0xd6cbb2, 0xcabd9f, 0xddd3bd, 0x5a4a3c)))
    graze = q.random() < .7
    blob(up(0, 0, .56), (.42 * k, .20 * k, .23 * k), "vuna", tuple(c * .7 for c in col), seed, .15, 16, 10, R)
    S = []
    for _ in range(2600):  # runo
        t, p = q.uniform(0, 6.283), math.acos(q.uniform(-.75, 1))
        d = Vector((math.sin(p) * math.cos(t), math.sin(p) * math.sin(t), math.cos(p)))
        b = up(d.x * .41, d.y * .20, .56 + d.z * .22)
        n = R @ Vector((d.x / .41, d.y / .2, d.z / .22)).normalized()
        a = b + n * .02 * k
        e = a + (n * .5 + Vector((q.uniform(-.3, .3), q.uniform(-.3, .3), -.9))).normalized() * q.uniform(.06, .13) * k
        S.append(([b, a, e], n.cross(Vector((0, 0, 1))) + n * .3))
    ALL.append(ljudi.ribbons(S, .009, "kosa", col, .25, seed))
    hx, hz = (.60, .26) if graze else (.60, .80)
    neck = up(.36, 0, .64)
    head = up(hx, 0, hz)
    dark = srgb(q.choice((0x4a3a2c, 0x2f261f, 0xb3a489)))
    tube([neck, neck.lerp(head, .5), head], [.105 * k, .08 * k, .058 * k], "vuna", tuple(c * .8 for c in col), 12)
    f = (R @ Vector((.55, 0, -.84 if graze else -.35))).normalized()
    tube([head - f * .05 * k, head + f * .02 * k, head + f * .12 * k, head + f * .19 * k, head + f * .215 * k], [.05 * k, .062 * k, .046 * k, .034 * k, .012 * k], "vuna", dark, 12)
    for s in (-1, 1):
        e = head + R @ Vector((0, s * .055 * k, .02 * k))
        tube([e, e + R @ Vector((-.02 * k, s * .06 * k, -.01 * k)), e + R @ Vector((-.03 * k, s * .105 * k, -.045 * k))], [.014, .022, .004], "vuna", dark, 7)
        for x in (.27, -.29):
            h = up(x + q.uniform(-.05, .05), s * .10, 0)
            h.z = ground(h.x, h.y)
            tube([up(x, s * .10, .46), up(x, s * .10, .46).lerp(h, .5) + Vector((q.uniform(-.015, .015), 0, 0)), h + Vector((0, 0, .03)), h], [.040 * k, .022 * k, .017 * k, .022 * k], "vuna", dark, 8)
    tube([up(-.40, 0, .66), up(-.47, 0, .52), up(-.47, 0, .34)], [.035 * k, .04 * k, .02 * k], "vuna", tuple(c * .85 for c in col), 8)


def goose(at, turn, seed):
    q = random.Random(seed)
    R, o = Matrix.Rotation(turn, 3, "Z"), g(*at)
    up = lambda x, y, z: o + R @ Vector((x, y, z))
    c = srgb(q.choice((0xe9e4d8, 0xdcd5c6, 0xa39a8c)))
    blob(up(0, 0, .27), (.21, .12, .12), "vuna", c, seed, .08, 16, 10, R)
    blob(up(-.17, 0, .30), (.12, .07, .04), "vuna", c, seed, .08, 10, 8, R)
    low = q.random() < .4
    pts = [up(.13, 0, .31), up(.22, 0, .42), up(.23, 0, .54), up(.27, 0, .60)] if not low else [up(.13, 0, .29), up(.25, 0, .29), up(.34, 0, .18), up(.40, 0, .09)]
    tube(pts, [.055, .036, .029, .034], "vuna", c, 10)
    d = (pts[-1] - pts[-2]).normalized()
    d = (d + R @ Vector((1, 0, -.4))).normalized()
    tube([pts[-1], pts[-1] + d * .045, pts[-1] + d * .09], [.032, .020, .008], "vuna", srgb(0xc9772c), 8)
    for s in (-1, 1):
        tube([up(.02, s * .05, .2), up(.02, s * .05, .02), up(.07, s * .05, .005)], [.012, .009, .016], "vuna", srgb(0xc9772c), 6)


def stone(p, k=1.):
    blob(p, (.17 * k, .13 * k, .11 * k), "stijena", (.95, .92, .86), 7, .5)


BEARD = dict(brada=.03, dlake=2200)


def village():
    st = lambda *a: stand(*a)
    # 1 kmet vodi natovarenog konja
    b, M = person("kmet", (160.6, 142.4), (146, 138), dict(age=.62, koza="koza1", kosa=0x4a3524, duzina=.10, height=.42, muscle=.6, **BEARD),
                  ([("neck01", (.05, -.22, 1)), *HANGL, *arm("R", (-.34, .22, -.85), (-.18, -.42, -.55)), *step(.30)], [], [fist("L", 35), fist("R")]),
                  dict(kroj=peasant((LAN, 0xb7ab92, 0xa39a84), gunj=SUKNO, kapa=0x5a4a3a), pojas=0x5c2420, pojas_od="vuna", cipele=0x4a3422, zavrnuto=.03), 3)
    if b:
        with bpy.data.libraries.load(KONJ) as (src, dst):
            dst.objects = ["konj"]
        base = dst.objects[0]
        base.name = "goli"
        bpy.context.scene.collection.objects.link(base)
        bpy.context.view_layer.update()
        obs, chin = konji.horse(base, dict(dlaka=0x5a3c22, tamno=0x1a120c, svijetlo=0x8a6a48, griva=0x1a120c, noge=.5), 4, dict(boja=0x8a7a5a, rub=0x4a3a28, tovar=1))
        a = math.atan2(138 - 142.4, 146 - 160.6)
        M = place(obs, g(163.3, 143.5), a + math.pi)
        c, e = M @ chin, grip(b, "R")
        tube([c.lerp(e, k / 10) - Vector((0, 0, .16 * math.sin(math.pi * k / 10))) for k in range(11)], .009, "lan", srgb(0x8a7650), 6)
        bpy.data.objects.remove(base)
    # 2 mlad kmet nosi kamen za zid puta
    b, _ = person("mladic", (157.6, 136.0), (150, 135), dict(age=.42, koza="koza3", kosa=0x6a4a2c, duzina=.07, height=.5, muscle=.68),
                  ([("spine03", (0, .10, 1)), ("neck01", (0, -.35, 1)), *arm("L", (.30, -.30, -1), (-.28, -.95, -.18)), *arm("R", (-.30, -.30, -1), (.28, -.95, -.18)), *step(.22)], [], [fist("L", 30), fist("R", 30)]),
                  dict(kroj=peasant((0xc4b797, 0xa89c82, 0x968c76), prljavo=.6), pojas=0x4a3a28, cipele=0x4a3422, zavrnuto=.16), 8)
    if b:
        stone(grip(b, "L").lerp(grip(b, "R"), .5) + Vector((0, 0, .07)), 1.2)
    # 3 kmetica nosi vodu sa bunara
    b, _ = person("kmetica", (151.4, 135.4), (152.5, 142), dict(gender=0., age=.5, koza="koza4", kosa=0x5a3d26, height=.42, cupsize=.45, brow="eyebrow001"),
                  ([("spine03", (.09, -.04, 1)), ("neck01", (.05, -.15, 1)), *arm("L", (.62, -.05, -.75), (.42, -.40, -.8)), *arm("R", (-.12, .02, -1), (-.05, -.10, -1)), *step(.16)], [], [fist("L", 30), fist("R")]),
                  dict(kroj=peasant((LAN, 0, 0), rub=.07, haljina=True, gunj=0x5d5348, pregaca=0xa39678), pojas=0x6a2a24, pojas_od="vuna", rubac=0xe6dfcc, cipele=0x4a3422), 4)
    if b:
        bucket(grip(b, "R") - Vector((0, 0, .02)))
    # 4 starica prede
    b, _ = person("starica", (147.6, 152.2), (155, 147), dict(gender=0., age=.92, koza="koza6", kosa=0x9a948a, height=.34, weight=.6, cupsize=.5, brow="eyebrow001"),
                  ([("spine03", (0, -.16, 1)), ("neck01", (.05, -.42, 1)), *arm("L", (.30, -.45, -.85), (-.28, -.70, .55)), *arm("R", (-.42, -.15, -.9), (-.05, -.85, -.35)), *st(.05, -.05)], [], [fist("L", 55), fist("R", 45)]),
                  dict(kroj=peasant((0xc2b697, 0, 0), rub=.05, haljina=True, gunj=0x4a4038, pregaca=0x6a5f50), pojas=0x3a3028, pojas_od="vuna", rubac=0x5a4d44, ogrtac=VUNA, ogrtac_do=.78, ogrtac_oko=1.75, cipele=0x4a3422), 5)
    if b:
        h, e = grip(b, "L"), grip(b, "R")
        tube([h - Vector((0, 0, .34)), h, h + Vector((0, 0, .36))], [.010, .011, .009], "drvo", srgb(0x9a7c58), 8)
        blob(h + Vector((0, 0, .40)), (.055, .055, .13), "vuna", srgb(0xe0d8c4), 3, .3)
        tube([h + Vector((0, 0, .34)), e], .0018, "lan", srgb(0xe0d8c4), 5)
        tube([e, e - Vector((0, 0, .34))], .0018, "lan", srgb(0xe0d8c4), 5)
        tube([e - Vector((0, 0, .34)), e - Vector((0, 0, .40)), e - Vector((0, 0, .44)), e - Vector((0, 0, .52))], [.004, .016, .010, .003], "drvo", srgb(0x7a5c3c), 8)
    # 5 dvoje djece s guskama
    for nm, at, face, age, ht, kosa, gen in (("dijete1", (150.0, 145.8), (152.5, 148.5), .20, .45, 0x8a6a42, 1.), ("dijete2", (151.5, 149.8), (153, 147.0), .14, .40, 0x7a5434, 0.)):
        person(nm, at, face, dict(gender=gen, age=age, koza="koza5", kosa=kosa, duzina=.09 if gen else .15, height=ht, muscle=.45, brow="eyebrow001"),
               ([("neck01", (0, -.25, 1)), *(arm("L", (.65, -.55, -.35), (.45, -.85, -.05)) if gen else arm("L", (.25, -.35, -.9), (-.45, -.75, .1))), *HANGR, *st(.08, -.1)], [], [fist("L", 40), fist("R", 25)]),
               dict(kroj=peasant((LAN, 0, 0), rub=.24, haljina=True, prljavo=.7), pojas=0x5a4a34, pojas_od="lan", bos=1), 6 + int(gen))
    if not WHO or "guske" in WHO:
        for i, (x, y, t) in enumerate(((152.9, 147.9, 1.), (153.5, 148.9, 2.2), (153.6, 146.7, .3), (154.7, 148.0, 2.8), (154.3, 149.8, 1.7), (152.2, 146.9, 4.))):
            goose((x, y), t, i + 1)
    # 6 kovač kod nakovnja; mjesto se računa kao u podgradje.smith
    q = L["houses"][4]
    m = podgradje.Yard(None, ground, None).frame(q["at"], math.radians(q.get("turn", 0)))
    a, bb = q["size"]
    x0 = a / 2 + .15
    anvil, smith = (m @ Vector((x0 + 1.95, -bb * .12, 0))).xy, (m @ Vector((x0 + 1.35, -bb * .12 - .28, 0))).xy
    b, M = person("kovac", tuple(smith), tuple(anvil), dict(age=.6, koza="koza1", kosa=0x33261c, duzina=.06, height=.5, muscle=.85, weight=.62, **BEARD),
                  ([("spine03", (.02, -.12, 1)), ("neck01", (0, -.40, 1)), *arm("L", (.30, -.45, -.85), (-.12, -.92, -.42)), *arm("R", (-.62, -.25, -.10), (-.10, -.55, .85)), *st(.14, -.12)], [], [fist("L"), fist("R")]),
                  dict(kroj=peasant((0xb3a688, 0x8a7f6a, 0x8a806c), kozna=0x5a3f2a, kapa=0x3a2c22, prljavo=.8), pojas=0x3a2617, cipele=0x33241a, zavrnuto=.20), 9)
    if b:
        h, d = grip(b, "R"), (M.to_3x3() @ Vector((-.1, .15, 1))).normalized()
        tube([h - d * .12, h + d * .30], [.013, .012], "drvo", srgb(0x9a7c58), 8)
        x = (M.to_3x3() @ Vector((0, 1, 0))).normalized()
        tube([h + d * .30 - x * .08, h + d * .30 - x * .079, h + d * .30 + x * .06, h + d * .30 + x * .061], [.01, .034, .030, .01], "gvozdje", (.16, .15, .14), 8)
        e = grip(b, "L")
        t = Vector((*anvil, ground(*anvil) + .72))
        tube([e, e.lerp(t, .6), t], [.009, .008, .009], "gvozdje", (.14, .13, .12), 6)
    # 7 i 8 trgovac i žena iz varoši
    b, _ = person("trgovac", (147.0, 139.6), (148.3, 140.7), dict(age=.55, koza="koza1", kosa=0x33241a, duzina=.12, height=.5, weight=.64, brada=.022),
                  ([("neck01", (.08, -.14, 1)), *arm("L", (.42, -.50, -.8), (-.20, -.92, .12)), *HANGR, *st()], [], [("L", (18, 24, 30, 34)), fist("R", 30)]),
                  dict(kroj=gown(0x2f3e57, .36, .07, 0x4a2a24, kapa=0x3a2620, obrub=0x5a4630), pojas=0x2e1c10, cipele=0x2b1e16), 10)
    if b:
        blob(b["upperleg01.R"] + Vector((0, 0, .02)) + (M.to_3x3() @ Vector((-.12, -.12, 0)) if M else Vector()), (.045, .035, .065), "kozac", srgb(0x5a3a20), 2, .2)
    person("gradjanka", (148.4, 140.8), (147.0, 139.6), dict(gender=0., age=.46, koza="koza5", kosa=0x6a4326, height=.5, cupsize=.5, brow="eyebrow001"),
           ([("neck01", (-.05, -.12, 1)), *arm("L", (.28, -.30, -.9), (-.62, -.70, .05)), *arm("R", (-.28, -.30, -.9), (.60, -.72, 0)), *st(.05, -.06)], [], [fist("L", 40), fist("R", 40)]),
           dict(kroj=gown(0x7d2f28, .03, .09, obrub=0x4a1c18), pojas=0x2e1c10, rubac=0xefe9da, cipele=0x2b1e16), 11)
    # 9 čobanin iznad podgrađa
    b, _ = person("cobanin", (92.4, 152.0), (108, 146), dict(age=.7, koza="koza2", kosa=0x6b5f50, duzina=.13, height=.52, **BEARD),
                  ([("neck01", (.06, -.12, 1)), *arm("L", (.38, -.62, -.70), (-.05, -.80, .45)), *arm("R", (-.24, -.10, -1), (.30, -.70, -.45)), *st(.12, -.12)], [], [fist("L"), fist("R", 40)]),
                  dict(kroj=peasant((0xc2b697, 0xada183, 0x8f8570), gunj=0x4a3a2c, kapa=0x4a3c30, vrh=.11), pojas=0x3a2617, cipele=0x4a3422, ogrtac=0x8f836e, ogrtac_do=.45, ogrtac_oko=1.95, obod=.06), 12)
    if b:
        spear(grip(b, "L"), 1.85, (.04, .02), False)
    if not WHO or "ovce" in WHO:
        for i in range(13):
            sheep((97 + r.uniform(-6, 7), 158 + r.uniform(-7, 8)), r.uniform(0, 6.28), i + 1, .62 if i in (3, 8) else 1.)
    # 10 franjevac pred crkvom
    person("fratar", (84.0, 184.4), (100, 172), dict(age=.68, koza="koza2", kosa=0x5f564c, duzina=.045, tonzura=1, height=.46, weight=.6),
           ([("neck01", (0, -.35, 1)), *arm("L", (.3, -.35, -.9), (-.55, -.75, .05)), *arm("R", (-.3, -.35, -.9), (.55, -.75, .02)), *st(.06, -.06)], [], [fist("L", 40), fist("R", 40)]),
           dict(kroj=gown(0x6f675c, .03, .08), pojas=0xd8cdb0, pojas_od="lan", kapuljaca=1, cipele=0x4a3422), 13)


def fortress():
    st = stand
    b, M = person("vlastelin", (106.4, -39.0), (98, -28), dict(age=.66, koza="koza1", kosa=0x5a4636, duzina=.13, height=.56, muscle=.6, brada=.035),
                  ([("neck01", (-.05, -.10, 1)), *arm("L", (.36, -.10, -.9), (-.05, -.75, -.35)), *HANGR, *st(.12, -.14)], [], [fist("L", 55), fist("R", 30)]),
                  dict(kroj=gown(0x4a2018, .30, .07, 0x2a2430, kapa=0x5c1f1a, obrub=0x9a6a3a, ogrtac=0x8e2a22, krzno=0x9a5a2c, postava=0x6b4a30), pojas=0x2a1a10, cipele=0x2b1e16, ogrtac_do=.2), 14)
    if b:
        blade(M, b)
    b, M = person("pratilac", (103.6, -38.0), (98, -28), dict(age=.46, koza="koza3", kosa=0x4a3020, duzina=.10, height=.55, muscle=.66, brada=.015),
                  ([("neck01", (.08, -.10, 1)), *HANGL, *arm("R", (-.45, -.50, -.72), (-.10, -.72, .55)), *st()], [], [fist("L", 30), fist("R")]),
                  dict(kroj=gown(0x5a4030, .42, .06, 0x6a2a24, kapa=0x3a3028), pojas=0x2a1a10, cipele=0x2b1e16), 15)
    if b:
        blade(M, b)
        spear(grip(b, "R"), 2.4)
    person("vlastelinka", (101.2, -58.6), (108, -56), dict(gender=0., age=.48, koza="koza5", kosa=0x6a4326, height=.52, cupsize=.5, brow="eyebrow001"),
           ([("neck01", (.05, -.10, 1)), *arm("L", (.28, -.26, -.9), (-.60, -.72, .02)), *arm("R", (-.28, -.26, -.9), (.58, -.74, 0)), *st(.05, -.06)], [], [fist("L", 40), fist("R", 40)]),
           dict(kroj=gown(0x2c4438, .02, .10, obrub=0x8a6a34, ogrtac=0x26354a, postava=0x6b4a30), pojas=0xa8894a, rubac=0xf1ecdf, cipele=0x2b1e16, ogrtac_do=.10, ogrtac_oko=1.9), 16)
    for i, (at, face) in enumerate((((109.9, -44.4), (104, -34)), ((113.6, -45.0), (112, -34)))):
        b, M = person(f"strazar{i + 1}", at, face, dict(age=.5 + .1 * i, koza=("koza3", "koza1")[i], kosa=0x4a3524, duzina=.08, height=.52, muscle=.7, brada=.02 * i + .012),
                      ([("neck01", (0, -.10, 1)), *HANGL, *arm("R", (-.42, -.42, -.78), (-.15, -.75, .55)), *st(.12, -.12)], [], [fist("L", 30), fist("R")]),
                      dict(kroj=gown(0xb3a688, .46, .05, 0x5a4a3a, "lan", kapa=0x55524e), pojas=0x3a2617, cipele=0x33241a), 17 + i)
        if b:
            spear(grip(b, "R"), 2.35, (.02, .03 * (1 - 2 * i)))


def garrison():
    """Posada Tabora 1530, odjeća po čovjeku i konjaniku s drvoreza Kamengrada."""
    st = stand
    b, M = person("subasa", (-5.2, 4.2), (-8.4, 1.8), dict(age=.62, koza="koza1", kosa=0x241a14, duzina=.05, height=.52, weight=.62, brada=.035),
                  ([("neck01", (0, -.08, 1)), *arm("L", (.40, -.25, -.9), (-.38, -.82, -.08)), *HANGR, *st()], [], [fist("L", 50), fist("R", 30)]),
                  dict(kroj=kaftan(0x7a2430, .06, velik=1.25, preko=0x2e4a45), pojas=0xc9b98a, pojas_od="lan", obod=.075, cipele=0x7a3a1c), 20)
    if b:
        blade(M, b, True)
    for i, (nm, at, face, boja, tur) in enumerate((("vojnik1", (-7.9, 2.6), (-5.2, 4.2), 0x2f4560, 0xded6c2), ("vojnik2", (17.0, -6.9), (26, -8), 0x8a6a2c, 0xe2dac8), ("vojnik3", (16.9, -2.9), (26, -2), 0x6a2622, 0xd8cfba), ("vojnik4", (2.0, 7.4), (-5, 5), 0x4a5638, 0xe0d8c6))):
        spearman = i in (1, 2)
        b, M = person(nm, at, face, dict(age=.5 + .05 * i, koza=("koza3", "koza1", "koza3", "koza2")[i], kosa=0x241a14, duzina=.05, height=.48 + .03 * i, muscle=.68, brada=(.012, .03, .018, .04)[i]),
                      ([("neck01", (0, -.10, 1)), *arm("L", (.34, -.20, -.9), (-.05, -.70, -.45)), *(arm("R", (-.42, -.42, -.78), (-.15, -.75, .55)) if spearman else HANGR), *st(.12, -.12)], [], [fist("L", 45), fist("R", 70 if spearman else 30)]),
                      dict(kroj=kaftan(boja, .34, tur, .92, 0x8a7a5c, None, (0x7a2430, 0x2e4a45)[i % 2]), pojas=(0x8a2a24, 0xc9b98a, 0x3a4a5a, 0x7a2430)[i], pojas_od="lan", obod=.075, cipele=0x5a2c18), 21 + i)
        if b:
            blade(M, b, True)
            if spearman:
                spear(grip(b, "R"), 2.5, (.02, .02))
                F = (M.to_3x3() @ Vector((0, -1, 0))).normalized()
                shield(grip(b, "L") + F * .06, F + Vector((0, 0, .15)), .29, (0x7a2d22, 0x2e4a55)[i - 1])


def dress(name):
    m = bpy.data.materials[name]
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    o, b = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(b.outputs[0], o.inputs[0])
    rough, metal = {"gvozdje": (.45, .9), "kozac": (.6, 0.), "staklo": (.05, 0.), "oko": (.15, 0.), "kosa": (.6, 0.), "dlaka": (.62, 0.)}.get(name, (.62, 0.) if name.startswith("koza") else (.9, 0.))
    b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = rough, metal
    img, nor = Path(IMG) / f"{name}.png", Path(IMG) / f"{name}_n.png"
    if img.exists():
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(str(img), check_existing=True)
        nt.links.new(t.outputs[0], b.inputs["Base Color"])
        if name.startswith("obrva"):
            nt.links.new(t.outputs[1], b.inputs["Alpha"])
    if nor.exists():
        t, k = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeNormalMap")
        t.image = bpy.data.images.load(str(nor), check_existing=True)
        t.image.colorspace_settings.name = "Non-Color"
        nt.links.new(t.outputs[0], k.inputs[1])
        nt.links.new(k.outputs[0], b.inputs["Normal"])


def join():
    """Jedan predmet po materijalu, UV u zapisu koji čitaju svijet1530.js i film.py (razmjera 64)."""
    byname = {}
    for o in ALL:
        byname.setdefault(o.data.materials[0].name.split(".")[0], []).append(o)
    for name, obs in byname.items():
        for o in obs:
            for a in list(o.data.attributes):
                if a.name == "rest":
                    o.data.attributes.remove(a)
            if o.data.uv_layers:
                o.data.uv_layers[0].name = "UVMap"
            while len(o.data.uv_layers) > 1:
                o.data.uv_layers.remove(o.data.uv_layers[-1])
            o.data.materials[0] = bpy.data.materials.get(name) or o.data.materials[0]
            o.vertex_groups.clear()
            o.data.color_attributes.active_color_index = o.data.color_attributes.render_color_index = o.data.color_attributes.find("Col")
        bpy.ops.object.select_all(action="DESELECT")
        for o in obs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = obs[0]
        if len(obs) > 1:
            bpy.ops.object.join()
        if (Path(IMG) / f"{name}_n.png").exists():
            q = obs[0].data.uv_layers[0].data
            u = np.empty(len(q) * 2, "f4")
            q.foreach_get("uv", u)
            q.foreach_set("uv", np.clip(u / 64 + .5, 0, 1))
        obs[0].name = obs[0].data.name = "nar_" + name
        if not name.startswith("predmet_"):  # predmeti imaju svoje slike
            dress(name)
        print(name, sum(len(p.vertices) - 2 for p in obs[0].data.polygons), end="  ")


WHO = set(ARG[5].split(",")) if len(ARG) > 5 else None
if __name__ == "__main__":
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    t0 = time.time()
    village()
    fortress()
    garrison()
    join()
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
    print("\nGOTOVO", round(time.time() - t0, 1))
