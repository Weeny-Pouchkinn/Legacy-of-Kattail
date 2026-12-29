"""Turns downloaded warships into fleet models and draws preview sheets. See ship_models.md.

Usage: python agent_tools/ship_models.py [build] [paint] [render] [sheet] [--only NAME ...]
Results go to agent_tools/output/naval_models. install_ships.py puts them in the mod.
"""
import argparse
import json
import math
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "agent_tools/data"
CACHE = ROOT / "agent_tools/cache/ship_models"
OUTPUT = ROOT / "agent_tools/output/naval_models"
BLENDER = Path(os.environ.get("BLENDER", "C:/Program Files/Blender Foundation/Blender 4.3/blender.exe"))
SIZE = 2048

# bow: direction of the bow in the source. water: height of the waterline above the keel, per ship length.
# length: size on the map, on the scale of LENGTHS below. drop: source materials to leave out.
SHIPS = {
    "missouri": dict(bow="-X", water=.043, length=19, faces=8000, title="Battleship", drop=["Material.004"],
                     tone={"phong1": .3, "phong2": .3, "phong3": .3, "HullDark.001": .3}),
    "new_hampshire": dict(bow="-X", water=.045, length=21.5, faces=8000, title="Super-Heavy Railgun Battleship",
                          erase=[(.19, .24, .06, .09), (.67, .705, .12, .145)], flags="phong8", deck=.97),
    "shtorm": dict(bow="-Y", water=.038, length=21, faces=5000, title="Supercarrier", textured=True),
    "cvgn90": dict(bow="-X", water=.040, length=23, faces=7600, title="Ultra-Heavy Battlecarrier", flags="phong8"),
    "tk17": dict(bow="+X", water=.056, length=13.5, faces=7000, title="Ballistic Submarine", textured=True),
}
# Installed hulls: mesh length times the scale of the base game's entity.
LENGTHS = {"submarine": 11.8, "destroyer": 13.1, "light_cruiser": 17.4, "heavy_cruiser": 17.6, "carrier": 18.2}
TITLES = {"submarine": "Submarine", "destroyer": "Frigate", "light_cruiser": "Destroyer", "heavy_cruiser": "Cruiser", "carrier": "Carrier"}


