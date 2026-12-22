"""Zlatni ljiljan za timeline, prema ljiljanu s našeg crteža grba Kotromanića.
blender --background --factory-startup --python tools/ljiljan.py -- izlaz.png
Svaki dio je zasebno iskovan: visina raste od ruba prema sredini, pa se na hrptu lomi svjetlo."""
import bpy, sys, math
import numpy as np

N = 760; X0, X1, Y0, Y1 = -.82, .82, -.74, 1.08

def curve(points, steps=14):
    """Tačke (x, y) i oštri vrhovi (x, y, 1); između vrhova glatka kriva."""
    p = [np.array(q[:2], float) for q in points]; sharp = [len(q) > 2 for q in points]; n = len(p); out = []
    for i in range(n):
        a, b = p[i], p[(i + 1) % n]
        ta = (b - a) if sharp[i] else (b - p[i - 1]) / 2
        tb = (b - a) if sharp[(i + 1) % n] else (p[(i + 2) % n] - a) / 2
        for k in range(steps):
            t = k / steps; out.append((2*t**3 - 3*t*t + 1)*a + (t**3 - 2*t*t + t)*ta + (-2*t**3 + 3*t*t)*b + (t**3 - t*t)*tb)
    return np.array(out)

flip = lambda q: [(-a[0], *a[1:]) for a in q][::-1]
petal = [(0, 1.04, 1), (.115, .80), (.2, .55), (.19, .33), (.125, .12), (.085, -.12, 1), (-.085, -.12, 1), (-.125, .12), (-.19, .33), (-.2, .55), (-.115, .80)]
side = [(.10, -.12, 1), (.15, .12), (.235, .36), (.37, .52), (.54, .555), (.69, .47), (.765, .31), (.74, .14), (.64, .01, 1), (.625, .12), (.60, .22), (.52, .285), (.42, .25), (.345, .13), (.27, -.12, 1)]
tail = [(-.075, -.2, 1), (.075, -.2, 1), (.105, -.34), (.07, -.49), (0, -.70, 1), (-.07, -.49), (-.105, -.34)]
foot = [(.075, -.2, 1), (.13, -.31), (.23, -.375), (.34, -.36), (.455, -.255, 1), (.43, -.40), (.32, -.50), (.20, -.485), (.115, -.40), (.05, -.2, 1)]
band = [(-.32, -.215, 1), (-.345, -.155), (-.32, -.095, 1), (.32, -.095, 1), (.345, -.155), (.32, -.215, 1)]
parts = [(petal, .02, 1.0), (side, 0, .95), (flip(side), 0, .95), (tail, .01, 1.0), (foot, 0, .95), (flip(foot), 0, .95), (band, .075, .8)]

gx, gy = np.meshgrid(np.linspace(X0, X1, N), np.linspace(Y0, Y1, int(N*(Y1-Y0)/(X1-X0)))); P = np.stack([gx.ravel(), gy.ravel()], 1)
H = np.full(len(P), -1.0)
for pts, lift, gain in parts:
    c = curve(pts); a, b = c, np.roll(c, -1, 0); lo, hi = c.min(0), c.max(0)
    near = np.where(((P >= lo) & (P <= hi)).all(1))[0]; q = P[near]; d2 = np.full(len(q), 9.0); inside = np.zeros(len(q), bool)
    for s, e in zip(a, b):
        v = e - s; L = v @ v
        if L < 1e-12: continue
        t = np.clip((q - s) @ v / L, 0, 1); r = q - s - t[:, None]*v; d2 = np.minimum(d2, (r*r).sum(1))
        up = (s[1] > q[:, 1]) != (e[1] > q[:, 1])
        if s[1] != e[1]: inside ^= up & (q[:, 0] < v[0]*(q[:, 1]-s[1])/v[1] + s[0])
    d = np.sqrt(d2[inside]); h = lift + gain*(np.sqrt(np.clip(1-(1-np.clip(d/.035, 0, 1))**2, 0, 1))*.035 + .62*d)
    k = near[inside]; H[k] = np.maximum(H[k], h)
rows, cols = gx.shape; mask = H.reshape(rows, cols) >= 0; Z = np.where(mask, H.reshape(rows, cols), 0)
for _ in range(3): # rub alata nije savršeno oštar
    w = np.pad(mask.astype(float), 1); z = np.pad(Z*mask, 1); s = sum(z[1+i:rows+1+i, 1+j:cols+1+j] for i in (-1, 0, 1) for j in (-1, 0, 1)); c = sum(w[1+i:rows+1+i, 1+j:cols+1+j] for i in (-1, 0, 1) for j in (-1, 0, 1)); Z = np.where(mask, s/np.maximum(c, 1), 0)

bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
ids = np.full(mask.size, -1); ids[mask.ravel()] = np.arange(mask.sum()); g = ids.reshape(rows, cols)
v = np.stack([gx[mask], gy[mask], Z[mask]], 1); f = np.stack([g[:-1, :-1], g[:-1, 1:], g[1:, 1:], g[1:, :-1]], -1).reshape(-1, 4); f = f[(f >= 0).all(1)]
me = bpy.data.meshes.new('ljiljan'); me.from_pydata(v.tolist(), [], f.tolist()); me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); me.update()
ob = bpy.data.objects.new('ljiljan', me); sc = bpy.context.scene; sc.collection.objects.link(ob)

m = bpy.data.materials.new('zlato'); m.use_nodes = True; nt = m.node_tree; p = nt.nodes['Principled BSDF']
p.inputs['Base Color'].default_value = (1, .60, .17, 1); p.inputs['Metallic'].default_value = 1; p.inputs['Roughness'].default_value = .3
no = nt.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 9; bu = nt.nodes.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = .16; bu.inputs['Distance'].default_value = .05
nt.links.new(no.outputs['Fac'], bu.inputs['Height']); nt.links.new(bu.outputs['Normal'], p.inputs['Normal']); me.materials.append(m)

def light(x, y, z, size, power, color):
    l = bpy.data.lights.new('s', 'AREA'); l.size = size; l.energy = power; l.color = color; o = bpy.data.objects.new('s', l); o.location = (x, y, z)
    d = -o.location; o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o)
light(-2.2, 2.4, 2.2, 1.8, 170, (1, .93, .80)); light(2.6, .3, 1.3, 1.2, 45, (1, .72, .42)); light(0, -.2, 5, 3, 55, (1, .9, .72))
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.16, .10, .05, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1; sc.world = w
cam = bpy.data.cameras.new('k'); cam.type = 'ORTHO'; cam.ortho_scale = 1.9; co = bpy.data.objects.new('k', cam); co.location = (0, .17, 5); sc.collection.objects.link(co); sc.camera = co
sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.cycles.use_denoising = True; sc.render.film_transparent = True
sc.render.resolution_x = 440; sc.render.resolution_y = 512; sc.view_settings.view_transform = 'Standard'
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.filepath = sys.argv[sys.argv.index('--')+1]
bpy.ops.render.render(write_still=True)
