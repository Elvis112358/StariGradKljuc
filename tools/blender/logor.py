"""Logor 1530. za računar: pet ljudi, tri konja, šatori, vatra i oprema na istim mjestima kao u tools/build_1530_model.py.

  blender -b -P tools/blender/logor.py -- <ph/model> <mpfb/sys> <slike> <konj.blend> <izlaz.glb> [izlaz.blend]

Traži proširenje MPFB (tijela i koža, CC0). Predmeti (bačva, sanduk, vedro, kotao, mač) su s Poly Havena, CC0.
Lica, odjeća, boje i raspored su zamišljeni po uzorima iz 1530-ih; na drvorezu se vide samo dva čovjeka i šatori."""
import math, random, sys, time
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent)]
PH, MH, IMG, KONJ, OUT = sys.argv[sys.argv.index("--") + 1:][:5]
import ljudi  # noqa: E402
import konji  # noqa: E402
from ljudi import mesh, srgb, boxuv, coords  # noqa: E402
from build_1530_model import ground  # noqa: E402
ljudi.ASSETS = MH
r = random.Random(1530); ALL = []
g = lambda x, y, up=0.: Vector((x, y, ground(x, y) + up))


def place(obs, at, rot, floor=True, mirror=False):
    low = min(coords(o)[:, 2].min() for o in obs) if floor else 0
    M = Matrix.Translation(Vector(at) - Vector((0, 0, 0))) @ Matrix.Rotation(rot, 4, "Z") @ (Matrix.Scale(-1, 4, (0, 1, 0)) if mirror else Matrix()) @ Matrix.Translation((0, 0, -low))
    for o in obs:
        o.data.transform(M)
        if mirror: o.data.flip_normals()
        ALL.append(o)
    return M


def tube(pts, rad, mat, tint, n=8):
    V, F = [], []; rad = rad if isinstance(rad, (list, tuple)) else [rad] * len(pts); pts = [Vector(p) for p in pts]; a = None
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); a = (a - d * a.dot(d)).normalized() if a else d.orthogonal().normalized(); b = d.cross(a)
        V += [p + (a * math.cos(2 * math.pi * k / n) + b * math.sin(2 * math.pi * k / n)) * rad[i] for k in range(n)]
    F = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(pts) - 1) for k in range(n)] + [tuple(range(n))[::-1], tuple((len(pts) - 1) * n + k for k in range(n))]
    o = mesh("cijev", V, F, mat, tint); boxuv(o, .5 if mat != "lan" else .22); return o


def prop(name, at, rot, size=None, tilt=None, keep=lambda o: True):
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f"{PH}/{name}/{name}.gltf"); new = [o for o in bpy.data.objects if o not in before]; obs = [o for o in new if o.type == "MESH" and keep(o)]
    bpy.context.view_layer.update(); out = []
    for o in obs:
        c = o.copy(); c.data = o.data.copy(); c.data.transform(o.matrix_world); c.matrix_world = Matrix(); c.parent = None; bpy.context.scene.collection.objects.link(c); out.append(c)
    for o in new: bpy.data.objects.remove(o)
    q = np.concatenate([coords(o) for o in out]); dim = q.max(0) - q.min(0); c = (q.max(0) + q.min(0)) / 2; k = size / dim.max() if size else 1
    T = (tilt or Matrix()) @ Matrix.Scale(k, 4) @ Matrix.Translation((-c[0], -c[1], -c[2] if tilt else -q[:, 2].min()))
    for o in out:
        o.data.transform(T); ljudi.slim(o, int({"treasure_chest": 26000, "wine_barrel_01": 7000}.get(name, 9000) / len(out)))
        for a in list(o.data.color_attributes): o.data.color_attributes.remove(a)
        a = o.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.ones(len(o.data.vertices) * 4, "f4"))
        for m in o.data.materials: m.name = "predmet_" + name
    if at is not None: place(out, at, rot, tilt is None)
    return out


