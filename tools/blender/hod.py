"""Ljudi u pokretu za oživljenu tvrđavu: ista tijela i odjeća kao u selo.py i dvor.py, s hodom, stajanjem i radom.

  blender -b -P tools/blender/hod.py -- <ph/model> <mpfb/sys> <slike> <konj.blend> <izlazni folder> [ko,ko,...]

Tipovi se u prizoru ponavljaju, pa je svaki napravljen dvaput: izbliza s tkanjem, kožom i kosom kao ljudi u logoru, a iz daljine lagan.
Lik se obuče u mirnom stavu, a kosti se zatim računaju za svaku sliku pokreta. Odjeća prati najbliže dijelove tijela.
Za svaki lik ostaje <ime>.npz, a tools/film/ljudi_zapis.py iz toga pravi public/film/ljudi/. Lica, boje i raspored su zamišljeni."""
import math
import random
import sys
import time
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent.parent)]
import ljudi  # noqa: E402
import selo  # noqa: E402
from ljudi import boxuv, coords, mesh, srgb  # noqa: E402
from narod import LAN, SUKNO, VUNA, arm, fist, gown, kaftan, leg, peasant  # noqa: E402
from selo import ALL, IMG, OUT  # noqa: E402

OUT = Path(OUT)
OUT.mkdir(parents=True, exist_ok=True)
FAR, NEAR = dict(fino=.13, dlake=(330, 4)), dict(fino=.8, dlake=(900, 6), mreza={"lan": 5600, "vuna": 9000})  # udio trouglova; broj dlaka po komadu i tačaka po dlaci
HAIRS = [NEAR["dlake"]]
TAKE = {}
pose_rig, hair = ljudi.rig_pose, ljudi.ribbons


def spy(rig, *pose):
    """Uz stav zapamti kosti i težine tijela prije nego što ih man() obriše."""
    body = max((o for o in bpy.data.objects if o.type == "MESH" and any(m.type == "ARMATURE" and m.object == rig for m in o.modifiers)), key=lambda o: len(o.data.vertices))
    names = {g.index: g.name for g in body.vertex_groups}
    pose_rig(rig, *pose)
    TAKE.update(bone={p.name: np.array(rig.matrix_world @ p.matrix) for p in rig.pose.bones}, rest={b.name: np.array(rig.matrix_world @ b.matrix_local) for b in rig.data.bones},
                up={b.name: b.parent.name if b.parent else None for b in rig.data.bones}, co=coords(body).copy(),
                weight=[{names[g.group]: g.weight for g in v.groups if names[g.group] in rig.data.bones and g.weight > .02} for v in body.data.vertices])


ljudi.rig_pose = spy


def few(strands, width, *a, **k):
    """Ograničen broj dlaka po komadu, zato širih: izdaleka se vidi samo masa."""
    most, m = HAIRS[0]
    n = max(1, len(strands) // most)
    thin = [([q[round(i * (len(q) - 1) / (m - 1))] for i in range(m)] if len(q) > m else q, f) for q, f in strands[::n]]
    long = float(np.median([sum((q - p).length for p, q in zip(s, s[1:])) for s, _ in thin])) if thin else 1.
    return hair(thin, max(width, min(width * min(5., n ** .62), long * .11)), *a, **k)  # kratka brada ostaje tanka


ljudi.ribbons = few


def merge(name):
    """Prsti idu sa šakom, lice s glavom: izdaleka se ne vidi, a kostiju je upola manje."""
    q = name
    while q:
        if q.startswith("wrist") or q == "head":
            return q
        q = TAKE["up"][q]
    return name


def tex_mean(name):
    p = Path(IMG) / f"{name}.png"
    if not p.exists():
        return None
    im = bpy.data.images.load(str(p), check_existing=True)
    w, h = im.size
    a = np.empty(w * h * 4, "f4")
    im.pixels.foreach_get(a)  # sRGB vrijednosti
    a = a.reshape(h, w, 4)
    return np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)


# ---------- pokret ----------
bump = lambda p, c, w: math.exp(-(((p - c + .5) % 1 - .5) / w) ** 2)


def stride(p, k=1.):
    """Ugao kuka, koljena i stopala u dijelu koraka p; 0 je kad peta dodirne tlo."""
    hip = 7 + 21 * k * math.cos(2 * math.pi * p) - 3 * bump(p, .92, .1)
    knee = 5 + 11 * k * bump(p, .13, .09) + 56 * k * bump(p, .72, .115)
    foot = 24 - 15 * k * bump(p, .0, .07) + 34 * k * bump(p, .60, .10)
    return [math.radians(v) for v in (hip, knee, foot)]


def sprint(p, k=1.):
    """Isto za trk: koljeno se digne visoko, a noga dugo odguruje."""
    hip = 13 + 31 * math.cos(2 * math.pi * (p + .05)) + 9 * bump(p, .86, .10)
    knee = 24 + 14 * bump(p, .13, .08) + 80 * bump(p, .63, .15)
    foot = 22 - 6 * bump(p, .0, .07) + 40 * bump(p, .42, .12)
    return [math.radians(v) for v in (hip, knee, foot)]


def legs(p, k=1., how=stride):
    out = []
    for s, x, q in (("L", 1, p), ("R", -1, (p + .5) % 1)):
        h, n, f = how(q, k)
        out += leg(s, (x * .035, -math.sin(h), -math.cos(h)), (x * .005, -math.sin(h - n), -math.cos(h - n)))
        out += [(f"foot.{s}", (x * .13, -math.cos(f - n * .75 + h * .4), -math.sin(f - n * .75 + h * .4)))]
    return out


def swing(s, p, k=1.):
    """Ruka se njiše suprotno od noge na istoj strani."""
    a = -.30 * k * math.cos(2 * math.pi * (p if s == "L" else p + .5))
    x = 1 if s == "L" else -1
    return arm(s, (x * .20, -.02 - a, -1), (x * .06, -.30 - a * 1.25, -1))


def walk(p, right=None, left=None, k=1., lean=.03):
    s = math.sin(2 * math.pi * p)
    return ([*legs(p, k), ("spine03", (-.02 * s, -lean, 1)), ("neck01", (.02 * s, -.10 - lean, 1)), *(left or swing("L", p, k)), *(right or swing("R", p, k))],
            [("spine02", (0, 0, 1), -5 * k * math.cos(2 * math.pi * p)), ("neck01", (0, 0, 1), 4 * k * math.cos(2 * math.pi * p))])


def idle(p, right, left, turn=28):
    """Stoji, prebacuje težinu i polako gleda lijevo pa desno."""
    a = 2 * math.pi * p
    s, look = math.sin(a), math.sin(a) * .75 + math.sin(2 * a) * .25
    feet = [*leg("L", (.09 + .02 * s, -.05, -1), (.05 + .02 * s, .05, -1)), *leg("R", (-.13 + .02 * s, .02, -1), (-.09 + .02 * s, .07, -1))]
    return ([*feet, ("spine03", (-.025 * s, -.03, 1)), ("neck01", (.01, -.11, 1)), *left, *right], [("neck01", (0, 0, 1), turn * look), ("spine02", (0, 0, 1), 6 * look)])


def chop(p):
    """Cijepa drva: diže sjekiru iznad glave, spusti je naglo, pa se zadrži."""
    keys = [(0, .0), (.10, .0), (.42, 1.), (.52, 1.), (.62, -.04), (.70, .03), (1, .0)]
    for (a, u), (b, v) in zip(keys, keys[1:]):
        if a <= p <= b:
            t = (p - a) / (b - a)
            t = t * t if a == .52 else t * t * (3 - 2 * t)
            h = u + (v - u) * t
            break
    m = lambda lo, hi: tuple(a + (b - a) * h for a, b in zip(lo, hi))
    feet = [*leg("L", (.20, -.22, -1), (.04, .06, -1)), *leg("R", (-.24, .10, -1), (-.12, .16, -1))]
    return ([*feet, ("spine03", m((0, -.62, 1), (0, .10, 1))), ("neck01", m((0, -.62, 1), (0, -.10, 1))),
             *arm("L", m((-.10, -.80, -.62), (.16, -.62, .78)), m((-.42, -.80, -.45), (-.42, .10, .90))), *arm("R", m((.10, -.80, -.62), (-.16, -.62, .78)), m((.42, -.80, -.45), (.42, .10, .90)))], [])


