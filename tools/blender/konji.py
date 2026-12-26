"""Od gole mreže konja (konj.blend) do tri osedlana ili pokrivena konja: dlaka, griva, rep, uši, oči, ular i pokrivač."""
import math, random
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree
from ljudi import mesh, ribbons, srgb, coords, normals, boxuv, slim


def loop(me, point, normal, keep=lambda v: True):
    """Presjek mreže ravninom, kao poredana petlja: po njoj ide remen."""
    bm = bmesh.new(); bm.from_mesh(me); g = bm.verts[:] + bm.edges[:] + bm.faces[:]
    cut = bmesh.ops.bisect_plane(bm, geom=g, plane_co=point, plane_no=normal)["geom_cut"]
    pts = [v.co.copy() for v in cut if isinstance(v, bmesh.types.BMVert) and keep(v.co)]; bm.free()
    n = Vector(normal).normalized(); a = n.orthogonal().normalized(); b = n.cross(a); c = sum(pts, Vector()) / len(pts); out = []
    for i in range(36):
        g0 = 2 * math.pi * i / 36; d = a * math.cos(g0) + b * math.sin(g0)
        near = [p for p in pts if (p - c).normalized().dot(d) > .97]
        if near: out.append(max(near, key=lambda p: (p - c).length))
    return out, n


def strap(pts, axis, width, thick, tint, closed=True, mat="kozac", centre=None):
    n = len(pts); c = centre or sum(pts, Vector()) / n; V, F = [], []
    for i, p in enumerate(pts):
        if closed: p = (pts[i - 1] + p * 2 + pts[(i + 1) % n]) / 4
        d = pts[(i + 1) % n if closed else min(i + 1, n - 1)] - pts[i - 1 if closed else max(i - 1, 0)]
        w = Vector(axis).normalized(); o = d.cross(w).normalized(); o = o if o.dot(p - c) > 0 else -o
        V += [p + o * .001 - w * width / 2, p + o * thick - w * width / 2, p + o * thick + w * width / 2, p + o * .001 + w * width / 2]
    F = [(i * 4 + j, ((i + 1) % n) * 4 + j, ((i + 1) % n) * 4 + (j + 1) % 4, i * 4 + (j + 1) % 4) for i in range(n if closed else n - 1) for j in range(4)]
    return mesh("remen", V, F, mat, tint)


