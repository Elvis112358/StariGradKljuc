"""Dvorište Tabora za snimak: posada oko vatre, subaša, konj, oružje i pokućstvo (docs/PODGRADJE-I-NAROD.md, dio 6).

  blender -b -P tools/blender/dvor.py -- <ph/model> <mpfb/sys> <slike> <konj.blend> <izlaz.blend> [ko,ko,...]

Odjeća ide po čovjeku s drvoreza Kamengrada; raspored, lica, boje i predmeti su zamišljeni.
Mjesta su zadana prema oku snimka: P(d, s) je d metara pravo ispred posjetioca i s metara udesno."""
import math
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

import sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent.parent)]
import selo  # noqa: E402
from selo import ALL, KONJ, OUT, PH, blade, blob, bucket, g, grip, ground, konji, ljudi, person, place, r, shield, spear, stone, tube  # noqa: E402
from ljudi import boxuv, coords, mesh, srgb  # noqa: E402
from narod import HANGL, HANGR, arm, fist, kaftan, leg, stand  # noqa: E402

EYE, LOOK = Vector((1.6, 8.6, 0)), math.radians(232.74)
AHEAD, RIGHT = Vector((math.sin(LOOK), math.cos(LOOK), 0)), Vector((math.cos(LOOK), -math.sin(LOOK), 0))
FIRE = (5.4, -1.2)


def P(d, s):
    q = EYE + AHEAD * d + RIGHT * s
    return q.x, q.y


def prop(name, at, rot, size):
    """Predmet s Poly Havena (CC0), postavljen na tlo."""
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f"{PH}/{name}/{name}.gltf")
    new = [o for o in bpy.data.objects if o not in old]
    bpy.context.view_layer.update()
    out = []
    for o in [o for o in new if o.type == "MESH"]:
        c = o.copy()
        c.data = o.data.copy()
        c.data.transform(o.matrix_world)
        c.matrix_world, c.parent = Matrix(), None
        bpy.context.scene.collection.objects.link(c)
        out.append(c)
    for o in new:
        bpy.data.objects.remove(o)
    q = np.concatenate([coords(o) for o in out])
    c = (q.max(0) + q.min(0)) / 2
    T = Matrix.Scale(size / (q.max(0) - q.min(0)).max(), 4) @ Matrix.Translation((-c[0], -c[1], -q[:, 2].min()))
    for o in out:
        o.data.transform(T)
        for a in list(o.data.color_attributes):
            o.data.color_attributes.remove(a)
        o.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.ones(len(o.data.vertices) * 4, "f4"))
        for m in o.data.materials:
            m.name = "predmet_" + name
    place(out, at, rot)


def turned(c, prof, mat, tints, n=36, wood=False):
    """Tijelo na tokarskom kolu: zdjela, sto, kotao."""
    V, C = [], []
    for i, (k, h) in enumerate(prof):
        for j in range(n):
            t = 2 * math.pi * j / n
            V.append(Vector(c) + Vector((math.cos(t) * k, math.sin(t) * k, h)))
            q = tints
            C.append([x * (1 + (.12 * noise.noise(Vector((math.cos(t) * k * 9, math.sin(t) * k * 60, h * 9))) if wood else 0)) for x in q])
    o = mesh("tokareno", V, [(i * n + j, i * n + (j + 1) % n, i * n + n + (j + 1) % n, i * n + n + j) for i in range(len(prof) - 1) for j in range(n)], mat, tints=C)
    boxuv(o, .5)
    ALL.append(o)
    return o