UPRIGHT = arm("R", (-.34, -.36, -.86), (-.10, -.78, .42))
BUCKET = arm("R", (-.22, .02, -1), (-.10, -.10, -1))
HUNG = arm("L", (.22, .02, -1), (.10, -.26, -1))
HILT = arm("L", (.34, -.10, -.93), (-.18, -.80, -.20))
BOTH, BOTHL = arm("R", (-.30, -.30, -1), (.28, -.95, -.18)), arm("L", (.30, -.30, -1), (-.28, -.95, -.18))  # nosi nešto pred sobom
DISTAFF = arm("L", (.30, -.45, -.85), (-.28, -.70, .55))
CLASP = [*arm("L", (.28, -.28, -.9), (-.60, -.72, .03)), *arm("R", (-.28, -.28, -.9), (.58, -.74, 0))]  # ruke sklopljene u pojasu


def blend(a, b, k):
    """Između dva stava iste ruke."""
    return [(n, tuple(x + (y - x) * k for x, y in zip(u, v))) for (n, u), (_, v) in zip(a, b)]


def soft(x, a, b):
    t = min(1., max(0., (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def talk(p, turn=12):
    """Priča: desna ruka se dva puta digne i otvori, pa se vrati."""
    a, up = 2 * math.pi * p, soft(p, .08, .18) * (1 - soft(p, .38, .48)) + .7 * soft(p, .60, .68) * (1 - soft(p, .82, .92))
    beat = .10 * math.sin(a * 6) * up
    aims, twists = idle(p, blend(HANGR_, arm("R", (-.40, -.45, -.80), (-.18, -.88, .30 + beat)), up), blend(HUNG, arm("L", (.34, -.30, -.90), (.05, -.90, -.10)), .55 * up), turn)
    return aims, [*twists, ("neck01", (1, 0, 0), 5 * math.sin(a * 3) * up)]


def spin(p):
    """Prede: desna ruka povlači nit i spušta vreteno, glava je nagnuta nad poslom."""
    a = 2 * math.pi * p
    pull = .5 - .5 * math.cos(a * 2)
    right = blend(arm("R", (-.42, -.15, -.9), (-.05, -.85, -.35)), arm("R", (-.40, -.40, -.8), (.20, -.90, .32)), pull)
    aims, twists = idle(p, right, blend(DISTAFF, arm("L", (.30, -.50, -.82), (-.24, -.68, .60)), pull), 5)
    aims = [(n, (0, -.17, 1)) if n == "spine03" else (n, (.04, -.44, 1)) if n == "neck01" else (n, d) for n, d in aims]
    return aims, twists


def forge(p):
    """Kuje: tri udarca, pa pogleda komad i odmori ruku."""
    h = 0.
    for k, (a, top) in enumerate(((.02, .16), (.24, .36), (.44, .56))):
        end = (.22, .42, .62)[k]
        if a <= p < top:
            h = soft(p, a, top)
        elif top <= p < end:
            h = max(0., 1 - ((p - top) / (end - .03 - top)) ** 2) if p < end - .03 else .05 * math.sin((p - end + .03) / .03 * math.pi)
    rest = soft(p, .66, .76) * (1 - soft(p, .92, 1.))
    right = blend(arm("R", (-.30, -.35, -.80), (-.05, -.95, .10)), arm("R", (-.62, -.05, .10), (-.12, .20, .95)), h)
    right = blend(right, arm("R", (-.26, -.02, -1), (-.10, -.45, -.85)), rest)
    left = blend(arm("L", (.26, -.42, -.85), (-.18, -.92, -.30)), arm("L", (.26, -.50, -.80), (-.10, -.88, .15)), rest)
    feet = [*leg("L", (.14, -.16, -1), (.05, .05, -1)), *leg("R", (-.16, .06, -1), (-.10, .14, -1))]
    return ([*feet, ("spine03", (.02, -.22 + .10 * h - .04 * rest, 1)), ("neck01", (0, -.52 + .16 * h + .08 * rest, 1)), *left, *right], [("spine02", (0, 0, 1), -9 * h)])


def swingy(p):
    """Dijete u trku: kratak brz korak, ruke savijene."""
    a = math.cos(2 * math.pi * p)
    arms_ = [*arm("L", (.26, .35 * a, -.9), (.10, -.75 + .3 * a, -.35 - .2 * a)), *arm("R", (-.26, -.35 * a, -.9), (-.10, -.75 - .3 * a, -.35 + .2 * a))]
    return walk(p, arms_[3:], arms_[:3], 1.05, .10)


HANGR_ = arm("R", (-.24, .04, -1), (-.10, -.30, -1))


# ---------- crtač iz poslanstva: njime posjetilac hoda kroz grad ----------
def run(p):
    a = math.cos(2 * math.pi * p)
    left = arm("L", (.26, .10 + .52 * a, -.80), (.02 - .16 * max(0, -a), -.86 + .30 * a, .22 - .34 * max(0, a)))
    right = arm("R", (-.26, .10 - .52 * a, -.80), (-.02 + .16 * max(0, a), -.86 - .30 * a, .22 - .34 * max(0, -a)))
    s = math.sin(2 * math.pi * p)
    return ([*legs(p, 1., sprint), ("spine03", (-.03 * s, -.17, 1)), ("neck01", (.02 * s, -.16, 1)), *left, *right], [("spine02", (0, 0, 1), -10 * a), ("neck01", (0, 0, 1), 9 * a)])


def climb(p):
    """Uz stijenu: suprotna ruka i noga idu gore, pa se tijelo povuče za njima."""
    u = .5 - .5 * math.cos(2 * math.pi * p)
    reach = lambda s, x, k: blend(arm(s, (x * .52, -.62, -.28), (x * .02, -.55, .84)), arm(s, (x * .30, -.62, .72), (x * -.02, -.42, .90)), k)
    foot = lambda s, x, k: [(n, tuple(a + (b - a) * k for a, b in zip(u_, v_))) for (n, u_), (_, v_) in zip(leg(s, (x * .20, -.30, -1), (x * .08, .10, -1)), leg(s, (x * .42, -.96, -.12), (x * .10, .22, -1)))]
    return ([*foot("L", 1, 1 - u), *foot("R", -1, u), ("spine03", (.05 * (u - .5), -.12, 1)), ("neck01", (0, .06, 1)), *reach("L", 1, u), *reach("R", -1, 1 - u)], [("spine02", (0, 0, 1), 10 * (u - .5))])


def sketch(p):
    """Crta: tabla leži na lijevoj podlaktici, desna povlači, a pogled ide na tvrđavu pa na papir."""
    a, up = 2 * math.pi * p, soft(p, .52, .60) * (1 - soft(p, .84, .92))
    draw = (1 - up) * .09
    right = arm("R", (-.30, -.26, -.90), (.42 + draw * math.sin(a * 9), -.86, .10 + draw * .5 * math.cos(a * 13)))
    aims, twists = idle(p, right, arm("L", (.30, -.26, -.92), (-.84, -.52, .02)), 0)
    aims = [(n, (.02, -.10, 1)) if n == "spine03" else (n, (0, -.52 + .46 * up, 1)) if n == "neck01" else (n, d) for n, d in aims]
    return aims, [("neck01", (0, 0, 1), -8 * (1 - up))]


# ---------- pozdrav i zaustavljanje ----------
def greet(name):
    """Nakloni se; ko ima slobodnu ruku, prinese je srcu."""
    _, _, _, kind, clips = CAST[name]
    fn = clips.get("stoji", clips.get("radi"))[0]
    free = None if name in ("gradjanka", "fratar", "vlastelinka") else {None: "R", "ploca": "R", "koplje": "L", "stap": "L", "vedro": "L"}.get(kind)
    heart = free and arm(free, ((1 if free == "L" else -1) * .44, -.34, -.84), ((-1 if free == "L" else 1) * .74, -.58, .34))

    def clip(p):
        k = soft(p, .06, .34) * (1 - soft(p, .60, .92))
        aims, twists = fn(0.)
        hold = [a for a in aims if free and a[0].endswith(f".{free}") and a[0].startswith(("upperarm", "lowerarm", "wrist"))]
        aims = [a for a in aims if a not in hold]
        low = lambda d, by: (d[0], d[1] - by * k, d[2])
        aims = [(n, low(d, .20)) if n == "spine03" else (n, low(d, .52)) if n == "neck01" else (n, d) for n, d in aims]
        return [*aims, *(blend(hold, heart, k) if hold else [])], twists
    return clip


def halt(p):
    """Straža zaustavlja: korak naprijed, dlan ispružen, koplje uspravno."""
    s = math.sin(2 * math.pi * p)
    feet = [*leg("L", (.10, -.34, -1), (.03, -.02, -1)), *leg("R", (-.14, .16, -1), (-.08, .30, -1))]
    return ([*feet, ("spine03", (-.01 * s, -.08, 1)), ("neck01", (0, -.06, 1)), *arm("L", (.26, -.92, -.18 + .02 * s), (.02, -.86, .50), (0, .10, 1)), *UPRIGHT], [("spine02", (0, 0, 1), -10)])

# ---------- likovi ----------
MAN, WOMAN = dict(brada=.03), dict(gender=0., cupsize=.48, brow="eyebrow001")
SHOE = dict(cipele=0x2b1e16)
# Crte lica: oblici iz MakeHumana (CC0), da dva tipa ne liče jedan na drugog
FACE = {
    "straza1": {"head/head-rectangular": .5, "nose/nose-hump-incr": .45, "chin/chin-width-incr": .35, "cheek/lr-cheek-bones-incr": .4},
    "straza2": {"head/head-square": .6, "nose/nose-scale-horiz-incr": .5, "nose/nose-curve-convex": .4, "chin/chin-jaw-drop-incr": .3, "eyes/lr-eye-bag-incr": .5, "neck/neck-scale-horiz-incr": .4},
    "zena": {"head/head-oval": .6, "nose/nose-scale-horiz-decr": .35, "nose/nose-point-up": .25, "cheek/lr-cheek-volume-incr": .35, "mouth/mouth-lowerlip-volume-incr": .3},
    "drvosjeca": {"head/head-round": .5, "nose/nose-scale-vert-incr": .4, "nose/nose-width3-incr": .5, "forehead/forehead-scale-vert-decr": .4, "cheek/lr-cheek-volume-incr": .4},
    "vlastelin": {"head/head-oval": .5, "head/head-scale-vert-incr": .3, "nose/nose-hump-incr": .6, "nose/nose-scale-horiz-decr": .4, "chin/chin-prominent-incr": .4, "cheek/lr-cheek-bones-incr": .5, "eyes/lr-eye-scale-decr": .3},
    "vojnik1": {"head/head-triangular": .4, "nose/nose-hump-incr": .7, "nose/nose-point-down": .4, "eyes/lr-eye-height2-decr": .4, "cheek/lr-cheek-inner-decr": .5},
    "vojnik2": {"head/head-round": .6, "nose/nose-scale-horiz-incr": .4, "nose/nose-width1-incr": .5, "chin/chin-width-incr": .5, "mouth/mouth-scale-horiz-incr": .3, "neck/neck-double-incr": .3},
    "kmet": {"head/head-rectangular": .4, "cheek/lr-cheek-inner-decr": .7, "cheek/lr-cheek-bones-incr": .6, "nose/nose-scale-vert-incr": .5, "eyes/lr-eye-bag-incr": .7, "chin/chin-triangle": .4},
    "mladic": {"head/head-oval": .4, "nose/nose-curve-concave": .4, "nose/nose-point-up": .35, "chin/chin-width-decr": .3, "eyes/lr-eye-scale-incr": .3, "ears/lr-ear-wing-incr": .7},
    "starica": {"head/head-invertedtriangular": .3, "cheek/lr-cheek-inner-decr": .8, "nose/nose-hump-incr": .6, "nose/nose-point-down": .5, "mouth/mouth-upperlip-volume-decr": .7, "mouth/mouth-lowerlip-volume-decr": .6, "chin/chin-prominent-incr": .5, "eyes/lr-eye-bag-incr": .8},
    "dijete": {"head/head-round": .5, "cheek/lr-cheek-volume-incr": .5, "nose/nose-point-up": .5},
    "kovac": {"head/head-square": .8, "nose/nose-width2-incr": .7, "nose/nose-scale-horiz-incr": .6, "chin/chin-width-incr": .6, "forehead/forehead-trans-forward": .4, "neck/neck-scale-horiz-incr": .8, "ears/lr-ear-scale-incr": .4},
    "trgovac": {"head/head-round": .7, "head/head-fat-incr": .5, "cheek/lr-cheek-volume-incr": .6, "nose/nose-volume-incr": .5, "neck/neck-double-incr": .6, "chin/chin-height-decr": .3},
    "gradjanka": {"head/head-round": .3, "nose/nose-scale-vert-decr": .3, "nose/nose-width3-decr": .4, "cheek/lr-cheek-bones-incr": .4, "mouth/mouth-scale-horiz-decr": .3, "eyes/lr-eye-scale-incr": .25},
    "cobanin": {"head/head-rectangular": .7, "head/head-scale-vert-incr": .4, "nose/nose-hump-incr": .8, "nose/nose-scale-depth-incr": .4, "cheek/lr-cheek-inner-decr": .7, "eyes/lr-eye-height2-decr": .5, "ears/lr-ear-scale-vert-incr": .5},
    "fratar": {"head/head-oval": .7, "nose/nose-greek-incr": .5, "chin/chin-cleft-incr": .5, "cheek/lr-cheek-inner-decr": .4, "mouth/mouth-scale-horiz-decr": .3, "forehead/forehead-scale-vert-incr": .5},
    "vlastelinka": {"head/head-oval": .8, "nose/nose-greek-incr": .4, "nose/nose-scale-horiz-decr": .4, "chin/chin-width-decr": .4, "cheek/lr-cheek-bones-incr": .5, "mouth/mouth-cupidsbow-incr": .4, "neck/neck-scale-vert-incr": .4},
    "subasa": {"head/head-diamond": .4, "head/head-fat-incr": .4, "nose/nose-hump-incr": .7, "nose/nose-volume-incr": .4, "nose/nose-point-down": .4, "eyes/lr-eye-bag-incr": .6, "cheek/lr-cheek-volume-incr": .3},
}
SEED = {"crtac": 3}  # ista kapa kao u logoru
CAST = {
    # isti čovjek koji u logoru pokazuje na tvrđavu; na leđima nosi crtaću tablu
    "crtac": (dict(age=.62, koza="koza1", kosa=0x3a2716, brada=.045, height=.52), dict(prsluk=0x8a5a1c, hlace=0x6d1f1a, prorez=0xb98a3a, podstava=0xd8c9a4, carape=0xb7a684, kapa=0x1c1718, pero=0xe8e0d0), [fist("L", 34), fist("R", 30)], "ploca",
              {"stoji": (lambda p: idle(p, HANGR_, HUNG, 26), 24, 9.), "hod": (walk, 32, 1.06), "trci": (run, 24, .68, dict(korak=2.75, skok=lambda p: .055 * max(0., math.cos(4 * math.pi * (p - .44))))),
               "penje": (climb, 24, 1.7, dict(korak=.95, lebdi=True)), "crta": (sketch, 72, 11., dict(ploca="wrist.L"))}),
    "straza1": (dict(age=.55, koza="koza3", kosa=0x4a3524, duzina=.08, height=.53, muscle=.7, brada=.014), dict(kroj=gown(0xb3a688, .46, .05, 0x5a4a3a, "lan", kapa=0x55524e), pojas=0x3a2617, **SHOE), [fist("L", 30), fist("R")], "koplje",
                {"hod": (lambda p: walk(p, UPRIGHT), 24, 1.16), "stoji": (lambda p: idle(p, UPRIGHT, HUNG), 24, 13.)}),
    "straza2": (dict(age=.68, koza="koza1", kosa=0x5a4a3c, duzina=.08, height=.5, muscle=.72, brada=.032), dict(kroj=gown(0x5e3a2c, .44, .05, 0x4a4034, "vuna", kapa=0x4a3428), pojas=0x2a1a10, **SHOE), [fist("L", 30), fist("R")], "koplje",
                {"hod": (lambda p: walk(p, UPRIGHT, k=.92), 24, 1.24), "stoji": (lambda p: idle(p, UPRIGHT, HILT, 36), 24, 16.)}),
    "zena": (dict(age=.45, koza="koza4", kosa=0x5a3d26, height=.44, **WOMAN), dict(kroj=peasant((LAN, 0, 0), rub=.07, haljina=True, gunj=0x6b2f2a, pregaca=0xb3a585), pojas=0x6a2a24, pojas_od="vuna", rubac=0xefe9da, cipele=0x4a3422), [fist("L", 30), fist("R")], "vedro",
             {"hod": (lambda p: walk(p, BUCKET, arm("L", (.42, -.05, -.9), (.30, -.25, -.9)), .72, .02), 24, 1.12), "stoji": (lambda p: idle(p, BUCKET, HUNG, 22), 24, 11.)}),
    "drvosjeca": (dict(age=.6, koza="koza1", kosa=0x4a3524, duzina=.10, height=.46, muscle=.75, **MAN), dict(kroj=peasant((LAN, 0xb7ab92, 0xa39a84), kapa=0x5a4a3a), pojas=0x5c2420, pojas_od="vuna", cipele=0x4a3422, zavrnuto=.10), [fist("L"), fist("R")], "sjekira",
                  {"radi": (chop, 30, 3.1)}),
    "vlastelin": (dict(age=.62, koza="koza1", kosa=0x5a4636, duzina=.13, height=.55, muscle=.6, brada=.034), dict(kroj=gown(0x4a2018, .30, .07, 0x2a2430, kapa=0x5c1f1a, obrub=0x9a6a3a, ogrtac=0x8e2a22, krzno=0x9a5a2c, postava=0x6b4a30), pojas=0x2a1a10, ogrtac_do=.2, **SHOE), [fist("L", 40), fist("R", 30)], None,
                  {"stoji": (lambda p: idle(p, arm("R", (-.30, .05, -1), (.10, -.45, -.85)), HILT, 30), 24, 14.), "hod": (lambda p: walk(p, None, HILT, .85), 24, 1.26)}),
    "vojnik1": (dict(age=.5, koza="koza3", kosa=0x1e1612, height=.52, muscle=.7, brada=.02), dict(kroj=kaftan(0x2f4560, .34, 0xded6c2, .92, 0x8a7a5c), pojas=0x8a2a24, pojas_od="lan", obod=.075, cipele=0x5a2c18), [fist("L", 30), fist("R")], "koplje",
                {"hod": (lambda p: walk(p, UPRIGHT), 24, 1.18), "stoji": (lambda p: idle(p, UPRIGHT, HUNG), 24, 12.)}),
    "vojnik2": (dict(age=.6, koza="koza1", kosa=0x1a1412, height=.5, muscle=.7, brada=.03), dict(kroj=kaftan(0x8a6a2c, .34, 0xe2dac8, .92, 0x7a2430), pojas=0x3a4a5a, pojas_od="lan", obod=.075, cipele=0x5a2c18), [fist("L", 45), fist("R", 35)], None,
                {"hod": (lambda p: walk(p, None, HILT), 24, 1.22), "stoji": (lambda p: idle(p, arm("R", (-.24, .06, -1), (-.10, -.30, -1)), HILT, 40), 24, 15.)}),
    # narod u podgrađu, isti ljudi kao na snimljenim mjestima (selo.py)
    "kmet": (dict(age=.64, koza="koza1", kosa=0x6a5a48, duzina=.10, height=.42, muscle=.6, **MAN), dict(kroj=peasant((LAN, 0xb7ab92, 0xa39a84), gunj=SUKNO, kapa=0x5a4a3a), pojas=0x5c2420, pojas_od="vuna", cipele=0x4a3422, zavrnuto=.03), [fist("L", 60), fist("R", 60)], "granje",
             {"hod": (lambda p: walk(p, arm("R", (-.26, -.42, -.72), (.16, -.30, .93)), arm("L", (.26, -.42, -.72), (-.16, -.30, .93)), .78, .24), 24, 1.3), "stoji": (lambda p: idle(p, arm("R", (-.26, -.42, -.72), (.16, -.30, .93)), arm("L", (.26, -.42, -.72), (-.16, -.30, .93)), 24), 24, 9.)}),
    "mladic": (dict(age=.42, koza="koza3", kosa=0x6a4a2c, duzina=.07, height=.5, muscle=.68), dict(kroj=peasant((0xc4b797, 0xa89c82, 0x968c76), prljavo=.6), pojas=0x4a3a28, cipele=0x4a3422, zavrnuto=.16), [fist("L", 30), fist("R", 30)], "kamen",
               {"hod": (lambda p: walk(p, BOTH, BOTHL, .8, -.07), 24, 1.2), "stoji": (lambda p: idle(p, BOTH, BOTHL, 26), 24, 8.)}),
    "starica": (dict(age=.92, koza="koza6", kosa=0x9a948a, height=.34, weight=.6, gender=0., cupsize=.5, brow="eyebrow001"), dict(kroj=peasant((0xc2b697, 0, 0), rub=.05, haljina=True, gunj=0x4a4038, pregaca=0x6a5f50), pojas=0x3a3028, pojas_od="vuna", rubac=0x5a4d44, ogrtac=VUNA, ogrtac_do=.78, ogrtac_oko=1.75, cipele=0x4a3422), [fist("L", 55), fist("R", 45)], "preslica",
                {"radi": (spin, 40, 7.)}),
    "dijete": (dict(gender=1., age=.20, koza="koza5", kosa=0x8a6a42, duzina=.09, height=.45, muscle=.45, brow="eyebrow001"), dict(kroj=peasant((LAN, 0, 0), rub=.24, haljina=True, prljavo=.7), pojas=0x5a4a34, pojas_od="lan", bos=1), [fist("L", 40), fist("R", 40)], None,
               {"hod": (swingy, 20, .62), "stoji": (lambda p: idle(p, HANGR_, blend(HUNG, arm("L", (.65, -.55, -.35), (.45, -.85, -.05)), soft(p, .3, .4) * (1 - soft(p, .6, .7))), 34), 24, 6.)}),
    "kovac": (dict(age=.6, koza="koza1", kosa=0x33261c, duzina=.06, height=.5, muscle=.85, weight=.62, **MAN), dict(kroj=peasant((0xb3a688, 0x8a7f6a, 0x8a806c), kozna=0x5a3f2a, kapa=0x3a2c22, prljavo=.8), pojas=0x3a2617, cipele=0x33241a, zavrnuto=.20), [fist("L"), fist("R")], "cekic",
              {"radi": (forge, 60, 4.2)}),
    "trgovac": (dict(age=.55, koza="koza1", kosa=0x33241a, duzina=.12, height=.5, weight=.64, brada=.022), dict(kroj=gown(0x2f3e57, .36, .07, 0x4a2a24, kapa=0x3a2620, obrub=0x5a4630), pojas=0x2e1c10, **SHOE), [("L", (18, 24, 30, 34)), ("R", (16, 22, 28, 32))], None,
                {"stoji": (talk, 40, 9.), "hod": (lambda p: walk(p, k=.9), 24, 1.24)}),
    "gradjanka": (dict(age=.46, koza="koza5", kosa=0x6a4326, height=.5, gender=0., cupsize=.5, brow="eyebrow001"), dict(kroj=gown(0x7d2f28, .03, .09, obrub=0x4a1c18), pojas=0x2e1c10, rubac=0xefe9da, **SHOE), [fist("L", 40), fist("R", 40)], None,
                  {"stoji": (lambda p: idle(p, CLASP[3:], CLASP[:3], 18), 24, 10.), "hod": (lambda p: walk(p, CLASP[3:], CLASP[:3], .72, .02), 24, 1.16)}),
    "cobanin": (dict(age=.7, koza="koza2", kosa=0x6b5f50, duzina=.13, height=.52, **MAN), dict(kroj=peasant((0xc2b697, 0xada183, 0x8f8570), gunj=0x4a3a2c, kapa=0x4a3c30, vrh=.11), pojas=0x3a2617, cipele=0x4a3422, ogrtac=0x8f836e, ogrtac_do=.45, ogrtac_oko=1.95, obod=.06), [fist("L", 40), fist("R")], "stap",
                {"stoji": (lambda p: idle(p, UPRIGHT, HUNG, 40), 24, 17.), "hod": (lambda p: walk(p, UPRIGHT, k=.85), 24, 1.3)}),
    "fratar": (dict(age=.68, koza="koza2", kosa=0x5f564c, duzina=.045, tonzura=1, height=.46, weight=.6), dict(kroj=gown(0x6f675c, .03, .08), pojas=0xd8cdb0, pojas_od="lan", kapuljaca=1, cipele=0x4a3422), [fist("L", 40), fist("R", 40)], None,
               {"stoji": (lambda p: idle(p, CLASP[3:], CLASP[:3], 16), 24, 13.), "hod": (lambda p: walk(p, CLASP[3:], CLASP[:3], .74, .06), 24, 1.28)}),
    "vlastelinka": (dict(age=.48, koza="koza5", kosa=0x6a4326, height=.52, gender=0., cupsize=.5, brow="eyebrow001"), dict(kroj=gown(0x2c4438, .02, .10, obrub=0x8a6a34, ogrtac=0x26354a, postava=0x6b4a30), pojas=0xa8894a, rubac=0xf1ecdf, ogrtac_do=.10, ogrtac_oko=1.9, **SHOE), [fist("L", 40), fist("R", 40)], None,
                    {"stoji": (lambda p: idle(p, CLASP[3:], CLASP[:3], 24), 24, 12.), "hod": (lambda p: walk(p, CLASP[3:], CLASP[:3], .68, .01), 24, 1.2)}),
    "subasa": (dict(age=.62, koza="koza1", kosa=0x241a14, duzina=.05, height=.52, weight=.62, brada=.035), dict(kroj=kaftan(0x7a2430, .06, velik=1.25, preko=0x2e4a45), pojas=0xc9b98a, pojas_od="lan", obod=.075, cipele=0x7a3a1c), [fist("L", 50), fist("R", 30)], None,
               {"stoji": (lambda p: talk(p, 26), 40, 11.), "hod": (lambda p: walk(p, None, HILT, .85), 24, 1.26)}),
}


def board(bones):
    """Mjesto table na leđima, u stavu u kojem je lik obučen: osa x je duža strana, z je prema papiru."""
    return put(bones["spine03"].lerp(bones["neck01"], .42) + Vector((0, .168, -.10)), Vector((.93, 0, -.36)), Vector((0, 1, .10)))


def put(o, x, z):
    x = x.normalized()
    z = (z - x * z.dot(x)).normalized()
    return Matrix.Translation(o) @ Matrix([[*v] for v in zip(x, z.cross(x), z)]).to_4x4()


def lap(bones, left, right):
    """Tabla dok crta: leži na lijevom dlanu, a papir je tik ispod prstiju desne ruke i nagnut prema licu."""
    palm, wrist = Matrix(left) @ bones["finger3-1.L"], Matrix(left) @ bones["wrist.L"]
    tip = Matrix(right) @ bones["finger2-3.R"]
    along, across = (palm - wrist).normalized(), tip - palm
    face = Vector((0, .62, .78))
    z = (face - across * face.dot(across) / across.length_squared).normalized()
    print("tabla: od dlana do prsta", round(across.length, 3), "nagib", [round(q, 2) for q in z])
    return put(palm.lerp(tip, .55) - z * .030, along, z)


def strap(obs, bones):
    """Remen table: ide preko desnog ramena i grudi do lijevog boka, i prati tijelo kao odjeća."""
    coat = max((o for o in obs if o.data.materials[0].name.split(".")[0] in ("barsun", "vuna")), key=lambda o: coords(o)[:, 2].max() if o.data.materials[0].name.startswith("barsun") else 0)
    tree = BVHTree.FromPolygons([x.co.copy() for x in coat.data.vertices], [tuple(f.vertices) for f in coat.data.polygons])
    high, low = bones["upperarm01.R"].lerp(bones["neck01"], .42) + Vector((0, 0, .02)), bones["upperleg01.L"] + Vector((.06, 0, .16))
    mid, axis = (high + low) / 2, (high - low).normalized()
    pts = []
    for k in range(41):
        a = 2 * math.pi * k / 40
        d = (axis * math.cos(a) + Vector((0, -1, 0)) * math.sin(a)).normalized()
        hit = tree.ray_cast(mid + d * .55, -d, .55)[0]
        pts.append((hit if hit else pts[-1] if pts else mid + d * .2) + d * .007)
    for _ in range(3):
        pts = [pts[0], *[(p + q * 2 + s) / 4 for p, q, s in zip(pts, pts[1:], pts[2:])], pts[-1]]
    side = axis.cross(Vector((0, -1, 0))).normalized()
    V, F = [], []
    for k, p in enumerate(pts):
        out = (p - mid).normalized()
        V += [p - side * .017, p - side * .016 + out * .005, p + side * .016 + out * .005, p + side * .017]
    F = [(k * 4 + j, k * 4 + j + 1, k * 4 + 5 + j, k * 4 + 4 + j) for k in range(len(pts) - 1) for j in range(3)]
    o = mesh("remen", V, F, "kozac", srgb(0x4a2a18))
    boxuv(o, .3)
    return o


def tools_of(kind, bones):
    """Predmeti u stavu u kojem je lik obučen, svaki uz kost koju prati."""
    n, grip = len(ALL), lambda s: bones[f"finger3-1.{s}"].lerp(bones[f"finger3-3.{s}"], .4)
    hand, bone = grip("R"), "wrist.R"
    if kind == "koplje":
        selo.ground = lambda *a: .06
        selo.spear(hand, 2.35, (.0, .0))
    elif kind == "sjekira":
        d = Vector((.0, -.94, .34)).normalized()
        selo.tube([hand - d * .10 + d * .80 * k / 6 for k in range(7)], .017, "drvo", srgb(0x9a7c58), 8)
        e, u = hand + d * .66, Vector((0, d.z, -d.y))
        V = [e + d * a + u * b + Vector((c, 0, 0)) for a, b, c in ((-.04, .02, .012), (.05, .02, .012), (.09, -.13, .001), (-.08, -.13, .001), (-.04, .02, -.012), (.05, .02, -.012), (.09, -.13, -.001), (-.08, -.13, -.001))]
        ALL.append(mesh("sjekira", V, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], "gvozdje", srgb(0x8a8a88)))
    elif kind == "vedro":
        c = hand + Vector((0, 0, -.42))
        prof = [(0, 0), (.115, 0), (.145, .27), (.130, .27), (.120, .19), (0, .19)]
        V = [c + Vector((math.cos(a) * r, math.sin(a) * r, z)) for r, z in prof for a in (2 * math.pi * i / 16 for i in range(16))]
        F = [(j * 16 + i, j * 16 + (i + 1) % 16, (j + 1) * 16 + (i + 1) % 16, (j + 1) * 16 + i) for j in range(len(prof) - 1) for i in range(16)]
        col = [srgb(0x7c5d3c) if j < 4 else srgb(0x38505a) for j in range(len(prof)) for _ in range(16)]
        ALL.append(mesh("vedro", V, F, "drvo", tints=col))
        selo.tube([c + Vector((.137 * math.cos(a), 0, .26 + .17 * math.sin(a))) for a in (math.pi * i / 10 for i in range(11))], .007, "gvozdje", srgb(0x4a4a48), 6)
    elif kind == "stap":
        selo.ground = lambda *a: .06
        selo.spear(hand, 1.75, (.0, .0), False)
    elif kind == "kamen":
        selo.stone(hand.lerp(grip("L"), .5) + Vector((0, -.02, .07)), 1.25)
    elif kind == "cekic":
        d, x = Vector((0, -.35, 1)).normalized(), Vector((0, -1, -.35)).normalized()
        selo.tube([hand - d * .10, hand + d * .27], [.013, .012], "drvo", srgb(0x9a7c58), 8)
        selo.tube([hand + d * .27 - x * .07, hand + d * .27 - x * .069, hand + d * .27 + x * .075, hand + d * .27 + x * .076], [.01, .030, .027, .01], "gvozdje", (.16, .15, .14), 8)
    elif kind == "granje":  # naramak drva na leđima, svezan užetom
        bone, c, rnd = "spine03", bones["spine03"].lerp(bones["neck01"], .45) + Vector((0, .25, .02)), random.Random(5)
        for _ in range(26):
            a, q = rnd.uniform(0, 6.28), rnd.uniform(0, .13) ** .8
            m = c + Vector((rnd.uniform(-.06, .06), math.cos(a) * q, math.sin(a) * q))
            L, sway = rnd.uniform(.38, .56), [rnd.uniform(-.03, .03) for _ in range(4)]
            selo.tube([m + Vector((L * t, sway[k], sway[3 - k])) for k, t in enumerate((-1, -.35, .35, 1))], [.013 * rnd.uniform(.7, 1.3), .014, .012, .007], "kora", srgb(0x8a7458), 6)
        for x in (-.22, .22):
            selo.tube([c + Vector((x, math.cos(a) * .165, math.sin(a) * .165)) for a in (6.2832 * k / 14 for k in range(15))], .007, "lan", srgb(0x9a8256), 5)
    elif kind == "ploca":  # tabla za crtanje s papirom i svitkom, na remenu preko leđa
        bone = "ploca"
        c = board(bones)
        for size, off, mat, tint in (((.21, .155, .008), 0., "drvo", srgb(0x8a6a48)), ((.185, .132, .003), .0105, "lan", srgb(0xe9dfc6))):
            V = [Vector((a * size[0], b * size[1], n * size[2] + off)) for a, b, n in ((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1))]
            ALL.append(mesh("tabla", [c @ v for v in V], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mat, tint, smooth=False))
            boxuv(ALL[-1], .3)
        m = len(ALL)
        roll = [c @ Vector((t, .172, .020)) for t in (-.19, -.18, 0, .18, .19)]
        selo.tube(roll, [.019, .023, .023, .023, .019], "lan", srgb(0xe2d6b8), 12)
        for t in (-.08, .09):
            selo.tube([c @ Vector((t, .172 + math.cos(a) * .0245, .020 + math.sin(a) * .0245)) for a in (6.2832 * k / 10 for k in range(11))], .003, "kozac", srgb(0x4a2a18), 5)
        new, ALL[n:] = [("ploca", o) for o in ALL[n:m]] + [("spine03", o) for o in ALL[m:]], []  # svitak ostaje na leđima i dok crta
        return new
    elif kind == "preslica":  # preslica u lijevoj, vreteno visi s desne
        h, e, wool = grip("L"), hand, srgb(0xe0d8c4)
        selo.tube([h - Vector((0, 0, .34)), h, h + Vector((0, 0, .36))], [.010, .011, .009], "drvo", srgb(0x9a7c58), 8)
        selo.blob(h + Vector((0, 0, .40)), (.055, .055, .13), "vuna", wool, 3, .3)
        m = len(ALL)
        selo.tube([e, e - Vector((0, 0, .34))], .0022, "lan", wool, 5)
        selo.tube([e - Vector((0, 0, .34)), e - Vector((0, 0, .40)), e - Vector((0, 0, .44)), e - Vector((0, 0, .52))], [.004, .016, .010, .003], "drvo", srgb(0x7a5c3c), 8)
        new, ALL[n:] = [("wrist.L", o) for o in ALL[n:m]] + [("wrist.R", o) for o in ALL[m:]], []
        return new
    new, ALL[n:] = [(bone, o) for o in ALL[n:]], []
    return new


def weights(V, G, H):
    """Težine po kostima iz najbližih tačaka tijela; ispod kuka šire, da suknja ide između nogu. G: 0 smije pratiti ruku, 1 ne smije; H: kost koju prati predmet, ili prazno."""
    names = sorted({merge(k) for q in TAKE["weight"] for k in q}) + (["ploca"] if "ploca" in H else [])
    index, rest, bone = {n: i for i, n in enumerate(names)}, TAKE["rest"], TAKE["bone"]
    W = np.zeros((len(TAKE["co"]), len(names)), "f4")
    P = np.zeros((len(TAKE["co"]), 4))
    co = np.c_[TAKE["co"], np.ones(len(TAKE["co"]))]
    move = {k: bone[k] @ np.linalg.inv(rest[k]) for k in bone}
    for i, q in enumerate(TAKE["weight"]):
        s = sum(q.values())
        for k, w in q.items():
            W[i, index[merge(k)]] += w / s
            P[i] += move[k] @ co[i] * (w / s)
    ok = np.flatnonzero(W.sum(1) > .5)
    kd = KDTree(len(ok))
    for j, i in enumerate(ok):
        kd.insert(P[i, :3], j)
    kd.balance()
    arms = [index[k] for k in names if k.startswith(("lowerarm", "wrist", "upperarm"))]
    free = [j for j, i in enumerate(ok) if W[i, arms].sum() < .05]
    kdb = KDTree(len(free))
    for j in free:
        kdb.insert(P[ok[j], :3], j)
    kdb.balance()
    hip = bone["upperleg01.L"][2, 3]
    S = np.zeros((len(V), len(names)), "f4")
    for i, v in enumerate(V):
        if H[i]:
            S[i, index[H[i]]] = 1
            continue
        low = max(0., min(1., (hip + .05 - v[2]) / .25)) if G[i] == 1 else 0.
        near_ = (kdb if G[i] == 1 else kd).find_n(v, 6 if low == 0 else 70)
        sig = .03 + .055 * low
        for _, j, d in near_:
            S[i] += W[ok[j]] * math.exp(-((d - near_[0][2]) / sig) ** 2)
    S /= S.sum(1)[:, None]
    top = np.argsort(-S, 1)[:, :4]
    sw = np.take_along_axis(S, top, 1)
    sw /= sw.sum(1)[:, None]
    return names, S, top, sw


def skeleton(look, names):
    """Ista osoba s novim kosturom, da se stavovi računaju bez odjeće."""
    macro = {"gender": 1.0, "age": .62, "muscle": .58, "weight": .5, "proportions": .6, "height": .5, "cupsize": .5, "firmness": .5, "race": {"asian": 0., "caucasian": 1., "african": 0.}}
    macro.update({k: v for k, v in look.items() if k in macro})
    b = ljudi.HumanService.create_human(mask_helpers=False, detailed_helpers=True, extra_vertex_groups=True, feet_on_ground=True, scale=.1, macro_detail_dict=macro)
    ljudi.features(b, look)
    rig = ljudi.HumanService.add_builtin_rig(b, "default_no_toes")
    bpy.context.view_layer.update()
    print("razlika kostura", round(float(max(np.abs(np.array(rig.matrix_world @ rig.data.bones[k].matrix_local) - TAKE["rest"][k]).max() for k in names if k != "ploca")), 4))
    return rig


def conceal(obs, bones):
    """Skloni kožu i kosu ispod odjeće: pri manjem broju trouglova bi mjestimično provirile kroz platno."""
    kind = lambda o: o.data.materials[0].name.split(".")[0]
    skins = [o for o in obs if kind(o).startswith("koza")]
    cloth = [o for o in obs if kind(o) in ("lan", "vuna", "barsun", "kozac")]
    v = np.concatenate([coords(o) for o in skins])
    top = v[v[:, 2] > bones["head"].z + .05]
    mid = Vector(((top.min(0) + top.max(0)) / 2).tolist())
    mid.z = float(top[:, 2].max()) - .11
    tree = lambda q: BVHTree.FromPolygons([x.co.copy() for x in q.data.vertices], [tuple(f.vertices) for f in q.data.polygons])
    hats, all_ = [tree(o) for o in cloth if coords(o)[:, 2].max() > bones["head"].z + .10], [tree(o) for o in cloth]

    def capped(p, slack):
        d = p - mid
        L = d.length
        d /= L
        return any((h := t.ray_cast(mid + d * .03, d, L + .07)[0]) and (h - mid).length > L - slack for t in hats)

    for o in obs:
        hair_ = kind(o) == "kosa"
        if "_pero" in o.name or (not hair_ and o not in skins):
            continue
        me = o.data
        n = np.empty(len(me.vertices) * 3, "f4")
        me.vertices.foreach_get("normal", n)
        co, hid = coords(o), np.zeros(len(me.vertices), bool)
        for i, (p, k) in enumerate(zip(co, n.reshape(-1, 3))):
            p, k = Vector(p), Vector(k)
            if p.z > bones["head"].z:
                hid[i] = capped(p, .10 if hair_ else .025)
            elif not hair_:
                hid[i] = any(t.ray_cast(p + k * .0004, k, .05)[0] is not None or ((q := t.find_nearest(p, .012))[0] is not None and (p - q[0]).dot(q[1]) > 0) for t in all_)
        e = np.array([x.vertices for x in me.edges])
        if not hair_:  # uz otvore ostaje pojas kože
            for _ in range(2):
                a = hid[e].all(1)
                edge = np.unique(e[~a])
                hid[edge] = False
        drop = [f.index for f in me.polygons if (any if hair_ else all)(hid[i] for i in f.vertices)]
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in drop], context="FACES")
        bm.to_mesh(me)
        bm.free()


