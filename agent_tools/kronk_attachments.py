"""Blender 4.3 -b -P agent_tools/kronk_attachments.py [-- installed quick].
Sample the real idle attachment rigs. Keep the prototype's claw grip fixed.
"""
from pathlib import Path
import os
import sys
import bpy
from mathutils import Matrix as M, Vector as V
from bl_ext.user_default.io_pdx_mesh.pdx_blender import blender_import_export as io

root = Path(__file__).resolve().parents[1]
units = root / 'gfx/models/units'
game = Path(os.environ.get('HOI4_ROOT', 'C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV')) / 'gfx/models'
out = root / 'agent_tools/output/kronk_attachments'
installed = 'installed' in sys.argv
if installed:
    out = out.with_name('kronk_installed')
portrait = not installed and 'portrait' in sys.argv
if portrait:
    out = out.with_name('kronk_attachments_portrait')
out.mkdir(exist_ok=True)
quick = 'quick' in sys.argv
frames = {}
for key,path in [('vehicle',game/'units/vehicles/motorized_frame'),('artillery',game/'buildings/artillery_frame')]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    io.import_meshfile(str(path)+'.mesh',join_materials=False)
    io.import_animfile(str(path)+'_idle.anim')
    bpy.context.scene.frame_set(1)
    rig = next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
    bones = {b.name:rig.matrix_world @ b.matrix for b in rig.pose.bones}
    bones.update({o.name:o.matrix_world.copy() for o in bpy.context.scene.objects if o.type=='EMPTY'})
    print('FRAME',key,[(k,tuple(round(x,3) for x in m.translation),tuple(round(x,3) for x in m.to_scale()),tuple(round(x,3) for x in m.to_euler())) for k,m in bones.items() if k.lower() in (key,"infantry","root","vehicle","artillery")])
    frames[key] = bones


from math import sin,cos,radians
from mathutils.bvhtree import BVHTree
variant = 'portrait' if portrait else 'refined'
source = out.parent/f'kronk_claws_eight_{variant}'/f'Kronk_Claws_Eight_{variant.title()}.blend'
bpy.ops.wm.open_mainfile(filepath=str(source))
sc = bpy.context.scene
cam = sc.camera
gun = next(o for o in sc.objects if o.type=='MESH' and o.active_material and o.active_material.name=='M16')
body = [o for o in sc.objects if o.type in ('MESH','CURVE') and o!=gun and o.active_material.name!='Slate']
assert 'Dorsal shield' not in bpy.data.meshes and 'Orbital rim' in bpy.data.materials
rest = {o:o.matrix_world.copy() for o in body}
hand = bpy.data.objects.new('Right_Hand_node',None)
sc.collection.objects.link(hand)
hand.matrix_world = gun.matrix_world.copy()
gun.parent = hand
gun.matrix_basis = M.Identity(4)
origin = hand.matrix_world.copy()
print('CHECK hand',list(origin.to_scale()),len(body))
sc.render.resolution_percentage = 42 if quick else 100
sc.cycles.samples = 3 if quick else 14
sc.render.resolution_x,sc.render.resolution_y = 1060,880
sc.render.use_persistent_data = True


def model(name,clip=None):
    weapon = name in ('coilgun','rpg7','railgun')
    folder = units/('weapons' if weapon else name)
    stem = str(folder/('lok_'+name))
    old = set(sc.objects)
    io.import_meshfile(stem+'.mesh',join_materials=False)
    new = [o for o in sc.objects if o not in old]
    if clip:
        io.import_animfile(stem+'_'+clip+'.anim')
        sc.frame_set(1)
    graph = bpy.context.evaluated_depsgraph_get()
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    t = mat.node_tree
    tex = t.nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(stem+('_diffuse.dds' if weapon else '_woodland.dds'))
    t.links.new(tex.outputs[0],t.nodes.get('Principled BSDF').inputs['Base Color'])
    parts = []
    for src in new:
        if src.type!='MESH' or len(src.data.polygons)<=20:
            continue
        mesh = bpy.data.meshes.new_from_object(src.evaluated_get(graph),depsgraph=graph)
        mesh.transform(src.matrix_world)
        mesh.materials.clear()
        mesh.materials.append(mat)
        o = bpy.data.objects.new(name,mesh)
        sc.collection.objects.link(o)
        parts.append(o)
    for o in new:
        bpy.data.objects.remove(o,do_unlink=True)
    assert parts,name
    return parts


def tree(objects):
    vs,fs = [],[]
    deps = bpy.context.evaluated_depsgraph_get()
    for o in objects:
        obj = o.evaluated_get(deps)
        mesh = obj.to_mesh()
        off = len(vs)
        vs.extend(obj.matrix_world @ v.co for v in mesh.vertices)
        fs.extend(tuple(off+k for k in f.vertices) for f in mesh.polygons)
        obj.to_mesh_clear()
    return BVHTree.FromPolygons(vs,fs)


