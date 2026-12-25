"""Gradi model tvrđave, podgrađa i logora 1530. u Blenderu.

  blender --background --factory-startup --python tools/build_1530_model.py -- izlaz.glb [izlaz.blend]

Koordinate: X = istok, Y = sjever, Z = visina iznad h0, u metrima (docs/GEODATA.md).
Oblik kula slijedi drvorez iz 1531. Mjesto i tlocrt su s karte, a višeugaona kula na
stijeni, šiljato čelo kapije i palata s trijemom iz opisa Zavoda USK. Današnje obnovljene
kule nisu uzor za izgled 1530. Sve visine zgrada su pretpostavka.
"""
import json
import math
import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stijena import relief  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
L = json.loads((ROOT / "tools/layout_1530.json").read_text("utf8"))
P = json.loads((ROOT / "public/data/terrain1530.json").read_text("utf8"))
H = np.fromfile(ROOT / "public/data/terrain1530.bin", "<i2").reshape(P["size"], -1) * P["scale"]
rnd = random.Random(1530)
# Koliko metara pokriva jedna pločica teksture
FULL = "--lako" not in sys.argv  # puna verzija za računar ili lakša za telefon
METRES = {"crijep": 2.0, "kamen": 3.0, "bedem": 3.0, "sindra": 2.0, "daske": 2.0, "malter": 3.0}


INSETS = [(q, np.fromfile(ROOT / f"public/data/stijena-{q['name']}.bin", "<i2").reshape(q["rows"], q["cols"], 4)) for q in P["insets"]]


def bilinear(grid, c, r):
    c0, r0 = int(c), int(r)
    u, v = c - c0, r - r0
    a, b, d, f = grid[r0, c0], grid[r0, c0 + 1], grid[r0 + 1, c0], grid[r0 + 1, c0 + 1]
    return float((a * (1 - u) + b * u) * (1 - v) + (d * (1 - u) + f * u) * v)


def ground(e, n):
    for q, d in INSETS:
        c, r = (e - q["west"]) / q["step"], (q["north"] - n) / q["step"]
        if 0 <= c < q["cols"] - 1 and 0 <= r < q["rows"] - 1:
            return bilinear(d[..., 1], c, r) / 100
    return bilinear(H, (e - P["west"]) / P["step"], (P["north"] - n) / P["step"])


class Part:
    """Skuplja četverouglove po materijalu; UV je u metrima teksture."""

    def __init__(self, name):
        self.name, self.mats = name, {}

    def face(self, mat, pts, uv=None):
        verts, faces, uvs = self.mats.setdefault(mat, ([], [], []))
        pts = [Vector(p) for p in pts]
        if uv is None:
            nrm = (pts[1] - pts[0]).cross(pts[2] - pts[0])
            if nrm.length < 1e-9:
                return
            nrm.normalize()
            if abs(nrm.z) > 0.95:
                right, up = Vector((1, 0, 0)), Vector((0, 1, 0))
            else:
                right = Vector((-nrm.y, nrm.x, 0)).normalized()
                up = nrm.cross(right)
                if up.z < 0:
                    up = -up
            s = METRES.get(mat, 2.0)
            uv = [(p.dot(right) / s, p.dot(up) / s) for p in pts]
        at = len(verts)
        verts.extend(p[:] for p in pts)
        faces.append(tuple(range(at, at + len(pts))))
        uvs.extend(uv)

    def box(self, mat, centre, size, rot=0.0, m=None):
        """centre = sredina dna; m je dodatna matrica (za kose grede)."""
        sx, sy, sz = size[0] / 2, size[1] / 2, size[2]
        t = m or Matrix.Translation(centre) @ Matrix.Rotation(rot, 4, "Z")
        c = [t @ Vector((x, y, z)) for z in (0, sz) for x, y in ((-sx, -sy), (sx, -sy), (sx, sy), (-sx, sy))]
        along_x = size[0] > max(size[1], size[2])
        for q in ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)):
            uv = None
            if mat in ("daske", "greda") and along_x:  # godovi uzduž grede
                p = [c[i] for i in q]
                w, h = (p[1] - p[0]).length, (p[3] - p[0]).length
                o = rnd.random()
                uv = [(o, 0), (o, w / 2), (o + h / 2, w / 2), (o + h / 2, 0)] if w > h else [(o, 0), (o + w / 2, 0), (o + w / 2, h / 2), (o, h / 2)]
            self.face(mat, [c[i] for i in q], uv)

    def beam(self, a, b, w=0.2, h=None, mat="greda"):
        a, b = Vector(a), Vector(b)
        d = b - a
        x = d.normalized()
        y = Vector((0, 0, 1)).cross(x)
        y = y.normalized() if y.length > 1e-4 else Vector((0, 1, 0))
        z = x.cross(y)
        h = h or w
        m = Matrix((x, y, z)).transposed().to_4x4()
        m.translation = (a + b) / 2 - z * h / 2
        self.box(mat, None, (d.length, w, h), m=m)

    def wall(self, mat, a, b, z0, z1, openings=(), depth=0.55, cell=1.6, back="mrak", trim=None, top=None):
        """Zid od a do b (vanjska strana desno od smjera a→b) sa stvarno uvučenim otvorima.

        openings: (udaljenost sredine od a, dno, širina, visina, 'win'|'slit'|'door'|'gate')
        """
        a, b = Vector((*a, 0)), Vector((*b, 0))
        run = b - a
        length = run.length
        x = run / length
        inn = Vector((-x.y, x.x, 0))
        at = lambda s, z, d=0.0: a + x * s + inn * d + Vector((0, 0, z))
        cuts_s, cuts_z = {0.0, length}, {z0, z1}
        for s, z, w, h, *_ in openings:
            cuts_s |= {s - w / 2, s + w / 2}
            cuts_z |= {z, z + h}

        def fill(cuts):
            cuts, out = sorted(cuts), []
            for p, q in zip(cuts, cuts[1:]):
                k = max(1, math.ceil((q - p) / cell))
                out += [p + (q - p) * i / k for i in range(k)]
            return out + [cuts[-1]]
        ss, zs = fill(cuts_s), fill(cuts_z)
        for s0, s1 in zip(ss, ss[1:]):
            for q0, q1 in zip(zs, zs[1:]):
                ms, mz = (s0 + s1) / 2, (q0 + q1) / 2
                if any(abs(ms - o[0]) < o[2] / 2 and o[1] < mz < o[1] + o[3] for o in openings):
                    continue
                self.face(mat, [at(s0, q0), at(s1, q0), at(s1, q1), at(s0, q1)])
        for s, z, w, h, kind in openings:
            l, r = s - w / 2, s + w / 2
            arch = kind in ("gate", "win")
            for q in ([(l, z), (l, z + h)], [(r, z + h), (r, z)], [(l, z + h), (r, z + h)], [(r, z), (l, z)]):
                (s0, q0), (s1, q1) = q
                self.face(mat, [at(s0, q0), at(s1, q1), at(s1, q1, depth), at(s0, q0, depth)])
            inner = "vrata" if kind in ("door", "gate") else back
            self.face(inner, [at(l, z, depth), at(r, z, depth), at(r, z + h, depth), at(l, z + h, depth)],
                      [(0, 0), (w / 2, 0), (w / 2, h / 2), (0, h / 2)])
            if arch:  # ispuna u uglovima daje luk
                n, rad = 6 if kind == "gate" else 4, w / 2
                rise = min(rad, h * 0.45)
                prev = None
                for i in range(n * 2 + 1):
                    t = math.pi * i / (n * 2)
                    q = (s - rad * math.cos(t), z + h - rise + rise * math.sin(t))
                    if prev:
                        self.face(mat, [at(*prev, 0), at(*q, 0), at(q[0], z + h, 0), at(prev[0], z + h, 0)])
                        self.face(mat, [at(*q, 0), at(*prev, 0), at(*prev, depth * .8), at(*q, depth * .8)])
                    prev = q
            if trim:  # kameni okvir koji strši 6 cm
                t = 0.22 if kind == "gate" else 0.14
                for (sa, za, sb, zb) in ((l - t, z, l, z + h), (r, z, r + t, z + h), (l - t, z - t, r + t, z), (l - t, z + h, r + t, z + h + t)):
                    if kind in ("gate", "door") and zb == z:
                        continue
                    p = [at(sa, za, -.06), at(sb, za, -.06), at(sb, zb, -.06), at(sa, zb, -.06)]
                    o = [at(sa, za), at(sb, za), at(sb, zb), at(sa, zb)]
                    self.face(trim, p)
                    for i in range(4):
                        self.face(trim, [o[i], o[(i + 1) % 4], p[(i + 1) % 4], p[i]])
            if kind == "win" and w > 0.5:  # drveni krst u prozoru
                self.beam(at(s, z, depth * .7), at(s, z + h, depth * .7), .08)
                self.beam(at(l, z + h * .55, depth * .7), at(r, z + h * .55, depth * .7), .08)

    def ring(self, mat, pts, z0, z1, openings=None, **kw):
        """Zatvoren obod (pozitivan smjer), otvori po stranici."""
        for i, p in enumerate(pts):
            self.wall(mat, p, pts[(i + 1) % len(pts)], z0, z1, (openings or {}).get(i, ()), **kw)

    def cap(self, mat, pts, z):
        self.face(mat, [(*p, z) for p in pts])

    def roof(self, pts, z, height, over=0.7, flare=0.0, tip=0.12, course=0.36, ridge=0.0, mat="sindra", split=False):
        """Krov u redovima šindre. flare > 0 daje konkavni (šiljati) profil kao na drvorezu.

        ridge: dužina sljemena duž duže ose za pravougaonu osnovu (četverovodni krov).
        split: svaka šindra je zaseban komad, za kule koje se gledaju izbliza.
        """
        c = Vector((sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)))
        rel = [Vector(p[:2]) - c for p in pts]
        out = [v + v.normalized() * over * 1.25 for v in rel]
        axis = max((rel[(i + 1) % len(rel)] - rel[i] for i in range(len(rel))), key=lambda v: v.length).normalized()

        def level(t):
            k = (1 - t) ** (1 + flare)
            res = []
            for v in out:
                top = axis * (math.copysign(ridge / 2, v.dot(axis)) if ridge else 0) + v * (tip / max(v.length, .1))
                q = top + (v - top) * k
                res.append(Vector((c.x + q.x, c.y + q.y, z + height * t)))
            return res
        slope = math.hypot(height, max(v.length for v in out))
        rows = max(6, int(slope / course))
        for i in range(rows):
            low, high = level(i / rows), level((i + 1) / rows)
            for j in range(len(pts)):
                a, b, p, q = low[j], low[(j + 1) % len(pts)], high[(j + 1) % len(pts)], high[j]
                nrm = (b - a).cross(q - a)
                if nrm.length < 1e-7:
                    nrm = (b - a).cross(p - a)
                nrm.normalize()
                if split:
                    self.shakes(a, b, p, q, nrm)
                    under = nrm * .16  # dovoljno duboko da ne probije kroz šindru
                    self.face("sjena", [a - under, b - under, p - under, q - under])
                    continue
                lift = nrm * 0.07
                w, w2 = (b - a).length, (p - q).length
                o = rnd.random() * 7
                h = (q - a).length / 2
                # Red šindre se pri dnu odiže; vrh ulazi pod sljedeći red.
                self.face(mat, [a + lift, b + lift, p, q], [(o, 0.02), (o + w / 2, 0.02), (o + (w + w2) / 4, .02 + h), (o + (w - w2) / 4, .02 + h)])
                self.face("sjena", [a, b, b + lift, a + lift])
        if split:  # daske preko grebena krova i rogovi pod strehom
            for j in range(len(pts)):
                line = [level(i / 8)[j] for i in range(9)]
                for a, b in zip(line, line[1:]):
                    self.beam(a + Vector((0, 0, .06)), b + Vector((0, 0, .06)), .2, .09, "simla")
                a, b, lo, hi = rel[j], rel[(j + 1) % len(pts)], level(0)[j], level(0)[(j + 1) % len(pts)]
                m = max(2, round((hi - lo).length / .75))
                for k in range(1, m):
                    q, e = a + (b - a) * (k / m), lo + (hi - lo) * (k / m)
                    self.beam((c.x + q.x, c.y + q.y, z - .02), (e.x, e.y, z - .02), .12, .16)
        base = level(0)
        self.face("sjena" if split else "daske", [base[i] for i in reversed(range(len(base)))])
        return Vector((c.x, c.y, z + height))

    def shakes(self, a, b, p, q, nrm):
        """Jedan red cijepane šindre: nejednaka širina, dužina i podignutost."""
        w = (b - a).length
        up, cuts, x = (q - a + p - b) / 2, [0.0], 0.0
        while x < w - .3:
            x += rnd.uniform(.17, .31)
            cuts.append(min(x, w) if x < w - .14 else w)
        if cuts[-1] < w:
            cuts.append(w)
        for s0, s1 in zip(cuts, cuts[1:]):
            t0, t1, gap = s0 / max(w, 1e-6), s1 / max(w, 1e-6), min(.012, (s1 - s0) * .1) / max(w, 1e-6)
            t0, t1 = t0 + gap, t1 - gap
            slip, lift = up * rnd.uniform(-.16, .05), nrm * rnd.uniform(.045, .085)
            l, r = a + (b - a) * t0 + slip, a + (b - a) * t1 + slip
            tl, tr = q + (p - q) * t0 + up * .35, q + (p - q) * t1 + up * .35
            k, v, h = rnd.randrange(8), rnd.random() * 5, (tl - l).length / 2
            self.face("simla", [l + lift, r + lift * rnd.uniform(.8, 1.1), tr + nrm * .012, tl + nrm * .012], [((k + .1) / 8, v), ((k + .9) / 8, v), ((k + .9) / 8, v + h), ((k + .1) / 8, v + h)])
            self.face("simla", [l - nrm * .01, r - nrm * .01, r + lift, l + lift], [((k + .1) / 8, v), ((k + .9) / 8, v), ((k + .9) / 8, v + .02), ((k + .1) / 8, v + .02)])

    def talus(self, mat, pts, z0, z1, out):
        """Zakošeno podnožje kule."""
        c = Vector((sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)))
        low = [Vector(p[:2]) + (Vector(p[:2]) - c).normalized() * out for p in pts]
        for i in range(len(pts)):
            j = (i + 1) % len(pts)
            for k in range(3):
                f = lambda a, b, t: (*(a + (Vector(b[:2]) - a) * t), z0 + (z1 - z0) * t)
                self.face(mat, [f(low[i], pts[i], k / 3), f(low[j], pts[j], k / 3), f(low[j], pts[j], (k + 1) / 3), f(low[i], pts[i], (k + 1) / 3)])

    def gable(self, c, size, rot, z, height, over=0.6, wallmat="daske", course=0.36):
        """Dvovodni krov sa sljemenom duž x."""
        m = Matrix.Translation((*c, 0)) @ Matrix.Rotation(rot, 4, "Z")
        hx, hy = size[0] / 2 + over * .7, size[1] / 2 + over
        drop = height * over / (size[1] / 2)
        for s in (1, -1):
            rows = max(5, int(math.hypot(height + drop, hy) / course))
            for i in range(rows):
                t0, t1 = i / rows, (i + 1) / rows
                y0, y1 = s * hy * (1 - t0), s * hy * (1 - t1)
                q0, q1 = z - drop + (height + drop) * t0, z - drop + (height + drop) * t1
                a, b, p, q = (m @ Vector(v) for v in ((s * hx, y0, q0), (-s * hx, y0, q0), (-s * hx, y1, q1), (s * hx, y1, q1)))
                lift = (b - a).cross(q - a).normalized() * .07
                o, w, h = rnd.random() * 7, (b - a).length / 2, (q - a).length / 2
                self.face("sindra", [a + lift, b + lift, p, q], [(o, .02), (o + w, .02), (o + w, .02 + h), (o, .02 + h)])
                self.face("sjena", [a, b, b + lift, a + lift])
            a, b, p, q = (m @ Vector(v) for v in ((-s * hx, s * hy, z - drop), (s * hx, s * hy, z - drop), (s * hx, 0, z + height), (-s * hx, 0, z + height)))
            self.face("daske", [a, b, p, q] if s > 0 else [a, b, p, q])
        for s in (1, -1):
            x = s * size[0] / 2
            tri = [m @ Vector(v) for v in ((x, -s * size[1] / 2, z), (x, s * size[1] / 2, z), (x, 0, z + height * .98))]
            self.face(wallmat, tri)
            for k in (1, -1):  # vjetar-daske
                self.beam(m @ Vector((s * hx, k * hy, z - drop - .05)), m @ Vector((s * hx, 0, z + height - .02)), .08, .22)

    def finial(self, at, height=2.2, cross=False, ball=True):
        x, y, z = at
        self.box("gvozdje", (x, y, z - .3), (.09, .09, height + .3))
        if ball:
            self.box("gvozdje", (x, y, z + .15), (.28, .28, .28), math.pi / 4)
        if cross:
            self.box("gvozdje", (x, y, z + height * .62), (.8, .09, .1), math.radians(-35))

    def flag(self, at, height=4.5, size=(2.6, 1.3), rot=0.6, mat="crvena"):
        x, y, z = at
        self.box("greda", (x, y, z), (.1, .1, height))
        k = 8
        for i in range(k):
            pts = []
            for j, up in ((i, 0), (i + 1, 0), (i + 1, 1), (i, 1)):
                t = j / k
                w = math.sin(t * 6) * .18 * t
                taper = 1 - .75 * t
                pts.append((x + math.cos(rot) * t * size[0] - math.sin(rot) * w, y + math.sin(rot) * t * size[0] + math.cos(rot) * w,
                            z + height - .1 - size[1] / 2 + (up - .5) * size[1] * taper - .25 * t))
            self.face(mat, pts)
            self.face(mat, pts[::-1])

    def quoins(self, pts, z0, z1, only=None):
        """Tesani ugaoni kamen, naizmjenično dug i kratak."""
        n = len(pts)
        for i, p in enumerate(pts):
            if only and i not in only:
                continue
            p = Vector(p[:2])
            u = (Vector(pts[(i + 1) % n][:2]) - p).normalized()
            v = (Vector(pts[i - 1][:2]) - p).normalized()
            z, k = z0, i
            while z < z1 - .3:
                h = min(rnd.uniform(.24, .4), z1 - z)
                la, lb = (.62, .32) if k % 2 else (.32, .62)
                la, lb = la * rnd.uniform(.7, 1.15), lb * rnd.uniform(.7, 1.15)
                o = -(u + v).normalized() * .026
                base = [p + o, p + u * la + (-v) * .018, p + u * la + v * .05, p + v * .05 + u * .05, p + v * lb + u * .05, p + v * lb + (-u) * .018]
                g = .012
                for a, b in ((0, 1), (5, 0), (1, 2), (4, 5)):
                    self.face("tesan", [(*base[a], z + g), (*base[b], z + g), (*base[b], z + h - g), (*base[a], z + h - g)])
                for zz, order in ((z + h - g, (0, 1, 2, 3)), (z + h - g, (0, 3, 4, 5)), (z + g, (3, 2, 1, 0)), (z + g, (5, 4, 3, 0))):
                    self.face("tesan", [(*base[a], zz) for a in order])
                z += h
                k += 1


