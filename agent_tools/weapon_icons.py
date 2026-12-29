"""Draw rifle and anti-tank equipment icons from the weapon models we already have.

    python agent_tools/weapon_icons.py              render every weapon and build the sheet
    python agent_tools/weapon_icons.py NAME ...     render only these
    python agent_tools/weapon_icons.py howitzer     render the towed howitzer in every colour, after painting it

install_camo.py assets writes the icons into the mod.

Base models: the M16A2 (lok_m16), the RPG-7, the Roqualian gun, the coilgun and railgun from build_ground_units.py and the base game's
Kar98k. Sights, seekers and tubes are simple shapes added here. Results stay in agent_tools/cache/weapon_icons.
Space: metres are not used. Barrels point to -y, up is z, as in the installed meshes.
"""
import math
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "agent_tools/cache/weapon_icons"
OUTPUT = ROOT / "agent_tools/output/weapon_icons"
GAME = "C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV"
WEAPONS = ["rifle_0", "rifle_1", "rifle_2", "rifle_3", "rifle_coilgun", "rifle_roqualian", "at_1", "at_2", "at_3", "at_4"]
M16, RPG = "gfx/models/units/weapons/lok_m16.mesh", "gfx/models/units/weapons/lok_rpg7.mesh"
# base colour, metallic, roughness, glow
LOOK = {"steel": ((.10, .105, .115), .8, .38, 0), "black": ((.028, .03, .034), .3, .5, 0), "polymer": ((.17, .165, .12), 0, .6, 0), "tan": ((.36, .28, .17), 0, .6, 0),
        "olive": ((.13, .15, .075), .1, .55, 0), "copper": ((.55, .22, .08), .9, .3, 0), "blue": ((.04, .32, .85), 0, .3, 1.1), "red": ((.9, .05, .02), 0, .3, 1),
        "lens": ((.05, .12, .22), .5, .1, .25), "white": ((.6, .6, .58), .1, .5, 0), "yellow": ((.85, .55, .05), 0, .5, 0)}


