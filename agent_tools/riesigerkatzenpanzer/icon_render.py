"""Side view on a clear background for the icons: blender --factory-startup -b -P icon_render.py -- WORK OUT.png"""
import bpy,sys,numpy as np
import os;S,out=(os.path.abspath(x) for x in sys.argv[sys.argv.index('--')+1:][:2])
sk=np.load(S+'/out/skin.npz');G=np.array([[0,1,0],[0,0,1],[-1,0,0.]])
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
m=bpy.data.materials.new('b');m.use_nodes=True;t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(S+'/out/lok_riesigerkatzenpanzer.png');b=m.node_tree.nodes['Principled BSDF'];m.node_tree.links.new(t.outputs[0],b.inputs['Base Color']);b.inputs['Roughness'].default_value=.6
dark=bpy.data.materials.new('t');dark.use_nodes=True;dark.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.05,.05,.05,1)
lo,hi=[],[]
for pre in('m_','t_'):
    p=sk[pre+'p']@G;tri=sk[pre+'tri'][:,::-1];keep=(p[tri][:,:,2].max(1)>.05)&~((np.abs(p[tri].mean(1))<.6).all(1)) if pre=='m_' else np.ones(len(tri),bool)
    if pre=='m_': q=p[tri];keep=(q[:,:,2].max(1)>.05)&~((np.abs(q[:,:,0]).max(1)<.62)&(np.abs(q[:,:,1]).max(1)<.3)&(np.abs(q[:,:,2]-3).max(1)<.3))   # neither cracks nor stowed missiles
    tri=tri[keep];me=bpy.data.meshes.new(pre);me.from_pydata(p.tolist(),[],tri.tolist());u=sk[pre+'u0'][tri.ravel()].copy();u[:,1]=1-u[:,1];me.uv_layers.new().data.foreach_set('uv',u.ravel().astype('f'));me.materials.append(m if pre=='m_' else dark);o=bpy.data.objects.new(pre,me);sc.collection.objects.link(o);v=p[np.unique(tri)];lo.append(v.min(0));hi.append(v.max(0))
lo,hi=np.min(lo,0),np.max(hi,0);c=(lo+hi)/2;print('SIZE',lo.round(2),hi.round(2))
cam=bpy.data.cameras.new('c');cam.type='ORTHO';cam.ortho_scale=(hi-lo)[0]*1.08;co=bpy.data.objects.new('c',cam);co.location=(c[0],-60,c[2]);co.rotation_euler=(np.pi/2,0,0);sc.collection.objects.link(co);sc.camera=co
su=bpy.data.lights.new('s','SUN');su.energy=4;so=bpy.data.objects.new('s',su);so.rotation_euler=(.8,-.35,0);sc.collection.objects.link(so)
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[1].default_value=.8
sc.render.engine='BLENDER_EEVEE_NEXT';sc.render.film_transparent=True;sc.render.resolution_x,sc.render.resolution_y=1000,700;sc.view_settings.view_transform='Standard';sc.render.filepath=out;sc.render.image_settings.color_mode='RGBA';bpy.ops.render.render(write_still=True)
