"""Render the attack or idle clip with an approximation of the particles. blender --factory-startup -b -P preview.py -- WORK CLIP CAMERA PART PARTS STEP [FRAMES]
Then: blender --factory-startup -b -P preview.py -- WORK video CLIP CAMERA FILE.mp4
Particle drawing follows riesigerkatzenpanzer/preview.py."""
import bpy,sys,json,os,glob,numpy as np
from math import *
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:];S=os.path.abspath(a[0]).replace('\\','/')
if a[1]=='video':
    bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;fs=sorted(os.path.basename(p) for p in glob.glob(f'{S}/f/{a[2]}_{a[3]}_*.jpg'));fs=sorted(os.path.basename(p) for p in glob.glob(f'{S}/f/idle_{a[3]}_*.jpg'))[-40:]+fs if a[2]=='attack' else fs;sc.sequence_editor_create();st=sc.sequence_editor.sequences.new_image('s',f'{S}/f/{fs[0]}',1,1)
    for f in fs[1:]: st.elements.append(f)
    st.frame_final_duration=len(fs);sc.frame_start,sc.frame_end=1,len(fs);r=sc.render;r.fps=20
    if len(a)>5: sc.sequence_editor.sequences.new_sound('a',os.path.abspath(a[5]),2,1);sc.render.ffmpeg.audio_codec='AAC';sc.render.ffmpeg.audio_bitrate=192
    r.resolution_x,r.resolution_y=1280,720;sc.view_settings.view_transform='Standard'
    r.image_settings.file_format='FFMPEG';r.ffmpeg.format='MPEG4';r.ffmpeg.codec='H264';r.ffmpeg.constant_rate_factor='HIGH';r.filepath=os.path.abspath(a[4]);bpy.ops.render.render(animation=True);print('VIDEO',len(fs));sys.exit()
clip,cam,part,parts,step=a[1],a[2],int(a[3]),int(a[4]),int(a[5]);only=[int(x) for x in a[6].split(',')] if len(a)>6 else None
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import blimp_effects as fx
PT="C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV/gfx/particles/";MOD=os.path.abspath(os.path.dirname(os.path.abspath(__file__))+'/../..')
rig=json.load(open(S+'/rig.json'));W=np.load(f"{S}/w_{'idle' if clip=='move' else clip}.npy").astype(float);W=np.concatenate([W[:-1],W]) if clip=='move' else W;sk=np.load(S+'/skin.npz');piv=np.array(rig['pivot']);ix={n:i for i,n in enumerate(rig['order'])};G=np.array([[0,1,0],[0,0,1],[-1,0,0.]])
os.makedirs(S+'/f',exist_ok=True);bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
def tex(path,name,uvnode=False,scroll=False):
    m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;b=nt.nodes['Principled BSDF'];t=nt.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(path);m.use_backface_culling=True;nt.links.new(t.outputs[0],b.inputs['Base Color']);b.inputs['Roughness'].default_value=.55;b.inputs['Metallic'].default_value=.15;return m
def ob(name,p,tri,uv,mat):
    me=bpy.data.meshes.new(name);me.from_pydata(p.tolist(),[],tri.tolist());l=me.uv_layers.new();u=uv[tri.ravel()].copy();u[:,1]=1-u[:,1];l.data.foreach_set('uv',u.ravel().astype('f'));me.materials.append(mat);o=bpy.data.objects.new(name,me);sc.collection.objects.link(o);return o
OB=[]
for i,t in enumerate(('armored_blimp_carrier/blimp_carrier_diffuse_1.dds','armored_blimp_carrier/blimp_carrier_diffuse_2.dds','armored_blimp_carrier/lok_blimp_carrier_planes_diffuse.dds')):
    p,n=sk[f'p{i}']@G,sk[f'n{i}']@G;o=ob(f'm{i}',p,sk[f'tri{i}'][:,::-1],sk[f'u0{i}'],tex(f'{MOD}/gfx/models/units/{t}',f'm{i}'));o.data.normals_split_custom_set_from_vertices(n.tolist());OB.append((o,p,sk[f'ix{i}'][:,0]))