def tent(c, R, h, peak, colours, door=None, seed=1):
    """Okrugli šator: platno ulegnuto između konopaca, nabrana stijena, reckast obrub, konopci i kolčići. Mjere su iz modela."""
    z0 = ground(*c); N, seg = 280, 14; A = [srgb(x) for x in colours]; ln = 2 * math.pi / seg
    tint = lambda t, k=0: A[(int(t / (2 * math.pi) * seg) + k) % 2]; wob = lambda *p: noise.noise(Vector(p) + Vector((seed * 7, 0, 0)))
    gap = lambda t: door is None or abs((t - door + math.pi) % (2 * math.pi) - math.pi) > .34
    ring = lambda t, k, up: Vector((c[0] + math.cos(t) * k, c[1] + math.sin(t) * k, z0 + up))
    # krov
    V, C, U, M = [], [], [], 26
    for j in range(M + 1):
        s = j / M; k = R * 1.06 * (1 - s) ** 1.0; up = h + (peak - h) * (s ** 1.22 * .78 + s * .22)
        for i in range(N):
            t = 2 * math.pi * i / N; a = abs(math.sin(t * seg / 2)); sag = a ** 1.4 * .085 * R * math.sin(math.pi * min(1, .12 + s * .9)) * (1 - s * .5); wr = .010 * wob(t * 9, s * 5, 1) + .006 * math.cos(t * seg * 3) * (1 - s) ** 3
            V.append(ring(t, max(.045, k - sag * .55), up - sag * .75 + wr)); d = 1 - .10 * max(0, wob(t * 3, s * 3, 4)) - .20 * max(0, .06 - s) * 6; m = tint(t); C.append([x * d for x in m]); U.append((t * R / .8, s * R * 1.5 / .8))
    F = [(j * N + i, j * N + (i + 1) % N, (j + 1) * N + (i + 1) % N, (j + 1) * N + i) for j in range(M) for i in range(N)]; ALL.append(mesh("krov", V, F, "platno", uv=U, tints=C))
    # stijena s naborima
    V, C, U, M = [], [], [], 16
    for j in range(M + 1):
        s = j / M
        for i in range(N + 1):
            t = 2 * math.pi * i / N; f = (.020 + .055 * s) * (math.sin(t * 28 + .6 * wob(t * 2, 0, 0)) + .45 * math.sin(t * 61 + 2 * wob(t * 3, s, 2))) + .03 * wob(t * 4, s * 2, 5); k = R * (.98 + .055 * s) + f; p = ring(t, k, 0); p.z = z0 + h * (1 - s) + (ground(p.x, p.y) - z0 + .02) * s
            dirt = max(0, min(1, (s - .78 + .16 * wob(t * 7, 0, 9)) / .22)); d = 1 - .06 * wob(t * 5, s * 3, 3); C.append([x * d * (1 - dirt * .55) + y * dirt * .5 for x, y in zip(tint(t), (.12, .085, .05))]); V.append(p); U.append((t * R / .8, s * h / .8))
    F = [(j * (N + 1) + i, j * (N + 1) + i + 1, (j + 1) * (N + 1) + i + 1, (j + 1) * (N + 1) + i) for j in range(M) for i in range(N) if gap(2 * math.pi * (i + .5) / N)]; ALL.append(mesh("stijena", V, F, "platno", uv=U, tints=C))
    # obrub: po jedan luk na polje, s vunenom trakom
    V, C, U, M = [], [], [], 5
    for j in range(M + 1):
        s = j / M
        for i in range(N):
            t = 2 * math.pi * i / N; low = .13 + .26 * abs(math.sin(t * seg / 2)); V.append(ring(t, R * 1.066 + .012 * math.sin(t * 42) * s + .02 * s * wob(t * 6, s, 2), h + .015 - low * s)); C.append(srgb(0x6d2620) if .55 < s < .85 and colours[1] == 0xc9b183 else [x * .96 for x in tint(t, 1)]); U.append((t * R / .8, s * .4 / .8))
    ALL.append(mesh("obrub", V, [(j * N + i, j * N + (i + 1) % N, (j + 1) * N + (i + 1) % N, (j + 1) * N + i) for j in range(M) for i in range(N)], "platno", uv=U, tints=C))
    for i in range(seg):
        t = i * ln; a = ring(t, R * 1.05, h - .02); e = ring(t, R + 1.7, 0); e = g(e.x, e.y, .10); pts = [a.lerp(e, k / 8) - Vector((0, 0, .10 * math.sin(math.pi * k / 8))) for k in range(9)]
        if not gap(t): continue
        ALL.append(tube(pts, .008, "lan", srgb(0x9c8a66), 6)); d = (e - a).normalized(); d.z = 0; ALL.append(tube([e + d * .06 + Vector((0, 0, .10)), e - d * .02 - Vector((0, 0, .18))], [.020, .014], "drvo", srgb(0x8a7660), 7))
    if door is not None: # krila ulaza, zavrnuta i svezana
        for s in (-1, 1):
            V, U, na, nb = [], [], 30, 18; t = door + s * .345
            for i in range(na):
                u = i / (na - 1)
                for j in range(nb):
                    b = 2 * math.pi * j / nb; tie = math.exp(-((u - .55) / .12) ** 2); rad = (.13 - .065 * tie + .05 * u * u) * (1 + .22 * math.sin(b * 4 + u * 3)); a = ring(t, R * (1.0 + .05 * u), 0); a.z = z0 + h * (1 - u) + (ground(a.x, a.y) - z0) * u + .01; tan = Vector((-math.sin(t), math.cos(t), 0)); rr = Vector((math.cos(t), math.sin(t), 0)); V.append(a + tan * math.cos(b) * rad * 1.1 + rr * (math.sin(b) * rad * .75 + .03)); U.append((j / nb * .8, u * h / .8))
            ALL.append(mesh("krilo", V, [(i * nb + j, i * nb + (j + 1) % nb, (i + 1) * nb + (j + 1) % nb, (i + 1) * nb + j) for i in range(na - 1) for j in range(nb)], "platno", srgb(colours[0]), uv=U))
            a = ring(t, R * 1.03, h * .45); a.z += .0; ALL.append(tube([a + Vector((math.cos(b) * .085, math.sin(b) * .085, 0)) for b in np.linspace(0, 6.4, 18)], .010, "lan", srgb(0x6d2620), 6))
    ALL.append(tube([Vector((*c, z0)), Vector((*c, z0 + peak + .95))], [.055, .035], "drvo", srgb(0xa08a70), 12)); top = Vector((*c, z0 + peak + .97)); ALL.append(tube([top - Vector((0, 0, .06)), top - Vector((0, 0, .03)), top + Vector((0, 0, .02)), top + Vector((0, 0, .07)), top + Vector((0, 0, .10))], [.03, .055, .065, .045, .005], "mesing", srgb(0xc9973a), 14))
    # plamenac
    V, U, F, na, nb = [], [], [], 26, 8; d = Vector((.88, -.42, 0)); w = Vector((.42, .88, 0))
    for i in range(na):
        u = i / (na - 1)
        for j in range(nb): v = j / (nb - 1) - .5; cut = 1 - .16 * (1 - abs(v) * 2) * (u > .5) * (u - .5) * 2; V.append(Vector((*c, z0 + peak + .68)) + d * (1.35 * u * cut + .04) + w * (.10 * u ** .6 * math.sin(u * 8.5 + v * 1.6 + seed)) + Vector((0, 0, v * .42 * (1 - .55 * u) - .16 * u * u))); U.append((u * 3, v))
    ALL.append(mesh("plamenac", V, [(i * nb + j, i * nb + j + 1, (i + 1) * nb + j + 1, (i + 1) * nb + j) for i in range(na - 1) for j in range(nb - 1)], "platno", srgb(0x8c2a20), uv=U))
    ALL.append(tube([g(*c) + Vector((math.cos(a) * .5, math.sin(a) * .5, .02)) for a in (0, 1)], .001, "lan", (1, 1, 1), 3))


