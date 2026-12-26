"""Kralj Stjepan Tomašević za sobu u kuli: tri stava i poprsje za portret.

  blender -b -P tools/blender/kralj.py -- <mpfb/sys> <slike> <izlaz.blend> <portret|slika|pred|prozor>

Siguran kraljev portret ne postoji. Lice je zamišljeno, a kosa, brada i crveni brokat idu po Dobričevićevoj slici
„Krist i donator“, u kojoj novija istraživanja vide njegovog oca Tomaša (docs/PODGRADJE-I-NAROD.md, dio 8)."""
import math
import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
MH, IMG, OUT, KIND = sys.argv[sys.argv.index("--") + 1:][:4]
import ljudi  # noqa: E402
import narod as N  # noqa: E402
from ljudi import boxuv, coords, mesh, modify, normals, paint, setco, srgb  # noqa: E402

ljudi.ASSETS = MH
GOLD = srgb(0xd9a441)


def ring(c, prof, n, mat, tint, squash=(1, 1), M=None):
    V = [Vector((math.cos(2 * math.pi * i / n) * k * squash[0], math.sin(2 * math.pi * i / n) * k * squash[1], h)) for k, h in prof for i in range(n)]
    V = [(M @ v) if M else v for v in V]
    m = len(prof)
    return mesh(c, V, [(j * n + i, j * n + (i + 1) % n, ((j + 1) % m) * n + (i + 1) % n, ((j + 1) % m) * n + i) for j in range(m) for i in range(n)], mat, tint)


def lily(M, size, thick=.0022):
    """Ljiljanov list od lima: srednji list i dva savijena."""
    out = []
    mid = [(0, 1.), (.10, .80), (.17, .60), (.12, .42), (.05, .30), (.05, 0)]
    side = [(.05, .30), (.13, .40), (.24, .56), (.36, .60), (.44, .50), (.42, .38), (.35, .36), (.33, .43), (.27, .42), (.20, .30), (.14, .20), (.05, .16)]
    for q in (mid + [(-x, y) for x, y in reversed(mid)], side, [(-x, y) for x, y in reversed(side)]):
        n = len(q)
        V = [M @ Vector((x * size, s * thick, y * size)) for s in (-1, 1) for x, y in q]
        F = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        o = mesh("ljiljan", V, F, "zlato", GOLD, smooth=False)
        out.append(o)
    return out


