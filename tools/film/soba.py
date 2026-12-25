"""Soba s portretom u glavnoj kuli (docs/PODGRADJE-I-NAROD.md, dio 7). Za unutrašnjost nema izvora: sve je zamišljeno po Srebreniku.
  blender -b --factory-startup -P soba.py -- izlaz=soba.exr portret=portret.png [dolina=prozor.png] w= h= spp= [pano=1] [kralj=a.blend mjesto=x,y,ugao] [gledaj=az,visina,fov]
Koordinate: ishodište u osi kule na podu (kota 4,8), X istok, Y sjever, Z gore."""
import bpy, bmesh, sys, os, math, random, time
import numpy as np
from pathlib import Path
from mathutils import Matrix, Vector, noise
A = dict(a.split("=", 1) for a in sys.argv[sys.argv.index("--") + 1:]); S = Path(A.get("s") or os.environ["FILM_RAD"]); T = S / "ph/tex"
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; t0 = time.time(); say = lambda *a: print("##", round(time.time() - t0, 1), *a, flush=True)
r = random.Random(1461); AP, WALL, H = 3.2, 1.6, 2.9
ang = lambda i: math.radians(5 + 22.5 + 45 * i)
def side(i, u=0., d=AP, z=0.):  # tačka na strani i: u udesno gledano iznutra prema zidu, d od ose
    a = ang(i); n = Vector((math.cos(a), math.sin(a), 0)); return n * d + Vector((n.y, -n.x, 0)) * u + Vector((0, 0, z))
def frame(i, u=0., d=AP, z=0.):  # lokalno: X udesno, Y prema sobi, Z gore
    a = ang(i); n = Vector((math.cos(a), math.sin(a), 0)); x = Vector((n.y, -n.x, 0)); M = Matrix((x, -n, Vector((0, 0, 1)))).transposed().to_4x4(); M.translation = side(i, u, d, z); return M

