"""Čovjek koji grije ruke uz logorsku vatru, u pokretu koji se ponavlja, za snimak Logora (tools/film/gluma.py).

  blender -b -P tools/blender/grije.py -- <ph/model> <mpfb/sys> <slike> <konj.blend> <izlazni folder>

Ostaje grije.blend (obučen lik, pun broj tačaka) i grije.npz (kosti za svaku sliku pokreta). Lik i pokret su zamišljeni."""
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent.parent)]
import hod  # noqa: E402
import ljudi  # noqa: E402
import selo  # noqa: E402
from hod import coords  # noqa: E402
from narod import arm, leg  # noqa: E402

ljudi.ribbons = hod.hair  # puna kosa: ovaj lik se crta kao i ostali u snimku
FRAMES, SECONDS = 96, 8.
LOOK = dict(age=.66, koza="koza2", kosa=0x4b3626, duzina=.10, brada=.03, height=.55, muscle=.6, weight=.56)
WEAR = dict(prsluk=0x8a4a1e, hlace=0x33402c, carape=0x9a8a6c, tkanina="vuna", sirina=.03, rukav=.6, trake=0, skut=-.06, porub=0x3a2415, kapa=0x2a2320, nagib=8)
CURLS = [("L", (14, 18, 22, 26)), ("R", (14, 18, 22, 26))]


def smooth(x, a, b):
    t = min(1., max(0., (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def warm(p):
    """Drži dlanove prema vatri, protrlja ruke, pa ih opet otvori; usput prebaci težinu i pogleda ka kotlu."""
    a = 2 * math.pi * p
    rub = smooth(p, .52, .60) * (1 - smooth(p, .84, .93))
    s, slow = math.sin(a), math.sin(a + .8)
    go = math.sin(2 * math.pi * 14 * p) * rub  # 14 cijelih zamaha u krugu, pa se kraj spaja s početkom
    near = .5 + .5 * math.sin(a - .9)  # nagne se malo bliže, pa nazad
    out, turn = [], []
    for side, x in (("L", 1), ("R", -1)):
        k = go * x
        up = tuple(u + (v - u) * rub for u, v in zip((x * .20, -.50 - .10 * near, -.84), (x * .22, -.42 - .13 * k, -.88)))
        low = tuple(u + (v - u) * rub for u, v in zip((x * -.02, -.97, .05 + .07 * math.sin(a * 2 + x)), (x * -.92, -.80, .16 + .02 * k)))
        hand = tuple(u + (v - u) * rub for u, v in zip((x * -.05, -.86, .42 + .10 * math.sin(a * 2 + x)), (x * -.30, -.94, .14)))
        out += [*arm(side, up, low), (f"wrist.{side}", hand)]
        turn.append((f"wrist.{side}", "Y", x * 78 * rub))
    feet = [*leg("L", (.13 + .03 * s, -.07, -1), (.06 + .03 * s, .07, -1)), *leg("R", (-.15 + .03 * s, .02, -1), (-.09 + .03 * s, .13, -1))]
    bow = .17 + .07 * near
    look = smooth(p, .10, .20) * (1 - smooth(p, .34, .46))
    return ([*feet, ("spine03", (-.035 * s, -bow, 1)), ("neck01", (.01 * slow, -bow - .20 + .10 * look, 1)), *out], [("neck01", (0, 0, 1), 24 * look + 3 * slow), ("spine02", (0, 0, 1), 3 * slow), *turn])


def main():
    out = Path(selo.OUT)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    bind = warm(.02)
    obs, bones = ljudi.man("grije", LOOK, (*bind, CURLS), WEAR, 17)
    V = [coords(o).copy() for o in obs]
    names = [o.data.materials[0].name.split(".")[0] for o in obs]
    shoulder, knee = bones["upperarm01.L"].z, bones["lowerleg01.L"].z
    G = np.concatenate([np.full(len(v), int(n != "lan" and (v[:, 2].max() < shoulder - .12 or v[:, 2].min() < knee))) for v, n in zip(V, names)])  # manžete prate ruku, hlače i pojas ne
    P = np.concatenate(V)
    for side in "LR":  # komadić hlača koji je u početnom stavu bio uz šaku ide sa šakom
        G[np.linalg.norm(P - np.array(bones["wrist." + side]), axis=1) < .16] = 0
    kost, _, top, sw = hod.weights(P, G, np.zeros(len(G), bool))
    inv = {k: np.linalg.inv(hod.TAKE["bone"][k]) for k in kost}
    before = set(bpy.data.objects)
    rig = hod.skeleton(LOOK, kost)
    M = np.zeros((FRAMES, len(kost), 3, 4), "f4")
    for f in range(FRAMES):
        for pb in rig.pose.bones:
            pb.matrix_basis = Matrix()
        hod.pose_rig(rig, *warm(f / FRAMES), CURLS)
        for i, k in enumerate(kost):
            M[f, i] = (np.array(rig.matrix_world @ rig.pose.bones[k].matrix) @ inv[k])[:3]
    for o in set(bpy.data.objects) - before:
        bpy.data.objects.remove(o)
    at = 0
    for o, v, name in zip(obs, V, names):
        for a in list(o.data.attributes):
            if a.name == "rest":
                o.data.attributes.remove(a)
        o.data.uv_layers[0].name = "UVMap"
        while len(o.data.uv_layers) > 1:
            o.data.uv_layers.remove(o.data.uv_layers[-1])
        o.data.materials[0] = bpy.data.materials.get(name) or o.data.materials[0]
        o.vertex_groups.clear()
        if (Path(selo.IMG) / f"{name}_n.png").exists():  # isti zapis UV-a kao u selo.py
            q = o.data.uv_layers[0].data
            u = np.empty(len(q) * 2, "f4")
            q.foreach_get("uv", u)
            q.foreach_set("uv", np.clip(u / 64 + .5, 0, 1))
        o.name = o.data.name = f"grije_{at}_{name}"
        o["od"] = at
        at += len(v)
    for name in set(names):
        selo.dress(name)
    np.savez_compressed(out / "grije.npz", kost=top.astype("u1"), tezina=sw.astype("f4"), M=M, trajanje=SECONDS)
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "grije.blend"), compress=True)
    print("GOTOVO grije", at, "tacaka", {n: names.count(n) for n in set(names)}, "saka", [tuple(round(c, 2) for c in bones["finger3-1." + s]) for s in "LR"])


main()