def rect(c, size, rot):
    ca, sa = math.cos(rot), math.sin(rot)
    return [(c[0] + x * ca - y * sa, c[1] + x * sa + y * ca) for x, y in
            ((-size[0] / 2, -size[1] / 2), (size[0] / 2, -size[1] / 2), (size[0] / 2, size[1] / 2), (-size[0] / 2, size[1] / 2))]


def circle(c, r, n=20, phase=0.0):
    return [(c[0] + r * math.cos(2 * math.pi * i / n + phase), c[1] + r * math.sin(2 * math.pi * i / n + phase)) for i in range(n)]


def low(pts):
    return min(ground(*p[:2]) for p in pts)


# ---------------------------------------------------------------- tvrđava
def shrink(pts, k):
    c = [sum(p[i] for p in pts) / len(pts) for i in (0, 1)]
    return [(c[0] + (p[0] - c[0]) * k, c[1] + (p[1] - c[1]) * k) for p in pts]


def side(pts, i):
    return math.dist(pts[i], pts[(i + 1) % len(pts)])


def crenels(part, line, z, thick, w=1.15, gap=.8, height=1.25, base=.65, mat="kamen"):
    """Krunište s kapama duž izlomljene linije; z broj ili funkcija udaljenosti (za padine)."""
    for a, b in zip(line, line[1:]):
        a, b = Vector(a[:2]), Vector(b[:2])
        length = (b - a).length
        if length < .8:
            continue
        d = (b - a) / length
        inn = Vector((-d.y, d.x)) * thick / 2
        ang = math.atan2(d.y, d.x)
        zz = z if callable(z) else (lambda _: z)
        m = max(1, round(length / (w + gap)))
        step = length / m
        for k in range(m):
            s = (k + .5) * step
            p = a + d * s + inn
            part.box(mat, (*p, zz(p) - .3), (step + .02, thick, base + .3), ang)
            part.box(mat, (*p, zz(p) + base), (step - gap, thick, height), ang)
            part.box("tesan", (*p, zz(p) + base + height), (step - gap + .06, thick + .06, .1), ang)


def curtain(part, line, height, thick=1.7, crown=True, piece=5.0, sink=3.5, mat="bedem"):
    """Bedem koji prati teren stepenasto, sa stazom i kruništem."""
    for a, b in zip(line, line[1:]):
        a, b = Vector(a), Vector(b)
        length = (b - a).length
        if length < .5:
            continue
        d = (b - a) / length
        nr = Vector((d.y, -d.x)) * thick / 2
        ang = math.atan2(d.y, d.x)
        k = max(1, round(length / piece))
        for i in range(k):
            p, q = a + d * (length * i / k), a + d * (length * (i + 1) / k)
            gz = [ground(*(p + (q - p) * t)) for t in (0, .5, 1)]
            top, bot = round((max(gz) * .6 + sum(gz) / 3 * .4 + height) * 2) / 2, min(gz) - sink
            e, e2 = d * (thick * .48 if i == 0 else .05), d * (thick * .48 if i == k - 1 else .05)
            part.wall(mat, p + nr - e, q + nr + e2, bot, top, [((q - p).length / 2, top - 2.2, .18, 1.0, "slit")] if (q - p).length > 3 else ())
            part.wall(mat, q - nr + e2, p - nr - e, bot, top)
            for s, u in ((p - e, -1), (q + e2, 1)):
                f, g = s - nr * u, s + nr * u
                part.wall(mat, f, g, bot, top, cell=4)
            part.face("tesan", [(*(p - e + nr), top), (*(q + e2 + nr), top), (*(q + e2 - nr), top), (*(p - e - nr), top)])
            if crown:
                crenels(part, [p + nr, q + nr], top, .55, mat=mat)


def rampart(part, line, tops, thick=1.7, crown=True, mat="bedem", sink=2.5, slits=5.5, ends=(True, True)):
    """Bedem s kosim vrhom: vanjsko lice, grudobran sa zupcima, staza za stražu i unutrašnje lice.

    line ide tako da je vanjska strana desno; tops je visina vrha zubaca u tačkama linije.
    """
    parapet, tooth, walk = .55, 1.0, 1.95
    k = len(line)
    pts = [Vector(p[:2]) for p in line]

    def normal(i):  # vanjska normala u tački, da se uglovi spoje
        a = (pts[i] - pts[i - 1]).normalized() if i else (pts[1] - pts[0]).normalized()
        b = (pts[i + 1] - pts[i]).normalized() if i < k - 1 else a
        m = Vector((a.y, -a.x)) + Vector((b.y, -b.x))
        m.normalize()
        return m / max(.45, m.dot(Vector((a.y, -a.x))))
    nor = [normal(i) for i in range(k)]
    for i in range(k - 1):
        a, b = pts[i], pts[i + 1]
        length = (b - a).length
        d = (b - a) / length
        m = max(1, round(length / 1.25))
        out = lambda t: a + (b - a) * t
        inn = lambda t, w: a + (b - a) * t - (nor[i] * (1 - t) + nor[i + 1] * t) * w
        top = lambda t: tops[i] + (tops[i + 1] - tops[i]) * t - (tooth if crown else .12)
        foot = []
        for j in range(m + 1):
            p, q = out(j / m), inn(j / m, thick)
            nn = Vector((d.y, -d.x)) * .8
            foot.append((min(ground(*p), ground(*(p + nn))) - sink, ground(*(q - nn)) - 1.2))
        for j in range(m):
            t0, t1 = j / m, (j + 1) / m
            for face, w, z0, z1, flip in ((0, 0, foot[j][0], foot[j + 1][0], False), (1, thick, foot[j][1], foot[j + 1][1], True)):
                h0, h1 = top(t0) - (walk - tooth if face and crown else 0), top(t1) - (walk - tooth if face and crown else 0)
                n = max(2, math.ceil((max(h0 - z0, h1 - z1)) / 1.35))
                for r in range(n):
                    u0, u1 = r / n, (r + 1) / n
                    p, q = inn(t0, w), inn(t1, w)
                    quad = [(*p, z0 + (h0 - z0) * u0), (*q, z1 + (h1 - z1) * u0), (*q, z1 + (h1 - z1) * u1), (*p, z0 + (h0 - z0) * u1)]
                    part.face(mat, quad[::-1] if flip else quad)
            if crown:  # staza i unutrašnja strana grudobrana
                p, q, p1, q1, p2, q2 = inn(t0, parapet), inn(t1, parapet), inn(t0, thick), inn(t1, thick), inn(t0, 0), inn(t1, 0)
                z, y = top(t0) - (walk - tooth), top(t1) - (walk - tooth)
                part.face("tesan", [(*p, z), (*q, y), (*q1, y), (*p1, z)])
                part.face(mat, [(*q, y), (*p, z), (*p, top(t0)), (*q, top(t1))])
                part.face("tesan", [(*p2, top(t0)), (*q2, top(t1)), (*q, top(t1)), (*p, top(t0))])
            else:
                p, q, p1, q1 = inn(t0, -.07), inn(t1, -.07), inn(t0, thick + .07), inn(t1, thick + .07)
                z, y = top(t0), top(t1)
                part.face("tesan", [(*p, z + .12), (*q, y + .12), (*q1, y + .12), (*p1, z + .12)])
                part.face("tesan", [(*p, z - .02), (*q, y - .02), (*q, y + .12), (*p, z + .12)])
                part.face("tesan", [(*q1, y - .02), (*p1, z - .02), (*p1, z + .12), (*q1, y + .12)])
        if crown:  # zupci: širok zubac, uzak otvor, kao na maketi
            c = max(1, round(length / 2.15))
            for j in range(c):
                s0, s1 = (j + .13) / c, (j + .87) / c
                z = max(top(s0), top(s1))
                ang = math.atan2(d.y, d.x)
                mid = (out((s0 + s1) / 2) + inn((s0 + s1) / 2, parapet)) / 2
                w = (s1 - s0) * length * rnd.uniform(.95, 1.02)
                hh = tooth + rnd.uniform(-.08, .04)
                part.box(mat, (*mid, z), (w, parapet, hh - .08), ang)
                part.box("tesan", (*mid, z + hh - .09), (w + .08, parapet + .1, .1), ang)
                if j % 3 == 1 and w > 1.2:
                    f = out((s0 + s1) / 2) + Vector((d.y, -d.x)) * .012
                    part.face("mrak", [(*(f - d * .07), z + .1), (*(f + d * .07), z + .1), (*(f + d * .07), z + .72), (*(f - d * .07), z + .72)])
        if slits:
            for j in range(int(length / slits)):
                t = (j + .5) / int(length / slits)
                z = top(t) - 3.1 - (j % 2) * .5
                f = out(t) + Vector((d.y, -d.x)) * .014
                if z > ground(*(f + Vector((d.y, -d.x)))) + 1.8:
                    part.face("mrak", [(*(f - d * .08), z), (*(f + d * .08), z), (*(f + d * .08), z + .85), (*(f - d * .08), z + .85)])
                    for sg in (-1, 1):
                        part.box("tesan", (*(f + d * sg * .2), z - .08), (.22, .1, 1.0), ang if crown else 0)
        for at, i0, wanted in ((0.0, 0, ends[0]), (1.0, 1, ends[1])):  # čeoni zid na kraju linije
            if wanted and (i + i0) in (0, k - 1):
                p, q = inn(at, 0), inn(at, thick)
                z0, z1 = min(foot[0 if at == 0 else -1]), top(at)
                quad = [(*q, z0), (*p, z0), (*p, z1), (*q, z1 - (walk - tooth if crown else 0))]
                part.face(mat, quad if at == 0 else quad[::-1])


