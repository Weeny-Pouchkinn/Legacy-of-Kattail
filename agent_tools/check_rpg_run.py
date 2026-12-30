'''Blender background test of installed RPG attack clips and weapon attachment transforms.'''
import bpy
from pathlib import Path
from mathutils import Vector
from bl_ext.user_default.io_pdx_mesh.pdx_blender import blender_import_export as io
u=Path(__file__).resolve().parents[1]/'gfx/models/units'
for s,scale in dict(human=1,puffian=1,vasmar=.76,nekeox=.78,kronk=.8).items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    folder=u/('infantry_'+s)
    stem='lok_infantry_'+s
    io.import_meshfile(str(folder/('lok_solakean_infantry.mesh' if s=='human' else stem+'.mesh')),join_materials=False)
    io.import_animfile(str(folder/(stem+'_rpg_run.anim')))
    rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
    points=[]
    for frame in (1,8,10,24,97):
        bpy.context.scene.frame_set(frame)
        m=rig.matrix_world@rig.pose.bones['Right_Hand_node'].matrix
        points.append(m.copy())
    hit=points[3]@Vector((-.075024,-17.508919,-5.0497055))*scale
    print('TEST',s,hit,points[2].translation.y-points[1].translation.y,flush=True)
    assert abs(hit.y+10)<.003 and abs(hit.z)<.003
    assert abs(points[2].translation.y-points[1].translation.y-.095)<.003
    assert (points[0].translation-points[-1].translation).length<.001
