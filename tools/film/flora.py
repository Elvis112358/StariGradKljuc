"""Trava i stabla za snimljena mjesta: visoki busenovi od pojedinačnih vlati i listopadna stabla s pravim lišćem.
  blender -b -P flora.py -- izlaz=flora.blend
Sve je izračunato, bez tuđih modela: grane rastu prema svjetlu (space colonization, Runions i dr. 2007), a list je mala mreža,
ne slika s providnim rubom, pa se crta brže i ostaje oštar izbliza. Koristi ih film.py."""
import math
import sys
import time

import bpy
import numpy as np
from mathutils import kdtree

ARGS = dict(a.split("=", 1) for a in sys.argv[sys.argv.index("--") + 1:]) if "--" in sys.argv else {}
UP = np.array([0., 0., 1.])


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def mesh(name, co, faces, mats, which=None, **attrs):
    """Mreža od četverouglova i trouglova; attrs su brojevi po tački."""
    me = bpy.data.meshes.new(name)
    sizes = np.array([f.shape[1] for f in faces for _ in range(len(f))], "i4")
    loops = np.concatenate([f.ravel() for f in faces]).astype("i4")
    me.vertices.add(len(co))
    me.vertices.foreach_set("co", co.astype("f4").ravel())
    me.loops.add(len(loops))
    me.loops.foreach_set("vertex_index", loops)
    me.polygons.add(len(sizes))
    me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(sizes)[:-1]]).astype("i4"))
    if which is not None:
        me.polygons.foreach_set("material_index", which.astype("i4"))
    for k, x in attrs.items():
        me.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", np.asarray(x, "f4"))
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set("use_smooth", np.ones(len(sizes), bool))
    me.update(calc_edges=True)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


# ---------- trava ----------
def tuft(name, seed, blades, high, spread, width, droop, mat, ears=0.):
    """Busen: svaka vlat je traka od pet dijelova koja se savija od sredine; dio ih nosi klas."""
    r = np.random.default_rng(seed)
    n, k = blades, 6
    a, d = r.uniform(0, 2 * math.pi, n), spread * np.sqrt(r.random(n))
    root = np.column_stack([np.cos(a) * d, np.sin(a) * d, np.zeros(n)])
    out = a + r.normal(0, .9, n)
    way = np.column_stack([np.cos(out), np.sin(out), np.zeros(n)])
    h = high * np.clip(r.normal(.78, .2, n), .3, 1.25)
    bend = droop * h * r.uniform(.25, 1.3, n)
    t = np.linspace(0, 1, k)
    mid = root[:, None] + way[:, None] * (bend[:, None] * t ** 2.1)[..., None] + UP * (h[:, None] * (t - .22 * droop * t ** 3))[..., None]
    turn = out + math.pi / 2 + r.normal(0, .6, n)
    side = np.column_stack([np.cos(turn), np.sin(turn), np.zeros(n)])
    w = width * r.uniform(.6, 1.35, n)[:, None] * np.array([.75, 1., .95, .75, .45, .06])
    co = np.stack([mid - side[:, None] * w[..., None] / 2, mid + side[:, None] * w[..., None] / 2], 2)  # vlat, dio, strana
    i = np.arange(n * k * 2).reshape(n, k, 2)
    quads = np.stack([i[:, :-1, 0], i[:, :-1, 1], i[:, 1:, 1], i[:, 1:, 0]], -1).reshape(-1, 4)
    tt, own = np.repeat(np.tile(t, (n, 1))[..., None], 2, 2), np.repeat(r.random(n), k * 2)
    co, tt, faces = [co.reshape(-1, 3)], [tt.ravel()], [quads]
    own = [own]
    heads = np.flatnonzero(r.random(n) < ears)
    if len(heads):  # klas: šest sitnih listića uz vrh stabljike
        tip, prev = mid[heads, -1], mid[heads, -2]
        axis = unit(tip - prev)
        base = sum(len(c) for c in co)
        parts = []
        for j in range(9):
            at = tip - axis * (.012 * j)
            q = r.uniform(0, 2 * math.pi, len(heads))
            o = unit(np.column_stack([np.cos(q), np.sin(q), np.full(len(heads), .7)]))
            s = unit(np.cross(o, axis)) * .0022
            parts += [at - s, at + s, at + o * .011 + axis * .006]
        p = np.stack(parts, 1).reshape(-1, 3)
        co.append(p)
        faces.append(base + np.arange(len(p)).reshape(-1, 3))
        tt.append(np.full(len(p), 1.))
        own.append(np.repeat(r.random(len(heads)), 27))
    return mesh(name, np.concatenate(co), faces, [mat], visina=np.concatenate(tt), vlat=np.concatenate(own))


