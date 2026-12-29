"""Animate and export the Paluush infantry models.

    python agent_tools/paluush_infantry.py spearman|firemaster

Reads paluush_<variant>_rig.npz (reduced mesh, skin weights and rest joints), poses every
clip with numpy, exports the PDX mesh and animations through Blender, then reimports them
and compares every checked frame with the intended pose. Edit the clip functions listed in
CLIPS and rerun to change a clip. Units are those of the source sculpt, front is -Y.
The event times in gfx/entities/z_lok_paluush_<variant>.asset must match the strike frames.
"""
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
VARIANT = next((a for a in sys.argv if a in ('spearman', 'firemaster')), None)
if not VARIANT:
    sys.exit(__doc__)
SRC = ROOT / f'agent_tools/output/paluush_{VARIANT}'
NAME = f'lok_paluush_{VARIANT}'
OUT = ROOT / f'gfx/models/units/paluush_{VARIANT}'
FLAT = OUT.parent / 'shared_textures/lok_paluush_normal.dds'
MESH = OUT / (NAME + '.mesh')
RIG = ROOT / f'agent_tools/paluush_{VARIANT}_rig.npz'
BOLT_FRAMES = 8  # at 20 frames per second. Discharges start at .25 s and 1.45 s, as in the .asset
PUNCHES = {'R': 6, 'L': 26}  # strike frames, .3 s and 1.3 s in the .asset
FIRE_LIFE = 11  # frames a fireball flies. It must be gone before the clip ends, or the game drags it back to the start pose
HEIGHT = 6.4  # model height in game units, ears included


