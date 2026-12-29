"""Export triangles for rig.py. blender --factory-startup -b -P geometry.py -- WORK"""
import bpy,sys,numpy as np
S=__import__('os').path.abspath(sys.argv[-1]).replace('\\','/');bpy.ops.wm.open_mainfile(filepath=S+'/atlas.blend');out={k:[] for k in('p','n','u','o','b')}
for o in bpy.context.scene.objects:
    if o.type!='MESH':continue
    m=o.data;m.calc_loop_triangles();T=len(m.loop_triangles);L=len(m.loops)
    lt=np.empty(T*3,'i');m.loop_triangles.foreach_get('loops',lt);pi=np.empty(T,'i');m.loop_triangles.foreach_get('polygon_index',pi)
    vi=np.empty(L,'i');m.loops.foreach_get('vertex_index',vi);co=np.empty(len(m.vertices)*3,'f');m.vertices.foreach_get('co',co);co=co.reshape(-1,3)
    M=np.array(o.matrix_world);co=co@M[:3,:3].T+M[:3,3]
    n=np.empty(L*3,'f');m.corner_normals.foreach_get('vector',n);n=n.reshape(-1,3)@M[:3,:3].T
    belt=o.name.startswith('belt');u=np.empty(L*2,'f');m.uv_layers['src' if belt else 'atlas'].data.foreach_get('uv',u);u=u.reshape(-1,2)
    oi=np.empty(len(m.polygons),'i');m.attributes['oid'].data.foreach_get('value',oi)
    out['p'].append(co[vi][lt].reshape(-1,3,3));out['n'].append(n[lt].reshape(-1,3,3));out['u'].append(u[lt].reshape(-1,3,2));out['o'].append(oi[pi]);out['b'].append(np.full(T,belt))
np.savez(S+'/out/geo.npz',**{k:np.concatenate(v) for k,v in out.items()})
