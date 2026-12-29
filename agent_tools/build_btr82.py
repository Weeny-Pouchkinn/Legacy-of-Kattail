"""Rig and animate the BTR-82A amphibious mechanized vehicle.

    python agent_tools/build_btr82.py             source GLB to a rigged mesh and clips in the cache
    python agent_tools/build_btr82.py --install   copy the painted model, clips and textures into gfx

vehicle_camo.py unwraps, paints and renders it as amphibious_mechanized, between the two steps.
Source: agent_tools/data/btr82/btr-82a.glb by ToporEnterprise, CC BY 4.0. The wheels are rebuilt rounder.
"""
import json
import math
import struct
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "agent_tools/data/btr82/btr-82a.glb"
CACHE = ROOT / "agent_tools/cache/vehicle_camo"
FOLDER = ROOT / "gfx/models/units/amphibious_mechanized"
CLIPS = {"idle": 121, "move": 25, "attack": 25, "swim": 41, "swim_attack": 41}
WHEEL_RADIUS, WATERLINE = .605, 1.02
WHEELS = [(side * 1.235, WHEEL_RADIUS, z) for z in (2.245, .875, -.875, -2.245) for side in (-1, 1)]


def load():
    """Triangles in the source space (y up, nose towards +z) with the bone each belongs to."""
    raw = SOURCE.read_bytes()
    size = struct.unpack("<I", raw[12:16])[0]
    doc, blob = json.loads(raw[20:20 + size]), raw[28 + size:]

    def read(index):
        a = doc["accessors"][index]
        view = doc["bufferViews"][a["bufferView"]]
        kind = {5126: "<f4", 5125: "<u4", 5123: "<u2"}[a["componentType"]]
        width = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}[a["type"]]
        start = view.get("byteOffset", 0) + a.get("byteOffset", 0)
        step = view.get("byteStride", 0) or width * np.dtype(kind).itemsize
        return np.stack([np.frombuffer(blob, kind, width, start + k * step) for k in range(a["count"])])

    view = doc["bufferViews"][doc["images"][0]["bufferView"]]
    palette = blob[view.get("byteOffset", 0):][:view["byteLength"]]
    # Node 3 only centres the scene, so its offset is dropped and the tyres stand on y = 0.
    turret = np.array(doc["nodes"][5]["matrix"][12:15])
    gun = turret + doc["nodes"][7]["matrix"][12:15]
    pieces = []
    for mesh, bone, shift in ((0, "Root", 0), (1, "Turret", turret), (2, "Gun", gun)):
        primitive = doc["meshes"][mesh]["primitives"][0]
        p = read(primitive["attributes"]["POSITION"]).astype(float) + shift
        pieces.append((p, read(primitive["indices"]).reshape(-1, 3).astype(int), read(primitive["attributes"]["TEXCOORD_0"]), bone))
    return pieces, palette, turret, gun


def wheel(centre):
    """A 20-sided tyre with a dished hub on the outside."""
    side = np.sign(centre[0])
    profile = [(-.185, 0), (-.185, .50), (-.135, WHEEL_RADIUS), (.135, WHEEL_RADIUS), (.185, .52), (.185, .36),
               (.115, .32), (.115, .15), (.195, .12), (.195, 0)]
    count = 20
    turn = np.arange(count) * 2 * np.pi / count
    points = np.array([[centre[0] + side * x, centre[1] + r * np.cos(t), centre[2] + r * np.sin(t)] for x, r in profile for t in turn])
    faces = []
    for ring in range(len(profile) - 1):
        for k in range(count):
            a, b = ring * count + k, ring * count + (k + 1) % count
            quad = (a, b, b + count, a + count)
            if ring:
                faces.append((quad[0], quad[1], quad[2]))
            if ring < len(profile) - 2:
                faces.append((quad[0], quad[2], quad[3]))

    faces = np.array(faces)
    e = points[faces]
    normal = np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0])
    if ((e.mean(1) - centre) * normal).sum() < 0:
        faces = faces[:, ::-1]
    return points, faces


