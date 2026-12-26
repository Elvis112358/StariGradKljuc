"""Ljudi u logoru: tijelo i koža iz MPFB/MakeHuman (CC0), odjeća iz 1530. izvedena iz oblika tijela.
Uvozi ga build_1530_logor.py. Lik gleda prema -Y; stav se zadaje smjerom udova."""
import math, random
import sys
from pathlib import Path
from types import SimpleNamespace
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector, noise
from bl_ext.user_default.mpfb.services import HumanService

ASSETS = None


def srgb(h):
    c = [((h >> s) & 255) / 255 for s in (16, 8, 0)]
    return [x / 12.92 if x < .04045 else ((x + .055) / 1.055) ** 2.4 for x in c]


def mesh(name, verts, faces, mat, tint=(1, 1, 1), uv=None, smooth=True, tints=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    if mat != "kosa" and (mat == "kozac" or not mat.startswith("koza")) and len(me.polygons): # lice prema vani, inače je zaklonjenost pogrešna
        nn, cc, ar = (np.empty(len(me.polygons) * k, "f4") for k in (3, 3, 1)); me.polygons.foreach_get("normal", nn); me.polygons.foreach_get("center", cc); me.polygons.foreach_get("area", ar); cc = cc.reshape(-1, 3)
        if ((nn.reshape(-1, 3) * (cc - np.average(cc, 0, ar + 1e-9))).sum(1) * ar).sum() < 0: faces = [tuple(f)[::-1] for f in faces]; me.clear_geometry(); me.from_pydata([tuple(v) for v in verts], [], faces)
    me.materials.append(bpy.data.materials.get(mat) or bpy.data.materials.new(mat))
    if uv is not None:
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.asarray([uv[i] for f in faces for i in f], "f4").ravel())
    col = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    q = np.ones((len(verts), 4), "f4"); q[:, :3] = tints if tints is not None else tint
    col.data.foreach_set("color", q.ravel())
    if smooth:
        me.shade_smooth()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    return ob


def modify(ob, kind, **k):
    bpy.context.view_layer.objects.active = ob
    m = ob.modifiers.new("m", kind)
    for a, v in k.items():
        setattr(m, a, v)
    bpy.ops.object.modifier_apply(modifier="m")


def coords(ob):
    q = np.empty(len(ob.data.vertices) * 3, "f4"); ob.data.vertices.foreach_get("co", q)
    return q.reshape(-1, 3)


def setco(ob, q):
    ob.data.vertices.foreach_set("co", np.asarray(q, "f4").ravel()); ob.data.update()


def normals(ob):
    q = np.empty(len(ob.data.vertices) * 3, "f4"); ob.data.vertices.foreach_get("normal", q)
    return q.reshape(-1, 3)


def boxuv(ob, size):
    """Tkanje u stvarnoj veličini: projekcija po najbližoj osi."""
    me = ob.data
    layer = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    out = np.empty((len(me.loops), 2), "f4"); q = coords(ob)
    for p in me.polygons:
        n = p.normal; k = max(range(3), key=lambda i: abs(n[i])); a, b = [(1, 2), (0, 2), (0, 1)][k]
        for li in p.loop_indices:
            v = q[me.loops[li].vertex_index]; out[li] = v[a] / size, v[b] / size
    out -= np.floor(out.min(0))
    layer.data.foreach_set("uv", out.ravel())


def paint(ob, fn):
    """Boja po vrhu: fn(rest, n) vraća množilac."""
    a = ob.data.color_attributes["Col"]; q = np.empty(len(a.data) * 4, "f4"); a.data.foreach_get("color", q); q = q.reshape(-1, 4)
    q[:, :3] *= fn; a.data.foreach_set("color", q.ravel())


def ribbons(strands, width, mat, tint, vary=.35, seed=1):
    """Dlake: svaka je uska traka koja se sužava."""
    r = random.Random(seed); V, F, C = [], [], []
    for pts, face in strands:
        n = len(pts); k = 1 + r.uniform(-vary, vary); at = len(V); w0 = width * r.uniform(.7, 1.3)
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized(); s = d.cross(face); s = s.normalized() if s.length > 1e-5 else Vector((1, 0, 0))
            w = w0 * (1 - (i / (n - 1)) ** 2 * .85)
            V += [p + s * w, p - s * w]; C += [[t * k * (.75 + .4 * i / n) for t in tint]] * 2
        F += [(at + i * 2, at + i * 2 + 1, at + i * 2 + 3, at + i * 2 + 2) for i in range(n - 1)]
    return mesh("kosa", V, F, mat, uv=[(0, 0)] * len(V), tints=C) if V else None


