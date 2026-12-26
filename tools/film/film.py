"""Prizor 1530. za filmski (Cycles) prikaz: isti podaci kao na stranici, pravo raslinje i svjetlo.
  blender -b -P film.py -- izlaz=putanja pogled=logor w=1600 h=800 spp=64 [pano=1] [niti=6]
Izlaz: .exr (linearna boja, dubina, maske). Boja, izmaglica i zrno idu poslije, u razvij.py."""
import bpy, sys, math, json, random, time, os
import numpy as np
from pathlib import Path
from mathutils import Matrix, Vector
A = dict(a.split("=", 1) for a in sys.argv[sys.argv.index("--") + 1:]); sys.argv = sys.argv[:1] + ["--", "x"]
ROOT = Path(__file__).resolve().parents[2]; S = Path(A.get("s") or os.environ["FILM_RAD"])  # radni folder: materijali, modeli i snimci (README.md)
bpy.ops.wm.read_factory_settings(use_empty=True)
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools/blender")]
import build_1530_model as B
t0 = time.time(); say = lambda *a: print("##", round(time.time() - t0, 1), *a, flush=True)
D = ROOT / "public/data"; far = json.loads((D / "daljina1530.json").read_text("utf8")); SANA = np.array(far["sana"], "f8")
V = far["dolina"]; VAL = np.fromfile(D / "dolina1530.bin", "<i2").reshape(V["size"], -1) * V["scale"]
R = far["planine"]; RAN = np.fromfile(D / "planine1530.bin", "<i2").reshape(R["size"], -1) * R["scale"]
def img(p): i = bpy.data.images.load(str(p), check_existing=True); a = np.empty(i.size[0] * i.size[1] * 4, "f4"); i.colorspace_settings.name = "Non-Color"; i.pixels.foreach_get(a); return a.reshape(i.size[1], i.size[0], 4)[::-1]
COV, MASK = img(D / "pokrov1530.png"), img(D / "mask1530.png")
P = B.P; PE, PN = P["west"] + (P["size"] - 1) * P["step"], P["north"] - (P["size"] - 1) * P["step"]
rng = np.random.default_rng(1530)

# ---------- visine i raspored (isto kao svijet1530.js, vektorski) ----------
def bil(g, c, r):
    c = np.clip(c, 0, g.shape[1] - 1.001); r = np.clip(r, 0, g.shape[0] - 1.001); i, j = c.astype(int), r.astype(int); u, v = c - i, r - j
    if g.ndim == 3: u, v = u[..., None], v[..., None]
    return (g[j, i] * (1 - u) + g[j, i + 1] * u) * (1 - v) + (g[j + 1, i] * (1 - u) + g[j + 1, i + 1] * u) * v
def inpatch(e, n, d=0): return (e > P["west"] + d) & (e < PE - d) & (n < P["north"] - d) & (n > PN + d)
def ground(e, n):
    e, n = np.asarray(e, "f8"), np.asarray(n, "f8")
    z = np.where(np.maximum(abs(e), abs(n)) < 3000, bil(VAL, (e + 3000) / 10, (3000 - n) / 10), bil(RAN, (e + R["half"]) / R["step"], (R["half"] - n) / R["step"]))
    z = np.where(inpatch(e, n), bil(B.H, (e - P["west"]) / P["step"], (P["north"] - n) / P["step"]), z)
    for q, d in B.INSETS:
        c, r = (e - q["west"]) / q["step"], (q["north"] - n) / q["step"]; ok = (c >= 0) & (c < q["cols"] - 1) & (r >= 0) & (r < q["rows"] - 1)
        z = np.where(ok, bil(d[..., 1].astype("f8"), c, r) / 100, z)
    return z
def hsh(x, y): s = np.sin(x * 127.1 + y * 311.7) * 43758.5453; return s - np.floor(s)
def noise(x, y):
    i, j = np.floor(x), np.floor(y); f, g = x - i, y - j; u, v = f * f * (3 - 2 * f), g * g * (3 - 2 * g)
    return (hsh(i, j) * (1 - u) + hsh(i + 1, j) * u) * (1 - v) + (hsh(i, j + 1) * (1 - u) + hsh(i + 1, j + 1) * u) * v
