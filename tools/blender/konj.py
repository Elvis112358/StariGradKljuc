"""Konj u stojećem stavu od kipa propetog konja (Poly Haven horse_statue_01, CC0). -- PH IZLAZ.blend"""
import bpy,sys,math,bmesh
import numpy as np
from mathutils import Vector,Matrix
SRC,OUT=sys.argv[sys.argv.index('--')+1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=SRC+'/horse_statue_01/horse_statue_01.gltf')
o=[o for o in bpy.context.scene.objects if o.type=='MESH'][0]; bpy.context.view_layer.objects.active=o; o.select_set(True)
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
px=lambda x,y,Y=0:Vector(((x-350)*.00033-.0041,Y,(350-y)*.00033+.11))
o.shape_key_clear()
bm=bmesh.new(); bm.from_mesh(o.data)
bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index==1],context='FACES'); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5)
bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.z<.0232],context='VERTS')
# rep: sve iza stražnjice i vitica uz lijevu nogu
edge=[(398,557),(430,554),(465,543),(484,503),(510,497),(545,493),(570,474),(615,432)]
def tail(v):
    x=(v.x+.0041)/.00033+350; y=350-(v.z-.11)/.00033
    if y<398: return False
    if v.y<-.0275 and y>470: return True
    for (y0,x0),(y1,x1) in zip(edge,edge[1:]):
        if y<=y1: return x>x0+(x1-x0)*(y-y0)/(y1-y0)
    return x>432
bmesh.ops.delete(bm,geom=[v for v in bm.verts if tail(v.co)],context='VERTS')
seen=set(); best=[]
for v in bm.verts:
    if v in seen: continue
    st=[v]; seen.add(v); comp=[]
    while st:
        q=st.pop(); comp.append(q)
        for e in q.link_edges:
            w=e.other_vert(q)
            if w not in seen: seen.add(w); st.append(w)
    if len(comp)>len(best): best=comp
keep=set(best); print('ostaje',len(keep),'od',len(bm.verts)); bmesh.ops.delete(bm,geom=[v for v in bm.verts if v not in keep],context='VERTS')
# griva se spusti na greben vrata
crest=[px(*p) for p in ((205,112),(224,96),(250,86),(280,80),(306,88),(330,112),(350,150),(364,190),(374,228),(380,262))]
for v in bm.verts:
    p=Vector((v.co.x,0,v.co.z)); bd=1e9
    for i in range(len(crest)-1):
        s,e=crest[i],crest[i+1]; d=e-s; t=max(0,min(1,(p-s).dot(d)/d.length_squared)); q=s+d*t; m=(p-q).length
        if m<bd: bd=m; side=(p-q).dot(Vector((-d.z,0,d.x)).normalized()*-1); Q=q
    nd=side
    up=(p-Q)
    # s vanjske strane linije
    if bd<.035 and v.co.z>.137 and nd<0 and bd>.0002:
        k=1/(1+bd/.0016); v.co=Vector((Q.x+up.x*k*.4,v.co.y*(.35 if bd>.004 else .7),Q.z+up.z*k*.4))
bmesh.ops.holes_fill(bm,edges=[e for e in bm.edges if e.is_boundary],sides=400)
bm.to_mesh(o.data); bm.free(); o.data.materials.clear()
def mod(kind,**k):
    m=o.modifiers.new('m',kind); [setattr(m,a,v) for a,v in k.items()]; bpy.ops.object.modifier_apply(modifier='m')
mod('REMESH',mode='VOXEL',voxel_size=.00085); mod('SMOOTH',factor=.5,iterations=5)
# okret da trup bude vodoravan
R=Matrix.Scale(12.8,4)@Matrix.Rotation(math.radians(-29),4,'Y') # u malom mjerilu Blender ne izračuna težine
o.data.transform(R)
r=lambda x,y,Y=0:(R@px(x,y,Y))
J=dict(sac=r(505,365),mid=r(440,315),wit=r(360,265),nb=r(322,215),nm=r(312,150),poll=r(282,95),nose=r(195,163),
 shA=r(325,262,-.013),elA=r(286,304,-.017),knA=r(188,256,-.020),feA=r(150,345,-.021),hoA=r(158,385,-.020),
 shB=r(325,250,.012),elB=r(287,303,.013),knB=r(200,226,.014),feB=r(128,266,.011),hoB=r(116,314,.009),
 hiA=r(515,400,-.014),stA=r(412,428,-.017),hkA=r(482,520,-.020),frA=r(400,592,-.018),htA=r(368,612,-.018),
 hiB=r(515,400,.012),stB=r(410,430,.012),hkB=r(432,512,.013),frB=r(352,582,.014),htB=r(330,612,.014))