gm=bpy.data.materials.new('g');gm.use_nodes=True;nt=gm.node_tree;L=nt.links.new;tc=nt.nodes.new('ShaderNodeNewGeometry');mp=nt.nodes.new('ShaderNodeMapping');n1=nt.nodes.new('ShaderNodeTexNoise');n1.inputs['Scale'].default_value=.22;n1.inputs['Detail'].default_value=9;r=nt.nodes.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.35;r.color_ramp.elements[0].color=(.10,.105,.045,1);r.color_ramp.elements[1].position=.68;r.color_ramp.elements[1].color=(.25,.19,.10,1);L(tc.outputs['Position'],mp.inputs[0]);L(mp.outputs[0],n1.inputs[0]);L(n1.outputs[0],r.inputs[0]);L(r.outputs[0],nt.nodes['Principled BSDF'].inputs['Base Color']);nt.nodes['Principled BSDF'].inputs['Roughness'].default_value=1
bpy.ops.mesh.primitive_plane_add(size=600);bpy.context.object.data.materials.append(gm)
su=bpy.data.lights.new('s','SUN');su.energy=3.6;su.color=(1,.95,.87);su.angle=.02;so=bpy.data.objects.new('s',su);so.rotation_euler=(.75,.25,.9);sc.collection.objects.link(so)
wd=bpy.data.worlds.new('w');sc.world=wd;wd.use_nodes=True;wd.node_tree.nodes['Background'].inputs[0].default_value=(.55,.64,.78,1);wd.node_tree.nodes['Background'].inputs[1].default_value=.75
CAM=dict(wide=((24,-25,21),(5,0,6.5),32),deck=((14.5,-6.5,11.5),(2.2,0,6.8),34),top=((3,-.1,62),(3,0,0),50),still=((14,-13,14),(.5,0,6.2),38))[cam]
if cam=='deck': CAM=(*[(v[0]+W[0,0,9],v[1],v[2]) for v in CAM[:2]],CAM[2])   # follows the carrier when it pulls back
c=bpy.data.cameras.new('c');c.lens=CAM[2];co=bpy.data.objects.new('c',c);co.location=CAM[0];co.rotation_euler=(Vector(CAM[1])-Vector(CAM[0])).to_track_quat('-Z','Y').to_euler();sc.collection.objects.link(co);sc.camera=co;bpy.context.view_layer.update()
cp=np.array(co.matrix_world.translation);cr=np.array(co.matrix_world.to_3x3());right,upv,back=cr[:,0],cr[:,1],cr[:,2]
# --- particles
def curve(n,t): v=fx.CURVES[n];return np.interp(t,v[::2],v[1::2])
def nodes(n,ts):
    b,l,Q0=rig['loc'][n];i=ix[b];w=W[np.clip(np.round(ts*20).astype(int),0,len(W)-1),i];M=w[:,:9].reshape(-1,3,3);return M@np.array(Q0)@F2M,M@np.array(l)+(lambda f0,u:W[f0,i,9:]*(1-u)+W[np.minimum(f0+1,len(W)-1),i,9:]*u)(np.clip(np.floor(ts*20).astype(int),0,len(W)-1),(ts*20-np.floor(ts*20))[:,None])
def node(n,t):
    b,l,Q0=rig['loc'][n];i=ix[b];w=W[int(round(t*20))%(len(W)-1) if len(W)>1 else 0,i];M=w[:9].reshape(3,3);return M@np.array(Q0),M@np.array(l)+w[9:]