def step(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def dline(e, n, line):
    out = np.full(np.shape(e), 1e9); line = np.array(line, "f8")[:, :2]
    for a, b in zip(line[:-1], line[1:]):
        d = b - a; t = np.clip(((e - a[0]) * d[0] + (n - a[1]) * d[1]) / max(d @ d, 1e-9), 0, 1); out = np.minimum(out, np.hypot(e - a[0] - d[0] * t, n - a[1] - d[1] * t))
    return out
def bank(e, n):  # udaljenost od ruba vode i nivo vode
    out, lev = np.full(np.shape(e), 99.), np.full(np.shape(e), -999.)
    for a, b in zip(SANA[:-1], SANA[1:]):
        d = b[:2] - a[:2]; near = np.hypot(e - a[0], n - a[1]) < 160
        if not near.any(): continue
        t = np.clip(((e[near] - a[0]) * d[0] + (n[near] - a[1]) * d[1]) / (d @ d), 0, 1); w = np.hypot(e[near] - a[0] - d[0] * t, n[near] - a[1] - d[1] * t) - (a[3] + (b[3] - a[3]) * t); o, l = out[near], lev[near]; m = w < o
        o[m] = w[m]; l[m] = (a[2] + (b[2] - a[2]) * t)[m]; out[near] = o; lev[near] = l
    return out, lev
FORT = [[-30, 5], [10, 1], [40, -28], [72, -50], [110, -60], [150, -72], [188, -78]]; OPEN = [[[60, 200], [98, 104], [160, 128], [180, 176]], [[416, 232], [318, 150], [204, 88], [136, 6]], [[-108, 122], [-30, 60]]]
PATHS = [[416, 232], [318, 150], [236, 146], [204, 88], [165, 48], [150, 10], [130, -34]]
cov = lambda e, n, k: bil(COV[..., k], (e + 3000) / 10, (3000 - n) / 10)
def mask(e, n): return bil(MASK, (e - P["west"]) / P["step"], (P["north"] - n) / P["step"]) * inpatch(e, n)[..., None]
def density(e, n, bk):
    rg, wild = np.hypot(e - 150, n - 60), cov(e, n, 0)
    d = step(noise(e / 130 + 7, n / 130 + 3) * .65 + noise(e / 42, n / 42) * .35, .3, .52) * step(dline(e, n, FORT), 75, 150) * step(bk, 12, 40) * step(dline(e, n, [[-104, 118], [-128, 136]]), 20, 60)
    for l in OPEN: d = d * step(dline(e, n, l), 38, 85)
    d = d * step(np.hypot(e - 470, n - 296), 45, 80)
    return np.where(rg > 900, wild, d + (wild - d) * step(rg, 650, 900))
WORN = [[474.9, 293.5, 3.2], [482, 301, 2.9], [477, 312, 2.7], [486, 288, 2.7], [471.8, 299, .9], [462.6, 296.8, 2.1], [464.2, 298, .8], [461, 295.4, .9], [453.6, 296.6, 3.2], [485, 294.5, 1.4], [470, 296, 2.2],
        [147.5, -62.6, 2.1], [143.2, -62, 2.3], [139, -61.6, 2.1], [135, -63.6, 2], [131, -62.8, 2.2], [127, -60, 2.4], [149.6, -66, 2.2], [143.6, -60.6, 1.6], [153, -66, 1.6], [120, -55, 3], [140.4, -66.4, 1.5]]  # logor, pa dvorište tvrđave
def worn(e, n): w = np.zeros(np.shape(e)); [np.maximum(w, 1 - step(np.hypot(e - a, n - b), r * .5, r * 1.5), out=w) for a, b, r in WORN]; return w
# staza od obale kroz logor, ugažena, i komad tla oko nje na 0,2 m s neravninama (mreža modela ima 3 m)
CAMPWAY = [[[473, 344], [468.6, 330], [465.4, 319], [464.4, 309], [462.8, 300]], [[464.4, 309], [458.5, 303], [452, 298]], [[474.4, 299.6], [470, 296.2], [466.4, 297.4], [462.8, 299.4]],
           B.L["lane"], [[152, 142.6], [152.4, 137], [150.4, 131], [146, 122], [141, 114.2]], [[147, 142.2], [145.2, 138.6]], [[96, 180], [91, 180.4], [87, 183.4], [84.4, 189.6]],
           [[17, -3.6], [9, -1], [3, 3.4], [-3, 1.6], [-9, -3]], [[3, 3.4], [.6, 7.6], [-2.4, 11]]]  # drugi red: sokak i utabane staze do kuća i crkve, treći: dvorište Tabora
NEAR, ROUGH = (432., 503., 266., 352.), 1.
def campway(e, n):
    d = np.minimum.reduce([dline(e, n, l) for l in CAMPWAY]) + (noise(e / 1.3 + 3, n / 1.3) - .5) * .9 + (noise(e / .37, n / .37 + 8) - .5) * .35
    return 1 - step(d, .55, 1.25)
SIGHT = {}
def seen(e, n):
    """Najviša trava (m) preko koje se s mjesta kamere još vide likovi, a iz Logora i Sana. Ostalo može biti visoko."""
    camp_ = A.get("pogled", "logor") == "logor"; x, y, top = EYE; out = np.full(np.shape(e), 9.); d, a, g = np.hypot(e - x, n - y), np.degrees(np.arctan2(e - x, n - y)) % 360, ground(e, n)
    if camp_ and not SIGHT:
        r = np.arange(8, 95, .5)
        for a in range(205, 292):
            p, q = x + r * math.sin(math.radians(a)), y + r * math.cos(math.radians(a)); b, l = bank(p, q); k = np.flatnonzero(b < 0)
            SIGHT[a] = (r[k[0]], l[k[0]]) if len(k) else (1e3, top)
    if camp_:
        far_, lev = np.array([SIGHT[q] for q in range(205, 292)]).T; k = np.clip(np.round(a).astype(int) - 205, 0, len(far_) - 1); ok = (a > 204) & (a < 292) & (d < far_[k]); out[ok] = (top + (lev[k] - top) * d / far_[k] - g)[ok]
    for p, q, r, foot in FIGURES:
        f = max(math.hypot(p - x, q - y), .5); aside = abs((a - math.degrees(math.atan2(p - x, q - y)) + 180) % 360 - 180); ok = (d < f + r) & (aside < math.degrees(math.atan2(r, f)))
        out[ok] = np.minimum(out, top + (foot + .06 - top) * d / f - g)[ok]
    return out
FIGURES = [(p, q, r, float(ground(p, q))) for p, q, r in ((462.6, 296.8, 2.4), (453.6, 296.6, 3.), (470, 296.2, 1.6), (471.8, 299, .8))] if A.get("pogled", "logor") == "logor" else []
def village(e, n):
    """Podgrađe i plato kod crkve: tu stoka pase i svijet hoda, pa je trava niska, s ponekom visokom krpom."""
    r = np.maximum(abs(e - 136) - 50, abs(n - 152) - 52); low = (1 - step(r, -4, 12)) * (1 - .55 * step(noise(e / 6 + 2, n / 6 + 31), .56, .7))
    return np.maximum(low, np.maximum(1.18 * (1 - step(np.hypot(e, n - 4), 17, 21)), 1.1 * yard(e, n)))  # dvorišta Tabora i tvrđave: posada ih svaki dan gazi
def relief(e, n):
    a, b, c, d = NEAR; edge = np.minimum(np.minimum(e - a, b - e), np.minimum(n - c, d - n)); f = step(edge, 0., 4.) * (1 - step(worn(e, n), .15, .7))
    return ROUGH * f * ((noise(e / 3.1, n / 3.1) - .5) * .22 + (noise(e / .9 + 4, n / .9) - .5) * .09 + (noise(e / .31, n / .31 + 2) - .5) * .030 - .025 * campway(e, n))
def slope(e, n, w=2.): return np.hypot(ground(e + w, n) - ground(e - w, n), ground(e, n + w) - ground(e, n - w)) / (2 * w)

VIEWS = {"logor": dict(eye=(475.2, 303.6, 2.9), to=(452, 279, 6.4), fov=56), "podgradje": dict(eye=(182, 208, -64), to=(116, 60, -30), fov=50, abs=1), "ulica": dict(eye=(166, 144, 1.75), to=(134, 128, 3.5), fov=62), "kuca": dict(eye=(158, 116, 1.75), to=(140, 110, 1.6), fov=50), "crkva": dict(eye=(81.5, 177., 1.66), to=(90.5, 190.5, 5.2), fov=62), "kapija": dict(eye=(97.4, -32., 1.66), to=(110.5, -47., 8.2), fov=62), "dvor": dict(eye=(145.4, -63.3, 1.66), to=(129.6, -60.4, 4.0), fov=60), "tabor": dict(eye=(1.6, 8.6, 1.65), to=(-5.5, 3.2, 1.75), fov=58), "taborulaz": dict(eye=(27, -5.5, 1.7), to=(14, -5, 4.2), fov=56), "cobanin": dict(eye=(106, 146, 1.7), to=(94, 154, 1.6), fov=50), "sredina": dict(eye=(154, 141.5, 1.66), to=(143.6, 95, 9.), fov=60), "prozor": dict(eye=(68.84, -52.56, 6.9), to=(58.84, -52.56, 6.9), fov=60, abs=1), "bunar": dict(eye=(139.5, 125.5, 1.65), to=(130, 131, 2.2), fov=58), "kovacnica": dict(eye=(150.5, 131.5, 1.65), to=(143, 133, 1.6), fov=48)}
v = VIEWS[A.get("pogled", "logor")]; EYE = np.array(v["eye"], "f8"); TO = np.array(v["to"], "f8")
if "oko" in A:  # proba kadra: oko=istok,sjever,visina i smjer=azimut,nagib,ugao
    q = [float(x) for x in A["oko"].split(",")]; az_, up_, fov_ = [float(x) for x in A["smjer"].split(",")]; EYE = np.array(q); v = dict(fov=fov_, abs=1); EYE[2] += float(ground(EYE[0], EYE[1])); az_, up_ = math.radians(az_), math.radians(up_); TO = EYE + 30 * np.array([math.sin(az_) * math.cos(up_), math.cos(az_) * math.cos(up_), math.sin(up_)])
if not v.get("abs"): EYE[2] += float(ground(EYE[0], EYE[1])); TO[2] += float(ground(TO[0], TO[1]))
say("oko", EYE.round(1))
if 75 < EYE[0] < 195 and 90 < EYE[1] < 210: NEAR, ROUGH = (EYE[0] - 34, EYE[0] + 34, EYE[1] - 34, EYE[1] + 34), .35  # u podgrađu fini komad tla ide oko kamere, s blažim neravninama zbog kuća

# ---------- materijali ----------
class Net:
    """Kratko pisanje čvorova: svaka metoda vraća izlaz."""
    def __init__(s, name): s.m = bpy.data.materials.get(name) or bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear(); s.out = s.n("OutputMaterial"); s.pos = s.n("NewGeometry").outputs["Position"]; s.nor = s.t.nodes[-1].outputs["Normal"]
    def n(s, k, **kw):
        x = s.t.nodes.new("ShaderNode" + k)
        for a, b in kw.items(): setattr(x, a, b)
        return x
    def set(s, sock, val):
        if hasattr(val, "is_output"): s.t.links.new(val, sock)
        elif isinstance(val, (int, float)) and sock.type in ("RGBA", "VECTOR"): sock.default_value = [val] * 3 + ([1] if sock.type == "RGBA" else [])
        else: sock.default_value = val if not (sock.type == "RGBA" and len(val) == 3) else (*val, 1)
    def math(s, op, a, b=0., c=None, clamp=False):
        x = s.n("Math", operation=op, use_clamp=clamp); s.set(x.inputs[0], a); s.set(x.inputs[1], b)
        if c is not None: s.set(x.inputs[2], c)
        return x.outputs[0]
    def mul(s, a, b): return s.math("MULTIPLY", a, b)
    def add(s, a, b): return s.math("ADD", a, b)
    def step(s, x, a, b): q = s.n("MapRange", interpolation_type="SMOOTHSTEP"); [s.set(q.inputs[i], z) for i, z in enumerate((x, a, b, 0., 1.))]; return q.outputs[0]
    def mix(s, f, a, b, mode="MIX"): x = s.n("Mix", data_type="RGBA", blend_type=mode); s.set(x.inputs[0], f); s.set(x.inputs[6], a); s.set(x.inputs[7], b); return x.outputs[2]
    def scale(s, vec, k, rot=0., add=(0, 0, 0)): x = s.n("Mapping"); s.set(x.inputs[0], vec); x.inputs["Scale"].default_value = (k,) * 3 if isinstance(k, (int, float)) else k; x.inputs["Rotation"].default_value = (0, 0, rot); x.inputs["Location"].default_value = add; return x.outputs[0]
    def tex(s, path, vec=None, box=False, data=False):
        x = s.n("TexImage", image=bpy.data.images.load(str(path), check_existing=True)); x.image.colorspace_settings.name = "Non-Color" if data else "sRGB"
        if box: x.projection = "BOX"; x.projection_blend = .3
        if vec is not None: s.set(x.inputs[0], vec)
        return x
    def noise(s, size, detail=3., vec=None, rough=.5): x = s.n("TexNoise"); s.set(x.inputs["Vector"], vec or s.pos); x.inputs["Scale"].default_value = 1 / size; x.inputs["Detail"].default_value = detail; x.inputs["Roughness"].default_value = rough; return x.outputs[0]
    def attr(s, name): return s.n("Attribute", attribute_name=name).outputs[2]
    def bump(s, h, dist, normal=None, k=1.): x = s.n("Bump"); s.set(x.inputs["Height"], h); x.inputs["Distance"].default_value = dist; x.inputs["Strength"].default_value = k; normal and s.set(x.inputs["Normal"], normal); return x.outputs[0]
    def bsdf(s, col, rough=.9, nor=None, **kw):
        x = s.n("BsdfPrincipled"); s.set(x.inputs["Base Color"], col); s.set(x.inputs["Roughness"], rough); nor and s.set(x.inputs["Normal"], nor)
        for a, b in kw.items(): s.set(x.inputs[a.replace("_", " ")], b)
        return x.outputs[0]
    def done(s, sh): s.t.links.new(sh, s.out.inputs[0]); return s.m
PH = S / "ph/tex"

def ground_material():
    s = Net("tlo"); p = s.pos
    wob = s.math("SUBTRACT", s.add(s.mul(s.noise(4, 4), .7), s.mul(s.noise(.9, 4), .5)), .6)
    nz = s.n("SeparateXYZ"); s.set(nz.inputs[0], s.nor); steep = s.math("SUBTRACT", 1., nz.outputs[2])
    def layer(name, size, tint=(1, 1, 1), rot=0., sat=1.):
        q = s.scale(p, 1 / size, rot); c = s.tex(PH / name / "Diffuse.jpg", q).outputs[0]; h = s.tex(PH / name / "Displacement.jpg", q, data=True).outputs[0]
        if sat != 1.: x = s.n("HueSaturation"); s.set(x.inputs["Color"], c); x.inputs["Saturation"].default_value = sat; c = x.outputs[0]
        return s.mix(1., c, tint, "MULTIPLY"), s.mul(h, size * .05)
    # svaki naredni sloj ulazi gdje je njegova težina plus njegova visina veća
    col, hgt = layer("leafy_grass", 2.3, (.50, .54, .30)); c2, h2 = layer("aerial_grass_rock", 11, (.66, .72, .46), .5); f = s.step(s.noise(17, 4), .38, .62)
    col, hgt = s.mix(f, col, c2), s.n("Mix").outputs[0] if False else s.math("ADD", s.mul(hgt, s.math("SUBTRACT", 1., f)), s.mul(h2, f))
    big = s.noise(55, 5); col = s.mix(s.step(big, .35, .68), s.mix(1., col, (.78, .92, .70), "MULTIPLY"), s.mix(1., col, (1.18, 1.06, .74), "MULTIPLY"))  # vlažnija i suha mjesta
    def over(col, hgt, w, name, size, tint, **k): c, h = layer(name, size, tint, **k); return s.mix(w, col, c), s.math("ADD", s.mul(hgt, s.math("SUBTRACT", 1., w)), s.mul(h, w))
    way, town, wood, bk = s.attr("put"), s.attr("naselje"), s.attr("suma"), s.attr("obala")
    col, hgt = over(col, hgt, s.step(s.add(wood, s.mul(wob, .5)), .35, .6), "forest_leaves_03", 3.2, (.55, .50, .42))
    col, hgt = over(col, hgt, s.mul(s.step(s.add(steep, s.mul(wob, .35)), .13, .24), s.step(s.noise(9, 4), .5, .62)), "aerial_rocks_02", 9, (.95, .92, .80))
    worn = s.step(s.add(s.math("MAXIMUM", way, s.math("MAXIMUM", s.mul(town, .75), s.attr("staza"))), s.mul(wob, .8)), .25, .85)
    col, hgt = over(col, hgt, worn, "grass_path_2", 3.1, (.56, .48, .385))
    shore = s.math("SUBTRACT", 1., s.step(s.add(bk, s.mul(wob, 5.)), .2, 2.4))
    col, hgt = over(col, hgt, shore, "ganges_river_pebbles", 1.7, (.40, .39, .35), sat=.8)
    col, hgt = over(col, hgt, s.mul(shore, s.step(s.noise(1.3), .47, .53)), "ganges_river_pebbles", 1.13, (.44, .42, .37), rot=2.1, sat=.7)
    col, hgt = over(col, hgt, s.mul(shore, s.step(s.noise(3.1), .50, .60)), "ganges_river_pebbles", 2.6, (.36, .355, .33), rot=.9, sat=.8)
    # stijena: dvije veličine iste snimljene litice, kišne pruge i trava na policama
    rq, rq2 = s.scale(p, 1 / 9.), s.scale(p, 1 / 31., .7, (.3, .1, .6)); rk = s.tex(PH / "marble_cliff_05/Diffuse.jpg", rq, True).outputs[0]; rl = s.tex(PH / "marble_cliff_06/Diffuse.jpg", rq2, True).outputs[0]
    hue = s.n("HueSaturation"); hue.inputs["Saturation"].default_value = .55; s.set(hue.inputs["Color"], rk); rock = s.mix(.55, hue.outputs[0], s.mix(1., hue.outputs[0], s.mix(1., rl, (2.3, 2.3, 2.3), "MULTIPLY"), "MULTIPLY"))
    streak = s.noise(1., 5, s.scale(p, (.55, .55, .05))); rock = s.mix(1., rock, s.mix(s.step(streak, .36, .66), (.50, .53, .56), (1.12, 1.08, 1.0)), "MULTIPLY")
    rock = s.mix(s.mul(s.step(s.noise(8, 4), .56, .74), .55), rock, s.mix(1., rock, (1.25, .98, .66), "MULTIPLY"))
    ledge = s.mul(s.step(s.add(nz.outputs[2], s.mul(wob, .55)), .52, .80), .85); rock = s.mix(ledge, rock, s.mix(s.noise(2.5, 3), (.050, .062, .022), (.13, .12, .05)))
    rh = s.math("ADD", s.mul(s.tex(PH / "marble_cliff_05/Displacement.jpg", rq, True, True).outputs[0], 1.1), s.mul(s.tex(PH / "marble_cliff_06/Displacement.jpg", rq2, True, True).outputs[0], 3.6)); rh = s.math("ADD", rh, s.mul(s.noise(3.4, 8, None, .62), 1.6))
    r = s.step(s.add(s.math("MAXIMUM", s.mul(s.attr("stijena"), .55), steep), s.mul(wob, .22)), s.attr("prag"), s.add(s.attr("prag"), .14))
    col = s.mix(r, col, rock); hgt = s.math("ADD", s.mul(hgt, s.math("SUBTRACT", 1., r)), s.mul(rh, r))
    deep = s.attr("dubina"); wet = s.step(deep, -.35, .05); col = s.mix(1., col, s.mix(wet, (1, 1, 1), (.42, .42, .40)), "MULTIPLY")
    col = s.mix(1., col, s.mix(s.step(deep, 0., 1.0), (1, 1, 1), (.04, .15, .105)), "MULTIPLY")  # voda upija crveno, pa dublje dno tone u zeleno
    return s.done(s.bsdf(col, s.mix(wet, (.95,) * 3, (.35,) * 3), s.bump(hgt, 1.), Specular_IOR_Level=.3))

def far_material():
    s = Net("daljina"); p = s.pos; w = s.attr("suma"); nz = s.n("SeparateXYZ"); s.set(nz.inputs[0], s.nor)
    v1 = s.n("TexVoronoi"); s.set(v1.inputs["Vector"], s.scale(p, (1 / 9., 1 / 9., 0))); crown = s.math("SUBTRACT", 1., v1.outputs[0]); tone = s.noise(330, 5)
    wood = s.mix(tone, (.020, .036, .012), (.060, .072, .022)); wood = s.mix(.5, wood, s.mix(1., wood, v1.outputs[1], "MULTIPLY")); grass = s.mix(s.noise(140, 5), (.070, .080, .028), (.17, .145, .060)); f = s.step(s.add(w, s.mul(s.math("SUBTRACT", s.noise(60, 4), .5), .8)), .35, .6)
    return s.done(s.bsdf(s.mix(f, grass, wood), 1., s.bump(s.mul(s.mul(crown, 9.), f), 1.), Specular_IOR_Level=.1))

def water_material():
    s = Net("voda"); q = s.scale(s.pos, 1.); fl = s.attr("tok")
    h = s.add(s.mul(s.noise(2.6, 4, None, .55), .10), s.mul(s.noise(.55, 4), .022)); h = s.add(h, s.mul(s.noise(9, 2), .10)); nor = s.bump(h, 1., None, .55)
    fr = s.n("Fresnel"); fr.inputs[0].default_value = 1.33; s.set(fr.inputs[1], nor); gl = s.n("BsdfGlossy"); gl.inputs["Roughness"].default_value = .03; s.set(gl.inputs["Normal"], nor); tr = s.n("BsdfRefraction"); tr.inputs["IOR"].default_value = 1.33; tr.inputs["Roughness"].default_value = 0.; s.set(tr.inputs["Normal"], nor); s.set(tr.inputs["Color"], (.80, .96, .90))
    m = s.n("MixShader"); s.set(m.inputs[0], fr.outputs[0]); s.t.links.new(tr.outputs[0], m.inputs[1]); s.t.links.new(gl.outputs[0], m.inputs[2])
    body = s.n("BsdfDiffuse"); s.set(body.inputs[0], (.018, .085, .062)); mb = s.n("MixShader"); mb.inputs[0].default_value = .22; s.t.links.new(m.outputs[0], mb.inputs[1]); s.t.links.new(body.outputs[0], mb.inputs[2]); m = mb  # voda i sama rasipa svjetlo, pa je Sana zelena, a ne smeđa kao dno
    lp = s.n("LightPath"); tp = s.n("BsdfTransparent"); m2 = s.n("MixShader"); s.set(m2.inputs[0], s.math("MAXIMUM", lp.outputs["Is Shadow Ray"], lp.outputs["Is Diffuse Ray"])); s.t.links.new(m.outputs[0], m2.inputs[1]); s.t.links.new(tp.outputs[0], m2.inputs[2]); return s.done(m2.outputs[0])

# ---------- tlo ----------
def give(ob, **vals):
    for k, x in vals.items(): a = ob.data.attributes.new(k, "FLOAT", "POINT"); a.data.foreach_set("value", np.asarray(x, "f4").ravel())
sys.path.insert(0, str(Path(__file__).resolve().parent)); from peci import yard
def dress(ob):
    k = len(ob.data.vertices); co = np.empty(k * 3, "f4"); ob.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3).astype("f8"); e, n = co[:, 0], co[:, 1]; m = mask(e, n); b, l = bank(e, n)
    give(ob, put=m[:, 0], stijena=m[:, 1] * (1 - .95 * yard(e, n)), naselje=m[:, 2], suma=density(e, n, b), obala=b, dubina=np.where(l > -900, l - co[:, 2], -9), staza=np.maximum(worn(e, n), campway(e, n)), prag=np.where(e > 430, .36, .24)); ob.data.materials.clear(); ob.data.materials.append(bpy.data.materials["tlo"])