def tower_cap(part, pts, z, thick=.6, height=1.9, per=2, mat="kamen"):
    """Grudobran sa zupcima na vrhu kule; z je hodna ploča."""
    inner = shrink(pts, 1 - thick / (math.dist(pts[0], [sum(p[i] for p in pts) / len(pts) for i in (0, 1)]) * .92))
    part.ring(mat, pts, z - .3, z + height * .5, cell=1.3)
    part.ring(mat, inner[::-1], z - .3, z + height * .5, cell=1.3)
    part.cap("tesan", inner, z)
    for i, p in enumerate(pts):
        j = (i + 1) % len(pts)
        part.face("tesan", [(*p, z + height * .5), (*pts[j], z + height * .5), (*inner[j], z + height * .5), (*inner[i], z + height * .5)])
        a, b, c, d = Vector(p), Vector(pts[j]), Vector(inner[i]), Vector(inner[j])
        for k in range(per):
            s0, s1 = (k + (.0 if k == 0 else .13)) / per, (k + (1 if k == per - 1 else .87)) / per
            q = [a + (b - a) * s0, a + (b - a) * s1, c + (d - c) * s1, c + (d - c) * s0]
            z0, z1 = z + height * .5, z + height + rnd.uniform(-.06, .03)
            for u in range(4):
                v = (u + 1) % 4
                part.face(mat, [(*q[u], z0), (*q[v], z0), (*q[v], z1), (*q[u], z1)])
            part.face("tesan", [(*w, z1) for w in q])


def tiles(part, pts, z, height, over=.45, mat="crijep"):
    """Krov od žljebljenog crijepa (piramida): rebra niz padinu, kao na kulama Tabora."""
    c = Vector((sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)))
    low = [c + (Vector(p[:2]) - c) * (1 + over / (Vector(p[:2]) - c).length * 1.3) for p in pts]
    tip = Vector((*c, z + height))
    drop = height * over / (Vector(pts[0][:2]) - c).length
    for i in range(len(low)):
        a, b = Vector((*low[i], z - drop)), Vector((*low[(i + 1) % len(low)], z - drop))
        tile_field(part, a, b, tip, tip, mat)
        line = [a + (tip - a) * t for t in (0, .25, .5, .75, .985)]
        for p, q in zip(line, line[1:]):  # grebenjaci
            part.beam(p + Vector((0, 0, .1)), q + Vector((0, 0, .1)), .26, .13, mat)
    part.face("daske", [(*p, z - drop) for p in reversed(low)])
    part.box("tesan", (*c, z + height - .1), (.34, .34, .32), .6)
    return tip


def tile_field(part, a, b, p, q, mat="crijep"):
    """Polje crijepa: a–b streha, q–p sljeme (q iznad a)."""
    w = (b - a).length
    mid = ((q + p) / 2 - (a + b) / 2)
    nrm = (b - a).cross(mid).normalized()
    slope = mid.length
    x, up = (b - a) / w, mid / slope
    n, rows = max(3, round(w / (.27 if FULL else .42))), max(3, round(slope / (.42 if FULL else .8)))
    pitch = w / n
    left, right = (q - a), (p - b)
    under = nrm * .05
    part.face(mat, [a - under, b - under, p - under, q - under])
    for r in range(rows):
        t0, t1 = r / rows, (r + 1) / rows
        l0, r0 = (a + left * t0 - a).dot(x), (b + right * t0 - a).dot(x)
        for k in range(n):
            s = (k + .5) * pitch
            if not l0 + pitch * .2 < s < r0 - pitch * .2:
                continue
            jig = rnd.uniform(-.012, .012)
            base = a + x * (s + jig) + up * (slope * t0 - rnd.uniform(.01, .05)) + nrm * .035
            top = a + x * (s + jig) + up * (slope * t1 + .03) + nrm * .005
            R, prof = pitch * .5, ((-1, 0), (-.62, .62), (0, .88), (.62, .62), (1, 0)) if FULL else ((-1, 0), (0, .9), (1, 0))
            for (u0, v0), (u1, v1) in zip(prof, prof[1:]):
                f = lambda o, u, v, g: o + x * u * R * g + nrm * v * R * g
                part.face(mat, [f(base, u0, v0, 1), f(base, u1, v1, 1), f(top, u1, v1, .86), f(top, u0, v0, .86)],
                          [((k + u0) / 6, r / 4), ((k + u1) / 6, r / 4), ((k + u1) / 6, (r + 1) / 4), ((k + u0) / 6, (r + 1) / 4)])
            if FULL:
                part.face("mrak", [base + x * u * R * .92 + nrm * v * R * .9 for u, v in prof])


def slab(part, a, b, p, q, mat="simla", course=.36):
    """Krovna ravan od cijepane šindre: a–b streha, q–p sljeme."""
    nrm = (b - a).cross(q - a).normalized()
    if nrm.z < 0:
        nrm = -nrm
    rows = max(3, int(((q + p) / 2 - (a + b) / 2).length / course))
    for i in range(rows):
        t0, t1 = i / rows, (i + 1) / rows
        l, r, r1, l1 = a + (q - a) * t0, b + (p - b) * t0, b + (p - b) * t1, a + (q - a) * t1
        if FULL:
            part.shakes(l, r, r1, l1, nrm)
        else:
            o, w, h = rnd.random() * 7, (r - l).length / 2, (l1 - l).length / 2
            lift = nrm * .07
            part.face("sindra", [l + lift, r + lift, r1, l1], [(o, .02), (o + w, .02), (o + w, .02 + h), (o, .02 + h)])
    under = nrm * .16
    part.face("sjena", [a - under, b - under, p - under, q - under])


def gabled(part, c, size, rot, z, height, over=.45, wallmat="malter", tiled=False):
    """Dvovodni krov s rogovima pod strehom; sljeme duž x."""
    m = Matrix.Translation((*c, 0)) @ Matrix.Rotation(rot, 4, "Z")
    hx, hy = size[0] / 2 + over * .8, size[1] / 2 + over
    drop = height * over / (size[1] / 2)
    for s in (1, -1):
        a, b, p, q = (m @ Vector(v) for v in ((s * hx, s * hy, z - drop), (-s * hx, s * hy, z - drop), (-s * hx, 0, z + height), (s * hx, 0, z + height)))
        a, b, p, q = b, a, q, p
        if (b - a).cross(q - a).z < 0:
            a, b, p, q = b, a, q, p
        up = (b - a).cross(q - a).normalized() * .17
        (tile_field if tiled else slab)(part, a + up, b + up, p + up, q + up)
        part.face("daske", [q, p, b, a])
        x = s * size[0] / 2
        part.face(wallmat, [m @ Vector(v) for v in ((x, -s * size[1] / 2, z), (x, s * size[1] / 2, z), (x, 0, z + height * .99))])
        n = max(3, round(size[0] / .9))
        for k in range(n + 1):  # rogovi
            xx = -size[0] / 2 + size[0] * k / n
            part.beam(m @ Vector((xx, s * (size[1] / 2 - .1), z - .04)), m @ Vector((xx, s * (hy - .04), z - drop - .02)), .1, .14)
        for k in (1, -1):
            part.beam(m @ Vector((s * hx, k * hy, z - drop + .02)), m @ Vector((s * hx, 0, z + height + .04)), .07, .2)
    ridge = [m @ Vector((x, 0, z + height + .2)) for x in (-hx, hx)]
    part.beam(ridge[0], ridge[1], .3, .12, "crijep" if tiled else "simla" if FULL else "sindra")


def chimney(part, c, z0, z1, size=(.95, .8), rot=0.0, mat="malter"):
    part.box(mat, (*c, z0), (*size, z1 - z0), rot)
    part.box("tesan", (*c, z1), (size[0] + .22, size[1] + .22, .14), rot)
    for s in (-1, 1):
        part.box(mat, (c[0] + math.cos(rot) * s * size[0] * .36, c[1] + math.sin(rot) * s * size[0] * .36, z1 + .14), (.16, size[1], .4), rot)
    part.box("tesan", (*c, z1 + .54), (size[0] + .18, size[1] + .18, .12), rot)
    return (round(c[0], 1), round(c[1], 1), round(z1 + .8, 1))


def white_house(part, c, size, rot, level, wall, rise, doors=(), rows=(), tiled=False, stone=.9):
    """Kuća s makete: bijeli malter, kamena osnova, mali prozori, dvovodni krov (sljeme duž x)."""
    pts = rect(c, size, rot)
    op = {i: [] for i in range(4)}
    for s, h, w in rows:  # (strana, visina, broj prozora)
        length = size[s % 2]
        op[s] += [(length * (i + .5) / w, level + h, .62, .95, "win") for i in range(w)]
    for s, t in doors:
        op[s] = [o for o in op[s] if abs(o[0] - size[s % 2] * t) > 1 or o[1] > level + 2.6] + [(size[s % 2] * t, level + .05, 1.15, 2.15, "door")]
    part.ring("malter", pts, min(low(pts), level) - 1.5, level + wall, op, trim="greda", depth=.4, cell=1.2)
    big = rect(c, (size[0] + .16, size[1] + .16), rot)
    for i in range(4):  # kamena osnova, prekinuta na vratima
        a, b = Vector(big[i]), Vector(big[(i + 1) % 4])
        w = (b - a).length
        cut = [0] + [x for s, t in doors if s == i for x in (w * t - .75, w * t + .75)] + [w]
        for s0, s1 in zip(cut[::2], cut[1::2]):
            p, q = a + (b - a) * (s0 / w), a + (b - a) * (s1 / w)
            part.wall("kamen", p, q, min(low(pts), level) - 1.5, level + stone, cell=1.2)
            nr = Vector(((b - a).y, -(b - a).x)).normalized() * .1
            part.face("tesan", [(*p, level + stone), (*q, level + stone), (*(q - nr), level + stone + .06), (*(p - nr), level + stone + .06)])
    gabled(part, c, size, rot, level + wall, rise, tiled=tiled)


# Visine su izmjerene s fotografija makete (tools/build_1530_model.py i docs/REKONSTRUKCIJA-1530.md)
def cliff_tower(part):
    """Kula na istočnom kraju: četvrtasto tijelo, osmougaoni vrh s lučnim prozorima i istakama."""
    c, rot, w = (187, -78.3), math.radians(-13), 7.3
    pts = rect(c, (w, w), rot)
    foot, shelf_z, eave, tip = low(pts) - 3, -5.6, 2.5, 9.0
    slit = lambda z: [(w / 2, z, .2, 1.1, "slit")]
    part.ring("kamen", pts, foot, shelf_z, {0: slit(-9.5), 1: slit(-12) + slit(-8.4), 2: slit(-10.5), 3: [(w * .3, -10.4, 1.1, 2.1, "door")]}, trim="tesan", cell=1.1)
    part.quoins(pts, max(foot, -17.5), shelf_z)
    r = w / 2 / math.cos(math.pi / 8) * 1.02
    octo = circle(c, r, 8, rot + math.pi / 8)
    k = side(octo, 0)
    # Uglovi kvadrata prelaze u osmougao kosim kamenom.
    for i in range(4):
        q = pts[i]
        near = sorted(octo, key=lambda p: math.dist(p, q))[:2]
        a, b = near if (near[0][0] - q[0]) * (near[1][1] - q[1]) - (near[0][1] - q[1]) * (near[1][0] - q[0]) > 0 else near[::-1]
        part.face("tesan", [(*q, shelf_z), (*a, shelf_z + 1.5), (*b, shelf_z + 1.5)][::-1])
        part.face("tesan", [(*q, shelf_z), (*a, shelf_z + 1.5), (*b, shelf_z + 1.5)])
        for e, o in ((a, pts[i]), (b, pts[i])):
            part.face("kamen", [(*o, shelf_z), (*e, shelf_z), (*e, shelf_z + 1.5)])
    part.ring("kamen", octo, shelf_z, eave, {i: [(k / 2, -1.6, 1.15, 2.3, "win")] for i in range(8)}, trim="tesan", depth=.6, cell=1.1)
    part.quoins(octo, shelf_z + 1.5, eave - .05)
    for i in range(8):  # istake (mašikule) ispod svakog prozora
        a, b = Vector(octo[i]), Vector(octo[(i + 1) % 8])
        d = (b - a).normalized()
        nr = Vector((d.y, -d.x))
        m, ang = (a + b) / 2, math.atan2(d.y, d.x)
        bw = k * .8
        part.box("kamen", (*(m + nr * .3), -4.4), (bw, .72, 2.0), ang)
        part.box("tesan", (*(m + nr * .32), -2.42), (bw + .14, .86, .13), ang)
        part.box("tesan", (*(m + nr * .32), -4.5), (bw + .1, .8, .12), ang)
        for s in (-.36, 0, .36):
            for j in range(3):
                part.box("tesan", (*(m + d * bw * s + nr * (.08 + j * .17)), -5.35 + j * .29), (.3, .36, .3), ang)
        part.face("mrak", [(*(m + nr * .672 + d * u), v) for u, v in ((-.08, -3.8), (.08, -3.8), (.08, -3.0), (-.08, -3.0))])
    part.ring("tesan", circle(c, r + .1, 8, rot + math.pi / 8), eave - .28, eave, cell=9)
    part.finial(part.roof(octo, eave, tip - eave, over=.6, flare=.12, split=FULL, mat="sindra"), 1.0)


