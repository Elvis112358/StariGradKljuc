"""Snimljeni izgled na samom modelu: Cycles svjetlo i materijali iz film.py upisuju se u slike koje leže na zidovima,
krovovima i stijeni, pa se tvrđava može obići sa svih strana i ostati snimljena.

  blender -b -P tools/film/film.py -- s=<radni folder> izlaz=x pogled=kapija bez=trava peci=<dio> [gustoca=40] [strana=4096] [spp=48] [niti=6]

Zove ga film.py kad je prizor složen. Dijelovi su u DIJELOVI. Izlaz: <radni folder>/pec/<dio>.npz (mreža s položajem na
slikama) i <dio>-<k>.npy (linearna boja). Slike za stranicu pravi peci_slike.py."""
import time

import bpy
import numpy as np

T0 = time.time()
say = lambda *a: print("## peci", round(time.time() - T0, 1), *a, flush=True)

near = lambda x, y, r: lambda c: np.hypot(c[:, 0] - x, c[:, 1] - y) < r
box = lambda e0, e1, n0, n1: lambda c: (c[:, 0] > e0) & (c[:, 0] < e1) & (c[:, 1] > n0) & (c[:, 1] < n1)
WALLS = ("tvrdjava_",)
BUILT = ("tvrdjava_", "tabor_", "ljubica_", "podgradje_", "unutra_")
ROCKS = ("doksat", "stijena2", "gromade")
DIJELOVI = {
    "kula": dict(ob=WALLS, where=near(71, -48, 11.5)),
    "kula-stijena": dict(ob=ROCKS + ("tlo_tvrdjava",), where=near(71, -48, 30), k=.45, cone=.7),
    "grad": dict(ob=WALLS, where=lambda c: np.ones(len(c), bool)),
    "stijene": dict(ob=ROCKS, where=box(40, 215, -110, 5), cone=.7),
    "tabor": dict(ob=("tabor_",), where=lambda c: np.ones(len(c), bool)),
    "ljubica": dict(ob=("ljubica_",), where=lambda c: np.ones(len(c), bool)),
    "podgradje": dict(ob=("podgradje_",), bez=("_slama", "greda_oblo", "gvozdje_oblo", "_lonac", "_zar"), where=box(82, 188, 97, 200), cone=.85),  # vlati slame i okruglo pruće su presitni za sliku, ostaju živi materijal
    "unutra": dict(ob=("unutra_",), where=lambda c: np.ones(len(c), bool), soba=.3, cone=.85, pun=.62),  # soba: ploha se vidi ako je pred njom bar toliko slobodnog
    "litica": dict(ob=("tlo_tvrdjava",), where=box(40, 215, -125, 10), k=.4, cone=.7),
}
KIND = {"tesan": 1, "simla": 2, "greda": 3, "gvozdje": 3, "daske": 4, "sjena": 5, "mrak": 5, "vrata": 6}  # ne dijele isti komad slike
FAINT = {"sjena": .15, "mrak": .15, "gvozdje": .6}  # crne plohe ne trebaju gustu sliku


def sides(P, N, soil, rays=140, free=150., fine=True):
    """Koje se plohe vide i koje su od njih okrenute naopako (vrata u dovratku, neki poklopci): te se okreću da se ispeče prava strana."""
    ok = seen(P, N, soil, rays, free, fine)
    dark = np.flatnonzero(~ok)
    back = np.zeros(len(P), bool)
    back[dark] = seen(P[dark], -N[dark], soil, rays, free, fine)
    if fine:  # ploha u šupljoj kuli vidi nebo kroz prozor i s pogrešne strane: prava je ona s koje se vidi više
        big = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) > .1
        look = np.flatnonzero(ok & big)
        front = sky(P[look], N[look], free)
        low = front < 40
        look, front = look[low], front[low]
        back[look[sky(P[look], -N[look], free) > front * 1.5 + 3]] = True
    return ok | back, back


def sky(P, N, free, rays=80):
    """Koliko zraka s četiri tačke plohe ode u slobodan prostor."""
    from mathutils import Vector
    every = tree(BUILT + ROCKS + ("tlo_", "peka"))
    dirs = np.random.default_rng(5).normal(size=(rays, 3))
    dirs /= np.linalg.norm(dirs, axis=1)[:, None]
    W = np.array([[.34, .33, .33], [.8, .1, .1], [.1, .8, .1], [.1, .1, .8]])
    out = np.zeros(len(P), int)
    for i in range(len(P)):
        go = [Vector(d) for d in dirs[dirs @ N[i] > .05]]
        for w in W:
            q = Vector(w @ P[i] + N[i] * .02)
            out[i] += sum(every.ray_cast(q, d, free)[0] is None for d in go)
    return out