# ---------- materijali ----------
class Mat:
    def __init__(s, name): s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear(); s.out = s.n("OutputMaterial"); s.g = s.n("NewGeometry"); s.o = s.n("TexCoord")
    def n(s, k, **kw):
        x = s.t.nodes.new("ShaderNode" + k); [setattr(x, a, b) for a, b in kw.items()]; return x
    def set(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
        else: sock.default_value = (*v, 1) if isinstance(v, tuple) and len(v) == 3 and sock.type == "RGBA" else v
    def math(s, op, a, b=0.): x = s.n("Math", operation=op); s.set(x.inputs[0], a); s.set(x.inputs[1], b); return x.outputs[0]
    def step(s, v, a, b): q = s.n("MapRange", interpolation_type="SMOOTHSTEP"); [s.set(q.inputs[i], z) for i, z in enumerate((v, a, b, 0., 1.))]; return q.outputs[0]
    def mix(s, f, a, b, mode="MIX"): x = s.n("Mix", data_type="RGBA", blend_type=mode); s.set(x.inputs[0], f); s.set(x.inputs[6], a); s.set(x.inputs[7], b); return x.outputs[2]
    def map(s, vec, k, rot=(0, 0, 0)): x = s.n("Mapping"); s.set(x.inputs[0], vec); x.inputs["Scale"].default_value = (k,) * 3 if isinstance(k, (int, float)) else k; x.inputs["Rotation"].default_value = rot; return x.outputs[0]
    def tex(s, d, f, vec, box=True, data=False):
        x = s.n("TexImage", projection="BOX" if box else "FLAT"); x.projection_blend = .25 if box else 0; x.image = bpy.data.images.load(str(T / d / f) if d else f, check_existing=True); s.set(x.inputs[0], vec)
        if data: x.image.colorspace_settings.name = "Non-Color"
        return x.outputs[0]
    def noise(s, size, vec, detail=4.): x = s.n("TexNoise"); s.set(x.inputs["Vector"], vec); x.inputs["Scale"].default_value = 1 / size; x.inputs["Detail"].default_value = detail; return x.outputs[0]
    def bump(s, h, dist, nor=None): x = s.n("Bump"); s.set(x.inputs["Height"], h); x.inputs["Distance"].default_value = dist; [s.set(x.inputs["Normal"], nor)] if nor else None; return x.outputs[0]
    def done(s, col, rough=.9, nor=None, metal=0., **kw):
        p = s.n("BsdfPrincipled"); s.set(p.inputs["Base Color"], col); s.set(p.inputs["Roughness"], rough); s.set(p.inputs["Metallic"], metal)
        if nor: s.set(p.inputs["Normal"], nor)
        for k, v in kw.items(): s.set(p.inputs[k.replace("_", " ")], v)
        s.t.links.new(p.outputs[0], s.out.inputs[0]); return s.m
def wood(name, d, size, tint, rough=.75, along=0):
    m = Mat(name); a = m.n("Attribute", attribute_name="ton").outputs[2]; v = m.map(m.o.outputs[2], 1 / size); c = m.tex(d, "Diffuse.jpg", v, box=False); b = m.tex(d, "Displacement.jpg", v, box=False, data=True)
    c = m.mix(1., c, tint, "MULTIPLY"); hs = m.n("HueSaturation"); m.set(hs.inputs["Color"], c); m.set(hs.inputs["Value"], m.math("ADD", m.math("MULTIPLY", a, .5), .72)); hs.inputs["Saturation"].default_value = .9
    dirt = m.step(m.noise(.35, m.g.outputs[0]), .40, .72); c = m.mix(m.math("MULTIPLY", dirt, .45), hs.outputs[0], (.055, .040, .028)); return m.done(c, rough, m.bump(b, .012))
def wall():
    m = Mat("zid"); P = m.g.outputs[0]; v = m.map(P, .55); pc, pb = m.tex("white_rough_plaster", "Diffuse.jpg", v), m.tex("white_rough_plaster", "Displacement.jpg", v, data=True); pc = m.mix(.74, pc, (.66, .62, .54)); sv = m.map(P, .42); st, sb = m.tex("rock_boulder_dry", "Diffuse.jpg", sv), m.tex("rock_boulder_dry", "Displacement.jpg", sv, data=True)
    warp = m.n("VectorMath", operation="ADD"); m.set(warp.inputs[0], m.map(P, (3.2, 3.2, 5.2))); nz = m.n("TexNoise"); m.set(nz.inputs["Vector"], P); nz.inputs["Scale"].default_value = 3; q = m.n("VectorMath", operation="SCALE"); m.set(q.inputs[0], nz.outputs[1]); q.inputs["Scale"].default_value = .55; m.set(warp.inputs[1], q.outputs[0])
    vo = m.n("TexVoronoi", feature="DISTANCE_TO_EDGE"); m.set(vo.inputs["Vector"], warp.outputs[0]); vc = m.n("TexVoronoi"); m.set(vc.inputs["Vector"], warp.outputs[0]); edge = m.step(vo.outputs[0], .02, .16); tone = m.n("SeparateColor"); m.set(tone.inputs[0], vc.outputs[1])
    stone = m.mix(1., st, m.mix(tone.outputs[0], (2.1, 1.95, 1.70), (1.45, 1.36, 1.22)), "MULTIPLY"); stone = m.mix(edge, m.mix(1., pc, (.60, .53, .42), "MULTIPLY"), stone)
    bare = m.step(m.math("ADD", m.noise(1.15, P, 6.), m.math("MULTIPLY", m.noise(.10, P), .16)), .690, .720)
    lime = m.mix(1., pc, (.90, .82, .67), "MULTIPLY"); lime = m.mix(m.math("MULTIPLY", m.step(m.noise(.55, P, 6.), .42, .75), .35), lime, m.mix(1., pc, (.60, .50, .36), "MULTIPLY"))
    x = m.n("SeparateXYZ"); m.set(x.inputs[0], P); col = m.mix(bare, lime, stone)
    hearth = m.n("VectorMath", operation="DISTANCE"); m.set(hearth.inputs[0], P); hearth.inputs[1].default_value = side(3, 0, AP - .1, 1.2)
    soot = m.math("ADD", m.math("MULTIPLY", m.step(m.math("ADD", x.outputs[2], m.math("MULTIPLY", m.noise(.7, P), .9)), 2.3, 3.9), .5), m.math("MULTIPLY", m.math("SUBTRACT", 1., m.step(hearth.outputs["Value"], .35, 1.5)), .5)); damp = m.math("MULTIPLY", m.math("SUBTRACT", 1., m.step(m.math("ADD", x.outputs[2], m.math("MULTIPLY", m.noise(.4, P), .5)), .18, .62)), .40)
    col = m.mix(m.math("MINIMUM", soot, .8), col, (.055, .043, .033)); col = m.mix(damp, col, m.mix(1., col, (.45, .40, .33), "MULTIPLY"))
    h = m.math("ADD", m.math("MULTIPLY", m.math("ADD", m.math("MULTIPLY", edge, .9), m.math("MULTIPLY", sb, .7)), m.math("ADD", m.math("MULTIPLY", bare, .75), .22)), m.math("MULTIPLY", m.math("SUBTRACT", 1., bare), m.math("ADD", .55, m.math("MULTIPLY", pb, .25)))); return m.done(col, .93, m.bump(h, .016))
def plain(name, col, rough, metal=0., grain=.0, size=.02):
    m = Mat(name); P = m.o.outputs[3]; n = m.noise(size, P, 5.); c = m.mix(m.math("MULTIPLY", m.step(n, .35, .75), .55), col, tuple(x * .45 for x in col)); return m.done(c, rough, m.bump(n, grain) if grain else None, metal)
def cloth(name, d, size, tint, bump=.004): m = Mat(name); v = m.map(m.o.outputs[2], 1 / size); return m.done(m.mix(1., m.tex(d, "Diffuse.jpg", v, box=False), tint, "MULTIPLY"), .95, m.bump(m.tex(d, "Displacement.jpg", v, box=False, data=True), bump), Sheen_Weight=.3)
def light(name, col, k): m = Mat(name); e = m.n("Emission"); e.inputs[0].default_value = (*col, 1); e.inputs[1].default_value = k; m.t.links.new(e.outputs[0], m.out.inputs[0]); return m.m
OAK, BEAM, OLD, ZID = wood("hrast", "old_planks_02", 1., (.72, .54, .37), .62), wood("greda", "weathered_planks", 1., (.62, .48, .35), .8), wood("daska", "old_planks_02", 1., (.36, .28, .20), .8), wall()
ROW = {"hrast": (7, .020), "daska": (7, .020), "greda": (9, .062)}  # koliko dasaka ima snimak i gdje počinje prva
IRON, STONE, WAX, BRASS, CLAY = plain("gvozdje", (.06, .055, .05), .55, .85, .002), plain("tesanik", (.50, .45, .37), .9, 0, .012, .05), Mat("vosak"), plain("mjed", (.62, .43, .17), .34, 1., .0006), plain("glina", (.34, .17, .09), .7, 0, .001)
WAX.done((.86, .74, .50), .42, None, 0., Subsurface_Weight=.6, Subsurface_Scale=.012); WAX = WAX.m

# ---------- oblici ----------
def ob(name, V, F, mat, smooth=False, uv=None, bev=0.):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], F); me.materials.append(mat); me.polygons.foreach_set("use_smooth", [smooth] * len(F)); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    if uv: l = me.uv_layers.new(name="UVMap"); l.data.foreach_set("uv", np.array([uv[i] for p in me.polygons for i in p.vertices], "f4").ravel())
    if bev: m = o.modifiers.new("b", "BEVEL"); m.width = bev; m.segments = 2; m.limit_method = "ANGLE"
    return o
