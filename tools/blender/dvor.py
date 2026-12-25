"""Ljudi i predmeti za snimke na jednom mjestu: dvorište Tabora, dvorište tvrđave, ulaz u tvrđavu i plato kod crkve (docs/PODGRADJE-I-NAROD.md, dijelovi 5 i 6).

  MJESTO=tabor|grad|kapija|crkva blender -b -P tools/blender/dvor.py -- <ph/model> <mpfb/sys> <slike> <konj.blend> <izlaz.blend> [ko,ko,...]

Osmanska odjeća ide po čovjeku s drvoreza Kamengrada, a vlastela po dubrovačkim knjigama i stećcima; raspored, lica, boje i predmeti su zamišljeni.
Mjesta su zadana prema oku snimka: P(d, s) je d metara pravo ispred posjetioca i s metara udesno."""
import math
import os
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
from narod import HANGL, HANGR, LAN, SUKNO, arm, fist, gown, kaftan, leg, peasant, stand, step  # noqa: E402

SPOT = os.environ.get("MJESTO", "tabor")
EYE, LOOK = {"tabor": (Vector((1.6, 8.6, 0)), math.radians(232.74)), "kapija": (Vector((97.4, -32., 0)), math.radians(138.87)), "crkva": (Vector((81.5, 177., 0)), math.radians(33.69)),
             "grad": (Vector((145.4, -63.3, 0)), math.radians(280.4))}[SPOT]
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


def horse_at(at, heading, coat, gear, seed, post=None, hand=None):
    with bpy.data.libraries.load(KONJ) as (src, dst):
        dst.objects = ["konj"]
    base = dst.objects[0]
    base.name = "goli"
    bpy.context.scene.collection.objects.link(base)
    bpy.context.view_layer.update()
    obs, chin = konji.horse(base, coat, seed, gear)
    c = place(obs, g(*at), heading + math.pi) @ chin
    if post:
        p = g(*post)
        tube([p - Vector((0, 0, .3)), p + Vector((.01, 0, .6)), p + Vector((0, .01, 1.25))], [.07, .065, .055], "kora", (.85, .78, .68), 14)
    e = hand or p + Vector((0, 0, 1.1))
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


def falcon(p, facing, up=Vector((0, 0, 1))):
    """Soko na ruci: tamna leđa, svijetla prsa s poprečnim prugama."""
    f = Vector((facing.x, facing.y, 0)).normalized()
    s = f.cross(up).normalized()
    back, pale, bar, yellow = srgb(0x474540), srgb(0xd9cdb4), srgb(0x5a4a3a), srgb(0xc9982c)
    axis = (up * .94 - f * .34).normalized()
    prof = [(-.150, .014), (-.120, .030), (-.075, .050), (-.02, .063), (.04, .064), (.085, .052), (.11, .040), (.135, .041), (.16, .040), (.182, .028), (.192, .006)]
    base, V, C, n = p + up * .20, [], [], 26
    front = s.cross(axis) * -1
    if front.dot(f) < 0:
        front = -front
    for i, (h, w) in enumerate(prof):
        c = base + axis * min(h, .10) + (up * max(0, h - .10)) + f * max(0, h - .10) * .22
        for j in range(n):
            t = 2 * math.pi * j / n
            V.append(c + (front * math.cos(t) + s * math.sin(t)) * w)
            face = math.cos(t)
            k = pale if face > .15 else back
            if face > .15 and h < .10 and (i + int(j * 1.7)) % 3 == 0:
                k = bar
            if h > .15:
                k = back
            C.append(k)
    ALL.append(mesh("soko", V, [(i * n + j, i * n + (j + 1) % n, i * n + n + (j + 1) % n, i * n + n + j) for i in range(len(prof) - 1) for j in range(n)], "vuna", tints=C))
    boxuv(ALL[-1], .2)
    for k in (-1, 1):  # krila sklopljena uz tijelo
        a = base + axis * .095 + s * k * .052 - front * .012
        b = base - axis * .16 - front * .045 + s * k * .012
        W, F = [], []
        for i in range(9):
            u = i / 8
            c = a.lerp(b, u) - front * .012 * math.sin(math.pi * u)
            w = .040 * math.sin(math.pi * min(1, u * .8 + .18)) + .004
            W += [c + front * w + s * k * .010, c + s * k * .022, c - front * w + s * k * .004]
        F = [(i * 3 + j, i * 3 + j + 1, i * 3 + j + 4, i * 3 + j + 3) for i in range(8) for j in range(2)]
        ALL.append(mesh("krilo", W, F, "vuna", tuple(x * .85 for x in back)))
        boxuv(ALL[-1], .2)
        tube([base - axis * .085 + s * k * .022 + front * .02, p + s * k * .020 + up * .02, p + s * k * .020 + f * .03], [.017, .008, .006], "vuna", yellow, 8)
    tube([base - axis * .13 - front * .02, base - axis * .22 - front * .045, base - axis * .29 - front * .06], [.022, .026, .020], "vuna", back, 8)
    head = base + axis * .10 + up * .055 + f * .012
    tube([head + f * .030, head + f * .052 - up * .004, head + f * .058 - up * .020], [.013, .008, .002], "gvozdje", srgb(0x4a4640), 8)
    for k in (-1, 1):
        blob(head + f * .026 + s * k * .028 + up * .006, (.007, .007, .007), "staklo", (.01, .01, .01), 1, 0, 10, 8)
    for k in (-1, 1):  # kožni remenčići
        tube([p + s * k * .02 + up * .02, p + s * k * .035 - up * .06, p + s * k * .02 - up * .16], .003, "kozac", srgb(0x5a3220), 5)


