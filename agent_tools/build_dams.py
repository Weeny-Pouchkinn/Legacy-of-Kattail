"""Prototypes of the Katlantropa Dam and the Great Lake Dam, shown on the real terrain of the map.

    python agent_tools/build_dams.py [katlantropa|great_lake]    sheets and .blend files in agent_tools/output/dams

Blender 4.3 (or BLENDER_EXE). Nothing is written into the mod. One Blender unit is one map pixel: x is east, y is north, and the
height is the heightmap's value / 10. Each dam is built around its own origin: x along the crest, -y towards the dry side, z = 0 on
the dry floor (9.4). Sources, both CC BY 4.0, in agent_tools/data:
  gravity_dam.glb      Gravity Dam, usacesacramento (John Prettyman): the whole body of the Great Lake Dam
  beauharnois_dam.glb  Beauharnois Dam, SIGlab_poly: the turbine halls of the Katlantropa Dam
"""
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "agent_tools/output/dams"
DATA = ROOT / "agent_tools/data"
GAME = Path("C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV")
BLENDER = os.environ.get("BLENDER_EXE", "C:/Program Files/Blender Foundation/Blender 4.3/blender.exe")
MAP_HEIGHT = 3072
FLOOR, SEA = 9.4, 9.5
# x, z on the map, direction of the crest in degrees, pixels shown around it, and the base game dam in use now: x, z, height, scale, turn.
SITES = {
    "katlantropa": dict(at=(3066.5, 966.0), turn=34.8, reach=26, old=(3066.3, 965.5, 9.4, .7 * 4.9, 34.4)),
    "great_lake": dict(at=(1732.6, 382.6), turn=48, reach=13, old=(1733.17, 384.03, 9.9, .7, 246.4)),
}


def terrain(name):
    """Heights, colours and water of the map around a dam, for Blender."""
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    site = SITES[name]
    x, row, n = round(site["at"][0]), round(MAP_HEIGHT - 1 - site["at"][1]), site["reach"] + 14
    box = (x - n, row - n, x + n + 1, row + n + 1)
    height = np.array(Image.open(ROOT / "map/heightmap.bmp").convert("L").crop(box)).astype(float) / 10
    rgb = np.array(Image.open(ROOT / "map/provinces.bmp").convert("RGB").crop(box)).astype(int)
    kind = {}
    for line in open(ROOT / "map/definition.csv", encoding="latin-1"):
        p = line.split(";")
        if len(p) > 4 and p[0].isdigit():
            kind[int(p[1]), int(p[2]), int(p[3])] = p[4]
    sea = np.array([[kind[tuple(c)] == "sea" for c in line] for line in rgb])
    color = Image.open(ROOT / "map/terrain/colormap_rgb_cityemissivemask_a.dds").convert("RGB")
    color = np.array(color.resize((2 * n + 1,) * 2, Image.BICUBIC, [v / 2 for v in box])) / 255
    np.savez(OUTPUT / f"{name}_terrain.npz", height=height, sea=sea, color=color, x=x - n, y=MAP_HEIGHT - 1 - (row - n))


def old_dam():
    """Geometry and texture of the base game dam now in use."""
    from PIL import Image
    data = (GAME / "gfx/models/buildings/dams/generic_dam.mesh").read_bytes()

    def first(key, kind):
        m = re.search(b"!" + bytes([len(key)]) + key + kind, data)
        count = int.from_bytes(data[m.end():m.end() + 4], "little")
        return np.frombuffer(data, "<f4" if kind == b"f" else "<i4", count, m.end() + 4)
    np.savez(OUTPUT / "old.npz", p=first(b"p", b"f").reshape(-1, 3), uv=first(b"u0", b"f").reshape(-1, 2), tri=first(b"tri", b"i").reshape(-1, 3))
    Image.open(GAME / "gfx/models/buildings/dams/generic_dam_diffuse.dds").convert("RGB").save(OUTPUT / "old.png")


# ---------------------------------------------------------------- Blender