ground_material(); far_material(); water_material()
fine, patch = B.ground_meshes(); [dress(o) for o in (*fine, patch)]
def grid(name, w, nn, size, st, z, keep=None):
    e, n = np.meshgrid(w + np.arange(size) * st, nn - np.arange(size) * st); return B.grid_mesh(name, np.stack([e, n, z(e, n)], -1).reshape(-1, 3), size, size, keep)
e, n = np.meshgrid(np.arange(601) * 10 - 3000, 3000 - np.arange(601) * 10); hole = inpatch(e, n, 10)
mid = grid("dolina", -3000, 3000, 601, 10, lambda e, n: VAL - np.where(inpatch(e, n, 10), 40, np.where(inpatch(e, n), 1.0, 0)), lambda c: ~inpatch(c[:, 0], c[:, 1], 14)); dress(mid)
if "karta" not in A and "peci" not in A:
    import bmesh
    a_, b_, c_, d_ = NEAR; k = int((b_ - a_) / .2) + 1, int((d_ - c_) / .2) + 1; e, n = np.meshgrid(a_ + np.arange(k[0]) * .2, d_ - np.arange(k[1]) * .2)
    near = B.grid_mesh("tlo_blizu", np.stack([e, n, ground(e, n) + relief(e, n)], -1).reshape(-1, 3), k[0], k[1]); dress(near)
    for o in (*fine, patch):  # ispod finog komada nema grubog
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(a_ + .5 < v.co.x < b_ - .5 and c_ + .5 < v.co.y < d_ - .5 for v in f.verts)], context="FACES"); bm.to_mesh(o.data); bm.free()
half = R["half"]; rim = 3000 // R["step"] * R["step"] - R["step"]
hills = grid("planine", -half, half, R["size"], R["step"], lambda e, n: RAN, lambda c: np.maximum(abs(c[:, 0]), abs(c[:, 1])) > rim); k = len(hills.data.vertices); co = np.empty(k * 3, "f4"); hills.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
give(hills, suma=step(noise(co[:, 0] / 1900 + 3, co[:, 1] / 1900) * .55 + noise(co[:, 0] / 520, co[:, 1] / 520) * .45, .34, .5)); hills.data.materials.clear(); hills.data.materials.append(bpy.data.materials["daljina"])
# voda: traka po toku, malo šira od korita, pa je obala siječe
c = SANA[:, :2]; tan = np.gradient(c, axis=0); tan /= np.hypot(*tan.T)[:, None]; side = np.stack([-tan[:, 1], tan[:, 0]], 1); W = 9
vs = np.concatenate([np.column_stack([c + side * (t * (SANA[:, 3] + 7))[:, None], SANA[:, 2]]) for t in np.linspace(-1, 1, W)[:, None]]) if False else np.stack([np.column_stack([c + side * ((SANA[:, 3] + 7) * t)[:, None], SANA[:, 2]]) for t in np.linspace(-1, 1, W)], 1).reshape(-1, 3)
river = B.grid_mesh("sana", vs, W, len(c)); river.data.materials.clear(); river.data.materials.append(bpy.data.materials["voda"]); say("tlo i voda")

