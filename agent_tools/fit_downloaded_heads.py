"""Blender 4.3 -b -P agent_tools/fit_downloaded_heads.py -- [cache|quick|subset 0 1].
Use cache first with the eight credited GLBs in Downloads. Local preview only.
"""
from pathlib import Path
import bpy,sys,os,json,struct
import numpy as np
from mathutils import Vector as V, Matrix
from math import sin,cos,pi,radians
from bl_ext.user_default.io_pdx_mesh.pdx_blender import blender_import_export as io
root=Path(__file__).resolve().parents[1]
out=root/'agent_tools/output/fitted_heads'
out.mkdir(parents=True,exist_ok=True)
units=root/'gfx/models/units'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
link=sc.collection.objects.link
bpy.context.preferences.filepaths.save_version=0
files=['female_elf_head','realsitic_monkey','mantis_religiosa_-_ct_scan','red_panda','capybara','mallard_duck_-_male','rat','peregrine_falcon_falco_peregrinus']
names=['Haranian','Macaquian','Hiveform','Red panda','Kapy','Platypus','Mole','Bird']
def coords(d):
    v=np.empty(len(d.vertices)*3,np.float32)
    d.vertices.foreach_get('co',v)
    return v.reshape(-1,3)
credits=(root/'agent_configuration/mechanics/fitted_head_credits.txt').read_bytes()
(out/'Credits.txt').write_bytes(credits)
def cache():
    for i,f in enumerate(files):
        path=Path.home()/'Downloads'/(f+'.glb')
        with path.open('rb') as h:
            h.seek(12)
            length,kind=struct.unpack('<II',h.read(8))
            info=json.loads(h.read(length))['asset']['extras']
            assert info['license'].startswith('CC-BY-4.0') and info['source'] in credits.decode('utf8')
        before=set(sc.objects)
        bpy.ops.import_scene.gltf(filepath=str(path),import_pack_images=True)
        sc.frame_set(1)
        graph=bpy.context.evaluated_depsgraph_get()
        src=set(sc.objects)-before
        parts=[]
        for o in sorted(src,key=lambda o:o.name):
            if o.type!='MESH':continue
            d=bpy.data.meshes.new_from_object(o.evaluated_get(graph),depsgraph=graph)
            d.transform(o.matrix_world)
            if len(d.materials):parts.append(d)
        p=np.vstack([coords(d) for d in parts])
        size=np.ptp(p,0).max()
        offset=(p.min(0)+p.max(0))/2
        for j,d in enumerate(parts):
            d.transform(Matrix.Scale(100/size,4)@Matrix.Translation(-V(offset)))
            o=bpy.data.objects.new(f'src{i}_{j:02}',d)
            link(o)
            p=coords(d)
            print('PART',o.name,d.materials[0].name,len(p),p.min(0).round(2),p.max(0).round(2))

        for o in src:bpy.data.objects.remove(o,do_unlink=True)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'sources.blend'))
if 'cache' in sys.argv:
    cache()
    sys.exit(0)

io.import_meshfile(str(units/'infantry_procione/lok_infantry_procione.mesh'),join_materials=False)
import os
game=Path(os.environ.get("HOI4_ROOT","C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV"))
rig=sc.objects['io_pdx_rig']
io.import_animfile(str(game/'gfx/models/units/GER_infantry_idle_mg.anim'))
sc.frame_set(1)
link=sc.collection.objects.link
mats={}
def paint(c):
    if c in mats:return mats[c]
    m=mats[c]=bpy.data.materials.new(c)
    m.use_nodes=True
    t=m.node_tree
    b=t.nodes.get('Principled BSDF')
    if c.endswith('.dds'):
        tex=t.nodes.new('ShaderNodeTexImage')
        tex.image=bpy.data.images.load(str(next(units.glob('*/'+c))))
        t.links.new(tex.outputs[0],b.inputs[0])
    else:
        m.diffuse_color=[(v/255)**2.2 for v in bytes.fromhex(c)]+[1]
        b.inputs[0].default_value=m.diffuse_color
    b.inputs['Roughness'].default_value=.21 if c in ('131119','ae3267') else .68
    return m