def open_doors(boxes):
    """Ukloni zatvorena dna vrata i prozora i tlo u prolazu kapije; okviri su iz public/film/unutra/otvori.json."""
    import bmesh
    from mathutils import Vector
    for o in [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(("tvrdjava_", "tlo_", "doksat", "stijena2", "gromade"))]:
        soil = not o.name.startswith("tvrdjava_")
        m = o.data
        if not soil:  # velika ploha (paluba kule) se prvo razreže po ivicama okvira
            b = bmesh.new()
            b.from_mesh(m)
            for x, z, dx, dz, half, back, ahead, low, top, ground in boxes:
                if ground:
                    continue
                c, u, v = Vector((x, -z, 0)), Vector((dx, -dz, 0)), Vector((dz, dx, 0))
                for n, d in ((u, -back), (u, ahead), (v, -half), (v, half), (Vector((0, 0, 1)), low), (Vector((0, 0, 1)), top)):
                    f = [f for f in b.faces if all(min((w.co - c).dot(q) for w in f.verts) < hi and max((w.co - c).dot(q) for w in f.verts) > lo for q, lo, hi in ((u, -back, ahead), (v, -half, half))) and min(w.co.z for w in f.verts) < top and max(w.co.z for w in f.verts) > low]
                    if f:
                        bmesh.ops.bisect_plane(b, geom=f + list({e for x_ in f for e in x_.edges}) + list({w for x_ in f for w in x_.verts}), plane_co=c + n * d, plane_no=n)
            b.to_mesh(m)
            b.free()
        c = np.empty(len(m.polygons) * 3, "f4")
        m.polygons.foreach_get("center", c)
        c = c.reshape(-1, 3)
        gone = np.zeros(len(c), bool)
        for x, z, dx, dz, half, back, ahead, low, top, ground in boxes:
            if ground == soil:
                e, n = c[:, 0] - x, -c[:, 1] - z
                u, v = e * dx + n * dz, -e * dz + n * dx
                gone |= (abs(v) < half) & (u > -back) & (u < ahead) & (c[:, 2] > low) & (c[:, 2] < top)
        if gone.any():
            b = bmesh.new()
            b.from_mesh(m)
            b.faces.ensure_lookup_table()
            bmesh.ops.delete(b, geom=[b.faces[i] for i in np.flatnonzero(gone)], context="FACES")
            b.to_mesh(m)
            b.free()
            say("otvoreno", o.name, int(gone.sum()))