def shot(name,objects,az,el):
    a,e = radians(az),radians(el)
    way = V((sin(a)*cos(e),-cos(a)*cos(e),sin(e)))
    q = (-way).to_track_quat('-Z','Y')
    cam.rotation_euler = q.to_euler()
    bpy.context.view_layer.update()
    v = [q.inverted() @ (o.matrix_world @ V(p)) for o in objects for p in o.bound_box]
    lo,hi = [V([f(p[i] for p in v) for i in range(3)]) for f in (min,max)]
    cam.location = q @ ((lo+hi)*.5)+way*45
    cam.data.ortho_scale = max(hi.x-lo.x,(hi.y-lo.y)*1060/880)*1.09
    sc.render.filepath = str(out/(name+'.png'))
    bpy.ops.render.render(write_still=True)


def soldier(clip,number):
    prefix = units/'infantry_kronk/lok_infantry_kronk'
    old = set(sc.objects)
    io.import_meshfile(str(prefix)+'.mesh',join_materials=False)
    new = set(sc.objects)-old
    io.import_animfile(str(prefix)+'_'+clip+'.anim')
    sc.frame_set(number)
    rig = next(o for o in new if o.type=='ARMATURE')
    origin = rig.matrix_world @ rig.pose.bones['Right_Hand_node'].matrix
    src = next(o for o in new if o.type=='MESH' and len(o.data.polygons)>100)
    graph = bpy.context.evaluated_depsgraph_get()
    mesh = bpy.data.meshes.new_from_object(src.evaluated_get(graph),depsgraph=graph)
    mesh.transform(src.matrix_world)
    mesh.materials.clear()
    mat = bpy.data.materials.new(clip)
    mat.use_nodes = True
    t = mat.node_tree
    tex = t.nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(str(prefix.parent/'lok_kronk_infantry_diffuse.dds'),check_existing=True)
    t.links.new(tex.outputs[0],t.nodes.get('Principled BSDF').inputs['Base Color'])
    mesh.materials.append(mat)
    for o in new:
        bpy.data.objects.remove(o,do_unlink=True)
    obj = bpy.data.objects.new(clip,mesh)
    sc.collection.objects.link(obj)
    return obj,origin


if installed:
    for obj in body:
        bpy.data.objects.remove(obj,do_unlink=True)
    idle,origin = soldier('idle',1)
    body = [idle]
    rest = {idle:M.Identity(4)}
    hand.matrix_world = origin
    escort,transport = soldier('transport_idle',1)
    escort.hide_render = True
    assert (transport.translation-origin.translation-V((3.85,0,0))).length<.001
    assert max((a.co-b.co-V((3.85,0,0))).length for a,b in zip(escort.data.vertices,idle.data.vertices))<.001
    idle.hide_render = False


weapons = {'m16':[gun]}
for weapon in ('coilgun','railgun','rpg7'):
    weapons[weapon] = model(weapon,'loaded' if weapon=='rpg7' else None)
    for obj in weapons[weapon]:
        obj.parent = hand
        obj.matrix_basis = M.Identity(4)
for name,parts in weapons.items():
    for key,items in weapons.items():
        for o in items:
            o.hide_render = name!=key
    shot(name,body+parts,14,11)
for key,items in weapons.items():
    for obj in items:
        obj.hide_render = key!='m16'

if installed:
    idle.hide_render = True
    escort.hide_render = False
    body = [escort]
    rest = {escort:M.Identity(4)}
    origin = transport

for unit,slot,scale in [('motorized','vehicle',.6),('mechanized','vehicle',.6),
                        ('artillery','artillery',1.),('anti_air','artillery',1.6)]:
    frame = frames[slot]
    parts = model(unit,'idle' if slot=='artillery' else None)
    for obj in parts:
        obj.matrix_world = frame[slot] @ M.Scale(scale,4)
    for obj in body:
        obj.matrix_world = frame['infantry'] @ rest[obj]
    hand.matrix_world = frame['infantry'] @ origin
    bpy.context.view_layer.update()
    obstacle = tree(parts)
    hits = obstacle.overlap(tree(body+[gun]))
    print('RESULT',unit,len(hits),'overlapping triangle pairs')
    az = 9 if slot=='vehicle' else -22
    if installed:
        assert not hits,unit
        shot(unit,body+[gun]+parts,az,37)
        shot(unit+'_map',body+[gun]+parts,az,48)
        for obj in parts:
            bpy.data.objects.remove(obj,do_unlink=True)
        continue
    shot(unit,body+[gun]+parts,az,37)
    # Proposed transport clip displaces the soldier inside its own attachment.
    # Never move the supplied frame, child mesh, or held weapon in isolation.
    offset = M.Translation((3.85,0,0))
    for obj in body:
        obj.matrix_world = frame['infantry'] @ offset @ rest[obj]
    hand.matrix_world = frame['infantry'] @ offset @ origin
    bpy.context.view_layer.update()
    hits = obstacle.overlap(tree(body+[gun]))
    print('RESULT',unit,'transport',len(hits),'overlapping triangle pairs')
    assert not hits,unit
    shot(unit+'_fit',body+[gun]+parts,az,37)
    shot(unit+'_map',body+[gun]+parts,az,48)
    for obj in parts:
        bpy.data.objects.remove(obj,do_unlink=True)