def blender_side():
    import math
    import bpy
    import numpy as np
    from mathutils import Matrix, Quaternion, Vector
    from mathutils.kdtree import KDTree
    from bl_ext.user_default.io_pdx_mesh.pdx_blender import blender_import_export as pdx
    r = np.load(RIG)
    c = np.load(SRC / 'clips.npz')
    names = [str(n) for n in r['names']]
    clips = [str(n) for n in c['clips']]
    size = float(c['size'])
    loc_bones = [str(b) for b in r['loc_bones']] if 'loc_bones' in r else ['Spear'] * len(r['locs'])
    origin = np.array([.54, 0, float(r['z0'])])

    def verify():
        for clip in clips:
            bpy.ops.wm.read_factory_settings(use_empty=True)
            pdx.import_meshfile(str(MESH), join_materials=False)
            model, = [o for o in bpy.context.scene.objects if o.type == 'MESH']
            rig, = [o for o in bpy.context.scene.objects if o.type == 'ARMATURE']
            assert all(1 <= len(v.groups) <= 4 for v in model.data.vertices)
            images = [n.image for n in model.data.materials[0].node_tree.nodes if n.type == 'TEX_IMAGE']
            assert len(images) == 3 and all(i.size[0] and Path(i.filepath).is_file() for i in images)
            pdx.import_animfile(str(OUT / f'{NAME}_{clip}.anim'))
            skin = (np.load(SRC / f'skin_{clip}.npy') - origin) * size
            worst = 0
            for f in sorted({0, 5, 6, 7, 9, 10, 15, len(skin) // 2, len(skin) // 2 + 5, len(skin) - 1}):
                if f >= len(skin):
                    continue
                bpy.context.scene.frame_set(f + 1)
                obj = model.evaluated_get(bpy.context.evaluated_depsgraph_get())
                pts = np.array([obj.matrix_world @ v.co for v in obj.data.vertices])
                tree = KDTree(len(pts))
                for i, p in enumerate(pts):
                    tree.insert(p, i)
                tree.balance()
                worst = max(worst, max(tree.find(Vector(p))[2] for p in skin[f]))
            assert worst < .02, (clip, worst)
            for name, pos, bone in zip(r['loc_names'], r['locs'], loc_bones):
                m = c[clip + '_M'][len(skin) - 1][names.index(bone)]
                want = (m[:3, :3] @ (pos - r['H'][names.index(bone)]) + m[:3, 3] - origin) * size
                have = bpy.context.scene.objects[str(name)].matrix_world.translation
                assert (have - Vector(want)).length < .02, (clip, name, have, want)
            print('Verified', clip, len(skin), 'frames', len(rig.pose.bones), 'bones', len(model.data.polygons),
                  'triangles, worst vertex error', round(worst, 5))

    if '--verify' in sys.argv:
        return verify()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = 20
    mesh = bpy.data.meshes.new(NAME)
    mesh.from_pydata(((r['v'] - origin) * size).tolist(), [], r['f'].tolist())
    mesh.uv_layers.new().data.foreach_set('uv', r['uv'].reshape(-1).astype('f4'))
    mesh.polygons.foreach_set('use_smooth', [True] * len(mesh.polygons))
    mat = bpy.data.materials.new('PaluushSpearman')
    mat.use_nodes = True
    mat[pdx.PDX_SHADER] = 'PdxMeshAdvanced'
    tree = mat.node_tree
    for channel, slot in [('diff', 'Base Color'), ('n', 'Normal'), ('spec', 'Roughness')]:
        node = tree.nodes.new('ShaderNodeTexImage')
        node.image = bpy.data.images.load(str(FLAT if channel == 'n' else OUT / f'paluush_{VARIANT}_{channel}.dds'))
        tree.links.new(node.outputs[0], tree.nodes['Principled BSDF'].inputs[slot])
    mesh.materials.append(mat)
    if 'bolt_normal' in c:
        # Lightning is shaded like any surface by day, so point its normals up at the sun while charging.
        normals = np.array([n.vector for n in mesh.vertex_normals])
        normals[int(r['nbody']):] = c['bolt_normal']
        mesh.normals_split_custom_set_from_vertices(normals.tolist())
    model = bpy.data.objects.new(NAME, mesh)
    scene.collection.objects.link(model)
    rig = bpy.data.objects.new('SpearmanRig', bpy.data.armatures.new('SpearmanRig'))
    scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for i, name in enumerate(names):
        b = rig.data.edit_bones.new(name)
        b.head = (r['H'][i] - origin) * size if i else (0, 0, 0)
        b.tail = b.head + Vector((0, .2, 0))
        b.roll = 0
        if i:
            b.parent = rig.data.edit_bones[names[r['par'][i]]]
    bpy.ops.object.mode_set(mode='OBJECT')
    for i, name in enumerate(names):
        group = model.vertex_groups.new(name=name)
        for v in np.nonzero(r['W'][:, i])[0]:
            group.add([int(v)], float(r['W'][v, i]), 'REPLACE')
    model.parent = rig
    model.modifiers.new('Skin', 'ARMATURE').object = rig
    for name, pos, bone in zip(r['loc_names'], r['locs'], loc_bones):
        loc = bpy.data.objects.new(str(name), None)
        scene.collection.objects.link(loc)
        loc.parent, loc.parent_type, loc.parent_bone = rig, 'BONE', bone
        bpy.context.view_layer.update()
        loc.matrix_world = Matrix.Translation((pos - origin) * size)
    bpy.context.view_layer.update()
    pdx.export_meshfile(str(MESH), exp_locs=True)
    rig.animation_data_create()
    for clip in clips:
        local, scale = c[clip + '_L'], c[clip + '_s']
        rig.animation_data.action = action = bpy.data.actions.new(clip)
        action.use_fake_user = True
        scene.frame_start, scene.frame_end = 1, len(local)
        for f in range(len(local)):
            for i, name in enumerate(names):
                pb = rig.pose.bones[name]
                pb.location = local[f, i, :3] * size
                pb.rotation_quaternion = Quaternion(local[f, i, 3:])
                pb.scale = [scale[f, i]] * 3
                for prop in ('location', 'rotation_quaternion', 'scale'):
                    pb.keyframe_insert(data_path=prop, frame=f + 1)
        pdx.export_animfile(str(OUT / f'{NAME}_{clip}.anim'), frame_start=1, frame_end=len(local))
    rig.animation_data.action = bpy.data.actions['idle']
    scene.frame_end = len(c['idle_L'])
    tree.links.remove(tree.nodes['Principled BSDF'].inputs['Normal'].links[0])
    tree.links.remove(tree.nodes['Principled BSDF'].inputs['Roughness'].links[0])
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(SRC / f'Paluush_{VARIANT.title()}.blend'))


if 'bpy' in sys.modules or '--' in sys.argv:
    blender_side()
    sys.exit()

import numpy as np
from scipy.interpolate import PchipInterpolator as PC
from scipy.spatial.transform import Rotation as Ro
r=np.load(RIG); H=r['H']; par=r['par']; N=[str(x) for x in r['names']]; I={n:i for i,n in enumerate(N)}; gd,gc=r['gd'],r['gc']; FIRE=VARIANT=='firemaster'; Z0=float(r['z0'])
A=lambda *a:np.array(a,float); un=lambda a:a/np.linalg.norm(a); E3=np.eye(3)
def rx(a): return Ro.from_euler('x',a,degrees=True).as_matrix()
def ry(a): return Ro.from_euler('y',a,degrees=True).as_matrix()
def rz(a): return Ro.from_euler('z',a,degrees=True).as_matrix()
def arc(a,b):
    a,b=un(a),un(b); c=np.cross(a,b); s=np.linalg.norm(c); return E3 if s<1e-9 else Ro.from_rotvec(c/s*np.arctan2(s,a@b)).as_matrix()
def frame(d,h): d=un(d); h=un(h-d*(h@d)); return np.c_[d,h,np.cross(d,h)]
class Pose:
    def __init__(s): s.R={'Root':E3}; s.p={'Root':H[0].copy()}; s.sc={}
    def child(s,b,R=None,t=0,local=None):      # R world, or local relative to the parent
        q=N[par[I[b]]]; s.p[b]=s.R[q]@(H[I[b]]-H[I[q]])+s.p[q]+t; s.R[b]=R if R is not None else s.R[q]@(E3 if local is None else local)
    def pt(s,b,x): return s.R[b]@(x-H[I[b]])+s.p[b]
    def two(s,a,b,target,end,bend_rest,pole):
        "two-bone IK from joint a over joint b so that rest point `end` lands on target"
        s.child(a,E3); S=s.p[a]; u0=H[I[b]]-H[I[a]]; f0=end-H[I[b]]; l1,l2=np.linalg.norm(u0),np.linalg.norm(f0)
        D=target-S; L=np.linalg.norm(D); Lc=np.clip(L,abs(l1-l2)+.05,(l1+l2)*.997); D=D/L; ca=(l1*l1+Lc*Lc-l2*l2)/(2*l1*Lc); P=un(pole-D*(pole@D))
        K=S+D*l1*ca+P*l1*np.sqrt(max(0,1-ca*ca)); T=S+D*Lc; hr=np.cross(u0,bend_rest); hn=np.cross(K-S,T-K)
        s.R[a]=frame(K-S,hn)@frame(u0,hr).T; s.child(b,frame(T-K,hn)@frame(f0,hr).T); return T,abs(L-Lc)
    def leg(s,S_,ank,tilt,pitch,yaw,splay=0,pole=None):
        m0=H[I['Meta'+S_]]-H[I['Foot'+S_]]; lm=np.linalg.norm(m0); md=rz(yaw)@A(0,np.sin(np.radians(tilt)),np.cos(np.radians(tilt))); hock=ank+md*lm
        T,e=s.two('Thigh'+S_,'Shin'+S_,hock,H[I['Meta'+S_]],A(0,1,0),rz(yaw)@A(splay,-1,.15) if pole is None else pole)
        s.child('Meta'+S_,rz(yaw)@arc(m0*A(0,1,1)+A(0,0,0),A(0,np.sin(np.radians(tilt)),np.cos(np.radians(tilt))))); 
        # aim the bone exactly at the ankle target
        s.R['Meta'+S_]=arc(s.R['Meta'+S_]@(-m0),ank-s.p['Meta'+S_])@s.R['Meta'+S_]; s.child('Foot'+S_,rz(yaw)@rx(pitch)); return e
    def spear(s,grip,d,pole,slip=0,twist=0):
        "right hand and spear from one weapon transform; slip = how far the shaft turns inside the fist"
        Rs=arc(gd,d); Rs=Ro.from_rotvec(un(d)*np.radians(twist)).as_matrix()@Rs; ax=np.cross(gd,d); ax=un(ax) if np.linalg.norm(ax)>1e-6 else A(1,0,0)
        Rh=Ro.from_rotvec(-ax*np.radians(slip)).as_matrix()@Rs; wr=grip-Rh@(gc-H[I['HandR']]); T,e=s.two('UpArmR','ForeArmR',wr,H[I['HandR']],A(0,-1,0),pole); s.child('HandR',Rh); s.child('Spear',Rs); return e
    def fist(s,S,wrist,k,palm,pole):
        "arm of the unarmed variant: wrist position, knuckle direction and palm direction in world space"
        m=A(1 if S=='R' else -1,1,1); T,e=s.two('UpArm'+S,'ForeArm'+S,wrist,H[I['Hand'+S]],A(0,-1,0),pole)
        s.child('Hand'+S,frame(k,palm)@frame(A(-.95,-.25,-.1)*m,A(.1,-1,0)*m).T); err.append(e)
    def shield(s,n,up=(0,0,1),at=None):
        "shield strapped to the outside of the left forearm, facing n as closely as the forearm allows, or lying at `at`"
        n0,u0=r['shield'][:3],r['shield'][3:6]; n=A(*n); up=A(*up)
        if at is None: f=un(s.p['HandL']-s.p['ForeArmL']); n=un(n-f*(n@f)); at=.35*s.p['ForeArmL']+.65*s.p['HandL']+n*1.15      # the forearm sits inside the straps
        s.R['Shield']=frame(n,up)@frame(n0,u0).T; s.p['Shield']=A(*at)
    def guard(s,x,y,z,n):
        "left arm holding the shield, wrist given in chest space"
        w=s.pt('Chest',A(.575+x,y,z)); s.fist('L',w,A(-.55,-.8,.15),A(-.8,.55,0),A(1,.5,-.5)); s.shield(n)
    def scarf(s,dirs):
        for i in range(7):
            b=f'Scarf{i+1}'; q=H[I[f'Scarf{i+2}']]-H[I[b]] if i<6 else H[I[b]]-H[I['Scarf6']]; s.child(b,arc(q,dirs[i]))
    def finish(s,bolt=(0,0,0),fire=None):
        if FIRE and not fire:
            for b in('FireR','FireL'): s.p[b]=s.p['Spine'].copy(); s.R[b]=E3      # unused fireballs shrink to nothing inside the torso
        for b in('Head','EarR','EarL'):
            if b not in s.R: s.child(b)
        M=np.zeros((len(N),4,4)); L=np.zeros((len(N),7)); sc=np.ones(len(N))
        for i,b in enumerate(N):
            if b not in s.R: s.child(b)
            M[i,:3,:3]=s.R[b]; M[i,:3,3]=s.p[b]; M[i,3,3]=1
            if par[i]>=0: q=N[par[i]]; Rl=s.R[q].T@s.R[b]; t=s.R[q].T@(s.p[b]-s.p[q])-(H[i]-H[par[i]])
            else: Rl=s.R[b]; t=s.p[b]-H[i]
            L[i,:3]=t; L[i,3:]=Ro.from_matrix(Rl).as_quat()[[3,0,1,2]]
        if FIRE:
            for b in('FireR','FireL'): sc[I[b]]=max((fire or {}).get(b,0),.001)
        else:
            for k in range(3): sc[I[f'Bolt{k+1}']]=max(bolt[k],.001)
        return M,L,sc
per=lambda ph,val,u:PC(np.r_[np.array(ph)-1,ph,np.array(ph)+1],np.tile(val,(3,1) if np.ndim(val)>1 else 3))(np.mod(u,1))
sinp=lambda x:np.sin(2*np.pi*x); cosp=lambda x:np.cos(2*np.pi*x); smooth=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
err=[]
def stream(u,amp=1,drop=1,lift=0):
    "scarf streaming behind: a wave that travels down the cloth twice per stride"
    D=[]
    for i in range(7):
        g=(i+1)/7; el=np.radians(-(52*(1-g)**1.3+8)*drop+lift+amp*(9+25*g)*np.sin(2*np.pi*(2*u-.17*i))); az=np.radians(8*g+amp*(5+16*g)*np.sin(2*np.pi*(u-.13*i)+.8)); D.append(A(np.sin(az)*np.cos(el),np.cos(az)*np.cos(el),np.sin(el)))
    return D
RP=[0,.14,.28,.40,.56,.76,.90]
RV=np.array([[-5.2,.35,8,14],[-1.4,0,0,24],[3.0,.35,12,8],[5.9,2.2,48,-18],[6.6,6.4,72,-52],[-.6,5.0,30,-8],[-5.8,2.1,-6,4]],float)
def run_body(P,u,lean,drop=2.3,bob=.75,yaw=9,stride=1.):
    bz=-drop+bob*np.sin(2*np.pi*(2*u-.40)); pel=H[I['Pelvis']]+A(.25*sinp(u-.02),0,bz)
    P.p['Pelvis']=pel; P.R['Pelvis']=rz(-yaw*cosp(u))@ry(3*sinp(u-.02))@rx(lean*.5)
    for S,o,x in(('R',0,-.95),('L',.5,2.03)):
        y,z,pi,ti=per(RP,RV,u+o); e=P.leg(S,A(x+(-.2 if S=='R' else .2),y*stride+.3,Z0+1.62+z),ti,pi,0); err.append(e)
    P.child('Spine',rz(-yaw*.2*cosp(u))@rx(lean*.85)); P.child('Chest',rz(yaw*.8*cosp(u))@ry(-1.5*sinp(u))@rx(lean))
def ears(P,u,back=22,am=9):
    for S,k in(('R',0),('L',.06)): P.child('Ear'+S,local=rx(-back-am*np.sin(2*np.pi*(2*u-.62-k)))@ry((-3 if S=='R' else 3)))
def move(i,n):
    u=i/n; P=Pose(); run_body(P,u,13); P.child('Head',rz(1.5*cosp(u))@rx(3+2.0*np.sin(2*np.pi*(2*u-.55)))); ears(P,u)
    if FIRE:
        for S,sg in(('R',-1),('L',1)):          # pump the fists against the legs
            t=.5-.5*cosp(u-.02) if S=='R' else .5+.5*cosp(u-.02); back,fwd=A(.575+sg*4.3,2.6,22.6),A(.575+sg*2.3,-5.4,25.6)
            P.fist(S,P.pt('Chest',back+(fwd-back)*t+A(0,0,-1.6*np.sin(np.pi*t))),(1-t)*A(0,-.8,-.7)+t*A(-sg*.25,-.6,.8),A(-sg,0,0),A(sg*.35,1,-.5))
        P.scarf(stream(u)); return P.finish()
    c=P.p['Chest']-H[I['Chest']]; sw=cosp(u)
    d=un(A(-.08,-.62+.05*np.sin(2*np.pi*(2*u-.5)),.90)); err.append(P.spear(A(-6.0,-3.0+1.2*sw,21.6)+c*A(1,1,1)+A(0,0,.35*np.sin(2*np.pi*(2*u-.5))),d,A(-.5,1,-.1)))
    P.guard(4.2,-4.6-.8*sw,22.8+.4*sw,(.7,-.7,.1)); P.scarf(stream(u)); return P.finish()
def attack(i,n,run=True):
    "discharges the levelled spear, charging like the vanilla attack or standing with staggered feet like the vanilla defence"
    c3=3; w=i/n; u=(w*c3)%1; P=Pose(); shots=(5/n,(5+n/2)/n); k=0; b=[0,0,0]
    q=min((i-5)%(n//2),1e9); kick=(np.exp(-q/3.6)*(1-np.exp(-(q+.6)/.55)) if q<17 else 0.); pre=smooth(n//2-6,n//2-1,q)
    kick*=1.25; lean=18
    if run: run_body(P,u,19-7*kick+3*pre,drop=2.7,yaw=7,stride=1.02)
    else: lean=7; u=2*w; stagger(P,A(0,.9*kick-.3*pre,-1.9-.35*kick+.12*sinp(u)),4); P.child('Spine',rx(6-3*kick+2*pre))
    P.child('Spine',P.R['Spine']@rz(-3*kick)); P.child('Chest',rz((5*cosp(u) if run else 0)+12-13*kick+4*pre)@rx(lean-9*kick+3*pre)); P.child('Head',rz(2-3*kick)@rx(4-5*kick+1.5*np.sin(2*np.pi*(2*u-.55)))); ears(P,u,back=34+10*kick,am=8)
    c=P.p['Chest']-H[I['Chest']]; g=A(-4.9,-3.4,21.3)+c+A(0,4.0*kick-1.5*pre,.9*kick)+(A(0,.35*cosp(u),.25*np.sin(2*np.pi*(2*u-.5))) if run else A(0,.4,1.6))
    up=3+11*kick+(1.0*np.sin(2*np.pi*(2*u-.45)) if run else 0); d=rz(3)@A(0,-np.cos(np.radians(up)),np.sin(np.radians(up))); err.append(P.spear(g,d,A(-.55,1,.05),slip=26))
    P.guard(3.4,-5.4+.8*kick,24.6,(.45,-.9,.1)); P.scarf(stream(u,1.05,.8,3) if run else stream(u,.75,1.15))
    # one of three bolt shapes per frame, for BOLT_FRAMES frames after each discharge
    if q<BOLT_FRAMES: b[(int(q)+(0 if 5<=i<5+n//2 else 2))%3]=(1,1.12,1.05,1,1.08,.95,.85,.7)[int(q)]
    return P.finish(b)
def punch(i,n,run=False):
    "boxing stance or charge, one fireball per fist. e runs from -.35 (wound up) over 0 (guard) to 1 (arm out)"
    def body(i):
        w=i/n; P=Pose(); E={S:float(per(np.array([0,2,4.5,10,n-6.5,n-2.2])/n,[1,.97,.42,0,0,-.38],w-PUNCHES[S]/n)) for S in 'RL'}; hit={S:max(E[S],0) for S in E}; both=hit['R']+hit['L']; yaw=36*(E['R']-E['L'])
        # charging: three strides per clip, each punch thrown over the opposite leading foot
        if run: u=3*w+.05; run_body(P,u,15+4*both,drop=2.5,yaw=4); lean=16
        else: u=2*w; lean=11; stagger(P,A(0,-.4-1.3*both,-2.5-.35*both+.18*np.sin(4*np.pi*w)),4,.45*yaw)
        P.child('Spine',rz(.6*yaw)@rx(lean-3+3*both)); P.child('Chest',rz(yaw)@rx(lean+5*both)); P.child('Head',rz(.12*yaw)@rx(5+3*both)); ears(P,u,26+14*both,3 if not run else 8)
        for S,sg in(('R',-1),('L',1)):
            e=E[S]; h=hit[S]; sh=P.pt('Chest',H[I['UpArm'+S]]); g=P.pt('Chest',A(.575+sg*2.6,-4.5,27.6)); wr=g+h*(A(.575+sg*.7,sh[1]-9.0,sh[2]+.2)-g)+min(e,0)*A(-sg*2.5,-9,4.5)
            P.fist(S,wr,(1-h)*A(-sg*.25,-.6,.75)+h*A(0,-1,.02),(1-h)*A(-sg,0,-.1)+h*A(0,-.05,-1),(1-h)*A(sg*.45,.35,-1)+h*A(sg*.8,.2,-.6))
        P.scarf(stream(u) if run else stream(u,.75,1.15)); return P
    P=body(i); fire={}
    for S in 'RL':
        b='Fire'+S; q=(i-PUNCHES[S]+4)%n-4; assert PUNCHES[S]+FIRE_LIFE<n
        if q>FIRE_LIFE: P.p[b]=P.p['Spine'].copy(); P.R[b]=E3; continue
        kn=lambda P:P.pt('Hand'+S,H[I[b]])
        P.p[b]=kn(P)+A(0,-.6,0) if q<=0 else kn(body(PUNCHES[S]))+A(0,-.6-3.3*q,.03*q*q); P.R[b]=rz(10*np.sin(1.9*q))@rx(8*np.sin(2.6*q))
        fire[b]=float(np.interp(q,[-4,-3,-1,0,2,4,8,10,FIRE_LIFE],[0,.18,.34,.55,.95,1.12,1.05,.6,0]))*(1+.06*np.sin(2.4*q))
    return P.finish(fire=fire)
def stagger(P,off,lean,yaw=0):
    "left foot forward, right foot back, as in the vanilla standing attack"
    P.p['Pelvis']=H[I['Pelvis']]+off; P.R['Pelvis']=rz(yaw)@rx(lean)
    for S,a,t,pi,y in(('L',A(3.2,-4.7,1.62),16,0,10),('R',A(-2.5,4.6,2.4),2,24,-24)): err.append(P.leg(S,a+A(0,0,Z0),t,pi,y))
def training(i,n):
    "pushups on the knuckles with the vanilla rhythm: a pause at the bottom, up, down. Weapons lie beside him"
    w=i/n; P=Pose(); up=float(per([0,.40,.62,.70,.93],[0,0,1,1,.04],w)); hs=5.3+5.0*up; tl,yf=np.radians(-64),16.; hip=(H[I['ThighR']]+H[I['ThighL']])/2; sh=(H[I['UpArmR']]+H[I['UpArmL']])/2
    ank=A(0,yf,Z0+3.4); hock=ank+A(0,np.sin(tl),np.cos(tl))*np.linalg.norm(H[I['MetaR']]-H[I['FootR']]); L1,L2=13.4,np.linalg.norm(sh-hip); ph=np.arcsin((Z0+hs-hock[2])/(L1+L2)); d=A(0,-np.cos(ph),np.sin(ph)); T=rx(90-np.degrees(ph))
    P.p['Pelvis']=A(.54,0,0)+(hock+d*L1)*A(0,1,1)-(T@(hip-H[I['Pelvis']]))*A(0,1,1); P.R['Pelvis']=T
    for S,x in(('R',-1.5),('L',2.6)): err.append(P.leg(S,A(x,yf,ank[2]),-64,42,0,pole=A(0,-.2,-1)))
    P.child('Spine',T); P.child('Chest',T); P.child('Head',rx(56-np.degrees(ph)-6*up)); [P.child('Ear'+S,local=rx(-52-7*np.sin(2*np.pi*(w-.62-k)))@ry(-6 if S=='R' else 6)) for S,k in(('R',0),('L',.03))]
    for S,sg in(('R',-1),('L',1)): P.fist(S,A(.575+sg*5.0,-11.6,Z0+2.55),A(0,0,-1),A(-sg,0,0),A(sg,.9,.35))
    P.scarf([A(np.sin(z)*np.cos(e),np.cos(z)*np.cos(e),np.sin(e)) for j in range(7) for z,e in [(np.radians(5+3*j),-ph*1.1-np.radians(2+1.6*j+(1+.8*j)*np.sin(2*np.pi*(w-.05*j-.3))))]])
    if not FIRE:
        P.R['Spear']=rz(4)@ry(-288)@arc(gd,A(0,-1,0)); P.p['Spear']=A(-12.5,1,Z0+0.63); P.shield((0,0,1),(0,-1,0),(12.5,-7,Z0+1.1))
    return P.finish()
def stand(P,crouch=.35,sway=0):
    P.p['Pelvis']=H[I['Pelvis']]+A(sway,0,-crouch); P.R['Pelvis']=E3
def feet(P):
    for S in 'RL':
        a=H[I['Foot'+S]]; m=H[I['Meta'+S]]-a; err.append(P.leg(S,a.copy(),np.degrees(np.arctan2(m[1],m[2])),0,-8 if S=='R' else 8,0))
def hang(w,am=1):
    D=[]
    for i in range(7):
        q=H[I[f'Scarf{i+2}']]-H[I[f'Scarf{i+1}']] if i<6 else H[I['Scarf7']]-H[I['Scarf6']]; g=(i+1)/7; D.append(rx(am*(1+4.5*g)*np.sin(2*np.pi*(2*w-.10*i)))@ry(am*(1+4*g)*np.sin(2*np.pi*(w-.09*i)))@q)
    return D
def idle(i,n):
    w=i/n; P=Pose(); br=np.sin(2*np.pi*2*w); K=[0,.08,.20,.36,.46,.60,.78,.90]; yaw=float(per(K,[0,0,42,42,8,-44,-44,0],w)); pit=float(per(K,[0,0,-3,3,-4,2,-4,0],w)); yw=float(per(K,[0,0,42,42,8,-44,-44,0],w-.015))
    stand(P,.45+.10*br,.22*np.sin(2*np.pi*w)); P.R['Pelvis']=rz(.05*yaw); feet(P); P.child('Spine',rz(.09*yaw)@rx(1.0+.8*br)); P.child('Chest',rz(.17*yaw)@rx(.5+1.6*br),t=A(0,0,.08*br)); P.child('Head',rz(yaw)@rx(pit)@ry(-.06*yaw))
    tw=lambda c:np.exp(-((np.mod(w-c+.5,1)-.5)/.018)**2); P.child('EarR',local=rx(4*br-20*tw(.27)-14*tw(.31))@rz(.12*(yaw-yw)*10)); P.child('EarL',local=rx(4*br-20*tw(.68)-14*tw(.72))@rz(.12*(yaw-yw)*10))
    if FIRE:
        for S,sg in(('R',-1),('L',1)): P.fist(S,P.pt('Chest',A(.575+sg*5.6,-1.2,19.6)),A(sg*.12,-.3,-1),A(-sg,-.15,0),A(sg*.5,1,0))
        P.scarf(hang(w)); return P.finish()
    err.append(P.spear(gc+A(0,0,0),gd,A(-.25,1,-.2))); P.guard(4.6,-4.2,21.6+.15*br,(.6,-.8,.1)); P.scarf(hang(w)); return P.finish()
def death(i,n):
    t=i/(n-1); P=Pose(); hit=smooth(0,.16,t); f=np.clip((t-.12)/.62,0,1)**1.9; bn=.05*np.sin(np.pi*np.clip((t-.74)/.2,0,1)); fall=f-bn; ang=-88*fall-6*hit*(1-fall)
    P.p['Pelvis']=H[I['Pelvis']]+A(0,1.5*hit+4.5*fall,-.9*hit*(1-fall)-(H[I['Pelvis']][2]-Z0-3.9)*fall); P.R['Pelvis']=rx(ang)
    for S in 'RL':
        s_=-1 if S=='R' else 1; a=H[I['Foot'+S]]; err.append(P.leg(S,a+A(.5*s_*fall,-3.0*fall+(1.5 if S=='R' else 0)*fall,.4*fall+3*np.sin(np.pi*fall)*(S=='L')),7+22*fall,-28*fall,s_*(8+18*fall),.4*s_*fall))
    P.child('Spine',rx(ang-3*hit*(1-fall))); P.child('Chest',rx(ang*1.0-8*hit*(1-fall))@rz(-10*hit*(1-fall))); P.child('Head',rx(ang*.93+16*np.sin(np.pi*fall)-12*hit*(1-fall))@rz(24*fall)); 
    for S in 'RL': P.child('Ear'+S,local=rx(20*np.sin(np.pi*fall)-8*fall)@ry((-14 if S=='R' else 14)*fall))
    P.child('UpArmR',P.R['Chest']@ry(38*fall+10*hit)); P.child('ForeArmR',P.R['UpArmR']@ry(6*fall)); P.child('HandR',local=E3)
    if FIRE:
        P.child('UpArmL',P.R['Chest']@ry(-38*fall-10*hit)); P.child('ForeArmL',P.R['UpArmL']@ry(-6*fall)); P.scarf([un((1-fall)*un(h)+fall*un(A(.55+.1*j,.75,-.05))) for j,h in enumerate(hang(0,0))]); return P.finish()
    d=un((1-fall)*gd+fall*A(-.45,.89,.0)); g=P.pt('HandR',gc); g=g+fall*(A(-7.5,g[1]-3,Z0+.75)-g); g[2]=max(g[2],Z0+.3+(gc[2]-Z0)/gd[2]*max(d[2],0)); P.child('Spear',arc(gd,d)); P.p['Spear']=g
    P.guard(4.6,-4.2,21.6,(.6,-.8,.1)); a0={b:P.R[b] for b in('UpArmL','ForeArmL')}      # let go of the guard and fall with the arm flung out
    for b,e in(('UpArmL',P.R['Chest']@ry(-34)),('ForeArmL',P.R['Chest']@ry(-42))): P.child(b,a0[b]@Ro.from_rotvec(fall*Ro.from_matrix(a0[b].T@e).as_rotvec()).as_matrix())
    P.child('HandL',local=E3); P.shield(P.R['Chest']@A(.6*(1-fall),-.8,.1),P.R['Chest']@A(0,0,1)); hg=hang(0,0); P.scarf([un((1-fall)*un(h)+fall*un(A(.55+.1*j,.75,-.05))) for j,h in enumerate(hg)]); return P.finish()
CLIPS={'idle':(idle,100,True),'move':(move,16,True),'attack':(lambda i,n:punch(i,n,True),40,True) if FIRE else (attack,48,True),'defend':(punch,40,True) if FIRE else (lambda i,n:attack(i,n,False),48,True),'training':(training,56,True),'death':(death,32,False)}
SRC.mkdir(parents=True,exist_ok=True)
V=np.c_[r['v'],np.ones(len(r['v']))]; W=r['W']; nb=int(r['nbody']); out={}
for nm,(fn,n,loop) in CLIPS.items():
    err.clear(); fr=[fn(i,n) for i in range(n+1 if loop else n)]
    if loop: fr[-1]=fr[0]
    M=np.array([x[0] for x in fr]); out[nm+'_L']=np.array([x[1] for x in fr]); out[nm+'_s']=np.array([x[2] for x in fr]); q=out[nm+'_L'][:,:,3:]
    for i in range(1,len(q)): q[i]*=np.where((q[i]*q[i-1]).sum(1)<0,-1,1)[:,None]
    O=M.copy(); O[:,:,:3,:3]*=out[nm+'_s'][:,:,None,None]; O[:,:,:3,3]-=np.einsum('fbij,bj->fbi',O[:,:,:3,:3],H); S=np.einsum('vb,fbij,vj->fvi',W,O,V)[:,:,:3]
    g=S[:,:nb,2].min(1)-Z0; dv=np.linalg.norm(np.diff(S[:,:nb],axis=0),axis=2).max(1); grip=[np.linalg.norm(m[I['Spear'],:3,3]-(m[I['HandR'],:3,:3]@(gc-H[I['HandR']])+m[I['HandR'],:3,3])) for m in M] if not FIRE else [0]
    if not FIRE and nm!='training':          # the shield has to touch the arm that carries it
        near=lambda b:S[:,:nb][:,W[:nb,I[b]]>.5]; n0,gap=r['shield'][:3],[]
        for f in range(len(S)):
            R_,p_=M[f,I['Shield'],:3,:3],M[f,I['Shield'],:3,3]; d=(near('ForeArmL')[f]-p_)@(R_@n0); gap.append(d.max()); assert -.75<d.max()<.2,('shield off the arm',nm,f,d.max())
        print('shield seat',nm,round(min(gap),2),round(max(gap),2))
    print(f"{nm:7s} frames {len(fr)} ground {g.min():.2f}..{g.max():.2f} step max {dv.max():.2f} seam {dv[-1]:.2f} IK miss {max(err):.2f} grip gap {max(grip):.3f}"); np.save(SRC/f'skin_{nm}.npy',S.astype('f4')); out[nm+'_M']=M
if not FIRE: out['bolt_normal']=arc(gd,A(.05,-1,.05)).T@A(0,0,1)
rest=r['v'][:nb]; body_=np.ones(nb,bool) if FIRE else np.array(r['W'][:nb,I['Spear']]<.5)
np.savez(SRC/'clips.npz',clips=list(CLIPS),size=HEIGHT/(rest[body_][:,2].max()-Z0),**out)
blender = os.getenv('BLENDER_EXE','C:/Program Files/Blender Foundation/Blender 4.3/blender.exe')
for args in ([],['--verify']):
    subprocess.run([blender,'-b','--python-exit-code','1','-P',__file__,'--',VARIANT,*args],check=True)
    if not args:
        subprocess.run([sys.executable,str(ROOT/'agent_tools/check_mesh_tangents.py'),str(MESH),'--repair'],check=True)