def grass_material(name="vlat", low=(.030, .050, .012), mid_=(.200, .168, .036), top=(.47, .345, .080), dry=(.47, .365, .14), through=.42):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    new = lambda k: nt.nodes.new("ShaderNode" + k)

    def attr(n):
        x = new("Attribute")
        x.attribute_name = n
        return x.outputs[2]

    def mix(f, a, b, mode="MIX"):
        x = new("Mix")
        x.data_type, x.blend_type = "RGBA", mode
        for s, v in ((x.inputs[0], f), (x.inputs[6], a), (x.inputs[7], b)):
            if hasattr(v, "is_output"):
                nt.links.new(v, s)
            else:
                s.default_value = v if isinstance(v, (int, float)) else (*v, 1)
        return x.outputs[2]

    def ramp(v, a, b, lo=0., hi=1.):
        x = new("MapRange")
        x.interpolation_type = "SMOOTHSTEP"
        nt.links.new(v, x.inputs[0])
        for i, q in enumerate((a, b, lo, hi)):
            x.inputs[i + 1].default_value = q
        return x.outputs[0]

    t, one, ob = attr("visina"), attr("vlat"), new("ObjectInfo").outputs["Random"]
    col = mix(ramp(t, 0., .38), low, mid_)
    col = mix(ramp(t, .32, .95), col, top)
    col = mix(ramp(one, .72, .9, 0., .8), col, dry)  # svaka četvrta vlat je suha cijelom dužinom
    geo = new("NewGeometry")
    patch = new("TexNoise")
    nt.links.new(geo.outputs["Position"], patch.inputs["Vector"])
    patch.inputs["Scale"].default_value = .23
    patch.inputs["Detail"].default_value = 3
    col = mix(1., col, mix(ramp(patch.outputs[0], .36, .64), (.84, .97, .64), (1.12, 1.02, .82)), "MULTIPLY")  # vlažnija i suha mjesta
    col = mix(1., col, mix(ob, (.80, .84, .80), (1.16, 1.12, 1.05)), "MULTIPLY")
    b, tl, sh, o = new("BsdfPrincipled"), new("BsdfTranslucent"), new("MixShader"), new("OutputMaterial")
    b.inputs["Roughness"].default_value = .5
    b.inputs["Specular IOR Level"].default_value = .3
    nt.links.new(col, b.inputs["Base Color"])
    nt.links.new(mix(1., col, (1.35, 1.3, .8), "MULTIPLY"), tl.inputs[0])
    sh.inputs[0].default_value = through
    nt.links.new(b.outputs[0], sh.inputs[1])
    nt.links.new(tl.outputs[0], sh.inputs[2])
    nt.links.new(sh.outputs[0], o.inputs[0])
    return m


