"""Camouflage, icons, skeletons and firing clips for the rail models of build_rail_units.py.

    python agent_tools/rail_camo.py [STAGE ...] [--only NAME ...] [--schemes NAME ...]

Stages, all but install by default:
    mesh    game meshes with bones and clips, from the .blend files of build_rail_units.py
    paint   every scheme of vehicle_camo.py, or only the civilian livery for the two regular locomotives (user decision)
    render  views and icon pictures (Blender)
    film    the firing clips, read back from the finished files (Blender)
    sheet   icons and review sheets in agent_tools/output/rail_units
    install models, entities, train database and icons into the mod (run sheet first)

install takes each nation's colour from NATIONS in install_camo.py: run it again after editing that table. The vehicles are not in vehicle_camo.VEHICLES, because install_camo.py installs everything listed there.
"""
import argparse
import json
import re
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_rail_units as R

OUT = R.OUT
FPS = 15
# The pose raises the barrel or missile in the icon: degrees. finer_patches suits the long, thin bodies.
UNITS = {
    "diesel": dict(livery=True, finer=1.3),
    "electric": dict(livery=True, finer=1.3),
    "armored": dict(finer=1.7),
    "armored_wagon": dict(finer=1),
    "gun": dict(finer=1.8, pose=9),
    "missile": dict(finer=1.3, pose=14),
}
ICONS = ("diesel", "electric", "armored_train", "gun", "missile")
ICON_UNIT = {"armored_train": "armored"}  # Whose paints the picture comes in.


# --- Blender ---------------------------------------------------------------------------

def geometry(names):
    import bpy
    import numpy as np
    for name in names:
        bpy.ops.wm.open_mainfile(filepath=str(OUT / f"{name}.blend"))
        unit = bpy.data.objects["unit"]
        mesh = unit.data
        mesh.calc_loop_triangles()
        loops = np.array([t.loops[:] for t in mesh.loop_triangles])
        uv = np.empty(len(mesh.loops) * 2, np.float32)
        mesh.uv_layers.active.data.foreach_get("uv", uv)
        group = unit.vertex_groups["raise"].index if "raise" in unit.vertex_groups else -1
        np.savez(OUT / f"{name}_geometry.npz", p=np.array([v.co[:] for v in mesh.vertices], np.float32), loops=loops,
                 vertex=np.array([l.vertex_index for l in mesh.loops]), normal=np.array([c.vector[:] for c in mesh.corner_normals], np.float32),
                 uv=uv.reshape(-1, 2), tag=np.array([d.value for d in mesh.attributes["tag"].data], np.float32),
                 raised=np.array([any(g.group == group and g.weight > .5 for g in v.groups) for v in mesh.vertices]))


def film(names):
    import tempfile
    import types
    import bpy
    import numpy as np
    from mathutils import Vector
    stub = types.ModuleType("appdirs")
    folder = tempfile.mkdtemp(prefix="lok_pdx_")
    stub.user_data_dir = lambda *_, **__: folder + "/settings"
    sys.modules["bl_ext.user_default.io_pdx_mesh.external.appdirs"] = stub
    from bl_ext.user_default.io_pdx_mesh.pdx_blender import blender_import_export as io
    for name in names:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        io.import_meshfile(str(OUT / f"lok_rail_{name}.mesh"), join_materials=False)
        io.import_animfile(str(OUT / f"lok_rail_{name}_attack.anim"))
        scene = bpy.context.scene
        models = [o for o in scene.objects if o.type == "MESH"]
        material = bpy.data.materials.new("paint")
        material.use_nodes = True
        material.use_backface_culling = True
        tree = material.node_tree
        node = tree.nodes.new("ShaderNodeTexImage")
        node.image = bpy.data.images.load(str(OUT / f"lok_rail_{name}_woodland.png"))
        shader = tree.nodes["Principled BSDF"]
        shader.inputs["Roughness"].default_value = .7
        tree.links.new(node.outputs[0], shader.inputs["Base Color"])
        for o in scene.objects:
            o.hide_render = o not in models
        for o in models:
            o.data.materials.clear()
            o.data.materials.append(material)
        camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
        sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        scene.collection.objects.link(camera), scene.collection.objects.link(sun)
        scene.camera = camera
        sun.data.energy, sun.rotation_euler = 3, (.7, -.3, -.5)
        scene.world = bpy.data.worlds.new("world")
        scene.world.use_nodes = True
        scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.42, .47, .4, 1)
        scene.render.engine, scene.view_settings.view_transform = "BLENDER_EEVEE_NEXT", "Standard"
        scene.render.resolution_x, scene.render.resolution_y = 400, 330
        view = Vector((-.8, -.55, .45)).normalized()
        camera.data.type, camera.data.ortho_scale, camera.data.clip_end = "ORTHO", 34 if name == "gun" else 52, 900
        camera.rotation_euler = view.to_track_quat("Z", "Y").to_euler()
        centre = np.mean([o.matrix_world @ Vector(c) for o in models for c in o.bound_box], axis=0)
        camera.location = Vector(centre) + Vector((0, 0, 5) if name == "gun" else (0, -12, 13)) + view * 200
        for k, second in enumerate(CLIPS[name]["shots"]):
            scene.frame_set(round(second * FPS) + 1)
            scene.render.filepath = str(OUT / f"{name}_film_{k}.png")
            bpy.ops.render.render(write_still=True)