def plank(a, b, w, t, tint, up=Vector((0, 0, 1))):
    """Daska od a do b, zaobljenih ivica i neravna."""
    a, b = Vector(a), Vector(b); d = (b - a).normalized(); s = d.cross(up).normalized(); u = s.cross(d); n = max(2, int((b - a).length / .25)); V, U = [], []; prof = [(-.5, -.35), (-.42, -.5), (.42, -.5), (.5, -.35), (.5, .35), (.42, .5), (-.42, .5), (-.5, .35)]; k0 = r.random() * 9
    for i in range(n + 1):
        p = a.lerp(b, i / n)
        for j, (x, y) in enumerate(prof): e = .05 * noise.noise(Vector((i * .7, j, k0))); V.append(p + s * (x + e) * w + u * (y + e) * t); U.append(((x * w + y * t + k0) / 1.0, i / n * (b - a).length / 1.0 + k0))
    F = [(i * 8 + j, i * 8 + (j + 1) % 8, (i + 1) * 8 + (j + 1) % 8, (i + 1) * 8 + j) for i in range(n) for j in range(8)] + [tuple(range(8))[::-1], tuple(n * 8 + j for j in range(8))]; k = r.uniform(.75, 1.1)
    o = mesh("daska", V, F, "drvo", tuple(x * k for x in srgb(tint)), uv=U, smooth=False); ALL.append(o); return o


def cart(c, rot):
    """Dvokolica s paocima, ljestvastim stranicama i teretom pod platnom."""
    z = ground(*c) + .62; R = Matrix.Rotation(rot, 3, "Z"); at = lambda x, y, up: Vector((*c, z)) + R @ Vector((x, y, up)); W = 0xa8967c
    for y in np.linspace(-.52, .52, 7): plank(at(-1.15, y, .12), at(1.15, y, .12), .16, .035, W, Vector((0, 0, 1)))
    for y in (-.45, .45): plank(at(-1.25, y, .05), at(2.9, y * .75, -.12), .08, .09, W)
    for x in (-.9, 0, .9): plank(at(x, -.62, .08), at(x, .62, .08), .08, .06, W)
    for s in (-1, 1):
        for x in np.linspace(-1.05, 1.05, 8): plank(at(x, s * .58, .1), at(x * 1.04, s * .72, .62), .045, .035, W, R @ Vector((1, 0, 0)))
        for up, y in ((.60, .72), (.36, .65)): plank(at(-1.2, s * y, up), at(1.2, s * y, up), .05, .055, W)
    ALL.append(tube([at(0, -.86, 0), at(0, .86, 0)], .045, "drvo", srgb(0x8d7a62), 12))
    for s in (-1, 1):
        o = at(0, s * .80, 0); X, Y = R @ Vector((1, 0, 0)), Vector((0, 0, 1)); n = 48; V, U = [], []
        for i in range(n):
            a = 2 * math.pi * i / n; d = X * math.cos(a) + Y * math.sin(a)
            for k, w in ((.53, -.035), (.53, .035), (.605, .038), (.605, -.038)): V.append(o + d * k + R @ Vector((0, w, 0))); U.append((k + w, a * .6))
        ALL.append(mesh("naplatak", V, [(i * 4 + j, i * 4 + (j + 1) % 4, ((i + 1) % n) * 4 + (j + 1) % 4, ((i + 1) % n) * 4 + j) for i in range(n) for j in range(4)], "drvo", srgb(0x96836a), uv=U, smooth=False))
        ALL.append(tube([o + (X * math.cos(a) + Y * math.sin(a)) * .610 for a in np.linspace(0, 2 * math.pi, 49)], .012, "gvozdje", (.10, .09, .085), 6)); ALL.append(tube([o + R @ Vector((0, w, 0)) for w in (-.13, -.10, 0, .10, .13)], [.06, .085, .10, .085, .06], "drvo", srgb(0x7c6a54), 16))
        for i in range(10): a = 2 * math.pi * (i + .5) / 10; d = X * math.cos(a) + Y * math.sin(a); ALL.append(tube([o + d * .08, o + d * .30, o + d * .55], [.028, .021, .025], "drvo", srgb(0x96836a), 8))
    na, nb, V, U = 46, 34, [], []
    for i in range(na):
        for j in range(nb):
            x, y = -1.12 + 2.24 * i / (na - 1), -.62 + 1.24 * j / (nb - 1); e = min(1, min(i, na - 1 - i) / 5) * min(1, min(j, nb - 1 - j) / 5); V.append(at(x, y, .16 + e ** .5 * (.30 + .22 * noise.noise(Vector((x * 1.9, y * 2.3, 3))) + .12 * abs(noise.noise(Vector((x * 4.5, y * 4, 1))))) + .012 * noise.noise(Vector((x * 14, y * 14, 5))))); U.append((x / .8, y / .8))
    ALL.append(mesh("cerada", V, [(i * nb + j, i * nb + j + 1, (i + 1) * nb + j + 1, (i + 1) * nb + j) for i in range(na - 1) for j in range(nb - 1)], "platno", srgb(0xa3946f), uv=U))
    for x in (-.6, 0, .6): ALL.append(tube([Vector((*c, z)) + R @ Vector((x, y, .20 + .36 * (1 - (abs(y) / .66) ** 4))) for y in np.linspace(-.66, .66, 16)], .010, "lan", srgb(0x8a7750), 6))
    plank(at(2.7, 0, -.15), Vector((*(at(2.75, 0, 0)[:2]), ground(*at(2.75, 0, 0)[:2]))), .07, .07, W, R @ Vector((1, 0, 0)))


