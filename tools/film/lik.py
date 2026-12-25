"""Kralj kao providan lik: isti položaj oka kao u panorami sobe, prozirna pozadina.  blender -b kralj.blend -P lik.py -- izlaz.exr x,y,ugao spp niti
Ispisuje podatke za stranicu: smjer i širina kadra."""
import bpy, sys, math, json
from mathutils import Matrix, Vector
out, place, spp, th = sys.argv[sys.argv.index("--") + 1:]; x, y, g = map(float, place.split(",")); EYE = Vector((1.564, -.860, 1.62)); sc = bpy.context.scene
M = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(g), 4, "Z")
for o in sc.objects:
    if o.type == "MESH": o.matrix_world = M @ o.matrix_world
aim = Vector((x, y, 1.02)); d = aim - EYE; flat = Vector((d.x, d.y, 0)).normalized(); rt = Vector((flat.y, -flat.x, 0))
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.55, .50, .46, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .10
for p, e, s, c in ((aim - flat * 1.7 + rt * 1.5 + Vector((0, 0, 1.35)), 48, .9, (1, .80, .56)), (aim - rt * 2.0 - flat * .3 + Vector((0, 0, .5)), 26, 1.2, (1, .62, .34)), (aim + flat * 1.7 - rt * .5 + Vector((0, 0, 1.7)), 36, .9, (1, .86, .62)), (aim + flat * 1.2 + rt * 1.6 + Vector((0, 0, .9)), 34, .6, (.86, .90, 1))):
    l = bpy.data.objects.new("l", bpy.data.lights.new("l", "AREA")); l.data.energy = e; l.data.size = s; l.data.color = c; l.location = p; l.rotation_euler = (aim + Vector((0, 0, .1)) - p).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(l)
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; cam.location = EYE; cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler(); H = 1.24; half = H / d.length; cam.data.sensor_fit = "VERTICAL"; cam.data.angle_y = 2 * math.atan(half); cam.data.clip_start = .05
sc.render.resolution_x, sc.render.resolution_y = 768, 1152; sc.render.engine = "CYCLES"; sc.cycles.samples = int(spp); sc.cycles.use_denoising = True; sc.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"; sc.render.film_transparent = True; sc.render.threads_mode = "FIXED"; sc.render.threads = int(th)
f = sc.render.image_settings; f.file_format = "OPEN_EXR"; f.color_depth = "16"; f.color_mode = "RGBA"; sc.render.filepath = out; bpy.ops.render.render(write_still=True)
print("LIK", json.dumps(dict(az=math.degrees(math.atan2(d.x, d.y)), el=math.degrees(math.asin(d.z / d.length)), pola=half, odnos=768 / 1152, dalj=d.length)))