def mid_tower(part):
    """Četvrtasta kula u sjevernom zidu (OSM Kula 4): po tri prozorčića pod strehom i strm krov."""
    c, rot, size = (131.1, -57.6), math.radians(-12), (6.9, 6.7)
    pts = rect(c, size, rot)
    foot, eave, tip = low(pts) - 4, 4.7, 11.0
    op = {i: [(size[i % 2] * t, eave - 1.45, .58, .8, "win") for t in (.24, .5, .76)] for i in range(4)}
    op[2] += [(size[0] * .5, -1.2, .2, 1.1, "slit"), (size[0] * .42, -8.6, .2, 1.1, "slit")]
    op[0] += [(size[0] * .5, -10.5, 1.15, 2.2, "door"), (size[0] * .5, -5, .2, 1.1, "slit")]
    op[1] += [(size[1] * .42, -1.8, .2, 1.1, "slit"), (size[1] * .75, -6.1, 1.0, 2.0, "door")]
    op[3] += [(size[1] * .55, -2.0, .2, 1.1, "slit"), (size[1] * .25, -6.4, 1.0, 2.0, "door")]
    part.ring("kamen", pts, foot, eave, op, trim="tesan", cell=1.1)
    part.quoins(pts, max(foot, -18), eave - .05)
    part.ring("tesan", shrink(pts, 1.03), eave - .26, eave, cell=9)
    part.finial(part.roof(pts, eave, tip - eave, over=.2, flare=.14, split=FULL, mat="sindra"), .9)


def octagon(part):
    """Osmougaona kula (OSM Kula 3): krunište s kojeg se diže okrugla kulica s kupastim krovom."""
    c = (70.4, -47.6)
    r = 9.6 / 2 / math.cos(math.pi / 8)
    pts = circle(c, r, 8, math.radians(5))
    foot, deck, crown = low(pts) - 3, 13.1, 15.0
    k = side(pts, 0)
    op = {i: [(k * .5, -1.2 + (i * 3 % 5) * 2.4, .2, 1.2, "slit")] for i in range(8)}
    op[5].append((k * .5, 6.2, .8, 1.35, "win"))
    op[2].append((k * .5, 8.2, .8, 1.35, "win"))
    op[7] = [(k * .5, 2.0, 1.1, 2.1, "door")]
    part.ring("kamen", pts, foot, deck - .3, op, trim="tesan", cell=1.1)
    part.quoins(pts, max(foot, -7), deck + .85)
    tower_cap(part, pts, deck, .75, crown - deck)
    cup = circle(c, 2.35, 20)
    part.ring("kamen", cup, deck, 18.5, {i: [(.37, 17.0, .42, .7, "win")] for i in range(0, 20, 3) if i != 6} | {15: [(.37, deck, .7, 1.8, "door")]}, trim="tesan", depth=.4, cell=.9)
    part.ring("tesan", circle(c, 2.45, 20), 18.3, 18.5, cell=9)
    part.finial(part.roof(cup, 18.5, 6.3, over=.36, flare=.1, tip=.06, split=FULL, mat="sindra"), 1.1)


def lookout(part):
    """Okrugla kulica na vrhu stijene „doksat“."""
    c = (146.2, -88.4)
    cup = circle(c, 1.95, 18)
    part.ring("kamen", cup, 13.4, 21.2, {i: [(.34, 18.6 + (i % 2) * .5, .4, .75, "win")] for i in (1, 4, 7, 10, 13, 16)} | {6: [(.34, 16.2, .7, 1.75, "door")]}, trim="tesan", depth=.4, cell=.9)
    part.ring("tesan", circle(c, 2.05, 18), 21.0, 21.2, cell=9)
    part.finial(part.roof(cup, 21.2, 2.9, over=.42, flare=-.32, split=FULL, mat="sindra"), .7)


def walls(part):
    """Bedemi donjeg i gornjeg dvorišta, po maketi; trasa po karti."""
    ne = (180.2, -65.8)
    front = [ne, (146, -58.4), (134.6, -55.4)]
    rampart(part, front, [-6.2, -5.4, -4.6], ends=(False, False))
    corner = (117.4, -48.4)
    rampart(part, [(127.9, -54.0), corner], [-4.8, -5.5], slits=4, ends=(False, False))
    a, b = Vector(corner), Vector((111.4, -53.9))
    gate(part, a, b)
    rampart(part, [b, (101, -54.9), (89.6, -52.2), (75.2, -45.4)], [-5.2, -3.6, -.6, 4.2], ends=(False, False))
    rampart(part, [(190.6, -75.6), ne], [-6.0, -6.2], ends=(False, False))
    part.quoins([ne, front[1], (190.6, -75.6)], -18, -7.4, only=(0,))
    # Južna strana: zid između stijena, prema OSM-u
    rampart(part, [(76.2, -51.4), (81, -58.2), (90.4, -64), (104, -65.6), (113.8, -64.7), (125.4, -70.5), (127.6, -80)], [2.6, 1.8, 1.6, .6, .2, -1.6, -2], slits=0)
    rampart(part, [(155, -83.6), (171.6, -84.6), (183, -84.4)], [-7.4, -7.6, -7.8], slits=0)
    # Zid koji se od osmougaone kule spušta niz ivicu procjepa
    rampart(part, [(70.2, -26.4), (66.9, -31.2), (65.3, -36.6), (66.4, -43.4)], [-12.4, -9.0, -3.6, 4.4], thick=1.1, crown=False, slits=0)


def gate(part, a, b):
    """Istureni ugao s ulazom. Na maketi put vodi pravo pod ovaj ugao; sama vrata se ne vide."""
    d = (b - a).normalized()
    nr = Vector((d.y, -d.x))
    length = (b - a).length
    base = P["levels"]["gate"] + .1
    top = -6.35
    part.wall("bedem", a, b, base - 3, top, [(length * .56, base, 2.3, 3.2, "gate"), (length * .56, base + 5.0, .2, 1.1, "slit")], depth=1.5, trim="tesan", cell=1.1)
    part.wall("bedem", b - nr * 2.0, a - nr * 2.0, base - 3, top - .95, [(length * .44, base + 2.6, 2.3, 3.0, "gate")], depth=.4, cell=1.1)
    for i in range(3):
        s0, s1 = length * (i + .1) / 3, length * (i + .9) / 3
        m = a + d * (s0 + s1) / 2 - nr * .28
        part.box("bedem", (*m, top), (s1 - s0, .55, .92), math.atan2(d.y, d.x))
        part.box("tesan", (*m, top + .88), (s1 - s0 + .08, .65, .1), math.atan2(d.y, d.x))
    p = [a, b, b - nr * 2.0, a - nr * 2.0]
    part.face("tesan", [(*q, top - .95) for q in p])
    part.face("tesan", [(*q, top - .95) for q in reversed(p)])
    part.quoins([a, b, (127.9, -54.0)], base - 2.2, top, only=(0,))
    m = a + d * length * .56
    for i in range(3):  # prag
        q = m + nr * (.45 + i * .75)
        part.box("tesan", (*q, base - .72 - i * .13), (3.2 + i * .15, .95, .72), math.atan2(d.y, d.x) + rnd.uniform(-.02, .02))
    for s in (-1, 1):
        q = m + d * s * 1.75 + nr * .2
        part.box("tesan", (*q, base - .4), (.5, .5, .95), math.atan2(d.y, d.x))


def stairs(part, a, b, z0, z1, width=1.5):
    """Kameno stepenište uz bedem."""
    a, b = Vector(a), Vector(b)
    n = max(3, round((z1 - z0) / .26))
    ang = math.atan2((b - a).y, (b - a).x)
    for i in range(n):
        q = a + (b - a) * ((i + .5) / n)
        top = z0 + (z1 - z0) * (i + 1) / n
        part.box("tesan" if i % 5 else "kamen", (*q, min(ground(*q) - .5, top - .4)), ((b - a).length / n + .03, width, top - min(ground(*q) - .5, top - .4)), ang)


def yard(part):
    """Dvorište donjeg grada: tri bijele kuće, niska prizemnica uz bedem i ono što uz njih ide."""
    lvl = -10.45
    r = math.radians(-13)
    # Kuća zabatom prema sjeveru, s dimnjakom na čelu
    white_house(part, (168.6, -75.6), (9.2, 7.6), r + math.pi / 2, lvl, 8.0, 2.3, doors=[(3, .72)], rows=[(1, 5.6, 2), (0, 5.4, 4), (2, 5.4, 4), (0, 2.1, 3)])
    v = lambda x, y, c=(168.6, -75.6): (c[0] + x * math.cos(r) - y * math.sin(r), c[1] + x * math.sin(r) + y * math.cos(r))
    dim = chimney(part, v(1.0, 5.0), lvl - 1, 1.5, (1.15, .8), r)
    # Kuća sljemenom uz bedem
    white_house(part, (156.6, -74.6), (12.4, 6.8), r, lvl, 5.9, 2.2, doors=[(2, .36)], rows=[(2, 3.8, 5), (0, 3.6, 5), (3, 3.6, 2)])
    w = lambda x, y: v(x, y, (156.6, -74.6))
    chimney(part, w(2.6, 3.8), lvl - 1, -.9, (1.0, .75), r)
    # Prizemnica prislonjena uz njih, s krovom na jednu vodu
    c = v(-5.6, 7.5)
    pts = rect(c, (15, 4.4), r)
    part.ring("malter", pts, lvl - 1.5, lvl + 2.3, {2: [(15 * (i + .5) / 6, lvl + 1.1, .5, .6, "win") for i in range(6) if i != 3] + [(8.2, lvl + .05, 1.15, 2.0, "door")]}, trim="greda", depth=.35, cell=1.2)
    at = lambda x, y, z: Vector((c[0] + x * math.cos(r) - y * math.sin(r), c[1] + x * math.sin(r) + y * math.cos(r), z))
    slab(part, at(7.9, 2.7, lvl + 2.25), at(-7.9, 2.7, lvl + 2.25), at(-7.9, -2.6, lvl + 4.0), at(7.9, -2.6, lvl + 4.0))
    for s in (-1, 1):
        part.face("malter", [at(s * 7.5, -2.2, lvl + 2.3), at(s * 7.5, 2.2, lvl + 2.3), at(s * 7.5, -2.2, lvl + 3.75)])
    # Zapadna kuća, iza četvrtaste kule
    q = math.radians(-9)
    white_house(part, (139.6, -71.8), (11.8, 7.2), q, lvl, 5.7, 3.4, doors=[(1, .5), (2, .2)], rows=[(2, 3.9, 5), (0, 3.8, 5), (1, 6.0, 1), (3, 3.8, 2)])
    chimney(part, (142.4, -72.2), lvl + 7, lvl + 10.3, (.85, .7), q)
    stairs(part, (150, -61.8), (155.5, -63.1), lvl, -7.6)
    stairs(part, (112.6, -58.2), (107.4, -58.6), -10.2, -6.6, 1.4)
    well(part, (150.4, -67.2))
    for x, y in ((162.0, -69.6), (162.9, -69.9), (147.6, -69.2), (133.2, -66.6), (134.1, -66.8)):
        barrel(part, x, y, ground(x, y) - .04)
    cart(part, (125.2, -61.6), -.5)
    for lay in range(5):  # naslagana drva
        for k in range(12):
            s = Vector((174.4 + k * .23, -71.2 - k * .05))
            part.beam((s.x, s.y - .45, ground(*s) + .1 + lay * .2), (s.x, s.y + .45, ground(*s) + .1 + lay * .2), .19)
    return dim