def build():
    import bpy
    from mathutils import Matrix, Vector
    from bl_ext.user_default.io_pdx_mesh.pdx_blender import blender_import_export as pdx

    pieces, palette, turret, gun = load()
    (CACHE / "btr82_palette.png").write_bytes(palette)
    vertices, faces, uvs, groups = [], [], [], {}
    for p, tri, uv, bone in pieces:
        keep = np.ones(len(tri), bool)
        if bone == "Root":
            # Drop the ten-sided wheels and their flat hub discs. New ones follow below.
            middle = p[tri].mean(1)
            for c in WHEELS:
                near = np.linalg.norm(p[tri][..., 1:] - np.array(c)[1:], axis=-1).max(1) < WHEEL_RADIUS + .02
                keep &= ~(near & (np.abs(p[tri][..., 0] - c[0]).max(1) < .21))
            assert (~keep).sum() == 8 * 28 + 8 * 6, (~keep).sum()
        for q, old in zip(p[tri[keep]], uv[tri[keep]]):
            groups.setdefault(bone, []).extend(range(len(vertices), len(vertices) + 3))
            faces.append((len(vertices), len(vertices) + 1, len(vertices) + 2))
            vertices.extend(q)
            uvs.extend(old)
    for k, centre in enumerate(WHEELS):
        points, tri = wheel(np.array(centre))
        for q in points[tri]:
            groups.setdefault(f"Wheel{k}", []).extend(range(len(vertices), len(vertices) + 3))
            faces.append((len(vertices), len(vertices) + 1, len(vertices) + 2))
            vertices.extend(q)
            uvs.extend([(.21, .87)] * 3)

    to_blender = lambda q: Vector((q[0], -q[2], q[1]))  # The nose then points to -y, which exports as -z.
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = 20
    mesh = bpy.data.meshes.new("btr82")
    mesh.from_pydata([to_blender(q) for q in vertices], [], faces)
    layer = mesh.uv_layers.new()
    for loop, uv in zip(layer.data, uvs):
        loop.uv = (uv[0], 1 - uv[1])
    model = bpy.data.objects.new("btr82", mesh)
    scene.collection.objects.link(model)
    for bone, indices in groups.items():
        model.vertex_groups.new(name=bone).add(indices, 1, "REPLACE")
    bpy.context.view_layer.objects.active = model
    model.select_set(True)
    # Weld each solid part on its own, so faces of neighbouring parts never merge.
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=.0002)
    bpy.ops.object.mode_set(mode="OBJECT")
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.set_sharp_from_angle(angle=math.radians(38))
    image = bpy.data.images.load(str(CACHE / "btr82_palette.png"))
    material = bpy.data.materials.new("btr82")
    material.use_nodes = True
    material[pdx.PDX_SHADER] = "PdxMeshAdvanced"
    tree = material.node_tree
    for slot in ("Base Color", "Normal", "Roughness"):
        node = tree.nodes.new("ShaderNodeTexImage")
        node.image = image
        tree.links.new(node.outputs[0], tree.nodes["Principled BSDF"].inputs[slot])
    mesh.materials.append(material)

    rig = bpy.data.objects.new("btr82_rig", bpy.data.armatures.new("btr82_rig"))
    scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    parents = {"Root": None, "Turret": "Root", "Gun": "Turret", **{f"Wheel{k}": "Root" for k in range(8)}}
    for name, parent in parents.items():
        bone = rig.data.edit_bones.new(name)
        bone.head, bone.tail = (0, 0, 0), (0, 1, 0)
        if parent:
            bone.parent = rig.data.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    model.parent = rig
    model.modifiers.new("Skin", "ARMATURE").object = rig
    muzzle = gun + [-.055, .005, 2.66]
    for name, bone, q in (("barrel", "Gun", muzzle), ("left_exhaust", "Root", (1.08, 1.86, -3.5)), ("right_exhaust", "Root", (-1.08, 1.86, -3.5)),
                          ("left_tracks", "Root", (1.235, 0, -2.4)), ("right_tracks", "Root", (-1.235, 0, -2.4)),
                          ("front_moving_water_effect", "Root", (0, WATERLINE, 3.7))):
        empty = bpy.data.objects.new(name, None)
        scene.collection.objects.link(empty)
        empty.parent, empty.parent_type, empty.parent_bone = rig, "BONE", bone
        bpy.context.view_layer.update()
        empty.matrix_world = Matrix.Translation(to_blender(q))
    bpy.context.view_layer.update()
    pdx.export_meshfile(str(CACHE / "btr82_source.mesh"))

    pivots = {"Turret": to_blender(turret), "Gun": to_blender(gun), **{f"Wheel{k}": to_blender(c) for k, c in enumerate(WHEELS)}}
    around = lambda name, matrix: Matrix.Translation(pivots[name]) @ matrix @ Matrix.Translation(-pivots[name])
    for clip, count in CLIPS.items():
        rig.animation_data_clear()
        scene.frame_start, scene.frame_end = 1, count
        for i in range(count):
            t = 2 * math.pi * i / (count - 1)
            pose = {name: Matrix() for name in parents}
            if clip == "idle":
                # A slow search to both sides that starts and ends straight ahead.
                pose["Turret"] = around("Turret", Matrix.Rotation(math.radians(14) * math.sin(t), 4, "Z"))
                pose["Gun"] = around("Gun", Matrix.Rotation(math.radians(-2.5) * (1 - math.cos(t)) / 2, 4, "X"))
            if clip == "move":
                pose["Root"] = Matrix.Translation((0, 0, .02 * math.sin(2 * t))) @ Matrix.Rotation(.006 * math.sin(t), 4, "X")
                for k in range(8):
                    pose[f"Wheel{k}"] = around(f"Wheel{k}", Matrix.Rotation(t, 4, "X"))
            if clip.startswith("swim"):
                pose["Root"] = (Matrix.Translation((0, 0, -WATERLINE + .06 * math.sin(t))) @ Matrix.Rotation(.022 * math.sin(t + 1), 4, "X")
                                @ Matrix.Rotation(.012 * math.sin(t), 4, "Y"))
            if clip.endswith("attack"):
                # Three-round bursts: the gun kicks back and settles before the next one.
                kick = .11 * max(0, 1 - (i % 4) / 2.5) * (i % 20 < 12) * (0 < i < count - 1)
                pose["Gun"] = Matrix.Translation((0, kick, 0))
            for name, matrix in pose.items():
                bone = rig.pose.bones[name]
                bone.matrix_basis = matrix
                for prop in ("location", "rotation_quaternion", "scale"):
                    bone.keyframe_insert(data_path=prop, frame=i + 1)
        scene.frame_set(1)
        pdx.export_animfile(str(CACHE / f"btr82_{clip}.anim"), frame_start=1, frame_end=count)
    print("BUILT", len(mesh.polygons), "triangles")