def royal(c):
    c.rig_m = Matrix.Identity(3)
    dark, hem = 0x2b1a22, c.ankle + .02
    coat, q = N.upper(c, "barsun", N.tone(dark), .013, True, .08, .030, c.seed, .005)
    sk, q2 = N.lower(c, "barsun", N.tone(dark), hem, .020, .07, c.seed, 15, .018)
    out = [sk]
    for o, r_ in ((sk, q2), (coat, q)):
        t = c.arm_t(r_)
        band = (r_[:, 2] < hem + .03) if o is sk else ((t > .92) & (np.abs(r_[:, 0]) > c.J["upperarm01.L"][0])) | (r_[:, 2] > c.neck + .012)
        paint(o, np.where(band[:, None], np.array(GOLD) / np.maximum(np.array(srgb(dark)), .004) * .8, 1.))
    cape = N.cloak(c, 0xffffff, .012, 2.35, "brokat", c.seed, None, 0xe9dfc8, .085)
    N.tuck(c, [coat, sk], cape[0])
    out += cape
    # kopča ogrtača: grb s kosom gredom i šest ljiljana, koji je u projektu već dogovoren za 1377. do 1463.
    v = coords(coat)
    i = np.flatnonzero((np.abs(q[:, 0]) < .02) & (q[:, 1] < 0) & (np.abs(q[:, 2] - c.neck + .06) < .02))
    p = Vector(v[i].mean(0)) + Vector((0, -.030, 0))
    shield = [(-.5, .5), (.5, .5), (.5, .0), (.36, -.32), (0, -.6), (-.36, -.32), (-.5, 0)]
    for k, dy, mat, tint in ((.052, 0, "zlato", GOLD), (.044, -.003, "emajl", srgb(0x1f3a7a))):
        V = [p + Vector((x * k, dy + s * .003, y * k)) for s in (-1, 1) for x, y in shield]
        n = len(shield)
        out.append(mesh("grb", V, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)], mat, tint, smooth=False))
    a, b = p + Vector((-.021, -.008, .021)), p + Vector((.017, -.008, -.017))
    d, e = (b - a).normalized(), Vector((.707, 0, .707)) * .0045
    out.append(mesh("greda", [a - e, b - e, b + e, a + e], [(0, 1, 2, 3)], "zlato", GOLD, smooth=False))
    for s in (1, -1):
        for t in (.2, .5, .8):
            at = a.lerp(b, t) + Vector((.707, 0, .707)) * .0125 * s
            out += lily(Matrix.Translation(at - Vector((0, .001, .0045))), .009, .0006)
    out.append(N_tube([p + Vector((x, .012 + abs(x) * .10, .004 + abs(x) * .25)) for x in np.linspace(-.13, .13, 15)], .0045, "zlato", GOLD))
    # pojas od pozlaćenih pločica
    n = 26
    sel = np.flatnonzero((np.abs(q[:, 2] - c.hip - .13) < .012) & (np.abs(q[:, 0]) < .24))
    m = v[sel].mean(0)
    th, rr = np.arctan2(v[sel, 1] - m[1], v[sel, 0] - m[0]), np.hypot(v[sel, 1] - m[1], v[sel, 0] - m[0])
    for j in range(n):
        g = 2 * math.pi * j / n - math.pi
        near = np.abs((th - g + math.pi) % (2 * math.pi) - math.pi) < .2
        R = (rr[near].max() if near.any() else rr.max()) + .012
        M = Matrix.Translation(Vector((m[0] + math.cos(g) * R, m[1] + math.sin(g) * R, m[2]))) @ Matrix.Rotation(g, 4, "Z")
        out.append(mesh("plocica", [M @ Vector((x, y * .014, z * .017)) for x in (0, .005) for y, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], "zlato", GOLD, smooth=False))
    # kruna: tanak obruč i osam ljiljana
    A = c.head_m @ c.head_r.inverted()
    sc = c.rest[list(c.group["scalp"])]
    M = A @ Matrix.Translation((0, float(sc[:, 1].mean()) - .006, c.H - .060)) @ Matrix.Rotation(math.radians(-5), 4, "X")
    out.append(ring("obruc", [(.1005, 0), (.1020, 0), (.1025, .004), (.1017, .008), (.1017, .018), (.1025, .022), (.1020, .026), (.1005, .026)], 72, "zlato", GOLD, (.93, 1.12), M))
    for j in range(8):
        g = 2 * math.pi * j / 8 - math.pi / 2
        P = Vector((math.cos(g) * .1013 * .93, math.sin(g) * .1013 * 1.12, .024))
        out += lily(M @ Matrix.Translation(P) @ Matrix.Rotation(g + math.pi / 2, 4, "Z"), .046 if j % 2 == 0 else .030)
    return coat, c.hip + .13, out


def N_tube(pts, rad, mat, tint, n=8):
    V, a = [], None
    pts = [Vector(p) for p in pts]
    rad = rad if isinstance(rad, (list, tuple)) else [rad] * len(pts)
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        a = (a - d * a.dot(d)).normalized() if a else d.orthogonal().normalized()
        b = d.cross(a)
        V += [p + (a * math.cos(2 * math.pi * k / n) + b * math.sin(2 * math.pi * k / n)) * rad[i] for k in range(n)]
    return mesh("cijev", V, [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(pts) - 1) for k in range(n)], mat, tint)