# --- meshes and clips --------------------------------------------------------------------

# Seconds. "lift" is when the barrel or erector is up as (time, share of the full angle).
CLIPS = {
    "gun": dict(length=5.4, lift=((0, 0), (.2, 0), (1.9, 1), (3.3, 1), (5.2, 0), (5.4, 0)), fire=2.2, shots=(0, 1, 2.1, 2.3, 4.2)),
    # Bursts in the air, and a new missile is there once the erector is down. "flown" is the way until then.
    "missile": dict(length=8.8, lift=((0, 0), (.3, 0), (2.7, 1), (5.4, 1), (7.6, 0), (8.8, 0)), fire=3.4, burst=4.9, flown=30, shots=(0, 2, 3.3, 4.2, 4.8, 5.1, 8.7)),
}


def register():
    """Add the rail units to vehicle_camo for this run only."""
    import vehicle_camo as V
    for name, unit in UNITS.items():
        V.VEHICLES[f"rail_{name}"] = dict(label=R.MODELS[name]["label"], mesh=V.CACHE / f"rail_{name}_source", texture=V.CACHE / f"rail_{name}_atlas",
                                          unwrap=False, paint="mask", detail=1, seams=.022, finer_patches=unit["finer"], tiers=[None], size=(54, 146),
                                          frame=(1, 146, 1, 50), smooth=3, fit_thin=True)
    return V


def kept(name, p, loops, vertex, tag, tags):
    """Triangles without loose wires and the thin needles that the reduction left."""
    import numpy as np
    q, kind = p[vertex[loops]], tag[vertex[loops[:, 0]]]
    good = np.ones(len(loops), bool)
    if name == "electric":  # The roof wire would be a thick bar in the icon.
        good &= q[..., 2].min(1) < 4.95
    if name == "missile":
        import vehicle_camo as V
        good &= ~((kind == tags.index("erector")) & (q[..., 1].min(1) < -2.5))
        part = V.parts(p, vertex[loops])
        area = np.bincount(part, np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1) / 2)
        good &= ~((kind == tags.index("car")) & (area[part] < .35) & (np.abs(q[..., 0]).max(1) > 1.45))
    return good


def build(name):
    """The source mesh and atlas that vehicle_camo.py reads, with bones, effect markers and clips."""
    import numpy as np
    from PIL import Image
    import install_aircraft as A
    V = register()
    g = np.load(OUT / f"{name}_geometry.npz")
    tags = list(np.load(OUT / f"{name}_bake.npz")["tags"])
    swap = lambda v: np.asarray(v, np.float32)[..., [0, 2, 1]]  # Blender's Z is up, the game's Y.
    kind = (g["tag"] * 16).round().astype(int) - 1
    corner = g["loops"][kept(name, g["p"], g["loops"], g["vertex"], kind, tags)][:, ::-1].ravel()  # The swap mirrors the model, so the triangles turn around.
    vertex = g["vertex"][corner]
    uv = g["uv"][corner] * [1, -1] + [0, 1]
    keys = np.c_[vertex, (g["normal"][corner] * 500).round(), (uv * 1e5).round()].astype(np.int64)
    _, first, tri = np.unique(keys, axis=0, return_index=True, return_inverse=True)
    tri = tri.reshape(-1, 3)
    pick = vertex[first]
    back = float(g["p"][:, 1].max()) if name not in CLIPS else 0  # Wagons hang on the point at their back.
    p = swap(g["p"][pick] - [0, back, 0])
    n, uv = swap(g["normal"][corner][first]), uv[first].astype(np.float32)
    e1, e2 = p[tri[:, 1]] - p[tri[:, 0]], p[tri[:, 2]] - p[tri[:, 0]]
    d1, d2 = uv[tri[:, 1]] - uv[tri[:, 0]], uv[tri[:, 2]] - uv[tri[:, 0]]
    det = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]
    sign = np.where(det < 0, -1, 1)
    t, across = np.zeros_like(p), np.zeros_like(p)
    for k in range(3):
        np.add.at(t, tri[:, k], (e1 * d2[:, 1:] - e2 * d1[:, 1:]) * sign[:, None])
        np.add.at(across, tri[:, k], (e2 * d1[:, :1] - e1 * d2[:, :1]) * sign[:, None])
    t -= n * (t * n).sum(1, keepdims=True)
    poor = np.linalg.norm(t, axis=1) < 1e-9
    t[poor] = np.cross(n[poor], [.3, .5, .8])
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    a = dict(p=p, n=n, ta=np.c_[t, np.where((np.cross(n, t) * across).sum(1) < 0, -1, 1)].astype(np.float32), u0=uv, tri=tri.astype("<i4"))

    low, high = p.min(0), p.max(0)
    bones = [("root", None, (0, 0, 0)), ("body", "root", (0, 0, 0))]
    bone = np.ones(len(p), int)
    locators = [(f"{side}_track_{k}", "body", (x, .2, z)) for side, x in (("left", -.75), ("right", .75)) for k, z in ((1, low[2] + 2.5), (2, high[2] - 2.5))]
    if name in CLIPS:
        pivot = swap(R.MODELS[name]["pivot"])
        bones.append(("raise", "body", pivot))
        bone[g["raised"][pick]] = 2
        moving = p[bone == 2]
        if name == "missile":
            bones.append(("rocket", "raise", pivot))
            bone[kind[pick] == tags.index("rocket")] = 3
            moving = p[bone == 3]
            tail = moving[moving[:, 2] > moving[:, 2].max() - .3].mean(0)
            locators += [("gun_barrel", "rocket", tail - pivot), ("launch_pad", "body", (0, 1.2, pivot[2])), ("air_burst", "body", burst(moving.mean(0), pivot))]
        else:
            muzzle = moving[moving[:, 2] < moving[:, 2].min() + .2].mean(0)
            locators.append(("gun_barrel", "raise", muzzle - pivot))
    a["ix"], a["w"] = np.c_[bone, np.full((len(p), 3), -1)], np.tile([1., 0, 0, 0], (len(p), 1))
    (V.CACHE / f"rail_{name}_source.mesh").write_bytes(A.mesh_file(f"lok_rail_{name}", a, bones, locators, f"lok_rail_{name}_woodland.dds"))
    side = (V.SIZE, V.SIZE)
    Image.open(OUT / f"{name}_neutral.png").resize(side, Image.BICUBIC).save(V.CACHE / f"rail_{name}_atlas.dds")
    Image.open(OUT / f"{name}_mask.png").resize(side, Image.BILINEAR).save(V.CACHE / f"rail_{name}_atlas.mask.png", compress_level=1)
    if name in CLIPS:
        clips(name, bones, A)
    way = np.sign((np.cross(e1, e2) * n[tri[:, 0]]).sum(1).mean())
    return f"{name}: {len(tri)} triangles, {len(p)} vertices, winding {way:+.0f}, size {np.round(high - low, 1)}"