def hearth(at):
    f = g(*at)
    for i in range(12):
        t = 2 * math.pi * i / 12 + r.uniform(-.1, .1)
        q = r.uniform(.46, .53)
        blob(f + Vector((math.cos(t) * q, math.sin(t) * q, .04)), (r.uniform(.11, .15), r.uniform(.08, .11), r.uniform(.08, .12)), "stijena", (.72, .69, .64) if i % 3 else (.4, .37, .34), i, .5, 16, 11, Matrix.Rotation(t, 3, "Z"))
    for i in range(8):
        t = 2 * math.pi * i / 8 + r.uniform(-.2, .2)
        a, b = f + Vector((math.cos(t) * .40, math.sin(t) * .40, .05)), f + Vector((-math.cos(t) * .05, -math.sin(t) * .05, .20 + .03 * (i % 3)))
        tube([a, a.lerp(b, .5) + Vector((0, 0, .015)), b], [.038, .036, .026], "kora", [(.75, .66, .56), (.12, .10, .09)][i % 2], 10)
    ring = [f + Vector((math.cos(k * math.pi / 14), math.sin(k * math.pi / 14), 0)) * 1 for k in range(28)]
    ALL.append(mesh("zar", [f + Vector((0, 0, .06))] + [f + (q - f) * (.31 + .05 * math.sin(k * 2.7)) for k, q in enumerate(ring)], [(0, k + 1, (k + 1) % 28 + 1) for k in range(28)], "zar"))
    top = f + Vector((0, 0, 1.72))
    for i in range(3):
        t = 2 * math.pi * i / 3 + .9
        q = f + Vector((math.cos(t) * .82, math.sin(t) * .82, 0))
        q.z = ground(q.x, q.y)
        tube([q, q.lerp(top, .5) + Vector((.01, .01, 0)), top + (top - q).normalized() * .12], [.027, .024, .018], "kora", (.72, .64, .55), 9)
    tube([top - Vector((0, 0, .08 * k)) for k in range(12)], .008, "gvozdje", (.08, .075, .07), 6)
    pot = f + Vector((0, 0, .46))
    turned(pot, [(.01, 0), (.13, .015), (.22, .07), (.255, .16), (.24, .24), (.215, .28), (.235, .31), (.21, .31), (.20, .28), (.225, .22), (.20, .14), (.01, .20)], "gvozdje", (.24, .11, .05))
    tube([pot + Vector((math.cos(a) * .22, 0, .29 + math.sin(a) * .24)) for a in np.linspace(0, math.pi, 14)], .008, "gvozdje", (.07, .065, .06), 6)
    return pot + Vector((0, 0, .34))


def kilim(at, turn, size=(1.25, 2.1), seed=1):
    """Tkani ćilim: pruge i stepenasti rombovi, resa na krajevima."""
    red, blue, cream, ochre, dark = (srgb(c) for c in (0x8a2a22, 0x2c3f5c, 0xd8c8a2, 0xb58436, 0x2e2320))
    nx, ny = 100, 168
    R, o = Matrix.Rotation(turn, 3, "Z"), g(*at)
    V, C = [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            u, v = i / nx - .5, j / ny - .5
            q = o + R @ Vector((u * size[0], v * size[1], 0))
            q.z = ground(q.x, q.y) + .022 + .010 * noise.noise(Vector((u * 5, v * 9, seed))) + .012 * max(0, noise.noise(Vector((u * 1.5, v * 3, seed + 4))))
            V.append(q)
            band = abs(v) * 14
            step = lambda x, k: math.floor(x * k) / k
            d = abs(step(u, 24)) * 2.2 + abs(step(((v * 5) % 1) - .5, 12)) * 1.1
            c = cream if abs(u) > .455 or abs(v) > .478 else dark if abs(u) > .435 or abs(v) > .466 else blue if d < .16 else ochre if d < .28 else cream if d < .36 else red if int(band) % 7 < 5 else blue
            w = .86 + .22 * noise.noise(Vector((u * 7, v * 11, seed))) + .10 * ((j % 2) - .5)
            C.append([x * w for x in c])
    m = mesh("cilim", V, [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)], "vuna", tints=C)
    boxuv(m, .3)
    ALL.append(m)
    S = []
    for e in (-1, 1):
        for k in range(150):
            a = o + R @ Vector(((k / 149 - .5) * size[0], e * size[1] / 2, 0))
            a.z = ground(a.x, a.y) + .02
            b = a + R @ Vector((r.uniform(-.012, .012), e * r.uniform(.05, .08), 0))
            b.z = ground(b.x, b.y) + .008
            S.append(([a, a.lerp(b, .5), b], Vector((0, 0, 1))))
    ALL.append(ljudi.ribbons(S, .003, "kosa", srgb(0xcbbb98), .2, 5))