def on_surface(ob, polys, count, seed):
    r = random.Random(seed); me = ob.data; area = [me.polygons[i].area for i in polys]; total = sum(area); acc = np.cumsum(area); out = []
    for _ in range(count):
        p = me.polygons[polys[int(np.searchsorted(acc, r.random() * total))]]; vs = [me.vertices[i].co for i in p.vertices]
        a, b = r.random(), r.random(); tri = vs[:3] if len(vs) < 4 or r.random() < .5 else [vs[0], vs[2], vs[3]]
        if a + b > 1: a, b = 1 - a, 1 - b
        out.append((tri[0] + (tri[1] - tri[0]) * a + (tri[2] - tri[0]) * b, p.normal.copy()))
    return out


def curl(rig, side, angles, thumb=12):
    """Savije prste prema dlanu; `angles` je ugao po članku za kažiprst, srednji, domali i mali."""
    get = lambda n: rig.pose.bones[f"{n}.{side}"]
    for f, ang in zip((2, 3, 4, 5), angles):
        for k in (1, 2, 3):
            bpy.context.view_layer.update()
            axis = (get("finger2-1").head - get("finger5-1").head).normalized() * (-1 if side == "L" else 1)
            pb = get(f"finger{f}-{k}"); M = pb.matrix.copy()
            pb.matrix = Matrix.Translation(M.translation) @ Matrix.Rotation(math.radians(ang), 4, axis) @ Matrix.Translation(-M.translation) @ M
    bpy.context.view_layer.update()


def slim(ob, target):
    ob.data.calc_loop_triangles(); n = len(ob.data.loop_triangles)
    if n > target: modify(ob, "DECIMATE", ratio=target / n)


def features(b, look):
    """Crte lica po liku: look["lice"] je popis (oblik iz MakeHumana, jačina), a "lr-" znači obje strane."""
    from bl_ext.user_default.mpfb.services.targetservice import TargetService
    root = Path(sys.modules[TargetService.__module__].__file__).parents[1] / "data" / "targets"
    for name, k in (look.get("lice") or {}).items():
        for q in ([name.replace("lr-", "l-"), name.replace("lr-", "r-")] if "lr-" in name else [name]):
            TargetService.load_target(b, str(root / f"{q}.target.gz"), weight=k, name=q.split("/")[-1])


def rig_pose(rig, aims, twists=(), curls=()):
    """Kosti se redom okrenu u zadani smjer (x lijevo lika, -y naprijed, z gore), najkraćim okretom."""
    for b in rig.data.bones:
        b.use_deform = b.use_deform
    for group, d in aims:
        d = Vector(d).normalized()
        for nm in group.split("+"):
            pb = rig.pose.bones[nm]; bpy.context.view_layer.update(); M = pb.matrix.copy(); R = M.to_3x3().normalized()
            q = (R @ Vector((0, 1, 0))).rotation_difference(d); pb.matrix = Matrix.Translation(M.translation) @ (q.to_matrix() @ R).to_4x4()
    for nm, ax, ang in twists:
        pb = rig.pose.bones[nm]; bpy.context.view_layer.update(); M = pb.matrix.copy()
        axis = (M.to_3x3() @ Vector((0, 1, 0))) if ax == "Y" else Vector(ax)
        pb.matrix = Matrix.Translation(M.translation) @ Matrix.Rotation(math.radians(ang), 4, axis.normalized()) @ Matrix.Translation(-M.translation) @ M
    bpy.context.view_layer.update()
    for c in curls: curl(rig, *c)


