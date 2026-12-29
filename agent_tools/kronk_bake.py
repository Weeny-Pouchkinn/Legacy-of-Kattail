"""Blender 4.3: run on output/kronk_motion/Kronk_Motion.blend before install_kronk.py."""
from pathlib import Path
import bpy
import numpy as np

out = Path(__file__).resolve().parent/'output/kronk_game'
out.mkdir(exist_ok=True)
sc = bpy.context.scene
sc.frame_set(1)
controls = sorted([o for o in sc.objects if o.type=='EMPTY' and o.name!='Muzzle flash' and o.children],key=lambda o:o.name)
names = [o.name for o in controls]
assert len(names)==32,names
gun = next(o for o in sc.objects if o.type=='MESH' and o.active_material.name=='M16')
assert gun.parent.name=='Rifle and pincers'
poses = []
for k in range(216):
    sc.frame_set(k+1)
    poses.append([np.array(o.matrix_world) for o in controls])
np.savez(out/'motion.npz',names=names,poses=poses,hand=np.array(gun.matrix_basis))
sc.frame_set(1)
bpy.ops.object.select_all(action='DESELECT')
parts = []
for i,ctrl in enumerate(controls):
    for o in sorted(ctrl.children,key=lambda o:o.name):
        if o==gun:
            continue
        o.parent = None
        if o.type=='CURVE':
            o.data.resolution_u = 3
            o.data.bevel_resolution = 1
        for mod in o.modifiers:
            if mod.type=='BEVEL':
                mod.segments = 1
            if mod.type=='SUBSURF':
                mod.levels = 1
        parts.append((i,o))
kept = {p for _,p in parts}
for o in list(sc.objects):
    if o not in kept:
        bpy.data.objects.remove(o,do_unlink=True)
bpy.context.view_layer.update()
for i,o in parts:
    o.select_set(True)
bpy.context.view_layer.objects.active = parts[0][1]
bpy.ops.object.convert(target='MESH')
for i,o in parts:
    mesh = o.data
    mesh.calc_loop_triangles()
    if o.name.startswith('Eye'):
        count = 108
    else:
        # Allocate more of the budget to silhouette and facial features.
        d = max(o.dimensions)
        count = min(320,max(16, 16+int(35*d)))
        if names[i]=='Head':
            count = min(470,max(28, int(count*1.6)))
        if len(mesh.vertices)==8:
            count = 12
    if len(mesh.loop_triangles)>count:
        o.modifiers.new('Reduce','DECIMATE').ratio = count/len(mesh.loop_triangles)
    o.modifiers.new('Triangles','TRIANGULATE')
    o.vertex_groups.new(name='bone%d'%i).add(list(range(len(mesh.vertices))),1,'REPLACE')
bpy.ops.object.convert(target='MESH')
bpy.ops.object.join()
obj = bpy.context.object
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
mesh = obj.data
print('BUILD reduced',len(mesh.vertices),len(mesh.polygons),flush=True)
for poly in mesh.polygons:
    poly.use_smooth = True
while mesh.uv_layers:
    mesh.uv_layers.remove(mesh.uv_layers[0])
mesh.uv_layers.new(name='Atlas',do_init=False)
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_mode(type='FACE')
bpy.ops.mesh.reveal()
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.delete_loose()
bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.object.mode_set(mode='OBJECT')
bpy.context.view_layer.update()
for f in mesh.polygons:
    f.select = True
bpy.ops.object.mode_set(mode='EDIT')
print('BUILD unwrap',bpy.ops.uv.smart_project(angle_limit=1.12,island_margin=.002,scale_to_bounds=True),flush=True)
bpy.ops.object.mode_set(mode='OBJECT')
mesh = obj.data
mesh.calc_loop_triangles()
tri = np.array([t.vertices[:] for t in mesh.loop_triangles])
uv = np.array([u.uv[:] for u in mesh.uv_layers.active.data])
corners = np.array([t.loops[:] for t in mesh.loop_triangles])
coverage = np.abs(np.linalg.det(uv[corners][:,1:]-uv[corners][:,:1])).sum()*.5
print('BUILD coverage',coverage,uv.min(),uv.max(),flush=True)
assert .18<coverage<1
bone = [int(obj.vertex_groups[v.groups[0].group].name[4:]) for v in mesh.vertices]
pos = np.array([v.co[:] for v in mesh.vertices])
norm = np.array([v.normal[:] for v in mesh.vertices])
assert np.all(np.ptp(np.array(bone)[tri],axis=1)==0)
assert len(set(bone))==len(names)
np.savez(out/'geometry.npz',pos=pos,norm=norm,tri=tri,uv=uv[corners],bone=bone)
print('BUILD geometry',pos.min(0),pos.max(0),uv.min(0),uv.max(0),flush=True)
sc.render.engine='CYCLES'
sc.cycles.samples=3
sc.render.bake.margin=5
sc.render.bake.use_clear=True
sc.render.bake.use_selected_to_active=False
image=bpy.data.images.new('Kronk base',width=1024,height=1024,alpha=False)
for mat in set(mesh.materials):
    t = mat.node_tree
    bs = t.nodes.get('Principled BSDF')
    target = t.nodes.new('ShaderNodeTexImage')
    target.image = image
    t.nodes.active = target
    # Retain soft contact shadows even on the lowest game lighting setting.
    ao = t.nodes.new('ShaderNodeAmbientOcclusion')
    ao.inputs['Distance'].default_value=.68
    ao.samples=5
    mix=t.nodes.new('ShaderNodeMixRGB')
    mix.blend_type='MULTIPLY'
    mix.inputs[0].default_value=.48
    base=bs.inputs['Base Color']
    if base.is_linked:
        t.links.new(base.links[0].from_socket,mix.inputs[1])
    else:
        mix.inputs[1].default_value=base.default_value
    t.links.new(ao.outputs['AO'],mix.inputs[2])
    emit=t.nodes.new('ShaderNodeEmission')
    t.links.new(mix.outputs[0],emit.inputs[0])
    t.links.new(emit.outputs[0],t.nodes.get('Material Output').inputs[0])

def rgb(code):
    return [((int(code[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4)]+[1]

(out/'maps').mkdir(exist_ok=True)
for season,colors in {
    'woodland':None,
    'desert':'684f38 897d56 a6916a bba881 7c5f41 a18b64 534532',
    'snow':'585c56 767e6b a0a59e c9ccc7 716350 b6b9b5 535752',
    'grey':'5c5f60 5c5f60 5c5f60 5c5f60 5c5f60 717475 343839',
}.items():
    if colors:
        palette=colors.split()
        ramp=next(n for n in bpy.data.materials['Woodland'].node_tree.nodes if n.type=='VALTORGB')
        for stop,c in zip(ramp.color_ramp.elements,palette):
            stop.color=rgb(c)
        for label,c in zip(('Olive webbing','Binding'),palette[5:]):
            mix=next(n for n in bpy.data.materials[label].node_tree.nodes if n.type=='MIX_RGB')
            mix.inputs[1].default_value=rgb(c)
    bpy.ops.object.bake(type='EMIT')
    image.filepath_raw=str(out/'maps'/(season+'.png'))
    image.file_format='PNG'
    image.save()
    print('BUILD baked',season,flush=True)