def meal(at):
    """Niska sinija s hljebom, zdjelama i ibrikom."""
    c = g(*at, .03)
    oak, pale = srgb(0x7a5a3c), srgb(0xb4946a)
    turned(c, [(.01, 0), (.24, 0), (.26, .02), (.23, .16), (.23, .20), (.40, .205), (.41, .215), (.41, .235), (.39, .24), (.385, .23), (.01, .23)], "drvo", oak, 56, True)
    top = c + Vector((0, 0, .232))
    for x, y, s in ((.17, .10, 1.), (-.06, .22, .8), (-.18, -.10, .9)):
        turned(top + Vector((x, y, 0)), [(.01, 0), (.045 * s, 0), (.05 * s, .008), (.085 * s, .035), (.098 * s, .058), (.090 * s, .058), (.07 * s, .034), (.01, .020)], "drvo", pale, 28, True)
    for x, y, t in ((.04, -.20, 1), (.10, -.12, 2)):
        blob(top + Vector((x, y, .02)), (.10, .095, .026), "vuna", srgb(0xb07a3e), t, .14, 22, 10)
    turned(top + Vector((-.02, .02, 0)), [(.01, 0), (.05, 0), (.045, .012), (.075, .05), (.08, .085), (.05, .13), (.028, .16), (.030, .20), (.042, .215), (.036, .215), (.02, .19)], "gvozdje", (.55, .30, .13), 30)


def cushion(at, turn, tint, k=1.):
    blob(g(*at, .10 * k), (.30 * k, .22 * k, .105 * k), "vuna", srgb(tint), int(tint) % 9, .12, 26, 14, Matrix.Rotation(turn, 3, "Z"))


def rack(at, turn):
    """Koplja naslonjena uza zid, a na prečki štitovi, luk i tobolac."""
    R, o = Matrix.Rotation(turn, 3, "Z"), g(*at)
    put = lambda x, y, z: o + R @ Vector((x, y, z))
    wood = srgb(0x8a6c4a)
    for x in (-.95, .95):
        tube([put(x, 0, -.2), put(x, 0, 1.28)], [.045, .036], "drvo", wood, 12)
        tube([put(x, .42, -.02), put(x, 0, .95)], [.03, .026], "drvo", wood, 10)
    for z in (.45, 1.16):
        tube([put(-1.1, .0, z), put(0, .005, z - .015), put(1.1, 0, z)], [.032, .034, .03], "drvo", wood, 12)
    n = (R @ Vector((0, 1, .12))).normalized()
    for x, z, s, c in ((-.62, .84, .30, 0x7a2d22), (.02, .82, .31, 0x2e4a55), (.64, .85, .29, 0x9a6a2c)):
        shield(put(x, .07, z), n, s, c)
    for i in range(5):
        x = -.86 + i * .40 + r.uniform(-.05, .05)
        a, b = put(x + .1, .16, 0), put(x, -.34, 2.3)
        a.z = ground(a.x, a.y)
        d = (b - a).normalized()
        tube([a + d * 2.35 * k / 5 for k in range(6)], [.016, .017, .017, .017, .016, .014], "drvo", srgb(0x9a7c58), 10)
        e, s = a + d * 2.35, d.orthogonal().normalized()
        V, q = [], d.cross(s)
        for h, w, t in ((0, .012, .012), (.12, .016, .014), (.18, .012, .010), (.24, .032, .007), (.30, .034, .008), (.46, .001, .001)):
            V += [e + d * (h - .06) + s * w, e + d * (h - .06) + q * t, e + d * (h - .06) - s * w, e + d * (h - .06) - q * t]
        ALL.append(mesh("vrh", V, [(j * 4 + i, j * 4 + (i + 1) % 4, j * 4 + 4 + (i + 1) % 4, j * 4 + 4 + i) for j in range(5) for i in range(4)], "gvozdje", (.42, .41, .40), smooth=False))
    # luk na prečki
    bow = [(-.02, 1.20), (.05, 1.06), (.16, .90), (.18, .72), (.12, .62), (.18, .52), (.16, .34), (.05, .18), (-.02, .04)]
    tube([put(1.16 + x * .9, .06, z + .05) for x, z in bow], [.007, .012, .014, .013, .015, .013, .014, .012, .007], "kozac", srgb(0x3a2214), 10)
    tube([put(1.142, .06, 1.25), put(1.142, .06, .09)], .002, "lan", srgb(0xd8cdb0), 5)