# ---------------------------------------------------------------- inside Blender
def tone_of(material, spec):
    """Encode a flat source material as (kind, brightness). Kind 1 is hull red, .5 is brass, 0 is grey."""
    for name, value in spec.get("tone", {}).items():
        if material.name == name:
            return 0, value
    node = next((n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if material.node_tree else None
    r, g, b = list(node.inputs["Base Color"].default_value)[:3] if node else (.3, .3, .3)
    if r > .3 and r > 2.5 * g and b < .3:
        return (.5, .3) if g > .12 else (1, .3)
    if r > .15 and b < .4 * r:
        return .5, .3
    return 0, .2126 * r + .7152 * g + .0722 * b


def build(name):
    import bmesh
    import bpy
    import numpy as np
    from mathutils import Matrix, Vector

    spec = SHIPS[name]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(DATA / name / f"{name}.glb"))
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    models = [o for o in scene.objects if o.type == "MESH"]
    for o in models:
        world = o.matrix_world.copy()
        o.parent = None
        o.data = o.data.copy()
        o.data.transform(world)
        if world.determinant() < 0:
            o.data.flip_normals()
        o.matrix_world = Matrix()
        o.modifiers.clear()
        o.vertex_groups.clear()
        if spec.get("textured"):  # Joining parts that only touch would make simplify tear the hull apart.
            shape = bmesh.new()
            shape.from_mesh(o.data)
            bmesh.ops.remove_doubles(shape, verts=shape.verts, dist=max(o.data.vertices[0].co.length, 1) * 1e-6)
            shape.to_mesh(o.data)
            shape.free()
        if o.data.uv_layers:
            o.data.uv_layers[0].name = "source"
        elif spec.get("textured"):
            o.data.uv_layers.new(name="source")
    for o in [o for o in scene.objects if o.type != "MESH"]:
        bpy.data.objects.remove(o)
    bpy.ops.object.select_all(action="DESELECT")
    for o in models:
        o.select_set(True)
    bpy.context.view_layer.objects.active = models[0]
    if len(models) > 1:
        bpy.ops.object.join()
    ship = bpy.context.view_layer.objects.active

    # Bow towards -Y, keel at zero, length one. Then t runs from bow to stern and x to port or starboard.
    turn = {"-X": math.pi / 2, "+X": -math.pi / 2, "-Y": 0}[spec["bow"]]
    ship.data.transform(Matrix.Rotation(turn, 4, "Z"))
    p = np.array([v.co for v in ship.data.vertices])
    lo, hi = p.min(0), p.max(0)
    size = hi[1] - lo[1]
    ship.data.transform(Matrix.Scale(1 / size, 4) @ Matrix.Translation(-Vector(((lo[0] + hi[0]) / 2, lo[1], lo[2]))))

    # Split into loose parts, then drop flags, numbers and details too small to see on the map.
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    if not spec.get("textured"):  # These ships are cut into one object per material, so the seams must close.
        bpy.ops.mesh.remove_doubles(threshold=.00004)
    bpy.ops.mesh.quads_convert_to_tris()
    bpy.ops.mesh.separate(type="LOOSE")
    bpy.ops.object.mode_set(mode="OBJECT")
    parts = []
    for o in scene.objects:
        q = np.array([v.co for v in o.data.vertices])
        names = {o.material_slots[f.material_index].name for f in o.data.polygons} if o.material_slots else set()
        parts.append((o, q.min(0), q.max(0), len(o.data.polygons), names))
    flags = [(a, b) for _, a, b, _, names in parts if spec.get("flags") and any(n.endswith(spec["flags"]) for n in names)]

    def unwanted(a, b, names):
        span = np.sort(b - a)
        if names and names <= set(spec.get("drop", [])):
            return True
        if any((a > c - .004).all() and (b < d + .004).all() and span[2] < .03 for c, d in flags):
            return True
        if any(a[1] > t0 and b[1] < t1 and a[2] > z0 and b[2] < z1 for t0, t1, z0, z1 in spec.get("erase", [])):
            return True
        return not spec.get("textured") and (span[2] < .0035 or span[1] < .0006)

    kept = []
    for o, a, b, n, names in parts:
        if unwanted(a, b, names):
            bpy.data.objects.remove(o)
        else:
            kept.append((o, n, float(np.linalg.norm(b - a))))
    print("SHIP", name, "parts", len(parts), "kept", len(kept), "faces", sum(n for _, n, _ in kept))

    # Spend the triangles by visible size, so that a small dense part cannot use up the budget.
    low, high = 0.0, 1e6
    for _ in range(60):
        k = (low + high) / 2
        total = sum(min(n, max(12, k * d)) for _, n, d in kept)
        low, high = (k, high) if total < spec["faces"] else (low, k)
    for o, n, d in kept:
        limit = max(12, int(low * d))
        if d > .3:
            print("SHIP", name, "large part", n, "to", min(n, limit), "size", round(d, 2))
        if n > limit:
            simplify_part(o, limit / n)
    bpy.ops.object.select_all(action="DESELECT")
    for o, _, _ in kept:
        o.select_set(True)
    bpy.context.view_layer.objects.active = kept[0][0]
    bpy.ops.object.join()
    ship = bpy.context.view_layer.objects.active
    ship.name = name
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.quads_convert_to_tris()
    if not spec.get("textured"):
        bpy.ops.mesh.normals_make_consistent(inside=False)
    ship.data.uv_layers.active = ship.data.uv_layers.new(name="paint")
    bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.0015, margin_method="ADD", area_weight=.3)
    bpy.ops.object.mode_set(mode="OBJECT")
    for f in ship.data.polygons:
        f.use_smooth = False
    print("SHIP", name, "result", len(ship.data.polygons), "faces")

    # Bake source colour, place, direction and shading into the new texture space.
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.render.threads_mode, scene.render.threads = "FIXED", 4
    scene.world = bpy.data.worlds.new("world")
    scene.world.light_settings.distance = .03
    ship.data.uv_layers["paint"].active = True
    ship.data.uv_layers["paint"].active_render = True
    slots = [s.material for s in ship.material_slots]
    images = {}
    for kind in ("source", "place", "facing", "ao"):
        images[kind] = bpy.data.images.new(kind, SIZE, SIZE, float_buffer=True, is_data=True)
    for m in {m.name: m for m in slots if m}.values():
        base = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        picture = None
        if spec.get("textured") and base and base.inputs["Base Color"].is_linked:
            node = base.inputs["Base Color"].links[0].from_node
            while node.type != "TEX_IMAGE":  # Through a mix or colour node.
                node = next(i.links[0].from_node for i in node.inputs if i.is_linked)
            picture = node.image
        kind, value = (0, 0) if spec.get("textured") else tone_of(m, spec)
        m["ship"] = [kind, value]
        tree = m.node_tree
        tree.nodes.clear()
        out = tree.nodes.new("ShaderNodeOutputMaterial")
        glow = tree.nodes.new("ShaderNodeEmission")
        tree.links.new(glow.outputs[0], out.inputs[0])
        target = tree.nodes.new("ShaderNodeTexImage")
        target.name = "target"
        geometry = tree.nodes.new("ShaderNodeNewGeometry")
        geometry.name = "geometry"
        flat = tree.nodes.new("ShaderNodeCombineXYZ")
        flat.name = "flat"
        flat.inputs[0].default_value, flat.inputs[1].default_value = kind, value
        flat.inputs[2].default_value = 0
        if picture:
            uv = tree.nodes.new("ShaderNodeUVMap")
            uv.uv_map = "source"
            tex = tree.nodes.new("ShaderNodeTexImage")
            tex.name, tex.image = "picture", picture
            tree.links.new(uv.outputs[0], tex.inputs[0])
        tree.nodes.active = target
    used = {m.name: m for m in slots if m}.values()
    for kind, image in images.items():
        for m in used:
            nodes = m.node_tree.nodes
            nodes["target"].image = image
            source = {"source": nodes.get("picture") or nodes["flat"], "place": nodes["geometry"], "facing": nodes["geometry"], "ao": nodes["flat"]}[kind]
            socket = source.outputs["Position"] if kind == "place" else source.outputs["True Normal"] if kind == "facing" else source.outputs[0]
            m.node_tree.links.new(socket, next(n for n in nodes if n.type == "EMISSION").inputs[0])
        scene.cycles.samples = 24 if kind == "ao" else 1
        bpy.ops.object.bake(type="AO" if kind == "ao" else "EMIT", margin=6)
        pixels = np.empty(SIZE * SIZE * 4, np.float32)
        image.pixels.foreach_get(pixels)
        np.save(CACHE / f"{name}_{kind}.npy", pixels.reshape(SIZE, SIZE, 4)[::-1, :, :3])

    ship.data.materials.clear()
    ship.data.uv_layers.remove(ship.data.uv_layers["source"]) if "source" in ship.data.uv_layers else None
    for image in list(bpy.data.images):
        bpy.data.images.remove(image)
    bpy.ops.wm.save_as_mainfile(filepath=str(CACHE / f"{name}.blend"))


