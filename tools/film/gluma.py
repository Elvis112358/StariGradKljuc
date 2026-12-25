"""Pokret koji se ponavlja, na jednom mjestu snimka: film.py ga zove s gluma=<folder s ime.blend i ime.npz> i kadar= oko lika.
Prvo se nacrta mjesto bez lika, pa isti kadar s likom, sliku po sliku. slojevi_glume.py od toga pravi jednu sliku za stranicu."""
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector


def dress(o):
    """Boja po vrhu množi sliku tkanja, kao kod ostalih likova u film.py."""
    m = o.data.materials[0]
    if m.get("gluma"):
        return
    m["gluma"] = 1
    nt, base = m.node_tree, m.name.split(".")[0]
    b = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED")
    link = b.inputs["Base Color"].links
    src = link[0].from_socket if link else None
    vc, mx = nt.nodes.new("ShaderNodeVertexColor"), nt.nodes.new("ShaderNodeMix")
    vc.layer_name, mx.data_type, mx.blend_type = "Col", "RGBA", "MULTIPLY"
    mx.inputs[0].default_value, mx.inputs[7].default_value = 1, (1, 1, 1, 1)
    nt.links.new(vc.outputs[0], mx.inputs[6])
    if src:
        nt.links.new(src, mx.inputs[7])
    nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    if any(x.type == "NORMAL_MAP" for x in nt.nodes):
        uv, mp = nt.nodes.new("ShaderNodeUVMap"), nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (64, 64, 64)
        nt.links.new(uv.outputs[0], mp.inputs[0])
        for x in nt.nodes:
            if x.type == "TEX_IMAGE":
                nt.links.new(mp.outputs[0], x.inputs[0])
    if base.startswith("koza") and base != "kozac":
        b.inputs["Subsurface Weight"].default_value, b.inputs["Subsurface Scale"].default_value = .35, 1
        b.inputs["Subsurface Radius"].default_value, b.inputs["Roughness"].default_value = (.012, .005, .003), .48
    if base in ("vuna", "lan"):
        b.inputs["Sheen Weight"].default_value, b.inputs["Sheen Roughness"].default_value = .35, .5


def run(A, S, ground, say):
    """gluma=folder/ime  mjesto=istok,sjever  prema=istok,sjever  slike=od:do:korak"""
    path = Path(S) / A["gluma"]
    q = np.load(f"{path}.npz")
    with bpy.data.libraries.load(f"{path}.blend") as (a, b):
        b.objects = [n for n in a.objects if n.startswith(path.name + "_")]
    obs = [o for o in b.objects if o]
    e, n = map(float, A["mjesto"].split(","))
    te, tn = map(float, A["prema"].split(","))
    place = Matrix.Translation((e, n, float(ground(e, n)))) @ Matrix.Rotation(math.atan2(tn - n, te - e) + math.pi / 2, 4, "Z")
    rest = {}
    for o in obs:
        bpy.context.scene.collection.objects.link(o)
        o.matrix_world, o.pass_index = place, 9  # 9: samo ovaj lik; pano.py ga čita kao i ostale ljude
        dress(o)
        c = np.empty(len(o.data.vertices) * 3, "f4")
        o.data.vertices.foreach_get("co", c)
        rest[o.name] = np.c_[c.reshape(-1, 3), np.ones(len(o.data.vertices))]
    # potplati na tlo: najniža tačka prve slike
    kost, w, M = q["kost"], q["tezina"], q["M"]

    def pose(f):
        low = 9.
        for o in obs:
            at = o["od"]
            k = slice(at, at + len(o.data.vertices))
            v = np.einsum("nij,nj->ni", (M[f][kost[k]] * w[k][:, :, None, None]).sum(1), rest[o.name])
            low = min(low, v[:, 2].min())
            o.data.vertices.foreach_set("co", v.astype("f4").ravel())
            o.data.update()
        return low
    low = pose(0)
    for o in obs:
        o.matrix_world = Matrix.Translation(Vector((0, 0, -low - .01))) @ place
    sc = bpy.context.scene
    sc.render.use_persistent_data = True
    sc.cycles.seed, sc.cycles.use_animated_seed = 7, False
    out = A["izlaz"]
    first, last, step = map(int, A.get("slike", f"0:{len(M)}:1").split(":"))
    if "samo" not in A:
        for o in obs:
            o.hide_render = True
        sc.render.filepath = f"{out}-prazno.exr"
        bpy.ops.render.render(write_still=True)
        say("mjesto bez lika")
        for o in obs:
            o.hide_render = False
    for f in range(first, last, step):
        pose(f)
        sc.render.filepath = f"{out}-{f:03d}.exr"
        bpy.ops.render.render(write_still=True)
        say("slika", f)