def material(name, color, rough=.85, noise=0., streak=0.):
    """A plain colour, with stains (noise) and rain streaks down the walls (streak)."""
    import bpy
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links.new
    shader = n["Principled BSDF"]
    shader.inputs["Roughness"].default_value = rough
    shader.inputs["Specular IOR Level"].default_value = .25
    linear = [((c / 255 + .055) / 1.055) ** 2.4 for c in color] + [1]
    shader.inputs["Base Color"].default_value = linear
    place, last = n.new("ShaderNodeNewGeometry"), None
    for amount, size in ((noise, (1.6, 1.6, 1.6)), (streak, (7, 7, .5))):
        if amount:
            scale, tex, ramp, mix = n.new("ShaderNodeVectorMath"), n.new("ShaderNodeTexNoise"), n.new("ShaderNodeMapRange"), n.new("ShaderNodeMix")
            scale.operation, scale.inputs[1].default_value = "MULTIPLY", size
            tex.inputs["Detail"].default_value, tex.inputs["Scale"].default_value = 6, 1
            ramp.inputs[1].default_value, ramp.inputs[2].default_value = .35, .65
            ramp.inputs[3].default_value, ramp.inputs[4].default_value = 1 - amount, 1 + amount / 2
            mix.data_type, mix.blend_type, mix.inputs[0].default_value = "RGBA", "MULTIPLY", 1
            link(place.outputs["Position"], scale.inputs[0]), link(scale.outputs[0], tex.inputs["Vector"])
            link(tex.outputs[0], ramp.inputs[0]), link(ramp.outputs[0], mix.inputs[7])
            if last:
                link(last, mix.inputs[6])
            else:
                mix.inputs[6].default_value = linear
            last = mix.outputs[2]
    if last:
        link(last, shader.inputs["Base Color"])
    return m