arm=bpy.data.objects.new('a',bpy.data.armatures.new('a')); bpy.context.scene.collection.objects.link(arm); bpy.context.view_layer.objects.active=arm; bpy.ops.object.mode_set(mode='EDIT')
B=[('spine1','sac','mid',None),('spine2','mid','wit','spine1'),('neck1','wit','nb','spine2'),('neck2','nb','nm','neck1'),('neck3','nm','poll','neck2'),('head','poll','nose','neck3')]
for s in 'AB': B+=[('arm'+s,'sh'+s,'el'+s,'spine2'),('fore'+s,'el'+s,'kn'+s,'arm'+s),('can'+s,'kn'+s,'fe'+s,'fore'+s),('pas'+s,'fe'+s,'ho'+s,'can'+s),
   ('pel'+s,'sac','hi'+s,'spine1'),('thi'+s,'hi'+s,'st'+s,'pel'+s),('gas'+s,'st'+s,'hk'+s,'thi'+s),('hcan'+s,'hk'+s,'fr'+s,'gas'+s),('hpas'+s,'fr'+s,'ht'+s,'hcan'+s)]
for nm,h,t,p in B:
    e=arm.data.edit_bones.new(nm); e.head=J[h]; e.tail=J[t]; e.parent=arm.data.edit_bones[p] if p else None
bpy.ops.object.mode_set(mode='OBJECT'); 
RAD=dict(spine1=.25,spine2=.27,neck1=.20,neck2=.13,neck3=.10,head=.085,arm=.10,fore=.052,can=.032,pas=.036,thi=.135,gas=.062,hcan=.036,hpas=.04)
V=np.array([v.co for v in o.data.vertices]); names=[n for n,*_ in B if not n.startswith('pel')]; dist=[]
for nm,h,t,p in B:
    if nm.startswith('pel'): continue
    h,t=np.array(J[h]),np.array(J[t]); d=t-h; u=np.clip(((V-h)@d)/(d@d),0,1); q=np.linalg.norm(V-h-u[:,None]*d,axis=1); key=nm[:-1] if nm[-1] in 'AB' else nm
    dist.append(q/RAD[key]+(((V[:,1]>0) if nm[-1]=='A' else (V[:,1]<0))*50 if nm[-1] in 'AB' else 0))
W=np.eye(len(names))[np.argmin(np.array(dist),0)]
E=np.array([e.vertices for e in o.data.edges]); deg=np.bincount(E.ravel(),minlength=len(V))[:,None]
for it in range(70):
    N=np.zeros_like(W)
    for k in range(W.shape[1]): N[:,k]=np.bincount(E[:,0],W[E[:,1],k],len(V))+np.bincount(E[:,1],W[E[:,0],k],len(V))
    W=.3*W+.7*N/deg
W/=W.sum(1,keepdims=True)
for k,nm in enumerate(names):
    g=o.vertex_groups.new(name=nm)
    for i in np.flatnonzero(W[:,k]>.004): g.add([int(i)],float(W[i,k]),'REPLACE')
m=o.modifiers.new('a','ARMATURE'); m.object=arm
o.modifiers[0].use_deform_preserve_volume=True
# smjer svake kosti u stojećem stavu: x naprijed je negativan; y je razmak nogu
D=dict(spine1=(-1,0,.02),spine2=(-1,0,.06),head=(-.60,0,-.80))
for s,k in (('A',-1),('B',1)):
    f=.03 if s=='A' else -.05
    D.update({'arm'+s:(.30,0,-.95),'fore'+s:(-.02+f,k*.02,-1),'can'+s:(.02+f,0,-1),'pas'+s:(-.55,0,-.83),'thi'+s:(-.42,k*.10,-.90),'gas'+s:(.52+f*2,0,-.85),'hcan'+s:(-.05-f,0,-1),'hpas'+s:(-.55,0,-.83)})
