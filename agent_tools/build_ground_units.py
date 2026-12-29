"""Build the HMMWV armored cars and the Hawk launchers for vehicle_camo.py.

    python agent_tools/build_ground_units.py            every version, as rigged meshes with their clips in the cache
    python agent_tools/build_ground_units.py NAME ...   only these
    python agent_tools/build_ground_units.py --install  copy the clips and the rifles into gfx. install_camo.py installs the painted vehicles
    python agent_tools/build_ground_units.py beside [PREFIX]   launchers and rifles with their soldiers, placed as in the game

Sources: agent_tools/data/hmmwv/hmmwv.glb by Mortavex agent_tools/data/hawk/mim-23-hawk.glb by
Dominik Bialy and agent_tools/data/coilgun/sci-fi-gauss-rifle.glb by Igor.Jop, all CC BY 4.0,
and agent_tools/data/railgun/sci-fi-rifle-railgun.glb by Solarius, CC BY-SA 4.0. The roof weapons and the radar are made here from simple shapes.
Everything is in metres, z up, with the nose towards -y.
"""
import math
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "agent_tools/cache/vehicle_camo"
DATA = ROOT / "agent_tools/data"
VERSIONS = {"armored_car": ("hmmwv", "turret"), "armored_car_missile": ("hmmwv", "missile"), "aerocar": ("aerocar", None),
            "anti_air": ("hawk", 2), "coilgun": ("coilgun", None), "railgun": ("railgun", None)}
GAME = "C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV"
# Game units per metre and the sideways place of the launcher, so that its feet clear the soldier.
LAUNCHER_SCALE, LAUNCHER_X = 1.6, -2.9
# Frames of each clip at 20 per second.
CLIPS = {"armored_car": {"idle": 121, "move": 25, "attack": 25}, "armored_car_missile": {"idle": 121, "move": 25, "attack": 41},
         "aerocar": {"idle": 61, "move": 41, "attack": 25}, "anti_air": {"idle": 161, "move": 25, "attack": 81}}
# Size of the coilgun and the place of its pistol grip and underside, in the space of the M16.
GRIP = (.6, .03, -.62)
# Where the Gauss rifle's texture spells its model number, in 1400ths of its size, and a clean spot of the same panel.
NUMBERS = [(573, 4, 613, 290), (627, 4, 664, 290), (893, 864, 942, 957), (1196, 860, 1244, 946), (886, 1020, 932, 1058), (584, 992, 688, 1087),
           (356, 1152, 402, 1202), (660, 1157, 706, 1212), (798, 1181, 842, 1216), (1216, 143, 1242, 185), (1228, 276, 1242, 318)]
CLEAN = (1000, 905)
# Flat colours in the last eighth of each atlas. "paint" takes the camouflage, the others stay as they are.
SWATCHES = {"paint": (122, 110, 90), "metal": (62, 63, 64), "dark": (40, 40, 41), "glass": (50, 56, 61), "light": (186, 187, 184), "rubber": (46, 45, 44)}


def palette(source):
    """One stripe for each material of a model without textures. The white body becomes grey, the coloured marks stay bright."""
    import json
    import struct

    from PIL import Image

    raw = source.read_bytes()
    doc = json.loads(raw[20:20 + struct.unpack("<I", raw[12:16])[0]])
    out = Image.new("RGB", (64, 31 * 32))
    for k, material in enumerate(doc["materials"]):
        linear = material["pbrMetallicRoughness"].get("baseColorFactor", (1, 1, 1))[:3]
        low, reach, curve = (25, 185, 1 / 2.2) if max(linear) - min(linear) > .2 else (8, 96, .8)
        out.paste(tuple(round(low + reach * c ** curve) for c in linear), (0, k * 32, 64, (k + 1) * 32))
    return out


def swatch(name):
    return (.9375, (list(SWATCHES).index(name) + .5) / len(SWATCHES))