def cloth():
    """Material with the Katzen flag the user supplied: the KTZ_fascism flag in high resolution."""
    import bpy
    m = material("flag", (255, 255, 255), .9)
    image = m.node_tree.nodes.new("ShaderNodeTexImage")
    image.image = bpy.data.images.load(str(DATA / "katzen_flag.png"))
    m.node_tree.links.new(image.outputs[0], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    return m


def palette():
    return dict(
        wall=material("wall", (168, 163, 150), noise=.16, streak=.16), pale=material("pale", (190, 185, 170), noise=.1),
        dark=material("dark", (104, 102, 96), noise=.15), road=material("road", (74, 74, 74)), steel=material("steel", (62, 84, 72)),
        foam=material("foam", (176, 198, 202), .5, noise=.22, streak=.2), water=material("water", (58, 98, 108), .2), roof=material("roof", (92, 110, 104), noise=.1),
        brick=material("brick", (138, 74, 58), noise=.1), glass=material("glass", (44, 54, 62), .3), copper=material("copper", (86, 116, 104), noise=.15))


class Build:
    """Collects closed solids. Every solid is its own object, joined at the end."""

    def __init__(self):
        self.parts = []

    def mesh(self, verts, faces, mat):
        import bmesh
        import bpy
        me = bpy.data.meshes.new("part")
        me.from_pydata(verts, [], faces)
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(mat)
        o = bpy.data.objects.new("part", me)
        bpy.context.scene.collection.objects.link(o)
        self.parts.append(o)
        return o

    def box(self, x0, x1, y0, y1, z0, z1, mat, taper=0.):
        t = taper
        self.mesh([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0 + t, y0 + t, z1), (x1 - t, y0 + t, z1), (x1 - t, y1 - t, z1), (x0 + t, y1 - t, z1)],
                  [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mat)

    def profile(self, x0, x1, points, mat):
        """A (y, z) outline drawn out along the crest."""
        n = len(points)
        self.mesh([(x, y, z) for x in (x0, x1) for y, z in points],
                  [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], mat)

    def flag(self, x, y, z, size, mat, pole, turn=0.):
        """A flag in the wind that blows along the crest, with a front and a back, on a pole that starts at z."""
        import bpy
        high, wide, across = size * .62, size, 12
        top = z + size * 1.75
        self.box(x - size * .025, x + size * .025, y - size * .025, y + size * .025, z - .1, top, pole)
        self.box(x - size * .05, x + size * .05, y - size * .05, y + size * .05, top, top + size * .08, pole, size * .02)
        verts, faces, uv = [], [], []
        for side in (-1, 1):
            first = len(verts)
            for i in range(across + 1):
                t = i / across
                for j in range(3):
                    wave = size * .13 * min(1, t * 1.6) * np.sin(t * 8.5 + turn + j * .25)
                    verts.append((x + size * .03 + t * wide * .94, y + wave + side * size * .006, top - size * .05 - high * (1 - j / 2) - size * .07 * t * t))
                    uv.append((t, j / 2))
            for i in range(across):
                for j in range(2):
                    a = first + i * 3 + j
                    faces.append((a, a + 3, a + 4, a + 1) if side < 0 else (a, a + 1, a + 4, a + 3))
        me = bpy.data.meshes.new("flag")
        me.from_pydata(verts, [], faces)
        layer = me.uv_layers.new(name="UVMap")
        for loop in me.loops:
            layer.data[loop.index].uv = uv[loop.vertex_index]
        me.materials.append(mat)
        o = bpy.data.objects.new("flag", me)
        bpy.context.scene.collection.objects.link(o)
        self.parts.append(o)

    def join(self, name):
        import bpy
        bpy.ops.object.select_all(action="DESELECT")
        for o in self.parts:
            o.select_set(True)
        bpy.context.view_layer.objects.active = self.parts[0]
        bpy.ops.object.join()
        o = bpy.context.object
        o.name = name
        return o


def source(file, keep):
    """Parts of a downloaded model with their transforms applied."""
    import bpy
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(DATA / file))
    new = [o for o in bpy.data.objects if o not in before]
    found = []
    for o in new:
        if o.type == "MESH" and keep(o):
            c = bpy.data.objects.new(o.name, o.data.copy())
            c.data.transform(o.matrix_world)
            bpy.context.scene.collection.objects.link(c)
            found.append(c)
    for o in new:
        bpy.data.objects.remove(o)
    return found


def plaster(o):
    """Turns the brick texture of a part into pale concrete, and its dark windows into glass."""
    for m in o.data.materials:
        n, link = m.node_tree.nodes, m.node_tree.links.new
        image = next((x for x in n if x.type == "TEX_IMAGE" and any(l.to_socket.name in ("Base Color", "A", "Color1") for l in x.outputs[0].links)), None)
        if image is None or "ramp" in n:
            continue
        ramp = n.new("ShaderNodeValToRGB")
        ramp.name = "ramp"
        low, high = ramp.color_ramp.elements
        low.position, low.color = .045, (.022, .036, .05, 1)
        high.position, high.color = .085, (.47, .45, .38, 1)
        shader = next(x for x in n if x.type == "BSDF_PRINCIPLED")
        link(image.outputs[0], ramp.inputs[0]), link(ramp.outputs[0], shader.inputs["Base Color"])
        for name in ("Normal", "Metallic", "Roughness"):
            for l in list(shader.inputs[name].links):
                m.node_tree.links.remove(l)
        shader.inputs["Metallic"].default_value, shader.inputs["Roughness"].default_value = 0, .8