def gather(names, where, fix=None, coarse=False, known=None, skip=(), room=0):
    """Kopija traženih ploha, spojena u jednu mrežu; na izvornim predmetima te plohe se brišu da ne bacaju dvostruku sjenu."""
    import bmesh
    out = []
    for o in [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(names) and not (skip and o.name.split(".")[0].endswith(skip))]:
        m = o.data
        k = len(m.polygons)
        c = np.empty(k * 3, "f4")
        m.polygons.foreach_get("center", c)
        pick = where(c.reshape(-1, 3))
        if not pick.any():
            continue
        q = o.copy()
        q.data = m.copy()
        bpy.context.scene.collection.objects.link(q)
        for ob, keep in ((q, pick), (o, ~pick)):
            b = bmesh.new()
            b.from_mesh(ob.data)
            b.faces.ensure_lookup_table()
            bmesh.ops.delete(b, geom=[b.faces[i] for i in np.flatnonzero(~keep)], context="FACES")
            b.to_mesh(ob.data)
            b.free()
        out.append(q)
    bpy.ops.object.select_all(action="DESELECT")
    for q in out:
        q.select_set(True)
    bpy.context.view_layer.objects.active = out[0]
    if len(out) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = "peka"
    b = bmesh.new()
    b.from_mesh(ob.data)
    bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 3])
    b.to_mesh(ob.data)
    b.faces.ensure_lookup_table()
    P = np.array([[v.co for v in f.verts] for f in b.faces])
    N = np.array([f.normal for f in b.faces])
    soil = not any(n.startswith("tlo") for n in names)
    if known:  # maska i boja idu na raspored koji već postoji: iste plohe, isto okrenute
        from mathutils.kdtree import KDTree
        was = np.load(known)
        Q, kinds = was["tocke"].astype("f8"), [str(was["mat"][k]) for k in was["vrsta"]]
        mid = KDTree(len(Q))
        for i, q in enumerate(Q.mean(1)):
            mid.insert(q, i)
        mid.balance()
        M = np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0])
        ok, back = np.zeros((2, len(P)), bool)
        taken = np.zeros(len(Q), bool)
        own = [ob.data.materials[f.material_index].name for f in b.faces]
        span = lambda t: np.sort(np.linalg.norm(t - t[[1, 2, 0]], axis=1))
        for strict in (True, False):  # na istom mjestu mogu biti dvije plohe; prvo ona s istim materijalom, a svaka se uzme jednom
            for i, q in enumerate(P.mean(1)):
                if ok[i]:
                    continue
                for _, j, _ in mid.find_range(q, .001):
                    if not taken[j] and (not strict or (kinds[j] == own[i] and np.abs(span(P[i]) - span(Q[j])).max() < .003)):
                        ok[i], back[i], taken[j] = True, M[j] @ N[i] < 0, True
                        break
        say("poznate plohe", int(ok.sum()), "od", len(Q))
    elif room:
        ok, back = seen(P, N, False, 60, room, True), np.zeros(len(P), bool)
    else:
        ok, back = sides(P, N, soil, 40, 9., False) if coarse else sides(P, N, soil)
    if fix and not known:  # samo plohe koje je raniji, blaži proračun ispekao s pogrešne strane
        was, wrong = sides(P, N, soil, 40, 9., False)
        bad = ok & was & (back != wrong)
        np.savez(fix, sredine=P[bad].mean(1))
        ok = ok & (bad | ~was)
    turned = np.flatnonzero(ok & back)
    bmesh.ops.reverse_faces(b, faces=[b.faces[i] for i in turned])
    b.to_mesh(ob.data)
    say("vidljivo", int(ok.sum()), "od", len(ok), "ploha, okrenuto", len(turned))
    # nevidljive plohe ostaju kao poseban predmet, jer i one zaklanjaju svjetlo
    rest = bpy.data.objects.new("skriveno", ob.data.copy())
    bpy.context.scene.collection.objects.link(rest)
    for q, keep in ((rest, ~ok), (ob, ok)):
        b.free()
        b = bmesh.new()
        b.from_mesh(q.data)
        b.faces.ensure_lookup_table()
        bmesh.ops.delete(b, geom=[b.faces[i] for i in np.flatnonzero(~keep)], context="FACES")
        b.to_mesh(q.data)
    b.free()
    return ob


def labels(n, a, b):
    """Povezani skupovi: parovi a-b pripadaju zajedno."""
    lab = np.arange(n)
    while True:
        low = np.minimum(lab[a], lab[b])
        new = lab.copy()
        np.minimum.at(new, a, low)
        np.minimum.at(new, b, low)
        new = new[new]
        if (new == lab).all():
            return lab
        lab = new


def tree(names):
    from mathutils.bvhtree import BVHTree
    V, T, base = [], [], 0
    for o in bpy.data.objects:
        if o.type != "MESH" or not o.name.startswith(names):
            continue
        m = o.data
        m.calc_loop_triangles()
        v = np.empty(len(m.vertices) * 3, "f4")
        m.vertices.foreach_get("co", v)
        t = np.empty(len(m.loop_triangles) * 3, "i4")
        m.loop_triangles.foreach_get("vertices", t)
        V.append(v.reshape(-1, 3))
        T.append(t.reshape(-1, 3) + base)
        base += len(m.vertices)
    return BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(T).tolist(), all_triangles=True)


def seen(P, N, soil, rays, free, fine):
    """Ploha se vidi ako nije pod zemljom i bar jedan zrak s nje odmakne `free` metara; ostalo otpada.
    Zrak mora daleko: i u šupljoj kuli ima devet slobodnih metara, pa bi se ispekla unutrašnja strana."""
    from mathutils import Vector
    every, land = tree(BUILT + ROCKS + ("tlo_", "peka")), tree(("tlo_",))
    up = Vector((0, 0, 1))
    rng = np.random.default_rng(3)
    dirs = rng.normal(size=(rays, 3))
    dirs /= np.linalg.norm(dirs, axis=1)[:, None]
    # četiri tačke po plohi, da se zadrži i zid koji samo dijelom viri iz zemlje
    W = np.array([[.34, .33, .33], [.96, .02, .02], [.02, .96, .02], [.02, .02, .96]])
    # velika ploha može biti skoro cijela iza ugaonog kamena ili okvira, pa se gleda na svakih 15 cm
    long = np.linalg.norm(P - np.roll(P, 1, 1), axis=2).max(1)
    step = np.clip(np.ceil(long / .15), 1, 14).astype(int) if fine else np.ones(len(P), int)
    grid = {1: W}
    for m in range(2, 15):
        g = [((a + .33) / m, (b + .33) / m) for a in range(m) for b in range(m - a)]
        grid[m] = np.concatenate([W, [(a, b, 1 - a - b) for a, b in g]])
    out = np.zeros(len(P), bool)
    for i in range(len(P)):
        n = N[i]
        for j, w in enumerate(grid[step[i]]):
            q = Vector(w @ P[i] + n * .02)
            if soil:
                hit = land.ray_cast(q, up)
                if hit[0] is not None and hit[1].z > 0:
                    continue
            if any(d @ n > .05 and every.ray_cast(q, Vector(d), free)[0] is None for d in (dirs if j < 4 else dirs[:50])):
                out[i] = True
                break
    return out