bpy.context.view_layer.objects.active=arm
for b in arm.data.bones: b.inherit_scale='NONE'
def stand(grow):
    for nm,*_ in B:
        pb=arm.pose.bones[nm]; pb.matrix_basis=Matrix(); bpy.context.view_layer.update()
        if nm.startswith('arm') or nm not in D: continue
        M=pb.matrix.copy(); R3=M.to_3x3().normalized(); q=(R3@Vector((0,1,0))).rotation_difference(Vector(D[nm]).normalized())
        k=grow.get(nm[-1]+('f' if nm[:-1] in('fore','can') else 'h'),1) if nm[:-1] in('fore','can','gas','hcan') else 1
        pb.matrix=Matrix.Translation(M.translation)@(q.to_matrix()@R3).to_4x4()@Matrix.Diagonal((1,k,1,1))
    bpy.context.view_layer.update()
    return {s+f:arm.pose.bones[(('pas' if f=='f' else 'hpas')+s)].tail.z for s in 'AB' for f in 'fh'}
grow={k:1. for k in ('Af','Ah','Bf','Bh')}
z=stand(grow); floor=sum(z.values())/4-.02; print(z)
for _ in range(4):
    for k in z: grow[k]*=1+(z[k]-floor)/.72
    z=stand(grow)
print({k:round(v,3) for k,v in grow.items()},z)
joints={n:arm.pose.bones[n].head.copy() for n,*_ in B}|{n+'_t':arm.pose.bones[n].tail.copy() for n,*_ in B}
bpy.context.view_layer.objects.active=o; arm.select_set(False)
m=o.modifiers.new('cs','CORRECTIVE_SMOOTH'); m.factor=.6; m.iterations=12; m.use_only_smooth=True
for mm in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=mm.name)
o.parent=None

# Po jedna prednja i zadnja noga ispale su čiste: druga se zamijeni njenim odrazom.
bm=bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); ix={n:i for i,n in enumerate(names)}
legs=[('A','B',('fore','can','pas'),-.07),('B','A',('gas','hcan','hpas'),.09)]; drop=set(); new=[]
for good,bad,ks,dx in legs:
    w=sum(W[:,ix[k+good]] for k in ks); u=sum(W[:,ix[k+bad]] for k in ks)
    drop|={i for i in range(len(W)) if u[i]>(.45 if bad=='B' else .6)}
    fs=[[(v.co.x+dx*min(1,max(0,(w[v.index]-.3)*2)),-v.co.y,v.co.z) for v in reversed(f.verts)]+[tuple(v.index for v in reversed(f.verts))] for f in bm.faces if all(w[v.index]>.22 for v in f.verts)]
    new.append(fs)
bmesh.ops.delete(bm,geom=[bm.verts[i] for i in drop],context='VERTS')
for fs in new:
    m={}
    for f in fs:
        for c,i in zip(f[:-1],f[-1]):
            if i not in m: m[i]=bm.verts.new(c)
        bm.faces.new([m[i] for i in f[-1]])
bmesh.ops.holes_fill(bm,edges=[e for e in bm.edges if e.is_boundary],sides=0); bm.to_mesh(o.data); bm.free()
mod('REMESH',mode='VOXEL',voxel_size=.0105); mod('SMOOTH',factor=.5,iterations=4)
q=np.array([v.co for v in o.data.vertices]); feet=q[:,2].min(); wz=joints['spine2_t'].z-feet; s=1.45/ (wz+.15); print('mjera',s,(q.max(0)-q.min(0))*s)
T=Matrix.Scale(s,4)@Matrix.Translation((-joints['spine2'].x,0,-feet)); o.data.transform(T)

g=o.vertex_groups.new(name='spoj')
for v in o.data.vertices:
    x,y,z=v.co
    if (x>.55 and .58<z<1.08) or (x<-.02 and x>-.55 and .70<z<1.0): g.add([v.index],min(1,(z-.55)*6,(1.12-z)*8),'REPLACE')
mod('SMOOTH',factor=.6,iterations=45,vertex_group='spoj')
o['zglob']={k:list(T@v) for k,v in joints.items()}
o.name='konj'; [bpy.data.objects.remove(x) for x in list(bpy.data.objects) if x is not o]
mod('DECIMATE',ratio=15000/len(o.data.polygons)/2); print('trouglova',len(o.data.polygons)); bpy.ops.object.shade_smooth(); bpy.ops.wm.save_as_mainfile(filepath=OUT)