def burst(middle, pivot):
    """Where the middle of the missile is when it bursts."""
    import numpy as np
    turn = np.radians(R.MODELS["missile"]["angle"])
    x, y, z = np.asarray(middle, float) - pivot - [0, 0, CLIPS["missile"]["flown"]]
    return pivot + np.array([x, y * np.cos(turn) - z * np.sin(turn), y * np.sin(turn) + z * np.cos(turn)])


def clips(name, bones, A):
    """Bone places are relative to the parent in a clip, unlike in the mesh."""
    import numpy as np
    spec = CLIPS[name]
    pivot, still = np.array(bones[2][2], float), A.about(0, np.zeros(1))
    for clip, length in (("idle", 1), ("move", 1), ("attack", spec["length"])):
        at = np.arange(round(length * FPS) + 1) / FPS
        share = np.zeros(len(at))
        if clip == "attack":
            times, values = zip(*spec["lift"])
            share = np.interp(at, times, values)
            share = share * share * (3 - 2 * share)
        angle = np.radians(R.MODELS[name]["angle"]) * share
        place = np.tile(pivot, (len(at), 1))
        after = at - spec["fire"]
        if clip == "attack" and name == "gun":  # The barrel kicks back along its own line and runs out again.
            kick = np.where(after < 0, 0, 1.1 * np.exp(-after.clip(0) * 3.2)) * (after < 1.6)
            place += np.c_[np.zeros(len(at)), -np.sin(angle) * kick, np.cos(angle) * kick]
        tracks = [("root", np.zeros((1, 3)), still), ("body", np.zeros((1, 3)), still), ("raise", place, A.about(0, angle))]
        sizes = {}
        if name == "missile":
            rocket = np.zeros((len(at), 3))
            if clip == "attack":
                flight = spec["burst"] - spec["fire"]
                last = round(spec["burst"] * FPS)
                rocket[:last + 1, 2] = -spec["flown"] * (after[:last + 1].clip(0) / flight) ** 2.2  # Along its own nose.
                rocket[last + 1, 2] = rocket[last, 2]  # It shrinks to nothing where it is, and only then goes home.
                size = np.ones(len(at))
                size[last + 1:-round(.5 * FPS)] = .0005
                sizes["rocket"] = size
            tracks.append(("rocket", rocket, still))
        (OUT / f"lok_rail_{name}_{clip}.anim").write_bytes(A.anim_file(FPS, tracks, sizes))


# --- paint, icons and sheets ----------------------------------------------------------------

def coat(name, schemes):
    import numpy as np
    from PIL import Image
    V = register()
    schemes = schemes_of(name, schemes)
    if "livery" not in schemes:
        V.paint(f"rail_{name}", schemes)
    else:
        store = np.load(V.CACHE / f"rail_{name}_bake.npz")
        image = np.asarray(Image.open(OUT / f"{name}_livery.png").resize((V.SIZE, V.SIZE), Image.BICUBIC)).astype(np.float32)
        V.save_texture(image * store["shade"][..., None], V.CACHE / f"rail_{name}_livery.png", "woodland")
    if name in CLIPS:
        Image.open(V.CACHE / f"rail_{name}_woodland.png").save(OUT / f"lok_rail_{name}_woodland.png", compress_level=1)
        (OUT / f"lok_rail_{name}.mesh").write_bytes((V.CACHE / f"rail_{name}.mesh").read_bytes())