def atlas(source, tiles):
    """Source textures side by side, then the flat colours. Colourless tiles never take camouflage."""
    import io
    import json
    import struct

    from PIL import Image, ImageOps

    if source:
        raw = source.read_bytes()
        size = struct.unpack("<I", raw[12:16])[0]
        doc, blob = json.loads(raw[20:20 + size]), raw[28 + size:]
    out = Image.new("RGB", (2048, 512))
    width = 1792 // max(len(tiles), 1)
    for k, (material, bare) in enumerate(tiles):
        texture = doc["materials"][material]["pbrMetallicRoughness"]["baseColorTexture"]["index"]
        view = doc["bufferViews"][doc["images"][doc["textures"][texture]["source"]]["bufferView"]]
        image = Image.open(io.BytesIO(blob[view.get("byteOffset", 0):][:view["byteLength"]])).convert("RGB")
        if "gauss" in source.name:
            unit = image.width / 1400
            for box in NUMBERS:
                box = tuple(round(v * unit) for v in box)
                patch = image.crop(box)
                # Small print sits on another panel, whose own middle tone serves. Bright filler outside the parts stays.
                clean = image.getpixel(tuple(round(v * unit) for v in CLEAN)) if box[2] - box[0] > 22 else tuple(sorted(c.getdata())[len(c.getdata()) // 2] for c in patch.split())
                patch.putdata([p if min(p) > 200 else clean for p in patch.getdata()])
                image.paste(patch, box)
            image = image.point(lambda v: round(255 * .74 * (v / 255) ** 1.35))  # Darker with more contrast, as the user asked.
        image = image.resize((width, 512), Image.LANCZOS)
        if bare:
            image = ImageOps.colorize(image.convert("L"), (16, 16, 16), (240, 240, 238), mid=bare).convert("RGB")
        out.paste(image, (k * width, 0))
    for k, colour in enumerate(SWATCHES.values()):
        out.paste(colour, (1792, k * 512 // len(SWATCHES), 2048, (k + 1) * 512 // len(SWATCHES)))
    return out


# --- Blender ----------------------------------------------------------------------------

class Shape:
    """Collects triangles with one flat colour, or with their own texture coordinates."""

    def __init__(self):
        self.points, self.faces, self.uvs = [], [], []
        # The bone that new points follow, the bone of each point, bones as name: (parent, pivot), locators as (name, bone, place).
        self.bone, self.owner, self.bones, self.nodes, self.flight = "Root", [], {"Root": (None, (0, 0, 0))}, [], None

    def add(self, points, faces, colour):
        at = len(self.points)
        self.points += [tuple(p) for p in points]
        self.owner += [self.bone] * len(points)
        for face in faces:
            self.faces.append([at + i for i in face])
            self.uvs.append([swatch(colour)] * len(face) if isinstance(colour, str) else [colour[i] for i in face])

    def box(self, centre, size, colour, turn=(0, 0, 0), taper=1.0):
        """turn is in degrees around x, y and z. taper narrows the top."""
        from mathutils import Euler, Vector
        spin = Euler([math.radians(a) for a in turn]).to_matrix()
        corners = [(x, y, z) for z in (-.5, .5) for y in (-.5, .5) for x in (-.5, .5)]
        points = [Vector(centre) + spin @ Vector((x * size[0] * (taper if z > 0 else 1), y * size[1] * (taper if z > 0 else 1), z * size[2])) for x, y, z in corners]
        self.add(points, [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)], colour)

    def tube(self, a, b, radius, colour, sides=12, end=None):
        """A closed cylinder from a to b, or a cone when end is given."""
        from mathutils import Vector
        a, b = Vector(a), Vector(b)
        turn = (b - a).to_track_quat("Z", "Y").to_matrix()
        ring = [turn @ Vector((math.cos(2 * math.pi * k / sides), math.sin(2 * math.pi * k / sides), 0)) for k in range(sides)]
        end = radius if end is None else end
        points = [a + v * radius for v in ring] + [b + v * end for v in ring]
        sidesf = [(k, (k + 1) % sides, sides + (k + 1) % sides, sides + k) for k in range(sides)]
        self.add(points, sidesf + [tuple(reversed(range(sides))), tuple(range(sides, 2 * sides))], colour)

    def tyre(self, centre, radius, width, hub):
        """Rounder rubber around a source wheel. The source hub stays visible inside."""
        side, turns = 1 if centre[0] > 0 else -1, 28
        profile = [(.38, hub), (.5, hub + .04), (.5, radius * .9), (.36, radius), (-.36, radius), (-.5, radius * .9), (-.5, hub * .5)]
        points = [(centre[0] + side * x * width, centre[1] + r * math.cos(2 * math.pi * k / turns), centre[2] + r * math.sin(2 * math.pi * k / turns))
                  for x, r in profile for k in range(turns)]
        faces = [(i * turns + k, i * turns + (k + 1) % turns, (i + 1) * turns + (k + 1) % turns, (i + 1) * turns + k)[::side] for i in range(len(profile) - 1) for k in range(turns)]
        self.add(points, faces, "rubber")


def load(name):
    """Objects of a source file with their world positions applied."""
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(next((DATA / name).glob("*.glb"))))
    for obj in list(bpy.context.scene.objects):
        if obj.type != "MESH":
            continue
        world = obj.matrix_world.copy()
        obj.parent = None
        obj.data.transform(world)
        obj.matrix_world.identity()
        if world.determinant() < 0:
            obj.data.flip_normals()
    return [o for o in bpy.context.scene.objects if o.type == "MESH"]


def collect(shape, obj, tile=None, tiles=1, colour=None, move=None, keep=lambda points: True):
    layer = obj.data.uv_layers.active.data
    points = [move(v.co) for v in obj.data.vertices]
    at = len(shape.points)
    shape.points += [tuple(p) for p in points]
    shape.owner += [shape.bone] * len(points)
    for face in obj.data.polygons:
        if keep([points[i] for i in face.vertices]):
            shape.faces.append([at + i for i in face.vertices])
            place = lambda uv: ((tile + min(max(uv[0] % 1, .004), .996)) / tiles * .875, 1 - uv[1] % 1)
            shape.uvs.append([swatch(colour)] * len(face.vertices) if colour else [place(layer[k].uv) for k in face.loop_indices])


def simplify(obj, target):
    import bpy
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=.0005)
    bpy.ops.object.mode_set(mode="OBJECT")
    if len(obj.data.polygons) > target:
        modifier = obj.modifiers.new("fewer", "DECIMATE")
        modifier.ratio = target / len(obj.data.polygons)
        bpy.ops.object.modifier_apply(modifier=modifier.name)


def hmmwv(shape, weapon):
    from mathutils import Vector
    scale = .67
    move = lambda v: Vector(((v.x + .08) * scale, (v.y + 2.465) * scale, (v.z + .25) * scale))
    for obj in load("hmmwv"):
        name = obj.name
        if name.startswith(("RUL", "seden")):
            continue  # Steering wheel and seats are hidden behind the windows.
        wheel = name.startswith("KOLESO")
        colour = "dark" if name.startswith("vnut") else "metal" if name.startswith("Shasi") else None
        middle = None
        if wheel:
            spots = [move(obj.matrix_world @ v.co) for v in obj.data.vertices]
            low, high = [Vector([f(p[k] for p in spots) for k in range(3)]) for f in (min, max)]
            middle, radius = (low + high) / 2, (high.z - low.z) / 2
            shape.bone = f"Wheel{sum(b.startswith('Wheel') for b in shape.bones)}"
            shape.bones[shape.bone] = ("Root", tuple(middle))
            shape.tyre(middle, radius, high.x - low.x, radius * .6)
        collect(shape, obj, 0, 1, colour, move, (lambda p: max(math.hypot(q.y - middle.y, q.z - middle.z) for q in p) < radius * .64) if wheel else (lambda p: True))
        shape.bone = "Root"
    # Dark glass just inside the window openings.
    cabin = [(x * .99, y, z) for y, z in ((-.86, 1.32), (-.72, 1.83), (1.1, 1.83), (1.1, 1.32)) for x in (-1, 1)]
    shape.add(cabin, [(0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 7, 6), (6, 7, 1, 0), (0, 2, 4, 6), (7, 5, 3, 1)], "glass")
    shape.nodes += [("left_exhaust", "Root", (.6, 2.2, .5)), ("right_exhaust", "Root", (-.6, 2.2, .5)), ("left_tracks", "Root", (.8, 1.6, 0)), ("right_tracks", "Root", (-.8, 1.6, 0))]
    x, y, z = 0, .22, 1.9
    if weapon == "turret":
        turret(shape, x, y, z)
        return
    shape.tube((x, y, z), (x, y, z + .09), .5, "metal", 20)
    shape.bones.update(Turret=("Root", (x, y, z)), Gun=("Turret", (x, y - .2, z + .5)))
    shape.bone = "Turret"
    # An open shield: two front plates with a slot for the weapon, angled cheeks, sides and a low back.
    for side in (-1, 1):
        shape.box((x + side * .33, y - .5, z + .37), (.34, .035, .58), "paint", (-8, 0, 0))
        shape.box((x + side * .56, y - .33, z + .37), (.035, .4, .58), "paint", (0, 0, side * 28))
        shape.box((x + side * .64, y + .12, z + .32), (.035, .58, .48), "paint")
        shape.box((x + side * .33, y - .523, z + .47), (.2, .02, .13), "glass", (-8, 0, 0))
    shape.box((x, y + .42, z + .2), (1.25, .035, .24), "paint")
    shape.tube((x, y - .2, z + .05), (x, y - .2, z + .4), .05, "metal", 10)
    if weapon == "gun":
        shape.box((x, y - .2, z + .5), (.13, .62, .17), "metal")
        shape.tube((x, y - .5, z + .52), (x, y - .92, z + .52), .052, "metal", 10)
        shape.tube((x, y - .9, z + .52), (x, y - 1.55, z + .52), .03, "metal", 10)
        shape.tube((x, y - 1.5, z + .52), (x, y - 1.64, z + .52), .045, "dark", 10)
        shape.box((x + .19, y - .26, z + .47), (.17, .34, .24), "paint")
        for side in (-1, 1):
            shape.tube((x + side * .06, y + .1, z + .5), (x + side * .06, y + .22, z + .5), .02, "dark", 8)
    else:
        shape.nodes += [("barrel", "Gun", (x + .17, y - 1.1, z + .725)), ("barrel2", "Gun", (x - .17, y - 1.1, z + .725))]
        for side in (-1, 1):
            shape.bone = "Gun"
            shape.tube((x + side * .17, y + .62, z + .68), (x + side * .17, y - .86, z + .72), .105, "paint", 14)
            shape.tube((x + side * .17, y - .84, z + .719), (x + side * .17, y - 1.04, z + .725), .135, "metal", 14)
            shape.tube((x + side * .17, y - 1.03, z + .725), (x + side * .17, y - 1.05, z + .7255), .11, "light", 14)
            shape.tube((x + side * .17, y + .6, z + .68), (x + side * .17, y + .74, z + .677), .105, "metal", 14, .14)
        shape.bone = "Turret"
        shape.box((x, y - .22, z + .5), (.42, .34, .2), "metal")
        shape.box((x - .42, y - .26, z + .7), (.2, .42, .26), "paint")
        shape.box((x - .42, y - .475, z + .72), (.14, .02, .14), "glass")


def turret(shape, x, y, z):
    """Closed turret with an autocannon, a sight and smoke launchers. Shared by the warcar and the aerocar."""
    shape.bones.update(Turret=("Root", (x, y, z)), Gun=("Turret", (x, y - .6, z + .3)))
    shape.nodes.append(("barrel", "Gun", (x, y - 2.14, z + .3)))
    shape.tube((x, y, z), (x, y, z + .1), .58, "metal", 20)
    shape.bone = "Turret"
    shape.tube((x, y, z + .08), (x, y, z + .5), .66, "paint", 8, .5)
    shape.box((x, y - .62, z + .29), (.36, .3, .3), "paint")
    shape.bone = "Gun"
    shape.tube((x, y - .7, z + .3), (x, y - 1.15, z + .3), .062, "metal")
    shape.tube((x, y - 1.1, z + .3), (x, y - 2.0, z + .3), .038, "metal", 10)
    shape.tube((x, y - 1.95, z + .3), (x, y - 2.12, z + .3), .06, "dark", 10)
    shape.bone = "Turret"
    shape.box((x + .3, y - .3, z + .6), (.24, .26, .24), "paint")
    shape.box((x + .3, y - .435, z + .61), (.18, .02, .15), "glass")
    shape.tube((x - .16, y + .1, z + .49), (x - .16, y + .1, z + .55), .24, "paint", 14)
    for side in (-1, 1):
        for k in range(3):
            shape.tube((x + side * .56, y - .12 + k * .13, z + .3), (x + side * .74, y - .2 + k * .13, z + .44), .045, "metal", 8)


def loft(shape, sections, colour):
    """A closed hull through cross-sections, each given as (y, [(x, z), ...]) for its right half from bottom to top."""
    rings = [[(x, y, z) for x, z in half] + [(-x, y, z) for x, z in reversed(half)] for y, half in sections]
    n = len(rings[0])
    faces = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(rings) - 1) for k in range(n)]
    last = (len(rings) - 1) * n
    shape.add([p for ring in rings for p in ring], [f[::-1] for f in faces] + [tuple(range(n)), tuple(reversed(range(last, last + n)))], colour)