for obj in list(sc.objects):
    if obj.name.startswith('procione_0'):bpy.data.objects.remove(obj,do_unlink=True)
for nm,c in [('2-000','lok_generic_infantry_diffuse.dds'),('1-000','lok_axolin_helmet_rail.dds'),('1-001','lok_sobaki_infantry_diffuse.dds')]:
    sc.objects['procione_'+nm].data.materials[0]=paint(c)
helm=[o for o in sc.objects if o.name.startswith('procione_1')]
black='131119'
cream='f5e6ca'
def pt(x,y,z):return V((s*x,-y,z+6.46))
def mesh(c,verts,faces):
    d=bpy.data.meshes.new(name)
    d.from_pydata(verts,[],faces)
    d.update()
    o=bpy.data.objects.new(name,d)
    col.objects.link(o)
    d.materials.append(paint(c))
    for f in d.polygons:f.use_smooth=True
    o.vertex_groups.new(name=bone).add(range(len(verts)),1,'REPLACE')
    o.modifiers.new('Infantry','ARMATURE').object=rig
    return o

# Cross-sections are listed from base to tip. Transport the side axis along bends.
def sweep(c,points,widths,n=10):
    p=[pt(*a) for a in points]
    v=[]
    u=V((1,0,0))
    for i,(center,w) in enumerate(zip(p,widths,strict=True)):
        axis=(p[min(i+1,len(p)-1)]-p[max(i-1,0)]).normalized()
        if abs(axis.dot(u))>.97:u=V((0,1,0))
        u=(u-axis*axis.dot(u)).normalized()
        h=axis.cross(u)
        a,b=w if isinstance(w,tuple) else (w,w)
        v.extend(center+u*(a*cos(j*2*pi/n))+h*(b*sin(j*2*pi/n)) for j in range(n))
    faces=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(len(p)-1) for j in range(n)]
    return mesh(c,v,faces+[tuple(reversed(range(n))),tuple(range(len(v)-n,len(v)))])
def ball(c,x,y,z,a,b,h,tilt=0,yaw=0,n=12):
    v=[]
    for i in range(9):
        t=(i-4)*.391
        for j in range(n):
            r=2*pi*j/n
            X,Y,Z=a*cos(t)*cos(r),b*cos(t)*sin(r),h*sin(t)
            X,Z=X*cos(tilt)-Z*sin(tilt),Z*cos(tilt)+X*sin(tilt)
            v.append(pt(x+X*cos(yaw)+Y*sin(yaw),y-X*sin(yaw)+Y*cos(yaw),z+Z))
    return mesh(c,v,[tuple([i*n+j,(i+1)*n+j,(i+1)*n+(j+1)%n,i*n+(j+1)%n][::s]) for i in range(8) for j in range(n)])
def eye(x,y,z,r,iris=black,yaw=.4):
    ball('34272a',x,y,z,1.24*r,r*.69,1.14*r,0,yaw)
    ball(iris,x+.013,y+.016,z,r,r*.79,r,0,yaw)
    if iris!=black:ball(black,x+.02,y+.016+r*.61,z,.51*r,r*.35,.7*r)
    ball('ffffff',x+.014,y+.017+r*.77,z+.32*r,r*.2,r*.18,r*.21,n=6)
def both():
    global s
    for s in (1,-1):yield s
    s=1
with bpy.data.libraries.load(str(out/'sources.blend')) as (src,dst):
    dst.objects=[n for n in src.objects if n.startswith('src')]
sources={o.name:o.data for o in dst.objects}
def tint(m,color,fac=1,mode='MULTIPLY'):
    t=m.node_tree
    b=t.nodes.get('Principled BSDF')
    if b is None:

        b=next((n for n in t.nodes if n.type=='BSDF_PRINCIPLED'),None)
        if b is None:
            tex=next(n for n in t.nodes if n.type=='TEX_IMAGE')
            b=t.nodes.new('ShaderNodeBsdfPrincipled')
            t.links.new(tex.outputs[0],b.inputs[0])
            t.links.new(b.outputs[0],next(n for n in t.nodes if n.type=='OUTPUT_MATERIAL').inputs[0])
    port=b.inputs[0]
    if port.is_linked:
        mix=t.nodes.new('ShaderNodeMixRGB')
        mix.blend_type=mode
        mix.inputs[0].default_value=fac
        t.links.new(port.links[0].from_socket,mix.inputs[1])
        mix.inputs[2].default_value=(*color,1)
        t.links.new(mix.outputs[0],port)
    else:port.default_value=(*color,1)
    b.inputs['Metallic'].default_value=0
    b.inputs['Roughness'].default_value=.57
    return m