def schemes_of(name, schemes):
    """The regular trains are civilian and never wear camouflage."""
    return [s for s in schemes if (s == "livery") == bool(UNITS[name].get("livery"))]


def icon(name, scheme):
    """The 146 by 54 picture of the technology tree, standing on a rail like the base game's."""
    import numpy as np
    from PIL import Image
    V = register()
    vehicle = f"rail_{name}"
    if name == "armored_train":  # The gun wagon pushed by its locomotive.
        vehicle = "rail_armored_train"
        V.VEHICLES[vehicle] = dict(V.VEHICLES["rail_armored_wagon"])
        cut = lambda n: (lambda im: im.crop(im.getchannel("A").point(lambda v: 255 * (v > 90)).getbbox()))(Image.open(V.CACHE / f"rail_{n}_{scheme}_icon.png").convert("RGBA"))
        wagon, engine = cut("armored_wagon"), cut("armored")
        unit = 60  # Pixels for each metre.
        wagon, engine = (im.resize((round(long * unit), round(im.height * long * unit / im.width)), Image.LANCZOS) for im, long in ((wagon, 11.81), (engine, 25.8)))
        half, drop = engine.width // 2, round(5.2 * unit)  # Without the plain middle of its body, or the train would be tiny.
        ends = engine.crop((0, 0, half - drop, engine.height)), engine.crop((half + drop, 0, engine.width, engine.height))
        both = Image.new("RGBA", (ends[0].width + ends[1].width + wagon.width - unit, max(engine.height, wagon.height)))
        x = 0
        for k, piece in enumerate((*ends, wagon)):
            both.alpha_composite(piece, (x, both.height - piece.height))
            x += piece.width - unit * (k == 1)  # Coupled closely.
        both.save(V.CACHE / f"{vehicle}_{scheme}_icon.png")
    image = V.icon(vehicle, scheme)[None]
    alpha = np.asarray(image)[..., 3]
    cols = np.nonzero((alpha > 200).any(0))[0]
    line = Image.new("RGBA", (cols[-1] - cols[0] + 5, 1), (8, 8, 8, 235))
    under = Image.new("RGBA", image.size)
    under.paste(line, (max(0, cols[0] - 2), 50))
    under.alpha_composite(image)
    return under


COUNTERS = {"railway_gun": ("gun", "unit_railway_gun_icon", "onmap_unit_railway_gun_icon", (5, 9, 69, 38), (7, 0, 29, 12)),
            "super_heavy_railway_gun": ("missile", "unit_super_heavy_railway_gun_unit_icon", "onmap_unit_super_heavy_railway_gun_unit_icon", (14, 7, 69, 38), (7, 0, 29, 12))}


def extras():
    """Battalion pictures in the style of division_icons.py and the project's blueprint drawing, with a sheet beside the current ones."""
    import numpy as np
    from PIL import Image, ImageDraw
    import division_icons as D
    import project_icons as P
    V = register()
    page = Image.new("RGB", (1300, 560), (52, 55, 50))
    draw = ImageDraw.Draw(page)
    draw.text((12, 8), "Now", fill="white", font_size=18), draw.text((680, 8), "Proposal", fill="white", font_size=18)
    for r, (unit, (shape, large, small, box, low)) in enumerate(COUNTERS.items()):
        D.SHAPES[f"rail_{shape}"] = dict(render=V.CACHE / f"rail_{shape}_grey_icon.png", bold=.35)
        D.UNITS[unit] = dict(label=unit, shape=f"rail_{shape}", large=box, small=low, files=(large, small, None), symbol=None, plus=True)
        for i, made in enumerate(D.icons(unit)[:2]):
            file, image = made
            image.save(OUT / "icons" / Path(file).with_suffix(".png").name)
            k = 3 if i == 0 else 5
            for x, im in ((12, D.load(file)), (680, image)):
                big = im.resize((im.width * k, im.height * k), Image.LANCZOS)
                page.paste(big, (x, 40 + r * 130 if i == 0 else 300 + r * 65), big)
                page.paste(im, (x + 470, 60 + r * 130 if i == 0 else 320 + r * 65), im)

    g, tags = np.load(OUT / "missile_geometry.npz"), list(np.load(OUT / "missile_bake.npz")["tags"])
    kind = (g["tag"] * 16).round().astype(int) - 1
    p, turn = g["p"].astype(float), np.radians(58)
    pivot = np.array(R.MODELS["missile"]["pivot"], float)
    c, s, q = np.cos(turn), np.sin(turn), p - pivot
    raised = pivot + np.c_[q[:, 0], c * q[:, 1] + s * q[:, 2], c * q[:, 2] - s * q[:, 1]]
    p = np.where(g["raised"][:, None], raised, p)
    loops = g["loops"][kept("missile", g["p"], g["loops"], g["vertex"], kind, tags)]
    tri = p[g["vertex"][loops]][..., [0, 2, 1]] * [1, 1, -1]
    sheet = P.Sheet()
    sheet.add(tri, (-62, 12), (6, 5, 152, 88), crease=42).measure(10, 148, 93, (52, 104))
    drawn = sheet.image()
    drawn.save(OUT / "icons" / "sp_land_super_heavy_railway_gun.png")
    paper = Image.open(P.GAME / "gfx/interface/special_project/blueprint_bg_straight.dds").convert("RGBA").resize((161, 98))
    old = next(f for f in (P.ROOT / P.ICONS / "sp_land_super_heavy_railway_gun.dds", P.GAME / P.ICONS / "sp_land_super_heavy_railway_gun.dds") if f.exists())
    for x, im in ((120, Image.open(old).convert("RGBA")), (800, drawn)):
        tile = paper.copy()
        tile.alpha_composite(im.resize((161, 98)))
        page.paste(tile.convert("RGB"), (x, 450))
    page.save(OUT / "counter_and_project_icons.png")