def tabor(part):
    """Tabor po maketi: tri četvrtaste kule, bedem i tri zgrade u dvorištu."""
    rampart(part, [(13.2, -8.0), (13.6, 4.4), (10.2, 11.4)], [9.7, 8.2, 8.4], slits=4, ends=(False, False))
    rampart(part, [(5.0, 15.6), (-2.2, 14.6), (-11.4, 13.4), (-19.6, 11.2), (-27.4, 10.4), (-31, 8.6)], [8.7, 8.7, 8.9, 10.0, 11.4, 12.6], slits=5, ends=(False, False))
    rampart(part, [(-33.6, 1.4), (-25, -4.3), (-14.6, -13)], [12.8, 12.4, 12.1], slits=0, ends=(False, True))
    rampart(part, [(-14.6, -13), (8.6, -13.6)], [8.9, 9.4], slits=0, ends=(False, False))
    # Ulaz pored istočne kule
    x, z = 13.62, ground(16.2, -4.9) + .1
    part.face("vrata", [(x + .06, -5.5, z), (x + .06, -4.3, z), (x + .06, -4.3, z + 2.2), (x + .06, -5.5, z + 2.2)])
    for y in (-5.62, -4.18):
        part.box("tesan", (x, y, z - .3), (.34, .26, 2.65), 0)
    part.box("tesan", (x, -4.9, z + 2.2), (.36, 1.9, .34), 0)
    for i in range(2):
        part.box("tesan", (x + .55 + i * .6, -4.9, z - .62 - i * .14), (.75, 2.0, .6), 0)

    def tower(c, size, rot, eave, tip, doors=()):
        pts = rect(c, (size, size), math.radians(rot))
        foot = low(pts) - 3
        op = {i: [(size / 2, eave - 2.0, .5, .75, "win"), (size * .55, eave - 6.5 - (i % 2) * 2, .2, 1.1, "slit")] for i in range(4)}
        for i, z0 in doors:
            op[i] = [op[i][0], (size / 2, z0, 1.05, 2.05, "door")]
        part.ring("kamen", pts, foot, eave, op, trim="tesan", cell=1.1)
        part.quoins(pts, foot + 2, eave - .05)
        part.ring("tesan", shrink(pts, 1.025), eave - .22, eave, cell=9)
        tiles(part, pts, eave, tip - eave)
    tower((12.4, -11.8), 6.0, 47, 15.6, 18.0, [(2, .7)])
    tower((8.2, 13.0), 6.7, 15, 13.4, 16.8, [(0, 1.2)])
    tower((-34.2, 5.4), 6.0, 31, 16.2, 18.7, [(0, .4)])
    # Zgrade u dvorištu
    c, q = (3.2, 0.2), math.radians(12)
    pts, lvl = rect(c, (6.8, 6.6), q), ground(*c)
    part.ring("malter", pts, lvl - 1.5, lvl + 4.4, {0: [(1.9, lvl + .05, 1.1, 2.1, "door"), (5.2, lvl + 2.4, .6, .9, "win")], 1: [(2, lvl + 2.4, .6, .9, "win"), (5, lvl + 2.4, .6, .9, "win")],
                                                        2: [(2, lvl + 2.4, .6, .9, "win"), (5.4, lvl + 2.4, .6, .9, "win")], 3: [(3.5, lvl + 2.4, .6, .9, "win")]}, trim="greda", depth=.4, cell=1.2)
    tiles(part, pts, lvl + 4.4, 3.5, .5)
    white_house(part, (2.4, -7.6), (8.4, 4.6), math.radians(3), ground(2.4, -7.6), 3.3, 1.5, doors=[(2, .4)], rows=[(2, 1.5, 3), (1, 1.6, 1)], tiled=True, stone=.6)
    # Dugačka niska zgrada uz visoki južni zid
    white_house(part, (-17.4, -5.4), (13.0, 4.4), math.radians(-41), ground(-17.4, -5.4), 3.2, 1.5, doors=[(2, .5)], rows=[(2, 1.5, 5)], tiled=True, stone=.6)
    well(part, (-9.6, 5.6))
    for x, y in ((8.4, 5.2), (9.2, 4.9), (-3.6, -3.6)):
        barrel(part, x, y, ground(x, y) - .04)


def rocks(name, blobs, voxel, target, k=1.0, points=22):
    """Stijena kao pravo tijelo: uglasti blokovi spojeni u jednu masu, pa razlomljeni istim reljefom kao teren."""
    import bmesh
    r2 = random.Random(len(blobs) * 31 + 5)
    bm = bmesh.new()
    for x, y, z, a, b, c in blobs:
        parts = [(0, 0, 0, 1.0)] if points < 20 else [(0, 0, 0, .97)] + [(r2.uniform(-.42, .42), r2.uniform(-.42, .42), r2.uniform(-.5, .32), r2.uniform(.5, .72)) for _ in range(5)]
        for dx, dy, dz, f in parts:
            vs = []
            for i in range(points):  # tačke na sferi, malo pomjerene; konveksni omotač daje ravne plohe
                u = 1 - 2 * (i + .5) / points
                t = i * 2.39996 + r2.uniform(-.5, .5)
                q, g = math.sqrt(1 - u * u), f * r2.uniform(.88, 1.12)
                vs.append(bm.verts.new((x + a * (dx + q * math.cos(t) * g), y + b * (dy + q * math.sin(t) * g), z + c * (dz + u * g))))
            res = bmesh.ops.convex_hull(bm, input=vs)
            bmesh.ops.delete(bm, geom=list({v for v in res["geom_interior"] + res["geom_unused"] if isinstance(v, bmesh.types.BMVert)}), context="VERTS")
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)

    def apply(kind, **kw):
        m = ob.modifiers.new("m", kind)
        for a, b in kw.items():
            setattr(m, a, b)
        bpy.ops.object.modifier_apply(modifier=m.name)
    apply("REMESH", mode="VOXEL", voxel_size=voxel)
    n = len(ob.data.vertices)
    co, no = np.empty(n * 3, "f4"), np.empty(n * 3, "f4")
    ob.data.vertices.foreach_get("co", co)
    ob.data.vertex_normals.foreach_get("vector", no)
    co, no = co.reshape(-1, 3), no.reshape(-1, 3)
    d, _ = relief(co * (1, 1, .55), k)  # pukotine su više uspravne nego vodoravne
    ob.data.vertices.foreach_set("co", (co + no * (d * .62)[:, None]).ravel())
    ob.data.update()
    apply("REMESH", mode="VOXEL", voxel_size=voxel)
    if len(ob.data.polygons) * 2 > target:
        apply("DECIMATE", ratio=target / (len(ob.data.polygons) * 2))
    ob.data.materials.clear()
    ob.data.materials.append(bpy.data.materials.get("litica") or bpy.data.materials.new("litica"))
    ob.data.shade_smooth()
    ob.data.attributes.new("tone", "FLOAT", "POINT")
    n = len(ob.data.vertices)
    co = np.empty(n * 3, "f4")
    ob.data.vertices.foreach_get("co", co)
    ob.data.attributes["tone"].data.foreach_set("value", relief(co.reshape(-1, 3) * (1, 1, .55), k)[1])
    return ob


def crags():
    """„Doksat“ i druga stijena iza dvorišta, i gromade na padini."""
    out = [rocks("doksat", [(145.8, -88.8, 1.4, 6.4, 6.4, 16.4), (140.4, -89.2, -2, 7.6, 7.4, 14.8), (133.6, -88.2, -5, 7.8, 7.2, 12.8), (128, -86.8, -10, 5.4, 5.4, 9.4),
                            (140, -91, -20, 15, 9, 14), (150, -89.8, -12, 4.6, 5.4, 9)], .4 if FULL else .7, 46000 if FULL else 9000, .8),
           rocks("stijena2", [(95.0, -78.4, .4, 8.0, 7.2, 12.6), (102.8, -78.8, -2.4, 7.8, 7, 11.4), (111, -79, -5.2, 7.8, 6.4, 11), (102, -81, -18, 15, 8.5, 12)], .4 if FULL else .7, 34000 if FULL else 7000, .8)]
    r2 = random.Random(77)
    blobs, i = [], 0
    while len(blobs) < (90 if FULL else 45) and i < 4000:
        i += 1
        x, y = r2.uniform(-45, 205), r2.uniform(-60, 32)
        if min(math.dist((x, y), q[:2]) for q in L["path"] + L["staza"]) < 6:
            continue
        z = ground(x, y)
        s = math.hypot(ground(x + 2, y) - ground(x - 2, y), ground(x, y + 2) - ground(x, y - 2)) / 4
        if not .45 < s < 2.2 or z > -2 or z < -75:
            continue
        a = r2.uniform(.6, 2.6) ** 1.1
        blobs.append((x, y, z - a * .15, a * r2.uniform(.9, 1.5), a * r2.uniform(.9, 1.4), a * r2.uniform(.6, 1.05)))
    out.append(rocks("gromade", blobs, .3 if FULL else .5, 42000 if FULL else 9000, .42, 14))
    return out


def ljubica(part):
    """Kula Ljubica: na drvorezu niska utvrda bez krova na brdu desno."""
    c = (-108.6, 121.8)
    base = P["levels"]["ljubica"]
    pts = circle(c, 4.7, 16)
    part.ring("kamen", pts, low(pts) - 6, base + 9.5, {i: [(.9, base + 3 + (i % 2) * 2.6, .2, 1.1, "slit")] for i in range(1, 16, 3)}, trim="tesan")
    inner = circle(c, 3.4, 16)
    part.cap("tesan", pts, base + 8.2)
    part.ring("kamen", inner[::-1], base + 8.2, base + 9.5)
    crenels(part, pts + pts[:1], base + 9.4, .9, w=1, gap=.75, base=.3)
    curtain(part, [(-99, 111), (-93, 119), (-94, 131), (-103, 137), (-114, 135)], 3.2, 1.3, sink=5)


# ---------------------------------------------------------------- podgrađe
def house(part, c, size, floors, rot, kind, wood=False, level=None):
    pts = rect(c, size, rot)
    base = level if level is not None else max(ground(*c), sum(ground(*p) for p in pts) / 4)
    z = base
    a, b = size
    for f in range(floors):
        stone = f == 0 and not wood
        h = 2.9 if f == 0 else 2.7
        grow = 0 if f == 0 or floors > 2 else .35
        q = rect(c, (a + 2 * grow, b + 2 * grow), rot)
        op = {}
        for side in range(4):
            w = (a if side % 2 == 0 else b) + 2 * grow
            m = max(1, int(w / 2.7))
            spots = [w * (i + .5) / m for i in range(m)]
            op[side] = [(s, z + 1.05, .7, 1.0, "win") for s in spots if rnd.random() > .15]
            if f == 0:
                op[side] = [(s, z + 1.2, .45, .6, "win") for s in spots[1:]]
                if side in (0, 2):
                    op[side].append((spots[0], z + .02, 1.05, 2.05, "door"))
        mat = "daske" if wood else ("kamen" if stone or (floors > 2 and f < 2) else "malter")
        part.ring(mat, q, z - (4 if f == 0 else 0), z + h, op, trim="greda", depth=.3)
        if grow:
            part.face("daske", [(*p, z) for p in reversed(q)])
        if mat == "malter":  # drveni kostur
            for i in range(4):
                p0, p1 = Vector(q[i]), Vector(q[(i + 1) % 4])
                nr = Vector(((p1 - p0).y, -(p1 - p0).x)).normalized() * .03
                for zz in (z + .1, z + h - .1):
                    part.beam((*(p0 + nr), zz), (*(p1 + nr), zz), .2)
                m = max(2, round((p1 - p0).length / 1.9))
                for k in range(m + 1):
                    s = p0 + (p1 - p0) * (k / m) + nr
                    part.beam((*s, z), (*s, z + h), .17)
                for k, u in ((0, 1), (m, -1)):
                    s = p0 + (p1 - p0) * (k / m) + nr
                    t = p0 + (p1 - p0) * ((k + u * .85) / m) + nr
                    part.beam((*s, z + h - .15), (*t, z + .2), .13)
            for i in range(4):  # kapci
                p0, p1 = Vector(q[i]), Vector(q[(i + 1) % 4])
                d = (p1 - p0).normalized()
                nr = Vector((d.y, -d.x))
                for s, zz, w, hh, kindo in op[i]:
                    for sg in (-1, 1):
                        m = p0 + d * (s + sg * (w / 2 + .33)) + nr * .1
                        part.box("daske", (*m, zz), (.42, .05, hh), math.atan2(d.y, d.x) + sg * rnd.uniform(.05, .4))
        z += h
        size = (a + 2 * grow, b + 2 * grow)
    big = min(size)
    if kind == "hip":
        part.roof(rect(c, size, rot), z, big * .72, over=.7, flare=.08, ridge=max(.3, abs(size[0] - size[1]) + big * .12))
    else:
        part.gable(c, size, rot, z, big * .62, wallmat="daske")
    top = z + big * .7
    if not wood:
        u = Vector((math.cos(rot), math.sin(rot))) * size[0] * .22
        part.box("kamen", (c[0] + u.x, c[1] + u.y, z), (.8, .8, big * .72 + .7), rot)
        part.box("tesan", (c[0] + u.x, c[1] + u.y, z + big * .72 + .7), (1, 1, .16), rot)
        return (round(c[0] + u.x, 1), round(c[1] + u.y, 1), round(z + big * .72 + 1, 1))
    return (*c, top)


def church(part):
    """Crkva s tornjem, desno na drvorezu. Danas joj se tačno mjesto ne zna."""
    c, rot = L["pads"][2]["at"], math.radians(25)
    base = P["levels"]["church"]
    m = Matrix.Translation((*c, 0)) @ Matrix.Rotation(rot, 4, "Z")
    pts = rect(c, (14, 7.6), rot)
    side = [(s, base + 2.4, .75, 2.3, "win") for s in (2.4, 5.6, 8.8, 11.8)]
    part.ring("malter", pts, base - 4, base + 6.4, {0: side, 2: side}, trim="tesan")
    part.quoins(pts, base, base + 6.3)
    part.gable(c, (14, 7.6), rot, base + 6.4, 5.4, wallmat="malter")
    t = m @ Vector((-9.0, 0, 0))
    tp = rect((t.x, t.y), (4.9, 4.9), rot)
    part.ring("kamen", tp, base - 4, base + 13.5, {
        3: [(2.45, base, 1.4, 2.6, "gate"), (2.45, base + 6, .3, 1.3, "slit")],
        **{i: [(1.6, base + 10.3, .75, 1.9, "win"), (3.3, base + 10.3, .75, 1.9, "win")] for i in range(3)}}, trim="tesan")
    part.quoins(tp, base, base + 13.4)
    part.finial(part.roof(tp, base + 13.5, 7.5, over=.6, flare=.5), 2.0, cross=True)
    a = m @ Vector((7, 0, 0))
    ap = [m @ Vector((7 + 2.9 * math.sin(math.pi * i / 6), -2.9 * math.cos(math.pi * i / 6), 0)) for i in range(7)]
    part.ring("malter", [(p.x, p.y) for p in ap], base - 4, base + 4.6, {2: [(.75, base + 1.8, .5, 1.5, "win")], 4: [(.75, base + 1.8, .5, 1.5, "win")]}, trim="tesan")
    part.roof([(p.x, p.y) for p in ap], base + 4.6, 2.6, over=.4)
    for i in range(9):  # grobovi
        g = m @ Vector((rnd.uniform(-9, 9), rnd.choice((-1, 1)) * rnd.uniform(6, 9), 0))
        part.box("tesan", (g.x, g.y, ground(g.x, g.y) - .4), (.6, .16, 1.2 + rnd.random() * .4), rot + 1.57 + rnd.uniform(-.2, .2))