def katlantropa():
    """Built from small repeated parts, because their number is what shows its size: three halls and three spillways of 13 gates."""
    from mathutils import Matrix
    c, b = palette(), Build()
    deep, crest = -.5, 1.2
    body = [(.75, deep), (.75, crest), (.2, crest), (.08, 1.0), (-.55, .2), (-.75, .1), (-.75, deep)]
    chute = [(.75, deep), (.75, .9), (.5, .96), (.36, .92), (.1, .68), (-.34, .27), (-.64, .12), (-1.0, .08), (-1.0, deep)]
    scale, bays, step = .55, 13, .2
    long, wide = 5.05 * scale, bays * step

    def every(x0, x1, gap):
        n = max(1, round((x1 - x0) / gap))
        return [x0 + (i + .5) * (x1 - x0) / n for i in range(n)]

    def wall(x0, x1, ribs=True):
        b.profile(x0, x1, body, c["wall"])
        if ribs:  # Buttresses down the dry face, and a gallery with small windows under the crest.
            for x in every(x0, x1, .28):
                b.profile(x - .03, x + .03, [(.15, deep), (.15, 1.1), (.0, 1.06), (-.63, .25), (-.82, .14), (-.82, deep)], c["pale"])
        for x in every(x0, x1, .14):
            b.box(x - .03, x + .03, .05, .2, 1.07, 1.12, c["glass"])
        for x in every(x0, x1, .56):  # Ribs on the sea side.
            b.box(x - .04, x + .04, .7, .82, deep, crest - .08, c["pale"])

    def crown(x0, x1):  # Two roadways, a railway between them, and posts on both parapets.
        b.box(x0, x1, .1, .87, crest - .06, crest + .02, c["pale"])
        for y in (.16, .61):
            b.box(x0, x1, y, y + .18, crest, crest + .03, c["road"])
        for y in (.42, .52):
            b.box(x0, x1, y, y + .02, crest, crest + .04, c["steel"])
        for y in (.1, .83):
            b.box(x0, x1, y, y + .03, crest, crest + .06, c["pale"])
            for x in every(x0, x1, .4):
                b.box(x - .025, x + .025, y - .01, y + .04, crest, crest + .1, c["pale"])

    def pylon(x, top=1.5, half=.08):
        b.box(x - half, x + half, -.1, .96, deep, crest, c["wall"])
        for y in (.0, .78):  # A pair of small towers, with the road between them.
            b.box(x - half, x + half, y - .06, y + .14, crest, top - .06, c["pale"])
            b.box(x - half - .005, x + half + .005, y - .02, y + .1, crest + .1, top - .1, c["glass"])
            b.box(x - half - .02, x + half + .02, y - .08, y + .16, top - .06, top + .04, c["copper"], .05)

    def crane(x):  # Gantry crane that lifts the gates.
        for y in (.13, .8):
            for side in (-.09, .09):
                b.box(x + side - .015, x + side + .015, y, y + .03, crest, crest + .24, c["steel"])
        b.box(x - .12, x + .12, -.02, .95, crest + .24, crest + .29, c["steel"])
        b.box(x - .06, x + .06, .3, .5, crest + .29, crest + .36, c["copper"])

    def hall(x0):  # Beauharnois, whose downstream front is at its +x side.
        for o in source("beauharnois_dam.glb", lambda o: "Wall" in o.name or "Tiny" in o.name or "Window" in o.name):
            o.data.transform(Matrix.Translation((x0 + long / 2, -.86, .03)) @ Matrix.Rotation(-np.pi / 2, 4, "Z") @ Matrix.Scale(scale, 4))
            plaster(o)
            b.parts.append(o)
        end = x0 + long
        b.box(x0, end, -1.08, -.1, deep, .24, c["wall"])
        b.box(x0 + .02, end - .02, -.85, -.5, .2, .55, c["dark"])  # Closes the open hall.
        b.box(x0 - .02, end + .02, -.9, -.3, .55, .59, c["roof"])
        for x in np.linspace(x0, end, 11):  # Piers between the window groups, and a plinth.
            b.box(x - .022, x + .022, -.885, -.8, .2, .55, c["pale"])
        b.box(x0 - .01, end + .01, -.9, -.84, .2, .27, c["wall"])
        for x in every(x0 + .05, end - .05, .28):  # Roof lights, and penstocks down the face behind.
            b.box(x - .08, x + .08, -.78, -.6, .59, .64, c["glass"], .03)
            b.profile(x - .045, x + .045, [(.02, .98), (-.4, .46), (-.4, .36), (-.1, .36), (.1, .9)], c["steel"])
        for x in every(x0, end, long / 20):  # Tailrace.
            b.box(x - .045, x + .045, -1.28, -1.07, deep, .13, c["foam"])
            b.box(x + .05, x + .09, -1.3, -1.04, deep, .18, c["pale"])
        for x in every(x0, end, .28):  # Water intakes on the sea side.
            b.box(x - .07, x + .07, .7, .765, .3, .62, c["glass"])

    def spill(x0):
        b.profile(x0, x0 + wide, chute, c["wall"])
        for i in range(bays + 1):
            x = x0 + i * step
            b.profile(x - .022, x + .022, [(.86, deep), (.86, crest), (.05, crest), (-.08, .95), (-.7, .24), (-1.04, .2), (-1.04, deep)], c["pale"])
        line = [(.42, .95), (.36, .94), (.1, .7), (-.34, .29), (-.64, .17), (-1.0, .15), (-1.4, .14)]
        for i in range(bays):
            x, w = x0 + (i + .5) * step, step / 2 - .022
            b.box(x - w, x + w, .48, .52, .9, 1.12, c["steel"])
            b.profile(x - w, x + w, line + [(y, z - .05) for y, z in reversed(line)], c["foam"])
            b.box(x - .03, x + .03, -1.3, -1.24, deep, .2, c["pale"])  # Blocks that break up the water.
        b.box(x0 - .03, x0 + wide + .03, -1.45, -1.0, deep, .13, c["foam"])
        b.box(x0 - .05, x0 + wide + .05, -1.51, -1.43, deep, .19, c["pale"])
        for x in (x0 - .03, x0 + wide + .03):
            b.box(x - .03, x + .03, -1.51, -.9, deep, .22, c["pale"])
        crane(x0 + wide * .3)

    x, joints = -9.9, []
    wall(-12.6, x)
    for _ in range(3):
        joints += [x, x + long + .1]
        wall(x, x + long, False), hall(x)
        x += long
        wall(x, x + .1, False), spill(x + .1)
        x += wide + .2
        wall(x - .1, x, False)
    wall(x, 8.3, False), wall(10.1, 12.6)
    crown(-12.6, 6.95), crown(8.2, 12.6)
    for x in joints + [10.25, 11.3, -11.2]:
        pylon(x)
    for x in (-12.45, 12.45):
        pylon(x, 1.7, .2)
    katzen = cloth()
    for i, x in enumerate(sorted(joints + [10.25, 11.3, -11.2, -12.45, 12.45])):
        z = 1.72 if abs(x) > 12 else 1.52
        for y in (.04, .82):
            b.flag(x, y, z, .36, katzen, c["pale"], i * 1.3 + y * 3)
    b.flag(7.55, .15, 3.6, .8, katzen, c["pale"], .6)

    # Lock tower after Peter Behrens' design for the Gibraltar dam: stepped, with vertical ribs and many floors.
    x, y = 7.55, .15
    for half, z0, z1 in ((.72, deep, 1.35), (.5, 1.35, 2.35), (.37, 2.35, 2.95), (.24, 2.95, 3.3)):
        b.box(x - half, x + half, y - half, y + half, z0, z1, c["pale"])
        b.box(x - half - .03, x + half + .03, y - half - .03, y + half + .03, z1 - .05, z1 + .03, c["wall"])
        for s in every(-half, half, .11):
            low = max(z0, .3) + .06
            b.box(x + s - .03, x + s + .03, y - half - .01, y + half + .01, low, z1 - .1, c["glass"])
            b.box(x - half - .01, x + half + .01, y + s - .03, y + s + .03, low, z1 - .1, c["glass"])
        for z in every(max(z0, .3) + .06, z1 - .1, .1)[1:]:
            b.box(x - half - .015, x + half + .015, y - half - .015, y + half + .015, z - .06, z - .04, c["pale"])
    b.box(x - .17, x + .17, y - .17, y + .17, 3.3, 3.62, c["copper"], .16)

    # Four parallel flights of five locks.
    lane, side = .36, .09
    for i in range(5):
        x0 = 8.27 + i * (lane + side)
        b.box(x0, x0 + side, -2.1, 1.3, deep, .62, c["pale"])
        b.box(x0 + .02, x0 + side - .02, -2.08, 1.28, .62, .64, c["road"])
        for y in (-1.5, -.9, .95):  # Control cabins.
            b.box(x0 + .005, x0 + side - .005, y - .06, y + .06, .62, .74, c["glass"])
            b.box(x0 - .01, x0 + side + .01, y - .08, y + .08, .74, .77, c["copper"])
    edges, levels = (1.25, .85, .25, -.35, -1.0, -2.0), (.13, .27, .42, .27, .13)
    for i in range(4):
        x0 = 8.27 + side + i * (lane + side)
        for y1, y0, z in zip(edges, edges[1:], levels):
            b.box(x0, x0 + lane, y0, y1, deep, z, c["water"])
        for y in edges[1:5] + (-1.85,):
            b.box(x0, x0 + lane, y - .025, y + .025, deep, .57, c["steel"])
        y, z = ((-1.45, .13), (-.68, .27), (.0, .42), (-1.4, .13))[i]  # A ship in every flight, for scale.
        m = x0 + lane / 2
        b.box(m - .07, m + .07, y - .22, y + .22, z - .05, z + .07, c["dark"], .01)
        b.box(m - .05, m + .05, y - .19, y - .07, z + .07, z + .15, c["pale"])
        b.box(m - .05, m + .05, y - .03, y + .17, z + .07, z + .09, c["brick"])
    b.box(8.2, 10.2, .42, .75, .78, .9, c["wall"])  # Road bridge over the locks.
    return b.join("katlantropa_dam")