def dress(name, detail):
    """Obuče lika u mirnom stavu i stavi mu predmet u ruku."""
    look, wear, curls, kind, _ = CAST[name]
    look = {**look, "lice": FACE.get(name)}
    HAIRS[0] = detail["dlake"]
    bind = {"koplje": UPRIGHT, "stap": UPRIGHT, "vedro": BUCKET, "kamen": BOTH, "sjekira": arm("R", (.02, -.55, -.80), (.30, -.88, -.20)), "cekic": arm("R", (-.30, -.35, -.80), (-.05, -.95, .10)),
            "preslica": arm("R", (-.42, -.15, -.9), (-.05, -.85, -.35))}.get(kind, arm("R", (-.66, .0, -.78), (-.55, -.25, -.85)))  # ruka podalje od tijela, da se rukav ne uhvati za trup
    left = {"sjekira": arm("L", (-.02, -.55, -.80), (-.30, -.88, -.20)), "kamen": BOTHL, "preslica": DISTAFF}.get(kind, arm("L", (.66, .0, -.78), (.55, -.25, -.85)))
    stand = [*leg("L", (.10, -.02, -1), (.05, .02, -1)), *leg("R", (-.10, -.02, -1), (-.05, .02, -1))]
    obs, bones = ljudi.man(name, {**look, "fino": detail["fino"], "mreza": detail.get("mreza", {})}, ([("neck01", (0, -.08, 1)), *left, *bind, *stand], [], curls), wear, SEED.get(name, 7 + len(name)))
    conceal(obs, bones)
    held = tools_of(kind, bones) if kind else []
    if kind == "ploca":
        obs.append(strap(obs, bones))
        TAKE["bones"] = bones
    return [o for o in obs if len(o.data.polygons)], held, bones


