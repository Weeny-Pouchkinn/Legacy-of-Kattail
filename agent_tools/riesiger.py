"""Build the standalone Riesiger study with Blender 4.3 -b -P agent_tools/riesiger.py."""
from pathlib import Path
from math import sin, cos, tau, radians
import bpy
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
out = root / 'agent_tools/output'
out.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
materials = []
for name, color in zip(('Graphite','Armour','Plate','Rim','Void','Glass','Brass','Insignia'),
                       ('303239','626365','808080','a9a69e','13161b','233f47','c89c55','ffffff')):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = tuple((v/255)**2.2 for v in bytes.fromhex(color))+(1,)
    shader.inputs['Metallic'].default_value = .38 if len(materials)<5 else .05
    mat.diffuse_color = shader.inputs['Base Color'].default_value
    materials.append(mat)
tex = mat.node_tree.nodes.new('ShaderNodeTexImage')
tex.image = bpy.data.images.load(str(root/'gfx/flags/KTZ.tga'))
tex.image.pack()
mat.node_tree.links.new(tex.outputs[0], shader.inputs['Base Color'])
verts, faces, colors = [], [], []


def finish(name, bevel=.38):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    for m in materials:
        mesh.materials.append(m)
    uv = mesh.uv_layers.new()
    for p, c in zip(mesh.polygons, colors):
        p.material_index = c
        if c == 7:
            for i, coord in zip(p.loop_indices, ((0,0),(1,0),(1,1),(0,1))):
                uv.data[i].uv = ((-62-mesh.vertices[mesh.loops[i].vertex_index].co.x)/32, coord[1]) if name=='Railgun' else coord
    mesh.update()
    assert not mesh.validate()
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    if bevel:
        mod = obj.modifiers.new('Cast edges','BEVEL')
        mod.width = bevel
        mod.segments = 1
        mod.harden_normals = True
        obj.modifiers.new('Normals','WEIGHTED_NORMAL')
    verts.clear()
    faces.clear()
    colors.clear()


def face(points, c):
    faces.append(tuple(range(len(verts),len(verts)+len(points))))
    verts.extend(points)
    colors.append(c)


def loft(a,b,c):
    n = len(a)
    k = len(verts)
    verts.extend(a+b)
    faces.extend((tuple(reversed(range(k,k+n))),tuple(range(k+n,k+2*n))))
    for i in range(n):
        j = (i+1)%n
        faces.append((k+i,k+j,k+j+n,k+i+n))
    colors.extend([c]*(n+2))