def export(name):
    """Write the built ship as plain arrays for install_ships.py: length one, bow towards -Y, keel at zero."""
    import bpy
    import numpy as np
    bpy.ops.wm.open_mainfile(filepath=str(CACHE / f"{name}.blend"))
    mesh = bpy.data.objects[name].data
    mesh.calc_loop_triangles()
    loops = np.array([t.loops[:] for t in mesh.loop_triangles])
    normals = np.array([list(t.split_normals[k]) for t in mesh.loop_triangles for k in range(3)])
    corners = loops.ravel()
    points = np.array([v.co for v in mesh.vertices])[np.array([l.vertex_index for l in mesh.loops])[corners]]
    uv = np.array([list(d.uv) for d in mesh.uv_layers["paint"].data])[corners]
    # Number the loose parts, so that turrets can be picked out by position.
    group = np.arange(len(mesh.vertices))
    edges = np.array([e.vertices[:] for e in mesh.edges])
    while True:
        low = np.minimum(group[edges[:, 0]], group[edges[:, 1]])
        new = group.copy()
        np.minimum.at(new, edges[:, 0], low)
        np.minimum.at(new, edges[:, 1], low)
        if (new == group).all():
            break
        group = new[new]
    part = group[np.array([l.vertex_index for l in mesh.loops])[corners]]
    rows, back = np.unique(np.c_[points, normals, uv, part].round(6), axis=0, return_inverse=True)
    np.savez(CACHE / f"{name}_mesh.npz", p=rows[:, :3], n=rows[:, 3:6], uv=rows[:, 6:8], part=rows[:, 8], tri=back.reshape(-1, 3))
    print("SHIP", name, len(rows), "vertices", len(back) // 3, "triangles")


def simplify_part(obj, ratio):
    import bpy
    bpy.context.view_layer.objects.active = obj
    modifier = obj.modifiers.new("fewer", "DECIMATE")
    modifier.ratio = ratio
    bpy.ops.object.modifier_apply(modifier=modifier.name)


def fleet_scene():
    """An empty scene with the light shared by every picture."""
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.world = bpy.data.worlds.new("world")
    scene.world.color = (.42, .44, .47)
    for turn, power in (((.75, .25, .5), 2.8), ((.9, -.5, -1.2), .7)):
        light = bpy.data.lights.new("sun", "SUN")
        light.energy = power
        light.angle = .05
        obj = bpy.data.objects.new("sun", light)
        obj.rotation_euler = turn
        scene.collection.objects.link(obj)
    camera = bpy.data.cameras.new("camera")
    camera.type = "ORTHO"
    camera.clip_end = 1000
    scene.camera = bpy.data.objects.new("camera", camera)
    scene.collection.objects.link(scene.camera)
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = 32
    scene.view_settings.view_transform = "Standard"
    scene.render.film_transparent = True
    return scene


def painted(path):
    import bpy
    m = bpy.data.materials.new(Path(path).stem)
    m.use_nodes = True
    shader = m.node_tree.nodes["Principled BSDF"]
    shader.inputs["Roughness"].default_value = .75
    shader.inputs["Specular IOR Level"].default_value = .2
    image = m.node_tree.nodes.new("ShaderNodeTexImage")
    image.image = bpy.data.images.load(str(path))
    m.node_tree.links.new(image.outputs[0], shader.inputs["Base Color"])
    return m


def place(name):
    """Load a new or installed ship with its bow towards +X, its keel centred below the origin and its map length."""
    import bpy
    import numpy as np
    from mathutils import Matrix, Vector
    scene = bpy.context.scene
    if name in SHIPS:
        with bpy.data.libraries.load(str(CACHE / f"{name}.blend")) as (_, wanted):
            wanted.objects = [name]
        ship = wanted.objects[0]
        scene.collection.objects.link(ship)
        ship.data.materials.append(painted(CACHE / f"{name}_paint.png"))
        bow, length = -1, SHIPS[name]["length"]
    else:
        from power_armor import importer
        before = set(scene.objects)
        importer().import_meshfile(str(ROOT / f"gfx/models/units/{name}/lok_{name}.mesh"), join_materials=False)
        new = [o for o in scene.objects if o not in before]
        bpy.context.view_layer.update()
        ship = next(o for o in new if o.type == "MESH")
        world = ship.matrix_world.copy()
        ship.parent = None
        ship.modifiers.clear()
        ship.data.transform(world)
        ship.matrix_world = Matrix()
        for o in new:
            if o is not ship:
                bpy.data.objects.remove(o)
        ship.data.materials.clear()
        ship.data.materials.append(painted(ROOT / f"gfx/models/units/{name}/lok_{name}_diffuse.dds"))
        bow, length = INSTALLED_BOW[name], LENGTHS[name]
    p = np.array([v.co for v in ship.data.vertices])
    lo, hi = p.min(0), p.max(0)
    middle = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]))
    ship.data.transform(Matrix.Rotation(-bow * math.pi / 2, 4, "Z") @ Matrix.Scale(length / (hi[1] - lo[1]), 4) @ Matrix.Translation(-middle))
    return ship, length