def arm(s, up, lo, hand=None): return [(f"upperarm01.{s}+upperarm02.{s}", up), (f"lowerarm01.{s}+lowerarm02.{s}", lo), (f"wrist.{s}", hand or lo)]
def leg(s, up, lo): return [(f"upperleg01.{s}+upperleg02.{s}", up), (f"lowerleg01.{s}+lowerleg02.{s}", lo)]


def person(name, at, heading, look, pose, wear, seed, sink=0.):
    obs, bones = ljudi.man(name, look, pose, wear, seed); M = place(obs, Vector(at) - Vector((0, 0, sink)), heading + math.pi / 2); return {k: M @ v for k, v in bones.items()}, M


def spear(p, length, tilt):
    base = Vector((p.x, p.y, ground(p.x, p.y))); d = (Vector((tilt[0], tilt[1], 1))).normalized(); base = p - d * ((p.z - base.z) / d.z); top = base + d * length
    ALL.append(tube([base + d * length * k / 6 for k in range(7)], [.016, .017, .018, .018, .017, .016, .014], "drvo", srgb(0x9a7c58), 10)); s = d.orthogonal().normalized(); V = []; prof = [(0, .012, .012), (.12, .016, .014), (.16, .010, .010), (.20, .034, .007), (.27, .040, .008), (.42, .018, .006), (.52, .001, .001)]; b = d.cross(s)
    for h, w, t in prof: V += [top + d * (h - .06) + s * w, top + d * (h - .06) + b * t, top + d * (h - .06) - s * w, top + d * (h - .06) - b * t]
    ALL.append(mesh("vrh", V, [(j * 4 + i, j * 4 + (i + 1) % 4, j * 4 + 4 + (i + 1) % 4, j * 4 + 4 + i) for j in range(len(prof) - 1) for i in range(4)], "gvozdje", (.42, .41, .40), smooth=False))


def sword(M, bones, tilt=62):
    """Mač o lijevom boku; balčak naprijed, vrh nazad prema dolje."""
    hip = bones["upperleg01.L"]; X = (M.to_3x3() @ Vector((1, 0, 0))).normalized(); Fw = (M.to_3x3() @ Vector((0, -1, 0))).normalized(); a = math.radians(tilt); d = (Fw * math.cos(a) * -1 + Vector((0, 0, -math.sin(a)))).normalized()
    p = hip + X * .155 + Fw * .10 + Vector((0, 0, .10)); w = Fw.cross(d).normalized(); w = d.cross(X).normalized(); n = X; lea = srgb(0x241812); iron = (.36, .35, .33)
    V = []; prof = [(0, .027, .012), (.02, .026, .012), (.40, .022, .010), (.72, .016, .008), (.80, .007, .005), (.82, .001, .001)]
    for h, q, t in prof: V += [p + d * h + (w * math.cos(k * math.pi / 6) * q + n * math.sin(k * math.pi / 6) * t) for k in range(12)]
    ALL.append(mesh("korice", V, [(j * 12 + i, j * 12 + (i + 1) % 12, j * 12 + 12 + (i + 1) % 12, j * 12 + 12 + i) for j in range(len(prof) - 1) for i in range(12)], "kozac", lea)); boxuv(ALL[-1], .3)
    ALL.append(tube([p - d * .005, p - d * .10], [.013, .015], "kozac", srgb(0x4a2a18), 10)); ALL.append(tube([p - d * .10, p - d * .115, p - d * .135, p - d * .15], [.010, .024, .026, .006], "gvozdje", iron, 14)); ALL.append(tube([p - w * .11 - d * .012, p - w * .06, p, p + w * .06, p + w * .11 + d * .012], [.010, .007, .009, .007, .010], "gvozdje", iron, 10))