def cut(d,p,keep,m,bone='head'):
    tris=np.empty(len(d.polygons)*3,np.int32)
    assert len(tris)==len(d.loops)
    d.loops.foreach_get('vertex_index',tris)
    tris=tris.reshape(-1,3)
    mask=keep[tris].all(1)
    if not mask.any():return
    idx,rev=np.unique(tris[mask].ravel(),return_inverse=True)
    nd=bpy.data.meshes.new(name)
    nd.from_pydata(p[idx].tolist(),[],rev.reshape(-1,3).tolist())
    nd.materials.append(m)
    if d.uv_layers:
        uv=np.empty(len(d.loops)*2,np.float32)
        d.uv_layers[0].data.foreach_get('uv',uv)
        nd.uv_layers.new().data.foreach_set('uv',uv.reshape(-1,6)[mask].ravel())
    nd.polygons.foreach_set('use_smooth',np.ones(len(nd.polygons),bool))
    nd.update()
    o=bpy.data.objects.new(name,nd)
    col.objects.link(o)
    o.vertex_groups.new(name=bone).add(range(len(idx)),1,'REPLACE')
    o.modifiers.new('Infantry','ARMATURE').object=rig
    return o

def fit(i,j,d):
    x,y,z=coords(d).T
    m=d.materials[0]
    keep=np.ones(len(x),dtype=bool)
    def emit(X,Y,Z,mask=keep,material=m,b='head'):
        return cut(d,np.column_stack([X,Y,Z+6.46]),mask,material,b)
    if i==0:
        if j==3:tint(m,(.13,.29,.58),.88,'COLOR')
        emit(x*.0185,(y+17)*.018,(z-9)*.0165,(y<22)&(z>-36))
    if i==1:
        tint(m,(.88,.59,.43),.64)
        X=.852*(x+8)-.524*(y+29)+2.35
        F=-.524*(x+8)-.852*(y+29)
        X,F=X-.137*(F-14),F+.137*X
        emit(X*.036*np.clip((F+11)/12,.48,1),-F*.036-.027,(z-36)*.031-.01,(F>-6)&(z>16)&(z>22-.57*F)&(abs(X)<16))
        # Curve a second copy of the donor's eye sockets over the brow.
        sockets=(abs(abs(X)-3.54)<3.15)&(abs(z-35.96)<2.57)&(F>10)
        rim=np.maximum(abs(abs(X)-3.54)/3.15,abs(z-35.96)/2.57)
        emit(X*.04,-.619+.0026*X**2-(F-13.6)*.021+.05*rim**2,(z-36)*.029+.108,sockets)
        emit((x-18)*.067,+.46+(y-18)*.098,-2.96+(z+46)*.091+.62*np.sin((y-18)*.18),(y>18)&(z<-37),m,'Hip')
    if i==2:
        X=.18*(x+29)-.984*(y+8)
        F=-.984*(x+29)-.18*(y+8)
        keep=(F>-3.55)&(z>16.9)&(abs(X)<8)
        C=(F>4.24)|((abs(X)>6.8)&(z>27))
        emit(X*.064,(-F-.06*X)*.091-.114,(z-24.8)*.063,keep&~C,paint('b9c9ad'))
    if i==3 and j==0:
        emit(-x*.048*np.clip((y-26)/9,.22,1),np.minimum((39-y)*.051,.36),(z-10)*.048+.036,(y>27)&(z>-.5))
        emit(-x*.061,+.49-(y+11)*.068,-3.15+(z-5)*.064,y<-10,m,'Hip')
    if i==4:
        emit(y*.042*np.clip((-x-13)/16,.23,1)*np.clip(1+(x+34)*.019,.72,1),np.minimum((x+30)*.036,.39),(z-14)*.042+.025,(x<-14)&(z>0))
    if i==5 and j==1:
        u=-y-30
        emit((x+2.15+.18*u)*.107,-.449-u*.052+(z-33)*.029,(z-33+.34*u)*.028-.092-u*.007,(y<-28)&(z<37)&(z>24),paint('41434b'))
    if i==6 and j==1:
        tint(m,(.091,.081,.082))
        emit(-x*.066*np.clip((y-27)/7,.45,1),np.minimum((37-y)*.064,.333),(z-6.1)*.067,(y>29)&~((abs(x)>4)&(z>5.85)&(y<36)))
    if i==7:
        if j in (0,5):tint(m,(.012,.138,.39),.92,'COLOR')
        if j in (0,5):tint(m,(.27,.55,.79))
        emit((x+5.25)*.064*np.clip((z-35)/7,.42,1),np.minimum((y+1)*.067,.381),(z-45.5)*.084+.044,(z>39.8)&(y<8))