def sheets(names, schemes):
    from PIL import Image, ImageDraw, ImageFont
    V = register()
    font = ImageFont.truetype("arialbd.ttf", 17)
    cell, row, ground = 420, 300, (102, 104, 78)
    page = Image.new("RGB", (cell * len(schemes), 30 + row * len(names)), ground)
    draw = ImageDraw.Draw(page)
    for c, scheme in enumerate(schemes):
        draw.text((c * cell + 10, 6), scheme.upper(), fill="white", font=font)
        for r, name in enumerate(names):
            if scheme in schemes_of(name, schemes):
                page.paste(Image.open(V.CACHE / f"rail_{name}_{scheme}_view.png").convert("RGB").resize((cell - 6, 276)), (c * cell, 30 + r * row))
    for r, name in enumerate(names):
        draw.text((10, 36 + r * row), R.MODELS[name]["label"], fill="white", font=font)
    page.save(OUT / "camo_models.png")

    page = Image.new("RGB", (30 + len(ICONS) * 320, 40 + len(schemes) * 128), (44, 47, 42))
    draw = ImageDraw.Draw(page)
    (OUT / "icons").mkdir(exist_ok=True)
    for c, name in enumerate(ICONS):
        draw.text((30 + c * 320, 8), {"armored_train": "Armored Train"}.get(name) or R.MODELS[name]["label"], fill="white", font=font)
        for r, scheme in enumerate(schemes):
            if c == 0:
                draw.text((8, 34 + r * 128), scheme, fill=(190, 190, 180), font=font)
            if scheme not in schemes_of(ICON_UNIT.get(name, name), schemes):
                continue
            small = icon(name, scheme)
            small.save(OUT / "icons" / f"{name}_{scheme}.png")
            big = small.resize((292, 108), Image.LANCZOS)
            page.paste(big, (20 + c * 320, 48 + r * 128), big)
    page.save(OUT / "camo_icons.png")
    actual = Image.new("RGB", (len(ICONS) * 160 + 10, len(schemes) * 62 + 8), (44, 47, 42))
    for c, name in enumerate(ICONS):
        for r, scheme in enumerate(schemes):
            path = OUT / "icons" / f"{name}_{scheme}.png"
            if path.exists():
                small = Image.open(path)
                actual.paste(small, (10 + c * 160, 6 + r * 62), small)
    actual.save(OUT / "camo_icons_actual_size.png")
    if all((OUT / f"{n}_film_{len(c['shots']) - 1}.png").exists() for n, c in CLIPS.items()):
        page = Image.new("RGB", (400 * max(len(c["shots"]) for c in CLIPS.values()), 660))
        draw = ImageDraw.Draw(page)
        for r, (name, spec) in enumerate(CLIPS.items()):
            for k, second in enumerate(spec["shots"]):
                page.paste(Image.open(OUT / f"{name}_film_{k}.png").convert("RGB"), (k * 400, r * 330))
                draw.text((k * 400 + 10, r * 330 + 8), f"{second} s", fill="white", font=font)
        page.save(OUT / "firing_clips.png")


# --- install -------------------------------------------------------------------------------