def people():
    fort = math.atan2(-59 - 299., 131 - 471.8)
    st = lambda a=.10, b=-.16: [*leg("L", (a, -.05, -1), (.04, .06, -1)), *leg("R", (b, .02, -1), (-.12, .08, -1))]
    b, M = person("pokazivac", g(471.8, 299.), fort - .05, dict(age=.62, koza="koza1", kosa=0x3a2716, brada=.045, height=.52), ([("neck01", (.03, -.25, 1)), *arm("L", (.30, -.93, .06), (.14, -.98, .14)), *arm("R", (-.62, .30, -.72), (.40, -.42, -.55)), *st()], [], [("L", (2, 62, 68, 72)), ("R", (18, 22, 26, 30))]), dict(prsluk=0x8a5a1c, hlace=0x6d1f1a, prorez=0xb98a3a, podstava=0xd8c9a4, carape=0xb7a684, kapa=0x1c1718, pero=0xe8e0d0), 3); sword(M, b)
    b, M = person("kopljanik", g(473.9, 296.2), math.radians(120), dict(age=.5, koza="koza3", kosa=0x6a4424, duzina=.09, brada=.018, dlake=1800, height=.62, muscle=.66), ([("neck01", (-.05, -.2, 1)), *arm("L", (.45, .25, -.88), (.10, -.55, -.80)), *arm("R", (-.55, -.45, -.70), (-.25, -.80, .52)), *st(.08, -.12)], [], [("L", (25, 30, 35, 40)), ("R", (70, 75, 78, 80))]), dict(prsluk=0x3d5230, hlace=0x3f2c1d, prorez=0x7a5a30, podstava=0xc9b78e, carape=0x6d2620, kapa=0x7a221c, pero=0xd9b04a, nagib=-12), 5); w = b["finger3-1.R"]; spear(w.lerp(b["finger3-3.R"], .3), 2.5, (.03, -.02)); sword(M, b, 70)
    fire = Vector((462.6, 296.8, 0)); to = lambda x, y, p=fire: math.atan2(p.y - y, p.x - x)
    b, M = person("kuhar", g(463.55, 297.75), to(463.55, 297.75), dict(age=.7, koza="koza2", kosa=0x6b6259, duzina=.07, brada=.055, boja_brade=0x7d756b, weight=.72, height=.42), ([("spine03", (.02, -.22, 1)), ("neck01", (0, -.55, 1)), *arm("R", (-.28, -.55, -.78), (.18, -.92, -.22)), *arm("L", (.60, .15, -.78), (-.35, -.62, -.60)), *st(.12, -.12)], [], [("R", (62, 68, 72, 75)), ("L", (30, 35, 38, 40))]), dict(prsluk=0x34496a, hlace=0x4a3422, carape=0x8d7f66, tkanina="vuna", sirina=.020, rukav=.45, trake=0, skut=-.05, porub=0x22304a), 7)
    w = b["finger3-1.R"].lerp(b["finger3-3.R"], .3); pot = Vector((fire.x, fire.y, ground(fire.x, fire.y) + .80)); ALL.append(tube([pot, pot.lerp(w, .5), w, w + (w - pot).normalized() * .14], [.010, .010, .012, .012], "drvo", srgb(0x8d7252), 8))
    b, M = person("sjedi", g(461.0, 296.05), to(461., 296.05), dict(age=.38, koza="koza3", kosa=0x2b1d13, duzina=.15, brada=0, height=.5, brow="eyebrow006"), ([("spine03", (0, -.30, 1)), ("neck01", (.10, -.35, 1)), *arm("L", (.30, -.62, -.72), (-.30, -.85, -.15)), *arm("R", (-.30, -.62, -.72), (.32, -.85, -.05)), *leg("L", (.24, -1, .02), (.04, -.12, -1)), *leg("R", (-.30, -1, -.02), (-.05, .10, -1))], [], [("L", (45, 50, 55, 55)), ("R", (45, 50, 55, 58))]), dict(prsluk=0x5b4630, hlace=0x3b4b63, carape=0xa59372, tkanina="vuna", sirina=.026, rukav=.5, trake=0, skut=-.03, kapa=0x3c3128, nagib=5), 11); seat = b["upperleg01.L"].lerp(b["upperleg01.R"], .5)
    d = Vector((math.cos(to(461., 296.05) + math.pi / 2), math.sin(to(461., 296.05) + math.pi / 2), 0)); top = seat.z - .085; rad = max(.12, (top - ground(seat.x, seat.y)) / 2 + .02); mid = Vector((seat.x, seat.y, top - rad)); ALL.append(tube([mid + d * k for k in (-.80, -.78, -.4, 0, .4, .74, .76)], [rad * .93, rad, rad * 1.02, rad, rad * .98, rad * .97, rad * .9], "kora", (.8, .74, .66), 20))
    b, M = person("konjusar", g(456.6, 294.9), 2.8, dict(age=.55, koza="koza1", kosa=0x7a4a22, duzina=.12, brada=.03, boja_brade=0x8a4f22, height=.56), ([("neck01", (-.10, -.2, 1)), *arm("R", (-.32, -.78, -.42), (.05, -.96, .22)), *arm("L", (.42, .10, -.90), (.05, -.50, -.86)), *st(.14, -.09)], [], [("R", (45, 50, 55, 60)), ("L", (20, 25, 28, 30))]), dict(prsluk=0x7a2820, hlace=0x44552e, prorez=0x9a8a4a, podstava=0xc9b78e, carape=0x7c6f58, kapa=0x2b2422), 13)
    return b["finger3-1.R"].lerp(b["finger3-3.R"], .4)