def meadow():
    m = grass_material()
    out = []
    for j in range(4):
        out.append(tuft(f"trava_visoka_{j}", 10 + j, 95, .62, .13, .0052, .42 + .1 * j, m, .10))
    for j in range(2):
        out.append(tuft(f"trava_klas_{j}", 20 + j, 60, .82, .12, .0042, .34, m, .45))
    for j in range(3):
        out.append(tuft(f"trava_niska_{j}", 30 + j, 110, .24, .15, .0050, .7, m))
    for j in range(3):  # za daljinu: manje vlati, šire
        out.append(tuft(f"trava_daleko_{j}", 40 + j, 60, .60, .42, .020, .5, m))
    straw = grass_material("slamka", (.42, .33, .16), (.50, .40, .20), (.55, .44, .23), (.40, .30, .14), .15)
    r = np.random.default_rng(5)
    for j in range(4):  # polegle slamke i travke na golom tlu
        n = 9
        a, c = r.uniform(0, 2 * math.pi, n), np.column_stack([r.uniform(-.2, .2, (n, 2)), r.uniform(.004, .014, n)])
        d = np.column_stack([np.cos(a), np.sin(a), r.normal(0, .05, n)]) * r.uniform(.04, .17, n)[:, None]
        s = np.column_stack([-np.sin(a), np.cos(a), np.zeros(n)]) * r.uniform(.0014, .0028, n)[:, None]
        u = UP * .0016
        p = np.stack([c - d - s, c - d + s + u, c + d + s + u, c + d - s], 1).reshape(-1, 3)
        out.append(mesh(f"slamke_{j}", p, [np.arange(len(p)).reshape(-1, 4)], [straw], visina=np.ones(len(p)), vlat=np.repeat(r.random(n), 4)))
    return out