def box(x,y,z,l,w,h,c=1,d=0,t=0):
    def ring(a,b,v):
        return [(x+i,y+j,v) for i,j in ((-a+d,-b),(a-d,-b),(a,-b+d),(a,b-d),
                (a-d,b),(-a+d,b),(-a,b-d),(-a,-b+d))] if d else [
                (x+i*a,y+j*b,v) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
    loft(ring(l/2,w/2,z-h/2),ring(l/2-t,w/2-t,z+h/2),c)


def rod(a,b,r,c=1,n=12,end=None):
    a,b = Vector(a),Vector(b)
    axis = (b-a).normalized()
    u = axis.orthogonal().normalized()
    v = axis.cross(u)
    unit = [u*cos(i*tau/n)+v*sin(i*tau/n) for i in range(n)]
    loft([a+r*p for p in unit],[b+(end or r)*p for p in unit],c)


def drum(x,y,z,h,r,c):
    rod((x,y,z),(x,y,z+h),r,c,32)


for s in (-1,1):
    for x,l in ((-155,190),(0,118),(155,190)):
        y = 71*s
        def belt(a,b,c):
            def ring(v):
                return [(x+i,y-v,z) for i,z in ((-a+19,b),(a-19,b),(a,b+15),
                        (a,32),(a-9,43-b),(-a+9,43-b),(-a,32),(-a,b+15))]
            loft(ring(-19),ring(19),c)
        belt(l/2,0,0)
        belt(l/2-3,4,4)
        for i in range(int(l/11)-3):
            xx = x+11*(i-(int(l/11)-4)/2)
            rod((xx,y,9),(xx,91*s,9),5.3,1,10)
            rod((xx,91*s,9),(xx,92*s,9),3,0,8)
        for k in (-1,1):
            xx = x+k*(l/2-13)
            for radius,c,depth in ((11,2,20),(9,0,21),(4,2,21.5)):
                rod((xx,y,26),(xx,y+depth*s,26),radius,c,16)
            for i in range(8):
                a = tau*i/8
                rod((xx+6*cos(a),91*s,26+6*sin(a)),(xx+6*cos(a),92*s,26+6*sin(a)),1.6,4,6)
        for i in range(-int((l-20)/12),int((l-20)/12)+1):
            box(x+i*6,y,42,4,40,2,1)
            if abs(i*6)<l/2-20:
                box(x+i*6,y,1,4,40,2,1)
        for k in (-1,1):
            for z in (16,22,28,32):
                box(x+k*(l/2-1),y,z,2,40,2,1)
            for i in range(1,5):
                box(x+k*(l/2-19+i*3.8),y,i*3+1,3,40,2,1)
        count = round((l-52)/24)
        pitch = (l-52)/count
        for i in range(count):
            xx = x+pitch*(i-(count-1)/2)
            box(xx,89*s,25,pitch-.6,5,21,1,1)
            box(xx,91*s,32,pitch-1,2,2,2)
            for z in (19,29):
                rod((xx-6,91*s,z),(xx-6,92.5*s,z),1,2,6)
        finish(f'Track {s} / {x}',.22)

box(0,0,51,464,169,30,1,15,6)
box(0,0,67,415,159,12,0,18)
box(0,0,79,240,167,40,1,12)
box(0,0,96,226,171,5,2,12)
for s in (-1,1):
    for i in range(-4,5):
        if abs(i)<2:
            continue
        box(i*35,s*86,54,34,10,20,2 if i%3==0 else 1,2)
        for k in (-13,13):
            box(i*35+k,s*91,59,1.5,2,1.5,3)
    for k in (-1,1):
        for i in range(6):
            box(k*65,s*84,66+i*2,62,4,1,2)
        for i in range(5):
            box(k*(37+14*i),s*85,71,1,4,13,0)
    box(0,s*86,73,60,6,38,3,1)
    face([(-s*x,s*89.2,z) for x,z in ((-28,56),(28,56),(28,90),(-28,90))],7)
finish('Citadel')
for s in (-1,1):
    for y in (-45,45):
        x = s*167
        for z,h,r,c in ((63,34,41,1),(90,2,41.5,2),(96,2,41.5,3),(98,3,27,0)):
            drum(x,y,z,h,r,c)
        box(s*205,y,80,17,31,23,2,4)
        rod((s*210,y,80),(s*242,y,80),5,0)
        rod((s*239,y,80),(s*244,y,80),6,2)
        for dy in (-6,6):
            rod((x,y+dy,99),(s*224,y+dy,110),2,1)
        drum(x,y,100,6,9,2)
        drum(211*s,y,44,21,23,1)
        rod((220*s,y,56),(250*s,y,56),2.5,0)
    box(229*s,0,50,5,39,20,0)
    for z in range(43,60,3):
        box(232*s,0,z,2,36,1,2)
    for y in (-17,17):
        box(155*s,y,74,89,1,1,3)
    for i in range(6):
        box((115+i*14)*s,0,74,7,1,1,3)
    finish(f'Batteries {s}')

box(0,0,101,181,129,5,0,20)
box(0,0,108,196,141,12,2,22,12)
box(0,0,124,99,98,25,0,13,7)
for z in (116,124,133):
    box(0,0,z,102-(z-116)*.7,101-(z-116)*.7,2,2,14)
for s in (-1,1):
    for i in range(-5,6):
        rod((i*7,51*s,114),(i*6,43*s,137),.75,2,6)
    for i in range(-7,8):
        box(i*10,66*s,106,9,3,5,0)
    for y in (-26,26):
        for z in (121,129):
            rod((0,y,z),(s*(110 if s<0 else 69),y,z),3,1)
    rod((-43,36*s,135),(-9,36*s,158),3,2)
    rod((39,36*s,135),(-9,36*s,158),3,2)
    rod((-9,30*s,156),(-9,40*s,156),9,2,16)
finish('Command deck')
box(-56,0,153,26,64,32,1,5)
for a,b,r,c in ((-51,39,17,2),(39,75,12,3),(75,197,11,2),
                 (36,41,18,1),(74,78,12,1),(103,106,12,1),(147,151,12,1),
                 (186,190,12,1),(195,198,12,1)):
    rod((a,0,155),(b,0,155),r,c,32)
rod((198,0,155),(198.3,0,155),9,4,32)
for y in (-21,21):
    rod((-49,y,171),(40,y,171),5,0)
    rod((-28,y,171),(6,y,171),6,2)
    for x in (-27,5,36):
        rod((x,y,171),(x+2,y,171),6.5,1)
rod((-62,-24,164),(-62,-24,185),.7,0)
for i in range(8):
    def corner(j,z):
        return (-62-j*4,-24+2*sin(j*.95),z-j*.45)
    face([corner(i+1,167),corner(i,167),corner(i,185),corner(i+1,185)],7)
finish('Railgun')
points = [o.matrix_world @ v.co for o in scene.objects for v in o.data.vertices]
dims = [max(p[i] for p in points)-min(p[i] for p in points) for i in range(3)]
print('Envelope',dims,'Triangles',sum(len(o.data.loop_triangles) for o in scene.objects))
assert all(abs(a-b)<.01 for a,b in zip(dims,(500,185,185)))
scene.world = bpy.data.worlds.new('Studio')
scene.world.color = (.42,.48,.56)
scene.render.engine = 'CYCLES'
scene.cycles.samples = 24
bpy.context.preferences.filepaths.save_version = 0
scene.cycles.use_denoising = False
scene.render.resolution_x = 1500
scene.render.resolution_y = 840
scene.render.resolution_percentage = 100
bpy.ops.object.light_add(type='SUN',rotation=(radians(35),radians(25),0))
bpy.context.object.data.energy = 3
bpy.context.object.data.angle = .18
bpy.ops.object.camera_add()
cam = scene.camera = bpy.context.object
cam.data.type = 'ORTHO'
cam.data.clip_end = 3000
for name,pos in [('side',(0,-800,93)),('front',(540,-755,420))]:
    cam.location = pos
    cam.rotation_euler = (Vector((0,0,88))-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale = 565 if name=='side' else 648
    scene.render.filepath = str(out/f'riesiger_{name}.png')
    if name=='front':
        for area in bpy.context.screen.areas:
            if area.type == 'VIEW_3D':
                view = area.spaces.active
                view.region_3d.view_distance = 480
                view.region_3d.view_location = (0,0,88)
                view.region_3d.view_rotation = cam.rotation_euler.to_quaternion()
                view.clip_end = 5000
                view.shading.color_type = 'TEXTURE'
                view.overlay.show_overlays = False
        bpy.ops.wm.save_as_mainfile(filepath=str(out/'riesiger.blend'))
    bpy.ops.render.render(write_still=True)