def apart(q, lab, cell=.02):
    """Sobe: podovi raznih spratova vežu se preko stepenica u isti komad. Svaka ploha, odozgo prema dolje, ide na prvi sloj na kojem je mjesto slobodno."""
    layer = np.zeros(len(lab), int)
    order = np.lexsort((-q[..., 2].mean(1), lab))
    for part in np.split(order, np.flatnonzero(np.diff(lab[order])) + 1):
        if len(part) < 2:
            continue
        lo = q[part][..., :2].reshape(-1, 2).min(0)
        w, h = np.ceil((q[part][..., :2].reshape(-1, 2).max(0) - lo) / cell).astype(int) + 3
        taken = []
        for i in part:
            t = (q[i, :, :2] - lo) / cell + 1
            c = t.mean(0)
            t = c + (t - c) * .9
            x0, y0 = np.maximum(np.floor(t.min(0)).astype(int), 0)
            x1, y1 = np.ceil(t.max(0)).astype(int) + 1
            X, Y = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
            side_ = [(b[0] - a[0]) * (Y - a[1]) - (b[1] - a[1]) * (X - a[0]) for a, b in zip(t, np.roll(t, -1, 0))]
            m = np.all([e >= 0 for e in side_], 0) | np.all([e <= 0 for e in side_], 0)
            y, x = np.nonzero(m)
            at = (np.minimum(y + y0, h - 1), np.minimum(x + x0, w - 1))
            k = next((k for k, m in enumerate(taken) if m[at].mean() < .1), len(taken)) if len(at[0]) else 0
            if k == len(taken):
                taken.append(np.zeros((h, w), bool))
            taken[k][at] = True
            layer[i] = k
    return layer


def upright(q, lab):
    """Kule stoje ukoso, pa bi svaka daska uzela veliki prazan pravougaonik: komad se okrene tako da zauzme najmanje slike. Vraća ugao i površinu."""
    C = lab.max() + 1
    best, turn = np.full(C, 1e18), np.zeros(C)
    for t in np.radians(np.arange(0, 90, 1.5)):
        x, y = q[..., 0] * np.cos(t) + q[..., 1] * np.sin(t), q[..., 1] * np.cos(t) - q[..., 0] * np.sin(t)
        size = []
        for w in (x, y):
            lo, hi = np.full(C, 1e9), np.full(C, -1e9)
            np.minimum.at(lo, lab, w.min(1))
            np.maximum.at(hi, lab, w.max(1))
            size.append(np.maximum(hi - lo, .02))
        less = size[0] * size[1] < best * .98
        best[less], turn[less] = (size[0] * size[1])[less], t
    return turn, best


