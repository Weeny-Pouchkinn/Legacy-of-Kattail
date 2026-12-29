"""Convert the credited Low Poly M16 GLB with Python, Pillow and Blender 4.3."""
from pathlib import Path
import numpy as np
import struct, sys, json, io, subprocess, tempfile, os

if '--simplify-m16' in sys.argv:
    import bpy, bmesh
    folder = Path(sys.argv[-1])
    for path in folder.glob('part*.npz'):
        src = np.load(path)
        mesh = bpy.data.meshes.new('part')
        mesh.from_pydata(src['a'].tolist(), [], src['tri'].tolist())
        mesh.update()
        layer = mesh.uv_layers.new()
        for loop in mesh.loops:
            layer.data[loop.index].uv = src['uv'][loop.vertex_index]
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=.00001)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new('part',mesh)
        bpy.context.collection.objects.link(obj)
        mod = obj.modifiers.new('reduce','DECIMATE')
        mod.ratio = min(1.,float(src['target'])/max(len(mesh.polygons),1))
        mod.use_collapse_triangulate = True
        ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        result = ev.to_mesh()
        result.calc_loop_triangles()
        coords = [(list(result.vertices[i].co),list(result.uv_layers.active.data[l].uv))
                  for tri in result.loop_triangles for i,l in zip(tri.vertices,tri.loops)]
        np.save(path.with_suffix('.npy'), np.array([a+b for a,b in coords]))
        ev.to_mesh_clear()
    sys.exit(0)

from PIL import Image
out = Path(__file__).resolve().parents[1] / 'gfx/models/units/weapons'
out.mkdir(exist_ok=True)
source = Path(sys.argv[1]) if len(sys.argv)>1 else Path.home()/'Downloads/low_poly_m16.glb'
d=source.read_bytes()
j=json.loads(d[20:20+struct.unpack_from('<I',d,12)[0]])

assert j['nodes'][4]['name']=='M16A2' and '58af6360d8864eb79f47638fe8d94378' in j['asset']['extras']['source']
buf=d[28+struct.unpack_from('<I',d,12)[0]:]
def acc(i):
 a=j['accessors'][i];v=j['bufferViews'][a['bufferView']]
 return np.frombuffer(buf,{5126:'<f',5123:'<H',5125:'<I',5121:'B'}[a['componentType']],a['count']*{'VEC3':3,'VEC2':2,'SCALAR':1}[a['type']],v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(a['count'],-1)
def walk(i,m):
 n=j['nodes'][i]
 m=m@np.array(n.get('matrix',np.eye(4))).reshape(4,4).T
 if 'mesh' in n:
  p=j['meshes'][n['mesh']]['primitives'][0]
  yield p,acc(p['attributes']['POSITION'])@m[:3,:3].T+m[:3,3]
 for c in n.get('children',[]):yield from walk(c,m)

atlas=Image.new('RGBA',(1024,1024))
for i,mat in enumerate(j['materials'][:9]):
    tex=j['textures'][mat['pbrMetallicRoughness']['baseColorTexture']['index']]
    v=j['bufferViews'][j['images'][tex['source']]['bufferView']]
    im=Image.open(io.BytesIO(buf[v['byteOffset']:v['byteOffset']+v['byteLength']])).convert('RGB')
    tile=np.pad(np.asarray(im.resize((330,330))),((5,5),(5,5),(0,0)),mode='edge')
    atlas.paste(Image.fromarray(tile),(340*(i%3),340*(i//3)))
atlas.putalpha(0)
atlas.save(out/'lok_m16_diff.dds')
Image.new('RGBA',(16,16),(128,128,255,128)).save(out.parent/'shared_textures/lok_flat_normal.dds')
Image.new('RGBA',(16,16),(40,42,42,100)).save(out/'lok_m16_spec.dds')

points, normals, tangents, uv, triangles = [], [], [], [], []
with tempfile.TemporaryDirectory(dir=out.parents[3]/'agent_tools/scratch') as tmp:
    for k,(p,a) in enumerate(walk(4,np.eye(4))):
        i=p['material']
        if k not in (0,1,2,3,7,11,25,39,40,41,42,43,44,45,46,47):
            continue
        coords=(acc(p['attributes']['TEXCOORD_0'])*330+[5+340*(i%3),5+340*(i//3)])/1024
        if k==40:
            a[:,2]=np.where(a[:,2]>-2,0,a[:,2]-.35)
        a=(a-[0,0,6.1])*.134
        a[:,0]*=1.23
        target={0:164,2:90,11:70,40:32,41:78,42:64,43:68,44:26,45:112,46:320,47:38}.get(k,24)
        np.savez(Path(tmp)/f'part{k:02}.npz',a=a,tri=acc(p['indices']).reshape(-1,3),uv=coords,target=target)
    blender=os.getenv('BLENDER_EXE','C:/Program Files/Blender Foundation/Blender 4.3/blender.exe')
    subprocess.run([blender,'-b','--factory-startup','--python-exit-code','1','-P',__file__,'--','--simplify-m16',tmp],check=True)
    for path in sorted(Path(tmp).glob('*.npy')):
        for face in np.load(path).reshape(-1,3,5):
            v=face[:,:3]
            t=v[1]-v[0]
            n=np.cross(t,v[2]-v[0])
            if np.linalg.norm(n)<1e-10:
                continue
            n/=np.linalg.norm(n)
            t/=np.linalg.norm(t)
            start=len(points)
            triangles.append([start,start+1,start+2])
            points.extend(v)
            normals.extend([n]*3)
            tangents.extend([[*t,1]]*3)
            uv.extend(face[:,3:])
assert 400<len(triangles)<1600
def prop(name, kind, value):
    data = b'!'+bytes([len(name)])+name.encode()+kind.encode()
    if kind == 's':
        return data+struct.pack('<II',1,len(value)+1)+value.encode()+b'\0'
    arr = np.asarray(value, dtype='<'+kind)
    return data+struct.pack('<I',arr.size)+arr.tobytes()


data = b'@@b@'+prop('pdxasset','i',[1,0])+b'[object\0[[lok_m16\0[[[mesh\0'
for key,values in [('p',points),('n',normals),('ta',tangents),('u0',uv)]:
    data += prop(key,'f',values)
data += prop('tri','i',triangles)+b'[[[[aabb\0'
data += prop('min','f',np.min(points,0))+prop('max','f',np.max(points,0))
data += b'[[[[material\0'+prop('shader','s','PdxMeshAdvanced')

for key in ('diff','n','spec'):
    data += prop(key,'s','lok_flat_normal.dds' if key == 'n' else 'lok_m16_'+key+'.dds')
data += b'[locator\0'
for name,pos in [('muzzle',[0,.269,-3.48]),('cartridge',[.10,.23,-.56])]:
    data += b'[['+name.encode()+b'\0'+prop('p','f',pos)+prop('q','f',[0,0,0,-1])
(out/'lok_m16.mesh').write_bytes(data)
print(len(triangles),'triangles')
