"""Unutrašnjost tvrđave 1530. za hod kroz grad: prolaz ulazne kapije i tri glavne kule, sprat po sprat.

  blender -b --factory-startup -P tools/unutra_1530.py -- izlaz.blend [slika=proba.png]

Za unutrašnjost nema nijednog izvora: sve ovdje je pretpostavka (docs/REKONSTRUKCIJA-1530.md). Vanjski otvori, njihovo
mjesto i veličina uzimaju se iz build_1530_model.py, pa se soba uvijek slaže s onim što se vidi izvana.
Izlaz: .blend s predmetima `unutra_*` (materijali i UV kao u modelu) i svjetiljkama, i public/film/unutra/otvori.json:
okviri prolaza koje stranica izreže iz zidova i tla, mjesta vatri i portreta. Svjetlo zatim računa film.py s `peci=unutra`.
"""
import json
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_1530_model as B  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
rnd = random.Random(1463)
DEG = math.pi / 180
EDGE = .1  # koliko se dubine vanjskog otvora zamijeni uz njegovo zatvoreno dno: zidovi su neravni, pa granica nije oštra
RISE, TREAD = .245, .19  # najviša stepenica preko koje crtač prelazi (BODY.step u prohod.js) i dubina gazišta


# ---------- otvori iz modela ----------
def openings():
    """Svi otvori kula i kapije, kako ih model stvarno ureže."""
    rows, who, plain = [], [""], B.Part.wall

    def wall(self, mat, a, b, z0, z1, opens=(), depth=.55, **k):
        p, q = Vector((*a[:2], 0)), Vector((*b[:2], 0))
        x = (q - p).normalized()
        for s, z, w, h, kind in opens:
            rows.append(dict(ko=who[0], vrsta=kind, p=p + x * s, z=z, w=w, h=h, d=depth, u=Vector((-x.y, x.x, 0))))
        return plain(self, mat, a, b, z0, z1, opens, depth, **k)
    B.Part.wall = wall
    for name in ("cliff_tower", "mid_tower", "octagon", "walls"):
        who[0] = name
        getattr(B, name)(B.Part("proba"))
    B.Part.wall = plain
    return rows


OPEN = openings()
CUT, FIRES, PICTURE, ROOMS = [], [], [], []


def cut(p, u, half, ahead, behind, z0, z1, soil=False):
    """Okvir prolaza u obliku koji čita prohod.js: x, z, smjer unutra, pola širine, nazad, naprijed, dno, vrh, i da li se siječe tlo."""
    CUT.append([round(float(v), 3) for v in (p.x, -p.y, u.x, -u.y, half, behind, ahead, z0, z1)] + [int(soil)])


def room(q, x0, x1, half, z0, z1):
    """Gdje je posjetilac unutra: kamera tada priđe bliže, a obasja ga najbliža vatra."""
    c, d = q.at(0, 0), q.at(1, 0) - q.at(0, 0)
    ROOMS.append([round(float(v), 3) for v in (c.x, -c.y, d.x, -d.y, half, -x0, x1, z0, z1)])


def hollow(q, hx, hy, z0, z1):
    """Unutra ne smije viriti ništa od modela: neki bedemi završavaju u samoj kuli."""
    d = q.at(1, 0) - q.at(0, 0)
    cut(q.at(0, 0), d, hy, hx, hx, z0, z1)