def horse_at(at, heading, coat, gear, seed, post):
    with bpy.data.libraries.load(KONJ) as (src, dst):
        dst.objects = ["konj"]
    base = dst.objects[0]
    base.name = "goli"
    bpy.context.scene.collection.objects.link(base)
    bpy.context.view_layer.update()
    obs, chin = konji.horse(base, coat, seed, gear)
    c = place(obs, g(*at), heading + math.pi) @ chin
    p = g(*post)
    tube([p - Vector((0, 0, .3)), p + Vector((.01, 0, .6)), p + Vector((0, .01, 1.25))], [.07, .065, .055], "kora", (.85, .78, .68), 14)
    e = p + Vector((0, 0, 1.1))
    tube([c.lerp(e, k / 10) - Vector((0, 0, .2 * math.sin(math.pi * k / 10))) for k in range(11)], .009, "lan", srgb(0x8a7650), 6)
    bpy.data.objects.remove(base)


def hay(at, size=(.6, .45), n=2600, h=.34):
    S = []
    for _ in range(n):
        x, y = r.gauss(0, size[0] * .5), r.gauss(0, size[1] * .5)
        c = g(at[0] + x, at[1] + y, r.random() * h * max(0, 1 - math.hypot(x / size[0], y / size[1])) + .01)
        d = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, .35))).normalized()
        w = r.uniform(.10, .24)
        S.append(([c - d * w, c, c + d * w - Vector((0, 0, .02))], Vector((0, 0, 1))))
    ALL.append(ljudi.ribbons(S, .0035, "kosa", srgb(0xa08a4c), .35, 3))


def logs(at, turn, n=(8, 7, 5)):
    R = Matrix.Rotation(turn, 3, "Z")
    for row, k in enumerate(n):
        for i in range(k):
            p = g(*at) + R @ Vector(((i + row * .5) * .14, 0, 0)) + Vector((0, 0, .07 + row * .12))
            d, l = R @ Vector((r.uniform(-.04, .04), 1, 0)), r.uniform(.38, .50)
            tube([p - d * l, p - d * l * .98, p + d * l * .98, p + d * l], [.054, .064, .060, .052], "kora", (.85, .78, .7), 9)


def seat(b):
    """Trupac ispod onoga ko sjedi."""
    s = b["upperleg01.L"].lerp(b["upperleg01.R"], .5)
    d = (b["upperleg01.L"] - b["upperleg01.R"]).normalized()
    top = s.z - .095
    rad = max(.12, (top - ground(s.x, s.y)) / 2 + .02)
    m = Vector((s.x, s.y, top - rad))
    tube([m + d * k for k in (-.62, -.60, -.3, 0, .3, .56, .58)], [rad * .93, rad, rad * 1.02, rad, rad * .98, rad * .97, rad * .9], "kora", (.8, .74, .66), 20)