def plank(M, size, mat, wob=.004, bev=.006, cuts=10):
    """Daska ili greda, dužina po X; zasebna građa, ton i sitno krivljenje."""
    L, w, h = size; sd = r.random() * 100; V, F, U = [], [], []; n = cuts; ring4 = [(-1, -1), (1, -1), (1, 1), (-1, 1)]; ou = r.random() * 5; nb, first = ROW[mat.name.split(".")[0]]; bd = [first + (r.randrange(nb) + .07) / nb for _ in range(4)]; wide = .86 / nb; flip = r.random() < .5; along = 1.6 * max(1, min(w, h * 3) / .24)
    for i in range(n + 1):
        x = (i / n - .5) * L; dy, dz = noise.noise(Vector((x * .9, sd, 0))) * wob * 3, noise.noise(Vector((x * .9, sd, 9))) * wob * 2
        for k in range(5): a, b = ring4[k % 4]; V.append(M @ Vector((x, a * w / 2 + dy + noise.noise(Vector((x * 5, a, sd))) * wob, b * h / 2 + dz + noise.noise(Vector((x * 5, b + 5, sd))) * wob))); U.append((0, ou + x / along))
    F = [(i * 5 + k, i * 5 + k + 1, i * 5 + k + 6, i * 5 + k + 5) for i in range(n) for k in range(4)]; e = len(V); 
    for i in (0, n): V += [V[i * 5 + k].copy() for k in range(4)]; U += [(0, 0)] * 4
    F += [(e, e + 1, e + 2, e + 3), (e + 7, e + 6, e + 5, e + 4)]; o = ob("daska", V, F, mat, uv=U); l = o.data.uv_layers["UVMap"].data
    for p_ in o.data.polygons:
        vs = list(p_.vertices); ks = sorted({v % 5 for v in vs}) if max(vs) < e else None
        for li, v in zip(p_.loop_indices, vs):
            if ks is None: q_ = (v - e) % 4; l[li].uv = (bd[0] + wide * (q_ in (1, 2)), ou + h / along * (q_ > 1)); continue
            f_ = min(1., (w, h)[ks[0] % 2] / (w * 1.02)); l[li].uv = (bd[ks[0]] + wide * f_ * ((v % 5) != ks[0]), ou + (v // 5 / n - .5) * L / along)
    a = o.data.attributes.new("ton", "FLOAT", "POINT"); a.data.foreach_set("value", [r.random()] * len(V)); 
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0005); bm.to_mesh(o.data); bm.free(); m = o.modifiers.new("b", "BEVEL"); m.width = bev; m.segments = 2; m.limit_method = "ANGLE"; return o
def lathe(M, prof, mat, n=32, wob=0.): 
    V = [M @ Vector((math.cos(2 * math.pi * i / n) * k * (1 + wob * noise.noise(Vector((i * .4, h * 30, k)))), math.sin(2 * math.pi * i / n) * k * (1 + wob * noise.noise(Vector((i * .4, h * 30, k + 9)))), h)) for k, h in prof for i in range(n)]
    return ob("tokareno", V, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(prof) - 1) for i in range(n)], mat, True)
def box(M, a, b, mat, bev=.008): 
    V = [M @ Vector((x, y, z)) for z in (a[2], b[2]) for x, y in ((a[0], a[1]), (b[0], a[1]), (b[0], b[1]), (a[0], b[1]))]; o = ob("kvadar", V, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mat, bev=bev); I = M.inverted(); D = [abs(b[k] - a[k]) for k in range(3)]; g = D.index(max(D)); l = o.data.uv_layers.new(name="UVMap").data; bs = r.randrange(7) / 7 + .03
    for p_ in o.data.polygons:
        for li, v in zip(p_.loop_indices, p_.vertices): c_ = I @ o.data.vertices[v].co; t = sum(c_[k] - a[k] for k in range(3) if k != g); l[li].uv = (bs + min(.12, t * .6), (c_[g] - a[g]) / 1.6 + bs)
    t_ = o.data.attributes.new("ton", "FLOAT", "POINT"); t_.data.foreach_set("value", [r.random()] * len(V)); return o