TOOL = "rail_camo.py"
# Folder, map entity, and the source credits. scale makes each as wide as the base game's. wagon is the size in gfx/train_gfx_database.
INSTALLED = {
    "diesel": dict(unit="diesel_train", entity="lok_diesel_train_entity", wagon=.44, sound=("GEN_train_equipment_1", "train_horn_medium")),
    "electric": dict(unit="electric_train", entity="lok_electric_train_entity", wagon=.38, sound=("GEN_train_equipment_2", "train_horn_medium")),
    "armored": dict(unit="armored_train", entity="lok_armored_train_entity", wagon=.3, sound=("GEN_train_equipment_3", "train_horn_veryLarge")),
    "armored_wagon": dict(unit="armored_train_wagon", entity="lok_armored_train_wagon_entity", wagon=.33, sound=()),
    # These two carry the base game's entity names, which the map and the technology window ask for.
    "gun": dict(unit="railway_gun", entity="railway_gun_entity", scale=.22, sound=("GEN_train_equipment_3",),
                fire=(("gun_barrel", "railway_gun_attack_barrel_particle"), ("gun_barrel", "railway_gun_attack_barrel_smoke_particle")), shot=("GEN_railway_gun",)),
    "missile": dict(unit="rail_missile", entity="super_heavy_railway_gun_entity", scale=.35, sound=("GEN_train_equipment_3",),
                    fire=(("gun_barrel", "super_heavy_railway_gun_attack_barrel_particle"), ("gun_barrel", "super_heavy_railway_gun_attack_barrel_smoke_particle"),
                          ("launch_pad", "super_heavy_railway_gun_attack_barrel_smoke_particle")), shot=("missile_fire", "missile_whoosh"),
                    burst=("air_burst", "lok_rail_missile_burst_particle", "explosion_big")),
}
SOURCES = {
    "diesel": [("aocrisan", "060 DA Diesel Locomotive", "060-da-diesel-locomotive-7ec2fb3bf0664da5979a55a86f5cdbc5")],
    "electric": [("fabirbige", "Electric Freight Locomotive", "electric-freight-locomotive-c6defdc4fa134923aab8591a42bb918a")],
    "armored": [("Jesper Landin", "GG-1 Prototype Locomotive", "gg-1-prototype-locomotive-9f7e0a0b3801427a90d5084883b3d9c3")],
    "armored_wagon": [("Nadir Alishly", "Soviet armoured train wagon with guns", "soviet-armoured-train-wagon-with-guns-bae999bc8fe24382a0002deeb34bc282")],
    "gun": [("trolosqlfod", "Railway Gun Howitzer", "railway-gun-howitzer-73c19fe0cc4943948da076762682b4da")],
    "missile": [("JacobGroneman", "Desert SCUD Missile Launcher", "desert-scud-missile-launcher-fe6d547e73694367ab47f663413dd5d1"),
                ("zairiq zairiq", "Train_flatcar", "train_flatcar-d75522d400384424936d632523130bbc")],
}
TECHNOLOGIES = "gfx/interface/technologies/"
# Picture, its generic file, and the sprites that show it. Equipment without a sprite of its own falls back to the archetype's.
PICTURES = {
    "diesel": ("train_equipment_1", ()),
    "electric": ("train_equipment_2", ()),
    "armored_train": ("train_equipment_3", ("armored_train", "train_equipment_3")),
    "gun": ("generic_railway_gun", ("railway_gun", "railway_gun_equipment", "railway_gun_equipment_1")),
    "missile": ("generic_super_heavy_railway_gun", ("super_heavy_railway_gun_equipment", "super_heavy_railway_gun_equipment_1")),
}
# The game's only sprites for a real nation whose tag the mod uses. Ours take the place of the files they name.
FRENCH = {"FRA_train_equipment_1": "diesel", "FRA_train_equipment_2": "electric", "FRA_railway_gun": "gun", "FRA_super_heavy_railway_gun": "missile"}
TRAINS = "gfx/train_gfx_database/"


def textures(name):
    """One mesh, one texture for each paint, and the clips."""
    import unit_layout as L
    V = register()
    spec = INSTALLED[name]
    unit, folder = spec["unit"], L.UNITS / spec["unit"]
    folder.mkdir(exist_ok=True)
    schemes = schemes_of(name, ["livery", *V.SCHEMES])
    data = (V.CACHE / f"rail_{name}.mesh").read_bytes()
    old = next(file for _, _, slot, file, *_ in L.textures_at(data) if slot == "diff")
    (folder / f"lok_{unit}.mesh").write_bytes(L.retexture(data, {old: f"lok_{unit}_{schemes[0]}.dds"}))
    for scheme in schemes:
        subprocess.run(["magick", str(V.CACHE / f"rail_{name}_{scheme}.png"), "-alpha", "off", "-define", "dds:compression=dxt1", "-define",
                        f"dds:mipmaps={11 if scheme == 'livery' or scheme in V.FULL_SIZE else 10}", str(folder / f"lok_{unit}_{scheme}.dds")], check=True)
    if name in CLIPS:
        for clip in ("idle", "move", "attack"):
            (folder / f"lok_{unit}_{clip}.anim").write_bytes((OUT / f"lok_rail_{name}_{clip}.anim").read_bytes())
        L.write(folder / f"lok_{unit}.asset", "\n".join(f'animation = {{\n\tname = "lok_{unit}_{c}"\n\tfile = "lok_{unit}_{c}.anim"\n}}\n' for c in ("idle", "move", "attack")))
    text = R.MODELS[name]["label"] + "\n"
    for author, title, link in SOURCES[name]:
        text += f"""
{author} - {title}
    https://sketchfab.com/3d-models/{link}
    Creative Commons Attribution 4.0 International (CC BY 4.0)
    https://creativecommons.org/licenses/by/4.0/
"""
    done = "in its civilian colours" if UNITS[name].get("livery") else "with new camouflage textures"
    done += ", rigged and animated" if name in CLIPS else ""
    L.write(folder / "credits.txt", text + f"    Legacy of Kattail: simplified, rescaled and repacked into one texture, {done}.\n\nThe full list of credits is in CREDITS.txt at the root of the mod.\n")


def coloured(name, scheme):
    return f"lok_{INSTALLED[name]['unit']}_{scheme}_entity"