def aerocar(shape, _):
    """Our own hovercar after the existing icon: low wedge hull, dark skirt, two lift fans below and thrusters behind."""
    def half(w, low, side, shoulder, top):
        return [(w * .93, low), (w, side), (w * .97, shoulder), (w * .66, top)]
    loft(shape, [(-2.75, half(.78, .78, .86, .95, 1.0)), (-2.45, half(.98, .72, .84, 1.06, 1.14)), (-1.35, half(1.13, .7, .86, 1.24, 1.46)), (-.75, half(1.16, .7, .88, 1.32, 1.72)),
                 (.9, half(1.16, .7, .88, 1.32, 1.74)), (1.9, half(1.12, .7, .88, 1.28, 1.56)), (2.45, half(1.0, .78, .92, 1.2, 1.36))], "paint")
    loft(shape, [(-2.62, half(.82, .55, .62, .72, .8)), (-2.3, half(1.02, .5, .58, .72, .8)), (2.0, half(1.18, .5, .58, .72, .8)), (2.36, half(1.0, .56, .62, .72, .8))], "dark")
    # Lift fans: rounded bowls with a bright rim, hanging clear of the ground.
    for y in (-1.3, 1.1):
        shape.tube((0, y, .54), (0, y, .44), 1.0, "metal", 28)
        shape.tube((0, y, .45), (0, y, .3), .97, "light", 28, .72)
        shape.tube((0, y, .31), (0, y, .26), .72, "metal", 28, .3)
        shape.tube((0, y, .27), (0, y, .2), .16, "dark", 14, .1)
    # Windscreen, side windows, doors with rails, grilles.
    shape.add([(-.66, -1.31, 1.49), (.66, -1.31, 1.49), (.68, -.82, 1.71), (-.68, -.82, 1.71)], [(0, 1, 2, 3)], "glass")
    for side in (-1, 1):
        quad = lambda y0, y1, a, b, out, colour: shape.add(
            [(side * (1.125 + (.766 - 1.125) * f + out), y, 1.32 + .41 * f) for y, f in ((y0, a), (y1, a), (y1, b), (y0, b))], [(0, 1, 2, 3)[::side]], colour)
        quad(-.6, -.02, .3, .8, .02, "glass")
        quad(.12, .7, .3, .8, .02, "glass")
        for y in (-.68, .05, .8):
            shape.box((side * 1.155, y, 1.08), (.03, .03, .42), "metal")
        shape.box((side * 1.17, .33, 1.18), (.035, .24, .05), "metal")
        shape.box((side * 1.17, -.4, 1.18), (.035, .24, .05), "metal")
        shape.box((side * 1.14, 1.35, 1.1), (.05, .7, .24), "metal")
        for k in range(5):
            shape.box((side * 1.17, 1.1 + k * .125, 1.1), (.04, .05, .2), "dark", (25, 0, 0))
        # Nose lamps, thruster pods and rear fins.
        shape.box((side * .62, -2.63, .99), (.26, .16, .1), "light", (18, 0, 0))
        shape.tube((side * .62, 1.7, 1.22), (side * .62, 2.78, 1.22), .3, "paint", 18, .26)
        shape.tube((side * .62, 2.74, 1.22), (side * .62, 2.92, 1.22), .29, "metal", 18, .24)
        shape.tube((side * .62, 2.915, 1.22), (side * .62, 2.925, 1.22), .2, "dark", 18)
        shape.box((side * .62, 2.35, 1.66), (.05, .62, .46), "paint", (-18, 0, 0), .75)
    for k in range(4):
        shape.box((0, 1.32 + k * .16, 1.71 - k * .03), (.8, .07, .05), "metal")
    shape.nodes += [("left_exhaust", "Root", (.62, 2.95, 1.22)), ("right_exhaust", "Root", (-.62, 2.95, 1.22)), ("left_tracks", "Root", (.8, 1.1, 0)), ("right_tracks", "Root", (-.8, 1.1, 0))]
    turret(shape, 0, .15, 1.72)