class Room:
    """Mjesto s vlastitim osama: x i y u metrima od sredine, z je visina kao u modelu."""

    def __init__(self, part, c, turn=0.):
        self.p, self.turn, self.m = part, turn, Matrix.Translation((*c, 0)) @ Matrix.Rotation(turn, 4, "Z")

    def at(self, x, y, z=0.):
        return self.m @ Vector((x, y, z))

    def face(self, mat, pts, uv=None):
        self.p.face(mat, [self.at(*q) for q in pts], uv)

    def box(self, mat, lo, hi, turn=0., tilt=0.):
        """Kvadar od najmanjeg do najvećeg ugla; turn ga okreće oko vlastite sredine, tilt nagne oko vlastite ose x."""
        c = [(a + b) / 2 for a, b in zip(lo, hi)]
        m = self.m @ Matrix.Translation((c[0], c[1], lo[2])) @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Rotation(tilt, 4, "X")
        self.p.box(mat, None, [b - a for a, b in zip(lo, hi)], m=m)

    def beam(self, a, b, w=.12, h=None, mat="greda"):
        self.p.beam(self.at(*a), self.at(*b), w, h, mat)

    # ---------- zidovi ----------
    def wall(self, mat, a, b, z0, z1, opens=(), cell=1.1):
        """Lice zida prema sobi (soba je desno od smjera a→b) s kosim nišama do vanjskih otvora."""
        a, b = self.at(*a), self.at(*b)
        a.z = b.z = 0
        x = (b - a).normalized()
        L, out, up = (b - a).length, Vector((-x.y, x.x, 0)), Vector((0, 0, 1))
        at = lambda s, z, d=0.: a + x * s + out * d + up * z
        holes = []
        for o in opens:
            s, deep = (o["p"] - a).dot(x), (o["p"] - a).dot(out)
            if o["u"].dot(out) > -.99 or not 0 < s < L or not 0 < deep < 3 or o["z"] + o["h"] < z0 + .5 or o["z"] > z1 - .5:
                continue
            door, w = o["vrsta"] == "door", o["w"]
            wide = w + .06 if door else .68 if o["vrsta"] == "slit" else w + (.34 if w < .9 else .16)
            lo, hi = (o["z"], o["z"] + o["h"] + .04) if door else (o["z"] - .14, o["z"] + o["h"] + .1)
            l, r = max(.02, s - wide / 2), min(L - .02, s + wide / 2)
            holes.append(dict(l=l, r=r, lo=max(z0, lo), hi=min(z1 - .06, hi), ol=max(.02, s - w / 2 + .008), or_=min(L - .02, s + w / 2 - .008), olo=max(z0, o["z"] + .004), ohi=min(z1 - .06, o["z"] + o["h"] - .008), d=deep - o["d"] + EDGE + .02))
            cut(o["p"], o["u"], w / 2 + .1, o["d"] + .15, EDGE - o["d"], o["z"] - .1, o["z"] + o["h"] + .1)  # samo zatvoreno dno otvora
        ss, zs = self.split({0., L} | {h[k] for h in holes for k in ("l", "r")}, cell), self.split({z0, z1} | {h[k] for h in holes for k in ("lo", "hi")}, cell)
        for s0, s1 in zip(ss, ss[1:]):
            for q0, q1 in zip(zs, zs[1:]):
                m, n = (s0 + s1) / 2, (q0 + q1) / 2
                if not any(h["l"] < m < h["r"] and h["lo"] < n < h["hi"] for h in holes):
                    self.p.face(mat, [at(s0, q0), at(s1, q0), at(s1, q1), at(s0, q1)])
        for h in holes:
            i, o = [(h["l"], h["lo"]), (h["r"], h["lo"]), (h["r"], h["hi"]), (h["l"], h["hi"])], [(h["ol"], h["olo"]), (h["or_"], h["olo"]), (h["or_"], h["ohi"]), (h["ol"], h["ohi"])]
            for j in range(4):
                p, q, r, s = i[j], i[(j + 1) % 4], o[(j + 1) % 4], o[j]
                self.p.face("tesan" if j == 0 else mat, [at(*p), at(*q), at(*r, h["d"]), at(*s, h["d"])])
            t, m = .16, Matrix((x, out, up)).transposed().to_4x4()  # drvena nadvratna greda
            m.translation = at((h["l"] + h["r"]) / 2, h["hi"], .1)
            if h["hi"] + t < z1:
                self.p.box("greda", None, (h["r"] - h["l"] + .5, .24, t), m=m)

    @staticmethod
    def split(cuts, cell):
        cuts, out = sorted(cuts), []
        for p, q in zip(cuts, cuts[1:]):
            k = max(1, math.ceil((q - p) / cell - .01))
            out += [p + (q - p) * i / k for i in range(k)] if q - p > 1e-4 else []
        return out + [cuts[-1]]

    def walls(self, mat, pts, z0, z1, opens=()):
        """Zidovi oko sobe; pts ide suprotno od kazaljke na satu."""
        for i, p in enumerate(pts):
            self.wall(mat, pts[(i + 1) % len(pts)], p, z0, z1, opens)

    # ---------- podovi i stepenice ----------
    @staticmethod
    def chord(pts, axis, v):
        got = []
        for a, b in zip(pts, pts[1:] + pts[:1]):
            if (a[axis] - v) * (b[axis] - v) <= 0 and a[axis] != b[axis]:
                got.append(a[1 - axis] + (b[1 - axis] - a[1 - axis]) * (v - a[axis]) / (b[axis] - a[axis]))
        return (min(got), max(got)) if got else None

    def floor(self, pts, z, hole=None, along=0, joists=True, wide=.26):
        """Daske po osi `along`, ispod njih grede; hole = (x0, x1, y0, y1) je otvor za stepenice."""
        across = 1 - along
        lo, hi = min(p[across] for p in pts), max(p[across] for p in pts)
        h = None if hole is None else (hole[along * 2], hole[along * 2 + 1], hole[across * 2], hole[across * 2 + 1])
        put = lambda u, v: (u, v) if along == 0 else (v, u)

        def rest(u0, u1, v):
            if h and h[2] < v < h[3]:
                return [q for q in ((u0, min(u1, h[0])), (max(u0, h[1]), u1)) if q[1] - q[0] > .05]
            return [(u0, u1)]
        lines = self.split({lo, hi} | ({h[2], h[3]} if h else set()), wide)
        for v0, v1 in zip(lines, lines[1:]):
            ends = [c for c in (self.chord(pts, across, v0 + 1e-4), self.chord(pts, across, v1 - 1e-4)) if c]
            for u0, u1 in rest(min(c[0] for c in ends), max(c[1] for c in ends), (v0 + v1) / 2):
                joint = [u0, u1] if u1 - u0 < 2.6 else [u0, u0 + (u1 - u0) * rnd.uniform(.35, .65), u1]
                for a, b in zip(joint, joint[1:]):
                    d, o = rnd.uniform(-.004, .004), rnd.random()  # samo lice i naličje: bočne strane se ne vide
                    ring = [put(a + .001, v0 + .001), put(b - .001, v0 + .001), put(b - .001, v1 - .001), put(a + .001, v1 - .001)]
                    if along:
                        ring.reverse()
                    for t, order in ((z + d, ring), (z - .045 + d, ring[::-1])):
                        uv = [(o + (r[across] - v0) / 2, (r[along] - a) / 2) for r in order]
                        self.face("daske", [(*r, t) for r in order], uv)
        if not joists:
            return
        u0, u1 = min(p[along] for p in pts), max(p[along] for p in pts)
        n = max(2, round((u1 - u0) / .66))
        for i in range(n):
            u = u0 + (u1 - u0) * (i + .5) / n + rnd.uniform(-.03, .03)
            c = self.chord(pts, along, u)
            parts = [c]
            if h and h[0] - .1 < u < h[1] + .1:
                parts = [q for q in ((c[0], h[2] - .06), (h[3] + .06, c[1])) if q[1] - q[0] > .12]
            for a, b in parts:
                self.joist((*put(u, a), z - .15), (*put(u, b), z - .15), rnd.uniform(.15, .19), .2)
        if h:  # okvir otvora
            for v in (h[2] - .04, h[3] + .04):
                self.beam((*put(h[0] - .1, v), z - .15), (*put(h[1] + .1, v), z - .15), .1, .2)
            for u in (h[0] - .04, h[1] + .04):
                self.beam((*put(u, h[2]), z - .15), (*put(u, h[3]), z - .15), .1, .2)

    def joist(self, a, b, w, h):
        """Greda pod podom: gornja strana i čela se ne vide."""
        a, b = Vector(a), Vector(b)
        s = Vector((0, 0, 1)).cross((b - a).normalized()) * (w / 2)
        up, o, long = Vector((0, 0, h / 2)), rnd.random(), (b - a).length / 2
        for p, q, k in ((s - up, -s - up, w), (-s - up, -s + up, h), (s + up, s - up, h)):
            self.face("greda", [a + p, b + p, b + q, a + q], [(o, 0), (o, long), (o + k / 2, long), (o + k / 2, 0)])
            o += k / 2

    def flight(self, x, y, turn, z0, z1, width=.88, rail=0):
        """Drveno stepenište od (x, y) u smjeru `turn` (stepeni); vraća otvor koji treba spratu iznad. rail: 1 lijevo, -1 desno."""
        n = math.ceil((z1 - z0) / RISE)
        rise, t = (z1 - z0) / n, turn * DEG
        d, s = Vector((math.cos(t), math.sin(t))), Vector((-math.sin(t), math.cos(t)))
        o = Vector((x, y))
        for i in range(n - 1):
            c, top = o + d * (i + .5) * TREAD, z0 + (i + 1) * rise
            m = self.m @ Matrix.Translation((*c, top - .05)) @ Matrix.Rotation(t + rnd.uniform(-.008, .008), 4, "Z")
            self.p.box("daske", None, (TREAD + .05, width, .05), m=m)
        run = (n - 1) * TREAD
        for k in (-1, 1):
            a, b = o + s * k * (width / 2 + .02), o + d * run + s * k * (width / 2 + .02)
            self.beam((*a, z0 - .02), (*b, z1 - rise - .02), .055, .26)
            if k == rail:
                for i in range(4):
                    p = a + (b - a) * (i + .3) / 3.6
                    foot = z0 + (z1 - z0) * (i + .3) / 3.6
                    self.beam((*p, foot), (*p, foot + .95), .06)
                self.beam((*(a + (b - a) * .06), z0 + (z1 - z0) * .06 + .95), (*b, z1 - rise + .95), .07, .06)
        head = o + d * run
        tail = head - d * min(run + .2, 2.2)
        xs, ys = zip(*[(q + s * k * (width / 2 + .08))[:] for q in (head, tail) for k in (-1, 1)])
        return (min(xs), max(xs), min(ys), max(ys)), run

    def rail(self, line, z, h=.95):
        for a, b in zip(line, line[1:]):
            a, b = Vector(a), Vector(b)
            n = max(1, round((b - a).length / 1.1))
            for i in range(n + 1):
                p = a + (b - a) * i / n
                self.beam((*p, z), (*p, z + h), .075)
            for k in (.5, 1):
                self.beam((*a, z + h * k), (*b, z + h * k), .065, .06)

    # ---------- stvari ----------
    def thing(self, x, y, turn=0.):
        c = self.at(x, y)
        return Room(self.p, (c.x, c.y), self.turn + turn * DEG)

    def chest(self, x, y, z, turn=0., long=1.1, deep=.5, high=.5):
        q = self.thing(x, y, turn)
        q.box("daske", (-long / 2, -deep / 2, z + .04), (long / 2, deep / 2, z + high - .06))
        q.box("daske", (-long / 2 - .02, -deep / 2 - .02, z + high - .06), (long / 2 + .02, deep / 2 + .02, z + high))
        for s in (-1, 1):
            q.box("gvozdje", (s * long * .34 - .025, -deep / 2 - .028, z + .06), (s * long * .34 + .025, deep / 2 + .012, z + high + .008))
            for t in (-1, 1):
                q.box("greda", (s * (long / 2 - .04) - .04, t * (deep / 2 - .04) - .04, z), (s * (long / 2 - .04) + .04, t * (deep / 2 - .04) + .04, z + .1))
        q.box("gvozdje", (-.05, -deep / 2 - .03, z + high * .55), (.05, -deep / 2, z + high * .85))

    def table(self, x, y, z, turn=0., long=1.5, deep=.72, high=.76):
        q = self.thing(x, y, turn)
        for i in range(3):
            q.box("daske", (-long / 2, -deep / 2 + deep * i / 3 + .004, z + high - .045), (long / 2, -deep / 2 + deep * (i + 1) / 3 - .004, z + high))
        for s in (-1, 1):
            q.beam((s * long * .36, -deep * .42, z), (s * long * .36, deep * .3, z + high - .05), .08)
            q.beam((s * long * .36, deep * .42, z), (s * long * .36, -deep * .3, z + high - .05), .08)
        q.beam((-long * .36, 0, z + high * .45), (long * .36, 0, z + high * .45), .07)
        return q

    def bench(self, x, y, z, turn=0., long=1.4):
        q = self.thing(x, y, turn)
        q.box("daske", (-long / 2, -.14, z + .4), (long / 2, .14, z + .45))
        for s in (-1, 1):
            q.box("greda", (s * long * .38 - .03, -.12, z), (s * long * .38 + .03, .12, z + .4))

    def stool(self, x, y, z):
        q = self.thing(x, y, rnd.uniform(0, 360))
        c = q.at(0, 0)
        B.lathe(self.p, "daske", (c.x, c.y), [(.001, z + .40), (.17, z + .40), (.17, z + .44), (.001, z + .44)], 12)
        for k in range(3):
            a = 2 * math.pi * k / 3
            q.beam((math.cos(a) * .16, math.sin(a) * .16, z), (math.cos(a) * .1, math.sin(a) * .1, z + .41), .045)

    def bed(self, x, y, z, turn=0., cover="crvena"):
        """Uzglavlje je na strani +x."""
        q = self.thing(x, y, turn)
        for s in (-1, 1):
            q.box("greda", (-.98, s * .42 - .03, z + .22), (.98, s * .42 + .03, z + .36))
            for e in (-1, 1):
                q.box("greda", (e * .95 - .04, s * .42 - .04, z), (e * .95 + .04, s * .42 + .04, z + (.72 if e > 0 else .46)))
        q.box("daske", (.93, -.42, z + .36), (.97, .42, z + .68))
        q.cushion("vreca", (-.92, -.40, z + .27), (.92, .40, z + .45), .05)
        q.cushion(cover, (-.95, -.44, z + .40), (.35, .44, z + .49), .035)
        q.cushion("vreca", (.52, -.30, z + .44), (.88, .30, z + .57), .05)

    def cushion(self, mat, lo, hi, soft):
        """Jastuk ili pokrivač: kvadar s oborenim, malo neravnim gornjim ivicama."""
        n, m = 7, 5
        g = lambda i, j: (lo[0] + (hi[0] - lo[0]) * i / n, lo[1] + (hi[1] - lo[1]) * j / m, hi[2] - soft * max(abs(2 * i / n - 1) ** 6, abs(2 * j / m - 1) ** 6) * 1.6 + rnd.uniform(-.25, .25) * soft)
        top = [[g(i, j) for j in range(m + 1)] for i in range(n + 1)]
        for i in range(n):
            for j in range(m):
                self.face(mat, [top[i][j], top[i + 1][j], top[i + 1][j + 1], top[i][j + 1]])
        rim = [top[i][0] for i in range(n + 1)] + [top[n][j] for j in range(1, m + 1)] + [top[i][m] for i in range(n - 1, -1, -1)] + [top[0][j] for j in range(m - 1, 0, -1)]
        for a, b in zip(rim, rim[1:] + rim[:1]):
            self.face(mat, [(a[0], a[1], lo[2]), (b[0], b[1], lo[2]), b, a])

    def sacks(self, x, y, z, n=3):
        for k in range(n):
            c = self.at(x + rnd.uniform(-.1, .1) + .42 * (k % 2), y + rnd.uniform(-.05, .05) + .36 * (k // 2))
            h, r = rnd.uniform(.5, .66), rnd.uniform(.2, .25)
            B.lathe(self.p, "vreca", (c.x, c.y), [(r * .8, z), (r * 1.08, z + h * .2), (r, z + h * .55), (r * .62, z + h * .84), (r * .22, z + h * .92), (r * .4, z + h), (.01, z + h * .99)], 12, wave=.03)

    def barrel(self, x, y, z, r=.33, h=.88):
        c = self.at(x, y)
        B.barrel(self.p, c.x, c.y, z, r, h)

    def spears(self, x, y, z, turn=0., n=5, long=2.35):
        """Koplja naslonjena na držač; zid je na strani +y."""
        q = self.thing(x, y, turn)
        wide = .24 * n
        for h, d in ((.35, -.1), (1.35, -.04)):
            q.beam((-wide / 2, d, z + h), (wide / 2, d, z + h), .07)
        for s in (-1, 1):
            q.beam((s * wide / 2, -.12, z), (s * wide / 2, -.02, z + 1.45), .07)
        for k in range(n):
            u = (k + .5) * .24 - wide / 2 + rnd.uniform(-.03, .03)
            q.beam((u, -.3, z + .01), (u + rnd.uniform(-.04, .04), -.0, z + long), .034, mat="brvno")
            q.beam((u, -.005, z + long - .02), (u, .012, z + long + .26), .05, .012, "gvozdje")

    def logs(self, x, y, z, turn=0., n=5, rows=3, long=.8):
        q = self.thing(x, y, turn)
        for j in range(rows):
            for i in range(n - j):
                u = (i - (n - j - 1) / 2) * .17
                q.beam((u, -long / 2 + rnd.uniform(-.04, .04), z + .08 + j * .145), (u + rnd.uniform(-.01, .01), long / 2, z + .08 + j * .145), rnd.uniform(.12, .16), mat="brvno")

    def fire(self, x, y, z, power, kind, size=.09):
        c = self.at(x, y, z)
        FIRES.append([round(c.x, 3), round(-c.y, 3), round(z, 3), kind])
        l = bpy.data.lights.new("unutra_vatra", "POINT")
        l.energy, l.color, l.shadow_soft_size = power, (1, .60, .30), size
        o = bpy.data.objects.new("unutra_vatra", l)
        o.location = c
        bpy.context.collection.objects.link(o)

    def brazier(self, x, y, z, power=26):
        """Gvozdena korpa sa žarom na tri noge."""
        q, c = self.thing(x, y), self.at(x, y)
        B.lathe(self.p, "gvozdje", (c.x, c.y), [(.01, z + .42), (.14, z + .43), (.24, z + .58), (.25, z + .60)], 14)
        for k in range(3):
            a = 2 * math.pi * k / 3 + .4
            q.beam((math.cos(a) * .27, math.sin(a) * .27, z), (math.cos(a) * .19, math.sin(a) * .19, z + .56), .025, mat="gvozdje")
        B.lathe(self.p, "zar", (c.x, c.y), [(.225, z + .56), (.15, z + .60), (.01, z + .62)], 10)
        self.fire(x, y, z + .80, power, "zar", .12)

    def torch(self, x, y, z, turn, power=22):
        """Baklja u gvozdenom držaču; zid je na strani +y prije okretanja."""
        q = self.thing(x, y, turn)
        q.box("gvozdje", (-.03, -.02, z - .12), (.03, 0, z + .12))
        q.beam((0, -.01, z), (0, -.17, z + .04), .025, mat="gvozdje")
        q.beam((0, -.10, z - .20), (0, -.22, z + .26), .045, mat="brvno")
        c = q.at(0, -.225)
        B.lathe(self.p, "zar", (c.x, c.y), [(.03, z + .24), (.045, z + .28), (.035, z + .36), (.005, z + .38)], 8)
        q.fire(0, -.24, z + .46, power, "baklja", .06)

    def candle(self, x, y, z, power=5):
        c = self.at(x, y)
        B.lathe(self.p, "mjed", (c.x, c.y), [(.001, z), (.055, z), (.058, z + .012), (.016, z + .016), (.016, z + .05)], 12)
        B.lathe(self.p, "vosak", (c.x, c.y), [(.013, z + .02), (.012, z + .15), (.001, z + .155)], 8)
        self.fire(x, y, z + .185, power, "svijeca", .015)

    def pot(self, x, y, z, r=.12, h=.22, mat="lonac"):
        c = self.at(x, y)
        B.lathe(self.p, mat, (c.x, c.y), [(r * .6, z), (r, z + h * .35), (r * .95, z + h * .6), (r * .6, z + h * .85), (r * .7, z + h), (r * .55, z + h * .97)], 14)

    def leaf(self, x, y, z, turn, w, h):
        """Otvoreno krilo vrata prislonjeno uza zid; šarke su u (x, y), a zid na strani +y."""
        q = self.thing(x, y, turn)
        for i in range(4):
            q.box("vrata", (w * i / 4 + .003, -.055, z + .02), (w * (i + 1) / 4 - .003, 0, z + h))
        for k in (.18, .8):
            q.box("gvozdje", (0, -.068, z + h * k), (w * .9, -.05, z + h * k + .06))


rect = lambda x, y: [(-x, -y), (x, -y), (x, y), (-x, y)]
octo = lambda r: [(r / math.cos(math.pi / 8) * math.cos((22.5 + 45 * i) * DEG), r / math.cos(math.pi / 8) * math.sin((22.5 + 45 * i) * DEG)) for i in range(8)]
grown = lambda pts, k: [(x + math.copysign(k, x), y + math.copysign(k, y)) for x, y in pts]


def paved(q, pts, z):
    """Kameno popločan pod."""
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    q.face("bedem", [(min(xs) - .1, min(ys) - .1, z), (max(xs) + .1, min(ys) - .1, z), (max(xs) + .1, max(ys) + .1, z), (min(xs) - .1, max(ys) + .1, z)])


# ---------- prolaz ulazne kapije ----------
def gate(part):
    outer, inner = [o for o in OPEN if o["ko"] == "walls" and o["vrsta"] == "gate"]
    u = outer["u"]
    q = Room(part, outer["p"][:2], math.atan2(u.y, u.x))  # x ide kroz kapiju prema dvorištu
    hw, z0, z1 = outer["w"] / 2 - .03, outer["z"], -10.40
    n = math.ceil((z1 - z0) / RISE)
    rise, tread, start = (z1 - z0) / n, .27, outer["d"] + .02
    end = start + tread * (n - 1)
    back = (q.m.inverted() @ Vector((*inner["p"][:2], 0))).x  # lice prema dvorištu
    room(q, .3, end - .6, hw + .1, z0 - .2, z1 - .3)
    q.face("bedem", [(-.05, -hw - .1, z0), (start + .3, -hw - .1, z0), (start + .3, hw + .1, z0), (-.05, hw + .1, z0)])
    for i in range(n - 1):
        top = z0 + (i + 1) * rise
        for k in range(3):  # svaki stepenik od tri kamena, izlizan u sredini
            a, b = -hw + 2 * hw * k / 3, -hw + 2 * hw * (k + 1) / 3
            q.box("tesan" if (i + k) % 4 else "kamen", (start + i * tread - .015 + rnd.uniform(-.012, .006), a - .02, top - .62), (start + (i + 1) * tread + .04, b + .02 - .008, top - (.018 if k == 1 else 0) + rnd.uniform(-.006, .004)))
    q.box("tesan", (end - .01, -hw - .1, z1 - .6), (end + .42, hw + .1, z1 + .005))
    roof, door = inner["z"] + inner["h"], outer["z"] + outer["h"]
    for s in (-1, 1):
        side_wall(q, s, hw, start - .16, back + .02, z0 - .3, roof)
        side_wall(q, s, hw, back + .02, end + .02, z0 - .3, z1 - .05)
        q.box("tesan", (back + .06, min(s * hw, s * (hw + .34)), z1 - .1), (end + .1, max(s * hw, s * (hw + .34)), z1 + .5))  # ograda uz stepenište
        if s < 0:  # tu je do stepenica prirodna stijena: podzid je zadržava
            for i, h in enumerate((2.3, 2.3, 1.9, 1.4)):
                q.box("tesan" if i % 2 else "kamen", (back + .06 + i * .85, -hw - .36, z1 - .1), (back + .06 + (i + 1) * .85, -hw, z1 + h))
        q.leaf(.14 if s > 0 else 1.26, s * (outer["w"] / 2 - .005), z0, 0 if s > 0 else 180, 1.12, 1.98)
    q.face("bedem", [(start - .13, -hw - .1, door - .02), (start - .13, hw + .1, door - .02), (start - .13, hw + .1, roof), (start - .13, -hw - .1, roof)])  # zid iznad luka, gledano iz stepeništa
    q.face("daske", [(start - .16, hw + .1, roof - .01), (back - .3, hw + .1, roof - .01), (back - .3, -hw - .1, roof - .01), (start - .16, -hw - .1, roof - .01)])
    q.torch(start + 1.6, hw, z0 + 3.0, 0, 30)
    cut(outer["p"], u, outer["w"] / 2 - .01, end + .35, -.3, z0 - 4, z1 + 1.2, True)  # tlo u prolazu
    cut(outer["p"], u, outer["w"] / 2 + .1, outer["d"] + .1, EDGE - outer["d"], z0 - .05, door + .1)  # zatvorena vrata
    cut(inner["p"], u, inner["w"] / 2 + .1, -.32, .5, z0 - .1, roof + .1)  # i vrata prema dvorištu
    cut(inner["p"], u, inner["w"] / 2 - .01, .1, .34, z0 - .1, inner["z"] + .06)  # zid ispod njih


def side_wall(q, s, hw, x0, x1, z0, z1):
    xs, zs = Room.split({x0, x1}, 1.), Room.split({z0, z1}, 1.)
    for a, b in zip(xs, xs[1:]):
        for c, d in zip(zs, zs[1:]):
            f = [(a, s * hw, c), (a, s * hw, d), (b, s * hw, d), (b, s * hw, c)]
            q.face("bedem", f[::-1] if s > 0 else f)


# ---------- četvrtasta kula u sjevernom zidu ----------
def middle(part):
    q = Room(part, (131.1, -57.6), -12 * DEG)
    x, y, own = 2.3, 2.2, [o for o in OPEN if o["ko"] == "mid_tower"]
    room(q, -x, x, y, -10.7, 4.6)
    hollow(q, x - .06, y - .06, -10.46, 4.5)
    pts, z = rect(x, y), [-10.5, -6.4, -2.5, 1.8, 4.62]
    paved(q, pts, z[0])
    q.walls("kamen", pts, z[0] - .1, z[1], own)
    h1, _ = q.flight(1.82, 1.52, -90, z[0], z[1], rail=-1)
    q.floor(grown(pts, .12), z[1], h1, 0)
    q.walls("malter", pts, z[1], z[2], own)
    h2, _ = q.flight(-1.82, -1.52, 90, z[1], z[2], rail=-1)  # preko puta prvog, da se između njih prođe kroz sobu
    q.floor(grown(pts, .12), z[2], h2, 1)
    q.walls("malter", pts, z[2], z[3], own)
    h3, _ = q.flight(1.66, 1.74, 180, z[2], z[3], rail=1)
    q.floor(grown(pts, .12), z[3], h3, 0)
    q.walls("kamen", pts, z[3], z[4], own)
    q.floor(grown(pts, .12), z[4] + .1, None, 1)
    q.rail([(h1[1] - .1, h1[3]), (h1[0], h1[3]), (h1[0], h1[2] + .2)], z[1])
    q.rail([(h2[0] + .1, h2[2]), (h2[1], h2[2]), (h2[1], h2[3] - .2)], z[2])
    q.rail([(h3[1], h3[3] - .1), (h3[1], h3[2]), (h3[0] + .2, h3[2])], z[3])
    q.floor([(-4.75, 1.22), (-3.42, 1.22), (-3.42, 2.12), (-4.75, 2.12)], z[1] - .05, None, 1)  # mostić: hodna staza na zidu počinje pola metra od kule
    q.rail([(-3.55, 1.24), (-4.65, 1.24)], z[1] - .05)
    # prizemlje: ostava posade
    for a, b in ((-1.9, 1.75), (-1.2, 1.82), (-1.92, 1.05)):
        q.barrel(a, b, z[0])
    q.sacks(-2.0, -.1, z[0], 4)
    q.spears(-1.35, -2.08, z[0], 180, 5)
    q.logs(.1, 1.72, z[0], 90, 5, 3)
    q.torch(-2.29, .55, z[0] + 1.75, 90, 24)
    # prvi sprat: prolaz s bedema na bedem
    q.chest(0, 1.93, z[1])
    q.table(0, .05, z[1], 0, 1.3, .66)
    q.stool(-.4, .62, z[1])
    q.stool(.35, -.52, z[1])
    q.pot(-.25, .1, z[1] + .76)
    q.candle(.3, 0, z[1] + .76)
    q.torch(-1.05, 2.19, z[1] + 1.8, 0, 16)
    # drugi sprat: ležaji
    q.bed(1.0, -1.72, z[2], 0, "plava")
    q.bed(-1.22, -1.72, z[2], 180, "crvena")
    q.chest(2.02, -.45, z[2], -90, .9, .42, .44)
    q.candle(2.02, -.45, z[2] + .45)
    q.torch(2.29, .55, z[2] + 1.8, -90, 14)
    # vrh: straža
    q.table(-1.1, -1.3, z[3], 0, 1.2, .62)
    q.stool(-1.2, -.65, z[3])
    q.stool(-.15, -1.35, z[3])
    q.candle(-1.35, -1.35, z[3] + .76)
    q.pot(-.8, -1.2, z[3] + .76, .07, .16)
    q.spears(1.55, -2.06, z[3], 180, 4, 2.0)
    q.brazier(1.35, -.1, z[3], 16)


# ---------- kula na istočnom kraju stijene ----------
def eastern(part):
    q = Room(part, (187, -78.3), -13 * DEG)
    own = [o for o in OPEN if o["ko"] == "cliff_tower"]
    room(q, -2.8, 2.8, 2.8, -10.6, 2.3)
    hollow(q, 2.34, 2.34, -10.36, -2.8)
    pts, up, z = rect(2.4, 2.4), octo(2.77), [-10.4, -6.5, -2.7, 2.35]
    paved(q, pts, z[0])
    q.walls("kamen", pts, z[0] - .1, z[1], own)
    h1, _ = q.flight(1.92, 1.65, -90, z[0], z[1], rail=-1)
    q.floor(grown(pts, .12), z[1], h1, 0)
    q.walls("malter", pts, z[1], z[2], own)
    h2, _ = q.flight(-1.92, -1.72, 90, z[1], z[2], rail=-1)
    q.floor(rect(2.9, 2.9), z[2], h2, 1)
    q.walls("malter", up, z[2], z[3], own)
    q.floor(grown(up, .1), z[3] + .1, None, 0)
    q.rail([(h1[1] - .1, h1[3]), (h1[0], h1[3]), (h1[0], h1[2] + .2)], z[1])
    q.rail([(h2[0] + .1, h2[2]), (h2[1], h2[2]), (h2[1], h2[3] - .2)], z[2])
    door = next(o for o in own if o["vrsta"] == "door")
    y = (q.m.inverted() @ Vector((*door["p"][:2], 0))).y
    for k in range(6):  # stepenice pred vratima
        a = q.at(-3.66 - .3 * (k + .5), y)
        top = z[0] - .02 - .235 * k
        g = B.ground(a.x, a.y)
        if top > g - .1:
            q.box("tesan" if k % 2 else "kamen", (-3.66 - .3 * (k + 1), y - .85 - .04 * k, min(g, top) - .7), (-3.55, y + .85 + .04 * k, top))
    # prizemlje
    for a, b in ((-1.95, -1.95), (-1.22, -2.0), (-2.0, -1.2)):
        q.barrel(a, b, z[0])
    q.sacks(-.4, -2.0, z[0], 4)
    q.logs(-.95, 2.0, z[0], 90, 5, 4)
    q.spears(.3, 2.3, z[0], 0, 4)
    q.torch(-2.39, .35, z[0] + 1.75, 90, 26)
    # prvi sprat: posada
    q.bed(-.3, 1.92, z[1], 0, "zelena")
    q.chest(1.5, 2.08, z[1], 0, .9)
    q.table(0, .05, z[1], 0, 1.3, .66)
    q.stool(-.3, .62, z[1])
    q.stool(.4, -.55, z[1])
    q.candle(.25, .1, z[1] + .76)
    q.pot(-.3, 0, z[1] + .76)
    q.sacks(-.2, -2.1, z[1], 2)
    q.torch(1.05, 2.39, z[1] + 1.8, 0, 16)
    # vrh: osam prozora
    q.table(.2, 1.25, z[2], 0, 1.7, .8)
    q.bench(.2, .6, z[2], 0, 1.5)
    q.pot(-.35, 1.3, z[2] + .76, .08, .2)
    q.candle(.75, 1.3, z[2] + .76)
    q.chest(2.05, -1.35, z[2], -112.5, .85, .42, .46)
    q.brazier(.9, -.6, z[2], 18)


# ---------- osmougaona kula ----------
def octagonal(part):
    c = (70.4, -47.6)
    q = Room(part, c, -17.5 * DEG)  # osa x gleda kroz vrata
    own = [o for o in OPEN if o["ko"] == "octagon"]
    room(q, -3.3, 3.3, 3.3, 1.9, 13.)
    room(q, -1.95, 1.95, 1.95, 13., 18.3)
    hollow(q, 3.1, 1.2, 2.03, 12.5)
    hollow(q, 1.2, 3.1, 2.03, 12.5)
    body, cup = [o for o in own if o["d"] > .5], [o for o in own if o["d"] < .5]
    pts, z = octo(3.2), [2.0, 4.8, 7.9, 10.5, 13.1]
    for a, b, mat in zip(z, z[1:], ("kamen", "malter", "malter", "kamen")):
        q.walls(mat, pts, a, b, body)
    q.floor(grown(pts, .1), z[0], None, 0)
    h1, _ = q.flight(1.36, 2.68, 180, z[0], z[1], rail=1)
    q.floor(grown(pts, .1), z[1], h1, 0)
    h2, _ = q.flight(2.68, -1.2, 90, z[1], z[2], rail=1)
    q.floor(grown(pts, .1), z[2], h2, 1)
    h3, _ = q.flight(1.0, -2.68, 180, z[2], z[3], rail=-1)
    q.floor(grown(pts, .1), z[3], h3, 0)
    h4, _ = q.flight(-1.2, .95, 0, z[3], z[4], .8, rail=-1)
    ring = [(1.92 * math.cos((18 * i + 17.5) * DEG), 1.92 * math.sin((18 * i + 17.5) * DEG)) for i in range(20)]
    q.floor(grown(pts, .1), z[4] - .03, h4, 1)
    w = Room(part, c)
    w.walls("malter", [(1.92 * math.cos(18 * i * DEG), 1.92 * math.sin(18 * i * DEG)) for i in range(20)], z[4] - .05, 18.3, cup)
    q.floor(ring, 18.34, None, 0)
    q.rail([(h1[1], h1[3] - .1), (h1[1], h1[2]), (h1[0] + .1, h1[2])], z[1])
    q.rail([(h2[1] - .1, h2[2]), (h2[0], h2[2]), (h2[0], h2[3] - .1)], z[2])
    q.rail([(h3[1], h3[2] + .1), (h3[1], h3[3]), (h3[0] + .1, h3[3])], z[3])
    q.rail([(h4[0], h4[3]), (h4[0], h4[2]), (h4[1] - .1, h4[2])], z[4])
    cut(q.at((h4[0] + h4[1]) / 2, (h4[2] + h4[3]) / 2), Vector((math.cos(q.turn), math.sin(q.turn), 0)), (h4[3] - h4[2]) / 2, (h4[1] - h4[0]) / 2, (h4[1] - h4[0]) / 2, z[4] - .6, z[4] + .12)
    # stepenište pred vratima: ulaz je sedam metara iznad tla
    door = next(o for o in body if o["vrsta"] == "door")
    x = (q.m.inverted() @ Vector((*door["p"][:2], 0))).x
    q.floor([(x - .04, -.75), (x + 1.25, -.75), (x + 1.25, .75), (x - .04, .75)], z[0] - .02, None, 1)
    turn = -24.
    a = Vector((x + 1.25, 0))
    d = Vector((math.cos(turn * DEG), math.sin(turn * DEG)))
    for k in range(60):  # donji kraj je tamo gdje stepenište siječe tlo
        run = 4.5 + k * .1
        foot = q.at(*(a + d * run))
        low = B.ground(foot.x, foot.y)
        if math.ceil((z[0] - low) / RISE) * TREAD - TREAD <= run:
            break
    n = math.ceil((z[0] - low) / RISE)
    foot = a + d * (n - 1) * TREAD
    q.flight(foot.x, foot.y, turn + 180, low, z[0] - .02, 1.0, rail=1)
    s = Vector((-d.y, d.x))
    for t in (.02, .34, .67):
        for k in (-1, 1):
            p = a + d * (n - 1) * TREAD * t + s * k * .5
            g = q.at(*p)
            q.beam((*p, B.ground(g.x, g.y) - .4), (*p, z[0] - .3 - (z[0] - low) * t), .16, mat="brvno")
        p0, p1 = a + d * (n - 1) * TREAD * t - s * .5, a + d * (n - 1) * TREAD * t + s * .5
        q.beam((*p0, z[0] - .42 - (z[0] - low) * t), (*p1, z[0] - .42 - (z[0] - low) * t), .13, mat="brvno")
    for yy in (-.72, .72):
        g = q.at(x + 1.15, yy)
        q.beam((x + 1.15, yy, B.ground(g.x, g.y) - .4), (x + 1.15, yy, z[0] + .95), .15, mat="brvno")
        q.rail([(x + .08, yy), (x + 1.15, yy)], z[0])
    # ulazni sprat
    q.spears(-1.9, 1.95, z[0], 45, 5, 2.0)
    q.barrel(-2.6, .3, z[0])
    q.barrel(-2.62, -.45, z[0], .3, .8)
    q.sacks(-1.9, -2.2, z[0], 3)
    q.bench(.2, -2.85, z[0], 0, 1.6)
    q.torch(1.9, -2.62, z[0] + 1.7, -135, 22)
    # soba s portretom (isti raspored kao snimljena soba, tools/film/soba.py)
    a = 135 * DEG
    n_ = Vector((math.cos(a), math.sin(a)))
    p = n_ * 3.17
    q.chest(n_.x * 2.86, n_.y * 2.86, z[1], 45, 1.15, .5, .5)
    side = Vector((n_.y, -n_.x))
    for k, h in ((-.42, .5), (.43, .5)):
        w_ = n_ * 2.95 + side * k
        q.candle(w_.x, w_.y, z[1] + .5, 6)
    fr = q.thing(p.x, p.y, 45)  # zid je na strani +y
    for s_ in (-1, 1):
        fr.box("greda", (s_ * .197 - .022, -.05, z[1] + 1.215), (s_ * .197 + .022, 0, z[1] + 1.825))
        fr.box("greda", (-.219, -.05, z[1] + 1.52 + s_ * .282 - .022), (.219, 0, z[1] + 1.52 + s_ * .282 + .022))
    PICTURE.append([[round(v, 3) for v in (g.x, g.z, -g.y)] for g in (fr.at(u_, -.035, z[1] + 1.52 + v_) for u_, v_ in ((-.175, -.26), (.175, -.26), (.175, .26), (-.175, .26)))])
    hearth(q, z[1])
    q.table(-1.55, -1.5, z[1], 45, 1.0, .7, .66)
    q.candle(-1.7, -1.45, z[1] + .66, 5)
    q.pot(-1.35, -1.6, z[1] + .66, .07, .18)
    q.stool(-.95, -1.3, z[1])
    q.stool(-1.35, -.75, z[1])
    q.cushion("crvena", (-.9, -.8, z[1] - .01), (.75, .7, z[1] + .018), .004)  # prostirka
    # treći i četvrti sprat
    q.bed(-1.95, .35, z[2], 90, "plava")
    q.bed(-.3, 2.55, z[2], 0, "zelena")
    q.chest(-1.95, -1.75, z[2], 45, .9, .44, .46)
    q.candle(-1.95, -1.75, z[2] + .47, 5)
    q.torch(1.87, 2.62, z[2] + 1.7, -45, 16)
    q.barrel(-2.6, .2, z[3])
    q.barrel(-2.45, .95, z[3], .3, .8)
    q.sacks(2.0, 1.2, z[3], 4)
    q.logs(-1.8, -1.8, z[3], 45, 5, 3)
    q.torch(3.19, 0, z[3] + 1.6, -90, 14)


def hearth(q, z):
    """Ognjište s napom na strani 180°."""
    f = q.thing(-3.2, 0, 90)  # zid je na strani +y
    for s in (-1, 1):
        f.box("tesan", (s * .70 - .13, -.34, z), (s * .70 + .13, .02, z + 1.06))
    f.box("tesan", (-.92, -.42, z + 1.06), (.92, .02, z + 1.30))
    f.box("tesan", (-.72, -.62, z - .02), (.72, .02, z + .05))
    f.face("mrak", [(-.6, -.004, z + .05), (.6, -.004, z + .05), (.6, -.004, z + 1.06), (-.6, -.004, z + 1.06)])
    lo, hi = [(-.88, -.38), (.88, -.38), (.88, .02), (-.88, .02)], [(-.38, -.18), (.38, -.18), (.38, .02), (-.38, .02)]
    for i in (3, 0, 1):
        a, b, c, d = lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i]
        f.face("malter", [(*a, z + 1.30), (*b, z + 1.30), (*c, z + 2.95), (*d, z + 2.95)])
    for k in range(5):
        f.beam((-.32 + .1 * k, -.28 + .05 * (k % 2), z + .09 + .05 * (k // 3)), (-.02 + .1 * k, -.20 - .05 * (k % 3), z + .12 + .05 * (k // 3)), .07, mat="brvno")
    c = f.at(0, -.22)
    B.lathe(q.p, "zar", (c.x, c.y), [(.24, z + .055), (.16, z + .10), (.01, z + .13)], 10)
    f.fire(0, -.30, z + .34, 34, "ognjiste", .12)


def main():
    args = [a for a in sys.argv[sys.argv.index("--") + 1:]]
    out = Path(args[0]).resolve()
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    part = B.Part("unutra")
    for build in (gate, middle, eastern, octagonal):
        build(part)
    for verts, _, _ in part.mats.values():  # isti sitni pomak kao na zidovima izvana, da se spojevi slože
        verts[:] = [B.uneven(p) for p in verts]
    made = B.to_blender(part)
    print("U ploha", sum(len(o.data.polygons) for o in made), "materijala", len(made), "otvora", len(CUT), "vatri", len(FIRES))
    where = ROOT / "public/film/unutra"
    where.mkdir(parents=True, exist_ok=True)
    (where / "otvori.json").write_text(json.dumps(dict(otvori=CUT, vatre=FIRES, portret=PICTURE, sobe=ROOMS), separators=(",", ":")).replace("],[", "],\n[") + "\n", "utf8")
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)


if __name__ == "__main__":
    main()
