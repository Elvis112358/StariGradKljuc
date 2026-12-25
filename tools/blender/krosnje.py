"""Bezsavna plocica krosanja odozgo (boja, normala, zaklonjenost, visina). -- MODELI IZLAZ vrsta"""
import bpy,sys,math,random
from mathutils import Matrix
root,out,kind=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
SETS={'lisce':[('tree_small_02',['tree_small_02_LOD0'],(12,17)),('island_tree_01',['island_tree_01_LOD0'],(11,15))],'cetina':[('fir_sapling_medium',['fir_sapling_medium_a_LOD0','fir_sapling_medium_b_LOD0'],(15,23))]}
src=[]
for n,objs,hs in SETS[kind]:
    bpy.ops.import_scene.gltf(filepath=f"{root}/{n}/{n}.gltf")
    for o in list(bpy.context.selected_objects):
        if o.name in objs: src.append((o.data,hs,o.dimensions.z)); 
        bpy.data.objects.remove(o)
T=48.0; r=random.Random(5); sc=bpy.context.scene
gap=5.6 if kind=='lisce' else 4.3; n=round(T/gap); 
for i in range(n):
    for j in range(n):
        x=(i+.5+r.uniform(-.38,.38)+(j%2)*.5)*T/n; y=(j+.5+r.uniform(-.38,.38))*T/n
        d,hs,h0=r.choice(src); h=r.uniform(*hs); s=h/h0; w=s*(r.uniform(1.0,1.3)); a=r.uniform(0,6.28)
        for dx in(-T,0,T):
            for dy in(-T,0,T):
                X,Y=x+dx,y+dy
                if -7<X<T+7 and -7<Y<T+7:
                    o=bpy.data.objects.new('t',d); sc.collection.objects.link(o); o.matrix_world=Matrix.Translation((X,Y,0))@Matrix.Rotation(a,4,'Z')@Matrix.Diagonal((w,w,s,1))
sc.render.engine='CYCLES'; sc.cycles.samples=24; sc.cycles.use_denoising=False; sc.cycles.max_bounces=0; sc.cycles.transparent_max_bounces=20
sc.render.film_transparent=True; sc.render.resolution_x=sc.render.resolution_y=1024
w=bpy.data.worlds.new('w'); sc.world=w; w.light_settings.distance=7
vl=sc.view_layers[0]; vl.use_pass_diffuse_color=True; vl.use_pass_normal=True; vl.use_pass_ambient_occlusion=True; vl.use_pass_position=True
c=bpy.data.objects.new('c',bpy.data.cameras.new('c')); sc.collection.objects.link(c); sc.camera=c; c.data.type='ORTHO'; c.data.ortho_scale=T; c.location=(T/2,T/2,60)
f=sc.render.image_settings; f.media_type='MULTI_LAYER_IMAGE'; f.file_format='OPEN_EXR_MULTILAYER'; f.color_depth='16'
sc.render.filepath=f"{out}/krosnje_{kind}.exr"; bpy.ops.render.render(write_still=True)