# ---------- stabla ----------
def bark(name, tint):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED")
    g, mp, no, rp, bu = [nt.nodes.new("ShaderNode" + k) for k in ("TexCoord", "Mapping", "TexNoise", "ValToRGB", "Bump")]
    mp.inputs["Scale"].default_value = (9, 9, 1.6)
    no.inputs["Detail"].default_value = 7
    nt.links.new(g.outputs["Object"], mp.inputs[0])
    nt.links.new(mp.outputs[0], no.inputs["Vector"])
    nt.links.new(no.outputs[0], rp.inputs[0])
    rp.color_ramp.elements[0].position, rp.color_ramp.elements[1].position = .34, .68
    rp.color_ramp.elements[0].color, rp.color_ramp.elements[1].color = (*[c * .35 for c in tint], 1), (*tint, 1)
    nt.links.new(rp.outputs[0], b.inputs["Base Color"])
    nt.links.new(no.outputs[0], bu.inputs["Height"])
    bu.inputs["Distance"].default_value = .05
    nt.links.new(bu.outputs[0], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = .95
    b.inputs["Specular IOR Level"].default_value = .2
    return m


def leaf_material(name, tint, light, through=.45):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    new = lambda k: nt.nodes.new("ShaderNode" + k)
    ob, geo, hs, mx = new("ObjectInfo"), new("NewGeometry"), new("HueSaturation"), new("Mix")
    mx.data_type = "RGBA"
    nt.links.new(geo.outputs["Random Per Island"], mx.inputs[0])
    mx.inputs[6].default_value, mx.inputs[7].default_value = (*[c * .62 for c in tint], 1), (*[c * 1.4 for c in tint], 1)

    def ranged(src, lo, hi, k=1.):
        a, f, r = new("Math"), new("Math"), new("MapRange")
        a.operation, f.operation = "MULTIPLY", "FRACT"
        a.inputs[1].default_value = k
        nt.links.new(src, a.inputs[0])
        nt.links.new(a.outputs[0], f.inputs[0])
        nt.links.new(f.outputs[0], r.inputs[0])
        r.inputs[3].default_value, r.inputs[4].default_value = lo, hi
        return r.outputs[0]

    nt.links.new(ranged(ob.outputs["Random"], .462, .512), hs.inputs["Hue"])  # svako stablo svoj ton, pa se krošnje razlikuju
    nt.links.new(ranged(ob.outputs["Random"], .72, 1.32, 17.3), hs.inputs["Value"])
    nt.links.new(ranged(ob.outputs["Random"], .85, 1.1, 41.9), hs.inputs["Saturation"])
    nt.links.new(mx.outputs[2], hs.inputs["Color"])
    b, tl, tm, sh, o = new("BsdfPrincipled"), new("BsdfTranslucent"), new("Mix"), new("MixShader"), new("OutputMaterial")
    b.inputs["Roughness"].default_value = .42
    b.inputs["Specular IOR Level"].default_value = .4
    nt.links.new(hs.outputs[0], b.inputs["Base Color"])
    tm.data_type, tm.blend_type = "RGBA", "MULTIPLY"
    tm.inputs[0].default_value = 1
    tm.inputs[7].default_value = (*light, 1)
    nt.links.new(hs.outputs[0], tm.inputs[6])
    nt.links.new(tm.outputs[2], tl.inputs[0])
    sh.inputs[0].default_value = through
    nt.links.new(b.outputs[0], sh.inputs[1])
    nt.links.new(tl.outputs[0], sh.inputs[2])
    nt.links.new(sh.outputs[0], o.inputs[0])
    return m


def crown(kind, r, high):
    """Tačke svjetla u krošnji sastavljenoj od više grmova, da obris bude razveden kao kod pravog stabla."""
    lobes = []
    if kind == "okrugla":
        lobes = [(0, 0, .66, .27, .27)] + [(.20 * math.cos(a), .20 * math.sin(a), z, .17, .15) for a, z in zip(r.uniform(0, .5) + np.arange(7) * 2.4, r.uniform(.42, .80, 7))] + [(.05, .02, .86, .15, .13)]
    elif kind == "siroka":
        lobes = [(.32 * math.cos(a), .32 * math.sin(a), z, .20, .13) for a, z in zip(r.uniform(0, .5) + np.arange(8) * 2.4, r.uniform(.42, .74, 8))] + [(0, 0, .72, .27, .2), (.1, -.08, .86, .18, .12)]
    elif kind == "visoka":
        lobes = [(.09 * math.cos(a), .09 * math.sin(a), z, .135 * (1.25 - z * .45), .13) for a, z in zip(np.arange(9) * 2.4, np.linspace(.36, .90, 9))]
    elif kind == "vrba":
        lobes = [(.24 * math.cos(a), .24 * math.sin(a), z, .20, .19) for a, z in zip(r.uniform(0, .5) + np.arange(8) * 2.4, r.uniform(.40, .72, 8))] + [(0, 0, .74, .22, .2)]
    pts = []
    for x, y, z, rr, rz in lobes:
        k = int(26000 * rr * rr * rz * 4.2)
        v = unit(r.normal(size=(k, 3))) * (r.random(k) ** (1 / 2.2))[:, None]
        pts.append(np.array([x, y, z]) + v * [rr, rr, rz])
    p = np.concatenate(pts) * high
    return p[p[:, 2] > .16 * high]


def grow(kind, r, high, trunk):
    """Space colonization: svaka grana raste prema tačkama koje su joj najbliže."""
    goal = crown(kind, r, high)
    step_ = high * .021
    P, par = [np.zeros(3)], [-1]
    lean = r.normal(0, .06, 2)
    while P[-1][2] < trunk * high:  # deblo do prve grane
        w = np.array([lean[0] + r.normal(0, .07), lean[1] + r.normal(0, .07), 1.])
        P.append(P[-1] + unit(w) * step_)
        par.append(len(P) - 2)
    P, par = np.array(P), np.array(par)
    for it in range(150):
        tree = kdtree.KDTree(len(P))
        for i, q in enumerate(P):
            tree.insert(q, i)
        tree.balance()
        hit = [tree.find(q)[1:] for q in goal]
        near, dist = np.array([h[0] for h in hit]), np.array([h[1] for h in hit])
        goal, near, dist = goal[dist > step_ * 1.9], near[dist > step_ * 1.9], dist[dist > step_ * 1.9]
        ok = dist < high * (.55 if it < 14 else .13)
        if not len(goal) or not ok.any():
            break
        d = np.zeros_like(P)
        np.add.at(d, near[ok], unit(goal[ok] - P[near[ok]]))
        src = np.flatnonzero(np.abs(d).sum(1) > 0)
        new = P[src] + unit(unit(d[src]) + r.normal(0, .16, (len(src), 3)) + UP * (.05 if kind != "vrba" else -.02)) * step_
        P, par = np.concatenate([P, new]), np.concatenate([par, src])
        if len(P) > 9000:
            break
    return P, par, step_


def tree(name, kind, seed, high, trunk, leaves, leaf, mats, thick=.024):
    r = np.random.default_rng(seed)
    t0 = time.time()
    P, par, st = grow(kind, r, high, trunk)
    n = len(P)
    kids = np.bincount(par[1:], minlength=n)
    load = np.where(kids == 0, 1., 0.)
    for i in range(n - 1, 0, -1):
        load[par[i]] += load[i]
    rad = high * thick * (load / load[0]) ** .46
    rad[0] *= 1.45
    rad[1:3] *= [1.18, 1.05]
    # grane su cijevi: svaka tačka ima prsten, a svaki dio spaja prsten roditelja i djeteta
    way = np.zeros_like(P)
    way[1:] = unit(P[1:] - P[par[1:]])
    way[0] = UP
    ref = np.where(np.abs(way[:, 2:3]) > .9, [[1., 0., 0.]], [[0., 0., 1.]])
    a = unit(np.cross(way, ref))
    b = np.cross(way, a)
    sides = 7
    q = np.arange(sides) * 2 * math.pi / sides
    ring = P[:, None] + (a[:, None] * np.cos(q)[None, :, None] + b[:, None] * np.sin(q)[None, :, None]) * rad[:, None, None]
    keep = np.flatnonzero(rad[1:] > .006) + 1
    i, j = np.arange(sides), (np.arange(sides) + 1) % sides
    # početak grane uzima svoj smjer, da cijev ne bude uvrnuta
    start = (P[par[keep]] - way[keep] * np.minimum(rad[keep], st)[:, None] * .7)[:, None] + (a[keep][:, None] * np.cos(q)[None, :, None] + b[keep][:, None] * np.sin(q)[None, :, None]) * np.minimum(rad[par[keep]], rad[keep] * 1.35)[:, None, None]
    m = len(keep)
    co = np.concatenate([start, ring[keep]], 1).reshape(-1, 3)
    base = np.arange(m)[:, None] * sides * 2
    wood = np.stack([base + i, base + j, base + sides + j, base + sides + i], -1).reshape(-1, 4)
    # lišće: grančice na krajevima, na svakoj desetak listova u dva reda
    tips = np.flatnonzero(load <= 9)
    twigs = leaves // 9
    at = r.choice(tips, twigs)
    f = r.random(twigs)[:, None]
    org = P[at] * f + P[np.maximum(par[at], 0)] * (1 - f)
    out = unit(P[at] - np.array([0, 0, .5 * high]))
    drop = {"vrba": -1.25}.get(kind, -.1)
    d = unit(way[at] * .5 + out * .55 + r.normal(0, .6, (twigs, 3)) + UP * drop)
    long = high * (.046 if kind != "vrba" else .11) * r.uniform(.6, 1.4, twigs)
    s = np.linspace(.15, 1, 9)
    c = org[:, None] + d[:, None] * (long[:, None] * s)[..., None] + UP * (-(long[:, None] * s ** 2) * (.25 if kind != "vrba" else .5))[..., None]
    lat = unit(np.cross(d, UP + r.normal(0, .3, (twigs, 3))))
    sign = np.where(np.arange(9) % 2, 1., -1.)[None, :, None]
    ax = unit(lat[:, None] * sign + d[:, None] * .6 + r.normal(0, .45, (twigs, 9, 3)) + UP * (-.25 if kind != "vrba" else -.9)).reshape(-1, 3)
    c = c.reshape(-1, 3)
    k = len(c)
    nor = unit(np.cross(ax, np.cross(UP + r.normal(0, .55, (k, 3)), ax)))
    sd = np.cross(ax, nor)
    L, W = leaf[0] * r.uniform(.65, 1.25, k)[:, None], leaf[1] * r.uniform(.7, 1.2, k)[:, None]
    fold = nor * W * .22
    pts = np.stack([c, c + ax * L * .42 + sd * W / 2 + fold, c + ax * L, c + ax * L * .42 - sd * W / 2 + fold, c + ax * L * .45], 1)  # drška, bok, vrh, bok, žila
    o = len(co) + np.arange(k)[:, None] * 5
    lf = np.concatenate([o + [0, 1, 4], o + [1, 2, 4], o + [2, 3, 4], o + [3, 0, 4]])
    which = np.concatenate([np.zeros(len(wood)), np.ones(len(lf))])
    ob = mesh(name, np.concatenate([co, pts.reshape(-1, 3)]), [wood, lf], mats, which)
    print("##", name, "grana", m, "listova", k, "visina", round(ob.dimensions.z, 1), "širina", round(ob.dimensions.x, 1), round(time.time() - t0, 1), "s", flush=True)
    return ob


def grove():
    dark, grey = bark("kora_tamna", (.115, .088, .062)), bark("kora_siva", (.21, .195, .165))
    oak, beech, lime, willow = [leaf_material(*x) for x in (("list_hrast", (.052, .078, .020), (2.6, 2.5, .9)), ("list_bukva", (.046, .084, .018), (2.7, 2.7, .8)), ("list_lipa", (.062, .096, .022), (2.6, 2.6, .9)), ("list_vrba", (.098, .122, .062), (1.9, 2.0, 1.1)))]
    tree("stablo_lipa_0", "okrugla", 3, 15, .11, 135000, (.17, .135), [grey, lime])
    tree("stablo_lipa_1", "okrugla", 8, 12, .09, 100000, (.155, .125), [dark, lime])
    tree("stablo_hrast_0", "siroka", 5, 14, .13, 145000, (.17, .115), [dark, oak], .030)
    tree("stablo_hrast_1", "siroka", 12, 11, .11, 105000, (.155, .105), [dark, oak], .030)
    tree("stablo_bukva_0", "visoka", 7, 20, .15, 150000, (.18, .125), [grey, beech], .019)
    tree("stablo_bukva_1", "visoka", 15, 17, .12, 125000, (.17, .115), [grey, beech], .019)
    tree("stablo_vrba_0", "vrba", 9, 10, .10, 150000, (.16, .034), [dark, willow], .034)
    tree("stablo_vrba_1", "vrba", 21, 8, .08, 110000, (.15, .032), [dark, willow], .034)


def pebbles():
    m = bpy.data.materials.new("oblutak")
    m.use_nodes = True
    nt = m.node_tree
    b = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED")
    ob, rp, no, mx, g = [nt.nodes.new("ShaderNode" + k) for k in ("ObjectInfo", "ValToRGB", "TexNoise", "Mix", "TexCoord")]
    nt.links.new(ob.outputs["Random"], rp.inputs[0])
    e = rp.color_ramp.elements
    e[0].color, e[1].color = (.20, .19, .17, 1), (.52, .49, .42, 1)
    e.new(.45).color = (.36, .33, .28, 1)
    nt.links.new(g.outputs["Object"], no.inputs["Vector"])
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = 5, 6
    mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
    mx.inputs[0].default_value = .45
    nt.links.new(rp.outputs[0], mx.inputs[6])
    nt.links.new(no.outputs[0], mx.inputs[7])
    nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .8
    for j in range(5):
        r = np.random.default_rng(60 + j)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=.5)
        o = bpy.context.object
        o.name = f"oblutak_{j}"
        co = np.empty(len(o.data.vertices) * 3, "f4")
        o.data.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        k = unit(r.normal(size=(9, 3)))
        co = co * (1 + .10 * np.sin((co @ k[:3].T) * 5 + r.uniform(0, 6, 3)).sum(1, keepdims=True) / 2)
        for q in k[3:]:  # zaravnjene strane, da ne bude lopta
            d = co @ q
            co = co - q * np.maximum(d - r.uniform(.30, .42), 0)[:, None] * .8
        co = co * [1, r.uniform(.62, .85), r.uniform(.42, .6)]
        co[:, 2] -= co[:, 2].min()
        o.data.vertices.foreach_set("co", co.astype("f4").ravel())
        o.data.polygons.foreach_set("use_smooth", np.ones(len(o.data.polygons), bool))
        o.data.materials.append(m)


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    meadow()
    grove()
    pebbles()
    bpy.ops.wm.save_as_mainfile(filepath=ARGS["izlaz"], compress=True)
    if "slika" in ARGS:  # red stabala i komad livade, za provjeru
        sc = bpy.context.scene
        x = 0.
        for o in [o for o in bpy.data.objects if o.name.startswith("stablo")]:
            o.location.x = x + o.dimensions.x / 2
            x += o.dimensions.x + 1.5
        r = np.random.default_rng(1)
        kinds = [o for o in bpy.data.objects if o.name.startswith("trava") and "daleko" not in o.name]
        for o in kinds:
            o.location = (0, 0, -50)
        for q in range(5200):
            o = bpy.data.objects.new("t", kinds[r.integers(len(kinds))].data)
            sc.collection.objects.link(o)
            o.location = (x * .5 + r.uniform(-9, 9), -34 + r.uniform(-3.5, 8) , 0)
            o.rotation_euler.z = r.uniform(0, 6.28)
            o.scale = [r.uniform(.7, 1.25)] * 3
        for q in range(260):
            o = bpy.data.objects.new("o", bpy.data.objects[f"oblutak_{q % 5}"].data)
            sc.collection.objects.link(o)
            o.location = (x * .5 + r.uniform(-11, 11), r.uniform(-26, -18), 0)
            o.scale = [r.random() ** 2 * .3 + .04] * 3
        g = bpy.data.objects.new("tlo", bpy.data.meshes.new("tlo"))
        g.data.from_pydata([(-300, -300, 0), (400, -300, 0), (400, 300, 0), (-300, 300, 0)], [], [(0, 1, 2, 3)])
        sc.collection.objects.link(g)
        gm = bpy.data.materials.new("tlo")
        gm.use_nodes = True
        gm.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (.09, .085, .04, 1)
        g.data.materials.append(gm)
        sun = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN"))
        sun.data.energy, sun.data.color = 4.4, (1, .86, .66)
        sun.rotation_euler = (math.radians(58), 0, math.radians(-140))
        sc.collection.objects.link(sun)
        sc.world = bpy.data.worlds.new("w")
        sc.world.use_nodes = True
        sc.world.node_tree.nodes["Background"].inputs[0].default_value = (.35, .48, .72, 1)
        cam = bpy.data.objects.new("k", bpy.data.cameras.new("k"))
        sc.collection.objects.link(cam)
        sc.camera = cam
        cam.location, cam.rotation_euler = (x * .5, -42, 1.7), (math.radians(94), 0, 0)
        cam.data.angle = math.radians(88)
        sc.render.engine = "CYCLES"
        sc.cycles.samples, sc.cycles.use_denoising = 32, True
        sc.render.threads_mode, sc.render.threads = "FIXED", 6
        sc.render.resolution_x, sc.render.resolution_y = 1800, 760
        sc.view_settings.view_transform = "AgX"
        sc.render.filepath = ARGS["slika"]
        bpy.ops.render.render(write_still=True)
    print("## GOTOVO", flush=True)