def draw(names):
    import bpy
    import numpy as np
    from mathutils import Vector
    from bl_ext.user_default.io_pdx_mesh.pdx_blender import blender_import_export as io

    def material(name):
        found = bpy.data.materials.get(name)
        if found:
            return found
        colour, metal, rough, glow = LOOK[name]
        made = bpy.data.materials.new(name)
        made.use_nodes = True
        shader = made.node_tree.nodes["Principled BSDF"]
        shader.inputs["Base Color"].default_value = (*colour, 1)
        shader.inputs["Metallic"].default_value, shader.inputs["Roughness"].default_value = metal, rough
        shader.inputs["Emission Color"].default_value, shader.inputs["Emission Strength"].default_value = (*colour, 1), glow
        return made

    def finish(obj, look, bevel=.012):
        obj.data.materials.clear()
        obj.data.materials.append(material(look))
        if bevel:
            edge = obj.modifiers.new("edge", "BEVEL")
            edge.width, edge.segments, edge.limit_method = bevel, 2, "ANGLE"
        return obj

    def box(centre, size, look, tilt=0):
        bpy.ops.mesh.primitive_cube_add(size=1, location=centre, rotation=(math.radians(tilt), 0, 0))
        obj = bpy.context.object
        obj.scale = size
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        return finish(obj, look)

    def tube(y0, y1, z, radius, look, end=None, x=0, z1=None, sides=32):
        a, b = Vector((x, y0, z)), Vector((x, y1, z if z1 is None else z1))
        bpy.ops.mesh.primitive_cone_add(vertices=sides, radius1=radius, radius2=radius if end is None else end, depth=(b - a).length, location=(a + b) / 2, rotation=(b - a).to_track_quat("Z", "Y").to_euler())
        obj = finish(bpy.context.object, look, 0)
        for face in obj.data.polygons:
            face.use_smooth = len(face.vertices) == 4
        return obj

    def plate(outline, width, look, x=0):
        """A flat part from its side outline in (y, z)."""
        mesh = bpy.data.meshes.new("plate")
        n = len(outline)
        mesh.from_pydata([(x + s * width / 2, y, z) for s in (-1, 1) for y, z in outline], [], [tuple(range(n)), tuple(reversed(range(n, 2 * n)))] + [(k, n + k, n + (k + 1) % n, (k + 1) % n) for k in range(n)])
        obj = bpy.data.objects.new("plate", mesh)
        bpy.context.scene.collection.objects.link(obj)
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.normals_make_consistent(inside=False)
        bpy.ops.object.mode_set(mode="OBJECT")
        return finish(obj, look)

    def model(path, tint=None, drop=lambda q: False):
        """An installed weapon, without the parts that drop() picks. Each part is given as its points."""
        before = set(bpy.context.scene.objects)
        io.import_meshfile(str(path), join_materials=False)
        obj = max((o for o in bpy.context.scene.objects if o not in before and o.type == "MESH"), key=lambda o: len(o.data.polygons))
        for other in set(bpy.context.scene.objects) - before - {obj}:
            other.hide_render = True
        world = obj.matrix_world.copy()
        obj.parent = None
        obj.modifiers.clear()
        obj.data.transform(world)
        obj.matrix_world.identity()
        # The importer aligns the barrel only roughly, so level it by its long axis.
        import bmesh
        shape = bmesh.new()
        shape.from_mesh(obj.data)
        bmesh.ops.remove_doubles(shape, verts=shape.verts, dist=.0008)
        seen, doomed = set(), []
        for start in shape.verts:
            if start in seen:
                continue
            stack, group = [start], []
            seen.add(start)
            while stack:
                v = stack.pop()
                group.append(v)
                for e in v.link_edges:
                    w = e.other_vert(v)
                    if w not in seen:
                        seen.add(w)
                        stack.append(w)
            q = np.array([v.co for v in group])
            print("PIECE", Path(path).stem, len(group), q.min(0).round(2), q.max(0).round(2), "dropped" if drop(q) else "")
            if drop(q):
                doomed += group
        bmesh.ops.delete(shape, geom=doomed, context="VERTS")
        shape.to_mesh(obj.data)
        shape.free()
        for mat in obj.data.materials:
            shader = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            image = next((n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE" and n.image and re.search("diff|atlas", n.image.filepath.lower())), None)
            if not shader:
                continue
            for link in list(mat.node_tree.links):
                if link.to_node == shader:
                    mat.node_tree.links.remove(link)
            shader.inputs["Metallic"].default_value, shader.inputs["Roughness"].default_value = .25, .45
            if image:
                mix = mat.node_tree.nodes.new("ShaderNodeMixRGB")
                mix.blend_type, mix.inputs[0].default_value = "MULTIPLY", 1 if tint else 0
                mix.inputs[2].default_value = (*(tint or (1, 1, 1)), 1)
                mat.node_tree.links.new(image.outputs[0], mix.inputs[1])
                mat.node_tree.links.new(mix.outputs[0], shader.inputs["Base Color"])
        return obj

    # M16 measurements: stock end y 1.39, receiver -.7 to .1, handguard -2.38 to -.98, muzzle -3.48, bore z about .3.
    def scope(y, z, size=1.0, lens="lens", look="black"):
        tube(y + .42 * size, y - .42 * size, z, .1 * size, look)
        tube(y - .36 * size, y - .62 * size, z, .1 * size, look, .17 * size)
        tube(y - .62 * size, y - .7 * size, z, .17 * size, look)
        tube(y - .695 * size, y - .71 * size, z, .145 * size, lens)
        tube(y + .4 * size, y + .55 * size, z, .1 * size, look, .13 * size)
        for s in (-.2, .2):
            box((0, y + s * size, z - .17 * size), (.12, .13 * size, .24 * size), look)
        tube(y, y, z + .09 * size, .06, look, z1=z + .18 * size)

    def rifle(kind):
        if kind == "0":
            model(Path(GAME) / "gfx/models/units/GER_infantry_weapon_k98_rifle.mesh", (1.15, 1.0, .85))
        if kind == "roqualian":
            model(ROOT / "gfx/models/units/weapons/lok_roqualian_gun.mesh")
        if kind == "1":
            model(ROOT / M16)
        if kind == "2":
            model(ROOT / M16)
            # A computer sight with a side screen, a laser box and a foregrip.
            box((0, -.35, .62), (.16, .7, .14), "steel")
            plate([(.08, .66), (-.62, .66), (-.78, .74), (-.78, .98), (-.68, 1.04), (-.1, 1.04), (.08, .92)], .28, "black")
            box((0, -.8, .86), (.2, .06, .18), "lens")
            box((-.15, -.3, .86), (.03, .42, .2), "blue")
            tube(.06, .2, .84, .1, "black", .13)
            box((-.02, -1.75, .5), (.18, .55, .2), "black")
            box((0, -2.04, .52), (.1, .05, .09), "red")
            box((0, -1.9, -.05), (.13, .2, .5), "black", -8)
            tube(-3.2, -3.95, .275, .105, "black")
        if kind == "3":
            model(ROOT / M16, (1.5, 1.25, .8), lambda q: q[:, 2].min() < -.5)
            # Composite shell over the handguard and stock, long scope, launcher under the barrel.
            plate([(-.95, .52), (-2.45, .47), (-2.62, .38), (-2.62, .2), (-2.4, .08), (-.95, .06)], .42, "polymer")
            for k in range(4):
                box((-.215, -1.2 - k * .33, .3), (.03, .2, .1), "black")
            scope(-.3, .84, 1.1)
            tube(-1.1, -2.25, -.09, .115, "steel")
            tube(-2.2, -2.36, -.09, .13, "black")
            box((0, -1.08, -.12), (.2, .34, .26), "black")
            plate([(-.62, .05), (-.94, .05), (-1.06, -.6), (-1.0, -.72), (-.74, -.76), (-.68, -.5)], .18, "polymer")
            for k in range(3):
                box((-.1, -.86 + k * .01, -.2 - k * .15), (.02, .22, .04), "black", 8)
        if kind == "coilgun":
            model(ROOT / "agent_tools/cache/vehicle_camo/coilgun_source.mesh", (.95, .95, 1.0))  # From build_ground_units.py.

    def launcher(kind):
        # RPG-7 measurements: rocket nose y -3.51, tube -1.9 to 3.0, bore z about .32.
        if kind == "1":
            model(ROOT / RPG)
        if kind == "2":
            model(ROOT / RPG, (.75, .85, .7))
            # A seeker head and fins on the rocket, and a digital sight.
            tube(-3.15, -3.62, .44, .19, "white", .15, x=-.07)
            bpy.ops.mesh.primitive_uv_sphere_add(radius=.15, location=(-.07, -3.62, .44))
            finish(bpy.context.object, "lens", 0)
            tube(-3.08, -3.16, .44, .2, "yellow", x=-.07)
            for side in (-1, 1):
                plate([(-2.2, .43), (-2.65, .43), (-2.25, .43 + side * .4), (-2.1, .43 + side * .4)], .04, "olive", -.07)
            box((-.1, -.62, .86), (.26, .62, .34), "black")
            box((-.1, -.95, .87), (.2, .05, .24), "lens")
            box((-.24, -.55, .88), (.02, .34, .18), "blue")
        if kind == "3":
            # A closed missile tube with a command unit, in our own shapes.
            tube(-2.3, 2.1, .32, .33, "olive")
            for a, b in ((-2.3, -2.62), (2.1, 2.42)):
                tube(a, b, .32, .33, "black", .47)
                tube(b, b + (.18 if b > 0 else -.18), .32, .47, "black")
            for y in (-1.95, -1.8, 1.7):
                tube(y, y - .07, .32, .337, "yellow")
            for y in (-1.45, .75, 1.35):
                tube(y, y - .1, .32, .36, "steel")
            plate([(.35, .62), (-.95, .62), (-1.15, .45), (-1.15, -.42), (-.95, -.6), (.05, -.6), (.35, -.3)], .5, "black", -.35)
            tube(-1.13, -1.32, .2, .27, "black", x=-.35)
            tube(-1.31, -1.33, .2, .22, "lens", x=-.35)
            box((-.35, -1.17, -.28), (.32, .06, .2), "red")
            box((-.61, -.45, .16), (.03, .62, .42), "blue")
            for k in range(4):
                box((-.61, -.72 + k * .18, -.24), (.03, .1, .09), "steel")
            tube(.32, .62, .2, .13, "black", .17, x=-.35)
            box((-.2, -.2, -.82), (.16, .24, .56), "black", -12)
            plate([(1.0, .05), (1.75, .05), (1.75, -.25), (1.5, -.3), (1.3, -.14), (1.0, -.2)], .3, "polymer")
        if kind == "4":
            model(ROOT / "agent_tools/cache/vehicle_camo/railgun_source.mesh", (.42, .42, .46))  # From build_ground_units.py.

    for name in names:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        family, kind = name.split("_")
        (rifle if family == "rifle" else launcher)(kind)
        scene = bpy.context.scene
        shown = [o for o in scene.objects if o.type == "MESH" and not o.hide_render]
        bpy.context.view_layer.update()
        points = np.array([o.matrix_world @ v.co for o in shown for v in o.data.vertices])
        camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
        scene.collection.objects.link(camera)
        scene.camera, camera.data.type = camera, "ORTHO"
        # Seen from the side that puts the muzzle to the right, like the other icons.
        d = Vector((-1, 0, .1)).normalized()
        turn = d.to_track_quat("Z", "Y")
        flat = points @ np.array(turn.to_matrix())
        low, high = flat.min(0), flat.max(0)
        camera.rotation_euler = turn.to_euler()
        camera.location = Vector(np.array(turn.to_matrix()) @ ((low + high) / 2)) + d * 30
        camera.data.ortho_scale = max(high[0] - low[0], (high[1] - low[1]) * 1200 / 500) * 1.04
        for energy, angles in ((3.4, (.35, -.62, 0)), (1.1, (-.7, -1.15, 0)), (.5, (0, -2.2, 0))):
            sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
            sun.data.energy, sun.data.angle, sun.rotation_euler = energy, .4, angles
            scene.collection.objects.link(sun)
        scene.world = bpy.data.worlds.new("world")
        scene.world.use_nodes = True
        scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.62, .68, .78, 1)
        scene.world.node_tree.nodes["Background"].inputs[1].default_value = .45
        scene.render.engine, scene.view_settings.view_transform = "BLENDER_EEVEE_NEXT", "Standard"
        scene.render.film_transparent = True
        scene.render.resolution_x, scene.render.resolution_y = 1200, 500
        scene.render.filepath = str(CACHE / f"{name}.png")
        bpy.ops.render.render(write_still=True)


def numeral(tier):
    """The gold numerals of the mechanized icons. V is the right part of IV."""
    from PIL import Image
    image = Image.open(ROOT / f"gfx/interface/technologies/mechanized_equipment_{min(tier, 4)}.dds").convert("RGBA").crop((109, 34, 144, 56))
    if tier == 5:
        columns = [max(image.getpixel((x, y))[3] for y in range(4, 18)) for x in range(35)]
        inked = [x for x in range(35) if columns[x] > 40]
        split = min(range(inked[0] + 4, inked[0] + 14), key=lambda x: (columns[x], -x))
        image.paste((0, 0, 0, 0), (0, 0, split, 22))
        image.paste((0, 0, 0, 0), (0, 9, split + 5, 22))  # The foot of the I.
    return image


# How far an icon may reach to the left of its centre. The arrows of a production line cover everything beyond.
REACH = 66


def icon(name, size, tier=None, under=False, fill=1.0, dark=False):
    """Shrink a render into an icon with a thin dark outline and a soft shadow, drawn at four times its size like the aircraft icons.
    under lets the picture use the full width, for a picture with the numeral below it. fill shrinks the picture in its place,
    and dark gives plain grey metal more contrast."""
    import numpy as np
    from PIL import Image, ImageFilter
    from scipy.ndimage import binary_dilation, gaussian_filter

    k, left = 4, size[0] // 2 - REACH + 2
    render = Image.open(name if isinstance(name, Path) else CACHE / f"{name}.png").convert("RGBA")
    render = render.crop(render.getchannel("A").getbbox())
    width, height = (v * k for v in size)
    room = (width - (left + (27 if tier and not under else max(3, left - 5))) * k, height - 7 * k)
    scale = min(room[0] / render.width, room[1] / render.height) * fill
    small = render.convert("RGBa").resize((round(render.width * scale), round(render.height * scale)), Image.LANCZOS).convert("RGBA")
    rgb = np.asarray(small.convert("RGB").filter(ImageFilter.UnsharpMask(.8 * k, 70, 0))).astype(float) * 1.12 + 6
    if dark:
        rgb = 255 * .9 * (rgb.clip(0, 255) / 255) ** 1.5
    alpha, colour = np.zeros((height, width)), np.zeros((height, width, 3))
    x, y = left * k + (room[0] - small.width) // 2, 2 * k + (room[1] - small.height) // 2
    alpha[y:y + small.height, x:x + small.width] = np.asarray(small)[..., 3] / 255
    colour[y:y + small.height, x:x + small.width] = rgb.clip(0, 255)
    solid = alpha > .35
    near = np.ones((2 * k + 1,) * 2)
    line = np.maximum(binary_dilation(solid, near), binary_dilation(solid, iterations=2 * k) * .7)
    shadow = np.zeros_like(alpha)
    shadow[2 * k:, k:] = binary_dilation(solid, near)[:-2 * k, :-k]
    shadow = (gaussian_filter(shadow, 1.5 * k) * .5).clip(0, 1)
    line = line + shadow * (1 - line)
    total = alpha + line * (1 - alpha)
    mixed = (colour * alpha[..., None] + np.array([14, 15, 12]) * (line * (1 - alpha))[..., None]) / np.maximum(total, 1e-6)[..., None]
    image = Image.fromarray(np.dstack([mixed, total * 255]).round().clip(0, 255).astype("uint8")).convert("RGBa").reduce(k).convert("RGBA")
    if tier:
        image.alpha_composite(numeral(tier), (size[0] - 35, size[1] - 23))
    return image


RIFLES = {"lok_rifle_0": ("rifle_0", None), **{f"lok_rifle_{t}": (f"rifle_{t}", t) for t in (1, 2, 3)}, **{f"lok_coilgun_{t}": ("rifle_coilgun", t) for t in (1, 2)},
          **{f"lok_soundrifle_{t}": ("rifle_roqualian", t) for t in range(1, 6)}}
LAUNCHERS = {**{f"lok_anti_tank_{t}": (f"at_{t}", t) for t in (1, 2, 3)}, "lok_anti_tank_4": ("at_4", None)}


def export(folder):
    """Write the technology icons from the cached renders."""
    for names, size in ((RIFLES, (178, 59)), (LAUNCHERS, (146, 51))):
        for target, (name, tier) in names.items():
            icon(name, size, tier, dark=name in ("rifle_coilgun", "at_4")).save(folder / f"{target}.dds")


def towed(vehicle, scheme, tier):
    """Icon of the howitzer or the anti-air launcher. howitzer() makes the render with the raised barrel."""
    folder = ROOT / "agent_tools/cache/vehicle_camo"
    if vehicle == "artillery":
        return icon(folder / f"howitzer_{scheme}.png", (146, 62), tier, under=True)
    return icon(folder / f"anti_air_{scheme}_icon.png", (146, 62), tier, under=True, fill=.85)


def posed(vehicle, name, view, idle, pose):
    """Render a vehicle with one bone turned as name_SCHEME.png and leave its normal renders alone."""
    import vehicle_camo as V
    saved = {p: p.read_bytes() for p in V.CACHE.glob(f"{vehicle}_*_*.png")}
    V.blender("render", {vehicle: dict(mesh=str(V.CACHE / f"{vehicle}.mesh"), view=view, idle=str(V.UNITS / idle), pose=pose)}, schemes=list(V.SCHEMES))
    for scheme in V.SCHEMES:
        (V.CACHE / f"{name}_{scheme}.png").write_bytes((V.CACHE / f"{vehicle}_{scheme}_icon.png").read_bytes())
    for path, data in saved.items():
        path.write_bytes(data)


def howitzer():
    """The towed gun with its barrel raised, which fills an icon better than the level pose."""
    posed("artillery", "howitzer", (-1, -.8, .2), "artillery/lok_artillery_idle.anim", ("Gun", (0, 3.2, 1.43), -24, (.27, 1.11)))


def launcher():
    """The HIMARS with its launcher raised, for the division icon."""
    posed("himars", "himars_raised", (-1, 0, .05), "rocket_artillery/lok_rocket_artillery_idle.anim", ("Pod", (0, 4.6, 1.9), -35, (0, 99)))


if __name__ == "__main__":
    if "bpy" in sys.modules:
        draw(sys.argv[sys.argv.index("--") + 1:])
    elif sys.argv[1:] == ["howitzer"]:
        howitzer()
    elif sys.argv[1:] == ["launcher"]:
        launcher()
    else:
        for folder in (CACHE, OUTPUT):
            folder.mkdir(parents=True, exist_ok=True)
        run = subprocess.run(["C:/Program Files/Blender Foundation/Blender 4.3/blender.exe", "-b", "--python-exit-code", "1", "-P", __file__, "--", *(sys.argv[1:] or WEAPONS)],
                             capture_output=True, text=True, errors="replace")
        print("\n".join(line for line in run.stdout.splitlines() if line.startswith("PIECE")))
        if run.returncode:
            sys.exit((run.stdout + run.stderr)[-2500:])