def entities():
    import install_camo as I
    import unit_layout as L
    V = register()
    nations = [(scheme, tag) for scheme, tags in I.NATIONS.items() for tag in tags.split()]
    meshes, out = [], []
    for name, spec in INSTALLED.items():
        unit, schemes = spec["unit"], schemes_of(name, ["livery", *V.SCHEMES])
        file = L.path(unit, f"lok_{unit}.mesh")
        moves = [f'\t\tanimation = {{ id = "{c}" type = "lok_{unit}_{c}" }}\n' for c in ("idle", "move", "attack") if name in CLIPS]
        for scheme in schemes:
            own = f"lok_{unit}_mesh" if scheme == schemes[0] else f"lok_{unit}_{scheme}_mesh"
            settings = "" if scheme == schemes[0] else L.colours(L.ROOT / file, {f"lok_{unit}_{schemes[0]}.dds": f"lok_{unit}_{scheme}.dds"}) + "\n"
            meshes.append(f'pdxmesh = {{\n\t\tname = "{own}"\n\t\tfile = "{file}"\n{"".join(moves)}{settings.lstrip(chr(10))}\t}}')
        clip = lambda c: f' animation = "{c}" animation_blend_time = 0.3' if name in CLIPS else ""
        dust = "".join(f'\t\tevent = {{ time = 0 node = "{side}_track_{k}" particle = "tank_moving_tracks_particle" keep_particle = no trigger_once = yes }}\n' for k in (1, 2) for side in ("left", "right"))
        dust += "".join(f'\t\tevent = {{ trigger_once = yes sound = {{ soundeffect = "{s}" }} }}\n' for s in spec["sound"])
        text = f'entity = {{\n\tname = "{spec["entity"]}"\n\tpdxmesh = "lok_{unit}_mesh"\n\tdefault_state = "idle"\n'
        text += f'\tstate = {{ name = "idle"{clip("idle")} }}\n\tstate = {{ name = "move"{clip("move")}\n{dust}\t}}\n'
        if name in CLIPS:
            at = CLIPS[name]["fire"]
            text += f'\tstate = {{ name = "attack"{clip("attack")}\n'
            text += "".join(f'\t\tevent = {{ time = {at} node = "{node}" particle = "{particle}" keep_particle = yes }}\n' for node, particle in spec["fire"])
            text += "".join(f'\t\tevent = {{ time = {at} sound = {{ soundeffect = "{s}" }} }}\n' for s in spec["shot"])
            if "burst" in spec:
                node, particle, sound = spec["burst"]
                text += f'\t\tevent = {{ time = {CLIPS[name]["burst"]} node = "{node}" particle = "{particle}" keep_particle = yes sound = {{ soundeffect = "{sound}" }} }}\n'
            text += "\t}\n"
        out.append(text + f"\tscale = {spec.get('scale', .5)}\n}}\n")
        if len(schemes) == 1:
            continue
        out += [I.clone(spec["entity"], coloured(name, s), f"lok_{unit}_{s}_mesh") for s in schemes[1:]]
        if name in CLIPS:  # Trains pick their colour in the train database instead.
            out += [I.clone(coloured(name, s), f"{tag}_{spec['entity']}") for s, tag in nations]
            listed = {tag for _, tag in nations}
            out += [I.clone(spec["entity"], f"{tag}_{spec['entity']}") for tag in I.BORROWED_TAGS if tag not in listed]
    L.install(TOOL, "\n".join(meshes), "".join(out))
    I.step_aside(set(), "*railway_guns.asset")
    database(nations, L, V)


def database(nations, L, V):
    """Sizes of our locomotives, and the armored train of each nation."""
    first, last = L.marks(TOOL)
    text = [first]
    for name, spec in INSTALLED.items():
        if "wagon" not in spec:
            continue
        long = np_length(L.UNITS / spec["unit"] / f"lok_{spec['unit']}.mesh", V) * .5 * spec["wagon"]
        for entity in [spec["entity"], *(coloured(name, s) for s in schemes_of(name, list(V.SCHEMES))[1:])]:
            text.append(f"\nwagon_data = {{\n\tentity = {entity}\n\tscale = {spec['wagon']}\n\trotation = 90\n\tshift = {{ 0.0 0.6 0.0 }}\n\tlength = {long * .93:.2f}\n}}\n")
    text.append("\n# Camouflage of the armored trains. The regular trains are civilian everywhere, and other nations use woodland.\n")
    for scheme, tag in nations:
        engine, wagon = coloured("armored", scheme), coloured("armored_wagon", scheme)
        text.append(f"{tag} = {{\n\ttrain_equipment_3 = {{\n\t\twagon_0 = {engine}\n\t\twagon_1 = {wagon}\n\t\twagon_last = {wagon}\n\n\t\twagons = {{\n\t\t\t{wagon}\n\t\t\twagon_1_entity\n\t\t\tflat_wagon_entity\n\t\t}}\n\t}}\n}}\n")
    file = L.ROOT / TRAINS / "generic.txt"
    own = L.without(L.read(file), TOOL)
    at = re.search(r"(?m)^default = \{", own).start()  # The game reads from top to bottom: a wagon must stand before the trains that use it.
    L.write(file, own[:at].rstrip("\n") + "\n\n" + "".join(text) + last + "\n" + own[at:].rstrip("\n") + "\n")
    # No Step Back has trains for real nations. Tags that the mod lacks are errors, and FRA is a nation of ours.
    game = next(L.GAME.glob(f"dlc/*/{TRAINS}NSB_generic.txt"))
    old = re.sub(r"(?m)^#.*\n", "", L.read(game))
    for block in [b for tag in set(re.findall(r"(?m)^([A-Z]{3}) = \{", old)) for b in L.blocks(old, tag)]:
        old = old.replace(block, "")
    L.write(L.ROOT / TRAINS / game.name, first + "# The base game's file without its national trains. A mod file replaces the game's by name.\n" + re.sub(r"\n{3,}", "\n\n", old).rstrip("\n") + "\n")