def coilgun(shape, _):
    """The Gauss rifle, held like the M16: its pistol grip sits where the M16 has one, with the muzzle to -y."""
    from mathutils import Vector
    gun = load("coilgun")[0]
    simplify(gun, 3000)
    points = [v.co for v in gun.data.vertices]
    low, high = [Vector([f(p[k] for p in points) for k in range(3)]) for f in (min, max)]
    below = [p.y for p in points if p.z < low.z + (high.z - low.z) * .3]  # Grip and magazine, nearer to the stock.
    ahead = 1 if sum(below) / len(below) > (low.y + high.y) / 2 else -1
    muzzle, scale = low.y if ahead > 0 else high.y, GRIP[0]
    move = lambda v: Vector(((v.x - (low.x + high.x) / 2) * ahead * scale, ((v.y - muzzle) * ahead - (high.y - low.y) * .8) * scale + GRIP[1], (v.z - low.z) * scale + GRIP[2]))
    collect(shape, gun, 0, 1, None, move)
    ends(shape)


def ends(shape):
    """Muzzle and cartridge locators, as on the M16."""
    front = min(p[1] for p in shape.points)
    tip = [p for p in shape.points if p[1] < front + .05]
    shape.nodes += [("muzzle", None, (0, front - .02, (min(p[2] for p in tip) + max(p[2] for p in tip)) / 2)), ("cartridge", None, (.12, -.56, .3))]


