"""Run with python agent_tools/export_thundermaster.py after building both Blender studies."""
import io
import json
import math
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'agent_tools/output/thundermaster'
OUT = ROOT / 'gfx/models/units/thundermaster'
OUT.mkdir(exist_ok=True)
FLAT = OUT.parent / 'shared_textures/lok_flat_normal.dds'
NAME = 'lok_thundermaster'
MESH = OUT / (NAME+'.mesh')
raw = (SRC/'Thundermaster.glb').read_bytes()
end = 20 + int.from_bytes(raw[12:16], 'little')
doc = json.loads(raw[20:end])
slots = [m['name'] for m in doc['materials']]


def textures():
    from PIL import Image
    atlas = Image.new('RGBA',(1024,1024))
    spec = Image.new('RGBA',atlas.size)
    for i,mat in enumerate(doc['materials']):
        pbr = mat['pbrMetallicRoughness']
        if 'baseColorTexture' in pbr:
            tex = doc['textures'][pbr['baseColorTexture']['index']]
            view = doc['bufferViews'][doc['images'][tex['source']]['bufferView']]
            offset = end + 8 + view.get('byteOffset',0)
            tile = Image.open(io.BytesIO(raw[offset:offset+view['byteLength']])).convert('RGB')
            tile = tile.resize((256,256),Image.Resampling.LANCZOS)
        else:
            rgb = tuple(round(c**(1/2.2)*255) for c in pbr['baseColorFactor'][:3])
            tile = Image.new('RGB',(256,256),rgb)
        pos = (i%4*256,i//4*256)
        atlas.paste(tile,pos)
        gloss = 99 if pbr.get('metallicFactor',1)>.25 else 46
        spec.paste(Image.new('RGBA',tile.size,(40,42,42,gloss)),pos)
    atlas.save(OUT/'thunder_diff.dds',pixel_format='DXT5')
    spec.save(OUT/'thunder_spec.dds',pixel_format='DXT5')
    Image.new('RGBA',(16,16),(128,128,255,128)).save(FLAT)


if 'bpy' not in sys.modules:
    if not all((SRC/f'Thundermaster{suffix}.blend').exists() for suffix in ('','_Run','_Idle')):
        raise FileNotFoundError('Build the attack, --idle and --run studies first')
    textures()
    blender = os.getenv('BLENDER_EXE','C:/Program Files/Blender Foundation/Blender 4.3/blender.exe')
    for args in ([],['--verify']):
        subprocess.run([blender,'-b','--python-exit-code','1','-P',__file__,'--',*args],check=True)
        if not args:
            subprocess.run([sys.executable,str(ROOT/'agent_tools/check_mesh_tangents.py'),str(MESH),'--repair'],check=True)
    sys.exit()

import bpy
from mathutils import Matrix, Vector
from bl_ext.user_default.io_pdx_mesh.pdx_blender import blender_import_export as pdx

clips = {'idle':41,'run':17,'attack':33,'death':21}
size = 3.0


def verify():
    bpy.ops.wm.open_mainfile(filepath=str(SRC/'Thundermaster_Idle.blend'),load_ui=False)
    bpy.context.scene.frame_set(1)
    grips = {n:bpy.data.objects[n].matrix_world.copy() for n in ('FrontGrip','RearGrip')}
    for m in grips.values():
        m.translation *= size
    for clip,count in clips.items():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        pdx.import_meshfile(str(MESH),join_materials=False)
        objects = bpy.context.scene.objects
        model, = [o for o in objects if o.type=='MESH']
        rig, = [o for o in objects if o.type=='ARMATURE']
        assert all(len(v.groups)==1 for v in model.data.vertices)
        images = [n.image for n in model.data.materials[0].node_tree.nodes if n.type=='TEX_IMAGE']
        assert len(images)==3 and all(i.size[0] and Path(i.filepath).is_file() for i in images)
        pdx.import_animfile(str(OUT/(NAME+'_'+clip+'.anim')))
        poses = []
        for f in range(1,count+1):
            bpy.context.scene.frame_set(f)
            pose = [b.matrix.copy() for b in rig.pose.bones]
            assert all(math.isfinite(x) for m in pose for row in m for x in row)
            poses.append(pose)
            if clip=='attack':
                front,rear = (rig.pose.bones[n].matrix @ m for n,m in grips.items())
                err = (front.translation - rear @ Vector((0,0,.41*size))).length
                assert err<.001, (f,err)
                if f==9:
                    assert rig.pose.bones['Thundermaster'].matrix.translation.y < -1.5
                if 9<=f<=14:
                    assert (rear.to_3x3() @ Vector((0,0,1))).y < -.95
            bolts = [b for b in rig.pose.bones if b.name.startswith('Discharge')]
            assert len(bolts)==3
            assert sum(b.matrix.to_scale().x>.5 for b in bolts)==int(clip=='attack' and 9<=f<=14), (clip,f)
            if f in (1,5,10,count):
                obj = model.evaluated_get(bpy.context.evaluated_depsgraph_get())
                pts = [v.co.copy() for v in obj.data.vertices]
                low = min(p.y for p in pts)
                assert (low < -12) == (clip=='attack' and f==10), (clip,f,low)
                print(clip,f,'front',round(low,2),'height',round(max(p.z for p in pts),2))
        def delta(a,b):
            return max(abs(x-y) for m,n in zip(a,b) for r,s in zip(m,n) for x,y in zip(r,s))
        assert delta(poses[0],poses[count//4])>.001
        if clip!='death':
            assert delta(poses[0],poses[-1])<.001
        print('Verified',clip,len(poses),'frames',len(rig.pose.bones),'bones',len(model.data.polygons),'triangles')


if '--verify' in sys.argv:
    verify()
    sys.exit()


def sample(filename,count):
    bpy.ops.wm.open_mainfile(filepath=str(SRC/filename),load_ui=False)
    frames = []
    for frame in range(1,count+1):
        bpy.context.scene.frame_set(frame)
        frames.append({o.name:o.matrix_world.copy() for o in bpy.context.scene.objects if o.type=='EMPTY'})
    return frames


run = sample('Thundermaster_Run.blend',17)
attack = sample('Thundermaster.blend',33)
idle = sample('Thundermaster_Idle.blend',1)[0]
# Flatten static child parts into the nearest moving joint.
def joint(o):
    while o.name.split('.')[0] in ('Pauldron','Eye','Tasset'):
        o = o.parent
    return o.name


def bone(name):
    return name.replace('.','_').replace(' ','_')


bpy.context.scene.frame_set(1)
verts,faces,uvs,groups,bind = [],[],[],{},{}
smooth = []
for obj in bpy.context.scene.objects:
    if obj.type!='MESH':
        continue
    name = joint(obj.parent)
    rest = idle[name].copy()
    if name.startswith('Discharge'):
        # Bind the arcs at full thickness, then shrink them at the spear tip between strikes.
        rest = Matrix.Translation((0,0,1.35)) @ Matrix.Rotation(math.pi/2,4,'X')
        transform = rest @ obj.matrix_local
    else:
        transform = obj.matrix_world
    bind[name] = rest
    mesh = obj.data
    offset = len(verts)
    verts.extend((transform @ v.co)*size for v in mesh.vertices)
    groups.setdefault(name,[]).extend(range(offset,len(verts)))
    tile = slots.index(mesh.materials[0].name)
    for tri in mesh.loop_triangles:
        smooth.append(mesh.polygons[tri.polygon_index].use_smooth)
        faces.append(tuple(offset+i for i in tri.vertices))
        for corner,loop in enumerate(tri.loops):
            u,v = (mesh.uv_layers.active.data[loop].uv if mesh.uv_layers.active else
                   ((.25,.25),(.75,.25),(.5,.75))[corner])
            uvs.append(((tile%4+.03+.94*u)/4,1-(tile//4+.03+.94*(1-v))/4))

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = 20
mesh = bpy.data.meshes.new(NAME)
mesh.from_pydata(verts,[],faces)
mesh.update()
mesh.polygons.foreach_set("use_smooth", smooth)
layer = mesh.uv_layers.new()
for loop,uv in zip(layer.data,uvs):
    loop.uv = uv
mat = bpy.data.materials.new('Thunder')
mat.use_nodes = True
mat[pdx.PDX_SHADER] = 'PdxMeshAdvanced'
tree = mat.node_tree
for channel,slot in [('diff','Base Color'),('n','Normal'),('spec','Roughness')]:
    node = tree.nodes.new('ShaderNodeTexImage')
    node.image = bpy.data.images.load(str(FLAT if channel == 'n' else OUT/('thunder_'+channel+'.dds')))
    tree.links.new(node.outputs[0],tree.nodes['Principled BSDF'].inputs[slot])
mesh.materials.append(mat)
model = bpy.data.objects.new(NAME,mesh)
scene.collection.objects.link(model)
rig = bpy.data.objects.new('ThunderRig',bpy.data.armatures.new('ThunderRig'))
scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
for name in ['Root']+sorted(groups):
    b = rig.data.edit_bones.new(bone(name))
    b.head,b.tail = (0,0,0),(0,1,0)
    if name!='Root':
        b.parent = rig.data.edit_bones['Root']
bpy.ops.object.mode_set(mode='OBJECT')
for name,indices in groups.items():
    model.vertex_groups.new(name=bone(name)).add(indices,1,'REPLACE')
model.parent = rig
model.modifiers.new('Skin','ARMATURE').object = rig
bpy.context.view_layer.update()
pdx.export_meshfile(str(MESH),exp_locs=False)
for clip,count in clips.items():
    rig.animation_data_clear()
    scene.frame_start,scene.frame_end = 1,count
    for i in range(count):
        frame = run[i] if clip=='run' else attack[i] if clip=='attack' else idle
        for name,rest in bind.items():
            motion = frame[name].copy()
            if name.startswith('Discharge'):
                scale = 1 if motion.to_scale().x>.5 else .001
                motion = Matrix.Translation(motion.translation) @ motion.to_quaternion().to_matrix().to_4x4() @ Matrix.Scale(scale,4)
            matrix = motion @ rest.inverted()
            if clip=='idle' and name not in ('Thundermaster','Hip','Hip.001','Knee','Knee.001','Ankle','Ankle.001'):
                wave = math.sin(2*math.pi*i/(count-1))
                matrix = Matrix.Translation((0,0,.022*wave)) @ matrix
            if clip=='death':
                t = min(1,i/16)
                matrix = Matrix.Translation((0,0,.34*t)) @ Matrix.Rotation(-1.51*t*t,4,'X') @ matrix
            matrix.translation *= size
            pb = rig.pose.bones[bone(name)]
            pb.matrix_basis = matrix
            for prop in ('location','rotation_quaternion','scale'):
                pb.keyframe_insert(data_path=prop,frame=i+1)
    scene.frame_set(1)
    pdx.export_animfile(str(OUT/(NAME+'_'+clip+'.anim')),frame_start=1,frame_end=count)