# ---------- tvrđava, podgrađe, logor ----------
def append(path, skip=()):
    with bpy.data.libraries.load(str(path)) as (a, b): b.objects = [n for n in a.objects if not n.startswith(skip)]
    for o in b.objects:
        if o: bpy.context.scene.collection.objects.link(o)
    return [o for o in b.objects if o]
walls = append(S / A.get("model", "film/kljuc.blend"), ("likovi", "logor")); TEX = ROOT / "public/tex"
if "soba" in A:  # unutrašnjost kapije i kula (tools/unutra_1530.py): vrata su otvorena, a tlo u prolazu iskopano
    sys.path.insert(0, str(Path(__file__).resolve().parent)); import peci; peci.open_doors(json.loads((ROOT / "public/film/unutra/otvori.json").read_text("utf8"))["otvori"])
    rooms = append(S / A["soba"])
    for m in {o.data.materials[0] for o in rooms if o.type == "MESH"}: m.name = m.name.split(".")[0] + ".soba"  # isti materijal, ali bez mahovine i lišaja
    walls += [o for o in rooms if o.type == "MESH"]
TINT = dict(kamen=("kamen", 1, 1, 1), bedem=("bedem", 1, 1, 1), simla=("simla", .92, .88, .82), crijep=("crijep", .58, .46, .38), zemlja=("zemlja", .33, .23, .14), malter=("malter", .82, .78, .70), sindra=("sindra", .9, .85, .8), daske=("daske", .75, .72, .66), greda=("daske", .55, .44, .33), vrata=("daske", .32, .2, .11), tesan=("malter", .62, .58, .50), sjena=(None, .02, .016, .012), mrak=(None, .004, .003, .003), lonac=("zemlja", .52, .27, .16), gvozdje=(None, .04, .035, .03), pojas=(None, .10, .055, .03), vreca=(None, .40, .32, .21), vosak=(None, .74, .62, .42), mjed=(None, .50, .32, .11), crvena=(None, .27, .02, .015), zelena=(None, .06, .1, .03), plava=(None, .035, .07, .14))
def timber(name, file, tint, warm=0., spread=.3, rough=.88, room=False):
    """Drvo, šindra i slama sa snimka (tools/build_1530_wood.py): svaki komad svoj ton (Random Per Island), mjestimično smeđi, tragovi kiše i mahovina."""
    s = Net(name); q = s.scale(s.n("UVMap").outputs[0], 256.); one = s.n("NewGeometry").outputs["Random Per Island"]; far_ = s.math("FRACT", s.mul(one, 91.7)); wide = s.noise(1.3, 4)
    col = s.mix(1., s.tex(TEX / f"{file}.webp", q).outputs[0], tint, "MULTIPLY"); col = s.mix(1., col, s.mix(one, (1 - spread,) * 3, (1 + spread,) * 3), "MULTIPLY")
    if warm: col = s.mix(s.mul(s.step(far_, .62, .95), warm), col, s.mix(1., col, (1.3, .86, .55), "MULTIPLY"))
    col = s.mix(1., col, s.mix(s.step(wide, .34, .62), (.66, .66, .66), (1.06, 1.04, 1.0)), "MULTIPLY")
    nz = s.n("SeparateXYZ"); s.set(nz.inputs[0], s.nor); up = s.step(nz.outputs[2], .25, .6); moss = s.mul(s.mul(up, s.step(s.add(s.noise(.9, 5), s.mul(far_, .12)), .54, .68)), .5); col = s.mix(moss, col, s.mix(1., col, (.62, .78, .34), "MULTIPLY")) if not room else col
    k = s.n("NormalMap"); s.set(k.inputs[1], s.tex(TEX / f"{file}_n.webp", q, data=True).outputs[0]); k.inputs[0].default_value = 1.
    return s.done(s.bsdf(col, rough, k.outputs[0], Specular_IOR_Level=.22))
def special(name):
    full, name, room = name, name.split(".")[0], name.endswith(".soba")
    wood = dict(brvno=("brvno", (.95, 1., 1.08), .25), brvno2=("brvno", (.66, .7, .74), .7), simla=("simla", (.84, .79, .76), .18), slama=("slama", (1.2, 1.2, 1.2), 0, .2), greda=("brvno", (.84, .84, .88), .35), daske=("daske", (1., 1.18, 1.4), .35), vrata=("daske", (.8, .82, .86), .35), celo=("brvno", (1., .96, .92), 0))
    if name in wood: return timber(full, *wood[name], room=room)
    if name == "zlato": s = Net(name); return s.done(s.bsdf((.62, .40, .12), .30, Metallic=1.))
    if name == "glina": s = Net(name); return s.done(s.bsdf(s.mix(s.noise(.25, 5), (.17, .125, .078), (.33, .255, .17)), .97, s.bump(s.noise(.05, 4), .008)))
    if name == "zar": s = Net(full); x = s.n("Emission"); s.set(x.inputs[0], s.mix(s.step(s.noise(.07, 3), .4, .62), (.02, .008, .004), (1., .22, .03))); x.inputs[1].default_value = 9; return s.done(x.outputs[0])
    return None