# Which way each installed hull points along Blender's Y after import.
INSTALLED_BOW = {"submarine": -1, "destroyer": -1, "light_cruiser": -1, "heavy_cruiser": -1, "carrier": -1}


def shoot(scene, path, target, direction, width, size):
    from mathutils import Vector
    camera, direction = scene.camera, Vector(direction).normalized()
    camera.data.ortho_scale = width * max(1, size[1] / size[0])  # Blender measures the longer side.
    camera.location = Vector(target) + direction * 200
    camera.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
    if abs(direction.z) > .99:
        camera.rotation_euler = (0, 0, 0)
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.filepath = str(path)
    import bpy
    bpy.ops.render.render(write_still=True)


def render(name):
    sys.path.insert(0, str(ROOT / "agent_tools"))
    if name != "fleet":
        scene = fleet_scene()
        _, length = place(name)
        middle = (0, 0, length * .055)
        shoot(scene, CACHE / f"{name}_side.png", middle, (0, -1, .06), length * 1.04, (1600, 700))
        if name in SHIPS:
            shoot(scene, CACHE / f"{name}_top.png", (0, 0, 0), (0, 0, 1), length * 1.04, (1600, 480))
            shoot(scene, CACHE / f"{name}_view.png", middle, (.75, -.8, .62), length * .86, (1600, 900))
        return
    scene = fleet_scene()
    for each, y in zip(LINE, ROWS):
        ship, length = place(each)
        ship.location = (length / 2, -y, 0)
    shoot(scene, CACHE / "fleet.png", (11.5, -ROWS[-1] / 2, 0), (0, -.55, 1), 25, (1700, int(1700 * ((ROWS[-1] + 7) * .876) / 25)))


LINE = ["submarine", "tk17", "destroyer", "light_cruiser", "heavy_cruiser", "missouri", "new_hampshire", "carrier", "shtorm", "cvgn90"]
ROWS = [0, 4, 7.5, 11, 15, 19, 23.5, 28.5, 34.5, 41.5]  # Distance of each ship from the first.


# ---------------------------------------------------------------- outside Blender
HULL, DECK, RED, BLACK = (118, 126, 133), (86, 89, 93), (150, 44, 34), (38, 41, 45)