F2M=G.T   # effect axes (x left, y up, -z forward) to model axes
events=[(t,n,e) for t,n,e,_ in rig['events']] if clip=='attack' else []
if clip=='attack': events+=[(t-rig['loop'],n,e) for t,n,e in events if t>rig['loop']-7]
PA=[]
for k,(t0,n,e) in enumerate(events):
    flip=np.eye(3)
    for j,s in enumerate(fx.FX[e]):
        r=np.random.default_rng(k*31+j);T=s['dur'] if s['dur']>0 else 30;N=int(min(s['rate']*T,s['n'] if s['dur']>0 else 1e9));N=max(N,1);u=lambda v,m=1:v[0]+v[1]*r.uniform(-1,1,m)
        birth=t0+s['start']+np.arange(N)/s['rate'];vel,pi_,ya=u(s['vel'],N),np.radians(u(s['pitch'],N)),np.radians(u(s['yaw'],N))
        d=np.c_[np.sin(ya)*np.cos(pi_),np.sin(pi_),-np.cos(ya)*np.cos(pi_)]*vel[:,None];pos=np.tile(np.array(s['pos'],float),(N,1))
        if s['box']: pos=pos+np.array(s['box'])*r.uniform(-1,1,(N,3))
        if s['ball']: (r0,r1),(p0,p1)=s['ball'];rr=r0+r1*r.uniform(-1,1,N);pp=np.radians(p0+p1*r.uniform(-1,1,N));yy=r.uniform(-pi,pi,N);pos=pos+np.c_[np.sin(yy)*np.cos(pp),np.sin(pp),np.cos(yy)*np.cos(pp)]*rr[:,None]
        PA.append(dict(s=s,node=n,flip=flip,birth=birth,life=np.maximum(u(s['life'],N),.02),size=u(s['size'],N),d=d,pos=pos,rot=r.uniform(0,2*pi,N)*(not s['level']),cell=r.integers(0,s['grid']**2,N)))
mats={}
def pmat(s):
    k=(s['tex'],s['add'])
    if k not in mats:
        m=bpy.data.materials.new(str(k));m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();L=nt.links.new;t=nt.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(PT+s['tex']+'.dds',check_existing=True);t.extension='CLIP' if s['grid']==1 else 'REPEAT';at=nt.nodes.new('ShaderNodeAttribute');at.attribute_name='C';mx=nt.nodes.new('ShaderNodeMix');mx.data_type='RGBA';mx.blend_type='MULTIPLY';mx.inputs[0].default_value=1;L(t.outputs[0],mx.inputs[6]);L(at.outputs[0],mx.inputs[7])
        al=nt.nodes.new('ShaderNodeMath');al.operation='MULTIPLY';L(t.outputs[1],al.inputs[0]);L(at.outputs['Alpha'],al.inputs[1]);em=nt.nodes.new('ShaderNodeEmission');L(mx.outputs[2],em.inputs[0]);tr=nt.nodes.new('ShaderNodeBsdfTransparent');o=nt.nodes.new('ShaderNodeOutputMaterial')
        if s['add']: L(al.outputs[0],em.inputs[1]);x=nt.nodes.new('ShaderNodeAddShader');L(em.outputs[0],x.inputs[0]);L(tr.outputs[0],x.inputs[1])
        else: em.inputs[1].default_value=1.;x=nt.nodes.new('ShaderNodeMixShader');L(al.outputs[0],x.inputs[0]);L(tr.outputs[0],x.inputs[1]);L(em.outputs[0],x.inputs[2])
        L(x.outputs[0],o.inputs[0]);m.surface_render_method='BLENDED';m.use_transparent_shadow=True;mats[k]=m
    return mats[k]
