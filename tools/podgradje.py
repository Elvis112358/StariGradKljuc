"""Podgrađe 1530: male brvnare na kamenu, ukopane u padinu, krovovi od šindre i slame, i crkva po drvorezu.

Mjere i pouzdanost svakog dijela: docs/PODGRADJE-I-NAROD.md (tipovi A do E u 3.2, mjesta u 3.3, crkva u 4).
Poziva se iz build_1530_model.py, koji daje klasu Part i visine tla.
"""
import math
import random

from mathutils import Matrix, Vector

V = Vector


class Yard:
    def __init__(self, part, ground, tools, full=True):
        self.part, self.ground, self.t, self.full = part, ground, tools, full
        self.rnd = random.Random(1446)

    # ---------- osnovno ----------
    def frame(self, c, turn=0.0):
        """Mjesto kuće: y pokazuje uz padinu, x po sloju."""
        d = 7
        up = V((self.ground(c[0] + d, c[1]) - self.ground(c[0] - d, c[1]), self.ground(c[0], c[1] + d) - self.ground(c[0], c[1] - d))).normalized()
        return Matrix.Translation((*c, 0)) @ Matrix.Rotation(math.atan2(up.y, up.x) - math.pi / 2 + turn, 4, "Z")

    def wob(self, p, k=.035):
        """Blaga krivina: ništa u ovim kućama nije povučeno lenjirom."""
        return V((math.sin(p.y * 1.3 + p.z * 2.1) * k * .4, math.sin(p.x * 1.1 + p.z * 1.7) * k * .4, (math.sin(p.x * .9 + p.y * .7) + math.sin(p.x * 2.3 - p.y * 1.9) * .5) * k))

    def log(self, m, a, b, w=.16, h=.24, mat=None, round_=False):
        """Tesano brvno od a do b (lokalno, sredina donje strane), malo krivo, s vidljivim čelom."""
        rnd = self.rnd
        a, b = V(a), V(b)
        d = b - a
        if d.length < .06:
            return
        x = d.normalized()
        y = V((0, 0, 1)).cross(x).normalized() if abs(x.z) < .99 else V((0, 1, 0))
        z = x.cross(y)
        mat = mat or ("brvno2" if rnd.random() < .18 else "brvno")
        if round_:
            prof = [(math.cos(i * math.pi / 4) * w / 2, h / 2 + math.sin(i * math.pi / 4) * h / 2) for i in range(8)]
        elif self.full:
            c = min(w, h) * rnd.uniform(.16, .28)
            prof = [(-w / 2, c), (-w / 2 + c, 0), (w / 2 - c, 0), (w / 2, c), (w / 2, h - c), (w / 2 - c, h), (-w / 2 + c, h), (-w / 2, h - c)]
        else:
            prof = [(-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h)]
        k = max(1, round(d.length / 1.6)) if self.full else 1
        rings = []
        for i in range(k + 1):
            o = (rnd.uniform(-.012, .012), rnd.uniform(-.009, .009)) if self.full else (0, 0)
            g = rnd.uniform(.94, 1.04) if self.full else 1
            rings.append([m @ (a + d * (i / k) + y * (q * g + o[0]) + z * (r * g + o[1])) for q, r in prof])
        u, v0 = rnd.random() * 7, rnd.random() * 7
        n, per = len(prof), 2 * (w + h) / 2
        for i in range(k):
            s0, s1 = v0 + d.length * i / k / 2, v0 + d.length * (i + 1) / k / 2
            for j in range(n):
                e = (j + 1) % n
                self.part.face(mat, [rings[i][j], rings[i][e], rings[i + 1][e], rings[i + 1][j]], [(u + per * j / n, s0), (u + per * (j + 1) / n, s0), (u + per * (j + 1) / n, s1), (u + per * j / n, s1)])
        self.part.face("celo", [rings[0][j] for j in reversed(range(n))])
        self.part.face("celo", rings[-1])

    def plank(self, m, a, b, up, w, t=.035, mat="daske"):
        """Daska: a→b je dužina, up smjer širine; t debljina prema vani."""
        a, b, up = V(a), V(b), V(up).normalized() * w / 2
        n = (b - a).cross(up).normalized() * t
        q = [a - up, b - up, b + up, a + up]
        o, l = self.rnd.random() * 7, (b - a).length / 2
        uv = [(o, 0), (o, l), (o + w / 2, l), (o + w / 2, 0)]
        f = [m @ p for p in q]
        g = [m @ (p + n) for p in q]
        self.part.face(mat, g, uv)
        for i in range(4):
            j = (i + 1) % 4
            self.part.face(mat, [f[i], f[j], g[j], g[i]], [(o, 0), (o + .02, l), (o + .02, l), (o, 0)])

    # ---------- zidovi ----------
    def cabin(self, m, a, b, wall, openings, thick=.16):
        """Četiri zida od brvana s preklopom na ćošku. openings: strana -> [(sredina od lijevog ćoška, dno, širina, visina, vrsta)]."""
        rnd, part = self.rnd, self.part
        c = [V((-a / 2, -b / 2, 0)), V((a / 2, -b / 2, 0)), V((a / 2, b / 2, 0)), V((-a / 2, b / 2, 0))]
        for pair in (0, 1):
            z, first = 0.0, True
            while z < wall - .02:
                h = rnd.uniform(.20, .28) if self.full else .42
                if pair and first:
                    h *= .5
                first = False
                h = min(h, wall - z) if wall - z - h > .1 else wall - z
                for s in (pair, pair + 2):
                    p, q = c[s], c[(s + 1) % 4]
                    x = (q - p).normalized()
                    long = (q - p).length
                    cuts = [(-rnd.uniform(.2, .3), long + rnd.uniform(.2, .3))]
                    for o in openings.get(s, ()):
                        if min(z + h, o[1] + o[3]) - max(z, o[1]) > h * .35:
                            l, r = o[0] - o[2] / 2, o[0] + o[2] / 2
                            cuts = [t for i, j in cuts for t in ((i, min(j, l)), (max(i, r), j)) if t[1] - t[0] > .08]
                    n = V((x.y, -x.x, 0))
                    for i, j in cuts:
                        self.log(m, p + x * i + V((0, 0, z)), p + x * j + V((0, 0, z)), thick * rnd.uniform(.92, 1.06), h * .97)
                        i, j = max(i, 0), min(j, long)
                        e = n * (thick / 2 - .035)
                        part.face("glina", [m @ (p + x * i + e + V((0, 0, z + h - .05))), m @ (p + x * j + e + V((0, 0, z + h - .05))), m @ (p + x * j + e + V((0, 0, z + h + .05))), m @ (p + x * i + e + V((0, 0, z + h + .05)))])
                z += h
        k = .03
        inner = [V((-a / 2 + k, -b / 2 + k, 0)), V((a / 2 - k, -b / 2 + k, 0)), V((a / 2 - k, b / 2 - k, 0)), V((-a / 2 + k, b / 2 - k, 0))]
        for s in range(4):
            p, q = inner[s], inner[(s + 1) % 4]
            part.face("mrak", [m @ p, m @ q, m @ (q + V((0, 0, wall))), m @ (p + V((0, 0, wall)))])
            p, q = c[s], c[(s + 1) % 4]
            x = (q - p).normalized()
            n = V((x.y, -x.x, 0))
            for o in openings.get(s, ()):
                self.opening(m, p, x, n, o, thick)

    def opening(self, m, p, x, n, o, thick):
        s, z, w, h, kind = o
        up = V((0, 0, 1))
        at = lambda u, v, d=0.0: p + x * u + up * v + n * d
        for u in (s - w / 2 - .02, s + w / 2 + .02):
            self.log(m, at(u, z - .04), at(u, z + h + .06), .1, thick + .05, "brvno2") if False else self.part.box("greda", None, (.09, thick + .05, h + .1), m=m @ Matrix.Translation(at(u, z - .04)) @ Matrix.Rotation(math.atan2(x.y, x.x), 4, "Z"))
        self.log(m, at(s - w / 2 - .16, z + h), at(s + w / 2 + .16, z + h), thick + .05, .13, "brvno2")
        self.log(m, at(s - w / 2 - .1, z - .1), at(s + w / 2 + .1, z - .1), thick + .07, .12, "brvno2")
        if kind == "door":  # tri debele daske i drvene šarke
            k = 3
            for i in range(k):
                u = s - w / 2 + w * (i + .5) / k
                self.plank(m, at(u, z + .03, -.02), at(u, z + h - .02, -.02), x, w / k - .012, .045, "vrata")
            for v in (z + .35, z + h - .35):
                self.plank(m, at(s - w / 2 + .03, v, .03), at(s + w / 2 - .1, v, .03), up, .1, .035, "greda")
        elif self.rnd.random() < .6:  # daščani zaklon napola navučen
            self.plank(m, at(s + w * .42, z, thick / 2), at(s + w * .42, z + h, thick / 2), x, w * .62, .03, "greda")

    # ---------- krov ----------
    def field(self, m, a, b, c, d, course, width, mat, lift, slip=.14, rough=1.0):
        """Redovi daščica ili snopova između strehe a→b i sljemena d→c."""
        rnd = self.rnd
        a, b, c, d = map(V, (a, b, c, d))
        n = (b - a).cross(d - a)
        if n.length < 1e-6:
            n = (b - a).cross(c - a)
        n.normalize()
        slope = max(((d - a).length + (c - b).length) / 2, .1)
        rows = max(3, round(slope / course))
        for i in range(rows):
            t, t2 = i / rows, min(1.0, (i + 2.3) / rows)
            l, r, l2, r2 = a.lerp(d, t), b.lerp(c, t), a.lerp(d, t2), b.lerp(c, t2)
            w = (r - l).length
            if w < .05:
                continue
            u = 0.0
            while u < w - .02:
                q = min(rnd.uniform(*width), w - u)
                s0, s1 = (u + .004) / w, (u + q - .004) / w
                u += q
                sl = (l2 - l).normalized() * rnd.uniform(-slip, slip * .4) * course * 2
                hi, tw = rnd.uniform(*lift), rnd.uniform(-.012, .012) * rough
                p0, p1 = l.lerp(r, s0) + sl, l.lerp(r, s1) + sl
                q0, q1 = l2.lerp(r2, s0 if (r2 - l2).length > .1 else .5), l2.lerp(r2, s1 if (r2 - l2).length > .1 else .5)
                p0, p1, q0, q1 = (e + self.wob(e) for e in (p0, p1, q0, q1))
                k, v, h = rnd.randrange(8), rnd.random() * 5, (q0 - p0).length / 2
                top = [p0 + n * (hi + tw), p1 + n * (hi - tw), q1 + n * .008, q0 + n * .008]
                self.part.face(mat, [m @ e for e in top], [((k + .1) / 8, v), ((k + .9) / 8, v), ((k + .9) / 8, v + h), ((k + .1) / 8, v + h)])
                self.part.face(mat, [m @ e for e in (p0 - n * .006, p1 - n * .006, top[1], top[0])], [((k + .1) / 8, v), ((k + .9) / 8, v), ((k + .9) / 8, v + .02), ((k + .1) / 8, v + .02)])
        under = [e + self.wob(e) - n * .035 for e in (a, d, c, b)]
        self.part.face("daske", [m @ e for e in under])

    def roof(self, m, a, b, z, pitch=54, over=.6, kind="gable", cover="simla", ends=.5):
        """Krov viši od zida; sljeme duž x. Vraća tačke gdje izlazi dim."""
        rnd, part, tan = self.rnd, self.part, math.tan(math.radians(pitch))
        rise, X, Y, e = b / 2 * tan, a / 2 + ends, b / 2 + over, z - over * tan
        thatch = cover == "slama"
        if self.full:
            opt = dict(course=.17, width=(.045, .10), mat="slama", lift=(.05, .12), slip=.5, rough=3) if thatch else dict(course=.205, width=(.095, .15), mat="simla", lift=(.026, .055))
        else:
            opt = dict(course=.5, width=(.3, .6), mat=cover, lift=(.06, .12))
        base = m @ Matrix.Translation((0, 0, .2 if thatch else 0))
        top = z + rise
        hip = kind == "hip"
        R = max(.25, a / 2 - b / 2 * .82) if hip else X
        for s in (1, -1):
            self.field(base, (-s * -X, s * -Y, e), (-s * X, s * -Y, e), (-s * R, 0, top), (s * R, 0, top), **opt) if s < 0 else self.field(base, (-X, -Y, e), (X, -Y, e), (R, 0, top), (-R, 0, top), **opt)
            if hip:
                self.field(base, (s * X, -s * Y, e), (s * X, s * Y, e), (s * R, 0, top), (s * R, 0, top), **opt)
        if thatch:  # debljina slame se vidi na strehi i zabatu
            for s in (1, -1):
                q = [V((-X, s * Y, e)), V((X, s * Y, e))]
                part.face("slama", [m @ (p + self.wob(p)) for p in (q if s < 0 else q[::-1])] + [base @ (p + self.wob(p) + V((0, 0, .06))) for p in (q[::-1] if s < 0 else q)])
                if not hip:
                    for t in (1, -1):
                        w = [V((s * X, t * Y, e)), V((s * X, 0, top))]
                        part.face("slama", [m @ (p + self.wob(p)) for p in w] + [base @ (p + self.wob(p) + V((0, 0, .06))) for p in w[::-1]])
            for i in range(max(2, round(a / 1.1))):  # ukrštene motke drže slamu na sljemenu
                x = -R + .4 + i * (2 * R - .8) / max(1, round(a / 1.1) - 1)
                for t in (1, -1):
                    self.log(base, (x + t * .05, t * .75, top - .75 * tan + .12), (x + t * .05, -t * .22, top + .22 * tan + .10), .06, .06, "greda", True)
        else:  # sljeme: izdubljeno deblo
            self.log(m, V((-R - .1, 0, top - .02)) + self.wob(V((-R, 0, top))), V((R + .1, 0, top - .02)) + self.wob(V((R, 0, top))), .2, .15, "brvno", True)
        n = max(3, round(a / .85))  # rogovi vire pod strehom
        for i in range(n + 1):
            x = -a / 2 + a * i / n
            if hip and abs(x) > R + .2:
                continue
            for s in (1, -1):
                p, q = V((x, s * (Y - .1), e + .1 * tan - .13)), V((x, s * b * .25, top - b * .25 * tan - .13))
                self.log(m, p + self.wob(p), q, .1, .12, "greda", True)
        if not hip:  # zabat od uspravnih dasaka, s otvorom za dim pri vrhu
            for s in (1, -1):
                x, y = s * (a / 2 - .02), -b / 2
                part.face("mrak", [m @ V((s * (a / 2 - .1), -s * b / 2, z)), m @ V((s * (a / 2 - .1), s * b / 2, z)), m @ V((s * (a / 2 - .1), 0, top - .1))])
                while y < b / 2 - .03:
                    w = min(rnd.uniform(.17, .28), b / 2 - y)
                    h = (b / 2 - max(abs(y), abs(y + w))) * tan
                    h = min(h, rise - rnd.uniform(.5, .62))
                    if h > .08:
                        self.plank(m, (x, y + w / 2, z - .1), (x, y + w / 2, z + h), (0, s, 0), w - .01, .03, "brvno2" if rnd.random() < .5 else "daske")
                    y += w
                for t in (1, -1):
                    self.plank(m, (s * (X - .02), t * (Y + .02), e - .09), (s * (X - .02), 0, top - .06), (0, 0, 1), .2, .03 * (1 if s * t > 0 else -1), "greda")
        g = m @ V((-R * .45, 0, top + .1))
        return (round(g.x, 1), round(g.y, 1), round(g.z, 1))

    # ---------- tipovi ----------
    def levels(self, m, a, b):
        g = lambda x, y: self.ground(*(m @ V((x, y, 0))).xy)
        up = max(g(-a / 2, b / 2), g(0, b / 2), g(a / 2, b / 2))
        down = min(g(-a / 2, -b / 2), g(0, -b / 2), g(a / 2, -b / 2))
        return up, down

    def outline(self, m, a, b):
        return [tuple((m @ V((x, y, 0))).xy) for x, y in ((-a / 2, -b / 2), (a / 2, -b / 2), (a / 2, b / 2), (-a / 2, b / 2))]

    def slope_house(self, c, a, b, kind="gable", cover="simla", wall=2.0, turn=0.0, across=False, least=1.7, pitch=54, pair=False, extra=0.0):
        """Tip A i D: kamena ostava ulazi u padinu, gore jedna prostorija od brvana, ulaz s gornje strane."""
        m = self.frame(c, turn)
        up, down = self.levels(m, a, b)
        floor = max(up + .12, down + least) + extra
        side = {0: [(a * .28, floor - 1.72, .95, 1.62, "door")]} if floor - down > 1.75 else {}
        self.part.ring("kamen", self.outline(m, a + .12, b + .12), down - 1.4, floor, side, depth=.35, cell=.9)
        self.part.cap("tesan", self.outline(m, a + .12, b + .12), floor)
        f = m @ Matrix.Translation((0, 0, floor))
        win = [(a * .36, .95, .4, .42, "win"), (a * .36 + .62, .95, .4, .42, "win")] if pair else [(a * .66, .95, .42, .4, "win")]
        self.cabin(f, a, b, wall, {0: win, 2: [(a * .3, .08, .88, 1.62, "door")], 1: [(b * .5, 1.0, .36, .36, "win")]})
        if across:  # zabat prema dolini
            return self.roof(f @ Matrix.Rotation(math.pi / 2, 4, "Z"), b, a, wall, pitch, .55, kind, cover)
        return self.roof(f, a, b, wall, pitch, .62, kind, cover)

    def cabin_house(self, c, a, b, cover="simla", kind="gable", turn=0.0, wall=1.95):
        """Tip B: brvnara na redu kamena."""
        m = self.frame(c, turn)
        up, down = self.levels(m, a, b)
        floor = max((up + down) / 2 + .35, up - .55)
        self.part.ring("kamen", self.outline(m, a + .2, b + .2), down - 1.2, floor, depth=.3, cell=.9)
        self.part.cap("tesan", self.outline(m, a + .2, b + .2), floor)
        f = m @ Matrix.Translation((0, 0, floor))
        self.cabin(f, a, b, wall, {0: [(a * .24, .06, .86, 1.6, "door"), (a * .68, .95, .4, .36, "win")], 3: [(b * .5, 1.0, .34, .34, "win")]})
        return self.roof(f, a, b, wall, 55, .6, kind, cover)

    def smith(self, c, a, b, turn=0.0):
        """Tip C: kamena kuća zanatlije i nadstrešnica s kovačkom vatrom."""
        m = self.frame(c, turn)
        up, down = self.levels(m, a, b)
        floor = max((up + down) / 2, up - .9)
        side = {0: [(a * .3, floor + .05, .9, 1.65, "door"), (a * .74, floor + 1.0, .4, .42, "slit")], 1: [(b * .5, floor + 1.1, .36, .4, "slit")]}
        self.part.ring("kamen", self.outline(m, a, b), down - 1.2, floor + 2.25, side, depth=.4, cell=.9)
        f = m @ Matrix.Translation((0, 0, floor))
        out = self.roof(f, a, b, 2.25, 53, .55, "gable", "simla")
        g = lambda x, y: self.ground(*(m @ V((x, y, 0))).xy) - floor
        x0, x1 = a / 2 + .15, a / 2 + 3.4  # nadstrešnica uz desni zid
        for y in (-b * .42, b * .3):
            self.log(f, (x1, y, g(x1, y) - .4), (x1, y, 2.0), .17, .17, "brvno", True)
        self.log(f, (x1, -b * .5, 2.0), (x1, b * .4, 2.0), .15, .16, "brvno")
        self.field(f, (x1 + .5, -b * .55, 1.86), (x1 + .5, b * .45, 1.86), (x0 - .1, b * .45, 3.3), (x0 - .1, -b * .55, 3.3), .21 if self.full else .5, (.1, .15) if self.full else (.3, .6), "simla", (.026, .055))
        h = g(x0 + .9, 0)
        self.part.box("kamen", None, (1.1, .95, .85), m=f @ Matrix.Translation((x0 + .7, b * .12, h - .1)))
        self.part.box("zar", None, (.62, .5, .06), m=f @ Matrix.Translation((x0 + .7, b * .12, h + .74)))
        self.part.box("greda", None, (.42, .42, .55), m=f @ Matrix.Translation((x0 + 1.95, -b * .12, g(x0 + 1.95, -b * .12) - .05)))
        self.part.box("gvozdje", None, (.46, .13, .16), m=f @ Matrix.Translation((x0 + 1.95, -b * .12, g(x0 + 1.95, -b * .12) + .5)))
        return out

    def wattle(self, c, a, b, turn=0.0):
        """Tip E: staja od pletera pod slamom."""
        m = self.frame(c, turn)
        up, down = self.levels(m, a, b)
        floor = (up + down) / 2
        f = m @ Matrix.Translation((0, 0, floor))
        q = [V((-a / 2, -b / 2, 0)), V((a / 2, -b / 2, 0)), V((a / 2, b / 2, 0)), V((-a / 2, b / 2, 0))]
        lo = down - floor
        for s in range(4):
            p, e = q[s], q[(s + 1) % 4]
            x, long = (e - p).normalized(), (e - p).length
            n = V((x.y, -x.x, 0))
            k = max(4, round(long / .34))
            gate = (long * .3, long * .3 + 1.0) if s == 0 else (9, 9)
            for i in range(k + 1):
                u = long * i / k
                self.log(f, p + x * u + V((0, 0, lo - .4)), p + x * u + V((0, 0, 1.75)), .075 if i % k else .15, .075 if i % k else .15, "greda", True)
            z = lo - .1
            j = 0
            while z < 1.7:
                h = self.rnd.uniform(.05, .075) if self.full else .3
                for i in range(k):
                    u0, u1 = long * i / k, long * (i + 1) / k
                    if gate[0] < (u0 + u1) / 2 < gate[1]:
                        continue
                    o = .045 if (i + j) % 2 else -.045
                    self.log(f, p + x * u0 + n * o + V((0, 0, z)), p + x * u1 - n * o + V((0, 0, z)), .035, h, "greda")
                z += h * 1.05
                j += 1
            self.part.face("mrak", [f @ (p - n * .12 + V((0, 0, lo))), f @ (e - n * .12 + V((0, 0, lo))), f @ (e - n * .12 + V((0, 0, 1.75))), f @ (p - n * .12 + V((0, 0, 1.75)))])
        return self.roof(f, a, b, 1.75, 52, .5, "gable", "slama", .4)

    def granary(self, c, a, b, turn=0.0):
        """Tip E: žitnica podignuta na četiri kamena, da miševi ne dođu do žita."""
        m = self.frame(c, turn)
        up, down = self.levels(m, a, b)
        floor = up + .62
        for x in (-a / 2 + .2, a / 2 - .2):
            for y in (-b / 2 + .2, b / 2 - .2):
                q = m @ V((x, y, 0))
                z = self.ground(q.x, q.y)
                self.part.box("kamen", (q.x, q.y, z - .4), (.42, .42, floor - z + .2), self.rnd.random())
                self.part.box("tesan", (q.x, q.y, floor - .2), (.62, .62, .1), self.rnd.random())
        f = m @ Matrix.Translation((0, 0, floor))
        for y in (-b / 2 + .15, b / 2 - .15):
            self.log(f, (-a / 2 - .25, y, -.12), (a / 2 + .25, y, -.12), .2, .2, "brvno")
        self.part.face("daske", [f @ V(v) for v in ((-a / 2, b / 2, .02), (a / 2, b / 2, .02), (a / 2, -b / 2, .02), (-a / 2, -b / 2, .02))])
        self.cabin(Matrix(f) @ Matrix.Translation((0, 0, .06)), a, b, 1.6, {0: [(a * .5, .12, .75, 1.1, "door")]})
        return self.roof(f, a, b, 1.64, 52, .5, "gable", "simla", .4)

    # ---------- dvorište ----------
    def hay(self, c, r=1.5, h=3.2):
        """Plast sijena oko motke."""
        z, rnd = self.ground(*c) - .2, self.rnd
        prof = [(0, .82), (.18, 1), (.42, .95), (.66, .68), (.86, .34), (1, .06)]
        n = 14 if self.full else 8
        for (t0, k0), (t1, k1) in zip(prof, prof[1:]):
            for i in range(n):
                a0, a1 = i * 2 * math.pi / n, (i + 1) * 2 * math.pi / n
                f = lambda a, t, k: V((c[0] + math.cos(a) * r * k * (1 + .06 * math.sin(a * 3 + t * 5)), c[1] + math.sin(a) * r * k * (1 + .06 * math.sin(a * 2 + 1)), z + h * t))
                self.part.face("slama", [f(a0, t0, k0), f(a1, t0, k0), f(a1, t1, k1), f(a0, t1, k1)], [(i / 3, t0 * 2), ((i + 1) / 3, t0 * 2), ((i + 1) / 3, t1 * 2), (i / 3, t1 * 2)])
                if self.full:
                    for _ in range(5):  # vlati vire
                        a, t = a0 + rnd.random() * (a1 - a0), t0 + rnd.random() * (t1 - t0)
                        k = k0 + (k1 - k0) * (t - t0) / (t1 - t0)
                        p = f(a, t, k * .98)
                        d = V((math.cos(a) * .07, math.sin(a) * .07, -rnd.uniform(.25, .5)))
                        s = V((-math.sin(a), math.cos(a), 0)) * rnd.uniform(.03, .07)
                        self.part.face("slama", [p + d - s, p + d + s, p + s, p - s])
        self.log(Matrix.Identity(4), (*c, z + h * .9), (*c, z + h + .55), .07, .07, "greda", True)

    def wood(self, m, x, y, n=7, rows=5):
        g = m @ V((x, y, 0))
        z = self.ground(g.x, g.y)
        for r in range(rows):
            for i in range(n - r % 2):
                q = self.rnd.uniform(.12, .17)
                self.log(m, (x - .45 + self.rnd.uniform(-.05, .05), y + (i + (r % 2) * .5) * .17 - n * .085, z + r * .145), (x + .45, y + (i + (r % 2) * .5) * .17 - n * .085, z + r * .145), q, q, "greda", True)

    def stecci(self, spots):
        """Niski stećci uz crkvu: ploče, sanduci i jedan sljemenjak, bez teksta."""
        for i, (x, y, rot) in enumerate(spots):
            z = self.ground(x, y)
            m = Matrix.Translation((x, y, z)) @ Matrix.Rotation(rot, 4, "Z") @ Matrix.Rotation(self.rnd.uniform(-.06, .06), 4, "X") @ Matrix.Rotation(self.rnd.uniform(-.05, .05), 4, "Y")
            if i == 2:  # sljemenjak
                l, w, h = .85, .38, .55
                self.part.box("tesan", None, (l * 2, w * 2, h + .3), m=m @ Matrix.Translation((0, 0, -.3)))
                a, b, c, d, e, f = (m @ V(v) for v in ((-l - .05, -w - .05, h), (l + .05, -w - .05, h), (l + .05, w + .05, h), (-l - .05, w + .05, h), (-l - .02, 0, h + .42), (l + .02, 0, h + .42)))
                for q in ((a, b, f, e), (c, d, e, f), (b, c, f), (d, a, e), (d, c, b, a)):
                    self.part.face("tesan", list(q))
            else:
                self.part.box("tesan", None, (1.8, .9, .55) if i % 2 else (1.7, .8, .9), m=m @ Matrix.Translation((0, 0, -.3)))