def well(part, c):
    z = ground(*c)
    pts = circle(c, 1.05, 12)
    part.ring("kamen", pts, z - 1.5, z + .9, cell=3)
    part.ring("kamen", circle(c, .75, 12)[::-1], z, z + .9, cell=3)
    for a, b, p, q in zip(pts, pts[1:] + pts[:1], circle(c, .75, 12), circle(c, .75, 12)[1:] + circle(c, .75, 12)[:1]):
        part.face("tesan", [(*a, z + .9), (*b, z + .9), (*q, z + .9), (*p, z + .9)])
    part.cap("mrak", circle(c, .75, 12), z + .3)
    for s in (-1, 1):
        part.beam((c[0] + s * 1.15, c[1], z - .3), (c[0] + s * 1.15, c[1], z + 2.6), .16)
    part.beam((c[0] - 1.3, c[1], z + 1.9), (c[0] + 1.3, c[1], z + 1.9), .16)
    part.gable(c, (2.6, 1.6), 0, z + 2.6, .9, over=.3)


def barrel(part, x, y, z, r=.36, h=.95):
    prof = [(0, .84), (.25, .97), (.5, 1), (.75, .97), (1, .84)]
    for (t0, k0), (t1, k1) in zip(prof, prof[1:]):
        a, b = circle((x, y), r * k0, 12), circle((x, y), r * k1, 12)
        for i in range(12):
            j = (i + 1) % 12
            part.face("daske", [(*a[i], z + h * t0), (*a[j], z + h * t0), (*b[j], z + h * t1), (*b[i], z + h * t1)],
                      [(i / 6, t0 / 2), ((i + 1) / 6, t0 / 2), ((i + 1) / 6, t1 / 2), (i / 6, t1 / 2)])
    part.cap("daske", circle((x, y), r * .84, 12), z + h * .97)
    for t in (.12, .82):
        ring = circle((x, y), r * .93, 12)
        for i in range(12):
            j = (i + 1) % 12
            part.face("gvozdje", [(*ring[i], z + h * t), (*ring[j], z + h * t), (*ring[j], z + h * t + .06), (*ring[i], z + h * t + .06)])


def wheel(part, c, r, rot):
    ax = Vector((math.cos(rot), math.sin(rot), 0))
    p = [Vector(c) + ax * math.cos(t) * r + Vector((0, 0, math.sin(t) * r)) for t in (2 * math.pi * i / 14 for i in range(14))]
    for i in range(14):
        part.beam(p[i], p[(i + 1) % 14], .09, .12)
        if i % 2 == 0:
            part.beam(c, p[i], .06)


def cart(part, c, rot):
    z = ground(*c)
    m = Matrix.Translation((*c, z)) @ Matrix.Rotation(rot, 4, "Z")
    for y in (-.6, .6):
        part.beam(m @ Vector((-1.6, y, .75)), m @ Vector((3.2, y * .8, .6)), .1)
        part.beam(m @ Vector((-1.6, y * 1.05, 1.3)), m @ Vector((1.5, y * 1.05, 1.3)), .08)
        for x in (-1.5, -.5, .5, 1.4):
            part.beam(m @ Vector((x, y, .75)), m @ Vector((x, y * 1.05, 1.35)), .06)
        wheel(part, m @ Vector((0, y * 1.35, .62)), .62, rot)
    part.box("daske", m @ Vector((-.05, 0, .8)), (3, 1.2, .06), rot)
    part.beam(m @ Vector((0, -.85, .62)), m @ Vector((0, .85, .62)), .12)