def great_lake():
    import bpy
    from mathutils import Matrix, Vector
    c, b = palette(), Build()
    size, sink, half = .125, -.35, 1.84
    body = source("gravity_dam.glb", lambda o: True)
    for o in body:
        o.data.transform(Matrix.Translation((0, 0, sink)) @ Matrix.Scale(size, 4))
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    solid = next(o for o in body if o.name.startswith("Object_9"))
    for middle in (-5.5, -3.27, -1.05, 1.17, 3.39):  # Water down the five chutes.
        rows = []
        for y in np.linspace(-.25, -8.15, 24):
            z = [solid.ray_cast(Vector(((middle + s) * size, y * size, 9)), Vector((0, 0, -1)), depsgraph=deps) for s in (-.3, 0, .3)]
            z = [hit[1].z for hit in z if hit[0]]
            if z:
                rows.append((y * size, min(z)))
        x0, x1 = (middle - .72) * size, (middle + .72) * size
        line = [(y, z + .02) for y, z in rows]
        b.profile(x0, x1, line + [(y, z - .03) for y, z in reversed(rows)], c["foam"])
    deep = -.55
    b.box(-half, half, -1.0, .42, deep, sink + .02, c["wall"])
    b.box(-.86, .6, -1.42, .0, deep, .15, c["foam"])  # Stilling basin.
    b.box(-.92, .66, -1.48, -1.4, deep, .22, c["pale"])
    for x in (-.92, .6):
        b.box(x, x + .06, -1.48, -.7, deep, .26, c["pale"])
    crest = 13.0 * size + sink
    for s in (-1, 1):  # Wing walls into the hills, bent towards the lake, with a gatehouse at the joint.
        turn = Matrix.Translation((s * half, 0, 0)) @ Matrix.Rotation(-s * .45, 4, "Z")
        first = len(b.parts)
        b.profile(0, s * 1.15, [(.42, deep), (.42, crest - .12), (.05, crest - .12), (-.3, .1), (-.3, deep)], c["wall"])
        b.box(min(0, s * 1.15), max(0, s * 1.15), .09, .38, crest - .12, crest - .1, c["road"])
        b.box(min(0, s * 1.15), max(0, s * 1.15), .38, .43, crest - .12, crest - .04, c["pale"])
        b.box(min(0, s * 1.15), max(0, s * 1.15), .04, .09, crest - .12, crest - .04, c["pale"])
        for o in b.parts[first:]:
            o.data.transform(turn)
        x = s * (half - .02)
        b.box(x - .2, x + .2, -.14, .54, deep, crest + .16, c["pale"])
        b.box(x - .23, x + .23, -.17, .57, crest + .14, crest + .24, c["copper"], .08)
        for y in (.05, .2, .35):
            b.box(x - .206, x + .206, y - .03, y + .03, crest - .06, crest + .08, c["glass"])
    b.parts += body
    return b.join("great_lake_dam")


