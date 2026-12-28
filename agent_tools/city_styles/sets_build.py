"""Prototype Paluush and Katzen city meshes. Run sets_textures.py first, then:
blender -b --python-exit-code 1 -P sets_build.py -- "<HOI4 install>" """
from pathlib import Path
import json
import math
import random
import sys
import bpy
from mathutils import Matrix, Vector
from bl_ext.user_default.io_pdx_mesh.pdx_blender import blender_import_export as pdx

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'agent_tools/output/modern_cities'
VAN = Path(sys.argv[-1]) / 'gfx/models/buildings'
SINK = -.06
SPAN = {}
verts, faces, uvs = [], [], []


def quad(pts, c, u=1., v=1.):
    k = len(verts)
    verts.extend(tuple(p) for p in pts)
    faces.append(tuple(range(k, k + len(pts))))
    for a, b in ([(0, v), (u, v), (u, 0), (0, 0)] if len(pts) == 4 else [(0, v), (u, v), (u / 2, 0)]):
        uvs.append(((c % 4 + .02 + .96 * a) / 4, 1 - (c // 4 + .02 + .96 * b) / 4))


def prism(base, top, z0, z1, wall, roof=None):
    n = len(base)
    for i in range(n):
        a, b, c, d = base[i], base[(i + 1) % n], top[(i + 1) % n], top[i]
        sw, sh = SPAN.get(wall, (1, 1))
        quad([(*a, z0), (*b, z0), (*c, z1), (*d, z1)], wall, min(1, math.dist(a, b) / sw), min(1, (z1 - max(z0, 0)) / sh))
    if roof is not None and n == 4:
        quad([(*p, z1) for p in top], roof)
    elif roof is not None:
        cx, cy = sum(p[0] for p in top) / n, sum(p[1] for p in top) / n
        for i in range(n):
            quad([(*top[i], z1), (*top[(i + 1) % n], z1), (cx, cy, z1)], roof, .4, .4)


def rect(x, y, w, d):
    return [(x - w / 2, y - d / 2), (x + w / 2, y - d / 2), (x + w / 2, y + d / 2), (x - w / 2, y + d / 2)]


def ring(x, y, r, n, spin=.5):
    return [(x + r * math.cos(math.tau * (i + spin) / n), y + r * math.sin(math.tau * (i + spin) / n)) for i in range(n)]


def box(x, y, w, d, h, wall, roof, z=SINK, top=1.):
    prism(rect(x, y, w, d), rect(x, y, w * top, d * top), z, h, wall, roof)


def gable(x, y, w, d, h, wall, roof, pitch=.4, z=SINK):
    """Walls with a ridge along the longer side."""
    box(x, y, w, d, h, wall, None, z)
    a, b, c, e = [(*p, h) for p in rect(x, y, w, d)]
    r = h + min(w, d) * pitch
    if w >= d:
        p, q, ends = (x - w / 2, y, r), (x + w / 2, y, r), None
        quad([a, b, q, p], roof), quad([c, e, p, q], roof), quad([b, c, q], wall, .3, .2), quad([e, a, p], wall, .3, .2)
    else:
        p, q = (x, y - d / 2, r), (x, y + d / 2, r)
        quad([b, c, q, p], roof), quad([e, a, p, q], roof), quad([a, b, p], wall, .3, .2), quad([c, e, q], wall, .3, .2)


def spire(outline, z, tip, cell):
    x, y = [sum(p[k] for p in outline) / len(outline) for k in (0, 1)]
    for i in range(len(outline)):
        quad([(*outline[i], z), (*outline[(i + 1) % len(outline)], z), (x, y, tip)], cell)


def beam(a, b, w, cell, h=None):
    """Bar between two points, for barrels, masts, sails and radar panels."""
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    s = d.cross(Vector((0, 0, 1)) if abs(d.z) < .99 else Vector((0, 1, 0))).normalized()
    t = s.cross(d)
    h = h or w
    ends = [[p + t * (u * h / 2) + s * (v * w / 2) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for p in (a, b)]
    for i in range(4):
        quad([ends[0][i], ends[0][(i + 1) % 4], ends[1][(i + 1) % 4], ends[1][i]], cell, .4, .4)
    quad(ends[1], cell, .2, .2)


# ---------------------------------------------------------------- Paluush: rustic Renaissance
def roofs(r):
    return r.choice((8, 8, 9))


def terrace(cx, cy, r, half=.3, h=.2):
    """Four ranges of houses around a garden court."""
    for x, y, w, d in ((0, -half, 2 * half + .16, .17), (0, half, 2 * half + .16, .17), (-half, 0, .17, 2 * half - .17), (half, 0, .17, 2 * half - .17)):
        gable(cx + x, cy + y, w, d, h + r.uniform(-.04, .05), r.choice((0, 0, 1, 2)), roofs(r), .5)
    box(cx, cy, 2 * half - .17, 2 * half - .17, .02, 13, r.choice((12, 14)))


def campanile(x, y, w, h):
    box(x, y, w, w, h, 6, None)
    box(x, y, w * 1.18, w * 1.18, h + .13, 4, 8, h)
    spire(rect(x, y, w * 1.3, w * 1.3), h + .13, h + .13 + w * 1.5, 8)


def paluush1():                                            # cottages, orchards and a windmill
    r = random.Random(2)
    for x, y, w, d, roof in ((-.62, -.6, .3, .2, 10), (-.1, -.68, .2, .3, 8), (-.66, .18, .2, .28, 10), (.05, .1, .3, .2, 9), (.68, .05, .2, .28, 8), (-.1, .7, .3, .19, 10)):
        gable(x, y, w, d, .1, r.choice((2, 5, 5)), roof, .55)
    box(-.28, -.2, .4, .34, .015, 13, 14); box(-.62, .66, .4, .34, .015, 13, 12); box(.28, -.62, .34, .36, .015, 13, 12)
    base = ring(.62, .62, .13, 8)
    prism(base, ring(.62, .62, .09, 8), SINK, .3, 5)
    spire(ring(.62, .62, .115, 8), .3, .42, 10)
    for k in range(4):
        a = math.tau * (k / 4 + .1)
        beam((.62, .47, .3), (.62 + .24 * math.cos(a), .47, .3 + .24 * math.sin(a)), .015, 15, .065)


def paluush2():                                            # town houses around garden courts
    r = random.Random(5)
    terrace(-.45, -.42, r); terrace(.47, .44, r, .27, .22)
    gable(.42, -.62, .5, .2, .2, 1, 8); gable(.62, -.28, .2, .3, .16, 2, 9)
    gable(-.62, .36, .2, .4, .2, 0, 8); gable(-.3, .68, .36, .2, .18, 2, 9); box(-.2, .3, .3, .26, .02, 13, 12)


def paluush3():                                            # market square with loggia and bell tower
    r = random.Random(8)
    box(-.1, -.12, .8, .66, .02, 13, 13)
    gable(-.12, .42, .72, .26, .2, 4, 8, .4); campanile(.36, .5, .15, .66)
    spire(ring(-.12, -.14, .08, 6), .02, .13, 15)          # fountain
    for x, y, w, d in ((-.7, -.4, .22, .6), (-.7, .3, .22, .5), (0, -.7, .8, .22), (.62, -.42, .22, .6), (.7, .12, .24, .34), (.1, .78, .5, .18), (-.5, .78, .34, .18)):
        gable(x, y, w, d, r.uniform(.2, .3), r.choice((0, 1, 1, 3)), roofs(r), .45)


def paluush4():                                            # domed cathedral and palazzo
    box(0, .05, 1.5, .95, .02, 13, 13)
    gable(-.3, .1, .8, .3, .36, 7, 8, .4); gable(-.42, .1, .5, .52, .2, 7, 9, .1)
    gable(.22, .1, .3, .72, .36, 7, 8, .4); box(.5, .1, .24, .3, .28, 7, 9)
    prism(ring(.22, .1, .25, 8), ring(.22, .1, .25, 8), .3, .56, 7)
    last, z = ring(.22, .1, .27, 8), .56
    for rad, up in ((.235, .7), (.15, .82), (.05, .88)):
        top = ring(.22, .1, rad, 8)
        for i in range(8):
            quad([(*last[i], z), (*last[(i + 1) % 8], z), (*top[(i + 1) % 8], up), (*top[i], up)], 11)
        last, z = top, up
    prism(ring(.22, .1, .045, 6), ring(.22, .1, .045, 6), .87, .96, 15)
    spire(ring(.22, .1, .06, 6), .96, 1.06, 11)
    campanile(-.6, .5, .15, .78)
    r = random.Random(4)
    for x, y, w, d, h, c in ((-.45, -.66, .7, .24, .32, 3), (.42, -.66, .7, .24, .3, 3), (.25, .76, .8, .2, .26, 1), (.8, .2, .18, .6, .24, 0)):
        gable(x, y, w, d, h, c, roofs(r), .35)
    box(-.8, .02, .18, .5, .02, 13, 12)


# ---------------------------------------------------------------- Katzen: fortress city
def gun(x, y, z, turn, s=1.):
    s *= 1.45                                              # oversized on purpose, to read at map zoom
    """Twin anti-aircraft mount."""
    c, n = math.cos(turn), math.sin(turn)
    box(x, y, .1 * s, .1 * s, z + .055 * s, 14, 14, z, .7)
    for o in (-.028, .028):
        a = (x - n * o * s, y + c * o * s)
        beam((*a, z + .045 * s), (a[0] + c * .14 * s, a[1] + n * .14 * s, z + .16 * s), .022 * s, 14)


def missiles(x, y, z, turn):
    c, n = math.cos(turn), math.sin(turn)
    box(x, y, .18, .18, z + .04, 4, 4, z)
    for o in (-.052, .052):
        a, b = x - n * o, y + c * o
        beam((a - c * .07, b - n * .07, z + .05), (a + c * .13, b + n * .13, z + .23), .078, 6)


def radar(x, y, z, turn):
    c, n = math.cos(turn), math.sin(turn)
    beam((x, y, z), (x, y, z + .13), .025, 14)
    beam((x - n * .12, y + c * .12, z + .16), (x + n * .12, y - c * .12, z + .16), .025, 4, .11)
    box(x, y, .022, .022, z + .245, 15, 15, z + .2)


def bunker(x, y, r, h, turn=0., pit=None):
    prism(ring(x, y, r, 6, turn), ring(x, y, r * .72, 6, turn), SINK, h, 3, 8)
    if pit is not None:
        gun(x, y, h, pit)


def emplacement(x, y, turn):
    """Gun behind a sandbag ring."""
    prism(ring(x, y, .2, 8), ring(x, y, .15, 8), SINK, .05, 11, 11)
    gun(x, y, .05, turn, 1.2)


def flak(x, y, w, h, guns=4, wall=0):
    """Concrete flak tower with a wider gun deck."""
    box(x, y, w, w, h, wall, None, SINK, .9)
    box(x, y, w * 1.16, w * 1.16, h + .06, 3, 8, h - .02)
    o = w * .42
    for i in range(guns):
        a = math.tau * (i + .5) / 4
        gun(x + o * math.sqrt(2) * math.cos(a) * .9, y + o * math.sqrt(2) * math.sin(a) * .9, h + .06, a, .95)


def katzen1():                                             # barracks belt with pillboxes
    for y in (-.66, -.34):
        gable(-.42, y, .66, .19, .09, 5, 13, .3); gable(.42, y, .62, .19, .09, 5, 13, .3)
    bunker(-.6, .1, .2, .13, .2); bunker(.6, .62, .22, .14, .5, 2.2)
    emplacement(.05, .16, .9); gable(-.45, .62, .7, .26, .13, 6, 13, .25); box(.6, .14, .34, .3, .1, 7, 12)


def katzen2():                                             # slab housing under the guns
    box(-.52, -.62, .7, .2, .34, 2, 8); gun(-.7, -.62, .34, 3.6); box(-.72, .02, .2, .7, .3, 2, 13); gun(-.72, .2, .3, 2.6)
    box(.42, -.5, .5, .44, .2, 1, 13); missiles(.42, -.5, .2, 5.4); bunker(-.18, -.05, .2, .13, .3)
    flak(.48, .3, .24, .5, 2); box(-.2, .62, .6, .22, .3, 0, 10); gun(-.05, .62, .3, 1.4); box(.55, .74, .36, .16, .12, 7, 13)


def katzen3():                                             # command blocks and missile roofs
    box(-.46, -.46, .7, .64, .16, 7, 8); box(-.5, -.5, .46, .4, .52, 1, 8, .16, .88); missiles(-.5, -.5, .52, 3.9)
    box(.45, -.56, .56, .4, .38, 0, 9); gun(.62, -.62, .38, 5.4); box(.62, .1, .26, .6, .44, 2, 13); gun(.62, -.05, .44, .2); gun(.62, .28, .44, .6)
    flak(-.52, .46, .3, .62); box(.1, .62, .5, .34, .32, 1, 8); radar(.1, .62, .32, .5); bunker(.06, .06, .19, .12)


def katzen4():                                             # flak tower quarter
    flak(-.38, -.38, .56, .74); radar(-.38, -.38, .8, .8)
    box(.5, -.56, .5, .38, .5, 0, 9); missiles(.5, -.56, .5, 5.6); box(.6, .06, .32, .5, .42, 1, 13); gun(.6, .06, .42, .1)
    box(-.56, .58, .5, .34, .46, 2, 13); gun(-.6, .58, .46, 2.4); box(.2, .62, .56, .32, .56, 1, 8, SINK, .86); gun(.2, .62, .56, 1.5)
    bunker(.12, .1, .18, .13)


def katzen5():                                             # citadel
    prism(ring(-.1, -.1, .78, 8), ring(-.1, -.1, .68, 8), SINK, .16, 3, 8)
    box(-.1, -.1, .74, .74, .62, 0, 8, .16, .84); box(-.1, -.1, .4, .4, .98, 1, 8, .62, .82)
    box(-.1, -.1, .48, .48, 1.04, 4, 8, .96); radar(-.1, -.1, 1.04, .8)
    for i in range(4):
        a = math.tau * (i + .5) / 4
        gun(-.1 + .34 * math.cos(a), -.1 + .34 * math.sin(a), .62, a, 1.); gun(-.1 + .56 * math.cos(a), -.1 + .56 * math.sin(a), .16, a, 1.3)
    flak(.72, .68, .28, .66, 2, 1); box(-.62, .8, .46, .22, .3, 2, 10); gun(-.62, .8, .3, 2.)


SETS = {
    'paluush': ((paluush1, paluush2, paluush3, paluush4), (1, 2, 3, 5), 1,
                {0: (.7, .7), 1: (.7, .7), 2: (.5, .5), 3: (.7, .4), 4: (.5, .2), 5: (.3, .11), 6: (.3, .7), 7: (.6, .4)}),
    'katzen': ((katzen1, katzen2, katzen3, katzen4, katzen5), (1, 2, 4, 8, 13), 15,
               {0: (.7, .8), 1: (.7, .8), 2: (.6, .5), 3: (.5, .14), 5: (.6, .1), 6: (.6, .3), 7: (.6, .16), 11: (.4, .1)})}


def image(tree, path, data=False):
    n = tree.nodes.new('ShaderNodeTexImage')
    n.image = bpy.data.images.load(str(path), check_existing=True)
    if data:
        n.image.colorspace_settings.name = 'Non-Color'
    return n


for theme, (makers, _, _, span) in SETS.items():
    SPAN = span
    for i, make in enumerate(makers, 1):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        verts, faces, uvs = [], [], []
        make()
        name = f'{theme}_city_{i:02}'
        me = bpy.data.meshes.new(name)
        me.from_pydata(verts, [], faces)
        me.update()
        for loop, uv in zip(me.uv_layers.new().data, uvs):
            loop.uv = uv
        m = bpy.data.materials.new(f'{theme}_city')
        m.use_nodes = True
        m[pdx.PDX_SHADER] = 'PdxMeshAdvancedSnow'
        for ch, slot in (('diffuse', 'Base Color'), ('normal', 'Normal'), ('specular', 'Roughness')):
            m.node_tree.links.new(image(m.node_tree, OUT / f'{theme}_city_{ch}.dds').outputs[0], m.node_tree.nodes['Principled BSDF'].inputs[slot])
        me.materials.append(m)
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        bpy.context.view_layer.objects.active = ob
        ob.select_set(True)
        bpy.context.view_layer.update()
        pdx.export_meshfile(str(OUT / f'{name}.mesh'), exp_skel=False, exp_locs=False)
        me.calc_loop_triangles()
        print('BUDGET', name, len(me.loop_triangles), 'height', round(max(v[2] for v in verts), 2), 'reach', round(max(abs(c) for v in verts for c in v[:2]), 2))


# ---------------------------------------------------------------- renders, from the exported files
def load(path, scale):
    before = set(bpy.data.objects)
    pdx.import_meshfile(str(path), join_materials=False)
    out = []
    for o in [o for o in bpy.data.objects if o not in before]:
        if o.type == 'MESH':
            me = o.data.copy()
            me.transform(o.matrix_world)
            me.transform(Matrix.Scale(scale, 4))
            out.append(me)
        bpy.data.objects.remove(o)
    return out


def shade(sets, d, n):
    """The night glow shows the diffuse colour, as in pdxmesh.shader."""
    m = bpy.data.materials.new('preview')
    m.use_nodes = True
    t = m.node_tree
    b = t.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = .7
    a = image(t, d)
    t.links.new(a.outputs[0], b.inputs['Base Color'])
    t.links.new(a.outputs[0], b.inputs['Emission Color'])
    k = t.nodes.new('ShaderNodeMath')
    k.name, k.operation = 'night', 'MULTIPLY'
    k.inputs[1].default_value = 0
    s = t.nodes.new('ShaderNodeSeparateColor')
    t.links.new(image(t, n, True).outputs[0], s.inputs[0])
    t.links.new(s.outputs[2], k.inputs[0])
    t.links.new(k.outputs[0], b.inputs['Emission Strength'])
    for g in sets:
        for me in g:
            me.materials.clear()
            me.materials.append(m)
    return m


def aim(eye, at, lens=50):
    cam.location = eye
    cam.rotation_euler = (Vector(at) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens


def light(night):
    sun.data.energy = .12 if night else 3.
    sky.inputs[0].default_value = (.25, .35, .6, 1) if night else (.75, .83, 1, 1)
    sky.inputs[1].default_value = .06 if night else .7


def shot(name):
    scene.render.filepath = str(OUT / f'render_{name}.png')
    bpy.ops.render.render(write_still=True)


OLD = {15: [('city_4_01', 1.4), ('city_4_02', 1.8), ('city_4_03', 1.8), ('city_4_04', 2.)],
       1: [('french_city_4_04', .54), ('french_city_4_03', .54), ('french_city_4_02', .36), ('french_city_4_01', .36)]}
for theme, (makers, limits, group, _) in SETS.items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    data = json.loads((OUT / f'placement_{theme}.json').read_text())
    W, H = data['w'], data['h']
    new = [load(OUT / f'{theme}_city_{i:02}.mesh', 1) for i in range(1, len(makers) + 1)]
    old = [load(VAN / f'{f}.mesh', s) for f, s in OLD[group]]
    mat = shade(new, OUT / f'{theme}_city_diffuse.dds', OUT / f'{theme}_city_normal.dds')
    base = 'city' if group == 15 else 'frenchcity'
    shade(old, VAN / f'{base}_{"d" if group == 15 else "diffuse"}.dds', VAN / f'{base}_{"n" if group == 15 else "normal"}.dds')
    colls = {}
    for tag, sets, lim in (('old', old, (1, 2, 3, 4)), ('new', new, limits)):
        c = colls[tag] = bpy.data.collections.new(tag)
        scene.collection.children.link(c)
        r = random.Random(3)
        for x, y, d in data['place']:
            for me in sets[max(0, sum(d >= k for k in lim) - 1)]:
                o = bpy.data.objects.new(tag, me)
                o.location, o.rotation_euler = (x - W / 2 + 1, H / 2 - y - 1, 0), (0, 0, r.randrange(4) * math.pi / 2)
                c.objects.link(o)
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
    k = 1 if theme == 'katzen' else .62
    for name, tag, night in (('old', 'old', 0), ('day', 'new', 0), ('night', 'new', 1)):
        for key, c in colls.items():
            c.hide_render = key != tag
        tex.image = bpy.data.images.load(str(OUT / f'ground_{theme}_{tag}.png'), check_existing=True)
        mat.node_tree.nodes['night'].inputs[1].default_value = 1.6 * night
        light(night)
        aim((0, -24 * k, 17 * k), (0, 0, 0))
        shot(f'{theme}_{name}')
    # Line-up of the single models on plain ground.
    for c in colls.values():
        c.hide_render = True
    tex.image = bpy.data.images.new('plain', 4, 4)
    tex.image.generated_color = (.36, .38, .33, 1)
    mat.node_tree.nodes['night'].inputs[1].default_value = 0
    light(0)
    for i, g in enumerate(new):
        for me in g:
            o = bpy.data.objects.new('single', me)
            o.location = ((i - (len(new) - 1) / 2) * 2.3, 0, 0)
            scene.collection.objects.link(o)
    aim((0, -9.5, 6.4), (0, 0, .2), 34 if len(new) == 5 else 40)
    scene.render.resolution_x, scene.render.resolution_y = 1800, 560
    shot(f'{theme}_lineup')