def gather(obs, held, bones, detail):
    """Sve u jednu mrežu s bojom po vrhu. Uz `detail` slika tkanja ostaje posebno, a tačke se na šavovima slike udvoje."""
    V, N, C, F, H, G, U, K, mats, at = [], [], [], [], [], [], [], [], [], 0
    shoulder = bones["upperarm01.L"].z
    owner = {o: b for b, o in held}
    for o in [*obs, *owner]:
        me = o.data
        me.calc_loop_triangles()
        n, mat = len(me.vertices), me.materials[0].name.split(".")[0]
        co, nn = coords(o), np.empty(n * 3, "f4")
        me.vertices.foreach_get("normal", nn)
        nn = nn.reshape(-1, 3)
        q = np.ones(n * 4, "f4")
        if "Col" in me.color_attributes:
            me.color_attributes["Col"].data.foreach_get("color", q)
        col, tex = q.reshape(-1, 4)[:, :3].copy(), None if detail else tex_mean(mat)
        skin = mat.startswith(("koza", "oko", "obrva")) and mat != "kozac"
        li = np.empty(len(me.loops), "i4")
        me.loops.foreach_get("vertex_index", li)
        uv = np.zeros((len(me.loops), 2), "f4")
        if me.uv_layers:
            q = np.empty(len(me.loops) * 2, "f4")
            me.uv_layers[0].data.foreach_get("uv", q)
            uv = q.reshape(-1, 2)
        tri, loops = np.empty(len(me.loop_triangles) * 3, "i4"), np.empty(len(me.loop_triangles) * 3, "i4")
        me.loop_triangles.foreach_get("vertices", tri)
        me.loop_triangles.foreach_get("loops", loops)
        tri = tri.reshape(-1, 3)
        if tex is not None:
            if skin and me.uv_layers:
                h, w = tex.shape[:2]
                got = np.ones((n, 4), "f4")
                got[li] = tex[np.clip((uv[:, 1] % 1 * h).astype(int), 0, h - 1), np.clip((uv[:, 0] % 1 * w).astype(int), 0, w - 1)]
                col *= got[:, :3]
                if mat.startswith("obrva"):
                    keep = got[:, 3] > .35
                    if not keep.any():
                        continue
                    tri = tri[keep[tri].all(1)]
            else:
                col *= tex[..., :3].mean((0, 1))
        # 0: može pratiti ruku; 1: suknja, hlače i ogrtač ne smiju se uhvatiti za šaku koja visi pored njih; 2: dlaka; 3: koža
        cls = 0 if "_kragna" in o.name else 2 if mat == "kosa" else 3 if mat.startswith("koza") and mat != "kozac" else int(co[:, 2].max() < shoulder - .12 or (co[:, 2].min() < bones["lowerleg01.L"].z and o not in owner))
        if "_hlace" in o.name:  # komadić hlača koji je ostao na podlaktici
            stay = ~((np.abs(co[tri][:, :, 0]) > .40) & (co[tri][:, :, 2] > .75)).all(1)
            tri, loops = tri[stay], loops.reshape(-1, 3)[stay].ravel()
        if detail:  # svaki ugao sa svojim mjestom na slici
            key = np.c_[li[loops], np.round(uv[loops] * 2048)].astype("i8")
            uni, first, back = np.unique(key, axis=0, return_index=True, return_inverse=True)
            k = uni[:, 0]
            co, nn, col, tri, n, uvs = co[k], nn[k], col[k], back.reshape(-1, 3), len(k), uv[loops][first]
            if not skin:
                uvs = uvs - np.floor(uvs.min(0))
            U.append(uvs)
        if mat not in mats:
            mats.append(mat)
        V.append(co); N.append(nn); C.append(col); F.append(tri + at); H.append(np.full(n, owner.get(o, ""), "U20")); G.append(np.full(n, cls)); K.append(np.full(n, mats.index(mat))); at += n  # noqa: E702
    print(" ".join(f"{o.data.materials[0].name}:{len(o.data.vertices)}" for o in [*obs, *owner]))
    V, N, C, F, H, G, K = (np.concatenate(x) for x in (V, N, C, F, H, G, K))
    C[G == 3] *= (.80, .72, .66)  # lica i ruke ljudi koji rade vani
    if (G == 2).any():  # koža ispod brade i kose potamni, da se između dlaka ne bijeli
        kd = KDTree(int((G == 2).sum()))
        for i, v in enumerate(V[G == 2]):
            kd.insert(v, i)
        kd.balance()
        tint = C[G == 2].mean(0)
        for i in np.flatnonzero(G == 3):
            k = math.exp(-(max(0., kd.find(V[i])[2] - .004) / .008) ** 2) * .8
            C[i] = C[i] * (1 - k) + tint * k
    return V, N, C, F, H, G, K, np.concatenate(U) if detail else None, mats