def loft(i, secs, mat, arch=0.):  # presjeci (d, pola širine, z0, z1) uzduž strane i
    V, n = [], 0
    for d, w, z0, z1 in secs:
        k = 9 if arch else 2; top = [(w - 2 * w * j / (k - 1), z1 - arch * (abs(2 * j / (k - 1) - 1)) ** 2) for j in range(k)]; q = [(-w, z0), (w, z0)] + top; n = len(q); V += [side(i, u, d, z) for u, z in q]
    F = [(j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k) for j in range(len(secs) - 1) for k in range(n)] + [tuple(range(n)), tuple(range((len(secs) - 1) * n, len(secs) * n))]; return ob("rez", V, F, mat)

# ---------- zid ----------
R0, R1 = AP / math.cos(math.pi / 8), (AP + WALL) / math.cos(math.pi / 8); cut = []
V = [Vector((math.cos(math.radians(5 + 45 * i)) * R, math.sin(math.radians(5 + 45 * i)) * R, z)) for R in (R0, R1) for z in (-.5, H + .45) for i in range(8)]
F = [f for i in range(8) for f in ((i, (i + 1) % 8, 8 + (i + 1) % 8, 8 + i), (16 + i, 16 + (i + 1) % 8, 24 + (i + 1) % 8, 24 + i), (i, (i + 1) % 8, 16 + (i + 1) % 8, 16 + i), (8 + i, 8 + (i + 1) % 8, 24 + (i + 1) % 8, 24 + i))]
shell = ob("zid", V, F, ZID); E = AP + WALL
cut.append(loft(5, [(AP - .1, .86, .46, 2.72), (AP + 1.15, .74, .46, 2.66)], ZID, .30)); cut.append(loft(5, [(AP - .1, .34, .02, .6), (AP + 1.15, .30, .02, .6)], ZID)); cut.append(loft(5, [(AP + 1.0, .46, 1.36, 2.62), (E + .1, .40, 1.40, 2.60)], ZID, .16))
for i in (1, 6): cut.append(loft(i, [(AP - .1, .40, .92, 2.42), (E - .28, .13, 1.12, 2.36), (E + .1, .10, 1.2, 2.32)], ZID, .05))
cut.append(loft(3, [(AP - .1, .56, .03, 1.12), (AP + .52, .46, .03, 1.02), (AP + .72, .38, .03, .9)], ZID, .14)); cut.append(loft(3, [(AP + .22, .30, .8, 3.0), (AP + .62, .30, .8, 3.0)], ZID))
cut.append(loft(4, [(AP - .1, .27, 1.18, 1.72), (AP + .32, .25, 1.18, 1.68)], ZID, .10))  # niša u zidu
bpy.context.view_layer.objects.active = shell
for c in cut:
    m = shell.modifiers.new("r", "BOOLEAN"); m.object = c; m.solver = "EXACT"; bpy.ops.object.modifier_apply(modifier=m.name); bpy.data.objects.remove(c)