def horses(hand):
    with bpy.data.libraries.load(KONJ) as (src, dst): dst.objects = ["konj"]
    base = dst.objects[0]; base.name = "goli"; bpy.context.scene.collection.objects.link(base); bpy.context.view_layer.update()
    coats = [dict(dlaka=0x4a2917, tamno=0x120d0a, svijetlo=0x755338, griva=0x120d0a, noge=.55, lisa=1), dict(dlaka=0x8f8a83, tamno=0x3c3a39, svijetlo=0xd8d4cc, griva=0xb9b3a8, noge=.45, jabuke=1, strana=-1), dict(dlaka=0x47240f, tamno=0x2c150a, svijetlo=0x6d4426, griva=0x2c170b, noge=.2)]
    gear = [dict(boja=0x7a2a1e, rub=0xc9a55a, sedlo=1), dict(boja=0x3a4d6a, rub=0xb9b09a, tovar=1), dict(boja=0x9a8a64, rub=0x4a3a28)]; rail = lambda t: Vector((450.8 + 2.6 * t, 294.4 + 7 * t, 0))
    for i, (x, y, a) in enumerate(((453.0, 293.5, 1.9), (454.0, 296.2, 2.1), (455.4, 298.9, 2.3))):
        tr = [.02, .33, .66][i] + .08; e = rail(tr); face = [math.pi + .12, math.pi - .10, math.pi + .02][i]; obs, chin = konji.horse(base, coats[i], i + 1, gear[i]); M = place(obs, g(x, y), face + math.pi, True, i == 1); c = M @ chin; e = hand if i == 0 else g(e.x, e.y, 1.03); ALL.append(tube([c.lerp(e, k / 10) - Vector((0, 0, .22 * math.sin(math.pi * k / 10))) for k in range(11)], .009, "lan", srgb(0x8a7650), 6))
    bpy.data.objects.remove(base)