for name in {o.data.materials[0].name for o in walls if o.type == "MESH"}:
    base, room = name.split(".")[0], name.endswith(".soba")
    if (base if room else name) in ("brvno", "brvno2", "simla", "slama", "celo", "glina", "zar", "greda", "daske", "vrata", "zlato"): special(name); continue
    if name == "litica": bpy.data.materials[name].name = "x"; [o.data.materials.clear() or o.data.materials.append(bpy.data.materials["tlo"]) or give(o, stijena=np.full(len(o.data.vertices), 2.), prag=np.full(len(o.data.vertices), .24), obala=np.full(len(o.data.vertices), 99.), dubina=np.full(len(o.data.vertices), -9.)) for o in walls if o.data.materials[0].name == "x"]; continue
    s = Net(name); t, *rgb = TINT.get(base if room else name, (None, .5, .45, .4))
    if t:
        uv = s.n("UVMap").outputs[0]; q = s.scale(uv, 256.); col = s.tex(TEX / f"{t}.webp", q).outputs[0]; nn = None; again = t in ("kamen", "bedem", "malter")
        if again: q2 = s.scale(uv, 256., add=(.37, .43, 0)); part = s.step(s.add(s.mul(s.noise(3.1, 3), .75), s.mul(s.noise(.42, 2), .25)), .478, .522); part.node.label = "drugo"; col = s.mix(part, col, s.tex(TEX / f"{t}.webp", q2).outputs[0])  # isti zid s drugog mjesta snimka, da se uzorak ne ponavlja
        if t in ("kamen", "bedem") and "peci" not in A:  # snimak kamena je smeđ; isto približavanje krečnjaku kao u peci_slike.py
            bw = s.n("RGBToBW"); s.set(bw.inputs[0], col); col = s.mix(.55, col, s.mix(1., bw.outputs[0], (1., .91, .754), "MULTIPLY")); col = s.mix(1., col, (1.1, 1.1, 1.1), "MULTIPLY")
        dirt = s.noise(2.3, 6, None, .62); col = s.mix(1., col, tuple(rgb), "MULTIPLY"); col = s.mix(1., col, s.mix(s.step(dirt, .33, .66), (.62, .60, .56), (1.08, 1.06, 1.02)), "MULTIPLY"); rain = s.noise(.8, 4, s.scale(s.pos, (1, 1, .09))); col = s.mix(1., col, s.mix(s.step(rain, .36, .62), (.72, .72, .70), (1.03, 1.02, 1)), "MULTIPLY")
        if t in ("kamen", "bedem", "malter", "crijep") and not room:  # mahovina na gornjim ivicama, lišaj i zelenilo u vlažnim prugama
            up = s.n("SeparateXYZ"); s.set(up.inputs[0], s.nor); moss = s.mul(s.step(s.add(up.outputs[2], s.mul(s.noise(.31, 5), .7)), .72, 1.05), s.step(s.noise(1.9, 4), .40, .56)); green = s.mul(s.mul(s.math("SUBTRACT", 1., s.step(rain, .30, .50)), s.step(s.noise(3.7, 5), .50, .64)), .45)
            col = s.mix(s.mul(moss, .85), col, s.mix(s.noise(.12, 3), (.040, .052, .016), (.110, .118, .040))); col = s.mix(green, col, s.mix(1., col, (.62, .74, .50), "MULTIPLY"))
            liche = s.mul(s.step(s.noise(.21, 4, None, .6), .60, .66), s.step(s.noise(2.7, 2), .50, .62)); col = s.mix(s.mul(liche, .55), col, (.52, .50, .40))
        if (TEX / f"{t}_n.webp").exists(): k = s.n("NormalMap"); nt_ = s.tex(TEX / f"{t}_n.webp", q, data=True).outputs[0]; s.set(k.inputs[1], s.mix(part, nt_, s.tex(TEX / f"{t}_n.webp", q2, data=True).outputs[0]) if again else nt_); k.inputs[0].default_value = 1.2; nn = k.outputs[0]
        s.done(s.bsdf(col, .92, s.bump(dirt, .012, nn), Specular_IOR_Level=.25))
    else: s.done(s.bsdf(s.mix(s.noise(.05, 4), tuple(x * .72 for x in rgb), tuple(x * 1.2 for x in rgb)) if room else tuple(rgb), .42 if base == "mjed" else .8, **({"Metallic": 1.} if base == "mjed" else {})))