def openness(V, N, F):
    """Zaklonjenost neba u svakoj tački."""
    tree = BVHTree.FromPolygons([tuple(v) for v in V], [tuple(map(int, f)) for f in F])
    rng, open_ = np.random.default_rng(3), np.ones(len(V), "f4")
    D = rng.normal(size=(40, 3))
    D /= np.linalg.norm(D, axis=1)[:, None]
    for i, (v, n) in enumerate(zip(V, N)):
        hit = w = 0.
        n_ = Vector(n)
        for d in D:
            c = n @ d
            if c < .08 or d[2] < -.5:
                continue
            w += c
            if tree.ray_cast(Vector(v) + n_ * .012, Vector(d), 1.2)[0] is not None:
                hit += c
        open_[i] = 1 - hit / max(w, 1e-6)
    return open_


def person(name):
    look, _, curls, _, clips = CAST[name]
    clips = {**clips, "pozdrav": (greet(name), 28, 2.6), **({"stoj": (halt, 16, 4.)} if name.startswith("straza") else {})}
    look = {**look, "lice": FACE.get(name)}
    t0, data = time.time(), {}
    for end, detail in (("", FAR), ("_b", NEAR)):
        obs, held, bones = dress(name, detail)
        V, N, C, F, H, G, K, U, mats = gather(obs, held, bones, bool(end))
        names, S, top, sw = weights(V, G, H)
        data |= {f"{k}{end}": v for k, v in dict(V=V, N=N, C=C, A=openness(V, N, F), F=F, K=K, mats=np.array(mats), kost=top.astype("u1"), tezina=sw.astype("f4")).items()}
        if end:
            data["U_b"] = U
        else:
            far, take = (V, S), {k: v for k, v in TAKE.items()}
        for o in [*obs, *(o for _, o in held)]:
            bpy.data.objects.remove(o)
        print(name, "blizu" if end else "daleko", len(V), "tacaka", len(F), "trouglova", round(time.time() - t0, 1), "s", flush=True)
    TAKE.update(take)
    V, S = far
    index, bone = {n: i for i, n in enumerate(names)}, TAKE["bone"]
    # ---- pokret: ista osoba, nov kostur, stav po stav
    before = set(bpy.data.objects)
    rig = skeleton(look, names)
    real = [k for k in names if k != "ploca"]
    inv = {k: np.linalg.inv(bone[k]) for k in real}
    h4 = np.c_[V, np.ones(len(V))]
    foot = [index["foot.L"], index["foot.R"]]
    shoe = [np.flatnonzero((S[:, f] > .6) & (V[:, 2] < V[:, 2].min() + .12)) for f in foot]
    out = {}
    for clip, (fn, frames, seconds, *more) in clips.items():
        more = more[0] if more else {}
        M = np.zeros((frames, len(names), 3, 4), "f4")
        path = []
        for f in range(frames):
            for pb in rig.pose.bones:
                pb.matrix_basis = Matrix()
            aims, twists = fn(f / frames)
            pose_rig(rig, aims, twists, curls)
            for k in real:
                M[f, index[k]] = (np.array(rig.matrix_world @ rig.pose.bones[k].matrix) @ inv[k])[:3]
            feet = [h4[s] @ M[f, k].T for s, k in zip(shoe, foot)]
            lows = [q[:, 2].min() for q in feet]
            if not more.get("lebdi"):  # pri penjanju se stopala smjenjuju, a tijelo ostaje na mjestu
                M[f, :, 2, 3] -= min(lows) - (more["skok"](f / frames) if "skok" in more else 0)
            if "ploca" in index:
                hand = more.get("ploca")
                if hand and not f:
                    four = lambda k: np.vstack([M[0, index[k]], [0, 0, 0, 1]])
                    TAKE["ploca"] = np.linalg.inv(four(hand)) @ np.array(lap(TAKE["bones"], four(hand), four("wrist.R")) @ board(TAKE["bones"]).inverted())
                M[f, index["ploca"]] = M[f, index[hand]] @ TAKE["ploca"] if hand else M[f, index["spine03"]]
            path.append([(q[:, 1].mean(), l) for q, l in zip(feet, lows)])
        # koliko se stopalo koje stoji pomjeri unazad: toliko lik ide naprijed, pa se ne kliže
        go = 0.
        for a, c in zip(path, path[1:] + path[:1]):
            s = 0 if a[0][1] + c[0][1] < a[1][1] + c[1][1] else 1
            go += c[s][0] - a[s][0]
        if more.get("lebdi"):
            M[:, :, 2, 3] -= min(min(a[0][1], a[1][1]) for a in path)
        go = more.get("korak", go)
        out[clip] = (M, seconds, max(0., go))
        print(name, clip, frames, "slika, korak", round(go, 2), "m za", seconds, "s")
    for o in set(bpy.data.objects) - before:
        bpy.data.objects.remove(o)
    data |= {f"klip_{k}": m for k, (m, _, _) in out.items()}
    np.savez_compressed(OUT / f"{name}.npz", imena=np.array(names), klipovi=np.array(list(out)), trajanje=np.array([v[1] for v in out.values()]), korak=np.array([v[2] for v in out.values()]), **data)
    print("LIK", name, len(data["V"]), len(data["V_b"]), "tacaka", len(data["F"]), len(data["F_b"]), "trouglova", len(names), "kostiju", round(time.time() - t0, 1), "s", flush=True)


if __name__ == "__main__":
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    for name in (selo.ARG[5].split(",") if len(selo.ARG) > 5 else CAST):
        person(name)
    print("GOTOVO")