def equipment():
    f = g(462.6, 296.8); W = 0x9a8469; a, b = g(450.8, 294.4), g(453.4, 301.4)
    for x, y in ((450.8, 294.4), (452.1, 297.9), (453.4, 301.4)): p = g(x, y); ALL.append(tube([p - Vector((0, 0, .3)), p + Vector((.01, 0, .6)), p + Vector((0, .01, 1.22))], [.075, .07, .062], "kora", (.85, .78, .68), 14))
    ALL.append(tube([a.lerp(b, k / 8) + Vector((0, .02 * math.sin(k * 2), 1.03 - .04 * math.sin(math.pi * k / 8) + .02 * math.sin(k * 3))) for k in range(-0, 9)], [.055, .05, .052, .05, .048, .05, .047, .046, .042], "kora", (.9, .82, .72), 12))
    from mathutils import noise as N # ognjište: neravno kamenje, cjepanice, žar
    for i in range(13):
        t = 2 * math.pi * i / 13 + r.uniform(-.08, .08); c = f + Vector((math.cos(t) * r.uniform(.60, .68), math.sin(t) * r.uniform(.60, .68), .04)); s = Vector((r.uniform(.13, .19), r.uniform(.10, .14), r.uniform(.09, .14))); V = []
        for j in range(11):
            for k in range(16): p, q = math.pi * j / 10, 2 * math.pi * k / 16; d = Vector((math.sin(p) * math.cos(q), math.sin(p) * math.sin(q), math.cos(p))); e = .80 + .34 * N.noise(d * 1.6 + Vector((i * 5, 0, 0))) + .08 * N.noise(d * 5 + Vector((i, 0, 0))); v = Vector((d.x * s.x, d.y * s.y, d.z * s.z)) * e; V.append(c + Matrix.Rotation(t, 3, "Z") @ v)
        soot = [[.95, .92, .88] if (v - f).xy.length > .62 else [.30, .27, .25] for v in V]; ALL.append(mesh("kamen", V, [(j * 16 + k, j * 16 + (k + 1) % 16, j * 16 + 16 + (k + 1) % 16, j * 16 + 16 + k) for j in range(10) for k in range(16)], "stijena", tints=soot)); boxuv(ALL[-1], .6)
    for i in range(8): t = 2 * math.pi * i / 8 + r.uniform(-.2, .2); a = f + Vector((math.cos(t) * r.uniform(.42, .56), math.sin(t) * .5, .05)); b = f + Vector((-math.cos(t) * .06, -math.sin(t) * .06, .24 + .03 * (i % 3))); ALL.append(tube([a, a.lerp(b, .5) + Vector((0, 0, .015)), b], [.045, .042, .030], "kora", [(.75, .66, .56), (.12, .10, .09)][i % 2], 10))
    ALL.append(mesh("zar", [f + Vector((0, 0, .06))] + [f + Vector((math.cos(k * math.pi / 14) * (.40 + .06 * math.sin(k * 2.7)), math.sin(k * math.pi / 14) * (.40 + .06 * math.sin(k * 2.7)), .0)) for k in range(28)], [(0, k + 1, (k + 1) % 28 + 1) for k in range(28)], "zar"))
    for i in range(3): t = 2 * math.pi * i / 3 + .5; top = f + Vector((-math.cos(t) * .05, -math.sin(t) * .05, 2.02)); q = f + Vector((math.cos(t) * .98, math.sin(t) * .98, 0)); q.z = ground(q.x, q.y); ALL.append(tube([q, q.lerp(top, .5) + Vector((.01, .01, 0)), top], [.030, .026, .020], "kora", (.72, .64, .55), 9))
    ALL.append(tube([f + Vector((0, 0, 1.90 - k * .08)) for k in range(12)], .009, "gvozdje", (.08, .075, .07), 6)); c = f + Vector((0, 0, .48)); prof = [(.01, 0), (.13, .015), (.21, .07), (.245, .16), (.235, .25), (.205, .30), (.215, .33), (.198, .33), (.188, .30), (.215, .24), (.20, .14), (.01, .13)]; V = [c + Vector((math.cos(k * math.pi / 16) * a, math.sin(k * math.pi / 16) * a, z)) for a, z in prof for k in range(32)]
    ALL.append(mesh("kotao", V, [(j * 32 + k, j * 32 + (k + 1) % 32, j * 32 + 32 + (k + 1) % 32, j * 32 + 32 + k) for j in range(len(prof) - 1) for k in range(32)], "gvozdje", (.055, .05, .048))); ALL.append(tube([c + Vector((math.cos(a) * .21, 0, .31 + math.sin(a) * .22)) for a in np.linspace(0, math.pi, 14)], .009, "gvozdje", (.07, .065, .06), 6))
    ALL.append(mesh("corba", [c + Vector((0, 0, .262))] + [c + Vector((math.cos(k * math.pi / 14) * .205, math.sin(k * math.pi / 14) * .205, .262)) for k in range(28)], [(0, k + 1, (k + 1) % 28 + 1) for k in range(28)], "gvozdje", (.20, .10, .04)))
    prop("treasure_chest", g(470.2, 294.), .3, 1.05); prop("treasure_chest", g(469.6, 292.4), .9, 1.0); prop("treasure_chest", g(479.4, 305.6), .2, 1.05)
    for x, y, a in ((479.2, 308.), (480.1, 307.5), (479.9, 308.6)) and ((479.2, 308., .4), (480.1, 307.5, 2), (479.9, 308.6, 4)): prop("wine_barrel_01", g(x, y), a, .95)
    prop("wooden_bucket_01", g(464.0, 295.6), .5, .36); prop("wooden_bucket_01", g(452.4, 291.9), 2.1, .38); prop("brass_pot_01", g(463.75, 296.0), 1., .26)
    for i in range(16): row = 0 if i < 7 else 1 if i < 12 else 2; k = i - (0, 7, 12)[row]; p = g(465.6, 293.7) + Vector((.0, 0, .08 + row * .125)) + Vector((.52, .85, 0)).normalized() * ((k + row * .5) * .145); d = Vector((.85, -.52, 0)).normalized(); l = r.uniform(.40, .52); ALL.append(tube([p - d * l, p - d * l * .98, p + d * l * .98, p + d * l], [.058, .066, .062, .054], "kora", (.85, .78, .7), 9))
    cart((485, 294.5), 2.0)
    # sijeno pred konjima
    S = []
    for i in range(2600): t = r.random(); c = Vector((451.4, 296.6, 0)).lerp(Vector((452.3, 299.0, 0)), t) + Vector((r.gauss(0, .28), r.gauss(0, .30), 0)); h = max(0, .26 - .45 * abs(c.x - (451.4 + .9 * t))); c.z = ground(c.x, c.y) + r.random() * h + .01; d = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, .35))).normalized(); l = r.uniform(.10, .24); S.append(([c - d * l, c, c + d * l + Vector((0, 0, -.02))], Vector((0, 0, 1))))
    ALL.append(ljudi.ribbons(S, .0035, "kosa", srgb(0xa08a4c), .35, 3))


def bake():
    """Zaklonjenost neba po vrhu, u četvrtom kanalu boje."""
    from build_1530_model import grid_mesh
    e, n = np.meshgrid(np.arange(440, 500, .5), np.arange(325, 275, -.5)); q = np.stack([e, n, np.vectorize(ground)(e, n)], -1).reshape(-1, 3); floor = grid_mesh("pod", q, e.shape[1], e.shape[0])
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = 40; sc.cycles.use_denoising = False; sc.world = sc.world or bpy.data.worlds.new("w"); sc.world.light_settings.distance = 2.5; sc.render.bake.target = "VERTEX_COLORS"
    todo = [o for o in ALL if o.data.materials[0].name not in ("kosa", "zar")]
    for o in bpy.data.objects: o.select_set(o in todo); 
    for o in todo: o.data.color_attributes.new("bake", "FLOAT_COLOR", "POINT"); o.data.color_attributes.active_color_index = o.data.color_attributes.find("bake")
    bpy.context.view_layer.objects.active = todo[0]; bpy.ops.object.bake(type="AO")
    for o in todo:
        k = len(o.data.vertices); a, c = np.empty(k * 4, "f4"), np.empty(k * 4, "f4"); o.data.color_attributes["bake"].data.foreach_get("color", a); o.data.color_attributes["Col"].data.foreach_get("color", c); s = a[0::4].copy(); ed = np.empty(len(o.data.edges) * 2, "i4"); o.data.edges.foreach_get("vertices", ed); ed = ed.reshape(-1, 2); deg = np.bincount(ed.ravel(), minlength=k) + 1.
        for _ in range(3): s = (s + np.bincount(ed[:, 0], s[ed[:, 1]], k) + np.bincount(ed[:, 1], s[ed[:, 0]], k)) / deg
        if o.data.materials[0].name.startswith("platno"): s = .62 + .38 * s
        c[3::4] = s; o.data.color_attributes["Col"].data.foreach_set("color", c); o.data.color_attributes.remove(o.data.color_attributes["bake"])
    bpy.data.objects.remove(floor)