def horse(base, coat, seed, gear):
    r = random.Random(seed); me = base.data
    if not base.get("cist"): # ostatak uz prsa od premještanja noge
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.x < -.64 and .82 < v.co.z < .972], context="VERTS")
        bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0); bmesh.ops.triangulate(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.shade_smooth(); base["cist"] = 1; bpy.context.view_layer.update()
    q = coords(base); nn = normals(base); bvh = BVHTree.FromObject(base, bpy.context.evaluated_depsgraph_get()); out = []
    head = q[q[:, 0] < -.72]; poll = Vector(head[head[:, 2].argmax()].tolist()); muzzle = Vector(head[(head[:, 0] + head[:, 2] * .6).argmin()].tolist()); ax = (muzzle - poll).normalized(); L = (muzzle - poll).length
    side = ax.cross(Vector((0, 0, 1))).normalized(); up = side.cross(ax).normalized()
    if up.z < 0: up = -up
    # dlaka: ton, tamne noge, prljav trbuh, šare
    main, dark, pale = (np.array(srgb(coat[k])) for k in ("dlaka", "tamno", "svijetlo"))
    n1 = np.array([noise.fractal(Vector(p) * 3 + Vector((seed, 0, 0)), 1., 2., 3) for p in q]); n2 = np.array([noise.noise(Vector(p) * 17 + Vector((seed, 3, 0))) for p in q])
    legs = np.clip((coat.get("noge", .52) - q[:, 2] + n1 * .05) / .14, 0, 1); nose = np.clip((np.array([(Vector(p) - poll).dot(ax) for p in q]) - L * .80) / (L * .14), 0, 1) * (q[:, 0] < -.72)
    c = main * (1 + .16 * n1 + .05 * n2)[:, None]; belly = np.clip((-nn[:, 2] - .1) * 1.3, 0, 1) * (q[:, 2] > .6); c = c * (1 - .5 * belly[:, None]) + pale * .5 * belly[:, None]
    if coat.get("jabuke"):
        d = np.clip(n2 * 2.2 + .1, 0, 1) * (q[:, 2] > .7); c = c * (1 - .42 * d[:, None]) + pale * .42 * d[:, None]
    k = np.clip(legs + nose * .85, 0, 1)[:, None]; c = c * (1 - k) + dark * k
    if coat.get("lisa"):
        for i in np.flatnonzero(q[:, 0] < -.72):
            p = Vector(q[i]); f = (p - poll).dot(ax) / L; s = abs((p - poll).dot(side) - 0); t = max(0, 1 - s / (.026 - .008 * f)) if .16 < f < .85 and Vector(nn[i]).dot(up) > .45 and (p - poll).dot(up) > -.09 else 0; c[i] = c[i] * (1 - t) + np.array([.62, .58, .52]) * t
    hoof = q[:, 2] < .065; c[hoof] = np.array([.030, .025, .020])
    body = mesh("konj", q, [tuple(p.vertices) for p in me.polygons], "dlaka", tints=np.clip(c, 0, 1)); boxuv(body, .5); out.append(body)
    # uši
    width = lambda f: [bvh.ray_cast(poll + ax * L * f - up * .055 + side * s * .3, -side * s) for s in (1, -1)]
    for s in (1, -1):
        root = poll + ax * .015 + side * s * .040 - up * .012; d = (up * 1. - ax * .55 + side * s * .28).normalized(); a = d.cross(ax).normalized(); b = d.cross(a); V, F = [], []
        for j in range(7):
            t = j / 6; w = .027 * math.sin(math.pi * min(1, .30 + t * .70)) ** .8 * (1 if t < .99 else .05)
            for i in range(9):
                g = -2.3 + 4.6 * i / 8; V.append(root + d * .135 * t + (a * math.sin(g) * s + b * -math.cos(g) * .7) * w - ax * -.012 * math.sin(t * 3))
        F = [(j * 9 + i, j * 9 + i + 1, j * 9 + 10 + i, j * 9 + 9 + i) for j in range(6) for i in range(8)]
        ear = mesh("uho", V, F, "dlaka", tuple(np.clip(main * .8, 0, 1))); boxuv(ear, .5); out.append(ear)
        # oko
        hit = bvh.ray_cast(poll + ax * L * .36 - up * .045 + side * s * .4, -side * s)
        if hit[0]:
            V, F = [], []; e = hit[0] - side * s * .010
            for j in range(7):
                for i in range(12):
                    t, g = math.pi * j / 6, 2 * math.pi * i / 12; V.append(e + (ax * math.sin(t) * math.cos(g) + up * math.sin(t) * math.sin(g) * .8 + side * math.cos(t) * .95) * .021)
            F = [(j * 12 + i, j * 12 + (i + 1) % 12, j * 12 + 12 + (i + 1) % 12, j * 12 + 12 + i) for j in range(6) for i in range(12)]
            out.append(mesh("konjsko_oko", V, F, "staklo", (.012, .008, .006)))
    # griva: od potiljka do grebena, pada na jednu stranu niz vrat
    crest = []
    for t in np.linspace(0, 1, 40):
        x = poll.x + .03 + (-.33 - poll.x) * t; m = np.abs(q[:, 0] - x) < .022; w = q[m]
        if len(w): crest.append(Vector(w[w[:, 2].argmax()].tolist()))
    crest = [sum(crest[max(0, i - 2):i + 3], Vector()) / len(crest[max(0, i - 2):i + 3]) for i in range(len(crest))]
    def fall(p, v, length, steps, off, wind=.0):
        pts, h = [p.copy()], length / steps
        for i in range(steps):
            v = (v + Vector((r.uniform(-.10, .10) + wind, r.uniform(-.10, .10), -.55))).normalized(); p = p + v * h; near = bvh.find_nearest(p)
            if near[0] is not None:
                d = (p - near[0]).dot(near[1])
                if d < off and (p - near[0]).length < .12: p = near[0] + near[1] * off
            pts.append(p.copy())
        return pts
    S, sgn = [], coat.get("strana", 1)
    for i in range(1000):
        t = r.random(); j = min(int(t * (len(crest) - 1)), len(crest) - 2); p = crest[j].lerp(crest[j + 1], r.random()) + Vector((0, r.uniform(-.012, .012), -.004)); S.append((fall(p, Vector((-.1, sgn * r.uniform(.4, 1), .35)), (.27 - .10 * t) * r.uniform(.6, 1.15), 6, r.uniform(.004, .022)), Vector((0, sgn, .25))))
    for i in range(170): S.append((fall(poll + side * r.uniform(-.03, .03) + up * .004, (ax + up * .4).normalized(), .20 * r.uniform(.6, 1.1), 5, r.uniform(.004, .014)), up))
    # rep
    back = q[(q[:, 0] > .45) & (q[:, 2] > .95)]; dock = Vector(back[(back[:, 0] + back[:, 2] * .9).argmax()].tolist()) - Vector((.02, 0, .03))
    for i in range(850):
        a = r.uniform(0, 6.28); k = math.sqrt(r.random()) * .030; p = dock + Vector((-.01, math.cos(a) * k, math.sin(a) * k)); v = Vector((.75, math.cos(a) * .10, .05)); pts = [p]; Lh = r.uniform(.55, .92)
        for j in range(7):
            v = (v + Vector((-.10 if j > 1 else .02, r.uniform(-.05, .05), -.62))).normalized(); p = p + v * Lh / 7; pts.append(p + Vector((0, math.sin(j * .8 + a) * .006, 0)))
        S.append((pts, Vector((1, math.cos(a) * .6, 0))))
    out.append(ribbons(S, .0062, "kosa", srgb(coat["griva"]), .35, seed))
    # ular: tri remena i povodac
    lea = srgb(0x3b2415); ring1, n1_ = loop(me, poll + ax * L * .62 - up * .04, ax, lambda p: p.x < -.72 and (p - poll - ax * L * .62).length < .19); neckn = (ax * .75 + up * .66).normalized(); inside = lambda p: (p - poll).length < .33 and p.x < -.6
    out.append(strap(ring1, ax, .024, .006, lea)); ring2, _ = loop(me, poll + ax * .055, (ax + up * .25).normalized(), inside); out.append(strap(ring2, ax, .024, .006, lea))
    for s in (1, -1):
        pts = []
        for f in np.linspace(.12, .62, 8):
            h = bvh.ray_cast(poll + ax * L * f - up * .075 + side * s * .4, -side * s)
            if h[0]: pts.append(h[0] + side * s * .002)
        if len(pts) > 2: out.append(strap(pts, up, .022, .006, lea, False, centre=poll - up * .08 + ax * L * .35))
    chin = min(ring1, key=lambda p: p.z)
    # pokrivač ili sedlo s pokrivačem
    x0, x1, low = gear.get("x0", -.30), gear.get("x1", .16), gear.get("nisko", .93); keep = [p for p in me.polygons if x0 < p.center.x < x1 and p.center.z > low - .02 * math.sin(p.center.x * 40) and abs(p.center.y) < .5]
    nx, na, V, uv, tint = 34, 60, [], [], []; c1, c2 = srgb(gear["boja"]), srgb(gear["rub"])
    F = [(i * na + j, i * na + j + 1, (i + 1) * na + j + 1, (i + 1) * na + j) for i in range(nx - 1) for j in range(na - 1)]
    for i in range(nx):
        x = x0 + (x1 - x0) * i / (nx - 1); m = np.abs(q[:, 0] - x) < .03; w = q[m & (q[:, 2] > .8)]; cy, cz = (w[:, 1].max() + w[:, 1].min()) / 2, w[:, 2].max() - .28
        for j in range(na):
            g = math.radians(-112 + 224 * j / (na - 1)); d = Vector((0, math.sin(g), math.cos(g))); h = bvh.ray_cast(Vector((x, cy, cz)) + d * 1.2, -d); p = h[0] if h[0] else Vector((x, cy, cz)) + d * .28; hang = max(0, abs(g) - 1.25)
            if hang: # ispod najšireg mjesta tkanina visi okomito
                e = bvh.ray_cast(Vector((x, cy, cz)) + Vector((0, math.sin(1.25) * math.copysign(1, g), math.cos(1.25))) * 1.2, -Vector((0, math.sin(1.25) * math.copysign(1, g), math.cos(1.25))))[0]; p = Vector((x, (e.y if e else p.y) + math.copysign(.012 + .10 * hang * .25, g), (e.z if e else p.z) - hang * .40))
            p = p + d * (.014 + .006 * noise.noise(Vector((x * 9, g * 3, seed))) + .010 * hang * math.sin(x * 46 + seed + g)); V.append(p); edge = min(i, nx - 1 - i, (j * .6), (na - 1 - j) * .6); tint.append(c2 if 1.2 < edge < 3.4 else c1); uv.append((x / .32, g * .30 / .32))
    out.append(mesh("pokrivac", V, F, "vuna", uv=uv, tints=tint))
    xm = (x0 + x1) / 2 - .05; g, _ = loop(me, Vector((xm, 0, 1)), Vector((1, 0, .05)), lambda p: p.z > .6); g = sorted((p for p in g if p.z < low + .05), key=lambda p: math.atan2(p.y, 1.15 - p.z)); out.append(strap(g, Vector((1, 0, 0)), .055, .008, lea, False, centre=Vector((xm, 0, 1.1))))
    if gear.get("sedlo"):
        V, uv, nx, na = [], [], 26, 33; top = max(p.z for p in V) if V else None
        for i in range(nx):
            t = i / (nx - 1); x = x0 + .06 + (x1 - x0 - .12) * t; w = q[(np.abs(q[:, 0] - x) < .03) & (q[:, 2] > .8)]; cy, cz = (w[:, 1].max() + w[:, 1].min()) / 2, w[:, 2].max(); rise = .035 + .12 * math.exp(-((t - .06) / .10) ** 2) + .14 * math.exp(-((t - .95) / .11) ** 2)
            for j in range(na):
                u = -1 + 2 * j / (na - 1); g = u * 1.35 * (.80 + .20 * math.sin(math.pi * t)); d = Vector((0, math.sin(g), math.cos(g))); h = bvh.ray_cast(Vector((x, cy, cz - .28)) + d * 1.2, -d)[0]; k = math.exp(-(u / .42) ** 2)
                V.append(h + d * (.030 + rise * k)); uv.append((x / .3, g * .3 / .3))
        out.append(mesh("sedlo", V, [(i * na + j, i * na + j + 1, (i + 1) * na + j + 1, (i + 1) * na + j) for i in range(nx - 1) for j in range(na - 1)], "kozac", srgb(0x5a3519), uv=uv))
        for s in (1, -1): # uzengija
            V = []; h = bvh.ray_cast(Vector((-.08, s * 1, 1.02)), Vector((0, -s, 0)))[0] + Vector((0, s * .035, 0)); out.append(strap([h + Vector((0, 0, .12)), h, h - Vector((0, 0, .22))], Vector((1, 0, 0)), .028, .005, lea, False, centre=Vector((-.08, 0, 1))))
            c0 = h - Vector((0, 0, .30)); pts = [c0 + Vector((math.cos(a) * .058, 0, math.sin(a) * .075 if math.sin(a) > -.5 else -.0375)) for a in np.linspace(0, 6.283, 20, endpoint=False)]; out.append(strap(pts, Vector((0, 1, 0)), .030, .007, (.12, .115, .11), True, "gvozdje"))
    if gear.get("tovar"): # smotan ćebad i torbe iza
        for s in (1, -1):
            h = bvh.ray_cast(Vector((.30, s, 1.08)), Vector((0, -s, 0)))[0]; V, F, c0 = [], [], h + Vector((0, s * .075, -.02))
            for j in range(13):
                for i in range(20):
                    t, g = math.pi * j / 12, 2 * math.pi * i / 20; sg = lambda v, e: math.copysign(abs(v) ** e, v); V.append(c0 + Vector((sg(math.sin(t), .5) * sg(math.cos(g), .5) * .15, sg(math.sin(t), .6) * sg(math.sin(g), .7) * .085, sg(math.cos(t), .5) * .17 + .012 * noise.noise(Vector((g * 2, t * 3, seed + s))))))
            out.append(mesh("torba", V, [(j * 20 + i, j * 20 + (i + 1) % 20, j * 20 + 20 + (i + 1) % 20, j * 20 + 20 + i) for j in range(12) for i in range(20)], "kozac", srgb(0x6b4526)))
        V = []; t0 = bvh.ray_cast(Vector((.30, 0, 3)), Vector((0, 0, -1)))[0] + Vector((0, 0, .085))
        for j in range(25):
            for i in range(16): y = -.36 + .72 * j / 24; g = 2 * math.pi * i / 16; R = .085 + .004 * math.sin(g * 5 + j); V.append(t0 + Vector((math.cos(g) * R, y, math.sin(g) * R - .55 * max(0, abs(y) - .10) ** 1.6)))
        out.append(mesh("smotuljak", V, [(j * 16 + i, j * 16 + (i + 1) % 16, j * 16 + 16 + (i + 1) % 16, j * 16 + 16 + i) for j in range(24) for i in range(16)], "vuna", srgb(0x7a7162)))
    for o in out:
        if not o.data.uv_layers: boxuv(o, .32)
    return out, chin