PO=[]
def particles(t):
    global PO
    for o in PO: me=o.data;bpy.data.objects.remove(o);bpy.data.meshes.remove(me)
    PO=[];B={}
    for q in PA:
        s=q['s'];age=t-q['birth'];on=(age>=0)&(age<q['life'])
        if not on.any(): continue
        ag=age[on];x=ag/q['life'][on];d,p=q['d'][on],q['pos'][on]
        drag=next((fx.FORCES[f][2] for f in s['force'] if 'drag' in f),0);k=((1-np.exp(-drag*ag))/drag if drag else ag)[:,None];loc=p+d*k
        for f in s['force']:
            if 'drag' not in f: loc=loc+np.array(fx.FORCES[f][1])*fx.FORCES[f][2]*.5*(ag**2)[:,None]
        M,o0=node(q['node'],max(t,0));A=M@q['flip']@F2M;wp=loc@A.T+o0
        if s['world']: A_,o_=nodes(q['node'],np.maximum(q['birth'][on],0));wp=np.einsum('nij,nj->ni',A_,loc)+o_
        sz=q['size'][on]*curve(s['grow'],x)
        col=np.c_[np.tile((np.array(s['rgb'])/255.)**2.2,(len(ag),1)),s['alpha']/255*curve(s['fade'],x)]
        if s['add']: col[:,:3]*=1.5
        if s['flat']=='forward':
            f=A@np.array([0,0,-1.]);v=np.cross(f,back);v/=max(np.linalg.norm(v),1e-6);ax,ay=np.tile(f,(len(ag),1)),np.tile(v,(len(ag),1))
        elif s['flat']=='ground': ax,ay=np.tile(A@np.array([1.,0,0]),(len(ag),1)),np.tile(A@np.array([0,0,1.]),(len(ag),1))
        else: ro=q['rot'][on];ax=np.cos(ro)[:,None]*right+np.sin(ro)[:,None]*upv;ay=-np.sin(ro)[:,None]*right+np.cos(ro)[:,None]*upv
        h=(sz/2)[:,None];Q=np.stack([wp-ax*h-ay*h,wp+ax*h-ay*h,wp+ax*h+ay*h,wp-ax*h+ay*h],1)
        g=s['grid'];cx,cy=q['cell'][on]%g,q['cell'][on]//g;uv=np.stack([np.c_[(cx+a_)/g,(cy+b_)/g] for a_,b_ in((0,0),(1,0),(1,1),(0,1))],1)
        e=B.setdefault((s['tex'],s['add']),[pmat(s),[],[],[],[]]);e[1].append(Q);e[2].append(uv);e[3].append(np.repeat(col[:,None],4,1));e[4].append((wp-cp)@back)
    for k,(m,Q,uv,c_,dp) in B.items():
        Q,uv,c_,dp=map(np.concatenate,(Q,uv,c_,dp));od=np.argsort(dp);Q,uv,c_=Q[od],uv[od],c_[od];n=len(Q);org=Q.reshape(-1,3).mean(0)+(back*60 if k[1] else 0)
        me=bpy.data.meshes.new('p');me.from_pydata((Q.reshape(-1,3)-org).tolist(),[],np.arange(4*n).reshape(-1,4).tolist());me.uv_layers.new().data.foreach_set('uv',uv.ravel().astype('f'));at=me.attributes.new('C','FLOAT_COLOR','CORNER');at.data.foreach_set('color',c_.reshape(-1).astype('f'));me.materials.append(m);o=bpy.data.objects.new('p',me);o.location=org;o.visible_shadow=False;sc.collection.objects.link(o);PO.append(o)
# an Atomic Tank stands in for the enemy, 10 ahead of the map position and facing the carrier
fp=np.load(S+'/foe.npz')['p']@G;fm=bpy.data.materials.new('foe');fm.use_nodes=True;fm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.16,.17,.12,1)
for y in(0,) if clip!='move' else ():
    q=fp*[-1,-1,1]+[10,y,0];me=bpy.data.meshes.new('foe');me.from_pydata(q.tolist(),[],np.arange(len(q)).reshape(-1,3)[:,::-1].tolist());me.materials.append(fm);sc.collection.objects.link(bpy.data.objects.new('foe',me))
sc.render.engine='BLENDER_EEVEE_NEXT';sc.eevee.taa_render_samples=12;sc.render.resolution_x,sc.render.resolution_y=1280,720;sc.view_settings.view_transform='Standard';sc.render.image_settings.file_format='JPEG';sc.render.image_settings.quality=92;sc.view_settings.exposure=.25
fr=only if only else list(range(0,len(W)-1,step))[part::parts]
for f in fr:
    for o,p,i in OB:
        M=W[f,i,:9].reshape(-1,3,3);o.data.vertices.foreach_set('co',(np.einsum('nij,nj->ni',M,p-piv[i])+W[f,i,9:]).ravel().astype('f'));o.data.update()
        # normals are stored for the rest pose; planes that turn need them turned too
        if o.name=='m2': n=np.einsum('nij,nj->ni',M,sk['n2']@G);o.data.normals_split_custom_set_from_vertices(n.tolist())
    if clip=='move': mp.inputs['Location'].default_value=(3*f/20,0,0)
    particles(f/20);sc.render.filepath=f'{S}/f/{clip}_{cam}_{f:04d}.jpg';bpy.ops.render.render(write_still=True)
print('DONE',len(fr))