def charts(P, N, area, kind, cone=.93, full_=.3, exact=False):
    """Plohe istog smjera koje se dodiruju ili su blizu idu na isti komad slike; projekcija je pravo na njih."""
    F = len(P)
    turn = np.full(F, -1)
    dirs = []
    left = np.ones(F, bool)
    while left.any():
        key = np.round(N[left] * 9).astype(int)
        uniq, inv = np.unique(key, axis=0, return_inverse=True)
        w = np.bincount(inv.ravel(), area[left])
        d = (N[left] * area[left][:, None])[inv.ravel() == w.argmax()].sum(0)
        d /= np.linalg.norm(d)
        hit = left & (N @ d > cone)
        d = (N[hit] * area[hit][:, None]).sum(0)
        d /= np.linalg.norm(d)
        hit |= left & (N @ d > cone)
        turn[hit] = len(dirs)
        dirs.append(d)
        left &= ~hit
    say("smjerova", len(dirs))
    corner = np.concatenate([np.round(P.reshape(-1, 3) * 200).astype("i8"), np.repeat(kind, 3)[:, None]], 1)
    _, vid = np.unique(corner, axis=0, return_inverse=True)
    vid = vid.ravel().reshape(-1, 3)
    chart = np.zeros(F, int)
    base = 0
    frames = []
    for k, d in enumerate(dirs):
        idx = np.flatnonzero(turn == k)
        up = np.array([0, 0, 1.]) if abs(d[2]) < .9 else np.array([0, 1., 0])
        u = np.cross(up, d)
        u /= np.linalg.norm(u)
        v = np.cross(d, u)
        p, n = P[idx], len(idx)
        # isti vrh, ili susjedna kocka od 60 cm
        a, b = [], []
        flat = vid[idx].ravel()
        order = np.argsort(flat, kind="stable")
        s = flat[order]
        same = np.flatnonzero(s[1:] == s[:-1])
        a.append(order[same] // 3)
        b.append(order[same + 1] // 3)
        cell = np.floor(p.mean(1) / .6).astype("i8") + 100000
        code = ((cell[:, 0] * 400000 + cell[:, 1]) * 400000 + cell[:, 2]) * 16 + kind[idx]
        o = np.argsort(code, kind="stable")
        cs = code[o]
        same = np.flatnonzero(cs[1:] == cs[:-1])
        a.append(o[same])
        b.append(o[same + 1])
        first, at = np.unique(cs, return_index=True)
        for dx in (0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    if (dx, dy, dz) <= (0, 0, 0):
                        continue
                    want = first + ((dx * 400000 + dy) * 400000 + dz) * 16
                    j = np.searchsorted(first, want).clip(0, len(first) - 1)
                    ok = first[j] == want
                    a.append(o[at[ok]])
                    b.append(o[at[j[ok]]])
        tight = labels(n, a[0], b[0])
        lab = labels(n, np.concatenate(a), np.concatenate(b))
        # gdje se unutar komada dvije površine preklope, dublja ide na svoj komad
        q = np.stack([p @ u, p @ v, p @ d], -1)
        mid = q.mean(1)
        # rasute male plohe (bočne strane ugaonog kamena) idu svaka za sebe, da ne zauzmu praznu sliku
        lo, hi = np.full((n, 2), 1e9), np.full((n, 2), -1e9)
        np.minimum.at(lo, lab, q[..., :2].min(1))
        np.maximum.at(hi, lab, q[..., :2].max(1))
        full = np.bincount(lab, area[idx], n) / np.maximum(np.prod(np.maximum(hi - lo, .02), 1), 1e-4)
        lab = np.where(full[lab] < full_, tight + n, lab)
        layer = np.zeros(n, int)
        for depth in range(5):
            m = np.flatnonzero(layer == depth)
            if not len(m):
                break
            g = np.floor(mid[m, :2] / .25).astype("i8") + 1000000
            code = np.unique(np.stack([lab[m], g[:, 0], g[:, 1]], 1), axis=0, return_inverse=True)[1].ravel()
            top = np.full(code.max() + 1, -1e9)
            np.maximum.at(top, code, mid[m, 2])
            layer[m[mid[m, 2] < top[code] - .35]] = depth + 1
        _, lab = np.unique(lab * 8 + layer, return_inverse=True)
        lab = lab.ravel()
        if exact:
            _, lab = np.unique(np.stack([lab, apart(q, lab)], 1), axis=0, return_inverse=True)
            lab = lab.ravel()
            thin = np.bincount(lab, area[idx]) / upright(q, lab)[1] < full_
            _, lab = np.unique(np.stack([lab, np.where(thin[lab], tight + 1, 0)], 1), axis=0, return_inverse=True)
            lab = lab.ravel()
            turned = upright(q, lab)[0]
            chart[idx] = lab + base
            base += lab.max() + 1
            frames += [(np.cos(t) * u + np.sin(t) * v, np.cos(t) * v - np.sin(t) * u, d) for t in turned]
            continue
        chart[idx] = lab.ravel() + base
        base += lab.max() + 1
        frames += [(u, v, d)] * (lab.max() + 1)
    return chart, frames


def pack(w, h, side):
    """Slaganje po obrisu odozdo: svaki komad ide na najniže mjesto na koje staje. Vraća stranicu i ugao."""
    at = np.zeros((len(w), 3), int)
    sky = []  # za svaku stranicu visina popunjenog u stupcima od 4 tačke
    G = 4
    W, H = -(-w // G), -(-h // G)
    S = side // G
    for i in np.lexsort((-w, -h)):
        for page in range(len(sky) + 1):
            if page == len(sky):
                sky.append(np.zeros(S, int))
            line = sky[page]
            if W[i] >= S:
                top = np.array([line.max()])
            else:
                win = np.lib.stride_tricks.sliding_window_view(line, W[i])
                top = win.max(1) if W[i] < 64 else np.maximum(win[:, ::8].max(1), win[:, -1])
                if W[i] >= 64:  # provjera punog raspona samo za najbolje mjesto
                    order = np.argsort(top, kind="stable")[:32]
                    full = win[order].max(1)
                    top = np.full(len(top), 1 << 30)
                    top[order] = full
            x = int(top.argmin())
            y = int(top[x])
            if y + H[i] <= S:
                line[x:x + W[i]] = y + H[i]
                at[i] = page, x * G, y * G
                break
    return at


def unwrap(ob, dens, side, scale=1., cone=.93, full=.3, exact=False):
    me = ob.data
    F = len(me.polygons)
    co = np.empty(len(me.vertices) * 3, "f4")
    me.vertices.foreach_get("co", co)
    vi = np.empty(F * 3, "i4")
    me.loops.foreach_get("vertex_index", vi)
    P = co.reshape(-1, 3)[vi].reshape(-1, 3, 3).astype("f8")
    N = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    area = np.linalg.norm(N, axis=1) / 2
    N /= np.maximum(area * 2, 1e-12)[:, None]
    N[area < 1e-9] = (0, 0, 1)
    mat = np.empty(F, "i4")
    me.polygons.foreach_get("material_index", mat)
    faint = np.array([FAINT.get(m.name.split(".")[0], 1.) for m in me.materials])[mat]
    kinds = {}
    kind = np.array([kinds.setdefault(KIND.get(m.name.split(".")[0], 0), len(kinds)) for m in me.materials])[mat]
    chart, frames = charts(P, N, area, kind, cone, full, exact)
    C = len(frames)
    U = np.array([f[0] for f in frames])[chart]
    V = np.array([f[1] for f in frames])[chart]
    D = np.array([f[2] for f in frames])[chart]
    s = dens * scale * np.where(np.bincount(chart, area * faint, C) / np.maximum(np.bincount(chart, area, C), 1e-9) < .3, .15, 1.)
    uv = np.stack([(P * U[:, None]).sum(-1), (P * V[:, None]).sum(-1)], -1) * s[chart][:, None, None]
    lo, hi = np.full((C, 2), 1e9), np.full((C, 2), -1e9)
    np.minimum.at(lo, chart, uv.min(1))
    np.maximum.at(hi, chart, uv.max(1))
    pad = 3
    size = np.ceil(hi - lo).astype(int) + 2 * pad + 1
    size = np.minimum(size, side)
    at = pack(size[:, 0], size[:, 1], side)
    pages = at[:, 0].max() + 1
    uv = np.clip(uv - lo[chart][:, None], 0, side - 2 * pad - 1) + at[chart][:, None, 1:] + pad + .5
    say("ploha", F, "komada", C, "stranica", pages, "površina m2", round(area.sum()), "popunjeno", round(float((area * s[chart] ** 2).sum() / side ** 2 / pages), 2), "pravougaonici", round(float(np.prod(size, 1).sum() / side ** 2 / pages), 2))
    # gornje plohe se upisuju zadnje, pa ono ispod crijepa ne prekrije ono što se vidi
    depth = (P.mean(1) * D).sum(-1)
    return at[chart][:, 0], uv / side, np.argsort(depth, kind="stable")


def reorder(ob, order, page, uv):
    """Mreža s plohama složenim po dubini i s drugim UV slojem za sliku."""
    import bmesh
    b = bmesh.new()
    b.from_mesh(ob.data)
    b.faces.ensure_lookup_table()
    lay = b.loops.layers.uv.new("peka")
    pg = b.faces.layers.int.new("strana")
    rank = np.empty(len(order), int)
    rank[order] = np.arange(len(order))
    for f in b.faces:
        i = f.index
        f[pg] = int(page[i])
        for l, q in zip(f.loops, uv[i]):
            l[lay].uv = q
    for f in b.faces:
        f.index = int(rank[f.index])
    b.faces.sort()
    b.to_mesh(ob.data)
    b.free()


def yard(e, n):
    """Je li tačka u dvorištu tvrđave."""
    ring = [(113, -52.5), (121, -61.5), (134, -61.5), (134, -56.5), (146, -59.5), (180, -67), (186, -76), (182, -83), (152, -84.5), (131, -81), (125, -71), (113, -64)]
    inside = np.zeros(np.shape(e), bool)
    for (ax, ay), (bx, by) in zip(ring, ring[-1:] + ring[:-1]):
        inside ^= ((ay > n) != (by > n)) & (e < (bx - ax) * (n - ay) / ((by - ay) or 1e-9) + ax)
    return inside


def flora(mask, noise, path, count=1500):
    """Žbunje na policama stijene oko tvrđave. Isti popis koriste proračun (sjena) i stranica (biljke), pa se slažu."""
    import json
    walls = tree(WALLS)
    P, N = [], []
    for o in bpy.data.objects:
        if o.type == "MESH" and o.name.startswith(ROCKS + ("tlo_tvrdjava",)):
            m = o.data
            m.calc_loop_triangles()
            v = np.empty(len(m.vertices) * 3, "f4")
            m.vertices.foreach_get("co", v)
            t = np.empty(len(m.loop_triangles) * 3, "i4")
            m.loop_triangles.foreach_get("vertices", t)
            P.append(v.reshape(-1, 3)[t].reshape(-1, 3, 3))
    P = np.concatenate(P).astype("f8")
    N = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    area = np.linalg.norm(N, axis=1) / 2
    N /= np.maximum(area * 2, 1e-9)[:, None]
    c = P.mean(1)
    ok = box(40, 215, -125, 10)(c)
    rng = np.random.default_rng(77)
    w = area * ok * np.clip((N[:, 2] - .30) / .35, 0, 1)
    i = rng.choice(len(P), 60000, p=w / w.sum())
    u = rng.random((len(i), 2))
    u = np.where(u.sum(1, keepdims=True) > 1, 1 - u, u)
    q = P[i, 0] + (P[i, 1] - P[i, 0]) * u[:, :1] + (P[i, 2] - P[i, 0]) * u[:, 1:]
    e, n = q[:, 0], q[:, 1]
    lump = noise(e / 9 + 4, n / 9) * .55 + noise(e / 3.1, n / 3.1 + 7) * .45
    keep = (lump > .52) & (mask(e, n)[:, 0] < .15)
    out, taken = [], np.zeros((0, 3))
    from mathutils import Vector
    solid = tree(ROCKS + ("tlo_tvrdjava",))
    keep &= ~yard(e, n)  # po dvorištu se hoda, tu žbunja nema
    for k in np.flatnonzero(keep):
        near_ = walls.find_nearest(Vector(q[k]), 8)
        gap = near_[3] if near_[0] is not None else 8.
        h = float((.35 + rng.random() ** 2.2 * 1.9) * min(1, .35 + gap / 7))
        if gap < .5 + h * .45 or solid.ray_cast(Vector(q[k] + [0, 0, .1]), Vector((0, 0, 1)), 3)[0] is not None:
            continue
        if len(taken) and (np.linalg.norm(taken - q[k], axis=1) < .5 + h * .55).any():
            continue
        taken = np.vstack([taken, q[k]])
        out.append([round(float(x), 2) for x in (*q[k], h, rng.integers(0, 2), rng.random() * 6.283, rng.random(), 1.05 + rng.random() * .55)])
        if len(out) >= count:
            break
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("[" + ",\n".join(json.dumps(x) for x in out) + "]\n", "utf8")
    say("žbunja", len(out))


def run(A, S):
    name = A["peci"]
    d = DIJELOVI[name]
    fix = None
    side, dens = int(A.get("strana", 4096)), float(A.get("gustoca", 40))
    out = S / "pec"
    out.mkdir(exist_ok=True)
    if "dopuna" in A:
        fix, name = out / f"{name}-mimo.npz", name + "-dopuna"
    known = out / f"{name}.npz" if {"maska", "samo_boja", "raspored"} & set(A) else None  # raspored=1: nove slike na mreži koja već postoji
    ob = gather(d["ob"], d["where"], fix, "grubo" in A, None if "grubo" in A else known, d.get("bez", ()), d.get("soba", 0))  # grubo=1: raspored iz ranijeg proračuna, da se nova slika slaže sa starom
    page, uv, order = unwrap(ob, dens, side, d.get("k", 1.), d.get("cone", .93), d.get("pun", .3), "soba" in d)
    reorder(ob, order, page, uv)
    page, uv = page[order], uv[order]
    me = ob.data
    F = len(me.polygons)
    co = np.empty(len(me.vertices) * 3, "f4")
    me.vertices.foreach_get("co", co)
    vi = np.empty(F * 3, "i4")
    me.loops.foreach_get("vertex_index", vi)
    old = np.zeros(F * 6, "f4")
    if "UVMap" in me.uv_layers:  # stijena nema svoj UV, njena boja ide po mjestu
        me.uv_layers["UVMap"].data.foreach_get("uv", old)
    mat = np.empty(F, "i4")
    me.polygons.foreach_get("material_index", mat)
    if known:
        was = np.load(known)
        if was["uv"].shape != uv.shape or np.abs(was["uv"] - uv).max() > 1e-4 or (was["strana"] != page).any():
            raise SystemExit("raspored se ne slaže s ranijim proračunom")
    else:
        np.savez(out / f"{name}.npz", tocke=co.reshape(-1, 3)[vi].reshape(-1, 3, 3), uv=uv.astype("f4"), strana=page, mat=np.array([m.name for m in me.materials]), uvt=old.reshape(F, 3, 2), vrsta=mat)
    if "samo_mreza" in A:
        return
    if "maska" in A:  # gdje je na zidu uzet drugi dio snimka kamena; treba stranici da oštrina izbliza padne na isti kamen
        for m in me.materials:
            nt = m.node_tree
            e = nt.nodes.new("ShaderNodeEmission")
            part = next((n for n in nt.nodes if n.label == "drugo"), None)
            if part:
                nt.links.new(next(o for o in part.outputs if o.enabled), e.inputs[0])
            else:
                e.inputs[0].default_value = (0, 0, 0, 1)
            nt.links.new(e.outputs[0], next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output).inputs[0])
        side //= 2
    me.uv_layers.active = me.uv_layers["peka"]
    for l in me.uv_layers:
        l.active_render = l.name == "UVMap"
    sc = bpy.context.scene
    sc.cycles.samples = 4 if "maska" in A or "samo_boja" in A else int(A.get("spp", 48))
    sc.cycles.use_adaptive_sampling = "prilagodi" in A
    pages = [ob]
    for k in range(int(page.max()) + 1):
        img = bpy.data.images.new(f"peka{k}", side, side, alpha=True, float_buffer=True)
        img.colorspace_settings.name = "Non-Color"
        # plohe drugih stranica ostaju u prizoru zbog sjene, ali u posebnom predmetu
        part = ob.copy()
        part.data = me.copy()
        sc.collection.objects.link(part)
        import bmesh
        for q, keep in ((part, True), (ob, False)):
            b = bmesh.new()
            b.from_mesh(q.data if keep else me)
            b.faces.ensure_lookup_table()
            pg = b.faces.layers.int["strana"]
            bmesh.ops.delete(b, geom=[f for f in b.faces if (f[pg] == k) != keep], context="FACES")
            tmp = q.data if keep else bpy.data.meshes.new("ostalo")
            b.to_mesh(tmp)
            b.free()
            if not keep:
                for m in me.materials:
                    tmp.materials.append(m)
                rest = bpy.data.objects.new("ostalo", tmp)
                sc.collection.objects.link(rest)
        ob.hide_render = True
        part.hide_render = False
        part.data.uv_layers.active = part.data.uv_layers["peka"]
        for m in {m.name: m for m in part.data.materials}.values():
            nt = m.node_tree
            n = nt.nodes.get("peka") or nt.nodes.new("ShaderNodeTexImage")
            n.name = "peka"
            n.image = img
            nt.nodes.active = n
        bpy.ops.object.select_all(action="DESELECT")
        part.select_set(True)
        bpy.context.view_layer.objects.active = part
        say("pečem stranicu", k)
        kind = "maska-" if "maska" in A else "boja-" if "samo_boja" in A else ""
        if kind == "maska-":
            bpy.ops.object.bake(type="EMIT", margin=0, use_clear=True)
        elif kind:  # sama boja kamena, bez svjetla: iz nje se u peci_slike.py izdvoji i očisti svjetlo
            bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"}, margin=0, use_clear=True)
        else:
            bpy.ops.object.bake(type="COMBINED", pass_filter={"DIRECT", "INDIRECT", "DIFFUSE", "GLOSSY", "TRANSMISSION", "EMIT"}, margin=0, use_clear=True)
        a = np.empty(side * side * 4, "f4")
        img.pixels.foreach_get(a)
        np.save(out / f"{name}-{kind}{k}.npy", a.reshape(side, side, 4)[::-1].astype("f2"))
        bpy.data.objects.remove(rest)
        bpy.data.objects.remove(part)
        bpy.data.images.remove(img)
        say("stranica", k, "gotova")
