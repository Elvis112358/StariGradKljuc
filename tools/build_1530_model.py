"""Gradi model tvrđave, podgrađa i logora 1530. u Blenderu.

  blender --background --factory-startup --python tools/build_1530_model.py -- izlaz.glb [izlaz.blend]

Koordinate: X = istok, Y = sjever, Z = visina iznad h0, u metrima (docs/GEODATA.md).
Tlocrti kula i bedema su iz OSM-a; oblik krovova i raspored iz drvoreza 1531; drvena
galerija po današnjoj obnovljenoj kuli. Sve visine su pretpostavka.
"""
import json
import math
import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parent.parent
L = json.loads((ROOT / "tools/layout_1530.json").read_text("utf8"))
OSM = json.loads((ROOT / "public/data/osm.json").read_text("utf8"))
P = json.loads((ROOT / "public/data/terrain1530.json").read_text("utf8"))
H = np.fromfile(ROOT / "public/data/terrain1530.bin", "<i2").reshape(P["size"], -1) * P["scale"]
rnd = random.Random(1530)
# Koliko metara pokriva jedna pločica teksture
METRES = {"kamen": 3.0, "sindra": 2.0, "daske": 2.0, "malter": 3.0}


def ground(e, n):
    c, r = (e - P["west"]) / P["step"], (P["north"] - n) / P["step"]
    c0, r0 = int(c), int(r)
    u, v = c - c0, r - r0
    a, b, d, f = H[r0, c0], H[r0, c0 + 1], H[r0 + 1, c0], H[r0 + 1, c0 + 1]
    return float((a * (1 - u) + b * u) * (1 - v) + (d * (1 - u) + f * u) * v)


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

    def roof(self, pts, z, height, over=0.7, flare=0.0, tip=0.12, course=0.36, ridge=0.0, mat="sindra"):
        """Krov u redovima šindre. flare > 0 daje konkavni (šiljati) profil kao na drvorezu.

        ridge: dužina sljemena duž duže ose za pravougaonu osnovu (četverovodni krov).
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
                lift = nrm * 0.07
                w, w2 = (b - a).length, (p - q).length
                o = rnd.random() * 7
                h = (q - a).length / 2
                # Red šindre se pri dnu odiže; vrh ulazi pod sljedeći red.
                self.face(mat, [a + lift, b + lift, p, q], [(o, 0.02), (o + w / 2, 0.02), (o + (w + w2) / 4, .02 + h), (o + (w - w2) / 4, .02 + h)])
                self.face("sjena", [a, b, b + lift, a + lift])
        base = level(0)
        self.face("daske", [base[i] for i in reversed(range(len(base)))])
        return Vector((c.x, c.y, z + height))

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

    def quoins(self, pts, z0, z1):
        """Tesani ugaoni kamen, naizmjenično dug i kratak."""
        n = len(pts)
        for i, p in enumerate(pts):
            p = Vector(p[:2])
            u = (Vector(pts[(i + 1) % n][:2]) - p).normalized()
            v = (Vector(pts[i - 1][:2]) - p).normalized()
            z, k = z0, i
            while z < z1 - .3:
                h = min(rnd.uniform(.38, .55), z1 - z)
                la, lb = (.85, .5) if k % 2 else (.5, .85)
                la, lb = la * rnd.uniform(.85, 1.1), lb * rnd.uniform(.85, 1.1)
                o = -(u + v).normalized() * .05
                base = [p + o, p + u * la + (-v) * .04, p + u * la + v * .05, p + v * .05 + u * .05, p + v * lb + u * .05, p + v * lb + (-u) * .04]
                g = .025
                for a, b in ((0, 1), (5, 0), (1, 2), (4, 5)):
                    self.face("tesan", [(*base[a], z + g), (*base[b], z + g), (*base[b], z + h - g), (*base[a], z + h - g)])
                for zz, order in ((z + h - g, (0, 1, 2, 3)), (z + h - g, (0, 3, 4, 5)), (z + g, (3, 2, 1, 0)), (z + g, (5, 4, 3, 0))):
                    self.face("tesan", [(*base[a], zz) for a in order])
                z += h
                k += 1

    def gallery(self, pts, z, out=1.15, height=2.7, closed=False):
        """Drvena galerija na konzolama oko vrha kule. Vraća vanjski obod i visinu krova."""
        c = Vector((sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)))
        n = len(pts)
        edges = [(Vector(pts[(i + 1) % n][:2]) - Vector(pts[i][:2])).normalized() for i in range(n)]
        normals = [Vector((d.y, -d.x)) for d in edges]
        ring = []
        for i in range(n):
            a, b = normals[i - 1], normals[i]
            ring.append(Vector(pts[i][:2]) + (a + b) * out / (1 + a.dot(b)))
        for i in range(n):
            p, q, d, nr = Vector(pts[i][:2]), Vector(pts[(i + 1) % n][:2]), edges[i], normals[i]
            count = max(2, round((q - p).length / .95))
            for k in range(count + 1):
                s = p + (q - p) * (k / count)
                self.beam((*(s - nr * .3), z - .13), (*(s + nr * (out + .18)), z - .13), .2, .24)
                self.beam((*(s - nr * .02), z - 1.25), (*(s + nr * out * .92), z - .24), .16)
            a, b = ring[i], ring[(i + 1) % n]
            self.face("daske", [(*p, z), (*a, z), (*b, z), (*q, z)][::-1])
            self.face("daske", [(*p, z - .02), (*a, z - .02), (*b, z - .02), (*q, z - .02)])
            self.beam((*a, z + .06), (*b, z + .06), .22)
            self.beam((*a, z + 1.12), (*b, z + 1.12), .16)
            self.beam((*a, z + height), (*b, z + height), .22)
            # Daščana ograda, pojedinačne daske nejednake visine
            w = (b - a).length
            m = int(w / .27)
            for k in range(m):
                s = a + (b - a) * ((k + .5) / m) + nr * .05
                self.box("daske", (*s, z - .28 + rnd.uniform(-.05, .05)), (w / m - .025, .05, 1.42), math.atan2(d.y, d.x))
            posts = max(2, round(w / 2.1))
            for k in range(posts):
                s = a + (b - a) * (k / posts)
                self.beam((*s, z - .1), (*s, z + height + .1), .2)
                if 0 < k:
                    for sg in (-1, 1):
                        self.beam((*(s + d * sg * .06), z + height - .75), (*(s + d * sg * .7), z + height - .05), .11)
            if closed:
                for k in range(m):
                    if (k // 4) % 3 != 1:
                        s = a + (b - a) * ((k + .5) / m)
                        self.box("daske", (*s, z + 1.1), (w / m - .02, .05, height - 1.05), math.atan2(d.y, d.x))
            # Unutrašnji zid iza galerije
            self.wall("daske", p, q, z, z + height, cell=3)
        return [tuple(v) for v in ring], z + height + .08


def rect(c, size, rot):
    ca, sa = math.cos(rot), math.sin(rot)
    return [(c[0] + x * ca - y * sa, c[1] + x * sa + y * ca) for x, y in
            ((-size[0] / 2, -size[1] / 2), (size[0] / 2, -size[1] / 2), (size[0] / 2, size[1] / 2), (-size[0] / 2, size[1] / 2))]


def circle(c, r, n=20, phase=0.0):
    return [(c[0] + r * math.cos(2 * math.pi * i / n + phase), c[1] + r * math.sin(2 * math.pi * i / n + phase)) for i in range(n)]


def low(pts):
    return min(ground(*p[:2]) for p in pts)


# ---------------------------------------------------------------- tvrđava
def main_keep(part):
    """Glavna kula u sredini drvoreza (OSM Kula 4): visoka, četvrtasta, strm krov."""
    base = -16.0
    pts = rect((131.4, -59.2), (9.4, 8.6), math.radians(-12))
    z0, top = low(pts) - 5, base + 21
    N = {2: [(3.0, base + 5, .22, 1.3, "slit"), (6.4, base + 9, .22, 1.3, "slit"), (4.7, base + 13.2, 1.0, 1.9, "win")],
         1: [(4.3, base + 7, .22, 1.3, "slit"), (4.3, base + 13.2, 1.0, 1.9, "win")],
         0: [(4.7, base + 4.2, 1.2, 2.3, "door"), (4.7, base + 13.2, 1.0, 1.9, "win")],
         3: [(4.3, base + 10, .22, 1.3, "slit"), (4.3, base + 15, .8, 1.4, "win")]}
    part.ring("kamen", pts, z0, top, N, trim="tesan")
    part.quoins(pts, base - 3, top - .1)
    # Kameni vijenac i red malih prozora pod krovom, kao na drvorezu
    c = Vector((131.4, -59.2))
    wide = [tuple(c + (Vector(p) - c) * 1.05) for p in pts]
    part.ring("tesan", wide, top - .02, top + .32, cell=9)
    part.cap("tesan", wide, top + .32)
    part.face("tesan", [(*p, top - .02) for p in reversed(wide)])
    opn = {i: [(1.4 + k * 1.55, top + 1.1, .7, 1.1, "win") for k in range(5)] for i in range(4)}
    part.ring("kamen", pts, top + .3, top + 3.1, opn, trim="tesan")
    tip = part.roof(pts, top + 3.1, 12.5, over=.9, flare=.12, ridge=1.6)
    part.finial(tip, 2.0)
    part.flag((tip.x + .7, tip.y, tip.z - .3), 4.2, mat="crvena")


def west_tower(part):
    """Današnja obnovljena velika kula (OSM Kula 1); krov i krst po drvorezu."""
    pts = [(-1.6, 6.2), (9.6, 9.5), (6.4, 20.2), (-4.8, 16.9)]
    base = -1.0
    z0, top = low(pts) - 4, base + 12.5
    part.ring("kamen", pts, z0, top, {
        0: [(3.4, base + .2, 1.5, 2.7, "door"), (8.2, base + 5, .2, 1.2, "slit"), (3.4, base + 9.3, .7, .9, "win")],
        1: [(3.2, base + 2.4, .2, 1.2, "slit"), (7.8, base + 4.6, .2, 1.2, "slit"), (5.6, base + 8.8, .8, 1.1, "win")],
        2: [(3.0, base + 3, .2, 1.2, "slit"), (5.9, base + 6.3, 1.5, 2.6, "win"), (9.2, base + 5, .2, 1.2, "slit")],
        3: [(4.0, base + 5, .2, 1.2, "slit"), (7.4, base + 8.8, .7, .9, "win")]}, trim="tesan")
    part.quoins(pts, base - 1.5, top - .1)
    ring, z = part.gallery(pts, top, 1.2, 2.6)
    tip = part.roof(ring, z, 11, over=.95, flare=.55)
    part.finial(tip, 2.6, cross=True)


def small_tower(part):
    """Mala kula u istom dvorištu (OSM Kula 2)."""
    pts = [(12.4, -16.0), (17.0, -11.0), (12.2, -7.3), (7.7, -12.6)]
    base = -1.0
    part.ring("kamen", pts, low(pts) - 5, base + 7.6, {
        2: [(2.9, base + .2, 1.1, 2.2, "door")], 1: [(3, base + 5, .5, .7, "win")],
        0: [(3.4, base + 4.6, .5, .7, "win")], 3: [(3, base + 4.6, .5, .7, "win")]}, trim="tesan")
    part.quoins(pts, base - 1, base + 7.5)
    part.finial(part.roof(pts, base + 7.6, 6.2, over=.8, flare=.25), 1.3)


def middle_tower(part):
    """Niska kula između (OSM Kula 3); na drvorezu niski konkavni krov i dva vitka stuba."""
    c = (70.4, -47.6)
    pts = circle(c, 5.0, 10)
    base = -11.0
    part.ring("kamen", pts, low(pts) - 5, base + 8.5, {i: [(1.5, base + 5.4, .5, .8, "win")] for i in range(0, 10, 2)}, trim="tesan")
    part.finial(part.roof(pts, base + 8.5, 6.5, over=.9, flare=.9), 1.6)
    for dx in (1.7, 3.1):
        part.box("kamen", (c[0] - dx, c[1] - .8, base + 9.5), (.75, .75, 6.2 + dx / 3))
        part.box("tesan", (c[0] - dx, c[1] - .8, base + 15.7 + dx / 3), (.95, .95, .25))


def east_tower(part):
    """Kula na ivici litice, lijevo na drvorezu: vrh je širi od tijela, krov konkavan."""
    c = (186.5, -75.8)
    base, r = -23.0, 5.0
    pts = circle(c, r, 18)
    top = base + 11.5
    part.ring("kamen", pts, low(pts) - 7, top, {i: [(.88, base + 4 + (i % 3) * 1.6, .2, 1.2, "slit")] for i in (1, 4, 7, 10, 13, 16)}, trim="tesan")
    # Kamene konzole i prošireni sprat
    for i in range(18):
        a = 2 * math.pi * i / 18
        for k in range(3):
            q = r + .12 + k * .3
            part.box("tesan", (c[0] + math.cos(a) * q, c[1] + math.sin(a) * q, top - 1.5 + k * .5), (.7, .36, .5), a)
    wide = circle(c, r + 1.0, 18)
    part.face("tesan", [(*p, top) for p in reversed(wide)])
    part.ring("malter", wide, top, top + 3.4, {i: [(1.05, top + 1.25, .75, 1.05, "win")] for i in range(0, 18, 2)}, trim="greda", depth=.35)
    for i, p in enumerate(wide):
        part.beam((*p, top), (*p, top + 3.4), .2)
        q = wide[(i + 1) % 18]
        for z in (top + .1, top + 3.3):
            part.beam((*p, z), (*q, z), .22)
    part.finial(part.roof(wide, top + 3.4, 11, over=.8, flare=1.15), 3.0)


def palas(part):
    """Palas uz glavnu kulu: dva reda prozora, četverovodni krov."""
    c, rot, size = (152.5, -66.2), math.radians(-14), (20, 9.6)
    base = -18.5
    pts = rect(c, size, rot)
    top = base + 9.6
    rows = [(s, z, .85, 1.5, "win") for z in (base + 2.3, base + 6.0) for s in (2.2, 4.9, 7.6, 12.2, 14.9, 17.6)]
    part.ring("kamen", pts, low(pts) - 6, top, {
        2: rows, 0: [(4, base + .2, 1.4, 2.6, "door")] + [(s, base + 6, .85, 1.5, "win") for s in (4, 8, 12, 16)],
        1: [(3, base + 6, .8, 1.4, "win"), (6.6, base + 6, .8, 1.4, "win")]}, trim="tesan")
    part.quoins(pts, base - 2, top)
    part.roof(pts, top, 6.0, over=.8, flare=.1, ridge=12)
    ch = Vector(c) + Vector((math.cos(rot), math.sin(rot))) * 5
    part.box("kamen", (ch.x, ch.y, top + 2), (1.3, 1.1, 6), rot)
    part.box("tesan", (ch.x, ch.y, top + 8), (1.6, 1.4, .3), rot)
    return (ch.x, ch.y, top + 8.6)


def bastion(part):
    """Isturena kapija s kruništem ispod glavne kule (lučni prolaz stoji i danas)."""
    c, rot = (128, -42), math.radians(-12)
    pts = rect(c, (17, 11), rot)
    base = -23.0
    top = base + 8.6
    part.ring("kamen", pts, low(pts) - 6, top, {
        2: [(8.5, base - .1, 3.0, 4.3, "gate"), (3.2, base + 5, .9, 1.4, "win"), (6.2, base + 5.4, .9, 1.4, "win"),
            (10.8, base + 5.4, .9, 1.4, "win"), (13.8, base + 5, .9, 1.4, "win")],
        1: [(5.5, base + 4.6, .9, 1.4, "win"), (3, base + 1.6, .2, 1.2, "slit")],
        3: [(5.5, base + 4.6, .9, 1.4, "win"), (8, base + 1.6, .2, 1.2, "slit")]}, trim="tesan", depth=1.3)
    part.quoins(pts, base - 2, top)
    part.cap("tesan", pts, top)
    crenels(part, pts + pts[:1], top, .75)
    # Mašikula nad kapijom
    g = Matrix.Translation((*c, 0)) @ Matrix.Rotation(rot, 4, "Z")
    for dx in (-1.6, -.55, .55, 1.6):
        p = g @ Vector((dx, 5.9, 0))
        part.box("tesan", (p.x, p.y, top - 1.5), (.35, 1.0, .5), rot)
    p = g @ Vector((0, 5.95, 0))
    part.box("kamen", (p.x, p.y, top - 1), (4.2, 1.1, 2.4), rot)
    # Kameni prilaz
    for i in range(7):
        q = g @ Vector((0, 6.4 + i * .8, 0))
        part.box("tesan", (q.x, q.y, base - 1.6 - i * .22), (4.6 + i * .15, .95, 1.6), rot + rnd.uniform(-.02, .02))


def crenels(part, line, z, thick, w=1.15, gap=.8, height=1.25, base=.65):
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
            part.box("kamen", (*p, zz(p) - .3), (step + .02, thick, base + .3), ang)
            part.box("kamen", (*p, zz(p) + base), (step - gap, thick, height), ang)
            part.box("tesan", (*p, zz(p) + base + height), (step - gap + .14, thick + .16, .14), ang)


def simplify(ring, tolerance):
    def rec(p):
        if len(p) < 3:
            return p
        a, b = Vector(p[0]), Vector(p[-1])
        d = b - a
        best, at = 0, 0
        for i in range(1, len(p) - 1):
            v = Vector(p[i]) - a
            t = max(0, min(1, v.dot(d) / max(d.dot(d), 1e-6)))
            q = (v - d * t).length
            if q > best:
                best, at = q, i
        return p[:1] + p[-1:] if best < tolerance else rec(p[:at + 1])[:-1] + rec(p[at:])
    half = max(range(len(ring)), key=lambda i: math.dist(ring[0], ring[i]))
    return rec(ring[:half + 1])[:-1] + rec(ring[half:])


def curtain(part, line, height, thick=1.7, crown=True, piece=5.0, sink=3.5):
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
            part.wall("kamen", p + nr - e, q + nr + e2, bot, top, [((q - p).length / 2, top - 2.2, .18, 1.0, "slit")] if (q - p).length > 3 else ())
            part.wall("kamen", q - nr + e2, p - nr - e, bot, top)
            for s, u in ((p - e, -1), (q + e2, 1)):
                f, g = s - nr * u, s + nr * u
                part.wall("kamen", f, g, bot, top, cell=4)
            part.face("tesan", [(*(p - e + nr), top), (*(q + e2 + nr), top), (*(q + e2 - nr), top), (*(p - e - nr), top)])
            if crown:
                crenels(part, [p + nr, q + nr], top, .55)


def walls(part):
    ring = [tuple(p) for p in OSM["walls"]["en"]]
    pts = simplify(ring, 4.0)
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:]))
    if area < 0:
        pts = pts[::-1]
    curtain(part, pts, 5.2)
    # Zid koji se od zapadne kule spušta ka podgrađu, desno na drvorezu
    curtain(part, [tuple(p) for p in L["descent"]], 4.2, 1.4)
    # Kapija uz zapadnu kulu (OSM Kapija)
    c, rot = (-14, 12.2), math.radians(16)
    pts = rect(c, (8.6, 4.2), rot)
    base = ground(*c)
    part.ring("kamen", pts, base - 5, base + 6.6, {0: [(4.3, base, 2.4, 3.3, "gate")], 2: [(4.3, base, 2.4, 3.3, "gate")]}, trim="tesan", depth=1.1)
    part.quoins(pts, base, base + 6.5)
    part.roof(pts, base + 6.6, 3.6, over=.7, ridge=4.6)


def yard(part):
    """Dvorište: spremišta uz bedem, bunar, sanduci."""
    for c, size, rot in (((-20, 3.5), (8, 4.5), -.55), ((36, -31), (9, 4.5), -.78), ((100, -61.5), (11, 4.5), -.16), ((171, -73), (8, 5), -.2)):
        house(part, c, size, 1, rot, "gable", wood=True)
    well(part, (24, -19))


def ljubica(part):
    """Kula Ljubica: na drvorezu niska utvrda bez krova na brdu desno."""
    c = (-108.6, 121.8)
    base = 60.0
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
    n = 28
    for i in range(n):
        t0, t1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        mid = (t0 + t1) / 2
        ring = lambda t, k, up: (c[0] + math.cos(t) * k, c[1] + math.sin(t) * k, z + up)
        m = mats[(i // 2) % 2]
        opened = door is not None and abs((mid - door + math.pi) % (2 * math.pi) - math.pi) < .32
        fold = lambda j: r * (1.1 if j % 2 else 1.03)
        if not opened:
            q = [ring(t0, fold(i), -.15), ring(t1, fold(i + 1), -.15), ring(t1, r * .97, h), ring(t0, r * .97, h)]
            part.face(m, q)
            part.face("platnoin", q[::-1])
        # Krov, blago ugnut
        prof = [(r * 1.05, h), (r * .6, h + (peak - h) * .33), (r * .28, h + (peak - h) * .67), (.06, peak)]
        for (k0, z0), (k1, z1) in zip(prof, prof[1:]):
            q = [ring(t0, k0, z0), ring(t1, k0, z0), ring(t1, k1, z1), ring(t0, k1, z1)]
            part.face(m, q)
            part.face("platnoin", q[::-1])
        q = [ring(t0, r * 1.06, h - .18), ring(mid, r * 1.09, h - .5), ring(t1, r * 1.06, h - .18), ring(t1, r * 1.05, h + .02), ring(t0, r * 1.05, h + .02)]
        part.face(mats[(i // 2 + 1) % 2], q)
        part.face("platnoin", q[::-1])
        if i % 4 == 0:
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


def man(at, rot, pose="stand", cloth=None):
    """Poslanik: beretka s perom, prorezani prsluk, pumparice, mač. x = naprijed, y = lijevo."""
    cloth = cloth or {}
    leg = lambda s, dx=0: [((0, s * .11, .95), .115, (dx, s * .14, .52), .085)]
    calf = lambda s, dx=0: [((dx, s * .14, .52), .078, (dx - .02, s * .16, .1), .05), ((dx - .02, s * .16, .06), .055, (dx + .17, s * .19, .045), .045)]
    b = {"hlace": leg(1, .03) + leg(-1, -.05) + [((0, .1, .92), .15, (0, .12, .74), .13), ((0, -.1, .92), .15, (-.03, -.12, .74), .13)],
         "carape": calf(1, .03) + calf(-1, -.05),
         "prsluk": [((0, 0, 1.0), .165, (0, 0, 1.22), .175), ((.01, .07, 1.3), .15, (.01, -.07, 1.3), .15), ((0, .19, 1.38), .095, (0, .27, 1.33), .1), ((0, -.19, 1.38), .095, (0, -.27, 1.33), .1)],
         "koza": [((.02, 0, 1.44), .06, (.03, 0, 1.54), .058), ((.03, 0, 1.6), .108, (.03, 0, 1.69), .108), ((.13, 0, 1.64), .018, (.14, 0, 1.62), .02)],
         "brada": [((.07, 0, 1.585), .062, (.09, 0, 1.53), .035)],
         "kapa": [((.0, .06, 1.79), .12, (.0, -.09, 1.8), .11), ((-.1, 0, 1.76), .1, (.11, 0, 1.76), .09)],
         "pero": [((-.05, -.1, 1.85), .025, (-.3, -.16, 1.95), .012)],
         "gvozdje": [((.05, .2, 1.0), .02, (-.62, .36, .42), .012), ((.13, .1, 1.03), .014, (.02, .28, 1.0), .014)],
         "pojas": [((0, .08, .99), .115, (0, -.08, .99), .115)]}
    if pose == "point":  # lijeva ruka ispružena prema tvrđavi, desna na boku
        b["prsluk"] += [((0, .27, 1.34), .09, (.12, .55, 1.47), .068), ((0, -.27, 1.33), .09, (-.1, -.44, 1.1), .068), ((-.1, -.44, 1.1), .06, (.06, -.22, 1.02), .05)]
        b["kosulja"] = [((.12, .55, 1.47), .055, (.24, .8, 1.66), .04)]
        b["koza"] += [((.255, .83, 1.685), .042, (.3, .92, 1.76), .015), ((.08, -.19, 1.0), .04, (.1, -.17, .98), .035)]
    else:
        b["prsluk"] += [((0, s * .27, 1.33), .09, (.02, s * .32, 1.08), .065) for s in (1, -1)]
        b["kosulja"] = [((.02, s * .32, 1.08), .055, (.2, s * .16, .98), .042) for s in (1, -1)]
        b["koza"] += [((.22, s * .13, .98), .04, (.26, s * .07, .97), .035) for s in (1, -1)]
    return body("lik", b, cloth, at, rot)


def horse(at, rot, coat="konj"):
    s = 1
    b = {coat: [((-.62, 0, 1.12), .31, (.45, 0, 1.12), .29), ((.5, 0, 1.2), .25, (.98, 0, 1.68), .14), ((.98, 0, 1.72), .13, (1.36, 0, 1.48), .075),
                *[((x, y * .16, .95), .13, (x + k, y * .17, .52), .065) for x, y, k in ((.45, 1, .03), (.4, -1, -.03), (-.68, 1, -.06), (-.62, -1, .02))],
                *[((x + k, y * .17, .52), .055, (x + k * .4, y * .17, .1), .045) for x, y, k in ((.45, 1, .03), (.4, -1, -.03), (-.68, 1, -.06), (-.62, -1, .02))],
                *[((.95, y * .07, 1.85), .035, (.95, y * .08, 1.95), .012) for y in (1, -1)]],
         "griva": [((.5, 0, 1.46), .055, (.92, 0, 1.87), .05), ((-.92, 0, 1.22), .06, (-1.05, 0, .55), .045),
                   *[((x, y * .17, .07), .055, (x + .03, y * .17, .035), .058) for x, y in ((.46, 1), (.39, -1), (-.7, 1), (-.61, -1))]],
         "crvena": [((-.2, .02, 1.33), .16, (.12, .02, 1.33), .15)]}
    return body("konj", b, {}, at, rot, s)


def camp(parts):
    part = parts["logor"]
    # Glavni šator lijevo od pogleda, vrata prema rijeci
    tent(part, (474.9, 293.5), 2.9, 2.35, 4.5, door=math.radians(112))
    tent(part, (482, 301), 2.6, 2.2, 4.4, ("platno", "crvena"))
    tent(part, (477, 312), 2.4, 2.1, 4.1, ("platno", "zelena"))
    tent(part, (486, 288), 2.4, 2.1, 4.1)
    g = lambda x, y: (x, y, ground(x, y) + .01)
    to_fort = math.atan2(-59 - 299.0, 131 - 471.8)
    for p in (man(g(471.8, 299.0), to_fort - .05, "point", {}),
              man(g(473.9, 296.2), math.radians(120), "stand", {"prsluk": "zelena", "hlace": "pojas", "kapa": "hlace"}),
              man(g(464.2, 298.0), 3.7, "stand", {"prsluk": "plava", "hlace": "pojas", "pero": "platno"}),
              man(g(461.0, 295.4), .8, "stand", {"prsluk": "pojas", "hlace": "plava"}),
              man(g(456.6, 294.6), 2.8, "stand", {"prsluk": "crvena", "hlace": "zelena"})):
        merge(parts["likovi"], p)
    for x, y, r, k in ((452.6, 293.6, 1.9, "konj"), (453.6, 296.3, 2.1, "konj2"), (455.2, 298.8, 2.3, "konj")):
        merge(parts["likovi"], horse(g(x, y), r, k))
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
    return [round(v, 2) for v in f]


def merge(dst, src):
    for mat, (v, f, uv) in src.mats.items():
        dv, df, du = dst.mats.setdefault(mat, ([], [], []))
        at = len(dv)
        dv.extend(v)
        df.extend(tuple(i + at for i in q) for q in f)
        du.extend(uv)


# ---------------------------------------------------------------- izlaz
ROUND = {"likovi"}


def to_blender(part):
    out = []
    for mat, (verts, faces, uvs) in part.mats.items():
        me = bpy.data.meshes.new(f"{part.name}_{mat}")
        me.from_pydata(verts, [], faces)
        layer = me.uv_layers.new(name="UVMap")
        # UV u [0, 1] radi kvantizacije; app.js vraća razmjeru (UV_SCALE)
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
        if part.name in ROUND:
            bpy.ops.object.shade_smooth()
        me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
        me.color_attributes.active_color_index = 0
        me.color_attributes.render_color_index = 0
        out.append(ob)
    return out


def ground_mesh():
    """Privremeno tlo, samo da zasjeni model pri računanju AO."""
    rows = [(r, c) for r in range(0, P["size"]) for c in range(0, P["size"])]
    verts = [(P["west"] + c * P["step"], P["north"] - r * P["step"], float(H[r, c])) for r, c in rows]
    k = P["size"]
    faces = [(r * k + c, (r + 1) * k + c, (r + 1) * k + c + 1, r * k + c + 1) for r in range(k - 1) for c in range(k - 1)]
    me = bpy.data.meshes.new("tlo")
    me.from_pydata(verts, [], faces)
    ob = bpy.data.objects.new("tlo", me)
    bpy.context.collection.objects.link(ob)
    return ob


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    names = ("tvrdjava", "podgradje", "ljubica", "logor", "likovi")
    parts = {n: Part(n) for n in names}
    f = parts["tvrdjava"]
    main_keep(f); west_tower(f); small_tower(f); middle_tower(f); east_tower(f)
    chimney = palas(f)
    bastion(f); walls(f); yard(f)
    ljubica(parts["ljubica"])
    smoke = village(parts["podgradje"])
    church(parts["podgradje"])
    fire = camp(parts)

    objects = [o for p in parts.values() for o in to_blender(p)]
    tlo = ground_mesh()
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 24
    sc.world = sc.world or bpy.data.worlds.new("w")
    sc.world.light_settings.distance = 6
    sc.render.bake.target = "VERTEX_COLORS"
    for o in bpy.data.objects:
        o.select_set(o in objects)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.bake(type="AO")
    bpy.data.objects.remove(tlo)
    # Ublaži AO: na velikim plohama jedan zaklonjen vrh inače zacrni cijelu plohu.
    for o in objects:
        col = o.data.color_attributes["Col"].data
        buf = np.empty(len(col) * 4, "f4")
        col.foreach_get("color", buf)
        buf = buf.reshape(-1, 4)
        buf[:, :3] = 0.42 + 0.58 * buf[:, :3]
        col.foreach_set("color", buf.ravel())

    tris = sum(len(p.vertices) - 2 for o in objects for p in o.data.polygons)
    if len(args) > 1:
        bpy.ops.wm.save_as_mainfile(filepath=str(Path(args[1]).resolve()), compress=True)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=str(Path(args[0]).resolve()), export_format="GLB", export_yup=True, export_apply=True,
                              export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_animations=False)
    (ROOT / "public/data/oznake1530.json").write_text(json.dumps({"dim": [chimney, smoke[0], smoke[3], smoke[7], smoke[10]], "vatra": fire}), "utf8")
    print("TRIANGLES", tris, "OBJECTS", len(objects))


main()