def lift(at, z, make):
    """Čovjek na bedemu: isti sklop, podignut sa tla na visinu z."""
    n = len(ALL)
    b, M = make()
    dz = z - ground(*at)
    for o in ALL[n:]:
        o.data.transform(Matrix.Translation((0, 0, dz)))
    return b, M


def basket(p, size=.34):
    """Pletena korpa na ruci."""
    c = Vector(p) - Vector((0, 0, .30))
    prof = [(.30, 0), (.42, .06), (.49, .35), (.50, .62), (.47, .62), (.44, .3), (.01, .10)]
    V, C, n = [], [], 40
    for i, (k, h) in enumerate(prof):
        for j in range(n):
            t = 2 * math.pi * j / n
            w = 1 + .03 * math.sin(j * math.pi / 2 + i * math.pi)
            V.append(c + Vector((math.cos(t) * k * size * w, math.sin(t) * k * size * w, h * size)))
            C.append([x * (.65 if (j // 2 + i) % 2 else 1.05) for x in srgb(0x9a7a4c)])
    ALL.append(mesh("korpa", V, [(i * n + j, i * n + (j + 1) % n, i * n + n + (j + 1) % n, i * n + n + j) for i in range(len(prof) - 1) for j in range(n)], "drvo", tints=C))
    boxuv(ALL[-1], .5)
    tube([c + Vector((math.cos(t) * size * .48, 0, size * .6 + math.sin(t) * size * .52)) for t in np.linspace(0, math.pi, 13)], .011, "drvo", srgb(0x8a6a40), 8)
    for i in range(16):
        blob(c + Vector((r.uniform(-.11, .11), r.uniform(-.11, .11), size * .58 + r.uniform(0, .04))), (.034, .034, .031), "vuna", srgb(r.choice((0x9a2a1c, 0xb8862c, 0x7f8a2c))), i, .08, 12, 9)


def kapija():
    st = stand
    # Vlastelin sa sokolom, konj i konjušar
    b, M = person("vlastelin", P(4.7, -1.15), P(.6, -1.9), dict(age=.66, koza="koza1", kosa=0x5a4636, duzina=.13, height=.56, muscle=.6, brada=.035),
                  ([("neck01", (.16, -.10, 1)), *arm("L", (.34, -.22, -.9), (.10, -.93, .22)), *arm("R", (-.36, -.05, -.92), (.05, -.60, -.60)), *st(.12, -.14)], [], [fist("L", 62), fist("R", 35)]),
                  dict(kroj=gown(0x4a2018, .30, .07, 0x2a2430, kapa=0x5c1f1a, obrub=0x9a6a3a, ogrtac=0x8e2a22, krzno=0x9a5a2c, postava=0x6b4a30), pojas=0x2a1a10, cipele=0x2b1e16, ogrtac_do=.2), 14)
    if b:
        blade(M, b, tilt=80)  # strmo, da korice ostanu pod ogrtačem
        h = grip(b, "L")
        F = (M.to_3x3() @ Vector((0, -1, 0))).normalized()
        side = (M.to_3x3() @ Vector((1, 0, 0))).normalized()
        falcon(h + Vector((0, 0, .045)), F * .55 + side * .85)
    b, M = person("konjusar", P(5.35, 1.15), P(3.2, -.8), dict(age=.42, koza="koza3", kosa=0x6a4a2c, duzina=.10, height=.5, muscle=.62, brada=.008),
                  ([("neck01", (.06, -.12, 1)), *arm("L", (.34, .02, -.93), (.05, -.45, -.88)), *arm("R", (-.42, -.35, -.80), (.05, -.80, .30)), *st(.12, -.10)], [], [fist("L", 30), fist("R", 65)]),
                  dict(kroj=gown(0x5a4030, .42, .06, 0x6a2a24, kapa=0x3a3028), pojas=0x2a1a10, cipele=0x2b1e16), 15)
    if not selo.WHO or "konj" in selo.WHO:
        d = AHEAD * -.80 - RIGHT * .60
        horse_at(P(7.3, 1.15), math.atan2(d.y, d.x), dict(dlaka=0x4a2917, tamno=0x120d0a, svijetlo=0x755338, griva=0x120d0a, noge=.55, lisa=1), dict(boja=0x7a2a1e, rub=0xc9a55a, sedlo=1), 1, None, grip(b, "R") if b else g(*P(5.4, .8), 1.3))
    # Vlastelinka i pratilja
    person("vlastelinka", P(5.9, -2.35), P(2.4, -.9), dict(gender=0., age=.48, koza="koza5", kosa=0x6a4326, height=.52, cupsize=.5, brow="eyebrow001"),
           ([("neck01", (.05, -.10, 1)), *arm("L", (.28, -.26, -.9), (-.60, -.72, .02)), *arm("R", (-.28, -.26, -.9), (.58, -.74, 0)), *st(.05, -.06)], [], [fist("L", 40), fist("R", 40)]),
           dict(kroj=gown(0x2c4438, .02, .10, obrub=0x8a6a34, ogrtac=0x26354a, postava=0x6b4a30), pojas=0xa8894a, rubac=0xf1ecdf, cipele=0x2b1e16, ogrtac_do=.10, ogrtac_oko=1.9), 16)
    b, _ = person("pratilja", P(6.9, -2.75), P(4.0, -1.6), dict(gender=0., age=.36, koza="koza5", kosa=0x4a3020, height=.46, cupsize=.45, brow="eyebrow001"),
                  ([("neck01", (-.06, -.18, 1)), *arm("L", (.36, -.10, -.92), (.02, -.50, -.86)), *arm("R", (-.28, -.24, -.9), (.50, -.80, .05)), *st(.05, -.05)], [], [fist("L"), fist("R", 40)]),
                  dict(kroj=gown(0x7a6a4c, .03, .08, obrub=0x5a4a34), pojas=0x3a2617, rubac=0xe6dfcc, cipele=0x33241a), 33)
    if b:
        basket(grip(b, "L"))
    # Kmet tjera tovar uz put prema vratima
    b, M = person("kmet", P(11.6, -1.7), P(20, -1.0), dict(age=.62, koza="koza1", kosa=0x4a3524, duzina=.10, height=.42, muscle=.6, brada=.03),
                  ([("spine03", (0, -.14, 1)), ("neck01", (.05, -.16, 1)), *HANGL, *arm("R", (-.30, -.30, -.85), (-.05, -.75, -.20)), *step(.30)], [], [fist("L", 35), fist("R")]),
                  dict(kroj=peasant((LAN, 0xb7ab92, 0xa39a84), gunj=SUKNO, kapa=0x5a4a3a), pojas=0x5c2420, pojas_od="vuna", cipele=0x4a3422, zavrnuto=.03), 3)
    if not selo.WHO or "konj" in selo.WHO:
        horse_at(P(12.7, -.4), math.atan2(AHEAD.y, AHEAD.x), dict(dlaka=0x5a3c22, tamno=0x1a120c, svijetlo=0x8a6a48, griva=0x1a120c, noge=.5), dict(boja=0x8a7a5a, rub=0x4a3a28, tovar=1), 4, None, grip(b, "R") if b else g(*P(12.4, -1.4), 1.2))
    # Straža na vratima i na bedemu iznad njih
    guard = lambda nm, at, face, i: person(nm, at, face, dict(age=.5 + .1 * (i % 2), koza=("koza3", "koza1")[i % 2], kosa=0x4a3524, duzina=.08, height=.52, muscle=.7, brada=.02 * (i % 2) + .012),
                                           ([("neck01", (0, -.10, 1)), *HANGL, *arm("R", (-.42, -.42, -.78), (-.15, -.75, .55)), *st(.12, -.12)], [], [fist("L", 30), fist("R")]),
                                           dict(kroj=gown((0xb3a688, 0x8a7a5c)[i % 2], .46, .05, 0x5a4a3a, "lan", kapa=0x55524e), pojas=0x3a2617, cipele=0x33241a), 17 + i)
    for i, at in enumerate((P(23.9, -1.7), P(23.6, 2.3))):
        b, M = guard(f"strazar{i + 1}", at, P(10, 0), i)
        if b:
            spear(grip(b, "R"), 2.35, (.02, .03 * (1 - 2 * i)))
    b, M = lift(P(26.6, 2.2), -7.28, lambda: guard("strazar3", P(26.6, 2.2), P(6, -3), 2))
    # Iza posjetioca: žena i dječak dolaze stazom iz podgrađa
    b, _ = person("kmetica", P(-5.4, .9), P(0, -.3), dict(gender=0., age=.5, koza="koza4", kosa=0x5a3d26, height=.42, cupsize=.45, brow="eyebrow001"),
                  ([("spine03", (.03, -.16, 1)), ("neck01", (.05, -.10, 1)), *arm("L", (.36, .02, -.92), (.05, -.40, -.90)), *arm("R", (-.28, -.10, -.95), (-.05, -.35, -.93)), *step(.20)], [], [fist("L"), fist("R", 30)]),
                  dict(kroj=peasant((LAN, 0, 0), rub=.07, haljina=True, gunj=0x5d5348, pregaca=0xa39678), pojas=0x6a2a24, pojas_od="vuna", rubac=0xe6dfcc, cipele=0x4a3422), 4)
    if b:
        basket(grip(b, "L"), .38)
    person("djecak", P(-4.6, 1.75), P(0, .2), dict(age=.20, koza="koza5", kosa=0x8a6a42, duzina=.09, height=.45, muscle=.45, brow="eyebrow001"),
           ([("neck01", (-.10, .02, 1)), *HANGL, *arm("R", (-.25, -.30, -.92), (-.05, -.65, -.70)), *step(.24)], [], [fist("L", 30), fist("R", 40)]),
           dict(kroj=peasant((LAN, 0, 0), rub=.24, haljina=True, prljavo=.7), pojas=0x5a4a34, pojas_od="lan", bos=1), 7)


def grad():
    """Dvorište tvrđave: gospodar sa sokolom, gospođa i pratilja, konj, straža i posluga kod bunara."""
    st = stand
    sluga = lambda gunj, **k: dict(kroj=peasant((LAN, 0xb7ab92, 0xa39a84), gunj=gunj, **k), cipele=0x4a3422)
    b, M = person("vlastelin", P(4.7, -.35), P(1.4, .9), dict(age=.66, koza="koza1", kosa=0x5a4636, duzina=.13, height=.56, muscle=.6, brada=.035),
                  ([("neck01", (.10, -.10, 1)), *arm("L", (.34, -.22, -.9), (.10, -.93, .22)), *arm("R", (-.36, -.05, -.92), (.05, -.60, -.60)), *st(.12, -.14)], [], [fist("L", 62), fist("R", 35)]),
                  dict(kroj=gown(0x4a2018, .30, .07, 0x2a2430, kapa=0x5c1f1a, obrub=0x9a6a3a, ogrtac=0x8e2a22, krzno=0x9a5a2c, postava=0x6b4a30), pojas=0x2a1a10, cipele=0x2b1e16, ogrtac_do=.2), 14)
    if b:
        blade(M, b, tilt=80)
        F, side = (M.to_3x3() @ Vector((0, -1, 0))).normalized(), (M.to_3x3() @ Vector((1, 0, 0))).normalized()
        falcon(grip(b, "L") + Vector((0, 0, .045)), F * .55 + side * .85)
    person("vlastelinka", P(5.75, -1.65), P(2.6, .1), dict(gender=0., age=.48, koza="koza5", kosa=0x6a4326, height=.52, cupsize=.5, brow="eyebrow001"),
           ([("neck01", (-.10, -.10, 1)), *arm("L", (.28, -.26, -.9), (-.60, -.72, .02)), *arm("R", (-.28, -.26, -.9), (.58, -.74, 0)), *st(.05, -.06)], [], [fist("L", 40), fist("R", 40)]),
           dict(kroj=gown(0x2c4438, .02, .10, obrub=0x8a6a34, ogrtac=0x26354a, postava=0x6b4a30), pojas=0xa8894a, rubac=0xf1ecdf, cipele=0x2b1e16, ogrtac_do=.10, ogrtac_oko=1.9), 16)
    b, _ = person("pratilja", P(7.2, -1.15), P(4.0, -.2), dict(gender=0., age=.36, koza="koza5", kosa=0x4a3020, height=.46, cupsize=.45, brow="eyebrow001"),
                  ([("neck01", (.06, -.14, 1)), *arm("L", (.36, -.10, -.92), (.02, -.50, -.86)), *arm("R", (-.28, -.24, -.9), (.50, -.80, .05)), *st(.05, -.05)], [], [fist("L"), fist("R", 40)]),
                  dict(kroj=gown(0x7a6a4c, .03, .08, obrub=0x5a4a34), pojas=0x3a2617, rubac=0xe6dfcc, cipele=0x33241a), 33)
    if b:
        basket(grip(b, "L"))
    # Osedlan konj i konjušar uz bedem
    b, M = person("konjusar", P(6.3, 1.35), P(3.6, -.1), dict(age=.42, koza="koza3", kosa=0x6a4a2c, duzina=.10, height=.5, muscle=.62, brada=.008),
                  ([("neck01", (.06, -.12, 1)), *arm("L", (.34, .02, -.93), (.05, -.45, -.88)), *arm("R", (-.42, -.35, -.80), (.05, -.80, .30)), *st(.12, -.10)], [], [fist("L", 30), fist("R", 65)]),
                  dict(kroj=gown(0x5a4030, .42, .06, 0x6a2a24, kapa=0x3a3028), pojas=0x2a1a10, cipele=0x2b1e16), 15)
    if not selo.WHO or "konj" in selo.WHO:
        d = AHEAD * -.62 - RIGHT * .78
        horse_at(P(8.4, 2.0), math.atan2(d.y, d.x), dict(dlaka=0x4a2917, tamno=0x120d0a, svijetlo=0x755338, griva=0x120d0a, noge=.55, lisa=1), dict(boja=0x7a2a1e, rub=0xc9a55a, sedlo=1), 1, None, grip(b, "R") if b else g(*P(6.9, 1.2), 1.2))
        hay(P(8.6, 2.75), (.8, .4))
    # Straža: pred kulom, na bedemu i kod stepenica
    guard = lambda nm, at, face, i: person(nm, at, face, dict(age=.5 + .1 * (i % 2), koza=("koza3", "koza1")[i % 2], kosa=0x4a3524, duzina=.08, height=.52, muscle=.7, brada=.02 * (i % 2) + .012),
                                           ([("neck01", (0, -.10, 1)), *HANGL, *arm("R", (-.42, -.42, -.78), (-.15, -.75, .55)), *st(.12, -.12)], [], [fist("L", 30), fist("R")]),
                                           dict(kroj=gown((0xb3a688, 0x8a7a5c)[i % 2], .46, .05, 0x5a4a3a, "lan", kapa=0x55524e), pojas=0x3a2617, cipele=0x33241a), 17 + i)
    for i, (at, face) in enumerate(((P(9.7, -3.5), P(4, -1)), (P(-6.3, .75), P(-1, -.5)))):
        b, M = guard(f"strazar{i + 1}", at, face, i)
        if b:
            spear(grip(b, "R"), 2.35, (.02, .03 * (1 - 2 * i)))
    b, M = lift(P(9.13, 4.32), -6.85, lambda: guard("strazar3", P(9.13, 4.32), P(3, -2), 2))
    # Bunar iza posjetioca: djevojka s kantom, dječak i guske
    b, _ = person("sluskinja", P(-4.6, -3.0), P(-1.5, -1.2), dict(gender=0., age=.42, koza="koza4", kosa=0x5a3d26, height=.45, cupsize=.45, brow="eyebrow001"),
                  ([("spine03", (.05, -.10, 1)), ("neck01", (.05, -.10, 1)), *arm("L", (.36, .02, -.92), (.05, -.30, -.94)), *arm("R", (-.30, -.10, -.95), (-.10, -.25, -.95)), *step(.18)], [], [fist("L"), fist("R")]),
                  dict(**sluga(0x6a4a3a, rub=.07, haljina=True, pregaca=0xb0a486), pojas=0x5c2420, pojas_od="vuna", rubac=0xe6dfcc), 4)
    if b:
        bucket(grip(b, "L"))
    person("djecak", P(-3.3, .55), P(-2.6, -1.4), dict(age=.20, koza="koza5", kosa=0x8a6a42, duzina=.09, height=.45, muscle=.45, brow="eyebrow001"),
           ([("neck01", (.05, -.20, 1)), *HANGL, *arm("R", (-.35, -.50, -.72), (-.05, -.85, -.30)), *step(.24)], [], [fist("L", 30), fist("R", 40)]),
           dict(kroj=peasant((LAN, 0, 0), rub=.24, haljina=True, prljavo=.7), pojas=0x5a4a34, pojas_od="lan", bos=1), 7)
    if not selo.WHO or "guske" in selo.WHO:
        for i, (d, s, t) in enumerate(((-2.5, -1.7, 2.4), (-3.1, -2.3, 3.1), (-2.2, -2.7, 1.7))):
            selo.goose(P(d, s), t, i + 1)
    # Sluga nosi vreću od kuće
    b, M = person("sluga", P(7.3, -4.0), P(4.2, -3.6), dict(age=.56, koza="koza2", kosa=0x4a3524, duzina=.09, height=.45, muscle=.66, brada=.02),
                  ([("spine03", (0, -.12, 1)), ("neck01", (.05, -.10, 1)), *HANGL, *arm("R", (-.42, -.35, -.80), (.10, -.80, .20)), *step(.26)], [], [fist("L", 30), fist("R", 50)]),
                  dict(**sluga(SUKNO, kapa=0x5a4a3a), pojas=0x5c2420, pojas_od="vuna", zavrnuto=.03), 3)
    if b:
        w = grip(b, "R")
        blob(w + Vector((0, 0, .16)), (.17, .30, .15), "lan", srgb(0xb6a580), 5, .2, 26, 18, Matrix.Rotation(LOOK, 3, "Z"))
    if selo.WHO and "oprema" not in selo.WHO:
        return
    turn = math.radians(165.3)
    rack(P(3.4, 2.62), turn)
    logs(P(4.2, -4.9), 1.7)
    for d, s, a, k in ((6.4, -5.0, .4, .92), (7.2, -4.9, 2., .9)):
        prop("wine_barrel_01", g(*P(d, s)), a, k)
    for d, s, a, c in ((5.35, -4.85, .3, 0xb6a580), (5.55, -4.35, 1.4, 0xa8956e), (5.45, -4.65, 2.2, 0xc0b08c)):
        blob(g(*P(d, s), .22 if c != 0xc0b08c else .55), (.30, .23, .27), "lan", srgb(c), int(a * 10), .22, 26, 18, Matrix.Rotation(a, 3, "Z"))
    prop("wooden_bucket_01", g(*P(7.6, 2.55)), .5, .36)


def crkva():
    st = stand
    lan = lambda rub, i, **k: dict(kroj=peasant((LAN, 0xb7ab92, 0xa39a84), rub=rub, prljavo=.4, **k), cipele=0x4a3422)
    # Fratar razgovara sa starcem i mladom majkom
    person("fratar", P(5.2, -.55), P(4.4, 1.3), dict(age=.68, koza="koza2", kosa=0x5f564c, duzina=.045, tonzura=1, height=.48, weight=.6),
           ([("neck01", (-.05, -.18, 1)), *arm("L", (.34, -.30, -.88), (-.10, -.92, .28)), *arm("R", (-.3, -.35, -.9), (.55, -.75, .02)), *st(.08, -.08)], [], [("L", (16, 20, 26, 32)), fist("R", 40)]),
           dict(kroj=gown(0x6f675c, .03, .08), pojas=0xd8cdb0, pojas_od="lan", kapuljaca=1, cipele=0x4a3422), 13)
    b, _ = person("starac", P(4.5, 1.05), P(5.2, -.7), dict(age=.95, koza="koza2", kosa=0xa39c90, duzina=.13, height=.40, weight=.45, muscle=.4, brada=.07),
                  ([("spine03", (0, -.20, 1)), ("neck01", (0, -.16, 1)), *arm("L", (.22, -.42, -.86), (-.15, -.85, -.15)), *arm("R", (-.30, -.20, -.92), (.10, -.70, -.30)), *st(.08, -.08)], [], [fist("L"), fist("R", 40)]),
                  dict(**lan(.03, 0, gunj=0x4a4038), pojas=0x3a2617, ogrtac=0x8f836e, ogrtac_do=.55, ogrtac_oko=1.8), 41)
    if b:
        e = grip(b, "L")
        tube([Vector((e.x, e.y, g(e.x, e.y).z)), e + Vector((0, 0, .02)), e + Vector((.01, 0, .24))], [.012, .014, .017], "kora", (.8, .7, .58), 9)
    b, _ = person("majka", P(5.8, 1.55), P(5.1, -.3), dict(gender=0., age=.42, koza="koza5", kosa=0x5a3d26, height=.45, cupsize=.55, brow="eyebrow001"),
                  ([("neck01", (.10, -.22, 1)), *arm("L", (.26, -.42, -.86), (-.70, -.62, .16)), *arm("R", (-.26, -.40, -.86), (.66, -.70, .02)), *st(.05, -.06)], [], [fist("L", 30), fist("R", 30)]),
                  dict(kroj=peasant((LAN, 0, 0), rub=.06, haljina=True, gunj=0x6a4a3a, pregaca=0xb0a486), pojas=0x5c2420, pojas_od="vuna", rubac=0xefe9da, cipele=0x4a3422), 42)
    if b:  # povijeno dijete
        c = grip(b, "L").lerp(grip(b, "R"), .5) + Vector((0, 0, .09))
        d = (grip(b, "L") - grip(b, "R")).normalized()
        tube([c - d * .27, c - d * .18, c, c + d * .12, c + d * .20], [.035, .068, .088, .078, .058], "lan", srgb(0xd9cfb8), 20)
        for k in (-.16, -.08, 0, .08):
            q = [c + d * k + Vector((math.cos(t) * d.y * .086 , -math.cos(t) * d.x * .086, math.sin(t) * .086)) for t in np.linspace(0, 2 * math.pi, 19)]
            tube(q, .007, "vuna", srgb(0x7a2a24), 6)
        blob(c + d * .24 + Vector((0, 0, .02)), (.062, .060, .062), "lan", srgb(0xe6dfcc), 7, .06)
    person("djevojcica", P(5.15, 2.15), P(4.4, -.6), dict(gender=0., age=.18, koza="koza5", kosa=0x7a5434, duzina=.16, height=.42, brow="eyebrow001"),
           ([("neck01", (.05, .06, 1)), *arm("L", (.24, -.30, -.92), (-.35, -.80, -.1)), *arm("R", (-.24, -.30, -.92), (.35, -.80, -.1)), *st(.05, -.06)], [], [fist("L", 40), fist("R", 40)]),
           dict(kroj=peasant((LAN, 0, 0), rub=.18, haljina=True, prljavo=.5), pojas=0x5a4a34, pojas_od="lan", bos=1), 43)
    # Klesar dovršava stećak: čekić, dlijeto, okresine i alat
    block = Vector((90.25, 183.87, 0))
    d = Vector((EYE.x - block.x, EYE.y - block.y, 0)).normalized()
    side = Vector((-d.y, d.x, 0))
    at = block + d * .35 + side * 1.25
    b, M = person("klesar", (at.x, at.y), (block.x, block.y), dict(age=.56, koza="koza1", kosa=0x4a3a2c, duzina=.07, height=.5, muscle=.78, weight=.55, brada=.04),
                  ([("spine03", (0, -.42, 1)), ("neck01", (0, -.45, 1)), *arm("L", (.26, -.55, -.78), (-.12, -.80, -.55)), *arm("R", (-.52, -.45, -.45), (.05, -.62, .75)), *st(.18, -.16)], [], [fist("L"), fist("R")]),
                  dict(kroj=peasant((0xb3a688, 0x8a7f6a, 0x8a806c), kozna=0x6a4a30, kapa=0x4a3a2c, prljavo=.7), pojas=0x3a2617, cipele=0x33241a, zavrnuto=.20), 44)
    if b:
        h, f = grip(b, "R"), (M.to_3x3() @ Vector((0, -1, 0))).normalized()
        up = (Vector((0, 0, 1)) + f * .35).normalized()
        tube([h - up * .10, h + up * .20], [.013, .012], "drvo", srgb(0x9a7c58), 8)
        tube([h + up * .20 - f * .07, h + up * .20 - f * .069, h + up * .20 + f * .069, h + up * .20 + f * .07], [.01, .034, .034, .01], "gvozdje", (.16, .15, .14), 10)
        e = grip(b, "L")
        tube([e + Vector((0, 0, .08)), e, e + f * .06 - Vector((0, 0, .13))], [.010, .010, .006], "gvozdje", (.22, .21, .2), 8)
    for i in range(46):
        a_, q_ = r.uniform(0, 2 * math.pi), r.uniform(.75, 1.7)
        p = g(block.x + math.cos(a_) * q_, block.y + math.sin(a_) * q_)
        stone(p + Vector((0, 0, .015)), r.uniform(.10, .30))
    # Dvoje dolazi stazom iz podgrađa; pratilac nosi svijeće i hljeb
    b, _ = person("gradjanin", P(9.6, 6.6), P(5.5, 2.2), dict(age=.6, koza="koza1", kosa=0x33241a, duzina=.12, height=.5, weight=.62, brada=.022),
                  ([("neck01", (0, -.08, 1)), *HANGL, *arm("R", (-.28, -.10, -.95), (-.05, -.45, -.88)), *step(.26)], [], [fist("L", 30), fist("R", 35)]),
                  dict(kroj=gown(0x2f3e57, .36, .07, 0x4a2a24, kapa=0x3a2620, obrub=0x5a4630), pojas=0x2e1c10, cipele=0x2b1e16), 10)
    b, _ = person("gradjanka", P(9.4, 7.7), P(5.5, 3.3), dict(gender=0., age=.5, koza="koza4", kosa=0x6a4326, height=.5, cupsize=.5, brow="eyebrow001"),
                  ([("neck01", (.06, -.10, 1)), *arm("L", (.36, .02, -.92), (.05, -.45, -.88)), *arm("R", (-.28, -.12, -.94), (-.02, -.40, -.92)), *step(.18)], [], [fist("L"), fist("R", 35)]),
                  dict(kroj=gown(0x7d2f28, .03, .09, obrub=0x4a1c18), pojas=0x2e1c10, rubac=0xefe9da, cipele=0x2b1e16), 11)
    if b:
        basket(grip(b, "L"), .32)
    # Čobanin sa štapom gleda dolinu iza posjetioca
    b, _ = person("cobanin", P(-6.5, 3.2), P(-14, 9), dict(age=.7, koza="koza2", kosa=0x6b5f50, duzina=.13, height=.52, brada=.05),
                  ([("neck01", (.06, -.12, 1)), *arm("L", (.38, -.62, -.70), (-.05, -.80, .45)), *arm("R", (-.24, -.10, -1), (.30, -.70, -.45)), *st(.12, -.12)], [], [fist("L"), fist("R", 40)]),
                  dict(kroj=peasant((0xc2b697, 0xada183, 0x8f8570), gunj=0x4a3a2c, kapa=0x4a3c30, vrh=.11), pojas=0x3a2617, cipele=0x4a3422, ogrtac=0x8f836e, ogrtac_do=.45, ogrtac_oko=1.95, obod=.06), 12)
    if b:
        spear(grip(b, "L"), 1.85, (.04, .02), False)
    if not selo.WHO or "ovce" in selo.WHO:
        for i, (a_, q_, t) in enumerate(((-9.5, 5.5, 1.), (-10.8, 3.6, 2.3), (-12.2, 6.4, .2), (-11.6, 8.4, 4.1), (-14.0, 4.9, 3.0), (-8.6, 7.6, 5.2))):
            selo.sheep(P(a_, q_), t, i + 1)


if __name__ == "__main__":
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    t0 = time.time()
    {"tabor": tabor, "kapija": kapija, "crkva": crkva, "grad": grad}[SPOT]()
    selo.join()
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
    print("\nVATRA", [round(x, 2) for x in g(*P(*FIRE))] if SPOT == "tabor" else "", "GOTOVO", round(time.time() - t0, 1))