def verify():
    """Reimport the exported files and measure what actually moves."""
    import bpy
    from bl_ext.user_default.io_pdx_mesh.pdx_blender import blender_import_export as pdx

    for clip, count in CLIPS.items():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        pdx.import_meshfile(str(CACHE / "btr82_source.mesh"), join_materials=False)
        pdx.import_animfile(str(CACHE / f"btr82_{clip}.anim"))
        scene = bpy.context.scene
        rig, = [o for o in scene.objects if o.type == "ARMATURE"]
        model, = [o for o in scene.objects if o.type == "MESH"]
        assert all(len(v.groups) == 1 for v in model.data.vertices)
        names = {g.index: g.name for g in model.vertex_groups}
        owner = np.array([names[v.groups[0].group] for v in model.data.vertices])
        shapes = []
        for frame in range(1, count + 1):
            scene.frame_set(frame)
            data = model.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
            shapes.append(np.array([v.co[:] for v in data.vertices]))
        shapes = np.array(shapes)
        assert np.isfinite(shapes).all()
        assert np.abs(shapes[0] - shapes[-1]).max() < .002, f"{clip} does not loop"
        moved = np.linalg.norm(shapes - shapes[:1], axis=-1).max(0)
        travel = {name: round(float(moved[owner == name].max()), 2) for name in ("Root", "Turret", "Gun", "Wheel0", "Wheel7")}
        locators = {o.name: tuple(round(v, 2) for v in o.matrix_world.translation) for o in scene.objects if o.type == "EMPTY"}
        assert len(locators) == 6, locators
        print("CHECK", clip, "lowest", shapes[..., 2].min().round(2), "highest", shapes[..., 2].max().round(2), "travel", travel)
        if clip == "move":
            assert travel["Wheel0"] > 1.15 and shapes[..., 2].min() > -.06
            # Wheels must roll forwards: the top of the tyre moves towards the nose at -y.
            tyre = shapes[:, owner == "Wheel0"]
            top = tyre[0][:, 2].argmax()
            assert tyre[3][top, 1] < tyre[0][top, 1], "Wheels turn backwards"
        if clip == "idle":
            print("CHECK locators", locators)


def install():
    """Copy the painted result into the mod. install_camo.py adds the other colours."""
    sys.path.insert(0, str(ROOT / "agent_tools"))
    import soldier_parts

    data = (CACHE / "amphibious_mechanized.mesh").read_bytes()
    (FOLDER / "lok_amphibious_mechanized.mesh").write_bytes(soldier_parts.rename_diffuse(data, "lok_amphibious_mechanized_woodland.dds"))
    for clip in CLIPS:
        (FOLDER / f"lok_amphibious_mechanized_{clip}.anim").write_bytes((CACHE / f"btr82_{clip}.anim").read_bytes())
    for scheme in ("woodland",):  # install_camo.py installs the other colours.
        subprocess.run(["magick", str(CACHE / f"amphibious_mechanized_{scheme}.png"), "-alpha", "off", "-resize", "1024x1024", "-define", "dds:compression=dxt1",
                        "-define", "dds:mipmaps=10", str(FOLDER / f"lok_amphibious_mechanized_{scheme}.dds")], check=True)
    import vehicle_camo
    for tier, image in vehicle_camo.icon("amphibious_mechanized", "woodland").items():
        image.save(ROOT / f"gfx/interface/technologies/lok_amphibious_mechanized_{tier}.dds")
    print("Installed the BTR-82A")


if "bpy" in sys.modules:
    build() if "build" in sys.argv else verify()
elif "--install" in sys.argv:
    install()
else:
    CACHE.mkdir(parents=True, exist_ok=True)
    blender = "C:/Program Files/Blender Foundation/Blender 4.3/blender.exe"
    for stage in ("build", "verify"):
        run = subprocess.run([blender, "-b", "--python-exit-code", "1", "-P", __file__, "--", stage], capture_output=True, text=True, errors="replace")
        print("\n".join(l for l in run.stdout.splitlines() if l.startswith(("BUILT", "CHECK"))))
        if run.returncode:
            sys.exit((run.stdout + run.stderr)[-2500:])
    from PIL import Image
    Image.open(CACHE / "btr82_palette.png").convert("RGB").save(CACHE / "btr82_palette.dds")