def land(name):
    """Terrain and sea, and the function that puts a model on them."""
    import bpy
    from mathutils import Matrix
    t, site = np.load(OUTPUT / f"{name}_terrain.npz"), SITES[name]
    n, x0, y0 = len(t["height"]), site["at"][0] - int(t["x"]), site["at"][1] - int(t["y"])
    verts = [(c - x0, -r - y0, t["height"][r, c]) for r in range(n) for c in range(n)]
    faces = [(i, i + n, i + n + 1, i + 1) for r in range(n - 1) for i in range(r * n, r * n + n - 1)]
    me = bpy.data.meshes.new("terrain")
    me.from_pydata(verts, [], faces)
    layer = me.color_attributes.new("c", "FLOAT_COLOR", "POINT")
    rgb = (t["color"].reshape(-1, 3) * .95) ** 2.2
    layer.data.foreach_set("color", np.concatenate([rgb, np.ones((n * n, 1))], 1).ravel())
    m = material("terrain", (255, 255, 255))
    attribute = m.node_tree.nodes.new("ShaderNodeVertexColor")
    attribute.layer_name = "c"
    m.node_tree.links.new(attribute.outputs[0], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    me.materials.append(m)
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("terrain", me))
    # The sea covers the squares that touch a sea province. The dry floor lies lower than the sea but stays dry in game.
    sea = t["sea"]
    wet = [f for f in faces if any(sea[i // n, i % n] for i in f)]
    me = bpy.data.meshes.new("sea")
    me.from_pydata([(x, y, SEA) for x, y, _ in verts], [], wet)
    me.materials.append(material("sea", (38, 70, 92), .15))
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("sea", me))
    return lambda x, y, z, turn, scale=1: Matrix.Translation((x - site["at"][0], y - site["at"][1], z)) @ Matrix.Rotation(np.radians(turn), 4, "Z") @ Matrix.Scale(scale, 4)


def render(name):
    import math

    import bpy
    from mathutils import Euler, Vector
    site = SITES[name]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    place = land(name)
    new = globals()[name]()
    new.matrix_world = place(*site["at"], FLOOR, site["turn"])
    new.data.calc_loop_triangles()
    print("DAM", name, len(new.data.loop_triangles), "triangles, size", [round(v, 2) for v in new.dimensions])
    store = np.load(OUTPUT / "old.npz")
    me = bpy.data.meshes.new("old")
    me.from_pydata([(x, z, y) for x, y, z in store["p"].tolist()], [], store["tri"].tolist())
    layer = me.uv_layers.new()
    for loop in me.loops:
        u, v = store["uv"][loop.vertex_index]
        layer.data[loop.index].uv = (u, 1 - v)
    m = material("old", (255, 255, 255))
    image = m.node_tree.nodes.new("ShaderNodeTexImage")
    image.image = bpy.data.images.load(str(OUTPUT / "old.png"))
    m.node_tree.links.new(image.outputs[0], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    me.materials.append(m)
    old = bpy.data.objects.new("old", me)
    s.collection.objects.link(old)
    x, y, z, scale, turn = site["old"]
    old.matrix_world = place(x, y, z, turn, scale)

    s.render.engine, s.cycles.samples, s.cycles.use_denoising = "CYCLES", 32, True
    s.view_settings.view_transform = "Standard"
    s.world = bpy.data.worlds.new("w")
    s.world.use_nodes = True
    s.world.node_tree.nodes["Background"].inputs[0].default_value = (.55, .62, .72, 1)
    s.world.node_tree.nodes["Background"].inputs[1].default_value = .7
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.angle, sun.rotation_euler = 3, .02, (.75, .1, .6)
    s.collection.objects.link(sun)
    camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    s.collection.objects.link(camera)
    s.camera, camera.data.lens = camera, 50
    wide = site["reach"] * 1.25
    turn = math.radians(site["turn"])
    along = Vector((math.cos(turn), math.sin(turn), 0))
    # file, model shown, target along the crest, distance, tilt from straight down, heading, width, height
    views = [("map_old", old, 0, wide * 1.5, 38, 0, 900, 600), ("map_new", new, 0, wide * 1.5, 38, 0, 900, 600)]
    if name == "katlantropa":
        views += [("front", new, 0, 31, 62, site["turn"], 1800, 560), ("back", new, 0, 31, 58, site["turn"] + 180, 1800, 560),
                  ("near0", new, 7.6, 15, 66, site["turn"] - 22, 900, 600), ("near1", new, -4.2, 9, 60, site["turn"] + 18, 900, 600)]
    else:
        views += [("front", new, 0, 8.5, 58, site["turn"] - 15, 900, 600), ("back", new, 0, 8.5, 55, site["turn"] + 165, 900, 600)]
    for file, shown, shift, distance, tilt, heading, w, h in views:
        if shown is old and (OUTPUT / f"{name}_{file}.png").exists():
            continue  # Delete the picture after a change to the map.
        old.hide_render, new.hide_render = shown is not old, shown is not new
        e = Euler((math.radians(tilt), 0, math.radians(heading)))
        camera.rotation_euler, camera.location = e, Vector((0, 0, FLOOR + (1.9 if file == "near0" else .5))) + along * shift + e.to_matrix() @ Vector((0, 0, distance))
        s.render.resolution_x, s.render.resolution_y = w, h
        s.render.filepath = str(OUTPUT / f"{name}_{file}.png")
        bpy.ops.render.render(write_still=True)
    old.hide_render = old.hide_viewport = True
    new.hide_render = False
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT / f"{name}.blend"), compress=True)


def sheet(name):
    from PIL import Image, ImageDraw
    rows = [["map_old", "map_new"], ["front"], ["back"], ["near1", "near0"]] if name == "katlantropa" else [["map_old", "map_new"], ["front", "back"]]
    text = dict(map_old="Now, from the game's camera", map_new="Prototype, from the game's camera", front="Dry side", back="Sea side", near0="Lock tower and locks", near1="Spillway and turbine halls")
    lines = [[Image.open(OUTPUT / f"{name}_{f}.png").convert("RGB") for f in row] for row in rows]
    out, y = Image.new("RGB", (1800, sum(line[0].height for line in lines))), 0
    for row, line in zip(rows, lines):
        x = 0
        for f, im in zip(row, line):
            out.paste(im, (x, y))
            ImageDraw.Draw(out).text((x + 14, y + 10), text[f], fill="white", font_size=26, stroke_width=2, stroke_fill="black")
            x += im.width
        y += line[0].height
    out.save(OUTPUT / f"{name}_sheet.png")


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    names = [n for n in SITES if n in sys.argv[1:]] or list(SITES)
    old_dam()
    for name in names:
        terrain(name)
        run = subprocess.run([BLENDER, "-b", "--python-exit-code", "1", "-P", __file__, "--", name], capture_output=True, text=True, errors="replace")
        if run.returncode:
            sys.exit(run.stdout[-1500:] + run.stderr[-3000:])
        print(*[line for line in run.stdout.splitlines() if line.startswith("DAM")], sep="\n")
        sheet(name)


if __name__ == "__main__":
    if "--" in sys.argv:
        render(sys.argv[-1])
    else:
        main()