arm, stand, fist = N.arm, N.stand, N.fist
POSE = {
    "portret": ([("neck01", (.10, -.12, 1)), *arm("L", (.26, -.10, -1), (-.20, -.80, -.45)), *arm("R", (-.28, -.12, -1), (.10, -.72, .60)), *stand(.05, -.06)], [("head", (0, 0, 1), 24)], [fist("L", 30), fist("R")]),
    "slika": ([("neck01", (0, -.16, 1)), *arm("L", (.34, -.10, -1), (.10, -.55, -.85)), *arm("R", (-.36, -.10, -.9), (-.05, -.72, .50)), *stand(.07, -.10)], [], [fist("L", 25), fist("R")]),
    "pred": ([("spine03", (0, -.04, 1)), ("neck01", (.04, -.10, 1)), *arm("L", (.52, -.38, -.75), (.42, -.88, .10)), *arm("R", (-.36, -.10, -.9), (-.08, -.70, .52)), *stand(.12, -.14)], [("head", (0, 0, 1), 6)], [("L", (12, 16, 22, 28)), fist("R")]),
    "prozor": ([("spine03", (.02, -.07, 1)), ("neck01", (.05, -.22, 1)), *arm("L", (.32, .02, -1), (.02, -.50, -.9)), *arm("R", (-.36, -.05, -.9), (-.10, -.66, .45)), *stand(.12, -.10)], [("head", (0, 0, 1), -8)], [fist("L", 30), fist("R")]),
}[KIND]
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
look = dict(age=.44, koza="koza3", kosa=0x6e4326, duzina=.27, vlasi=11000, dlaka=.0011, val=.0075, brada=.013, dlake=6500, dlaka_brade=.0007, boja_brade=0x74482a, height=.56, muscle=.52, weight=.42, fino=3.)
obs, b = ljudi.man("kralj", look, POSE, dict(kroj=royal, pojas=0x2a1a10, cipele=0x5a1c18), 38)
h = b["finger3-1.R"].lerp(b["finger3-3.R"], .4)
d = Vector((-.06, -.10, 1)).normalized()
obs.append(N_tube([h - d * .16, h - d * .155, h, h + d * .30, h + d * .31, h + d * .325, h + d * .34], [.004, .009, .0075, .0065, .013, .013, .005], "zlato", GOLD, 12))
obs += lily(Matrix.Translation(h + d * .335) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(math.radians(180), 4, "Z"), .085, .004)
low = min(coords(o)[:, 2].min() for o in obs)
for o in obs:
    o.data.transform(Matrix.Translation((0, 0, -low)))
    if o.data.materials[0].name == "brokat":  # uzorak visok oko 60 cm, kao na slikama tog doba
        lay = o.data.uv_layers[0].data
        u = np.empty(len(lay) * 2, "f4")
        lay.foreach_get("uv", u)
        lay.foreach_set("uv", (u.reshape(-1, 2) * (3.3, 1.7)).ravel())
print("GLAVA", (b["head"] - Vector((0, 0, low))).to_tuple(3), "OBJ", len(obs), flush=True)


def dress(name):
    m = bpy.data.materials[name]
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    vc = nt.nodes.new("ShaderNodeVertexColor")
    vc.layer_name = "Col"
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
    mx.inputs[0].default_value = 1
    mx.inputs[7].default_value = (1, 1, 1, 1)
    nt.links.new(vc.outputs[0], mx.inputs[6])
    nt.links.new(mx.outputs[2], p.inputs["Base Color"])
    rough, metal = {"zlato": (.24, 1.), "emajl": (.12, 0.), "oko": (.10, 0.), "kosa": (.48, 0.), "kozac": (.6, 0.), "brokat": (.55, 0.)}.get(name, (.5, 0.) if name.startswith("koza") else (.85, 0.))
    p.inputs["Roughness"].default_value, p.inputs["Metallic"].default_value = rough, metal
    img, nor = Path(IMG) / f"{name}.png", Path(IMG) / f"{name}_n.png"
    if img.exists():
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(str(img), check_existing=True)
        nt.links.new(t.outputs[0], mx.inputs[7])
        if name.startswith("obrva"):
            nt.links.new(t.outputs[1], p.inputs["Alpha"])
    if nor.exists():
        t, k = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeNormalMap")
        t.image = bpy.data.images.load(str(nor), check_existing=True)
        t.image.colorspace_settings.name = "Non-Color"
        nt.links.new(t.outputs[0], k.inputs[1])
        nt.links.new(k.outputs[0], p.inputs["Normal"])
    if name.startswith("koza") and name != "kozac":
        p.inputs["Subsurface Weight"].default_value = .35
        p.inputs["Subsurface Radius"].default_value = (.012, .005, .003)
        p.inputs["Subsurface Scale"].default_value = 1
    if name in ("barsun", "brokat", "vuna"):
        p.inputs["Sheen Weight"].default_value = .4


for name in {o.data.materials[0].name for o in obs}:
    dress(name)
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
print("GOTOVO")