def np_length(path, V):
    z = V.read_mesh(path)[1]["p"][:, 2]
    return float(z.max() - z.min())


def pictures():
    """Technology, equipment, battalion and project icons."""
    import install_camo as I
    from PIL import Image
    import division_icons as D
    import project_icons as P
    V = register()
    load = lambda file: Image.open(OUT / "icons" / f"{file}.png").convert("RGBA")
    places = {f"{TECHNOLOGIES}{file}.dds": f"{name}_{schemes_of(ICON_UNIT.get(name, name), ['livery', *V.SCHEMES])[0]}" for name, (file, _) in PICTURES.items()}
    places |= {f"{TECHNOLOGIES}{file}.dds": f"{name}_{'livery' if name in ('diesel', 'electric') else 'woodland'}" for file, name in FRENCH.items()}
    sprites = [I.MARK.replace("install_camo.py", TOOL), "spriteTypes = {\n"]
    line = lambda sprite, file: f'\tspriteType = {{ name = "GFX_{sprite}_medium" textureFile = "{file}" legacy_lazy_load = no }}\n'
    known = (I.ROOT / "interface/Technologies.gfx").read_bytes().decode("utf-8-sig")
    for name, (file, ids) in PICTURES.items():
        sprites += [line(i, f"{TECHNOLOGIES}{file}.dds") for i in ids if f'"GFX_{i}_medium"' not in known]
        for scheme, tags in I.NATIONS.items() if ids else ():
            own = f"{TECHNOLOGIES}rail/lok_{name}_{scheme}.dds"
            places[own] = f"{name}_{scheme}"
            sprites += [line(f"{tag}_{i}", own) for tag in tags.split() for i in ids]
    I.write("interface/LOK_rail_icons.gfx", "".join(sprites) + "}\n")
    for unit, (_, large, small, *_) in COUNTERS.items():
        places[f"{D.LARGE}{large}.dds"], places[f"{D.FOLDERS[1]}{small}.dds"] = large, small
    places[f"{P.ICONS}/sp_land_super_heavy_railway_gun.dds"] = "sp_land_super_heavy_railway_gun"
    for file, source in places.items():
        (I.ROOT / file).parent.mkdir(parents=True, exist_ok=True)
        load(source).save(I.ROOT / file)
    print(len(places), "pictures and", len(sprites) - 2, "sprites")



def blender(task, names):
    run = subprocess.run([R.BLENDER, "-b", "--python-exit-code", "1", "-P", __file__, "--", task, *names], capture_output=True, text=True, errors="replace")
    if run.returncode:
        raise SystemExit(f"{task} failed\n" + (run.stdout + run.stderr)[-3000:])


def main():
    V = register()
    everything = ["livery", *V.SCHEMES]
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("stages", nargs="*", choices=["mesh", "paint", "render", "film", "sheet", "install"], default=[])
    parser.add_argument("--only", nargs="+", choices=list(UNITS), default=list(UNITS))
    parser.add_argument("--schemes", nargs="+", choices=everything, default=everything)
    args = parser.parse_args()
    stages = args.stages or ["mesh", "paint", "render", "film", "sheet"]
    names = args.only
    vehicles = [f"rail_{n}" for n in names]
    with ProcessPoolExecutor(3, initializer=register) as pool:
        if "mesh" in stages:
            blender("geometry", names)
            print(*pool.map(build, names), sep="\n", flush=True)
            list(pool.map(V.split, vehicles))
            V.blender("unwrap", vehicles)
            print(*pool.map(V.bake, vehicles), sep="\n", flush=True)
        if "paint" in stages:
            list(pool.map(coat, names, [args.schemes] * len(names)))
    if "render" in stages:
        for group in ([n for n in names if UNITS[n].get("livery")], [n for n in names if not UNITS[n].get("livery")]):
            jobs = {}
            for n in group:
                jobs[f"rail_{n}"] = dict(mesh=str(V.CACHE / f"rail_{n}.mesh"), view=V.SIDE, idle=None)
                if "pose" in UNITS[n]:
                    jobs[f"rail_{n}"]["pose"] = ("raise", R.MODELS[n]["pivot"], -UNITS[n]["pose"], (0, 0))
            wanted = group and schemes_of(group[0], args.schemes)
            if wanted:
                V.blender("render", jobs, schemes=wanted)
    if "film" in stages:
        blender("film", [n for n in names if n in CLIPS])
    if "sheet" in stages:
        sheets(list(UNITS), everything)
        extras()
    if "install" in stages:
        with ProcessPoolExecutor(3) as pool:
            list(pool.map(textures, UNITS))
        entities()
        pictures()


if __name__ == "__main__":
    if "--" in sys.argv:
        task, *names = sys.argv[sys.argv.index("--") + 1:]
        {"geometry": geometry, "film": film}[task](names)
    else:
        main()