def dress(name):
    """Materijal koji glTF izvoz razumije: slika puta boja po vrhu."""
    m = bpy.data.materials[name]; m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o = nt.nodes.new("ShaderNodeOutputMaterial"); b = nt.nodes.new("ShaderNodeBsdfPrincipled"); nt.links.new(b.outputs[0], o.inputs[0])
    rough, metal = {"gvozdje": (.45, .9), "mesing": (.3, 1.), "kozac": (.6, 0.), "staklo": (.08, 0.), "oko": (.15, 0.), "barsun": (.8, 0.), "kosa": (.6, 0.), "dlaka": (.62, 0.)}.get(name, (.62, 0.) if name.startswith("koza") else (.9, 0.)); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal; m.use_backface_culling = False
    f = {"platno": "lan"}.get(name, name); img = Path(IMG) / f"{f}.png"
    if img.exists():
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(str(img), check_existing=True); nt.links.new(t.outputs[0], b.inputs["Base Color"])
        if name.startswith("obrva"): nt.links.new(t.outputs[1], b.inputs["Alpha"])
    nor = Path(IMG) / f"{f}_n.png"
    if nor.exists():
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(str(nor), check_existing=True); t.image.colorspace_settings.name = "Non-Color"; k = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(t.outputs[0], k.inputs[1]); nt.links.new(k.outputs[0], b.inputs["Normal"])


def main():
    global ALL
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    t0 = time.time(); hand = people(); print("ljudi", round(time.time() - t0, 1)); horses(hand); print("konji", round(time.time() - t0, 1))
    tent((474.9, 293.5), 2.9, 2.35, 4.5, (0xf0e6cc, 0xc9b183), math.radians(112), 1); tent((482, 301), 2.6, 2.2, 4.4, (0xefe5cd, 0x8c2a20), None, 2); tent((477, 312), 2.4, 2.1, 4.1, (0xefe5cd, 0x46592f), None, 3); tent((486, 288), 2.4, 2.1, 4.1, (0xefe5cd, 0xc9b183), None, 4)
    equipment(); print("oprema", round(time.time() - t0, 1))
    byname = {}
    for o in ALL: byname.setdefault(o.data.materials[0].name.split(".")[0], []).append(o)
    for name, obs in byname.items(): # jedan crtež po materijalu
        for o in obs:
            for a in list(o.data.attributes):
                if a.name in ("rest",): o.data.attributes.remove(a)
            if o.data.uv_layers: o.data.uv_layers[0].name = "UVMap"
            while len(o.data.uv_layers) > 1: o.data.uv_layers.remove(o.data.uv_layers[-1])
            o.data.materials[0] = bpy.data.materials.get(name) or o.data.materials[0]; o.vertex_groups.clear()
            o.data.color_attributes.active_color_index = o.data.color_attributes.render_color_index = o.data.color_attributes.find("Col")
        bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in obs]; bpy.context.view_layer.objects.active = obs[0]
        if len(obs) > 1: bpy.ops.object.join()
        if (Path(IMG) / f"{'lan' if name == 'platno' else name}_n.png").exists(): # pločice: u [0, 1] zbog zapisa, svijet1530.js vraća razmjeru 64
            q = obs[0].data.uv_layers[0].data; u = np.empty(len(q) * 2, "f4"); q.foreach_get("uv", u); q.foreach_set("uv", np.clip(u / 64 + .5, 0, 1))
        elif name in ("kosa", "gvozdje", "mesing", "staklo", "zar", "dlaka") and obs[0].data.uv_layers: obs[0].data.uv_layers.remove(obs[0].data.uv_layers[0])
        obs[0].name = obs[0].data.name = "lik_" + name; k = sum(len(p.vertices) - 2 for p in obs[0].data.polygons); print(f"{name}: {k}", end="  ")
        if not name.startswith("predmet_"): dress(name)
    ALL = [v[0] for v in byname.values()]; print(); bpy.ops.object.select_all(action="DESELECT"); "--brzo" in sys.argv or bake(); print("sjena", round(time.time() - t0, 1))
    for im in bpy.data.images:
        if im.size[0] > 512 and "treasure" not in im.name and not im.name.startswith(("koza", "drvo")): im.scale(512, 512)
    # sve se računa oko vatre, da koordinate u decimalnom zapisu ostanu tačne
    for o in ALL: o.data.transform(Matrix.Translation((-462.6, -296.8, 0))); o.location = (462.6, 296.8, 0)
    if len(sys.argv[sys.argv.index("--") + 1:]) > 5: bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-1])
    bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in ALL]
    bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", use_selection=True, export_yup=True, export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_animations=False, export_image_format="AUTO"); print("GOTOVO", round(time.time() - t0, 1))


main()
