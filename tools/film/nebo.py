"""Samo nebo iz HDR snimka, okrenuto kao u film.py.  -- hdr izlaz.exr az_sunca az_pogleda sirina"""
import bpy, sys, math, numpy as np
hdrp, out, az, look, w = sys.argv[sys.argv.index("--") + 1:]; az, look = math.radians(float(az)), math.radians(float(look)); w = int(w)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
hdr = bpy.data.images.load(hdrp); W, H = hdr.size; px = np.empty(W * H * 4, "f4"); hdr.pixels.foreach_get(px); lum = px.reshape(H, W, 4)[..., :3].sum(-1); r, c = np.unravel_index(lum[H // 2:].argmax(), lum[H // 2:].shape); saz = c / W
wd = bpy.data.worlds.new("n"); sc.world = wd; wd.use_nodes = True; nt = wd.node_tree; nt.nodes.clear(); tc, mp, ev, bg, ou = [nt.nodes.new("ShaderNode" + x) for x in ("TexCoord", "Mapping", "TexEnvironment", "Background", "OutputWorld")]; ev.image = hdr
mp.inputs["Rotation"].default_value = (0, 0, (math.pi - (saz - .5) * 2 * math.pi) - (math.pi / 2 - az)); [nt.links.new(a, b) for a, b in ((tc.outputs[0], mp.inputs[0]), (mp.outputs[0], ev.inputs[0]), (ev.outputs[0], bg.inputs[0]), (bg.outputs[0], ou.inputs[0]))]
cam = bpy.data.objects.new("k", bpy.data.cameras.new("k")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = "PANO"; cam.data.panorama_type = "EQUIRECTANGULAR"; cam.rotation_euler = (math.pi / 2, 0, -look)
sc.render.engine = "CYCLES"; sc.cycles.samples = 4; sc.cycles.use_denoising = False; sc.render.resolution_x, sc.render.resolution_y = w, w // 2; sc.render.threads_mode = "FIXED"; sc.render.threads = 2
f = sc.render.image_settings; f.file_format = "OPEN_EXR"; f.color_depth = "16"; sc.render.filepath = out; bpy.ops.render.render(write_still=True)
