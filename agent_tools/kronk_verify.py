"""Blender 4.3 -b -P agent_tools/kronk_verify.py [-- quick]. Reimport the installed mesh and clips."""
import bpy
import numpy as np
from pathlib import Path
from math import sin,cos,radians
from mathutils import Vector as V, Matrix as M
import sys
from bl_ext.user_default.io_pdx_mesh.pdx_blender import blender_import_export as io

root=Path(__file__).resolve().parents[1]
units=root/'gfx/models/units'
folder=units/'infantry_kronk'
out=root/'agent_tools/output/kronk_game'
quick='quick' in sys.argv
stem='lok_infantry_kronk'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
io.import_meshfile(str(folder/(stem+'.mesh')),join_materials=False)
rig=next(o for o in sc.objects if o.type=='ARMATURE')
body=next(o for o in sc.objects if o.type=='MESH' and len(o.data.polygons)>100)
for o in sc.objects:
    o.hide_render=o!=body
assert len(rig.pose.bones)==34
print('BUILD rig',len(rig.pose.bones),len(body.data.vertices),body.data.materials[0].name,flush=True)
files=['lok_kronk_infantry_diffuse'+s+'.dds' for s in ('','_desert','_snow')]+['lok_kronk_grey_uniform.dds']


def paint(o,path):
    m=bpy.data.materials.new(path.stem)
    m.use_nodes=True
    t=m.node_tree
    tex=t.nodes.new('ShaderNodeTexImage')
    tex.image=bpy.data.images.load(str(path),check_existing=True)
    bs=t.nodes.get('Principled BSDF')
    bs.inputs['Roughness'].default_value=.55
    t.links.new(tex.outputs[0],bs.inputs[0])
    o.data.materials.clear()
    o.data.materials.append(m)
    return tex


tex=paint(body,folder/files[0])
old=set(sc.objects)
io.import_meshfile(str(units/'weapons/lok_m16.mesh'),join_materials=False)
gun=next(o for o in sc.objects if o not in old and o.type=='MESH' and len(o.data.polygons)>20)
for o in set(sc.objects)-old:
    o.hide_render=o!=gun
gun.parent=None
paint(gun,units/'weapons/lok_m16_diff.dds')
sc.world=bpy.data.worlds.new('Studio')
sc.world.color=(.35,.39,.45)
bpy.ops.mesh.primitive_plane_add(size=2000)
floor=bpy.context.object
mat=bpy.data.materials.new('Slate')
mat.diffuse_color=(.21,.26,.28,1)
floor.data.materials.append(mat)
for pos,power,tint,size in [((-6,-9,14),2100,(1,.86,.71),6),((6,-6,9),1050,(.72,.84,1),5),((2,6,12),2600,(.8,.91,1),5)]:
    bpy.ops.object.light_add(type='AREA',location=pos)
    light=bpy.context.object
    light.data.energy,light.data.color,light.data.size=power,tint,size
    light.rotation_euler=(V((0,0,4))-light.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add()
cam=sc.camera=bpy.context.object
cam.data.type='ORTHO'
sc.render.engine='CYCLES'
sc.cycles.samples=3 if quick else 18
sc.cycles.max_bounces=2
sc.cycles.use_denoising=False
sc.render.use_persistent_data=True
sc.view_settings.look='AgX - Medium High Contrast'
sc.render.resolution_percentage=50 if quick else 100
sc.render.resolution_x,sc.render.resolution_y=900,840


def shot(name,a,e,width=11,center=(0,0,4.35)):
    a,e=radians(a),radians(e)
    vec=V((sin(a)*cos(e),-cos(a)*cos(e),sin(e)))
    cam.location=V(center)+vec*36
    cam.rotation_euler=(-vec).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=width
    sc.render.filepath=str(out/(name+'.png'))
    bpy.ops.render.render(write_still=True)


source=np.load(out/'motion.npz')
assert len(rig.pose.bones)==len(source['names'])+2
for key,k in [('move',7),('charge_mg_shoot',6),('attack',6),('retreat',6),('training',24),('death',36),('idle',0)]:
    if rig.animation_data:
        rig.animation_data_clear()
    io.import_animfile(str(folder/(stem+'_'+key+'.anim')))
    sc.frame_set(k+1)
    gun.matrix_world=rig.matrix_world @ rig.pose.bones['Right_Hand_node'].matrix
    bpy.context.view_layer.update()
    graph=bpy.context.evaluated_depsgraph_get()
    obj=body.evaluated_get(graph)
    pts=np.array([obj.matrix_world@v.co for v in obj.data.vertices])
    print('BUILD pose',key,pts.min(0).round(2),pts.max(0).round(2),list(gun.location),flush=True)
    if key in ('move','charge_mg_shoot','attack'):
        start,period={'move':(0,24),'charge_mg_shoot':(72,18),'attack':(144,0)}[key]
        for j,label in enumerate(source['names']):
            bone=rig.pose.bones[label.lower().replace('-1','r').replace(' ','_')]
            actual=np.array(rig.matrix_world @ bone.matrix @ bone.bone.matrix_local.inverted())
            expected=source['poses'][start+k,j].copy()
            if period:
                expected[1,3]+=1.72*k/period
            assert np.max(np.abs(actual-expected))<.001,(key,label,actual,expected)
        weapon=source['poses'][start+k,list(source['names']).index('Rifle and pincers')]@source['hand']
        if period:
            weapon[1,3]+=1.72*k/period
        assert np.max(np.abs(np.array(gun.matrix_world)-weapon))<.001
    if key=='idle':
        for i,label in enumerate(('Forest','Desert','Snow','Grey')):
            tex.image=bpy.data.images.load(str(folder/files[i]),check_existing=True)
            shot(label,24,12)
        tex.image=bpy.data.images.load(str(folder/files[0]),check_existing=True)
        shot('map',-28,48,11,(0,0,4))
    else:
        shot(key,-48 if key in ('charge_mg_shoot','attack') else 24,21,12)
