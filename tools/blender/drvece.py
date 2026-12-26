"""Slike drveca iz 8 uglova i 2 visine: boja+alfa, normala (u sistemu kamere) i zaklonjenost. drvece.py -- MODELI IZLAZ ime objekt px samples; MODELI je folder s Poly Havena ili flora.blend (tools/film/flora.py)"""
import bpy,sys,math,numpy as np
from mathutils import Vector
root,out,name,obj,px,spp=sys.argv[sys.argv.index('--')+1:]; px=int(px); spp=int(spp)
bpy.ops.wm.read_factory_settings(use_empty=True)
if root.endswith('.blend'):
    with bpy.data.libraries.load(root) as (src,dst): dst.objects=[obj]
    bpy.context.scene.collection.objects.link(dst.objects[0])
else: bpy.ops.import_scene.gltf(filepath=f"{root}/{name}/{name}.gltf")
for o in list(bpy.data.objects):
    if o.name!=obj: bpy.data.objects.remove(o)
o=bpy.data.objects[obj]; o.location=(0,0,0); bpy.context.view_layer.update()
co=np.empty(len(o.data.vertices)*3,'f4'); o.data.vertices.foreach_get('co',co); co=co.reshape(-1,3)
M=np.array(o.matrix_world); co=co@M[:3,:3].T
h=co[:,2].max(); 
top=co[co[:,2]>h*.35]; cx,cy=top[:,0].mean(),top[:,1].mean()
r=np.percentile(np.hypot(co[:,0]-cx,co[:,1]-cy),99.9)
size=max(h*1.02,2*r)*1.02
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=spp; sc.cycles.use_denoising=False; sc.cycles.max_bounces=0; sc.cycles.transparent_max_bounces=24
sc.render.film_transparent=True; sc.render.resolution_x=sc.render.resolution_y=px; sc.view_settings.view_transform='Raw'
w=bpy.data.worlds.new('w'); sc.world=w; w.light_settings.distance=h*.25
vl=sc.view_layers[0]; vl.use_pass_diffuse_color=True; vl.use_pass_normal=True; vl.use_pass_ambient_occlusion=True
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera=cam; cam.data.type='ORTHO'; cam.data.ortho_scale=size; cam.data.clip_end=1000
sc.render.image_settings.media_type='MULTI_LAYER_IMAGE'
sc.render.image_settings.file_format='OPEN_EXR_MULTILAYER'
sc.render.image_settings.color_depth='16'
for e,el in enumerate((6,42)):
    for a in range(8):
        t=2*math.pi*a/8; q=math.radians(el)
        d=Vector((math.cos(t)*math.cos(q),math.sin(t)*math.cos(q),math.sin(q)))
        c=Vector((cx,cy,h/2)); cam.location=c+d*60; cam.rotation_euler=d.to_track_quat('Z','Y').to_euler()
        sc.render.filepath=f"{out}/{obj}_{e}{a}.exr"; bpy.ops.render.render(write_still=True)
import json; json.dump(dict(h=float(h),r=float(r),size=float(size),cx=float(cx),cy=float(cy)),open(f"{out}/{obj}.json",'w'))