def railgun(shape, _):
    """The railgun has no texture, only a colour for each part. Its barrel points to +x and its grip hangs at x -.045."""
    from mathutils import Matrix, Vector
    parts = load("railgun")
    place = Matrix.Translation((0, .03, .35)) @ Matrix.Scale(28, 4) @ Matrix.Rotation(-math.pi / 2, 4, "Z") @ Matrix.Translation((.052, 0, 0))
    total = sum(len(o.data.polygons) for o in parts)
    for obj in parts:
        obj.data.transform(place)
        count = len(obj.data.polygons)
        simplify(obj, max(12, count * 3400 // total))
        index = int(obj.data.materials[0].name.split("_")[1].split(".")[0])
        shape.add([v.co for v in obj.data.vertices], [list(f.vertices) for f in obj.data.polygons], [(.3 + .4 * (i % 3) / 2, (index + .35 + .3 * (i % 2)) / 31) for i in range(len(obj.data.vertices))])
    ends(shape)


def hawk(shape, tier):
    """Tier 2 is the two-missile launcher and 3 the full one. 4 adds a tracking radar, 5 also two missile pods."""
    import bpy
    from mathutils import Matrix, Vector
    parts = {next(k for k in ("Hull", "Tower", "Rocket", "Tire") if f"_{k}_" in o.name): o for o in load("hawk")}
    everything = [v.co for o in parts.values() for v in o.data.vertices]
    ground = min(v.z for v in everything)
    scale = .0115
    # The launcher is turned a few degrees in the source, so straighten its upper half about the trailer.
    tower = parts["Tower"]
    base = [v.co for v in tower.data.vertices if v.co.z < min(w.co.z for w in tower.data.vertices) + 12]
    pivot = sum(base, Vector()) / len(base)
    # Loose missiles, each measured along its body to find the angle.
    rocket = parts["Rocket"]
    simplify(rocket, 10 ** 6)
    bpy.ops.mesh.separate(type="LOOSE") if bpy.ops.object.mode_set(mode="EDIT") == {"FINISHED"} else None
    bpy.ops.object.mode_set(mode="OBJECT")
    loose = [o for o in bpy.context.selected_objects if o.type == "MESH"]
    bodies = sorted(sorted(loose, key=lambda o: -max(v.co.y for v in o.data.vertices) + min(v.co.y for v in o.data.vertices))[:3], key=lambda o: sum(v.co.x for v in o.data.vertices) / len(o.data.vertices))
    axes = []
    for body in bodies:
        low, high = min(body.data.vertices, key=lambda v: v.co.y).co, max(body.data.vertices, key=lambda v: v.co.y).co
        axes.append((low.copy(), (high - low).copy()))
    yaw = math.atan2(axes[1][1].x, axes[1][1].y)
    straight = Matrix.Translation(pivot) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Translation(-pivot)
    middle = sum((Vector(v.co) for v in parts["Hull"].data.vertices), Vector()) / len(parts["Hull"].data.vertices)

    place = lambda v: Vector(((v.x - middle.x) * scale, (v.y - middle.y) * scale, (v.z - ground) * scale))
    turned = lambda v: place(straight @ v)

    def owner(obj):
        c = sum((v.co for v in obj.data.vertices), Vector()) / len(obj.data.vertices)
        away = [((c - low) - axis * ((c - low).dot(axis) / axis.length_squared)).length for low, axis in axes]
        return away.index(min(away))

    shape.bones["Tower"] = ("Root", tuple(turned(pivot)))
    for index in (0, 2):
        low, axis = axes[index]
        front, back = turned(low), turned(low + axis)
        shape.bones[f"Rocket{index}"] = ("Tower", tuple((front + back) / 2))
        shape.nodes.append((f"rocket{index // 2 + 1}", "Tower", tuple(back)))
        shape.flight = tuple((front - back).normalized())
    for obj in loose:
        index = owner(obj)
        if tier == 2 and index == 1:
            continue
        shape.bone = f"Rocket{index}" if index != 1 else "Tower"
        collect(shape, obj, 2, 4, None, turned)
    simplify(parts["Hull"], 4200)
    simplify(tower, 1700)
    simplify(parts["Tire"], 1100)
    shape.bone = "Tower"
    collect(shape, tower, 1, 4, None, turned)
    shape.bone = "Root"
    collect(shape, parts["Hull"], 0, 4, None, place)
    collect(shape, parts["Tire"], 3, 4, None, place)
    if tier >= 4:
        # A dish on a mast at the back of the trailer.
        x, y = -.62, 1.0
        shape.tube((x, y, .95), (x, y, 3.35), .055, "metal", 10)
        shape.box((x, y + .06, 3.42), (.34, .3, .34), "paint")
        rings = [(0, .0), (.05, .22), (.14, .42), (.27, .6)]
        turns = 24
        points = [(x + r * math.cos(2 * math.pi * k / turns), y - .1 - d, 3.5 + r * math.sin(2 * math.pi * k / turns)) for d, r in rings for k in range(turns)]
        faces = [(i * turns + k, i * turns + (k + 1) % turns, (i + 1) * turns + (k + 1) % turns, (i + 1) * turns + k) for i in range(len(rings) - 1) for k in range(turns)]
        shape.add(points, faces, "light")
        shape.add([(p[0], p[1] + .02, p[2]) for p in points], [f[::-1] for f in faces], "paint")
        shape.tube((x, y - .1, 3.5), (x, y - .55, 3.5), .02, "metal", 8)
        shape.box((x, y - .56, 3.5), (.09, .08, .09), "dark")
    if tier >= 5:
        for side in (-1, 1):
            tilt = math.radians(17)
            centre = Vector((side * 1.72, .1, 2.12))
            along, up = Vector((0, -math.cos(tilt), math.sin(tilt))), Vector((0, math.sin(tilt), math.cos(tilt)))
            shape.box(centre, (.46, 1.7, .5), "paint", (-17, 0, 0))
            for a in (-.11, .11):
                for b in (-.12, .12):
                    front = centre + Vector((a, 0, 0)) + up * b + along * .84
                    shape.tube(front, front + along * .03, .085, "dark", 10)
                    shape.tube(front, front + along * .12, .05, "light", 10, .008)
            shape.box((side * 1.36, .1, 1.98), (.4, .22, .16), "metal")


def pose(name, clip, i, count, flight):
    """Movement of each bone at frame i as (offset, (degrees, axis), scale). Bones that are left out stay at rest."""
    from mathutils import Vector
    t = 2 * math.pi * i / (count - 1)
    turn = lambda degrees, axis: ((0, 0, 0), (degrees, axis), 1)
    if name == "anti_air":
        # The launcher hangs on the artillery frame of the base game, whose own spot is nearer to the soldier.
        moves = {"Root": (((LAUNCHER_X + .86) / LAUNCHER_SCALE, 1.5 / LAUNCHER_SCALE, .012 * math.sin(3 * t) if clip == "move" else 0), (0, "X"), 1)}
        if clip == "idle":
            moves["Tower"] = turn(6 * math.sin(t), "Z")
        if clip == "attack":
            for bone, start in (("Rocket0", 4), ("Rocket2", 24)):
                k = i - start
                if 0 < k <= 12:
                    moves[bone] = (tuple(Vector(flight) * (.16 * k * k)), (0, "X"), 1 if k < 12 else .001)
                elif 12 < k and i < 72:
                    moves[bone] = ((0, 0, 0), (0, "X"), .001)  # The next missile comes with the reload at the end.
        return moves
    moves = {}
    if clip == "idle":
        moves = {"Turret": turn(14 * math.sin(t), "Z")}
    if clip == "move":
        moves = {"Root": ((0, 0, .018 * math.sin(2 * t)), (.35 * math.sin(t), "X"), 1), **{f"Wheel{k}": turn(360 * i / (count - 1), "X") for k in range(4)}}
    if name == "aerocar" and clip != "attack":
        moves["Root"] = ((0, 0, .05 * math.sin(t)), ((1.2 if clip == "move" else .5) * math.sin(t), "Y"), 1)
    if clip == "attack":
        # Bursts of three from the cannon, a single push from the missile tubes.
        kick = .09 * max(0, 1 - (i % 4) / 2.5) * (i % 20 < 12) if name != "armored_car_missile" else .12 * max(0, 1 - (i % 20 - 1) / 6) * (i % 20 > 0)
        moves = {"Gun": ((0, kick * (0 < i < count - 1), 0), (0, "X"), 1)}
    return moves


def rigged(name, shape, model):
    """Skeleton, locators and clips for a vehicle, or only the locators for a rifle."""
    import bpy
    from mathutils import Matrix, Vector
    from bl_ext.user_default.io_pdx_mesh.pdx_blender import blender_import_export as pdx

    scene, rig = bpy.context.scene, None
    scene.render.fps = 20
    if name in CLIPS:
        rig = bpy.data.objects.new("rig", bpy.data.armatures.new("rig"))
        scene.collection.objects.link(rig)
        bpy.context.view_layer.objects.active = rig
        bpy.ops.object.mode_set(mode="EDIT")
        for bone, (parent, _) in shape.bones.items():
            made = rig.data.edit_bones.new(bone)
            made.head, made.tail = (0, 0, 0), (0, 1, 0)
            if parent:
                made.parent = rig.data.edit_bones[parent]
        bpy.ops.object.mode_set(mode="OBJECT")
        model.parent = rig
        model.modifiers.new("Skin", "ARMATURE").object = rig
    for node, bone, place in shape.nodes:
        empty = bpy.data.objects.new(node, None)
        scene.collection.objects.link(empty)
        if rig:
            empty.parent, empty.parent_type, empty.parent_bone = rig, "BONE", bone
            bpy.context.view_layer.update()
        empty.matrix_world = Matrix.Translation(place)
    bpy.context.view_layer.update()
    pdx.export_meshfile(str(CACHE / f"{name}_source.mesh"))
    for clip, count in CLIPS.get(name, {}).items():
        rig.animation_data_clear()
        scene.frame_start, scene.frame_end = 1, count
        for i in range(count):
            moves = pose(name, clip, i, count, shape.flight)
            assert set(moves) <= set(shape.bones) | {f"Wheel{k}" for k in range(4)}, moves
            for bone, (_, pivot) in shape.bones.items():
                offset, (degrees, axis), size = moves.get(bone, ((0, 0, 0), (0, "X"), 1))
                pivot = Vector(pivot)
                rig.pose.bones[bone].matrix_basis = (Matrix.Translation(Vector(offset)) @ Matrix.Translation(pivot) @ Matrix.Rotation(math.radians(degrees), 4, axis)
                                                     @ Matrix.Scale(size, 4) @ Matrix.Translation(-pivot))
                for prop in ("location", "rotation_quaternion", "scale"):
                    rig.pose.bones[bone].keyframe_insert(data_path=prop, frame=i + 1)
        scene.frame_set(1)
        pdx.export_animfile(str(CACHE / f"{name}_{clip}.anim"), frame_start=1, frame_end=count)


def verify(names):
    """Reimport the exported files and measure what moves."""
    import bpy
    import numpy as np
    from bl_ext.user_default.io_pdx_mesh.pdx_blender import blender_import_export as pdx

    for name in names:
        for clip, count in CLIPS.get(name, {}).items():
            bpy.ops.wm.read_factory_settings(use_empty=True)
            pdx.import_meshfile(str(CACHE / f"{name}_source.mesh"), join_materials=False)
            pdx.import_animfile(str(CACHE / f"{name}_{clip}.anim"))
            scene = bpy.context.scene
            model, = [o for o in scene.objects if o.type == "MESH"]
            groups = {g.index: g.name for g in model.vertex_groups}
            owner = np.array([groups[v.groups[0].group] for v in model.data.vertices])
            shapes = []
            for frame in range(1, count + 1):
                scene.frame_set(frame)
                data = model.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
                flat = np.empty(len(data.vertices) * 3)
                data.vertices.foreach_get("co", flat)
                shapes.append(flat.reshape(-1, 3))
            shapes = np.array(shapes)
            assert np.isfinite(shapes).all() and np.abs(shapes[0] - shapes[-1]).max() < .002, f"{name} {clip} does not loop"
            moved = np.linalg.norm(shapes - shapes[:1], axis=-1).max(0)
            travel = {b: round(float(moved[owner == b].max()), 2) for b in dict.fromkeys(owner)}
            print("BUILT", name, clip, "low", shapes[..., 2].min().round(2), "high", shapes[..., 2].max().round(2), "travel", travel,
                  "locators", sum(o.type == "EMPTY" for o in scene.objects))
            if clip == "move" and "Wheel0" in travel:
                tyre = shapes[:, owner == "Wheel0"]
                top = tyre[0][:, 2].argmax()
                assert travel["Wheel0"] > .6 and tyre[3][top, 1] < tyre[0][top, 1], "Wheels turn backwards"
            if clip == "attack":
                assert travel["Rocket0" if name == "anti_air" else "Gun"] > .05


def install():
    """Clips of the vehicles, and the rifles with their texture."""
    sys.path.insert(0, str(ROOT / "agent_tools"))
    import numpy as np
    import unit_layout as L
    import vehicle_camo as V

    folder = ROOT / "gfx/models/units/weapons"
    for name, clips in CLIPS.items():
        for clip in clips:
            L.model(name, f"_{clip}.anim").write_bytes((CACHE / f"{name}_{clip}.anim").read_bytes())
    for gun in ("coilgun", "railgun"):
        data, arrays = V.read_mesh(CACHE / f"{gun}_source.mesh")
        assert b"muzzle" in data and b"cartridge" in data, f"{gun} was built before its locators. Run build_ground_units.py {gun}."
        # The exporter gives flat-coloured parts one tangent for every surface. Along a normal the game cannot light it.
        normal, tangent = arrays["n"], arrays["ta"].copy()
        bad = abs((normal * tangent[:, :3]).sum(1)) > .5
        side = np.where(abs(normal[bad][:, 1:2]) < .9, [[0., 1., 0.]], [[1., 0., 0.]])
        side = side - normal[bad] * (side * normal[bad]).sum(1, keepdims=True)
        tangent[bad, :3] = side / np.linalg.norm(side, axis=1, keepdims=True)
        V.write_mesh(folder / f"lok_{gun}.mesh", data, {"ta": tangent}, f"lok_{gun}_diffuse.dds")
        subprocess.run(["magick", str(CACHE / f"{gun}_atlas.png"), "-resize", "1024x256!" if gun == "coilgun" else "64x1024!", "-alpha", "off", "-define", "dds:compression=dxt1",
                        "-define", "dds:mipmaps=" + ("8" if gun == "coilgun" else "3"), str(folder / f"lok_{gun}_diffuse.dds")], check=True)
    print("Installed clips and rifles")


def build(names):
    import bpy
    from bl_ext.user_default.io_pdx_mesh.pdx_blender import blender_import_export as pdx

    for name in names:
        source, version = VERSIONS[name]
        shape = Shape()
        globals()[source](shape, version)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(shape.points, [], shape.faces)
        layer = mesh.uv_layers.new()
        used = shape.owner
        for face, uvs in zip(mesh.polygons, shape.uvs):
            for k, uv in zip(face.loop_indices, uvs):
                layer.data[k].uv = (uv[0], 1 - uv[1])
        model = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(model)
        if name in CLIPS:
            for bone in shape.bones:
                model.vertex_groups.new(name=bone).add([k for k, b in enumerate(used) if b == bone], 1, "REPLACE")
        bpy.context.view_layer.objects.active = model
        model.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.delete_loose()
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.quads_convert_to_tris()
        bpy.ops.object.mode_set(mode="OBJECT")
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
        mesh.set_sharp_from_angle(angle=math.radians(38))
        image = bpy.data.images.load(str(CACHE / f"{source}_atlas.png"))
        material = bpy.data.materials.new(name)
        material.use_nodes = True
        material[pdx.PDX_SHADER] = "PdxMeshAdvanced"
        for slot in ("Base Color", "Normal", "Roughness"):
            node = material.node_tree.nodes.new("ShaderNodeTexImage")
            node.image = image
            material.node_tree.links.new(node.outputs[0], material.node_tree.nodes["Principled BSDF"].inputs[slot])
        mesh.materials.append(material)
        rigged(name, shape, model)
        size = [max(p[k] for p in shape.points) - min(p[k] for p in shape.points) for k in range(3)]
        print("BUILT", name, len(mesh.polygons), "triangles", [round(s, 2) for s in size], "lowest", round(min(p[2] for p in shape.points), 3))


def beside(only=""):
    """Launchers and the howitzer with their soldier. The spots are the attach points of the base game's artillery frame."""
    import bpy
    import numpy as np
    from mathutils import Matrix, Vector
    from bl_ext.user_default.io_pdx_mesh.pdx_blender import blender_import_export as io

    soldiers = CACHE.parent / "infantry_camo"
    units, sources = ROOT / "gfx/models/units", ROOT / "agent_tools/model_sources"
    generic, katzen = soldiers / "generic.mesh", soldiers / "katzen.mesh"
    loxian, sobaki = sources / "loxian/loxian_infantry.mesh", sources / "sobaki/sobaki_infantry.mesh"
    coil, rail = CACHE / "coilgun_source.mesh", CACHE / "railgun_source.mesh"
    # Picture, towed weapon, colour, soldier, the soldier's mesh, rifle.
    for picture, gun, scheme, soldier, mesh, rifle in (
            ("howitzer", "artillery", "woodland", "generic", generic, None), ("anti_air_woodland", "anti_air", "woodland", "generic", generic, None),
            ("anti_air_desert", "anti_air", "desert", "loxian", loxian, None), ("anti_air_tundra", "anti_air", "tundra", "sobaki", sobaki, None),
            ("anti_air_grey", "anti_air", "grey", "katzen", katzen, None), ("held_m16", None, "woodland", "generic", generic, None),
            ("held_generic", None, "woodland", "generic", generic, coil), ("held_loxian", None, "desert", "loxian", loxian, coil),
            ("held_sobaki", None, "tundra", "sobaki", sobaki, coil), ("held_katzen", None, "grey", "katzen", katzen, coil),
            ("held_rail_generic", None, "woodland", "generic", generic, rail), ("held_rail_loxian", None, "desert", "loxian", loxian, rail),
            ("held_rail_sobaki", None, "tundra", "sobaki", sobaki, rail), ("held_rail_katzen", None, "grey", "katzen", katzen, rail)):
        if not picture.startswith(only):
            continue

        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        shown = []

        def add(path, place, texture=None, clip=None, first_only=False):
            old = set(scene.objects)
            io.import_meshfile(str(path), join_materials=False)
            if clip:
                io.import_animfile(clip)
                scene.frame_set(1)
            bpy.context.view_layer.update()
            graph = bpy.context.evaluated_depsgraph_get()
            new = [o for o in scene.objects if o not in old]
            rig = next((o for o in new if o.type == "ARMATURE"), None)
            hand = rig.matrix_world @ rig.pose.bones["Right_Hand_node"].matrix if rig and "Right_Hand_node" in rig.pose.bones else None
            for k, obj in enumerate(o for o in new if o.type == "MESH" and len(o.data.polygons) > 20):
                data = bpy.data.meshes.new_from_object(obj.evaluated_get(graph), depsgraph=graph)
                data.transform(place @ obj.matrix_world)
                material = bpy.data.materials.new("paint")
                material.use_nodes = True
                tree = material.node_tree
                tree.nodes.clear()
                shader, out = tree.nodes.new("ShaderNodeBsdfDiffuse"), tree.nodes.new("ShaderNodeOutputMaterial")
                tree.links.new(shader.outputs[0], out.inputs[0])
                shader.inputs[0].default_value = (.035, .037, .04, 1)
                if texture and (k == 0 or not first_only):
                    image = tree.nodes.new("ShaderNodeTexImage")
                    image.image = bpy.data.images.load(str(texture))
                    tree.links.new(image.outputs[0], shader.inputs[0])
                data.materials.clear()
                data.materials.append(material)
                shown.append(data)
            for obj in new:
                bpy.data.objects.remove(obj)
            return hand

        stand = Matrix.Translation((.99, .81, 0))
        hand = add(mesh, stand, soldiers / f"{soldier}_{scheme}.png", GAME + "/gfx/models/units/GER_infantry_idle_mg.anim", True)
        if hand:
            add(rifle or units / "weapons/lok_m16.mesh", stand @ hand, CACHE / rifle.name.replace("_source.mesh", "_atlas.png") if rifle else None)
        if gun == "artillery":
            add(CACHE / "artillery.mesh", Matrix.Translation((-.86, -1.5, 0)), CACHE / f"{gun}_{scheme}.png")
        elif gun:
            add(CACHE / f"{gun}.mesh", Matrix.Translation((LAUNCHER_X, 0, 0)) @ Matrix.Scale(LAUNCHER_SCALE, 4), CACHE / f"{gun}_{scheme}.png")
        points = np.vstack([[v.co for v in d.vertices] for d in shown])
        for data in shown:
            scene.collection.objects.link(bpy.data.objects.new("shown", data))
        d = Vector((-.75, -1, .55)).normalized()
        turn = d.to_track_quat("Z", "Y")
        axes = np.array(turn.to_matrix())
        flat = points @ axes
        camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
        scene.collection.objects.link(camera)
        scene.camera, camera.data.type = camera, "ORTHO"
        camera.rotation_euler = turn.to_euler()
        camera.location = Vector(axes @ ((flat.min(0) + flat.max(0)) / 2)) + d * 40
        camera.data.ortho_scale = 15 if gun else 11.5  # The same for every picture, so sizes compare.
        sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        sun.data.energy, sun.rotation_euler = 3, (.7, -.3, -.5)
        scene.collection.objects.link(sun)
        scene.world = bpy.data.worlds.new("world")
        scene.world.use_nodes = True
        scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.75, .8, .9, 1)
        scene.world.node_tree.nodes["Background"].inputs[1].default_value = .8
        scene.render.engine, scene.view_settings.view_transform = "BLENDER_EEVEE_NEXT", "Standard"
        scene.render.resolution_x, scene.render.resolution_y = 640, 480
        scene.render.filepath = str(CACHE / f"beside_{picture}.png")
        bpy.ops.render.render(write_still=True)
        print("BUILT", picture, "beside", soldier, "holding a rifle" if hand else "unarmed", "box", points.min(0).round(1), points.max(0).round(1))


if __name__ == "__main__":
    if "bpy" in sys.modules and "beside" in sys.argv:
        beside("" if sys.argv[-1] == "beside" else sys.argv[-1])
    elif "bpy" in sys.modules:
        build(sys.argv[sys.argv.index("--") + 1:])
        verify(sys.argv[sys.argv.index("--") + 1:])
    elif "--install" in sys.argv:
        install()
    else:
        names = sys.argv[1:] or list(VERSIONS)
        CACHE.mkdir(parents=True, exist_ok=True)
        palette(next((DATA / "railgun").glob("*.glb"))).save(CACHE / "railgun_atlas.png")
        # A middle grey means the tile loses its colour: white missiles.
        for source, tiles in (("hmmwv", [(0, None)]), ("aerocar", []), ("coilgun", [(0, None)]), ("hawk", [(0, None), (1, None), (2, (176, 177, 174)), (3, None)])):
            image = atlas(next((DATA / source).glob("*.glb"), None), tiles)
            image.save(CACHE / f"{source}_atlas.png")
            image.save(CACHE / f"{source}_atlas.dds")
        run = subprocess.run(["C:/Program Files/Blender Foundation/Blender 4.3/blender.exe", "-b", "--python-exit-code", "1", "-P", __file__, "--", *names],
                             capture_output=True, text=True, errors="replace")
        print("\n".join(line for line in run.stdout.splitlines() if line.startswith("BUILT")))
        if run.returncode:
            sys.exit((run.stdout + run.stderr)[-2500:])