def man(name, look, pose, wear, seed=1):
    r = random.Random(seed)
    macro = {"gender": 1.0, "age": .62, "muscle": .58, "weight": .5, "proportions": .6, "height": .5, "cupsize": .5, "firmness": .5, "race": {"asian": 0., "caucasian": 1., "african": 0.}}
    macro.update({k: v for k, v in look.items() if k in macro})
    b = HumanService.create_human(mask_helpers=False, detailed_helpers=True, extra_vertex_groups=True, feet_on_ground=True, scale=.1, macro_detail_dict=macro)
    features(b, look)
    rig = HumanService.add_builtin_rig(b, "default_no_toes")
    eyes = HumanService.add_mhclo_asset(f"{ASSETS}/eyes/low-poly/low-poly.mhclo", b, asset_type="Eyes", subdiv_levels=0, material_type="MAKESKIN")
    brows = HumanService.add_mhclo_asset(f"{ASSETS}/eyebrows/{look.get('brow', 'eyebrow006')}/{look.get('brow', 'eyebrow006')}.mhclo", b, asset_type="Eyebrows", subdiv_levels=0, material_type="MAKESKIN")
    bpy.context.view_layer.update()
    # mjere u početnom stavu
    if b.data.shape_keys:
        bpy.context.view_layer.objects.active = b; b.select_set(True); bpy.ops.object.shape_key_remove(all=True, apply_mix=True)
    rest = coords(b).copy(); names = {g.index: g.name for g in b.vertex_groups}
    group = {}
    for v in b.data.vertices:
        for g in v.groups:
            if g.weight > .3: group.setdefault(names[g.group], set()).add(v.index)
    joints = {n: rig.data.bones[n].head_local.copy() for n in ("upperleg01.L", "lowerleg01.L", "foot.L", "upperarm01.L", "lowerarm01.L", "wrist.L", "neck01", "head", "spine05")}
    tails = {n: rig.data.bones[n].tail_local.copy() for n in ("wrist.L", "head")}
    rig_pose(rig, *pose)
    for ob in (b, eyes, brows):
        bpy.context.view_layer.objects.active = ob
        for m in list(ob.modifiers):
            if m.type == "ARMATURE": bpy.ops.object.modifier_apply(modifier=m.name)
            elif m.type != "ARMATURE": ob.modifiers.remove(m)
        ob.parent = None; ob.matrix_world = Matrix()
    P = coords(b); faces = [tuple(p.vertices) for p in b.data.polygons]; uvl = b.data.uv_layers.active.data
    bones = {n: (rig.matrix_world @ rig.pose.bones[n].head).copy() for n in rig.pose.bones.keys()}
    head_m = rig.matrix_world @ rig.pose.bones["head"].matrix; head_r = rig.data.bones["head"].matrix_local
    H = rest[list(group["body"]), 2].max(); out = []
    J = {k: np.array(v) for k, v in joints.items()}
    arm_t = lambda q: np.clip(((np.abs(q[:, 0]) - J["upperarm01.L"][0]) / (J["wrist.L"][0] - J["upperarm01.L"][0])), -1, 2)

    def cut(keep, mat, tint, subdiv=1, from_group="helper-tights"):
        """Komad odjeće: dio navlake od početnih mjera, s istim početnim koordinatama za ukras."""
        g = group[from_group]; fs = [f for f in faces if all(i in g for i in f) and keep(rest[list(f)].mean(0))]
        ids = sorted({i for f in fs for i in f}); at = {i: k for k, i in enumerate(ids)}
        ob = mesh(name + "_" + mat, P[ids], [[at[i] for i in f] for f in fs], mat, tint)
        a = ob.data.attributes.new("rest", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", rest[ids].ravel())
        if subdiv: modify(ob, "SUBSURF", levels=subdiv)
        q = np.empty(len(ob.data.vertices) * 3, "f4"); ob.data.attributes["rest"].data.foreach_get("vector", q)
        return ob, q.reshape(-1, 3)

    def folds(q, scale, stretch=(1, 1, 1), s=0.):
        return np.array([noise.ridged_multi_fractal(Vector((p[0] * scale * stretch[0] + s, p[1] * scale * stretch[1], p[2] * scale * stretch[2])), .9, 2.1, 3, 1., 1.8) for p in q]) - 1.1

    hip, knee, ankle, shoulder, neck = J["upperleg01.L"][2], J["lowerleg01.L"][2], J["foot.L"][2], J["upperarm01.L"][2], J["neck01"][2]
    on_arm = lambda c: abs(c[0]) > J["upperarm01.L"][0] * .92 and c[2] > hip + .22
    wrist = J["wrist.L"][0]
    folk = wear.get("kroj")  # odjeća naroda dolazi iz narod.py, a vojnička i poslanička se gradi ovdje
    if folk:
        coat, waist, more = folk(SimpleNamespace(**locals())); out += [coat, *more]
    else:
        # čarape
        hose, q = cut(lambda c: ankle + .03 < c[2] < knee + .16 and not on_arm(c), "vuna", srgb(wear["carape"]))
        wr = folds(q, 9, (1, 1, 2.6), seed) * np.interp(q[:, 2], [ankle, ankle + .1, knee - .07, knee + .06], [.004, .0016, .001, .003])
        setco(hose, coords(hose) + normals(hose) * (.004 + wr)[:, None]); out.append(hose)
        # hlače s prorezima (pluderhose): trake drže dvije boje
        pants, q = cut(lambda c: knee + .06 < c[2] < hip + .14 and not on_arm(c), "vuna", (1, 1, 1), 2)
        cx = np.sign(q[:, 0]) * J["upperleg01.L"][0]; ang = np.arctan2(q[:, 1] - J["upperleg01.L"][1], q[:, 0] - cx)
        panes = wear.get("trake", 9); wave = np.cos(ang * panes); up = (q[:, 2] - knee - .06) / (hip + .08 - knee - .06)
        swell = np.clip(np.sin(np.clip(up, 0, 1) ** .62 * math.pi), 0, 1) ** .7; inner = np.clip(np.abs(q[:, 0]) / .055, 0, 1)
        off = .010 + swell * (wear.get("sirina", .042) + .011 * np.abs(wave) ** .5 + .006 * folds(q, 7, (1, 1, .4), seed + 3)) * (.25 + .75 * inner)
        setco(pants, coords(pants) + normals(pants) * off[:, None]); 
        slash = np.clip((-.30 - wave) / .4, 0, 1) * np.clip((swell - .2) * 5, 0, 1) * (wear.get("prorez") is not None); two = lambda k, a, c: np.asarray(srgb(a)) * (1 - k[:, None]) + np.asarray(srgb(c)) * k[:, None]
        paint(pants, two(slash, wear["hlace"], wear.get("prorez") or 0) * (1 - .35 * np.clip(-wave, 0, 1) * swell)[:, None]); pants.name = name + "_hlace"; out.append(pants)
        # prsluk (wams) s naboranim rukavima i skutom
        hem = hip + wear.get("skut", .02)
        coat, q = cut(lambda c: (c[2] > hem and c[2] < neck + .035) or (on_arm(c) and abs(c[0]) < wrist - .03), wear.get("tkanina", "barsun"), (1, 1, 1), 2)
        t = arm_t(q); arm = np.clip((np.abs(q[:, 0]) - J["upperarm01.L"][0] + .02) / .05, 0, 1) * (q[:, 2] > hip + .2)
        # rukav: gore naduven, stegnut iznad lakta, opet naduven, uz zglob uzak
        puff = np.interp(t, [-.1, .12, .30, .43, .52, .66, .9, 1.], [.006, .030, .034, .008, .012, .018, .004, .002]) * wear.get("rukav", 1)
        ax = J["upperarm01.L"]; bx = J["wrist.L"]; u = np.clip(t, 0, 1)[:, None]; mid = ax + (bx - ax) * u; mid[:, 0] *= np.sign(q[:, 0]); mid[:, 1] += np.interp(t, [0, .5, 1], [0, .012, 0])
        aa = np.arctan2(q[:, 2] - mid[:, 2], q[:, 1] - mid[:, 1]); rib = np.cos(aa * 8)
        waist = hip + .13; tr = 1 - arm; z = q[:, 2]
        skirt = np.clip((waist - z) / (waist - hem), 0, 1); ang = np.arctan2(q[:, 1], q[:, 0]); pleat = np.cos(ang * 26)
        body_off = .011 + skirt ** 1.2 * (.050 + .012 * pleat) + .010 * np.exp(-((z - shoulder + .16) / .13) ** 2) + folds(q, 6.5, (1, 1, 1.2), seed) * .0055 * np.clip((shoulder + .02 - z) / .1, 0, 1)
        arm_off = puff * (1 + .20 * np.abs(rib) ** .6) + .005 + folds(q, 10, (2.2, .8, .8), seed + 5) * .006 * np.interp(t, [0, .25, .45, .6, 1], [.5, .5, 1.4, 1., .5])
        g = coat.vertex_groups.new(name="trup")
        for i in np.flatnonzero((arm < .6) & (z < neck)): g.add([int(i)], float(1 - arm[i]), "REPLACE")
        modify(coat, "SMOOTH", factor=.6, iterations=26, vertex_group="trup"); body_off = body_off + .007 * np.clip((neck - z) / .05, 0, 1)
        n = normals(coat); setco(coat, coords(coat) + n * (body_off * tr + arm_off * arm)[:, None])
        trim = np.asarray(srgb(wear.get("porub", 0x2a1c14)))
        base = np.tile(np.asarray(srgb(wear["prsluk"])), (len(q), 1)); 
        lining = np.clip((-.35 - rib) / .4, 0, 1) * (arm > .5) * np.clip(np.minimum(t - .02, .38 - t) * 25, 0, 1) * (wear.get("podstava") is not None)
        base = base * (1 - lining[:, None]) + np.asarray(srgb(wear.get("podstava") or 0)) * lining[:, None]
        band = ((arm > .5) & (np.abs(t - .43) < .022)) | ((arm < .5) & (z < hem + .022)); base[band] = trim
        paint(coat, base * (1 - .28 * np.clip(-pleat, 0, 1) * skirt)[:, None]); out.append(coat)
        # kopčanje: dugmad i gajtan niz grudi
        v = coords(coat); fr = np.flatnonzero((np.abs(q[:, 0]) < .014) & (q[:, 1] < 0) & (z > waist + .02) & (z < neck + .01)); nn = normals(coat); line = []
        for hh in np.linspace(waist + .03, neck, 13):
            i = fr[np.argmin(np.abs(z[fr] - hh) + np.abs(q[fr, 0]) * 3)]; line.append((Vector(v[i]), Vector(nn[i])))
        V, F = [], []
        for c, d in line:
            a = d.orthogonal().normalized(); e = d.cross(a); at = len(V)
            for hgt, rr in ((-.002, .0075), (.003, .0080), (.006, .0045), (.0068, .0005)):
                for i in range(8): V.append(c + d * hgt + (a * math.cos(i * math.pi / 4) + e * math.sin(i * math.pi / 4)) * rr)
            F += [(at + j * 8 + i, at + j * 8 + (i + 1) % 8, at + j * 8 + 8 + (i + 1) % 8, at + j * 8 + 8 + i) for j in range(3) for i in range(8)]
        out.append(mesh(name + "_dugmad", V, F, "kozac", srgb(wear.get("dugme", 0x7a5f33))))
    # tijelo: ostaje samo ono što viri iz odjeće
    skin_ids = group["body"]
    def bare(f):
        c = rest[list(f)].mean(0)
        return (c[2] > neck - .02 and abs(c[0]) < .13) or (abs(c[0]) > wrist - wear.get("zavrnuto", .06) and c[2] > hip - .2) or (wear.get("bos") and c[2] < knee + .02)
    fs = [(p.index, tuple(p.vertices)) for p in b.data.polygons if all(i in skin_ids for i in p.vertices) and bare(p.vertices)]
    ids = sorted({i for _, f in fs for i in f}); at = {i: k for k, i in enumerate(ids)}
    skin = mesh(name + "_koza", P[ids], [[at[i] for i in f] for _, f in fs], look["koza"], (1, 1, 1))
    lay = skin.data.uv_layers.new(name="UVMap"); lay.data.foreach_set("uv", np.array([uvl[li].uv[:] for i, _ in fs for li in b.data.polygons[i].loop_indices], "f4").ravel())
    modify(skin, "SUBSURF", levels=1); out.append(skin)
    for ob, mat in ((eyes, "oko"), (brows, "obrva_" + look.get("brow", "eyebrow006"))):
        ob.data.materials.clear(); ob.data.materials.append(bpy.data.materials.get(mat) or bpy.data.materials.new(mat))
        for a in list(ob.data.color_attributes): ob.data.color_attributes.remove(a)
        c = ob.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); c.data.foreach_set("color", np.tile([*(srgb(look["kosa"]) if mat != "oko" else (1, 1, 1)), 1.], len(ob.data.vertices)).astype("f4")); out.append(ob)
    # cipele: širok prednji dio, kako se nosilo oko 1530.
    for s in () if wear.get("bos") else (1, -1):
        fs = [f for f in faces if all(i in skin_ids for i in f) and rest[list(f)].mean(0)[2] < ankle + .035 and rest[f[0]][0] * s > 0]
        ids = sorted({i for f in fs for i in f}); at = {i: k for k, i in enumerate(ids)}
        q0, p0 = rest[ids], P[ids].copy(); toe = np.clip((q0[:, 1].mean() - q0[:, 1]) / .12, 0, 1)
        o = mesh(name + "_cipela", p0, [[at[i] for i in f] for f in fs], "kozac", srgb(wear.get("cipele", 0x2b1e16)))
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0); bm.to_mesh(o.data); bm.free()
        modify(o, "REMESH", mode="VOXEL", voxel_size=.007); modify(o, "SMOOTH", factor=.6, iterations=16); v = coords(o); nn = normals(o); lowz = v[:, 2].min()
        v += nn * .013; v[:, 2] = np.where(v[:, 2] < lowz + .012, lowz - .006, v[:, 2]); setco(o, v)
        modify(o, "DECIMATE", ratio=.35)
        if "Col" not in o.data.color_attributes:
            c = o.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); c.data.foreach_set("color", np.tile([*srgb(wear.get("cipele", 0x2b1e16)), 1.], len(o.data.vertices)).astype("f4"))
        o.data.shade_smooth(); out.append(o)
    # košulja: nabrana kragna i manžete
    def ruffle(centre, axis, radius, height, waves, tint=(.80, .77, .68), squash=1.0):
        axis = Vector(axis).normalized(); a = axis.orthogonal().normalized(); c = axis.cross(a); V, F, n = [], [], waves * 6
        for j in range(5):
            for i in range(n):
                g = 2 * math.pi * i / n; k = j / 4; rr = radius * (1 + .07 * k + .07 * k * math.sin(g * waves))
                V.append(Vector(centre) + (a * math.cos(g) + c * math.sin(g) * squash) * rr + axis * height * (k + .12 * k * math.cos(g * waves * 2 + 1)))
        F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(4) for i in range(n)]
        o = mesh(name + "_kragna", V, F, "lan", tint); modify(o, "SOLIDIFY", thickness=.0025); return o
    nb, hb = bones["neck01"], bones["head"]
    ring = [i for i in group["body"] if abs(rest[i][2] - (neck + .022)) < .010 and abs(rest[i][0]) < .075]; c = (P[ring].max(0) + P[ring].min(0)) / 2; rad = min(.074, np.linalg.norm(P[ring] - c, axis=1).max())
    if not folk: out.append(ruffle(Vector(c) - (hb - nb).normalized() * .014, hb - nb, rad * .98, .024, 15))
    for s in () if folk else "LR":
        w, e = bones["wrist." + s], bones["lowerarm02." + s]; d = (w - e).normalized(); out.append(ruffle(w - d * .036, d, .037, .040, 9, squash=.80))
    # pojas
    k = [i for i in range(len(coat.data.vertices))]; cv = coords(coat); cr = np.empty(len(cv) * 3, "f4"); coat.data.attributes["rest"].data.foreach_get("vector", cr); cr = cr.reshape(-1, 3)
    sel = np.flatnonzero((np.abs(cr[:, 2] - waist) < .012) & (np.abs(cr[:, 0]) < .24)); c = cv[sel].mean(0); th = np.arctan2(cv[sel, 1] - c[1], cv[sel, 0] - c[0]); rr = np.hypot(cv[sel, 1] - c[1], cv[sel, 0] - c[0]); V, F, n = [], [], 40
    for i in range(n):
        g = -math.pi + 2 * math.pi * i / n; m = np.abs((th - g + math.pi) % (2 * math.pi) - math.pi) < .16; R = (rr[m].max() if m.any() else rr.max()) + .003; z0 = cv[sel][m, 2].mean() if m.any() else c[2]
        for dz, dr in ((-.018, .001), (-.018, .006), (.018, .006), (.018, .001)): V.append((c[0] + math.cos(g) * (R + dr), c[1] + math.sin(g) * (R + dr), z0 + dz))
    F = [(i * 4 + j, ((i + 1) % n) * 4 + j, ((i + 1) % n) * 4 + j + 1, i * 4 + j + 1) for i in range(n) for j in range(3)]
    if wear.get("pojas", 1): out.append(mesh(name + "_pojas", V, F, wear.get("pojas_od", "kozac"), srgb(wear.get("pojas") or 0x3a2617)))
    # kosa i brada
    A = head_m @ head_r.inverted(); inv = A.inverted(); sc = rest[list(group["scalp"])]; ears = rest[list(group["ears"])]; sy = (sc[:, 1].max() - sc[:, 1].min()) / 2; head_c = Vector((0, float(sc[:, 1].max() - .098), float(ears[:, 2].mean() + .012)))
    src = mesh("tmp", rest, [f for f in faces if all(i in skin_ids for i in f)], "tmp", smooth=False); polys = src.data.polygons
    scalp = [p.index for p in polys if sum(i in group["scalp"] for i in p.vertices) >= 3]
    top = H; chin = joints["head"].z + .005; strands = []; tint = srgb(look["kosa"])
    # u početnim koordinatama glave; naprijed je -y
    length = look.get("duzina", .13); brim = top - .045 if wear.get("kapa") else top - wear["obod"] if wear.get("obod") else 9
    for p, nn in on_surface(src, scalp, 0 if wear.get("rubac") else look.get("vlasi", 3600), seed):
        if p.z > brim + .012 or (look.get("tonzura") and p.z > top - .035): continue
        L = length * r.uniform(.75, 1.15); pts, v = [p.copy()], (nn * .22 + Vector((r.uniform(-.16, .16) + p.x * 1.5, .40, -.85))).normalized(); q = p.copy()
        L *= .75 + .25 * min(1, max(0, (p.y - head_c.y + .08) / .08))
        front = look.get("val") and p.y < head_c.y + .01
        if front: v = Vector((math.copysign(1, p.x) * 1.1, .55, .10 - .5 * min(1, abs(p.x) / .05))).normalized()  # razdjeljak po sredini
        for i in range(5):
            v = (v + Vector((-p.x * .9 * (i > 2), .03 - .10 * (i > 2), -.40)) + Vector((r.uniform(-.10, .10), r.uniform(-.10, .10), 0))).normalized(); q = q + v * L / 5
            d = q - head_c; e = Vector((d.x / .087, d.y / .108, d.z / (.128 if d.z > 0 else .30))); 
            lift = 1.0 + .10 * r.random()
            if e.length < lift: q = head_c + d / max(e.length, .2) * lift
            if q.y < head_c.y - .055 and q.z < head_c.z + .02: q.x += math.copysign(.012, q.x) # ne preko lica
            if look.get("val"):  # kosa pada uz vrat, ne strši u stranu
                w = math.hypot((q.x - head_c.x) / .087, (q.y - head_c.y) / .108); m = 1.10 + .10 * r.random()
                if w > m: q.x, q.y = head_c.x + (q.x - head_c.x) * m / w, head_c.y + (q.y - head_c.y) * m / w
            if look.get("val") and q.y < head_c.y - .01 and q.z < head_c.z + .062: q.x = math.copysign(max(abs(q.x), .073 + .012 * r.random()), p.x); q.y = max(q.y, head_c.y - .062)  # lice ostaje otkriveno
            pts.append(q.copy())
        if look.get("val"):  # talasasti pramenovi: susjedne dlake se povijaju zajedno
            f = noise.noise(p * 38 + Vector((seed, 0, 0))) * 5; fine = [pts[0]]
            for i in range(15):
                t = (i + 1) / 15 * 5; j = min(4, int(t)); q = pts[j].lerp(pts[j + 1], t - j); u = (i + 1) / 15; d = q - head_c; side = Vector((-d.y, d.x, 0)).normalized(); wave = look["val"] * u ** .7
                if d.y < -.02 and d.z < .06: wave *= .5
                fine.append(q + side * wave * math.sin(u * 13 + f) + Vector((d.x, d.y, 0)).normalized() * wave * .8 * (1 + math.cos(u * 13 + f)))
            pts = fine
        strands.append(([A @ x for x in pts], A.to_3x3() @ nn))
    h = ribbons(strands, look.get("dlaka", .0021), "kosa", tint, seed=seed); 
    if h: out.append(h)
    if look.get("brada", 0):
        lips = rest[list(group["lips"])]; ly, lz, lx = lips[:, 1].min(), lips[:, 2].mean(), np.abs(lips[:, 0]).max(); low = lips[:, 2].min(); high = lips[:, 2].max()
        ear = rest[list(group["ears"])]; ey, ez = ear[:, 1].mean(), ear[:, 2].min()
        def beard(c):
            if c.y > ey - .004 or abs(c.x) > .085: return False
            t = (c.y - ly) / (ey - ly); line = low + .002 + (ez + .03 - low) * max(0, t) ** .8
            must = high + .002 < c.z < high + .017 and abs(c.x) < lx + .012 and c.y < ly + .03
            return must or (c.z < line and not (low - .006 < c.z < high + .003 and abs(c.x) < lx + .004) and c.z > low - .062 + .030 * max(0, t))
        chosen = [p.index for p in polys if len(p.vertices) >= 3 and beard(p.center) and p.normal.z > -.92]; strands = []
        for p, nn in on_surface(src, chosen, look.get("dlake", 2600), seed + 9):
            t = max(0, min(1, (p.y - ly) / (ey - ly))); L = look["brada"] * (1 - .7 * t) * (.45 if p.z > low else 1) * r.uniform(.6, 1.15); q, v, pts = p - nn * .001, (nn * .9 + Vector((p.x * 3, -.1, -.6))).normalized(), [p - nn * .001]
            for i in range(3):
                v = (v + Vector((-p.x * 2.5, 0, -.55)) + Vector((r.uniform(-.25, .25), r.uniform(-.2, .2), r.uniform(-.1, .1)))).normalized(); q = q + v * L / 3; pts.append(q.copy())
            strands.append(([A @ x for x in pts], A.to_3x3() @ nn))
        h = ribbons(strands, look.get("dlaka_brade", .0013), "kosa", srgb(look.get("boja_brade", look["kosa"])), seed=seed + 2)
        if h: out.append(h)
    bpy.data.objects.remove(src)
    # kapa: ravna beretka s prorezanim obodom i nojevim perom
    if wear.get("kapa"):
        n = 72; V, F = [], []; tilt = Matrix.Rotation(math.radians(wear.get("nagib", 12)), 3, "Y") @ Matrix.Rotation(math.radians(-7), 3, "X"); c0 = Vector((0, head_c.y - .006, top - .040))
        prof = [(.086, -.012), (.092, -.010), (.128, .000), (.139, .006), (.137, .012), (.100, .013), (.092, .016), (.112, .030), (.108, .048), (.080, .058), (.040, .060), (.001, .058)]
        for rr, zz in prof:
            for i in range(n):
                g = 2 * math.pi * i / n; k = 1 + (.045 * math.sin(g * 3 + seed) + .02 * math.sin(g * 7)) * (rr > .095); cut2 = .82 if .11 < rr and zz < .013 and i % 18 in (0,) else 1
                puffy = .006 * noise.noise(Vector((math.cos(g) * 3, math.sin(g) * 3, zz * 30 + seed)))
                V.append(A @ (c0 + tilt @ Vector((math.cos(g) * rr * k * cut2 * .94, math.sin(g) * rr * k * cut2 * 1.06, zz + puffy * (zz > .013) + (.010 * math.sin(g * 2 + 1) if rr > .12 else 0)))))
        F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(prof) - 1) for i in range(n)]
        cap = mesh(name + "_kapa", V, F, "vuna", srgb(wear["kapa"])); out.append(cap)
        if wear.get("pero"):
            S = []; base = c0 + tilt @ Vector((.095, -.03, .012)); prev = None
            for i in range(150):
                t = i / 149; a = t * 1.9; q = base + tilt @ Vector((.030 * math.sin(a * 1.2), .30 * t * (1 - .15 * t) + .01, .115 * math.sin(a) + .02 * t)); d = Vector((0, 1, .5 - t)).normalized()
                for s in (-1, 1):
                    L = .040 * math.sin(math.pi * min(1, t * .93 + .06)) ** .6 * r.uniform(.8, 1.15); side = Vector((s * .9, .45, .25 * s)).normalized(); pts = [q + side * L * k / 3 + Vector((0, .012 * k / 3, -.016 * (k / 3) ** 2)) for k in range(4)]
                    S.append(([A @ x for x in pts], A.to_3x3() @ Vector((0, .2, 1))))
            out.append(ribbons(S, .0024, "kosa", srgb(wear["pero"]), .15, seed)); out[-1].name = name + "_pero"
    fine = look.get("fino", 1.)
    for ob in out:
        m = ob.data.materials[0].name; slim(ob, int(fine * {"vuna": 13000, "barsun": 21000, "lan": 2600, "kozac": 1800, **look.get("mreza", {})}.get(m, 14000 if m.startswith("koza") else 1e9)))
    bpy.data.objects.remove(b); bpy.data.objects.remove(rig)
    for ob in out:
        if not ob.data.uv_layers or ob.data.materials[0].name in ("vuna", "barsun", "lan", "kozac"): boxuv(ob, {"vuna": .32, "barsun": .30, "lan": .22, "kozac": .3}.get(ob.data.materials[0].name, .3))
    return out, bones