def otter():
    sys.path.insert(0,str(root/'agent_tools'))
    from species_infantry import read,sub,surfaces
    for sh,m in surfaces(read((units/'infantry_loutrien/lok_infantry_loutrien.mesh').read_bytes())):
        if sh[0][-1] not in '1345':continue
        d=bpy.data.meshes.new('otter')
        x,z,y=np.array(m[1]['p']).reshape(-1,3).T
        tri=np.array(m[1]['tri']).reshape(-1,3)[:,::-1]
        d.from_pydata(np.stack([x,y,z],1).tolist(),[],tri.tolist())
        uv=np.array(m[1]['u0']).reshape(-1,2)[tri.ravel()]
        uv[:,1]=1-uv[:,1]
        d.uv_layers.new().data.foreach_set('uv',uv.astype('f').ravel())
        mat=paint(sub(m,'material')[0][1]['diff'][0])
        X=.976*x-.217*y
        Y=.217*x+.976*y
        cut(d,np.stack([X,np.maximum(Y,-.565),z-.171],1),Y>-.735,mat)

cols=[]
for i,name in enumerate(names):
    col=bpy.data.collections.new(name)
    sc.collection.children.link(col)
    cols.append(col)
    s=1
    bone='head'
    ball(['bd8863','633e2e','83957c','90361b','77533d','573424','282325','234159'][i],0,0,-.268,.33,.31,.404)
    for n,d in sources.items():
        if n.startswith(f'src{i}_'):fit(i,int(n[-2:]),d)
    if i==0:
        for _ in both():
            for j in range(5):
                sweep(['27334c','394e6d','465f83','31415a','1c2b43'][j],[(.31+.023*j,.305-.055*j,.275),(.345+.021*j,.341-.054*j,.089),(.36+.018*j,.292-.051*j,-.124),(.351+.018*j,.286-.052*j,-.378),(.325+.018*j,.344-.068*j,-.68+.086*j)],[(.055,.087),(.061,.083),(.049,.084),(.042,.057),.004])
    if i==1:
        for _ in both():
            ball('915b44',.444,.024,.049,.12,.064,.148,-.32)
            ball('583228',.47,.077,.055,.075,.031,.091,-.32)
            eye(.145,.571,.105,.037,'542c1c')
    if i==5:
        otter()
        ball('503828',0,.399,-.121,.279,.208,.233)
        ball('41434b',0,.557,-.105,.276,.163,.149)
    if i==3:
        ball('58372a',0,.009,-.254,.26,.23,.234)
    if i==4:
        ball('936444',0,0,.097,.424,.432,.317)

        for _ in both():

            eye(.368,.242,.177,.051,black,.78)
            ball('805033',.461,.027,.213,.101,.081,.127,-.35)
            ball('4e3221',.477,.09,.216,.069,.032,.084,-.35)
    if i==2:
        for _ in both():
            for k in range(3):
                sweep(['e8d698','ba9b57','a1b494'][k],[(.28,.157,.081-.124*k),(.469,.061,.116-.134*k),(.728-.052*k,-.106,.302-.181*k)],[.108,.094,.004])
            ball('a8255d',.347,.418,.014,.164,.122,.188,-.36,.74)
            sweep('8e9c88',[(.195,.375,.104),(.352,.525,.335),(.55,.565,.658),(.662,.509,.918),(.687,.457,.976)],[.044,.037,.026,.016,.004])
    if i==6:
        ball('342c2e',0,.003,.007,.313,.32,.271)
        ball('ce747b',0,.707,-.184,.114,.091,.072)
        for _ in both():
            ball('602939',.049,.785,-.18,.026,.014,.019)
            eye(.308,.144,-.088,.035)
    for part in helm:
        o=part.copy()
        col.objects.link(o)
        o.location.z=[-.064,-.032,-.087,-.034,.095,-.066,-.095,-.074][i]