def noise(shape, cell, seed):
    import numpy as np
    from scipy.ndimage import zoom
    grid = np.random.default_rng(seed).random([s // cell + 2 for s in shape])
    return zoom(grid, cell, order=1)[:shape[0], :shape[1]] - .5


def stroke(t, v, start, end, width, dash=0):
    """Mask of a painted line on a deck."""
    import numpy as np
    (a, b), (c, d) = start, end
    length = math.hypot(c - a, d - b)
    along = ((t - a) * (c - a) + (v - b) * (d - b)) / length
    across = np.abs((t - a) * (d - b) - (v - b) * (c - a)) / length
    mask = (along > 0) & (along < length) & (across < width / 2)
    return mask & (along % dash < dash * .55) if dash else mask


def paint(name):
    import numpy as np
    from PIL import Image
    spec = SHIPS[name]
    source, where, facing, ao = (np.load(CACHE / f"{name}_{k}.npy") for k in ("source", "place", "facing", "ao"))
    x, t, z = where[..., 0], where[..., 1], where[..., 2]
    up = facing[..., 2]
    grey = lambda c: np.array(c, float)
    if spec.get("textured"):
        colour = 255 * np.clip(source, 0, 1)
        if source.max() <= 1:  # Baked in linear light.
            colour = 255 * np.where(source <= .0031308, source * 12.92, 1.055 * np.clip(source, 1e-6, 1) ** (1 / 2.4) - .055)
        mean = colour.mean(-1, keepdims=True)
        red = (colour[..., 0] > 1.6 * colour[..., 1]) & (colour[..., 0] > 1.6 * colour[..., 2])
        if name == "tk17":
            # The rubber hull stays dark. Emblem and rust become hull colour, the bottom takes the fleet's red.
            below = z < spec["water"]
            shade = mean[..., 0] / max(1, np.median(mean))
            shade = 1 + (shade.clip(.4, 1.8) - 1) * .3  # The source's grime reads as camouflage from afar.
            dark = grey((56, 60, 65)) * np.clip(shade, .55, 1.35)[..., None]
            white = (mean[..., 0] > 135) & (np.ptp(colour, axis=-1) < 40)
            colour = np.where(below[..., None], grey(RED) * np.clip(.72 + .28 * shade, .6, 1.1)[..., None], dark)
            colour[white] = (176, 180, 182)
        else:
            below = red & (z < spec["water"] + .012)
            hull = ~below & (up < .5)
            colour = np.where(below[..., None], grey(RED) * np.clip(mean / max(1, np.median(mean[below])), .85, 1.15), colour)
            colour = np.where(hull[..., None], grey(HULL) * np.clip(mean / max(1, np.median(mean[hull])), .55, 1.15), colour)
            # Softer orange and yellow, like the markings of the installed carrier.
            deck = ~below & ~hull
            colour = np.where(deck[..., None], mean + (colour - mean) * .5, colour)
    else:
        kind, value = source[..., 0], source[..., 1]
        tone = np.interp(value, [0, .05, .15, .3, .7, 1], [.36, .42, .72, 1, 1.1, 1.17])
        colour = grey(HULL) * tone[..., None]
        flat = (up > spec.get("deck", .85)) & (value > .1)
        colour = np.where(flat[..., None], grey(DECK) * np.interp(value, [.1, .3, 1], [.8, 1, 1.3])[..., None], colour)
        brass = (kind > .25) & (kind < .75)
        colour[brass] = (112, 96, 62)
        colour[(kind > .75) & (z >= spec["water"])] = HULL
        colour[(z < spec["water"]) & ~brass] = RED
        # Black line between the red and the grey, like the installed frigate.
        colour[(z >= spec["water"]) & (z < spec["water"] + .0035) & (up < .7)] = BLACK
        if name == "cvgn90":
            colour = battlecarrier_deck(colour, t, x, z, up)
        elif name == "missouri":
            ring = np.hypot(t - .872, x)  # Helicopter pad on the stern.
            pad = (up > .85) & (z < .085)
            colour[pad & (np.abs(ring - .034) < .0012)] = (188, 190, 190)
            colour[pad & ((np.abs(np.abs(x) - .009) < .0016) & (np.abs(t - .872) < .014) | (np.abs(t - .872) < .0016) & (np.abs(x) < .009))] = (188, 190, 190)
        # Plates: faint seams along and across the sides and decks.
        flatness = np.abs(up)
        seam = ((t % .03) < .0006) | ((z % .012 < .0006) & (flatness < .7)) | ((np.abs(x) % .02 < .0005) & (flatness > .7))
        colour = np.where(seam[..., None], colour * .86, colour)
    # Slight wear, streaks down the sides and baked shade.
    wear = 1 + .10 * noise(t.shape, 64, 1) + .06 * noise(t.shape, 9, 2)
    lines = np.random.default_rng(3).random(1400)
    streak = lines[np.clip((t * 1399).astype(int), 0, 1399)]
    side = (np.abs(up) < .5) & (z > spec["water"])
    wear = np.where(side & (streak > .8), wear * .955, wear)
    shade = .52 + .48 * np.clip(ao[..., 0], 0, 1)
    colour = colour * (wear * shade)[..., None]
    Image.fromarray(colour.clip(0, 255).round().astype("uint8")).save(CACHE / f"{name}_paint.png")


def battlecarrier_deck(colour, t, x, z, up):
    """Landing pad, catapults and safety lines for the source's blank flight deck. Positions were read from its top view."""
    import numpy as np
    level = np.median(z[(up > .95) & (t > .5) & (t < .95)])
    deck = (up > .85) & (np.abs(z - level) < .004)
    colour[deck & (colour.mean(-1) > 60)] = DECK
    v = x * BATTLECARRIER_SIDE
    white, yellow = (190, 192, 192), (176, 146, 62)
    at = lambda px, py: ((px - 25) / 1250, (py - 495) / 1250)
    corners = [at(862, 553), at(1235, 438), at(1264, 535), at(891, 650)]
    for a, b in zip(corners, corners[1:] + corners[:1]):
        colour[deck & stroke(t, v, a, b, .0026)] = white
    middle = [tuple(np.mean([corners[i], corners[j]], axis=0)) for i, j in ((0, 3), (1, 2))]
    colour[deck & stroke(t, v, *middle, .0024, .022)] = white
    for share in (.25, .75):
        c = np.array(middle[0]) * (1 - share) + np.array(middle[1]) * share
        ring = np.hypot(t - c[0], v - c[1])
        colour[deck & (np.abs(ring - .021) < .0012)] = white
    for y in (410, 465):
        colour[deck & stroke(t, v, at(80, y - 13), at(388, y - 13), .0018, .018)] = yellow
    for a, b in ((at(390, 520), at(715, 492)), (at(430, 573), at(752, 546))):
        colour[deck & stroke(t, v, a, b, .0018, .018)] = yellow
    colour[deck & stroke(t, v, at(1000, 418), at(1262, 418), .002, .018)] = (150, 62, 48)
    colour[deck & stroke(t, v, at(470, 418), at(1000, 418), .002, .018)] = (150, 62, 48)
    return colour


# Turns Blender's X into the downward direction of the source's top view.
BATTLECARRIER_SIDE = 1


GAME = Path(os.environ.get("HOI4_ROOT", "C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV"))
TECH = "gfx/interface/technologies/"
# title, model, current icon, tiers, width of the ship in pixels, capital ship. All classes share one drawing, so their borders match.
ICONS = [("Frigate", "destroyer", ROOT / TECH / "destroyer_2.dds", (1, 2, 3, 4), 184, False),
         ("Destroyer", "light_cruiser", ROOT / TECH / "light_cruiser_2.dds", (1, 2, 3, 4), 198, False),
         ("Cruiser", "heavy_cruiser", ROOT / TECH / "heavy_cruiser_2.dds", (1, 2, 3, 4), 202, True),
         ("Battleship", "missouri", GAME / TECH / "basic_battleship.dds", (1, 2, 3, 4), 208, True),
         ("Super-Heavy Battleship", "new_hampshire", GAME / TECH / "heavy_battleship.dds", (1, 2), 216, True),
         ("Carrier", "carrier", ROOT / TECH / "carrier_2.dds", (1, 2, 3, 4), 206, True),
         ("Supercarrier", "shtorm", ROOT / TECH / "super_carrier_1.dds", (1, 2), 214, True),
         ("Ultra-Heavy Battlecarrier", "cvgn90", ROOT / TECH / "hyper_carrier_1.dds", (None,), 222, True),
         ("Submarine", "submarine", ROOT / TECH / "submarine_2.dds", (1, 2, 3, 4), 206, False),
         ("Ballistic Submarine", "tk17", ROOT / TECH / "ballistic_submarine_1.dds", (1, 2), 206, False)]
BORDER = 2.4  # Pixels.


def trimmed(image):
    return image.crop(image.getchannel("A").point(lambda a: 255 * (a > 24)).getbbox())


def capital_mark():
    """The blue marker that the base game puts on capital ships, cut out of its carrier icon."""
    import numpy as np
    from PIL import Image
    from scipy.ndimage import label
    icon = Image.open(GAME / TECH / "basic_carrier.dds").convert("RGBA")
    data = np.asarray(icon).copy()
    blue = (data[..., 3] > 100) & (data[..., 2].astype(int) > data[..., 0].astype(int) + 45)
    blue[:, :icon.width * 2 // 3] = False
    marks, _ = label(blue, np.ones((3, 3)))
    rows, columns = np.nonzero(marks == np.bincount(marks[marks > 0]).argmax())
    return icon.crop((columns.min() - 2, max(0, rows.min() - 2), columns.max() + 3, rows.max() + 3))


def ship_icon(name, tier, fill, capital):
    """A side view with one solid border, a soft shadow, the blue capital mark and the gold numerals of the installed icons."""
    import numpy as np
    from PIL import Image, ImageFilter
    from scipy.ndimage import distance_transform_edt, gaussian_filter
    k = 4
    size = (285, 56)  # One canvas for all, or the numerals do not line up in the technology window.
    side = Image.open(CACHE / f"{name}_side.png").convert("RGBA")
    if side.getbbox()[1] == 0:
        raise SystemExit(f"The side view of {name} is cut off at the top.")
    side = trimmed(side)
    scale = min(fill * k / side.width, (size[1] - 9) * k / side.height)
    small = side.convert("RGBa").resize((round(side.width * scale), round(side.height * scale)), Image.LANCZOS).convert("RGBA")
    big = Image.new("RGBA", (size[0] * k, size[1] * k))
    big.paste(small, ((size[0] - 39) * k // 2 + 3 * k - small.width // 2, size[1] * k - round(4.5 * k) - small.height))
    alpha = np.asarray(big.getchannel("A")) / 255
    # Thin masts would only be black lines, so the border grows from parts at least half a pixel wide.
    solid = np.asarray(big.getchannel("A").filter(ImageFilter.MinFilter(3))) > 60
    away = distance_transform_edt(~(solid | (alpha > .75)))
    border = np.clip(BORDER * k - away + .5, 0, 1)
    shadow = gaussian_filter(np.clip((BORDER + .8) * k - away, 0, 1), 1.1 * k) * .55
    shadow[k // 2:] = shadow[:-(k // 2)]
    back = np.maximum(border, shadow)
    rgb = np.asarray(big.convert("RGB").filter(ImageFilter.UnsharpMask(k, 80, 0))).astype(float)
    rgb = rgb * .88 + np.array([150, 160, 175]) * .12  # As pale as the first modern icons.
    if name == "submarine":  # Nearly black on the map. Its icon needs to stand out from the border.
        rgb = 12 + rgb.mean(-1, keepdims=True) * np.array([.97, 1, 1.05])
    total = alpha + back * (1 - alpha)
    colour = (rgb * alpha[..., None] + np.array([11, 14, 20]) * (back * (1 - alpha))[..., None]) / np.maximum(total, 1e-6)[..., None]
    image = Image.fromarray(np.dstack([colour, total * 255]).clip(0, 255).round().astype("uint8")).convert("RGBa").reduce(k).convert("RGBA")
    right = size[0] - 3
    if tier:
        numeral = Image.open(DATA / f"ship_silhouettes/numeral_{tier}.png").convert("RGBA")  # Not from an installed icon, which also holds the blue mark.
        right -= numeral.width
        image.alpha_composite(numeral, (right, 2))
    if capital:
        mark = capital_mark()
        image.alpha_composite(mark, (right - mark.width, 1))
    return image


def icon_sheet():
    from PIL import Image, ImageDraw, ImageFont
    font = lambda s: ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", s)
    ink, soft, step = (236, 240, 242), (196, 206, 212), 142
    page = Image.new("RGB", (1880, 100 + step * len(ICONS) + 400), (84, 93, 100))
    draw = ImageDraw.Draw(page)
    draw.text((24, 12), "All ship icons with one border and the blue capital ship mark", font=font(28), fill=ink)
    for x, label in ((24, "Now, doubled"), (650, "New, doubled"), (1260, "New, real size, every tier")):
        draw.text((x, 56), label, font=font(18), fill=soft)
    made = {}
    for i, (title, name, old, tiers, fill, capital) in enumerate(ICONS):
        y = 92 + step * i
        draw.line((24, y - 4, 1856, y - 4), fill=(104, 113, 120))
        draw.text((24, y), title, font=font(18), fill=ink)
        im = Image.open(old).convert("RGBA")
        im = im.resize((im.width * 2, im.height * 2), Image.LANCZOS)
        im.thumbnail((600, 112))
        page.paste(im, (24, y + 24), im)
        for j, tier in enumerate(tiers):
            icon = made[name, tier] = ship_icon(name, tier, fill, capital)
            icon.save(CACHE / f"icon_{name}_{tier or 0}.png")
            page.paste(icon, (1260 + 300 * (j % 2), y + 6 + 64 * (j // 2)), icon)
        large = made[name, tiers[min(1, len(tiers) - 1)]]
        large = large.resize((large.width * 2, large.height * 2), Image.LANCZOS)
        page.paste(large, (650, y + 24), large)
    y = 100 + step * len(ICONS)
    draw.text((24, y), "Borders up close", font=font(22), fill=ink)
    close = [("Carrier now", Image.open(ROOT / TECH / "carrier_2.dds").convert("RGBA"))]
    close += [(f"{title}, new", made[name, 2]) for title, name, *_ in ICONS if name in ("carrier", "shtorm", "missouri")]
    for j, (title, icon) in enumerate(close):
        part = icon.crop((20, 0, 108, icon.height)).resize((440, icon.height * 5), Image.NEAREST)
        page.paste(part, (24 + 462 * j, y + 66), part)
        draw.text((24 + 462 * j, y + 36), title, font=font(18), fill=soft)
    page.save(OUTPUT / "proposal_icons.png")


def sheet():
    from PIL import Image, ImageDraw, ImageFont
    OUTPUT.mkdir(parents=True, exist_ok=True)
    font = lambda s: ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", s)
    water, ink = (70, 92, 108), (236, 240, 242)
    faces = json.loads((CACHE / "faces.json").read_text())

    # 1. Every new ship from three sides.
    rows = [n for n in SHIPS if (CACHE / f"{n}_view.png").exists()]
    page = Image.new("RGB", (1800, 60 + 560 * len(rows)), (52, 60, 67))
    draw = ImageDraw.Draw(page)
    draw.text((24, 12), "New ships in fleet colours", font=font(28), fill=ink)
    for i, n in enumerate(rows):
        y = 60 + 560 * i
        draw.rectangle((12, y, 1788, y + 548), fill=water)
        draw.text((28, y + 8), SHIPS[n]["title"], font=font(26), fill=ink)
        draw.text((28, y + 44), f"{faces[n]:,} faces", font=font(16), fill=(190, 202, 210))
        for view, box, width in (("view", (20, y + 40), 880), ("side", (905, y + 40), 870), ("top", (905, y + 280), 870)):
            im = Image.open(CACHE / f"{n}_{view}.png").convert("RGBA")
            if view == "side":
                im = im.crop((0, im.getbbox()[1], im.width, im.getbbox()[3]))
            im = im.convert("RGBa").resize((width, round(im.height * width / im.width)), Image.LANCZOS).convert("RGBA")
            page.paste(im, box, im)
    page.save(OUTPUT / "proposal_ships.png")

    # 2. The whole fleet at its size on the map.
    fleet = Image.open(CACHE / "fleet.png").convert("RGBA")
    page = Image.new("RGB", (fleet.width + 300, fleet.height + 60), water)
    page.paste(fleet, (300, 60), fleet)
    draw = ImageDraw.Draw(page)
    draw.text((24, 12), "The whole fleet at its proposed size on the map", font=font(28), fill=ink)
    step = .876 * 1700 / 25
    for n, row in zip(LINE, ROWS):
        y = 60 + fleet.height / 2 + (row - ROWS[-1] / 2) * step
        title = SHIPS[n]["title"] if n in SHIPS else TITLES[n]
        draw.text((24, y - 24), title.replace(" Railgun", "\nRailgun"), font=font(20), fill=ink)
        if n in SHIPS:
            draw.text((24, y + (26 if "Railgun" in title else 2)), "new", font=font(16), fill=(236, 200, 110))
    page.save(OUTPUT / "proposal_fleet.png")

    icon_sheet()


def blender(task, name):
    command = [str(BLENDER), "--factory-startup", "-b", "--python-exit-code", "1", "-P", __file__, "--", task, name]
    result = subprocess.run(command, capture_output=True, text=True, errors="replace", timeout=560)
    lines = [l for l in result.stdout.splitlines() if l.startswith("SHIP")]
    print("\n".join(lines))
    if result.returncode:
        raise SystemExit(f"{task} {name} failed\n{result.stdout[-1500:]}\n{result.stderr[-2500:]}")
    return lines


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stages", nargs="*", default=["build", "paint", "render", "sheet"])
    parser.add_argument("--only", nargs="*")
    args = parser.parse_args()
    names = args.only or list(SHIPS)
    CACHE.mkdir(parents=True, exist_ok=True)
    record = CACHE / "faces.json"
    with ThreadPoolExecutor(3) as pool:
        if "build" in args.stages:
            faces = json.loads(record.read_text()) if record.exists() else {}
            for name, lines in zip(names, pool.map(lambda n: blender("build", n), names)):
                faces[name] = int(lines[-1].split()[-2])
            record.write_text(json.dumps(faces))
        if "paint" in args.stages:
            list(pool.map(paint, names))
        if "render" in args.stages:
            list(pool.map(lambda n: blender("render", n), names + ["fleet"] + ([] if args.only else list(LENGTHS))))
        if "sheet" in args.stages:
            sheet()


if __name__ == "__main__":
    if "--" in sys.argv:
        task, ship = sys.argv[sys.argv.index("--") + 1:][:2]
        {"build": build, "render": render, "export": export}[task](ship)
    else:
        main()