def build(part, ground, layout, tools, full=True):
    """Kuće iz layout_1530.json po tipovima iz istraživanja; vraća tačke dima."""
    y = Yard(part, ground, tools, full)
    out = []
    for q in layout["houses"]:
        c, (a, b), t, turn = q["at"], q["size"], q["tip"], math.radians(q.get("turn", 0))
        kind, cover = q.get("krov", "gable"), q.get("pokrov", "simla")
        if t == "A":
            s = y.slope_house(c, a, b, kind, cover, turn=turn, across=q.get("zabat", False))
        elif t == "D":
            s = y.slope_house(c, a, b, "hip", cover, 2.15, turn, least=2.6, pitch=52, pair=True)
        elif t == "B":
            s = y.cabin_house(c, a, b, cover, kind, turn)
        elif t == "C":
            s = y.smith(c, a, b, turn)
        elif t == "staja":
            s = y.wattle(c, a, b, turn)
        else:
            s = y.granary(c, a, b, turn)
        out.append(s)
        if q.get("drva"):
            y.wood(y.frame(c, turn), a / 2 + 1.0, 0)
    for c, r, h in layout["plastovi"]:
        y.hay(c, r, h)
    return out


def church(part, ground, c, base, tools, full=True):
    """Crkva po drvorezu: jedan brod, polukružna apsida na istok, četvrtast toranj. Bez krsta."""
    y = Yard(part, ground, tools, full)
    rot = math.radians(15)
    m = Matrix.Translation((*c, 0)) @ Matrix.Rotation(rot, 4, "Z")
    pts = y.outline(m, 11, 6.5)
    side = [(s, base + 1.9, .28, .95, "win") for s in (3.4, 7.6)]
    part.ring("malter", pts, base - 3, base + 4.0, {0: side, 2: side}, trim="tesan", depth=.7, cell=1.0)
    part.quoins(pts, base, base + 3.9)
    f = m @ Matrix.Translation((0, 0, base))
    y.roof(f, 11, 6.5, 4.0, 52, .4, "gable", "simla", .25)
    for s in (1, -1):  # zidani zabati umjesto dasaka
        x = s * 5.5
        part.face("malter", [m @ V((x + s * .04, -s * 3.25, base + 3.9)), m @ V((x + s * .04, s * 3.25, base + 3.9)), m @ V((x + s * .04, 0, base + 4.0 + 3.25 * math.tan(math.radians(52)) - .1))])
    n = 8
    ap = [m @ V((5.5 + 2.3 * math.sin(math.pi * i / n), -2.3 * math.cos(math.pi * i / n), 0)) for i in range(n + 1)]
    ap = [(p.x, p.y) for p in ap]
    part.ring("malter", ap, base - 3, base + 3.1, {3: [(.45, base + 1.4, .24, .85, "win")]}, trim="tesan", depth=.6)
    tip = V((5.5, 0, base + 5.0))
    for i in range(n):
        p, q = (V((5.5 + 2.65 * math.sin(math.pi * k / n), -2.65 * math.cos(math.pi * k / n), base + 2.85)) for k in (i, i + 1))
        y.field(m, p, q, tip, tip, .205 if full else .5, (.09, .15) if full else (.3, .5), "simla", (.026, .055))
    t = m @ V((-5.5 - 1.75, 0, 0))
    tp = y.outline(Matrix.Translation((t.x, t.y, 0)) @ Matrix.Rotation(rot, 4, "Z"), 3.6, 3.6)
    part.ring("kamen", tp, base - 3, base + 9.0, {3: [(1.8, base + .05, 1.0, 2.0, "gate")], **{i: [(1.35, base + 7.2, .42, .95, "win"), (2.25, base + 7.2, .42, .95, "win")] for i in (0, 2)}, 1: [(1.8, base + 7.6, .42, .95, "win")]}, trim="tesan", depth=.8, cell=1.0)
    part.quoins(tp, base, base + 8.9)
    part.roof(tp, base + 9.0, 3.4, over=.4, flare=.45, split=full)
    part.finial((t.x, t.y, base + 12.3), .7, cross=False, ball=False)
    spots = [m @ V(v) for v in ((-1, -6.2, 0), (2.2, -6.8, 0), (4.8, -5.9, 0), (-3.8, -7.4, 0), (7.2, -7.6, 0), (1.2, -9.3, 0), (-1.6, 6.4, 0))]
    y.stecci([(p.x, p.y, rot + y.rnd.uniform(-.12, .12)) for p in spots])