for o in dst.objects:bpy.data.objects.remove(o,do_unlink=True)
for part in helm:bpy.data.objects.remove(part,do_unlink=True)
sc.world=bpy.data.worlds.new('Studio')
sc.world.color=(.43,.49,.59)
for loc,power,size,color in [((-4,-5,11),945,4,(1,.88,.76)),((4,2,9),1030,3,(.69,.84,1)),((4,-6,6),345,4,(1,.94,.87))]:
    l=bpy.data.lights.new('Softbox','AREA')
    o=bpy.data.objects.new('Softbox',l)
    link(o)
    o.location=loc
    l.energy,l.size,l.color=power,size,color
    o.rotation_euler=(V((0,0,6))-o.location).to_track_quat('-Z','Y').to_euler()
cam=bpy.data.objects.new('Portrait',bpy.data.cameras.new('Portrait'))
link(cam)
sc.camera=cam
cam.data.type='ORTHO'
sc.render.engine='CYCLES'
quick='quick' in sys.argv
sc.cycles.samples=2 if quick else 10
sc.cycles.use_denoising=True
sc.cycles.max_bounces=2
sc.render.film_transparent=True
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.render.image_settings.file_format='PNG'
bpy.context.view_layer.update()
head=rig.pose.bones['head']
mat=head.matrix@head.bone.matrix_local.inverted()
center=mat@V((0,-.04,6.45))
assert all(m.node_tree.nodes.get("Image Texture").image.size[0] for c,m in mats.items() if c.endswith(".dds"))
def select(i):
    for j,c in enumerate(cols):c.hide_render=c.hide_viewport=i!=j
def view(angle,width,target,pixels,up=.11):
    d=V((sin(angle),-cos(angle),up)).normalized()
    cam.location=target+d*14
    cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=width
    sc.render.resolution_x=sc.render.resolution_y=pixels
select(0)
view(.52,2.52,center,640)
used={m for o in sc.objects if o.type=="MESH" for m in o.data.materials}
for m in list(bpy.data.materials):
    if m not in used:bpy.data.materials.remove(m,do_unlink=True)
images={n.image for m in used for n in m.node_tree.nodes if n.type=="TEX_IMAGE" and n.image}
for tex in list(bpy.data.images):
    if tex not in images and tex.source=="FILE":bpy.data.images.remove(tex,do_unlink=True)
bpy.data.orphans_purge(do_recursive=True)
bpy.ops.file.pack_all()
assert len(cols)==8 and all(c.objects for c in cols)
assert len(images)>3 and all(tex.packed_file for tex in images)
for c in cols:
    assert all(any(m.type=='ARMATURE' and m.object==rig for m in o.modifiers) for o in c.objects)
bpy.context.preferences.filepaths.save_version=0
bpy.data.texts.new('Credits.txt').write(credits.decode('utf8'))
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Fitted.blend'))
for i,name in enumerate(names):
    select(i)
    for k,(angle,width,target) in enumerate([(.52,2.52,center),(1.48,2.74,center),(1.54,8.48,V((0,0,3.54)))]):
        if quick and k==2 and i not in (1,3):continue
        if "subset" in sys.argv and str(i) not in sys.argv[sys.argv.index('subset')+1:]:continue
        view(angle,width,target,300 if quick else 512)
        sc.render.filepath=str(out/f'{i}-{k}.png')
        bpy.ops.render.render(write_still=True)
