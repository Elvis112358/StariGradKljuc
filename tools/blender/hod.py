"""Ljudi u pokretu za oživljenu tvrđavu: ista tijela i odjeća kao u selo.py i dvor.py, s hodom, stajanjem i radom.

  blender -b -P tools/blender/hod.py -- <ph/model> <mpfb/sys> <slike> <konj.blend> <izlazni folder> [ko,ko,...]

Svaki lik se jednom obuče u mirnom stavu, a kosti se zatim računaju za svaku sliku pokreta. Odjeća prati najbliže dijelove tijela.
Za svaki lik ostaje <ime>.npz, a tools/film/ljudi_zapis.py iz toga pravi public/film/ljudi/. Lica, boje i raspored su zamišljeni."""
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent.parent)]
import ljudi  # noqa: E402
import selo  # noqa: E402
from ljudi import coords, mesh, srgb  # noqa: E402
from narod import LAN, SUKNO, arm, fist, gown, kaftan, leg, peasant  # noqa: E402
from selo import ALL, IMG, OUT  # noqa: E402

OUT = Path(OUT)
OUT.mkdir(parents=True, exist_ok=True)
FINE = .22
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
    """Najviše 560 dlaka po komadu, zato širih: izdaleka se vidi samo masa."""
    n = max(1, len(strands) // 560)
    return hair(strands[::n], width * min(5., n ** .62), *a, **k)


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


def legs(p, k=1.):
    out = []
    for s, x, q in (("L", 1, p), ("R", -1, (p + .5) % 1)):
        h, n, f = stride(q, k)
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

# ---------- likovi ----------
MAN, WOMAN = dict(brada=.03), dict(gender=0., cupsize=.48, brow="eyebrow001")
SHOE = dict(cipele=0x2b1e16)
CAST = {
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
    "vojnik1": (dict(age=.5, koza="koza2", kosa=0x1e1612, height=.52, muscle=.7, brada=.02), dict(kroj=kaftan(0x2f4560, .34, 0xded6c2, .92, 0x8a7a5c), pojas=0x8a2a24, pojas_od="lan", obod=.075, cipele=0x5a2c18), [fist("L", 30), fist("R")], "koplje",
                {"hod": (lambda p: walk(p, UPRIGHT), 24, 1.18), "stoji": (lambda p: idle(p, UPRIGHT, HUNG), 24, 12.)}),
    "vojnik2": (dict(age=.6, koza="koza6", kosa=0x1a1412, height=.5, muscle=.7, brada=.03), dict(kroj=kaftan(0x8a6a2c, .34, 0xe2dac8, .92, 0x7a2430), pojas=0x3a4a5a, pojas_od="lan", obod=.075, cipele=0x5a2c18), [fist("L", 45), fist("R", 35)], None,
                {"hod": (lambda p: walk(p, None, HILT), 24, 1.22), "stoji": (lambda p: idle(p, arm("R", (-.24, .06, -1), (-.10, -.30, -1)), HILT, 40), 24, 15.)}),
}


def tools_of(kind, hand):
    """Predmet u desnoj ruci, u stavu u kojem je lik obučen."""
    n = len(ALL)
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
    new, ALL[n:] = ALL[n:], []
    return new


def person(name):
    look, wear, curls, kind, clips = CAST[name]
    t0 = time.time()
    bind = {"koplje": UPRIGHT, "vedro": BUCKET, "sjekira": arm("R", (.02, -.55, -.80), (.30, -.88, -.20))}.get(kind, arm("R", (-.24, .04, -1), (-.10, -.28, -1)))
    left = arm("L", (-.02, -.55, -.80), (-.30, -.88, -.20)) if kind == "sjekira" else HUNG
    stand = [*leg("L", (.10, -.02, -1), (.05, .02, -1)), *leg("R", (-.10, -.02, -1), (-.05, .02, -1))]
    obs, bones = ljudi.man(name, {**look, "fino": FINE}, ([("neck01", (0, -.08, 1)), *left, *bind, *stand], [], curls), wear, 7 + len(name))
    hand = bones["finger3-1.R"].lerp(bones["finger3-3.R"], .4)
    held = tools_of(kind, hand) if kind else []
    # ---- jedna mreža s bojom po vrhu
    V, N, C, F, H, G, at = [], [], [], [], [], [], 0
    shoulder = bones["upperarm01.L"].z
    for o in [*obs, *held]:
        me = o.data
        me.calc_loop_triangles()
        n, mat = len(me.vertices), me.materials[0].name.split(".")[0]
        co, nn = coords(o), np.empty(n * 3, "f4")
        me.vertices.foreach_get("normal", nn)
        q = np.ones(n * 4, "f4")
        if "Col" in me.color_attributes:
            me.color_attributes["Col"].data.foreach_get("color", q)
        col, tex = q.reshape(-1, 4)[:, :3].copy(), tex_mean(mat)
        if tex is not None:
            if mat.startswith(("koza", "oko", "obrva")) and mat != "kozac" and me.uv_layers:
                uv, li = np.empty(len(me.loops) * 2, "f4"), np.empty(len(me.loops), "i4")
                me.uv_layers[0].data.foreach_get("uv", uv)
                me.loops.foreach_get("vertex_index", li)
                uv, h, w = uv.reshape(-1, 2), *tex.shape[:2]
                s = tex[np.clip((uv[:, 1] % 1 * h).astype(int), 0, h - 1), np.clip((uv[:, 0] % 1 * w).astype(int), 0, w - 1)]
                got = np.ones((n, 4), "f4")
                got[li] = s
                col *= got[:, :3]
                if mat.startswith("obrva"):
                    keep = got[:, 3] > .35
                    if not keep.any():
                        continue
            else:
                col *= tex[..., :3].mean((0, 1))
        tri = np.empty(len(me.loop_triangles) * 3, "i4")
        me.loop_triangles.foreach_get("vertices", tri)
        tri = tri.reshape(-1, 3)
        if mat.startswith("obrva"):
            tri = tri[keep[tri].all(1)]
        V.append(co); N.append(nn.reshape(-1, 3)); C.append(col); F.append(tri + at); H.append(np.full(n, o in held)); at += n
        # 0: može pratiti ruku; 1: suknja, hlače i ogrtač ne smiju se uhvatiti za šaku koja visi pored njih; 2: dlaka; 3: koža
        G.append(np.full(n, 2 if mat == "kosa" else 3 if mat.startswith("koza") and mat != "kozac" else int(co[:, 2].max() < shoulder - .12 or (co[:, 2].min() < bones["lowerleg01.L"].z and o not in held))))  # noqa: E702
    print(" ".join(f"{o.data.materials[0].name}:{len(o.data.vertices)}" for o in [*obs, *held]))
    V, N, C, F, H, G = (np.concatenate(x) for x in (V, N, C, F, H, G))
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
    # ---- zaklonjenost neba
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
    # ---- težine: najbliže tačke tijela; ispod kuka šire, da suknja ide između nogu
    names = sorted({merge(k) for q in TAKE["weight"] for k in q})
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
            S[i, index["wrist.R"]] = 1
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
    # ---- pokret: ista osoba, nov kostur, stav po stav
    before = set(bpy.data.objects)
    macro = {"gender": 1.0, "age": .62, "muscle": .58, "weight": .5, "proportions": .6, "height": .5, "cupsize": .5, "firmness": .5, "race": {"asian": 0., "caucasian": 1., "african": 0.}}
    macro.update({k: v for k, v in look.items() if k in macro})
    b = ljudi.HumanService.create_human(mask_helpers=False, detailed_helpers=True, extra_vertex_groups=True, feet_on_ground=True, scale=.1, macro_detail_dict=macro)
    rig = ljudi.HumanService.add_builtin_rig(b, "default_no_toes")
    bpy.context.view_layer.update()
    off = max(np.abs(np.array(rig.matrix_world @ rig.data.bones[k].matrix_local) - rest[k]).max() for k in names)
    print("razlika kostura", round(float(off), 4))
    inv = {k: np.linalg.inv(bone[k]) for k in names}
    h4 = np.c_[V, np.ones(len(V))]
    foot = [index["foot.L"], index["foot.R"]]
    shoe = [np.flatnonzero((S[:, f] > .6) & (V[:, 2] < V[:, 2].min() + .12)) for f in foot]
    out = {}
    for clip, (fn, frames, seconds) in clips.items():
        M = np.zeros((frames, len(names), 3, 4), "f4")
        path = []
        for f in range(frames):
            for pb in rig.pose.bones:
                pb.matrix_basis = Matrix()
            aims, twists = fn(f / frames)
            pose_rig(rig, aims, twists, curls)
            for k in names:
                M[f, index[k]] = (np.array(rig.matrix_world @ rig.pose.bones[k].matrix) @ inv[k])[:3]
            feet = [h4[s] @ M[f, k].T for s, k in zip(shoe, foot)]
            lows = [q[:, 2].min() for q in feet]
            M[f, :, 2, 3] -= min(lows)
            path.append([(q[:, 1].mean(), l) for q, l in zip(feet, lows)])
        # koliko se stopalo koje stoji pomjeri unazad: toliko lik ide naprijed, pa se ne kliže
        go = 0.
        for a, c in zip(path, path[1:] + path[:1]):
            s = 0 if a[0][1] + c[0][1] < a[1][1] + c[1][1] else 1
            go += c[s][0] - a[s][0]
        out[clip] = (M, seconds, max(0., go))
        print(name, clip, frames, "slika, korak", round(go, 2), "m za", seconds, "s")
    for o in set(bpy.data.objects) - before:
        bpy.data.objects.remove(o)
    for o in [*obs, *held]:
        bpy.data.objects.remove(o)
    data = {f"klip_{k}": m for k, (m, _, _) in out.items()}
    np.savez_compressed(OUT / f"{name}.npz", V=V, N=N, C=C, A=open_, F=F, kost=top.astype("u1"), tezina=sw.astype("f4"), imena=np.array(names), klipovi=np.array(list(out)), trajanje=np.array([v[1] for v in out.values()]), korak=np.array([v[2] for v in out.values()]), **data)
    print("LIK", name, len(V), "tacaka", len(F), "trouglova", len(names), "kostiju", round(time.time() - t0, 1), "s", flush=True)


if __name__ == "__main__":
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    for name in (selo.ARG[5].split(",") if len(selo.ARG) > 5 else CAST):
        person(name)
    print("GOTOVO")
