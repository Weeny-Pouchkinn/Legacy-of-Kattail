"""Prototype modern city meshes. Run modern_textures.py first, then:
blender -b --python-exit-code 1 -P modern_build.py -- "<HOI4 install>"
Exports PDX meshes and renders the old and new look to agent_tools/output/modern_cities."""
from pathlib import Path
import json
import math
import random
import sys
import bpy
from mathutils import Vector
from bl_ext.user_default.io_pdx_mesh.pdx_blender import blender_import_export as pdx

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'agent_tools/output/modern_cities'
VAN = Path(sys.argv[-1]) / 'gfx/models/buildings'
random.seed(11)
SINK = -.06                                                 # foundations, for sloping ground
# World size covered by one 128 px facade cell.
SPAN = {0: (.6, 1.1), 1: (.6, 1.1), 2: (.6, .6), 3: (.6, .6), 4: (.5, .4), 5: (.3, .13), 6: (.8, .3), 7: (.7, .14)}
verts, faces, uvs = [], [], []


def quad(pts, c, u=1., v=1.):
    """Face with UVs anchored at the top left of an atlas cell. Points run bottom left, right, top."""
    k = len(verts)
    verts.extend(pts)
    faces.append(tuple(range(k, k + len(pts))))
    corner = [(0, v), (u, v), (u, 0), (0, 0)] if len(pts) == 4 else [(0, v), (u, v), (u / 2, 0)]
    for a, b in corner:
        uvs.append(((c % 4 + .02 + .96 * a) / 4, 1 - (c // 4 + .02 + .96 * b) / 4))


def prism(base, top, z0, z1, wall, roof):
    """Vertical or tapered prism between two counter-clockwise outlines."""
    n = len(base)
    for i in range(n):
        a, b, c, d = base[i], base[(i + 1) % n], top[(i + 1) % n], top[i]
        w, h = math.dist(a, b), z1 - z0
        sw, sh = SPAN.get(wall, (1, 1))
        quad([(*a, z0), (*b, z0), (*c, z1), (*d, z1)], wall, min(1, w / sw), min(1, h / sh))
    if roof is None:
        return
    if n == 4:
        quad([(*p, z1) for p in top], roof)
    else:
        cx, cy = sum(p[0] for p in top) / n, sum(p[1] for p in top) / n
        for i in range(n):
            quad([(*top[i], z1), (*top[(i + 1) % n], z1), (cx, cy, z1)], roof, .3, .3)


def rect(x, y, w, d):
    return [(x - w / 2, y - d / 2), (x + w / 2, y - d / 2), (x + w / 2, y + d / 2), (x - w / 2, y + d / 2)]


def box(x, y, w, d, h, wall, roof=8, z=SINK, top=1.):
    prism(rect(x, y, w, d), rect(x, y, w * top, d * top), z, h, wall, roof)


def house(x, y, w, d, h, roof, turn):
    if turn:
        w, d = d, w
    box(x, y, w, d, h, 5, None)
    r = h + min(w, d) * .38
    a, b, c, e = [(*p, h) for p in rect(x, y, w, d)]
    if w >= d:
        p, q = (x - w / 2, y, r), (x + w / 2, y, r)
        for f in ([a, b, q, p], [c, e, p, q]):
            quad(f, roof)
        quad([b, c, q], 5, .5, .5), quad([e, a, p], 5, .5, .5)
    else:
        p, q = (x, y - d / 2, r), (x, y + d / 2, r)
        for f in ([b, c, q, p], [e, a, p, q]):
            quad(f, roof)
        quad([a, b, p], 5, .5, .5), quad([c, e, q], 5, .5, .5)


def tier1():                                               # detached and terraced suburbs
    for i in range(3):
        for j in range(4):
            if (i, j) != (1, 2):
                house(-.58 + i * .58, -.66 + j * .44, .3, .2, .09, random.choice((12, 12, 13)), random.random() < .3)


def tier2():                                               # mid-rise housing, retail, small industry
    box(-.55, -.5, .55, .2, .3, 3, 10); box(-.72, .02, .2, .55, .26, 4, 8); box(.1, -.55, .3, .3, .36, 3, 9)
    box(.6, -.45, .4, .5, .15, 6, 11); box(-.05, .15, .5, .34, .13, 7, 10); box(.62, .3, .22, .6, .33, 4, 8)
    box(-.2, .66, .75, .2, .28, 3, 11)


def fill(taken, seed, low, high):
    """Mid-rise blocks on the free lots of a 4 x 4 grid, so towers stand in a city and not on a lawn."""
    r = random.Random(seed)
    for i in range(4):
        for j in range(4):
            if (i, j) in taken or r.random() < .08:
                continue
            box(-.69 + i * .46 + r.uniform(-.03, .03), -.69 + j * .46 + r.uniform(-.03, .03), r.uniform(.26, .38),
                r.uniform(.26, .38), r.uniform(low, high), r.choice((2, 3, 3, 4, 0)), r.choice((8, 8, 9, 10, 11)))


def tier3():                                               # business district
    box(-.46, -.46, .72, .72, .1, 7, 9); box(-.46, -.46, .4, .3, .56, 2, 8, .1)
    fill({(0, 0), (0, 1), (1, 0), (1, 1)}, 3, .2, .42)


def tier4():                                               # high-rise
    box(.46, -.46, .74, .74, .1, 7, 9); box(.46, -.46, .32, .38, .86, 0, 8, .1)
    box(-.69, .69, .32, .32, .66, 1, 8); box(-.69, .69, .2, .2, .76, 1, 14, .66)
    fill({(2, 0), (3, 0), (2, 1), (3, 1), (0, 3)}, 4, .26, .54)


def tier5():                                               # skyline landmark cluster
    box(-.46, -.46, .78, .78, .12, 7, 9); box(-.46, -.46, .44, .44, .78, 0, 8, .12)
    box(-.46, -.46, .32, .32, 1.1, 0, 8, .78); box(-.46, -.46, .2, .2, 1.28, 0, 8, 1.1)
    box(-.46, -.46, .03, .03, 1.48, 15, None, 1.28, .2)
    ring = [(.62 + .2 * math.cos(math.tau * i / 10), .6 + .2 * math.sin(math.tau * i / 10)) for i in range(10)]
    prism(ring, ring, SINK, .88, 1, 14)
    fill({(0, 0), (0, 1), (1, 0), (1, 1), (3, 3)}, 5, .32, .66)


def material(name, files, shader):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m[pdx.PDX_SHADER] = shader
    t = m.node_tree
    for f, slot in zip(files, ('Base Color', 'Normal', 'Roughness')):
        node = t.nodes.new('ShaderNodeTexImage')
        node.image = bpy.data.images.load(str(OUT / f))
        t.links.new(node.outputs[0], t.nodes['Principled BSDF'].inputs[slot])
    return m


bpy.ops.wm.read_factory_settings(use_empty=True)
budget = {}
for i, make in enumerate((tier1, tier2, tier3, tier4, tier5), 1):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    verts, faces, uvs = [], [], []
    make()
    name = f'modern_city_{i:02}'
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    for loop, uv in zip(me.uv_layers.new().data, uvs):
        loop.uv = uv
    me.materials.append(material('modern_city', ['modern_city_diffuse.dds', 'modern_city_normal.dds',
                                                 'modern_city_specular.dds'], 'PdxMeshAdvancedSnow'))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.context.view_layer.update()
    pdx.export_meshfile(str(OUT / f'{name}.mesh'), exp_skel=False, exp_locs=False)
    me.calc_loop_triangles()
    budget[name] = (len(me.loop_triangles), round(max(v[2] for v in verts), 2))
print('BUDGET', budget)

# ---------------------------------------------------------------- comparison renders, using the exported files
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
data = json.loads((OUT / 'placement.json').read_text())
W, H = data['w'], data['h']


def load(path, scale):
    before = set(bpy.data.objects)
    pdx.import_meshfile(str(path), join_materials=False)
    made = [o for o in bpy.data.objects if o not in before]
    out = []
    for o in made:
        if o.type == 'MESH':
            me = o.data.copy()
            me.transform(o.matrix_world)
            me.transform(__import__('mathutils').Matrix.Scale(scale, 4))
            out.append(me)
    for o in made:
        bpy.data.objects.remove(o)
    return out


def shade(meshes, d, n, name):
    """Plain preview material: diffuse map, with the glow channel available for night."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    b = t.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = .6
    a = t.nodes.new('ShaderNodeTexImage')
    a.image = bpy.data.images.load(str(d))
    t.links.new(a.outputs[0], b.inputs['Base Color'])
    if n:
        g = t.nodes.new('ShaderNodeTexImage')
        g.image = bpy.data.images.load(str(n))
        g.image.colorspace_settings.name = 'Non-Color'
        s = t.nodes.new('ShaderNodeSeparateColor')
        k = t.nodes.new('ShaderNodeMath')
        k.operation = 'MULTIPLY'
        k.inputs[1].default_value = 0
        k.name = 'night'
        t.links.new(g.outputs[0], s.inputs[0])
        t.links.new(s.outputs[2], k.inputs[0])
        t.links.new(k.outputs[0], b.inputs['Emission Strength'])
        t.links.new(a.outputs[0], b.inputs['Emission Color'])  # the game glows in the diffuse colour
    for me in meshes:
        me.materials.clear()
        me.materials.append(m)
    return m


old = [load(VAN / f'city_4_0{i}.mesh', s) for i, s in ((1, 1.4), (2, 1.8), (3, 1.8), (4, 2.))]
new = [load(OUT / f'modern_city_{i:02}.mesh', 1) for i in range(1, 6)]
shade([m for g in old for m in g], VAN / 'city_d.dds', None, 'old')
mat = shade([m for g in new for m in g], OUT / 'modern_city_diffuse.dds', OUT / 'modern_city_normal.dds', 'new')
print('REIMPORT', [sum(len(m.polygons) for m in g) for g in new])


def collection(name, sets, limits):
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    r = random.Random(3)
    for x, y, d in data['place']:
        tier = sum(d >= k for k in limits) - 1
        turn = r.randrange(4) * math.pi / 2
        for me in sets[max(0, tier)]:
            o = bpy.data.objects.new(name, me)
            o.location, o.rotation_euler = (x - W / 2 + 1, H / 2 - y - 1, 0), (0, 0, turn)
            c.objects.link(o)
    return c


co, cn = collection('old', old, (1, 2, 3, 4)), collection('new', new, (1, 2, 4, 8, 13))
bpy.ops.mesh.primitive_plane_add(size=1)
plane = bpy.context.object
plane.scale = (W, H, 1)
gm = bpy.data.materials.new('ground')
gm.use_nodes = True
tex = gm.node_tree.nodes.new('ShaderNodeTexImage')
gm.node_tree.links.new(tex.outputs[0], gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
gm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .95
plane.data.materials.append(gm)
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
sun.rotation_euler = (math.radians(48), 0, math.radians(35))
scene.collection.objects.link(sun)
scene.world = bpy.data.worlds.new('w')
scene.world.use_nodes = True
sky = scene.world.node_tree.nodes['Background']
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
scene.collection.objects.link(cam)
scene.camera = cam
scene.render.engine = 'BLENDER_EEVEE_NEXT'
scene.view_settings.view_transform = 'Standard'
scene.render.resolution_x, scene.render.resolution_y = 1200, 800


def aim(eye, at, lens):
    cam.location = eye
    cam.rotation_euler = (Vector(at) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens


for tag, ground, coll, night in (('old', 'ground_old', co, 0), ('new_neutral', 'ground_new_neutral', cn, 0), ('new_night', 'ground_new_neutral', cn, 1)):
    co.hide_render, cn.hide_render = coll is not co, coll is not cn
    tex.image = bpy.data.images.load(str(OUT / f'{ground}.png'))
    mat.node_tree.nodes['night'].inputs[1].default_value = 1.6 * night
    sun.data.energy = .12 if night else 3.
    sky.inputs[0].default_value = (.25, .35, .6, 1) if night else (.75, .83, 1, 1)
    sky.inputs[1].default_value = .06 if night else .7
    for view, args in (('close', ((0, -24, 17), (0, 0, 0), 50)), ('far', ((0, -52, 62), (0, 0, 0), 50))):
        if night and view == 'close':
            continue
        aim(*args)
        scene.render.filepath = str(OUT / f'render_{tag}_{view}.png')
        bpy.ops.render.render(write_still=True)