def fence(part, line, h=1.15, step=.42):
    """Pletena ograda (na drvorezu duž obale i uz put)."""
    for a, b in zip(line, line[1:]):
        a, b = Vector(a), Vector(b)
        k = max(1, round((b - a).length / step))
        ang = math.atan2((b - a).y, (b - a).x)
        prev = None
        for i in range(k + 1):
            p = a + (b - a) * (i / k)
            z = ground(*p)
            part.box("greda", (*p, z - .4), (.07, .07, h + .4 + rnd.uniform(0, .3)), ang + rnd.uniform(-.2, .2))
            if prev and i % 2 == 0:
                off = Vector((-(b - a).y, (b - a).x)).normalized() * .05
                for j, q in enumerate((.2, .42, .64, .86, 1.04)):
                    s = off * (1 if (i // 2 + j) % 2 else -1)
                    part.beam((*(prev[0] + s), prev[1] + q), (*(p - s), z + q), .05, .15)
            if i % 2 == 0:
                prev = (p, z)


def village(part):
    smoke = []
    for i, q in enumerate(L["houses"]):
        rot = math.radians(q["rot"])
        smoke.append(house(part, q["at"], q["size"], q["floors"], rot, q["kind"], level=P["levels"][f"house{i}"]))
        c = Vector(q["at"])
        d = Vector((math.cos(rot), math.sin(rot)))
        for k in range(rnd.randint(1, 3)):  # bačve uz zid
            p = c + d * (q["size"][0] / 2 + .6) + Vector((-d.y, d.x)) * (k * .85 - 1)
            barrel(part, p.x, p.y, ground(*p) - .05)
        if i % 2 == 0:  # složena drva
            p = c - d * (q["size"][0] / 2 + .55)
            for lay in range(4):
                for k in range(6):
                    s = p + Vector((-d.y, d.x)) * (k * .24 - .6)
                    part.beam((*(s - d * .4), ground(*p) + .1 + lay * .2), (*(s + d * .4), ground(*p) + .1 + lay * .2), .19)
    well(part, (131, 126))
    cart(part, (168, 141), .5)
    cart(part, (112, 152), 2.2)
    fence(part, [(108, 144), (113, 156), (126, 156)])
    fence(part, [(166, 160), (178, 164), (188, 172), (187, 182)])
    fence(part, [(132, 100), (150, 101), (158, 110)])
    fence(part, [(140, 168), (143, 188), (160, 190), (164, 180)])
    # Plot duž puta prema rijeci, kao na drvorezu
    fence(part, [(391, 180), (391, 205), (396, 235), (404, 275), (411, 305), (424, 340)], 1.3)
    fence(part, [(404, 232), (386, 212), (352, 203), (336, 183)])
    return smoke


# ---------------------------------------------------------------- logor
def lathe(part, mat, c, profile, n=24, uvs=1.0, wave=0.0):
    for (r0, z0), (r1, z1) in zip(profile, profile[1:]):
        for i in range(n):
            t0, t1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            f = lambda r, t: (c[0] + (r + wave * r * math.cos(t * n / 2)) * math.cos(t), c[1] + (r + wave * r * math.cos(t * n / 2)) * math.sin(t))
            m = mat[i % len(mat)] if isinstance(mat, (list, tuple)) else mat
            q = [(*f(r0, t0), z0), (*f(r0, t1), z0), (*f(r1, t1), z1), (*f(r1, t0), z1)]
            part.face(m, q)
            part.face(m, q[::-1])


def tent(part, c, r=3.4, h=2.5, peak=5.3, mats=("platno", "platno2"), door=None):
    """Okrugli šator sa zavjesom i valovitim rubom krova, kao na drvorezu."""
    z = ground(*c)
    n = 56 if FULL else 28
    per = n // 14
    for i in range(n):
        t0, t1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        mid = (t0 + t1) / 2
        ring = lambda t, k, up: (c[0] + math.cos(t) * k, c[1] + math.sin(t) * k, z + up)
        m = mats[(i // per) % 2]
        opened = door is not None and abs((mid - door + math.pi) % (2 * math.pi) - math.pi) < .32
        fold = lambda t: r * (1.065 + .035 * math.sin(t * 28) + .012 * math.sin(t * 45 + 1))
        sag = lambda t, k: k * (1 - .035 * math.sin(t * 7) ** 2 * min(1, k / r))  # platno uleže između konopaca
        if not opened:
            q = [ring(t0, fold(t0), -.15), ring(t1, fold(t1), -.15), ring(t1, r * .97, h), ring(t0, r * .97, h)]
            part.face(m, q)
            part.face("platnoin", q[::-1])
        # Krov, blago ugnut
        prof = [(r * 1.05, h), (r * .6, h + (peak - h) * .33), (r * .28, h + (peak - h) * .67), (.06, peak)]
        for (k0, z0), (k1, z1) in zip(prof, prof[1:]):
            q = [ring(t0, sag(t0, k0), z0), ring(t1, sag(t1, k0), z0), ring(t1, sag(t1, k1), z1), ring(t0, sag(t0, k1), z1)]
            part.face(m, q)
            part.face("platnoin", q[::-1])
        drop = lambda t: h - .2 - .32 * abs(math.sin(t * 7))  # valovit rub, po jedan luk na svako polje
        q = [ring(t0, r * 1.07, drop(t0)), ring(t1, r * 1.07, drop(t1)), ring(t1, sag(t1, r * 1.05), h + .02), ring(t0, sag(t0, r * 1.05), h + .02)]
        part.face(mats[(i // per + 1) % 2], q)
        part.face("platnoin", q[::-1])
        if i % (n // 7) == 0:
            part.beam(ring(t0, r, h - .1), (*ring(t0, r + 1.7, 0)[:2], ground(*ring(t0, r + 1.7, 0)[:2]) + .05), .025)
            part.box("greda", (*ring(t0, r + 1.7, 0)[:2], ground(*ring(t0, r + 1.7, 0)[:2]) - .2), (.06, .06, .5))
    if door is not None:  # zavjese povučene u stranu
        for s in (-1, 1):
            t = door + s * .36
            for j in range(4):
                a, b = t - s * j * .035, t - s * (j + 1) * .035
                k = lambda u: r * (1.0 + .06 * (u % 2))
                q = [(c[0] + math.cos(a) * k(j) * 1.05, c[1] + math.sin(a) * k(j) * 1.05, z), (c[0] + math.cos(b) * k(j + 1) * 1.05, c[1] + math.sin(b) * k(j + 1) * 1.05, z),
                     (c[0] + math.cos(b - s * .07) * r, c[1] + math.sin(b - s * .07) * r, z + h), (c[0] + math.cos(a) * r, c[1] + math.sin(a) * r, z + h)]
                part.face(mats[0], q)
                part.face(mats[0], q[::-1])
    part.beam((*c, z), (*c, z + peak + .9), .1)
    part.flag((*c, z + peak - .1), 1.3, (.95, .4), 2.6, "crvena")


def body(name, bones, mats, at, rot, scale=1.0):
    """Figura iz niza kapsula {materijal: [(a, ra, b, rb), ...]} — glatke, zaobljene forme."""
    part = Part(name)
    m = Matrix.Translation(at) @ Matrix.Rotation(rot, 4, "Z") @ Matrix.Scale(scale, 4)
    for mat, items in bones.items():
        for a, ra, b, rb in items:
            a, b = Vector(a), Vector(b)
            d = b - a
            x = d.normalized() if d.length > 1e-5 else Vector((0, 0, 1))
            u = x.orthogonal().normalized()
            v = x.cross(u)
            rings = []
            for k in range(4):
                t = math.pi / 2 * k / 3.0
                rings.append((a - x * ra * math.cos(t), ra * math.sin(t)))
            for k in range(4):
                t = math.pi / 2 * k / 3.0
                rings.append((b + x * rb * math.sin(t), rb * math.cos(t)))
            n = 12
            pts = [[m @ (c + (u * math.cos(2 * math.pi * i / n) + v * math.sin(2 * math.pi * i / n)) * max(r, 1e-3)) for i in range(n)] for c, r in rings]
            for p, q in zip(pts, pts[1:]):
                for i in range(n):
                    j = (i + 1) % n
                    part.face(mats.get(mat, mat), [p[i], p[j], q[j], q[i]], [(0, 0), (.1, 0), (.1, .1), (0, .1)])
    return part


WHOLE = {"pero", "gvozdje", "mrak"}  # sitno ostaje kakvo jeste, ostalo se stapa u glatko tijelo


def sculpt(name, bones, mats, at, rot, voxel, budget):
    """Kapsule stopljene u jedno tijelo: zglobovi se zaoble, a na odjeći nastanu nabori."""
    out = []
    for mat, items in bones.items():
        ob = to_blender(body(name, {mat: items}, mats, at, rot))[0]
        out.append(ob)
        if mat in WHOLE:
            ob.data.shade_smooth()
            continue
        slot = ob.data.materials[0]

        def apply(kind, **kw):
            m = ob.modifiers.new("m", kind)
            for a, b in kw.items():
                setattr(m, a, b)
            bpy.ops.object.modifier_apply(modifier=m.name)
        bpy.context.view_layer.objects.active = ob
        apply("REMESH", mode="VOXEL", voxel_size=voxel)
        apply("SMOOTH", factor=.5, iterations=5)
        if mat in ("prsluk", "hlace", "kosulja") and FULL:
            n = len(ob.data.vertices)
            co, no = np.empty(n * 3, "f4"), np.empty(n * 3, "f4")
            ob.data.vertices.foreach_get("co", co)
            ob.data.vertex_normals.foreach_get("vector", no)
            co, no = co.reshape(-1, 3), no.reshape(-1, 3)
            around = np.arctan2(no[:, 1], no[:, 0])
            rib = np.sin(around * (9 if mat == "hlace" else 7) + co[:, 2] * 6)  # prorezani rukavi i pumparice
            crease = np.sin(co[:, 2] * 85 + 3 * np.sin(co[:, 0] * 21) + 3 * np.cos(co[:, 1] * 19))
            d = (rib * .0075 + crease * .0025) * np.clip(1.2 - np.abs(no[:, 2]), 0, 1)
            ob.data.vertices.foreach_set("co", (co + no * d[:, None]).ravel())
            ob.data.update()
        limit = budget * (1 if mat in ("prsluk", "hlace", "koza", "konj", "konj2") else .5)
        count = sum(len(p.vertices) - 2 for p in ob.data.polygons)
        if count > limit:
            apply("DECIMATE", ratio=limit / count)
        ob.data.materials.clear()
        ob.data.materials.append(slot)
        ob.data.shade_smooth()
    return out


def man(at, rot, pose="stand", cloth=None, budget=1100):
    """Poslanik: beretka s perom, prorezani prsluk, pumparice, mač. x = naprijed, y = lijevo."""
    cloth = cloth or {}
    both = (1, -1)
    step = {1: .04, -1: -.06}
    around = lambda n: [2 * math.pi * k / n for k in range(n)]
    b = {"hlace": [((0, s * .09, .97), .13, (step[s] * .6, s * .125, .7), .128) for s in both] + [((step[s] * .7, s * .125, .7), .12, (step[s], s * .13, .57), .085) for s in both],
         "carape": [((step[s], s * .13, .56), .062, (step[s] - .025, s * .14, .4), .064) for s in both] + [((step[s] - .025, s * .14, .4), .062, (step[s] - .02, s * .155, .11), .04) for s in both],
         "cipele": [((step[s] - .05, s * .155, .05), .05, (step[s] + .06, s * .17, .045), .046) for s in both] + [((step[s] + .06, s * .17, .042), .045, (step[s] + .16, s * .185, .035), .048) for s in both],
         "prsluk": [((0, 0, 1.03), .148, (.005, 0, 1.14), .142), ((.01, .035, 1.2), .142, (.015, .06, 1.33), .135), ((.01, -.035, 1.2), .142, (.015, -.06, 1.33), .135),
                    *[((-.01, s * .1, 1.385), .085, (-.01, s * .2, 1.375), .092) for s in both],
                    *[((math.cos(t) * .11, math.sin(t) * .125, 1.0), .05, (math.cos(t) * .16, math.sin(t) * .18, .87), .04) for t in around(14)]],
         "koza": [((-.005, 0, 1.44), .058, (.015, 0, 1.55), .054), ((-.005, 0, 1.665), .09, (.035, 0, 1.67), .086), ((.045, 0, 1.6), .06, (.062, 0, 1.575), .045),
                  ((.115, 0, 1.665), .011, (.138, 0, 1.63), .015), ((.128, 0, 1.63), .013, (.118, 0, 1.622), .013), *[((-.0, s * .088, 1.655), .02, (-.005, s * .094, 1.635), .016) for s in both],
                  *[((.1, s * .035, 1.685), .014, (.095, s * .055, 1.683), .012) for s in both]],
         "brada": [((-.045, 0, 1.68), .088, (-.06, 0, 1.59), .072), *[((-.02, s * .078, 1.68), .034, (-.03, s * .078, 1.575), .03) for s in both], ((.07, 0, 1.56), .046, (.088, 0, 1.515), .026),
                   *[((.112, s * .012, 1.608), .013, (.095, s * .045, 1.592), .011) for s in both], *[((.05, s * .05, 1.6), .028, (.066, s * .03, 1.555), .03) for s in both]],
         "kapa": [((-.01, 0, 1.745), .092, (.0, -.01, 1.755), .09), *[((-.01 + math.cos(t) * .1, math.sin(t) * .115 - .015, 1.765 - math.sin(t) * .022), .034, (-.01 + math.cos(t + .5) * .1, math.sin(t + .5) * .115 - .015, 1.765 - math.sin(t + .5) * .022), .034) for t in around(13)]],
         "pero": [((-.04, -.1, 1.8), .018, (-.16, -.15, 1.92), .02), ((-.16, -.15, 1.92), .02, (-.31, -.17, 1.9), .006)],
         "gvozdje": [((.05, .2, 1.0), .014, (-.62, .36, .42), .008), ((.12, .13, 1.04), .012, (.03, .29, 1.0), .012), ((.075, .19, 1.02), .015, (.17, .17, 1.07), .013)],
         "mrak": [((.112, s * .034, 1.668), .009, (.114, s * .034, 1.668), .009) for s in both],
         "pojas": [((math.cos(t) * .112, math.sin(t) * .118, 1.035), .032, (math.cos(t + .5) * .112, math.sin(t + .5) * .118, 1.035), .032) for t in around(13)]}
    arms = {}
    if pose == "point":  # lijeva ruka ispružena prema tvrđavi, desna na boku
        arms[1] = ((.12, .5, 1.47), (.23, .78, 1.64), (.3, .93, 1.74))
        arms[-1] = ((-.12, -.42, 1.13), (.03, -.25, 1.03), (.1, -.17, 1.0))
    else:
        for s in both:
            arms[s] = ((-.02, s * .3, 1.1), (.18, s * .17, 1.0), (.24, s * .06, .985))
    for s, (elbow, wrist, tip) in arms.items():
        e, w, t = Vector(elbow), Vector(wrist), Vector(tip)
        b["prsluk"] += [((-.01, s * .215, 1.365), .086, tuple(e), .066), (tuple(e), .066, tuple(e.lerp(w, .35)), .056)]
        b.setdefault("kosulja", []).extend([(tuple(e.lerp(w, .3)), .048, tuple(e.lerp(w, .92)), .036), (tuple(e.lerp(w, .9)), .04, tuple(e.lerp(w, .97)), .042)])
        d = (t - w).normalized()
        side_ = d.cross(Vector((0, 0, 1))).normalized()
        b["koza"].append((tuple(w), .028, tuple(w + d * .07), .032))
        reach = (.17, .06, .05, .045) if pose == "point" and s == 1 else (.1, .105, .1, .085)
        for k, long in enumerate(reach):  # prsti; kod onoga koji pokazuje ispružen je samo kažiprst
            root = w + d * .08 + side_ * (.024 - k * .016)
            b["koza"].append((tuple(root), .0125, tuple(root + d * (long - .04) - Vector((0, 0, .012 if long < .08 else 0))), .0105))
        thumb = w + d * .03 + side_ * .03
        b["koza"].append((tuple(thumb), .014, tuple(thumb + d * .045 + side_ * .02), .011))
    b["kosulja"].extend([((math.cos(t) * .062 - .002, math.sin(t) * .062, 1.475), .02, (math.cos(t + .6) * .062 - .002, math.sin(t + .6) * .062, 1.475), .02) for t in around(11)])
    return sculpt("likovi", b, cloth, at, rot, .011 if FULL else .022, budget if FULL else budget * .45)


def horse(at, rot, coat="konj"):
    fore = [((x, y * .13, 1.0), .125, (x + k * .5, y * .15, .62), .062) for x, y, k in ((.45, 1, .05), (.4, -1, -.04))]
    fore += [((x + k * .5, y * .15, .62), .06, (x + k * .5, y * .15, .55), .058) for x, y, k in ((.45, 1, .05), (.4, -1, -.04))]
    fore += [((x + k * .5, y * .15, .54), .046, (x + k * .3, y * .15, .16), .038) for x, y, k in ((.45, 1, .05), (.4, -1, -.04))]
    fore += [((x + k * .3, y * .15, .16), .046, (x + k * .3 + .03, y * .15, .09), .048) for x, y, k in ((.45, 1, .05), (.4, -1, -.04))]
    hind = [((-.6, y * .13, 1.08), .2, (-.5 + k, y * .16, .76), .1) for y, k in ((1, 0), (-1, .05))]
    hind += [((-.5 + k, y * .16, .76), .092, (-.7 + k, y * .16, .5), .056) for y, k in ((1, 0), (-1, .05))]
    hind += [((-.7 + k, y * .16, .5), .052, (-.66 + k, y * .16, .16), .04) for y, k in ((1, 0), (-1, .05))]
    hind += [((-.66 + k, y * .16, .16), .046, (-.62 + k, y * .16, .09), .05) for y, k in ((1, 0), (-1, .05))]
    mane = [(.5 + .52 * t, 0, 1.42 + .5 * t) for t in (i / 9 for i in range(10))]
    b = {coat: [((-.5, 0, 1.12), .295, (.3, 0, 1.08), .285), ((-.62, .06, 1.2), .24, (-.62, -.06, 1.2), .24), ((.42, 0, 1.14), .26, (.52, 0, 1.18), .22),
                ((.52, 0, 1.24), .21, (.8, 0, 1.55), .14), ((.8, 0, 1.55), .14, (.98, 0, 1.76), .1), ((1.0, 0, 1.76), .1, (1.12, 0, 1.68), .098), ((1.12, 0, 1.67), .09, (1.3, 0, 1.5), .062),
                ((1.3, 0, 1.5), .062, (1.37, 0, 1.44), .055), *[((.98, y * .05, 1.84), .028, (.99, y * .06, 1.95), .01) for y in (1, -1)], *fore, *hind],
         "griva": [*[(m, .035, (m[0] - .02, .075, m[2] - .17), .018) for m in mane], ((.98, 0, 1.88), .035, (1.12, .01, 1.76), .015), ((-.84, 0, 1.28), .05, (-.96, 0, 1.05), .06), ((-.96, 0, 1.05), .065, (-1.0, 0, .5), .025),
                   *[((x, y * .15, .055), .054, (x + .02, y * .15, .03), .06) for x, y in ((.5, 1), (.41, -1))], *[((x, y * .16, .055), .054, (x + .02, y * .16, .03), .06) for x, y in ((-.6, 1), (-.55, -1))]],
         "crvena": [((-.28, y * .06, 1.2), .262, (.12, y * .06, 1.19), .26) for y in (1, -1)],
         "pojas": [((-.22, 0, 1.44), .07, (.06, 0, 1.43), .07), ((.08, 0, 1.46), .05, (.12, 0, 1.54), .045), ((-.28, .07, 1.47), .04, (-.28, -.07, 1.47), .04),
                   *[((-.05, y * .3, 1.3), .02, (-.03, y * .34, .82), .018) for y in (1, -1)], ((1.21, .075, 1.55), .014, (1.21, -.075, 1.55), .014), *[((1.2, y * .08, 1.58), .013, (1.05, y * .1, 1.76), .013) for y in (1, -1)]],
         "mrak": [((1.12, y * .088, 1.715), .017, (1.125, y * .088, 1.713), .017) for y in (1, -1)]}
    return sculpt("likovi", b, {}, at, rot, .02 if FULL else .036, 3200 if FULL else 1300)


def camp(parts):
    part = parts["logor"]
    # Glavni šator lijevo od pogleda, vrata prema rijeci
    tent(part, (474.9, 293.5), 2.9, 2.35, 4.5, door=math.radians(112))
    tent(part, (482, 301), 2.6, 2.2, 4.4, ("platno", "crvena"))
    tent(part, (477, 312), 2.4, 2.1, 4.1, ("platno", "zelena"))
    tent(part, (486, 288), 2.4, 2.1, 4.1)
    g = lambda x, y: (x, y, ground(x, y) + .01)
    figures = []
    to_fort = math.atan2(-59 - 299.0, 131 - 471.8)
    for p in (man(g(471.8, 299.0), to_fort - .05, "point", {}, 3600),
              man(g(473.9, 296.2), math.radians(120), "stand", {"prsluk": "zelena", "hlace": "pojas", "kapa": "hlace"}, 3600),
              man(g(464.2, 298.0), 3.7, "stand", {"prsluk": "plava", "hlace": "pojas", "pero": "platno"}),
              man(g(461.0, 295.4), .8, "stand", {"prsluk": "pojas", "hlace": "plava"}),
              man(g(456.6, 294.6), 2.8, "stand", {"prsluk": "crvena", "hlace": "zelena"})):
        figures.extend(p)
    for x, y, r, k in ((452.6, 293.6, 1.9, "konj"), (453.6, 296.3, 2.1, "konj2"), (455.2, 298.8, 2.3, "konj")):
        figures.extend(horse(g(x, y), r, k))
    part.beam(Vector(g(450.8, 294.4)) + Vector((0, 0, 1)), Vector(g(453.4, 301.4)) + Vector((0, 0, 1)), .1)
    for x, y in ((450.8, 294.4), (452.1, 297.9), (453.4, 301.4)):
        part.beam(g(x, y), Vector(g(x, y)) + Vector((0, 0, 1.15)), .12)
    # Vatra s kotlom, sanduci, bačve, kola
    f = Vector(g(462.6, 296.8))
    for i in range(10):
        t = 2 * math.pi * i / 10
        part.box("tesan", f + Vector((math.cos(t) * .62, math.sin(t) * .62, -.1)), (.3, .24, .3), t)
    for i in range(6):
        t = math.pi * i / 3
        part.beam(f + Vector((math.cos(t) * .5, math.sin(t) * .5, .05)), f + Vector((-math.cos(t) * .08, -math.sin(t) * .08, .32)), .09)
    for i in range(3):
        t = 2 * math.pi * i / 3
        part.beam(f + Vector((math.cos(t) * .95, math.sin(t) * .95, 0)), f + Vector((0, 0, 1.9)), .05)
    lathe(part, "gvozdje", f, [(.02, f.z + .55), (.2, f.z + .6), (.28, f.z + .78), (.24, f.z + .95)], 14)
    for x, y, r in ((470.2, 294.0, .3), (469.6, 292.4, .9), (479.4, 305.6, .2)):
        z = ground(x, y)
        part.box("daske", (x, y, z), (1.05, .6, .55), r)
        part.box("daske", (x, y, z + .55), (1.1, .66, .12), r)
        for k in (-.35, .35):
            part.box("gvozdje", (x + math.cos(r) * k, y + math.sin(r) * k, z - .01), (.07, .68, .7), r)
    for x, y in ((479.2, 308.0), (480.1, 307.5), (479.9, 308.6)):
        barrel(part, x, y, ground(x, y))
    cart(part, (485, 294.5), 2.0)
    return [round(v, 2) for v in f], figures


def uneven(p, amount=.055):
    """Zid od lomljenog kamena nije ravan: isti pomak za istu tačku, pa spojevi ostaju zatvoreni."""
    x, y, z = p
    f = lambda a, b, c, k: math.sin(x * a + k) * math.sin(y * b + 2 * k) * math.cos(z * c + 3 * k)
    g = lambda k: (f(1.3, 1.1, .9, k) + .6 * f(2.9, 3.3, 2.3, k + 1)) * amount
    return (x + g(.7), y + g(2.9), z + g(5.1) * .35)


def add_layers(me, domain="CORNER"):
    for name in ("Col", "bake"):
        me.color_attributes.new(name, "FLOAT_COLOR", domain)


def to_blender(part):
    out = []
    for mat, (verts, faces, uvs) in part.mats.items():
        me = bpy.data.meshes.new(f"{part.name}_{mat}")
        me.from_pydata([uneven(p) for p in verts] if part.name in ("tvrdjava", "tabor", "ljubica") else verts, [], faces)
        layer = me.uv_layers.new(name="UVMap")
        # UV u [0, 1] radi kvantizacije; scene1530.js vraća razmjeru (UV_SCALE)
        layer.data.foreach_set("uv", [x / 256 + 0.5 for uv in uvs for x in uv])
        me.materials.append(bpy.data.materials.get(mat) or bpy.data.materials.new(mat))
        ob = bpy.data.objects.new(me.name, me)
        bpy.context.collection.objects.link(ob)
        bpy.context.view_layer.objects.active = ob
        for o in bpy.context.selected_objects:
            o.select_set(False)
        ob.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.remove_doubles(threshold=0.0008)
        bpy.ops.object.mode_set(mode="OBJECT")
        if part.name == "logor":
            bpy.ops.object.shade_smooth_by_angle(angle=.5)
        out.append(ob)
    return out


def grid_mesh(name, verts, cols, rows, keep=None):
    i = np.arange((rows - 1) * cols).reshape(rows - 1, cols)[:, :-1].ravel()
    faces = np.stack([i, i + cols, i + cols + 1, i + 1], 1)
    if keep is not None:
        faces = faces[keep(verts[faces].mean(1))]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts.tolist(), [], faces.tolist())
    me.shade_smooth()
    me.materials.append(bpy.data.materials.get("tlo") or bpy.data.materials.new("tlo"))
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob


def ground_meshes():
    """Tlo zasjenjuje model, a fina mreža uz to dobija i vlastito svjetlo."""
    fine = []
    for q, d in INSETS:
        e, n = np.meshgrid(q["west"] + np.arange(q["cols"]) * q["step"], q["north"] - np.arange(q["rows"]) * q["step"])
        fine.append(grid_mesh("tlo_" + q["name"], np.stack([e + d[..., 0] / 100, n + d[..., 2] / 100, d[..., 1] / 100], -1).reshape(-1, 3), q["cols"], q["rows"]))
    k = P["size"]
    e, n = np.meshgrid(P["west"] + np.arange(k) * P["step"], P["north"] - np.arange(k) * P["step"])

    def outside(c):
        ok = np.ones(len(c), bool)
        for q, _ in INSETS:
            w, h = (q["cols"] - 1) * q["step"], (q["rows"] - 1) * q["step"]
            ok &= ~((c[:, 0] > q["west"]) & (c[:, 0] < q["west"] + w) & (c[:, 1] < q["north"]) & (c[:, 1] > q["north"] - h))
        return ok
    return fine, grid_mesh("tlo_patch", np.stack([e, n, H], -1).reshape(-1, 3), k, k, outside)


ALBEDO = {"tlo": .24, "litica": .42, "kamen": .5, "bedem": .5, "tesan": .55, "malter": .72, "simla": .25, "sindra": .25, "crijep": .18, "mrak": .01, "sjena": .02, "platno": .7, "platno2": .5}
SUNS = {"jutro": (78, 19), "zalazak": (296, 15)}  # azimut i visina; isto kao LIGHT u scene1530.js


def read(ob, name="bake"):
    data = ob.data.color_attributes[name].data
    buf = np.empty(len(data) * 4, "f4")
    data.foreach_get("color", buf)
    return buf.reshape(-1, 4)


def bake_light(objects, terrain):
    """Svjetlo izračunato u Cyclesu, po vrhu: R zaklonjenost neba, G i B sunce odbijeno od kamena i tla (jutro, zalazak), A ton."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.use_denoising = False
    sc.world = sc.world or bpy.data.worlds.new("w")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0
    sc.world.light_settings.distance = 22
    sc.render.bake.target = "VERTEX_COLORS"
    for m in bpy.data.materials:
        m.use_nodes = True
        b = m.node_tree.nodes.get("Principled BSDF")
        b.inputs["Base Color"].default_value = (*[ALBEDO.get(m.name, .35)] * 3, 1)
        b.inputs["Roughness"].default_value = 1
        b.inputs["Specular IOR Level"].default_value = 0
    todo = objects + terrain
    for o in bpy.data.objects:
        o.select_set(o in todo)
    bpy.context.view_layer.objects.active = todo[0]
    for o in todo:
        add_layers(o.data, "POINT" if o in terrain else "CORNER")
        o.data.color_attributes.active_color_index = o.data.color_attributes.find("bake")
    result = {o: np.ones((len(read(o)), 4), "f4") for o in todo}
    sc.cycles.samples = 40
    bpy.ops.object.bake(type="AO")
    for o in todo:
        result[o][:, 0] = read(o)[:, 0]
    lamp = bpy.data.objects.new("sunce", bpy.data.lights.new("sunce", "SUN"))
    bpy.context.collection.objects.link(lamp)
    lamp.data.energy, lamp.data.angle = math.pi, .02
    sc.render.bake.use_pass_direct, sc.render.bake.use_pass_indirect, sc.render.bake.use_pass_color = False, True, False
    sc.cycles.samples, sc.cycles.diffuse_bounces = 48, 3
    for k, (az, el) in enumerate(SUNS.values()):
        a, h = math.radians(az), math.radians(el)
        lamp.rotation_euler = Vector((math.sin(a) * math.cos(h), math.cos(a) * math.cos(h), math.sin(h))).to_track_quat("Z", "Y").to_euler()
        bpy.context.view_layer.update()
        bpy.ops.object.bake(type="DIFFUSE")
        for o in todo:
            result[o][:, 1 + k] = np.sqrt(np.clip(read(o)[:, 0], 0, 1))
    bpy.data.objects.remove(lamp)
    return result


def calm(ob, values):
    """Prosjek po vrhu gdje su normale bliske: uklanja zrnatost, a ivice ostaju oštre."""
    me = ob.data
    vi = np.empty(len(me.loops), "i4")
    me.loops.foreach_get("vertex_index", vi)
    no = np.empty(len(me.loops) * 3, "f4")
    me.corner_normals.foreach_get("vector", no)
    key = vi.astype(np.int64) * 1000 + (np.round(no.reshape(-1, 3) * 2 + 2).astype(np.int64) @ [1, 7, 49])
    _, inv = np.unique(key, return_inverse=True)
    count = np.bincount(inv)
    return np.stack([np.bincount(inv, values[:, i])[inv] / count[inv] for i in range(values.shape[1])], 1)


def fill(ob, values, least=.13):
    """Vrh sakriven pod gredom ili okvirom nema svjetla, a zatamnio bi cijelu plohu oko sebe: uzima ga od vidljivih susjeda."""
    me = ob.data
    n = len(me.loops)
    start, total = np.empty(len(me.polygons), "i4"), np.empty(len(me.polygons), "i4")
    me.polygons.foreach_get("loop_start", start)
    me.polygons.foreach_get("loop_total", total)
    poly = np.repeat(np.arange(len(start)), total)
    order = np.argsort(np.repeat(start, total) + np.arange(n) - np.repeat(np.cumsum(total) - total, total))
    poly = poly[order]
    vi, no = np.empty(n, "i4"), np.empty(n * 3, "f4")
    me.loops.foreach_get("vertex_index", vi)
    me.corner_normals.foreach_get("vector", no)
    _, spot = np.unique(vi.astype(np.int64) * 1000 + (np.round(no.reshape(-1, 3) * 2 + 2).astype(np.int64) @ [1, 7, 49]), return_inverse=True)
    good = values[:, 0] >= least
    out = values.copy()
    for _ in range(4):
        if good.all():
            break
        for group in (poly, spot):
            w = np.bincount(group, good)
            mean = np.stack([np.bincount(group, out[:, i] * good) for i in range(3)], 1) / np.maximum(w, 1)[:, None]
            take = ~good & (w[group] > 0)
            out[take] = mean[group][take] * (.8 if group is poly else 1)
            good = good | take
    out[~good] = (.42, .12, .12)  # svi uglovi plohe su zaklonjeni, ali joj se sredina vidi
    return out


def main():
    args = [a for a in sys.argv[sys.argv.index("--") + 1:] if not a.startswith("--")]
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    names = ("tvrdjava", "tabor", "podgradje", "ljubica", "logor")
    parts = {n: Part(n) for n in names}
    f = parts["tvrdjava"]
    cliff_tower(f); mid_tower(f); octagon(f); lookout(f); walls(f)
    chimney_top = yard(f)
    tabor(parts["tabor"])
    ljubica(parts["ljubica"])
    smoke = village(parts["podgradje"])
    church(parts["podgradje"])
    fire, figures = camp(parts)

    objects = [o for p in parts.values() for o in to_blender(p)] + figures + crags()
    if "--brzo" not in sys.argv:  # brza provjera oblika, bez svjetla
        terrain, patch = ground_meshes()
        light = bake_light(objects, terrain)
        for (q, _), ob in zip(INSETS, terrain):
            v = light[ob][:, :3].reshape(q["rows"], q["cols"], 3)
            for _ in range(1):
                w = np.pad(v, ((1, 1), (1, 1), (0, 0)), "edge")
                v = v * .5 + (w[:-2, 1:-1] + w[2:, 1:-1] + w[1:-1, :-2] + w[1:-1, 2:]) * .125
            r, c = np.mgrid[0:q["rows"], 0:q["cols"]]
            rim = np.clip(np.minimum.reduce([r, c, q["rows"] - 1 - r, q["cols"] - 1 - c]) * q["step"] / 9, 0, 1)[..., None]
            v = np.array([.93, 0, 0]) * (1 - rim) + v * rim
            v = np.round(np.clip(v, 0, 1) * 255).astype("u1")
            if FULL:
                v.tofile(ROOT / f"public/data/svjetlo-{q['name']}.bin")
                v[::2, ::2].tofile(ROOT / f"public/data/svjetlo-{q['name']}-lako.bin")
        for ob in objects:
            v = light[ob]
            v[:, :3] = calm(ob, v[:, :3])
            if ob.data.materials[0].name not in ("mrak", "sjena"):
                v[:, :3] = fill(ob, v[:, :3])
            if ob.data.materials[0].name == "simla":  # svaka šindra svoj ton
                tone = np.random.default_rng(7).uniform(.58, 1.0, len(v) // 8 + 1)
                v[:, 3] = tone[np.arange(len(v)) // 8]
            if "tone" in ob.data.attributes:
                t, vi = np.empty(len(ob.data.vertices), "f4"), np.empty(len(ob.data.loops), "i4")
                ob.data.attributes["tone"].data.foreach_get("value", t)
                ob.data.loops.foreach_get("vertex_index", vi)
                v[:, 3] = t[vi]
                ob.data.attributes.remove(ob.data.attributes["tone"])
            ob.data.color_attributes["Col"].data.foreach_set("color", v.astype("f4").ravel())
            ob.data.color_attributes.remove(ob.data.color_attributes["bake"])
            ob.data.color_attributes.active_color_index = ob.data.color_attributes.render_color_index = 0
        for ob in (*terrain, patch):
            bpy.data.objects.remove(ob)

    tris = {}
    for o in objects:
        k = o.name.split("_")[0]
        tris[k] = tris.get(k, 0) + sum(len(p.vertices) - 2 for p in o.data.polygons)
    if len(args) > 1:
        bpy.ops.wm.save_as_mainfile(filepath=str(Path(args[1]).resolve()), compress=True)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=str(Path(args[0]).resolve()), export_format="GLB", export_yup=True, export_apply=True,
                              export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_animations=False)
    (ROOT / "public/data/oznake1530.json").write_text(json.dumps({"dim": [chimney_top, smoke[0], smoke[3], smoke[7], smoke[10]], "vatra": fire}), "utf8")
    print("TRIANGLES", sum(tris.values()), tris)


if __name__ == "__main__":
    main()