def tabor():
    f = P(*FIRE)
    lid = hearth(f)
    st = stand
    # Subaša, i vojnik koji mu nešto javlja
    b, M = person("subasa", P(4.9, 1.6), P(1.0, -1.2), dict(age=.62, koza="koza1", kosa=0x241a14, duzina=.05, height=.52, weight=.62, brada=.035),
                  ([("neck01", (.04, -.08, 1)), *arm("L", (.40, -.25, -.9), (-.38, -.82, -.08)), *HANGR, *st()], [], [fist("L", 50), fist("R", 30)]),
                  dict(kroj=kaftan(0x7a2430, .06, velik=1.25, preko=0x2e4a45), pojas=0xc9b98a, pojas_od="lan", obod=.075, cipele=0x7a3a1c), 20)
    if b:
        blade(M, b, True)
    b, M = person("javlja", P(6.0, 3.0), P(4.9, 1.6), dict(age=.40, koza="koza3", kosa=0x241a14, duzina=.05, height=.5, muscle=.66, brada=.012),
                  ([("neck01", (0, -.14, 1)), *arm("L", (.34, -.40, -.8), (-.12, -.95, -.05)), *HANGR, *st(.10, -.12)], [], [fist("L", 20), fist("R", 30)]),
                  dict(kroj=kaftan(0x2f4560, .34, 0xded6c2, .92, 0x8a7a5c, None, 0x7a2430), pojas=0x8a2a24, pojas_od="lan", obod=.075, cipele=0x5a2c18), 21)
    if b:
        blade(M, b, True)
    # Kuhar miješa, dvojica sjede
    at = P(6.35, -.35)
    b, M = person("kuhar", at, f, dict(age=.6, koza="koza2", kosa=0x3a2c20, duzina=.05, height=.46, weight=.7, brada=.04),
                  ([("spine03", (0, -.16, 1)), ("neck01", (0, -.45, 1)), *arm("R", (-.26, -.50, -.80), (.16, -.93, -.18)), *arm("L", (.52, .10, -.82), (-.35, -.60, -.62)), *st(.12, -.12)], [], [fist("R", 68), fist("L", 35)]),
                  dict(kroj=kaftan(0x8a7046, .40, 0xe2dac8, .88, 0x7a6c52, None, 0x5a2c20), pojas=0x5a3a24, pojas_od="lan", obod=.075, cipele=0x4a2a18), 27)
    if b:
        w = grip(b, "R")
        tube([lid - Vector((0, 0, .14)), lid.lerp(w, .5), w, w + (w - lid).normalized() * .14], [.012, .010, .012, .012], "drvo", srgb(0x8d7252), 8)
    sit = lambda a, k: [*leg("L", (.22, -1, .02), (.05, -.10 - k, -1)), *leg("R", (-.28, -1, -.02), (-.06, .08, -1))]
    b, M = person("sjedi1", P(6.5, -2.35), f, dict(age=.36, koza="koza3", kosa=0x241a14, duzina=.05, height=.5, brada=.006, brow="eyebrow006"),
                  ([("spine03", (0, -.26, 1)), ("neck01", (.10, -.25, 1)), *arm("L", (.30, -.58, -.74), (-.30, -.88, -.05)), *arm("R", (-.30, -.58, -.74), (.32, -.88, .02)), *sit(0, .02)], [], [fist("L", 50), fist("R", 50)]),
                  dict(kroj=kaftan(0x4a5638, .44, 0xe0d8c6, .9, 0x8a7a5c, None, 0x2e4a45), pojas=0x7a2430, pojas_od="lan", obod=.075, cipele=0x5a2c18), 24)
    if b:
        seat(b)
        w = grip(b, "L").lerp(grip(b, "R"), .5)
        turned(w + Vector((0, 0, -.01)), [(.01, 0), (.045, 0), (.09, .03), (.10, .055), (.09, .055), (.01, .03)], "drvo", srgb(0xb4946a), 26, True)
    b, M = person("sjedi2", P(4.75, -2.7), f, dict(age=.7, koza="koza1", kosa=0x6b6259, duzina=.05, height=.5, weight=.6, brada=.05, boja_brade=0x7d756b),
                  ([("spine03", (0, -.20, 1)), ("neck01", (-.12, -.15, 1)), *arm("L", (.34, -.52, -.76), (-.10, -.98, .05)), *arm("R", (-.34, -.44, -.80), (-.06, -.90, -.35)), *sit(0, -.10)], [], [fist("L", 25), fist("R", 35)]),
                  dict(kroj=kaftan(0x6a2622, .42, 0xd8cfba, .95, 0x8a7a5c, None, 0x7a2430), pojas=0xc9b98a, pojas_od="lan", obod=.075, cipele=0x5a2c18), 26)
    if b:
        seat(b)
    # Stražar s kopljem i štitom kod konja
    b, M = person("strazar", P(7.7, 4.0), P(3.0, 2.2), dict(age=.5, koza="koza1", kosa=0x241a14, duzina=.05, height=.54, muscle=.7, brada=.022),
                  ([("neck01", (0, -.10, 1)), *arm("L", (.34, -.20, -.9), (-.05, -.70, -.45)), *arm("R", (-.42, -.42, -.78), (-.15, -.75, .55)), *st(.12, -.12)], [], [fist("L", 45), fist("R", 70)]),
                  dict(kroj=kaftan(0x8a6a2c, .34, 0xe2dac8, .92, 0x8a7a5c, None, 0x2e4a45), pojas=0x3a4a5a, pojas_od="lan", obod=.075, cipele=0x5a2c18), 23)
    if b:
        blade(M, b, True)
        spear(grip(b, "R"), 2.5, (.02, .02))
        F = (M.to_3x3() @ Vector((0, -1, 0))).normalized()
        shield(grip(b, "L") + F * .06, F + Vector((0, 0, .15)), .29, 0x7a2d22)
    if selo.WHO and "oprema" not in selo.WHO:
        return
    head = math.atan2(-RIGHT.y, -RIGHT.x) + .22
    horse_at(P(8.6, 6.4), head, dict(dlaka=0x8f8a83, tamno=0x3c3a39, svijetlo=0xd8d4cc, griva=0xb9b3a8, noge=.45, jabuke=1), dict(boja=0x7a2a1e, rub=0xc9a55a, sedlo=1), 2, P(8.3, 4.45))
    hay(P(8.0, 5.0))
    bucket(g(*P(7.6, 5.4), .46))
    rug, side = P(3.75, -1.75), math.radians(12)
    kilim(rug, side + math.pi / 2)
    meal(rug)
    cushion(P(3.9, -2.75), 1.1, 0x7a2d22)
    cushion(P(3.35, -.75), .5, 0x2e4a55)
    wall = Vector((math.cos(side), math.sin(side), 0))
    q = Vector((-.81, 2.72, 0)) + wall * 1.75 + Vector((-math.sin(side), math.cos(side), 0)) * .52
    rack((q.x, q.y), side)
    logs(P(7.3, -1.6), 1.2)
    for d, s, a, k in ((9.6, -2.2, .4, .92), (10.2, -1.5, 2., .9)):
        prop("wine_barrel_01", g(*P(d, s)), a, k)
    prop("treasure_chest", g(*P(8.9, -.6)), .6, .95)
    prop("brass_pot_01", g(*P(4.55, -.55)), 1., .24)
    for d, s, a, c in ((9.2, .35, .3, 0xb6a580), (9.6, .8, 1.4, 0xa8956e), (9.35, .62, 2.2, 0xc0b08c)):
        blob(g(*P(d, s), .22 if c != 0xc0b08c else .55), (.30, .23, .27), "lan", srgb(c), int(a * 10), .22, 26, 18, Matrix.Rotation(a, 3, "Z"))
    prop("wooden_bucket_01", g(*P(5.9, .55)), .5, .36)


if __name__ == "__main__":
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    t0 = time.time()
    tabor()
    selo.join()
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
    print("\nVATRA", [round(x, 2) for x in g(*P(*FIRE))], "GOTOVO", round(time.time() - t0, 1))