camp = append(S / "lj/out/logor.blend") + [o for f_ in A.get("narod", "").split(",") if f_ for o in append(S / f_)]
if "narod" in A:  # gdje ko stoji i koliko je širok: trava ga ne smije zakloniti
    bpy.context.view_layer.update(); feet = []
    for o in camp:  # odjeća više ljudi je jedan predmet, pa se traži po tačkama: sve što je do 35 cm iznad tla
        if o.type != "MESH" or not o.data.vertices: continue
        c_ = np.empty(len(o.data.vertices) * 3, "f4"); o.data.vertices.foreach_get("co", c_); c_ = np.c_[c_.reshape(-1, 3), np.ones(len(c_) // 3)] @ np.array(o.matrix_world).T; c_ = c_[np.hypot(c_[:, 0] - EYE[0], c_[:, 1] - EYE[1]) < 34, :3]
        if len(c_): feet.append(c_[c_[:, 2] < ground(c_[:, 0], c_[:, 1]) + .35])
    feet = np.concatenate(feet) if feet else np.zeros((0, 3)); _, own = np.unique(np.round(feet[:, :2] / .9), axis=0, return_inverse=True); spots = {k: (*feet[own.ravel() == k, :2].mean(0), .55, float(feet[own.ravel() == k, 2].min())) for k in range(own.max() + 1 if len(own) else 0)}
    FIGURES += list(spots.values()); say("likova za travu", len(FIGURES))
for name in {o.data.materials[0].name for o in camp if o.type == "MESH"}:
    m = bpy.data.materials[name]; base = name.split(".")[0]; nt = m.node_tree
    b = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED"); link = b.inputs["Base Color"].links; src = link[0].from_socket if link else None
    vc = nt.nodes.new("ShaderNodeVertexColor"); vc.layer_name = "Col"; mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1; nt.links.new(vc.outputs[0], mx.inputs[6])
    if src: nt.links.new(src, mx.inputs[7])
    else: mx.inputs[7].default_value = (1, 1, 1, 1)
    nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    if any(x.type == "TEX_IMAGE" for x in nt.nodes) and (S / f"lj/tkanine/{ {'platno': 'lan'}.get(base, base)}_n.png").exists():
        uv = nt.nodes.new("ShaderNodeUVMap"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (64, 64, 64); nt.links.new(uv.outputs[0], mp.inputs[0]); [nt.links.new(mp.outputs[0], x.inputs[0]) for x in nt.nodes if x.type == "TEX_IMAGE"]
    if base.startswith("koza") and base != "kozac": b.inputs["Subsurface Weight"].default_value = .35; b.inputs["Subsurface Radius"].default_value = (.012, .005, .003); b.inputs["Subsurface Scale"].default_value = 1; b.inputs["Roughness"].default_value = .48
    if base in ("vuna", "barsun", "lan"): b.inputs["Sheen Weight"].default_value = .35; b.inputs["Sheen Roughness"].default_value = .5
    if base == "platno":  # svjetlo prolazi kroz šatorsko platno
        o = nt.nodes.new("ShaderNodeBsdfTranslucent"); nt.links.new(mx.outputs[2], o.inputs[0]); k = nt.nodes.new("ShaderNodeMixShader"); k.inputs[0].default_value = .35; nt.links.new(b.outputs[0], k.inputs[1]); nt.links.new(o.outputs[0], k.inputs[2]); nt.links.new(k.outputs[0], next(x for x in nt.nodes if x.type == "OUTPUT_MATERIAL").inputs[0])
say("grad i logor", len(walls), len(camp))

# ---------- raslinje ----------
STORE = bpy.data.collections.new("uzorci")
def models(name, pick, tint=(1, 1, 1), through=.45, flat=False):
    bpy.ops.object.select_all(action="DESELECT"); bpy.ops.import_scene.gltf(filepath=str(S / f"ph/model/{name}/{name}.gltf")); got = list(bpy.context.selected_objects); out = []
    for o in got:
        hit = o.type == "MESH" and any(x in o.name for x in pick)
        for c in list(o.users_collection): c.objects.unlink(o)
        if not hit: bpy.data.objects.remove(o); continue
        o.data.transform(o.matrix_world); o.parent = None; o.matrix_world = Matrix.Identity(4)
        k = len(o.data.vertices); co = np.empty(k * 3, "f4"); o.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3); low = co[co[:, 2] < co[:, 2].min() + .06 * np.ptp(co[:, 2])]; o.data.transform(Matrix.Translation((-low[:, 0].mean(), -low[:, 1].mean(), -max(co[:, 2].min(), -.02 if flat else -9)))); out.append(o)
    for o in out:
        for m in o.data.materials:
            if not m or m.get("gotov"): continue
            m["gotov"] = 1; nt = m.node_tree; b = next((x for x in nt.nodes if x.type == "BSDF_PRINCIPLED"), None)
            if not b: continue
            link = b.inputs["Base Color"].links; src = link[0].from_socket if link else None; leafy = bool(b.inputs["Alpha"].links)
            oi = nt.nodes.new("ShaderNodeObjectInfo"); hs = nt.nodes.new("ShaderNodeHueSaturation"); mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[3].default_value, mr.inputs[4].default_value = (.475, .515) if leafy else (.5, .5); nt.links.new(oi.outputs["Random"], mr.inputs[0]); nt.links.new(mr.outputs[0], hs.inputs["Hue"])
            mv = nt.nodes.new("ShaderNodeMapRange"); mv.inputs[3].default_value, mv.inputs[4].default_value = .72, 1.18; k = nt.nodes.new("ShaderNodeMath"); k.operation = "FRACT"; k2 = nt.nodes.new("ShaderNodeMath"); k2.operation = "MULTIPLY"; k2.inputs[1].default_value = 17.3; nt.links.new(oi.outputs["Random"], k2.inputs[0]); nt.links.new(k2.outputs[0], k.inputs[0]); nt.links.new(k.outputs[0], mv.inputs[0]); nt.links.new(mv.outputs[0], hs.inputs["Value"])
            mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1; mx.inputs[7].default_value = (*tint, 1)
            if src: nt.links.new(src, mx.inputs[6])
            nt.links.new(mx.outputs[2], hs.inputs["Color"]); nt.links.new(hs.outputs[0], b.inputs["Base Color"])
            if leafy:
                al = b.inputs["Alpha"].links[0].from_socket; b.inputs["Specular IOR Level"].default_value = .35; tl = nt.nodes.new("ShaderNodeBsdfTranslucent"); g = nt.nodes.new("ShaderNodeMix"); g.data_type = "RGBA"; g.blend_type = "MULTIPLY"; g.inputs[0].default_value = 1; g.inputs[7].default_value = (1.25, 1.35, .55, 1); nt.links.new(hs.outputs[0], g.inputs[6]); nt.links.new(g.outputs[2], tl.inputs[0]); mix = nt.nodes.new("ShaderNodeMixShader"); mix.inputs[0].default_value = through; nt.links.new(b.outputs[0], mix.inputs[1]); nt.links.new(tl.outputs[0], mix.inputs[2])
                b.inputs["Alpha"].links and nt.links.remove(b.inputs["Alpha"].links[0]); b.inputs["Alpha"].default_value = 1; tp = nt.nodes.new("ShaderNodeBsdfTransparent"); m3 = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(al, m3.inputs[0]); nt.links.new(tp.outputs[0], m3.inputs[1]); nt.links.new(mix.outputs[0], m3.inputs[2]); nt.links.new(m3.outputs[0], next(x for x in nt.nodes if x.type == "OUTPUT_MATERIAL").inputs[0])
    return out
def scatter(name, src, e, n, size, which=None, sink=.0, lean=.0, z=None, wide=None):
    """Po jedan primjerak uzorka na svakoj tački (Geometry Nodes, dijele istu mrežu)."""
    src = list(dict.fromkeys(src)); k = len(e); which = rng.integers(0, len(src), k) if which is None else which
    order = sorted(range(len(src)), key=lambda i: src[i].name); place = np.empty(len(src), int); place[order] = np.arange(len(src)); which = place[which]; col = bpy.data.collections.new(name); [col.objects.link(src[i]) for i in order]  # Collection Info reda uzorke po imenu
    me = bpy.data.meshes.new(name); z = ground(e, n) if z is None else z; me.from_pydata(np.column_stack([e, n, z - sink]).tolist(), [], []); ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    rot = np.column_stack([rng.normal(0, lean, k), rng.normal(0, lean, k), rng.uniform(0, 6.283, k)]); w = size * (1 if wide is None else wide)
    a = me.attributes.new("rot", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", rot.astype("f4").ravel()); a = me.attributes.new("vel", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", np.column_stack([w, w, size]).astype("f4").ravel()); a = me.attributes.new("koji", "INT", "POINT"); a.data.foreach_set("value", which.astype("i4"))
    g = bpy.data.node_groups.new(name, "GeometryNodeTree"); g.interface.new_socket("G", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("G", in_out="OUTPUT", socket_type="NodeSocketGeometry"); N = g.nodes.new; L = g.links.new
    i, o, p, c = N("NodeGroupInput"), N("NodeGroupOutput"), N("GeometryNodeInstanceOnPoints"), N("GeometryNodeCollectionInfo"); c.inputs[0].default_value = col; c.inputs["Separate Children"].default_value = True; c.inputs["Reset Children"].default_value = True; p.inputs["Pick Instance"].default_value = True
    def at(n_, t): x = N("GeometryNodeInputNamedAttribute"); x.data_type = t; x.inputs[0].default_value = n_; return x.outputs[0]
    L(i.outputs[0], p.inputs["Points"]); L(c.outputs[0], p.inputs["Instance"]); L(at("koji", "INT"), p.inputs["Instance Index"]); er = N("FunctionNodeEulerToRotation"); L(at("rot", "FLOAT_VECTOR"), er.inputs[0]); L(er.outputs[0], p.inputs["Rotation"]); L(at("vel", "FLOAT_VECTOR"), p.inputs["Scale"]); L(p.outputs[0], o.inputs[0])
    ob.modifiers.new("m", "NODES").node_group = g; say(name, k)
h_of = lambda o: max(o.dimensions.z, .01)
ROOMY = float(A.get("gusto", 1))
def ring(r0, r1, dens):
    k = int(math.pi * (r1 * r1 - r0 * r0) * dens * ROOMY); r = np.sqrt(rng.uniform(r0 * r0, r1 * r1, k)); a = rng.uniform(0, 6.2832, k); return EYE[0] + r * np.sin(a), EYE[1] + r * np.cos(a)
def grows(e, n):
    b, _ = bank(e, n); m = mask(e, n); w = 1 - step(m[:, 0], .2, .55) - .75 * m[:, 2] - step(slope(e, n), .75, 1.1); return np.clip(w * step(b, 1.2, 3.5) * (1 - .9 * step(density(e, n, b), .4, .7)) * (1 - .97 * step(worn(e, n), .1, .75)) * (1 - .98 * step(campway(e, n), .05, .5)), 0, 1)
TREES = ROOT / "public/data/stabla1530.json"
if "stabla" in A:
    """stabla=1 samo upisuje raspored stabala po livadama. Pogled prema gradu, staza, logor i podgrađe ostaju otvoreni."""
    r2 = np.random.default_rng(1530); k = 26000; e, n = r2.uniform(-900, 1100, k), r2.uniform(-900, 1100, k); b, _ = bank(e, n); d = density(e, n, b); m = mask(e, n)
    eyes = np.array([[475.2, 303.6, 32], [470, 299, 40], [416, 232, 24], [128, 142, 70], [154, 141.5, 30], [81.5, 177, 34]])  # snimljena mjesta, logor, brod, podgrađe
    clear = lambda e, n: np.all([np.hypot(e - x, n - y) > r for x, y, r in eyes], 0) & (dline(e, n, PATHS) > 12) & (dline(e, n, [[475.2, 303.6], [300, 231], [150, 150]]) > 9)
    free = clear(e, n) & (dline(e, n, FORT) > 60) & (m[:, 2] < .1) & (slope(e, n, 4) < 1.0) & (d < .35) & (b > 14)
    grove = step(noise(e / 70 + 21, n / 70 + 4), .40, .64) * step(noise(e / 21 + 5, n / 21 + 61), .40, .62); low = (1 - step(b, 45, 110)) * step(noise(e / 26 + 3, n / 26 + 8), .45, .66)
    face = (1 - step(np.hypot((e - 330) / 1.25, n - 190), 95, 165)) * (.13 + .95 * step(noise(e / 38 + 90, n / 38), .36, .56))  # padina prema logoru: gajevi sve do vode
    grove = np.maximum(grove, face); ok = free & (r2.random(k) < .035 + .60 * grove + .30 * low); e, n, grove = e[ok], n[ok], grove[ok]
    t = r2.uniform(0, len(SANA) - 1.01, 1500); i0 = t.astype(int); f_ = (t - i0)[:, None]; at_ = SANA[i0] * (1 - f_) + SANA[i0 + 1] * f_; di = SANA[i0 + 1, :2] - SANA[i0, :2]; di /= np.hypot(*di.T)[:, None]; sgn = np.where(r2.random(1500) > .5, 1., -1.)[:, None]
    eb, nb = (at_[:, :2] + np.column_stack([-di[:, 1], di[:, 0]]) * sgn * (at_[:, 3:4] + r2.uniform(2.5, 9, 1500)[:, None])).T; ok = clear(eb, nb) & (noise(eb / 45, nb / 45 + 7) > .38) & (bank(eb, nb)[0] > 1.5); eb, nb = eb[ok], nb[ok]
    e, n, wet, grove = np.r_[eb, e], np.r_[nb, n], np.r_[np.ones(len(eb), bool), np.zeros(len(e), bool)], np.r_[np.zeros(len(eb)), grove]; q = r2.random(len(e)); ok = np.ones(len(e), bool)
    kind = np.where(wet, np.where(q < .62, 6, np.where(q < .85, 0, 2)), np.where(q < .40, 2, np.where(q < .78, 0, 4))) + r2.integers(0, 2, len(e)); high = np.where(wet, r2.uniform(5.5, 10.5, len(e)), r2.uniform(6, 11, len(e)) + 3.5 * grove)
    for i in range(1, len(e)): ok[i] = not (ok[:i] & (np.hypot(e[:i] - e[i], n[:i] - n[i]) < 6.8)).any()
    TREES.write_text(json.dumps([[round(float(x), 2) for x in v] for v in zip(e[ok], n[ok], high[ok], kind[ok], r2.uniform(1., 1.25, ok.sum()))], separators=(",", ":")), "utf8"); say("stabla", ok.sum()); sys.exit(0)
# trava i stabla iz flora.py; uzorci se sami ne vide
FLORA = {}
for o in append(S / "film/flora.blend"): [c.objects.unlink(o) for c in list(o.users_collection)]; FLORA.setdefault(o.name.rsplit("_", 1)[0], []).append(o)
CAMP = np.array([470., 299.])
if "trava" not in A.get("bez", ""):
    # visoka trava je neravna: krpe do pojasa pored krpa do koljena, a oko šatora i uz stazu je ugažena
    tall_, low_, wide_ = FLORA["trava_visoka"] + FLORA["trava_klas"], FLORA["trava_niska"], FLORA["trava_daleko"]
    for nm, src, r0, r1, dens, h0, wide in (("trava1", tall_, .5, 13, 30, 1., 1.), ("trava1b", low_, .3, 16, 26, 1., 1.), ("trava2", tall_, 13, 46, 15, 1., 1.5), ("trava3", wide_, 46, 130, 3.2, 1., 1.25), ("trava4", wide_, 130, 460, .55, 1.15, 2.6)):
        e, n = ring(r0, r1, dens); w = grows(e, n); patchy = noise(e / 3.4 + 9, n / 3.4) * .55 + noise(e / 13, n / 13) * .45; trod = 1 - .62 * (1 - step(np.min([np.hypot(e - a, n - b) - r for a, b, r in WORN[:11]], 0), .5, 3.4)); d_ = np.minimum.reduce([dline(e, n, l) for l in CAMPWAY]); trod = trod * (.45 + .55 * step(d_, .8, 2.6)) * (1 - .66 * village(e, n))
        ok = rng.random(len(e)) < w * (.45 + .8 * patchy); e, n, patchy, trod = e[ok], n[ok], patchy[ok], trod[ok]
        size = h0 * (.45 + patchy * .95) * trod * rng.uniform(.75, 1.25, len(e)); size = np.minimum(size, np.maximum(seen(e, n), .09) / {"trava1b": .26, "trava3": .66, "trava4": .66}.get(nm, .92) * rng.uniform(.85, 1.05, len(e))); scatter(nm, src, e, n, size, sink=.015, lean=.10, wide=wide * (.6 + .4 / np.maximum(trod, .4)), z=ground(e, n) + relief(e, n))
    herbs = models("dandelion_01", ["_a", "_b", "_c"], (.8, .85, .6), .5, True) + models("weed_plant_02", ["_a", "_b", "_c"], (.75, .85, .55), .5, True); e, n = ring(.6, 24, 2.); ok = rng.random(len(e)) < grows(e, n) * step(noise(e / 1.7, n / 1.7 + 40), .45, .7) + .25 * step(campway(e, n), .02, .2) * (1 - step(campway(e, n), .3, .7)); scatter("bilje", herbs, e[ok], n[ok], rng.uniform(.8, 1.6, ok.sum()), sink=.01, lean=.1, z=(ground(e, n) + relief(e, n))[ok])
    tall = models("nettle_plant", ["tall"], (.8, .95, .6), .5) + models("fern_02", ["_a", "_b", "_c"], (.8, .85, .5), .5); e, n = ring(12, 160, 1.6); b, _ = bank(e, n); d = density(e, n, b); w = step(d, .15, .3) * .5 * step(noise(e / 6, n / 6), .4, .62) * step(np.hypot(e - 468, n - 297), 12, 18); ok = rng.random(len(e)) < w; scatter("obala", tall, e[ok], n[ok], rng.uniform(.8, 1.4, ok.sum()), sink=.02, lean=.12)
    e, n = ring(3, 150, 3.4); b, l_ = bank(e, n); w = step(b, -2.6, -.6) * step(ground(e, n) - l_, .08, .3) * (1 - step(b, 3.4, 6.5)) * step(noise(e / 7, n / 7 + 30), .42, .6) * (1 - campway(e, n)); ok = rng.random(len(e)) < w; scatter("sas", FLORA["trava_klas"], e[ok], n[ok], np.minimum(rng.uniform(1.1, 1.9, ok.sum()), np.maximum(seen(e[ok], n[ok]), .15) / .92), sink=.03, lean=.08, wide=1.5)  # šaš i trska uz vodu
    # oblutci i slama na stazi i ugaženom tlu, gusti oblutci uz vodu
    e, n = ring(.4, 60, 9.); b, _ = bank(e, n); m = mask(e, n); bare = np.maximum.reduce([campway(e, n), worn(e, n), step(m[:, 0], .35, .8)]); w = np.maximum(bare * .34, (step(b, -2.5, 0) * (1 - step(b, 1.5, 4.5))) * .9) + .012; ok = rng.random(len(e)) < w; k = int(ok.sum()); size = .025 + .23 * rng.random(k) ** 4; z = (ground(e, n) + relief(e, n))[ok]
    if A.get("pogled", "logor") != "logor":  # daleko od rijeke nema krupnih oblutaka: kamen je sitniji, dublje u zemlji i ne leži pod nogama
        size *= .52; z -= size * .16; clear = np.min([np.hypot(e[ok] - q[0], n[ok] - q[1]) for q in FIGURES] or [np.full(k, 9.)], axis=0) > .5; i_ = np.flatnonzero(ok)[clear]; ok = np.zeros(len(e), bool); ok[i_] = True; size, z = size[clear], z[clear]
    scatter("oblutci", FLORA["oblutak"], e[ok], n[ok], size, sink=.008, lean=.15, z=z)
    e, n = ring(.4, 34, 14.); m = mask(e, n); bare = np.maximum.reduce([campway(e, n), worn(e, n), step(m[:, 0], .35, .8) * 1.5]); ok = rng.random(len(e)) < bare * .5 * step(noise(e / 1.1, n / 1.1 + 70), .3, .6); scatter("slamke", FLORA["slamke"], e[ok], n[ok], rng.uniform(.6, 1.2, ok.sum()), sink=-.004, lean=.03, z=(ground(e, n) + relief(e, n))[ok])
if "suma" not in A.get("bez", ""):
    kinds = {k: [o for o in FLORA["stablo_" + k]] for k in ("lipa", "hrast", "bukva", "vrba")}; trees = kinds["lipa"] + kinds["hrast"] + kinds["bukva"] + kinds["vrba"] + models("fir_sapling_medium", ["a_LOD0", "b_LOD0"], (.50, .62, .50), .25); hs = np.array([h_of(o) for o in trees]); say("stabla", hs.round(1))
    gap = 7.4; e, n = [x.ravel() for x in np.meshgrid(np.arange(-1900, 2300, gap), np.arange(-2000, 2200, gap))]; a, b_, c_ = hsh(e, n), hsh(n + 5, e), hsh(e + 9, n + 3); e, n = e + (a - .5) * gap * 1.3, n + (b_ - .5) * gap * 1.3; ok = np.hypot(e - EYE[0], n - EYE[1]) < float(A.get("suma", 2000)); e, n, a, b_, c_ = e[ok], n[ok], a[ok], b_[ok], c_[ok]
    b, _ = bank(e, n); d = density(e, n, b); keep = (d > .35 + c_ * .4) & (slope(e, n, 4) < np.where(e > 440, 1.5, 1.05) + a * .3); edge = step(d, .4, .9)
    # zajednice: bukva i lipa u gustišu, hrast po rubu, tu i tamo jela
    beech = noise(e / 120 + 50, n / 120) * .7 + b_ * .3 > .56; con = (cov(e, n, 1) * .5 + noise(e / 75 + 9, n / 75) * .5 > .62) & (a > .55); which = np.where(con, np.where(b_ > .5, 8, 9), np.where(beech & (edge > .5), np.where(c_ > .5, 4, 5), np.where(a > .5, np.where(c_ > .5, 0, 1), np.where(c_ > .5, 2, 3)))); ht = np.where(con, 13 + a * 9, np.where(which >= 4, 14 + b_ * 8, 8.5 + b_ * 8)) * (.62 + .38 * edge)
    scatter("suma", trees, e[keep], n[keep], (ht / hs[which])[keep], which[keep], .3, .04, wide=rng.uniform(.95, 1.25, keep.sum()))
    # stabla po livadama, gajevi i vrbe uz vodu: isti popis čita i svijet1530.js, pa su u snimku i u modelu ista stabla
    e2, n2, h2, w2, wd = np.array(json.loads(TREES.read_text("utf8"))).T; ok = np.hypot(e2 - EYE[0], n2 - EYE[1]) > 9; w2 = w2.astype(int)
    scatter("samotna", trees, e2[ok], n2[ok], (h2 / hs[w2])[ok], w2[ok], .15, .04, wide=wd[ok])
    scrub = models("searsia_lucida", ["_a", "_b", "_c", "_d", "_e"], (.62, .72, .46), .4); hb = np.array([h_of(o) for o in scrub])
    k = 26000; e, n = rng.uniform(-330, 760, k), rng.uniform(-330, 620, k); b, _ = bank(e, n); d = density(e, n, b); s_ = slope(e, n); clump = step(noise(e / 26, n / 26) * .6 + noise(e / 8, n / 8) * .4, .5, .68)
    w = np.maximum(clump * .34, np.maximum(step(d, .1, .3) * (1 - step(d, .5, .75)) * .9, step(b, 2, 4) * (1 - step(b, 6, 14)) * .4 * step(noise(e / 14, n / 14), .35, .6))) * (dline(e, n, PATHS) > 7) * (dline(e, n, FORT) > 15) * (s_ < 1.5) * (b > 1.5) * step(np.hypot(e - 466, n - 296), 20, 30) * step(np.hypot(e - EYE[0], n - EYE[1]), 14, 24) * ~((e > 82) & (e < 196) & (n > 92) & (n < 206)); ok = rng.random(k) < w; w = rng.integers(0, len(scrub), ok.sum()); scatter("zbunje", scrub, e[ok], n[ok], (.5 + rng.random(ok.sum()) ** 2.6 * 2.9) / hb[w], w, .08, .08, wide=rng.uniform(1.0, 1.7, ok.sum()))
    stones = models("rock_moss_set_01", ["rock"], (.85, .85, .8), 0) + models("rock_moss_set_02", ["rock"], (.85, .85, .8), 0); e, n = rng.uniform(-330, 700, 9000), rng.uniform(-330, 560, 9000); b, _ = bank(e, n); s_ = slope(e, n, 3); w = np.maximum(step(s_, .5, .9) * .22 * step(noise(e / 19, n / 19), .45, .65), (abs(b) < 3) * .30) * (dline(e, n, PATHS) > 4) * (np.hypot(e - 466, n - 296) > 16); ok = rng.random(9000) < w; scatter("kamenje", stones, e[ok], n[ok], rng.uniform(.12, 1., ok.sum()) ** 1.8 * .9 + .1, sink=.15, lean=.3)

if (ROOT / "public/film/tvrdjava/bilje.json").exists():  # žbunje na stijeni oko tvrđave, isto kao na stranici
    if not bpy.data.collections.get("zbunje"): scrub = models("searsia_lucida", ["_a", "_b", "_c", "_d", "_e"], (.62, .72, .46), .4); hb = np.array([h_of(o) for o in scrub])
    q = np.array(json.loads((ROOT / "public/film/tvrdjava/bilje.json").read_text("utf8")))
    if "soba" in A:  # u iskopanom prolazu kapije ne raste ništa, isto kao dugNear() u svijet1530.js
        x_, z_, dx_, dz_, half_, back_, ahead_ = next(b for b in json.loads((ROOT / "public/film/unutra/otvori.json").read_text("utf8"))["otvori"] if b[9])[:7]; e_, n_ = q[:, 0] - x_, -q[:, 1] - z_; q = q[~((abs(n_ * dx_ - e_ * dz_) < half_ + .7) & (e_ * dx_ + n_ * dz_ > -1) & (e_ * dx_ + n_ * dz_ < ahead_ + 1.2))]
    w = (q[:, 6] * 97).astype(int) % len(scrub); scatter("zbunje2", scrub, q[:, 0], q[:, 1], q[:, 3] / hb[w], w, .08, .08, z=q[:, 2], wide=q[:, 7])

# ---------- svjetlo, kamera ----------
az, el = [math.radians(float(x)) for x in A.get("sunce", "128,39").split(",")]; sd = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
sun = bpy.data.objects.new("sunce", bpy.data.lights.new("sunce", "SUN")); sc = bpy.context.scene; sc.collection.objects.link(sun); sun.rotation_euler = sd.to_track_quat("Z", "Y").to_euler(); sun.data.energy = float(A.get("jacina", 4.2)); sun.data.angle = math.radians(.55); sun.data.color = tuple(float(x) for x in A.get("boja", "1,.90,.76").split(","))
hdr = bpy.data.images.load(str(S / f"ph/hdri/{A.get('nebo', 'table_mountain_2_puresky')}_4k.hdr")); W_, H_ = hdr.size; px = np.empty(W_ * H_ * 4, "f4"); hdr.pixels.foreach_get(px); lum = px.reshape(H_, W_, 4)[..., :3].sum(-1); r_, c_ = np.unravel_index(lum[H_ // 2:].argmax(), lum[H_ // 2:].shape); saz = c_ / W_; say("sunce na nebu: el", round(r_ / (H_ / 2) * 90, 1), "az", round(saz * 360, 1), "maks", lum.max(), "srednje", lum[H_ // 2:].mean() / 3); del px
w = bpy.data.worlds.new("nebo"); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); tc, mp, ev, bg, ou = [nt.nodes.new("ShaderNode" + x) for x in ("TexCoord", "Mapping", "TexEnvironment", "Background", "OutputWorld")]; ev.image = hdr
# slika neba: u = .5 je smjer +Y... Blender: u = atan2(y,-x)/2pi + .5; okreni tako da sunce sa slike padne na az
u_dir = (saz - .5) * 2 * math.pi; img_ang = math.pi - u_dir; want = math.pi / 2 - az; mp.inputs["Rotation"].default_value = (0, 0, img_ang - want)
cl = nt.nodes.new("ShaderNodeVectorMath"); cl.operation = "MINIMUM"; cl.inputs[1].default_value = (6, 6, 6); nt.links.new(tc.outputs[0], mp.inputs[0]); nt.links.new(mp.outputs[0], ev.inputs[0]); nt.links.new(ev.outputs[0], cl.inputs[0]); nt.links.new(cl.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = float(A.get("svod", 1.)); nt.links.new(bg.outputs[0], ou.inputs[0])
fire = json.loads((D / "oznake1530.json").read_text("utf8"))["vatra"] if "vatra" not in A else [float(x) for x in A["vatra"].split(",")]; lamp = bpy.data.objects.new("vatra", bpy.data.lights.new("vatra", "POINT")); sc.collection.objects.link(lamp); lamp.location = (fire[0], fire[1], fire[2] + .5); lamp.data.energy = float(A.get("plamen", 90)); lamp.data.color = (1, .42, .12); lamp.data.shadow_soft_size = .25
cam = bpy.data.objects.new("kamera", bpy.data.cameras.new("kamera")); sc.collection.objects.link(cam); sc.camera = cam; cam.location = EYE; cam.rotation_euler = Vector(TO - EYE).to_track_quat("-Z", "Y").to_euler(); cam.data.clip_end = 60000; cam.data.clip_start = .05
rw, rh = int(A.get("w", 1600)), int(A.get("h", 800)); cam.data.sensor_fit = "VERTICAL"; cam.data.angle_y = math.radians(v["fov"])
if "pano" in A: cam.data.type = "PANO"; cam.data.panorama_type = "EQUIRECTANGULAR"; d_ = TO - EYE; cam.rotation_euler = (math.pi / 2, 0, -math.atan2(d_[0], d_[1]))
sc.render.engine = "CYCLES"; cy = sc.cycles; cy.samples = int(A.get("spp", 64)); cy.use_adaptive_sampling = True; cy.adaptive_threshold = float(A.get("prag", .02)); cy.use_denoising = "sirovo" not in A; cy.denoiser = "OPENIMAGEDENOISE"; cy.denoising_input_passes = "RGB_ALBEDO_NORMAL"; cy.denoising_prefilter = "ACCURATE"; cy.max_bounces = 7; cy.diffuse_bounces = 3; cy.glossy_bounces = 3; cy.transmission_bounces = 5; cy.transparent_max_bounces = 14; cy.sample_clamp_indirect = 6; cy.caustics_reflective = cy.caustics_refractive = False; cy.use_light_tree = False
sc.render.threads_mode = "FIXED"; sc.render.threads = int(A.get("niti", 6)); sc.render.resolution_x, sc.render.resolution_y = rw, rh; sc.render.resolution_percentage = 100; sc.render.use_persistent_data = False
if "kadar" in A: x0, y0, x1, y1 = map(float, A["kadar"].split(",")); sc.render.use_border = sc.render.use_crop_to_border = True; sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = x0, x1, 1 - y1, 1 - y0
vl = sc.view_layers[0]; vl.use_pass_z = True; vl.use_pass_normal = True; vl.use_pass_diffuse_color = True; vl.use_pass_object_index = True; vl.cycles.denoising_store_passes = True; sc.render.film_transparent = "prozirno" in A
f = sc.render.image_settings; f.media_type = "MULTI_LAYER_IMAGE"; f.file_format = "OPEN_EXR_MULTILAYER"; f.color_depth = "32" if False else "16"; f.exr_codec = "ZIP"; sc.render.filepath = A["izlaz"]
CLASS = {**{k: 2 for k in ("trava1", "trava1b", "trava2", "trava3", "trava4", "bilje", "obala", "sas")}, "suma": 3, "samotna": 3, "zbunje": 3, "zbunje2": 3, "sana": 1}
for o in bpy.data.objects:
    if o.name in CLASS: o.pass_index = CLASS[o.name]
for k, c_ in CLASS.items():
    for o in (bpy.data.collections[k].objects if k in bpy.data.collections else ()): o.pass_index = c_
for o in camp: o.pass_index = 4 if o.type == "MESH" and any(x in o.name for x in ("koza", "vuna", "barsun", "lan", "kosa", "dlaka", "kozac")) else 5
if "spremi" in A: bpy.ops.wm.save_as_mainfile(filepath=A["spremi"], compress=False)
if "peci" in A:
    sys.path.insert(0, str(Path(__file__).resolve().parent)); import peci; peci.flora(mask, noise, ROOT / "public/film/tvrdjava/bilje.json") if A["peci"] == "bilje" else peci.run(A, S); say("GOTOVO"); sys.exit(0)
if "karta" in A:  # tlo odozgo, sa sjenom zidova, kuća i raslinja koje se samo ne vidi: karta=istok,sjever,širina
    e_, n_, w_ = map(float, A["karta"].split(",")); cam.data.type = "ORTHO"; cam.data.ortho_scale = w_; cam.data.sensor_fit = "AUTO"; cam.location = (e_, n_, 900); cam.rotation_euler = (0, 0, 0); cam.data.clip_end = 3000
    for o in bpy.data.objects:
        if not o.name.startswith("tlo"): o.visible_camera = False
    say("na karti", [o.name for o in bpy.data.objects if o.name.startswith("tlo")])
if "gluma" in A: sys.path.insert(0, str(Path(__file__).resolve().parent)); import gluma; gluma.run(A, S, ground, say); say("GOTOVO"); sys.exit(0)  # lik u pokretu na jednom mjestu
say("crtam"); bpy.ops.render.render(write_still=True); say("GOTOVO")