m = shell.modifiers.new("v", "REMESH"); m.mode = "VOXEL"; m.voxel_size = float(A.get("zrno", .028)); bpy.ops.object.modifier_apply(modifier="v")
n = len(shell.data.vertices); q = np.empty(n * 3, "f4"); shell.data.vertices.foreach_get("co", q); q = q.reshape(-1, 3); N = np.empty(n * 3, "f4"); shell.data.vertices.foreach_get("normal", N); N = N.reshape(-1, 3)
d = np.array([noise.noise(Vector(p) * 1.3) * .030 + noise.noise(Vector(p) * 4.2) * .016 + noise.noise(Vector(p) * 11) * .006 for p in q]); shell.data.vertices.foreach_set("co", (q + N * d[:, None]).ravel()); shell.data.polygons.foreach_set("use_smooth", [True] * len(shell.data.polygons)); say("zid", n)
# kamene klupe u prozorskoj niši i okvir prozora
for s in (-1, 1): box(frame(5), (s * .56 - .27, -1.12, .40), (s * .56 + .27, .03, .485), STONE, .015)
for u, w_, z0, z1 in ((-.50, .11, 1.30, 2.62), (.50, .11, 1.30, 2.62), (0, 1.1, 1.24, 1.38)): box(frame(5, 0, AP + 1.02), (u - w_ / 2, -.16, z0), (u + w_ / 2, .06, z1), STONE, .018)
for k in range(4): plank(frame(5, -.80 + .012 * k, AP + .93 - k * .155, 2.0) @ Matrix.Rotation(math.pi / 2, 4, "Y") @ Matrix.Rotation(0, 4, "X"), (1.22, .150, .028), OLD, .002, .003, 4)  # otvoren kapak
# kamin: dovratnici, nadvratna greda i napa
F3 = frame(3)
for s in (-1, 1): box(F3, (s * .70 - .13, -.05, 0), (s * .70 + .13, .22, 1.06), STONE, .02)
box(F3, (-.92, -.05, 1.06), (.92, .30, 1.30), STONE, .025); V = [F3 @ Vector(p) for p in ((-.86, -.1, 1.30), (.86, -.1, 1.30), (.86, .27, 1.30), (-.86, .27, 1.30), (-.40, -.1, 3.0), (.40, -.1, 3.0), (.40, .10, 3.0), (-.40, .10, 3.0))]; hood = ob("napa", V, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], ZID); hood.modifiers.new("v", "REMESH").voxel_size = .03; hood.data.polygons.foreach_set("use_smooth", [True] * 6)
box(F3, (-.72, -.02, -.03), (.72, .52, .035), STONE, .02)  # kameno ognjište
EMB = light("zar", (1, .22, .035), 9.)
for k in range(7):  # cjepanice
    a = r.uniform(-.5, .5); M = F3 @ Matrix.Translation((r.uniform(-.1, .1), -.22 - r.uniform(0, .16), .09 + .055 * (k // 3))) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "Y"); lathe(M, [(.001, -.24), (.040, -.24), (.045, 0), (.038, .24), (.001, .24)], BEAM, 9, .4)
for k in range(46): p = F3 @ Vector((r.gauss(0, .15), -.26 + r.gauss(0, .07), .05 + r.uniform(0, .04))); lathe(Matrix.Translation(p) @ Matrix.Rotation(r.random() * 3, 4, "X"), [(.001, -.016), (.016 * r.uniform(.6, 1.4), 0), (.001, .016)], EMB if r.random() < .55 else IRON, 6, .5)

# ---------- pod i strop ----------
P0 = math.radians(5 + 22.5 + 90)  # daske idu od kamina prema ulazu
RX = Matrix.Rotation(ang(3), 4, "Z"); y = -3.5
while y < 3.5:
    w_ = r.uniform(.24, .30); x0 = -3.6
    while x0 < 3.6:
        L = r.uniform(2.2, 3.8); plank(RX @ Matrix.Translation((x0 + L / 2, y + w_ / 2, -.022 + r.uniform(-.003, .003))) @ Matrix.Rotation(r.uniform(-.004, .004), 4, "X"), (L - .004, w_ - .006, .045), OAK, .0022, .005, 12); x0 += L
    y += w_
for k in range(-5, 6): plank(RX @ Matrix.Translation((k * .64, 0, H - .13)) @ Matrix.Rotation(math.pi / 2, 4, "Z"), (7.4, .22, .26), BEAM, .008, .016, 24)
y = -3.6
while y < 3.6: w_ = r.uniform(.22, .30); plank(RX @ Matrix.Translation((0, y + w_ / 2, H + .022)), (7.4, w_ - .008, .04), OLD, .003, .004, 14); y += w_
box(Matrix(), (-3.7, -3.7, H + .10), (3.7, 3.7, H + .20), OLD, 0); box(Matrix(), (-3.6, -3.6, -.40), (3.6, 3.6, -.30), OLD, 0)  # ispod dasaka je mrak donjeg sprata
# otvor za stepenice uz stranu 0, s ogradom
M0 = frame(0, .1, AP - .52); box(M0, (-.95, -.02, -.06), (.95, .02, .10), BEAM); 
for u in (-.92, .92): plank(M0 @ Matrix.Translation((u, .50, .46)) @ Matrix.Rotation(math.pi / 2, 4, "Y"), (.98, .085, .085), BEAM, .003, .008, 6)
for z in (.50, .90): plank(M0 @ Matrix.Translation((0, .50, z)), (1.95, .07, .06), BEAM, .004, .008, 8)

# ---------- namještaj ----------
def chest(M, L=1.15, D_=.50, Hc=.50):
    for k in range(3): plank(M @ Matrix.Translation((0, D_ / 2, .09 + k * .135)), (L, .13, .03), OAK, .001, .004, 6) if False else plank(M @ Matrix.Translation((0, D_ / 2, .10 + k * .135)) @ Matrix.Rotation(math.pi / 2, 4, "X"), (L, .132, .030), OAK, .0015, .004, 6)
    for s in (-1, 1):
        for k in range(3): plank(M @ Matrix.Translation((s * L / 2, 0, .10 + k * .135)) @ Matrix.Rotation(math.pi / 2, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X"), (D_, .132, .030), OAK, .0015, .004, 4)
        for t in (-1, 1): box(M, (s * (L / 2 - .02) - .035, t * (D_ / 2 - .02) - .035, 0), (s * (L / 2 - .02) + .035, t * (D_ / 2 - .02) + .035, .46), OAK, .006)
    for k in range(4): plank(M @ Matrix.Translation((0, -D_ / 2 + .07 + k * .135 - .01, .478 + .012 * math.sin(k * 1.05))), (L + .07, .134, .034), OAK, .0015, .005, 6)
    for u in (-.36, 0, .36): box(M, (u * L - .022, D_ / 2 + .014, .035), (u * L + .022, D_ / 2 + .021, .455), IRON, .002); box(M, (u * L - .022, -D_ / 2 - .01, .494), (u * L + .022, D_ / 2 + .03, .502), IRON, .002)
    for u in (-.36, 0, .36):
        for z in (.08, .18, .28, .38): lathe(M @ Matrix.Translation((u * L, D_ / 2 + .021, z)) @ Matrix.Rotation(-math.pi / 2, 4, "X"), [(.010, 0), (.008, .005), (.001, .007)], IRON, 10)
    box(M, (-.06, D_ / 2 + .018, .30), (.06, D_ / 2 + .034, .43), IRON, .004)
CANDLES = []
def candle(p, h=.16, rad=.014, dish=True):
    M = Matrix.Translation(p)
    if dish: lathe(M, [(.001, 0), (.055, 0), (.060, .008), (.055, .010), (.016, .007), (.012, .020), (.016, .045), (.021, .050), (.021, .062), (.001, .062)], BRASS, 40); p = p + Vector((0, 0, .055)); M = Matrix.Translation(p)
    lathe(M, [(.001, 0), (rad * 1.08, 0), (rad, h * .5), (rad * .98, h - .004), (rad * .8, h), (rad * .5, h - .003), (.001, h - .004)], WAX, 24, .10); w_ = p + Vector((0, 0, h - .004)); lathe(Matrix.Translation(w_), [(.0010, 0), (.0010, .010), (.0003, .013)], IRON, 6); f = w_ + Vector((0, 0, .010)); CANDLES.append(f)
    if "bezplamena" not in A: fl = lathe(Matrix.Translation(f), [(.0004, -.004), (.0036, .002), (.0050, .010), (.0040, .020), (.0020, .030), (.0003, .038)], light("plamen", (1., .52, .16), 60.), 14); fl.visible_shadow = False
    l = bpy.data.objects.new("svijeca", bpy.data.lights.new("svijeca", "POINT")); l.location = f + Vector((0, 0, .016)); l.data.energy = float(A.get("svijece", 2.0)); l.data.color = (1, .50, .19); l.data.shadow_soft_size = .010; sc.collection.objects.link(l)
F2 = frame(2, 0, AP - .06); chest(frame(2, 0, AP - .36)); 
for u, h in ((-.42, .17), (.43, .135)): candle(F2 @ Vector((u, .30, .505)), h)
# portret: daska 52 × 35 cm u jednostavnom okviru, 1,55 m iznad poda
PM = frame(2, 0, AP - .045, 1.52) @ Matrix.Rotation(math.radians(-3), 4, "X"); pw, ph_ = .35, .52
port = ob("portret", [PM @ Vector(p) for p in ((pw / 2, .012, -ph_ / 2), (-pw / 2, .012, -ph_ / 2), (-pw / 2, .012, ph_ / 2), (pw / 2, .012, ph_ / 2))], [(0, 1, 2, 3)], WAX, uv=[(1, 0), (0, 0), (0, 1), (1, 1)])
if "portret" in A:
    m = Mat("tempera"); x = m.n("TexImage"); x.image = bpy.data.images.load(A["portret"]); m.set(x.inputs[0], m.o.outputs[2]); m.done(x.outputs[0], .34, m.bump(x.outputs[1], .0012), 0.); port.data.materials[0] = m.m
FR = wood("okvir", "old_planks_02", 1., (.34, .22, .14), .45); ROW["okvir"] = (7, .020)
for s in (-1, 1): plank(PM @ Matrix.Translation((s * (pw / 2 + .022), .012, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Y"), (ph_ + .10, .040, .050), FR, .0006, .008, 4); plank(PM @ Matrix.Translation((0, .012, s * (ph_ / 2 + .022))), (pw + .10, .050, .040), FR, .0006, .008, 4)
# tronožni sto, sjedala, posuđe i pismo
TB = Matrix.Translation(side(4, .15, 1.75)); top = lathe(TB @ Matrix.Translation((0, 0, .60)), [(.001, 0), (.36, 0), (.372, .012), (.372, .034), (.36, .042), (.001, .042)], OAK, 48, .01); 
def flatuv(o, k=1.):
    l = o.data.uv_layers.new(name="UVMap"); l.data.foreach_set("uv", np.array([(o.data.vertices[i].co.x * k + o.data.vertices[i].co.z * .3, o.data.vertices[i].co.y * k) for p in o.data.polygons for i in p.vertices], "f4").ravel())
flatuv(top)
def legs(M, n, rad, h, th=.022):
    for k in range(n): a = 2 * math.pi * k / n + .4; p, q_ = Vector((math.cos(a) * rad * .72, math.sin(a) * rad * .72, h)), Vector((math.cos(a) * rad * 1.05, math.sin(a) * rad * 1.05, 0)); d_ = p - q_; o = lathe(M @ Matrix.Translation(q_) @ d_.to_track_quat("Z", "X").to_matrix().to_4x4(), [(th * .8, 0), (th, d_.length * .5), (th * .9, d_.length)], OAK, 12, .06); flatuv(o)
legs(TB, 3, .30, .61, .026)
for u, dd in ((.95, 1.55), (-.55, 1.15)): M = Matrix.Translation(side(4, u, dd)) @ Matrix.Rotation(r.random() * 6, 4, "Z"); o = lathe(M @ Matrix.Translation((0, 0, .40)), [(.001, 0), (.165, 0), (.172, .010), (.170, .030), (.15, .036), (.001, .030)], OAK, 32, .02); flatuv(o); legs(M, 3, .15, .405, .018)
tp = lambda x, y: TB @ Vector((x, y, .643)); candle(tp(-.16, .14), .12); lathe(Matrix.Translation(tp(.20, .05)), [(.001, 0), (.048, 0), (.066, .05), (.068, .09), (.046, .135), (.036, .165), (.044, .185), (.040, .185), (.032, .165), (.042, .13), (.001, .12)], CLAY, 40, .01); lathe(Matrix.Translation(tp(.05, -.17)), [(.001, 0), (.030, 0), (.026, .008), (.034, .05), (.037, .085), (.034, .085), (.030, .05), (.001, .012)], plain("kositar", (.36, .35, .33), .38, 1., .0005), 36)
pg = plain("pergament", (.78, .67, .47), .75, 0, .0006, .01); n_ = 14; V = [tp(-.10 + .26 * (i / n_ - .5), -.03 + .19 * (j / n_ - .5)) + Vector((0, 0, .002 + .020 * max(0, abs(2 * i / n_ - 1) - .72) * 3 + .003 * noise.noise(Vector((i * .5, j * .5, 0))))) for j in range(n_ + 1) for i in range(n_ + 1)]; ob("pismo", V, [(j * (n_ + 1) + i, j * (n_ + 1) + i + 1, (j + 1) * (n_ + 1) + i + 1, (j + 1) * (n_ + 1) + i) for j in range(n_) for i in range(n_)], pg, True)
lathe(Matrix.Translation(tp(-.03, -.13)), [(.001, .002), (.022, .002), (.021, .008), (.014, .009), (.001, .007)], plain("pecat", (.36, .030, .022), .42, 0, .0015, .006), 24, .12)
# prostirka od vune
n_ = 60; W_ = 1.75; D2 = 1.05; RM = Matrix.Rotation(ang(2) + .10, 4, "Z") @ Matrix.Translation((.95, .05, 0)); V, U = [], []
for j in range(n_ + 1):
    for i in range(n_ + 1): x, y_ = (i / n_ - .5) * D2, (j / n_ - .5) * W_; V.append(RM @ Vector((x + .010 * noise.noise(Vector((y_ * 3, 1, 0))), y_, .008 + .010 * abs(noise.noise(Vector((x * 2.3, y_ * 2.3, 4))))))); U.append((x, y_))
rug = Mat("prostirka"); sx = rug.n("SeparateXYZ"); rug.set(sx.inputs[0], rug.o.outputs[2]); wv = rug.math("FRACT", rug.math("MULTIPLY", sx.outputs[1], 5.2)); st_ = rug.step(rug.math("ABSOLUTE", rug.math("SUBTRACT", wv, .5)), .23, .25); st2 = rug.step(rug.math("ABSOLUTE", rug.math("SUBTRACT", rug.math("FRACT", rug.math("MULTIPLY", sx.outputs[1], 1.3)), .5)), .40, .41); vv = rug.map(rug.o.outputs[2], 2.2); base = rug.tex("poly_wool_herringbone", "Diffuse.jpg", vv, box=False); hh = rug.tex("poly_wool_herringbone", "Displacement.jpg", vv, box=False, data=True)
col = rug.mix(st_, (.36, .10, .065), (.62, .53, .38)); col = rug.mix(st2, col, (.10, .085, .075)); col = rug.mix(.35, col, rug.mix(1., col, base, "MULTIPLY")); rug.done(col, .95, rug.bump(hh, .006), 0., Sheen_Weight=.35); ob("prostirka", V, [(j * (n_ + 1) + i, j * (n_ + 1) + i + 1, (j + 1) * (n_ + 1) + i + 1, (j + 1) * (n_ + 1) + i) for j in range(n_) for i in range(n_)], rug.m, True, U).modifiers.new("d", "SOLIDIFY").thickness = .008
# sanduk i vreće uz stranu 7
chest(frame(7, -.1, AP - .34), .9, .44)

# ---------- svjetlo ----------
l = bpy.data.objects.new("ognjiste", bpy.data.lights.new("ognjiste", "POINT")); l.location = F3 @ Vector((0, -.10, .30)); l.data.energy = float(A.get("vatra", 9)); l.data.color = (1, .40, .11); l.data.shadow_soft_size = .10; sc.collection.objects.link(l)
az, el = [math.radians(float(x)) for x in A.get("sunce", "212,46").split(",")]; sd = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el))); sun = bpy.data.objects.new("sunce", bpy.data.lights.new("sunce", "SUN")); sc.collection.objects.link(sun); sun.rotation_euler = sd.to_track_quat("Z", "Y").to_euler(); sun.data.energy = float(A.get("jacina", 4.2 * 20)); sun.data.angle = math.radians(.55); sun.data.color = (1, .90, .76)
w = bpy.data.worlds.new("nebo"); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes["Background"]; bg.inputs[1].default_value = float(A.get("nebo", 20)); bg.inputs[0].default_value = (.62, .76, 1, 1)
if "dolina" in A:  # slika doline s tog prozora; u = .5 je smjer +Y
    ev = nt.nodes.new("ShaderNodeTexEnvironment"); ev.image = bpy.data.images.load(A["dolina"]); nt.links.new(ev.outputs[0], bg.inputs[0])
p = bpy.data.objects.new("portal", bpy.data.lights.new("portal", "AREA")); p.data.shape = "RECTANGLE"; p.data.size, p.data.size_y = .86, 1.26; p.location = side(5, 0, E + .02, 2.0); p.rotation_euler = (Vector((0, 0, 2.0)) - p.location).to_track_quat("-Z", "Z").to_euler(); p.data.cycles.is_portal = True; sc.collection.objects.link(p)

# svako svjetlo zasebno, da na stranici vatra i svijeće stvarno trepere po zidovima
which = A.get("svjetlo", "sve")
if which != "sve":
    if which != "dan": bg.inputs[1].default_value = 0; [nt.links.remove(l_) for l_ in list(nt.links) if l_.to_node == bg]; bpy.data.objects.remove(sun); bpy.data.objects.remove(p)
    for name, grp in (("ognjiste", "vatra"), ("svijeca", "svijece")):
        if grp != which: [bpy.data.objects.remove(o) for o in list(sc.objects) if o.type == "LIGHT" and o.name.startswith(name)]
    for name, grp in (("zar", "vatra"), ("plamen", "svijece")):
        if grp != which: [setattr(n_.inputs[1], "default_value", .0) for m_ in bpy.data.materials if m_.name.startswith(name) for n_ in m_.node_tree.nodes if n_.type == "EMISSION"]
# ---------- kralj ----------
room = [o for o in sc.objects if o.type == "MESH"]
if "kralj" in A:
    with bpy.data.libraries.load(A["kralj"]) as (a, b): b.objects = a.objects
    x, y, g = [float(q_) for q_ in A["mjesto"].split(",")]; M = Matrix.Translation((x, y, .0)) @ Matrix.Rotation(math.radians(g), 4, "Z")
    for o in b.objects:
        if o.type == "MESH": sc.collection.objects.link(o); o.matrix_world = M @ o.matrix_world
    if "samo" in A:
        for o in room: o.is_holdout = "zakloni" in A; o.visible_camera = "zakloni" in A
EYE = Vector([float(x) for x in A.get("oko", "%.3f,%.3f,1.62" % tuple(side(7, .35, 1.75))[:2]).split(",")]); say("oko", tuple(round(x, 3) for x in EYE), "portret", tuple(round(x, 3) for x in PM.translation), "svijece", [tuple(round(x, 3) for x in c) for c in CANDLES], "vatra", tuple(round(x, 3) for x in F3 @ Vector((0, -.2, .1))))
cam = bpy.data.objects.new("kamera", bpy.data.cameras.new("kamera")); sc.collection.objects.link(cam); sc.camera = cam; cam.location = EYE; cam.data.clip_start = .03; cam.data.clip_end = 1000; g, zz, fov = [float(x) for x in A.get("gledaj", "%.2f,1.5,60" % math.degrees(math.atan2(*(PM.translation - EYE).xy))).split(",")]
rw, rh = int(A.get("w", 960)), int(A.get("h", 600)); sc.render.resolution_x, sc.render.resolution_y = rw, rh; g = math.radians(g); dr = Vector((math.sin(g), math.cos(g), (zz - EYE.z) / 3)); cam.rotation_euler = dr.to_track_quat("-Z", "Y").to_euler(); cam.data.sensor_fit = "VERTICAL"; cam.data.angle_y = math.radians(fov)
if "pano" in A: cam.data.type = "PANO"; cam.data.panorama_type = "EQUIRECTANGULAR"; cam.rotation_euler = (math.pi / 2, 0, -g)
sc.render.engine = "CYCLES"; cy = sc.cycles; cy.samples = int(A.get("spp", 48)); cy.use_adaptive_sampling = True; cy.adaptive_threshold = .02; cy.use_denoising = True; cy.denoiser = "OPENIMAGEDENOISE"; cy.denoising_input_passes = "RGB_ALBEDO_NORMAL"; cy.denoising_prefilter = "ACCURATE"; cy.max_bounces = 8; cy.diffuse_bounces = 6; cy.glossy_bounces = 3; cy.sample_clamp_indirect = 6; cy.caustics_reflective = cy.caustics_refractive = False; cy.use_light_tree = True
if "kadar" in A: x0, y0, x1, y1 = map(float, A["kadar"].split(",")); sc.render.use_border = sc.render.use_crop_to_border = True; sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = x0, x1, 1 - y1, 1 - y0
sc.render.threads_mode = "FIXED"; sc.render.threads = int(A.get("niti", 6)); sc.render.film_transparent = "prozirno" in A or "samo" in A; vl = sc.view_layers[0]; vl.use_pass_z = True; vl.use_pass_object_index = True
if "boja" in A:  # samo boja materijala u punoj oštrini; svjetlo se računa u manjoj slici, pa se spoje
    cy.max_bounces = cy.diffuse_bounces = cy.glossy_bounces = 0; cy.use_denoising = False; vl.use_pass_diffuse_color = True; vl.use_pass_normal = True; [setattr(o.data, "energy", 0.) for o in sc.objects if o.type == "LIGHT"]
f = sc.render.image_settings
if A["izlaz"].endswith(".exr"): f.media_type = "MULTI_LAYER_IMAGE"; f.file_format = "OPEN_EXR_MULTILAYER"; f.color_depth = "16"; f.exr_codec = "ZIP"
else: sc.view_settings.view_transform = "AgX"; sc.view_settings.exposure = float(A.get("ev", 0))
sc.render.filepath = A["izlaz"]; say("crtam"); bpy.ops.render.render(write_still=True); say("GOTOVO")
