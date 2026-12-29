"""Build the Atomic Tank, its turretless chassis and the Atomic Mech for vehicle_camo.py.

    python agent_tools/build_atomic_units.py            simplified source meshes and their atlases in the cache
    python agent_tools/build_atomic_units.py sheet      after vehicle_camo.py prepare, paint and render: chassis and preview sheet

Sources, both CC BY 4.0: agent_tools/data/atomic_tank (Automated Superheavy Tank by HippoStance) and
agent_tools/data/atomic_mech (mech TL-22 by Comrade1280). Metres, z up, nose towards -y.
The upper half of each atlas takes camouflage, the lower half stays bare, so vehicle_camo.py uses paint=("v", .5).
"""
import io
import json
import math
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "agent_tools/cache/vehicle_camo"
DATA = ROOT / "agent_tools/data"
TILE = 1024
# Materials of each half of the atlas, left to right, and the brightness of the bare ones.
ATLAS = {"atomic_tank": (["Body", "TrackArmor", "Turret"], {"MainGunDetail": 1.9, "Tracks": 1.7}),
         "atomic_mech": (["torso", "legs"], {"machinery": 1.3, "material": 1.3, "legs": 1.25})}
# Solid parts of these objects with less surface than this, in square metres, are joints and pistons and stay bare.
JOINTS = {"Object001_legs": 3.6}
# Everything of the turret above this height is antenna.
ANTENNA = 3.6
# Triangles for each source object, by the start of its name. None leaves it out, because it is rebuilt here.
BUDGET = {"atomic_tank": {"Body_Body": 400, "Body_MainGunDetail": 2300, "Body_Tracks": 700, "Body_TrackArmor": 608, "Turret_Turret": 3600,
                          "Turret_MainGunDetail": 3000, "MainGun": 1700, "Wheel": None, "Tread": None, "Track": None},
          "atomic_mech": {"mechs_machinery": 3000, "cover_torso": 3900, "gun_gun": 3000, "Object001_legs": 6200}}
CABLES = ("mechs_machinery", "Object001_legs")
SCALE = {"atomic_tank": 1, "atomic_mech": .6}


# Joints of the mech at rest as (towards the rear, up), in metres of the finished model.
LEGS = {"L": dict(x=-1.6, hip=(-.45, 5.45), hock=(1.5, 3.35), ankle=(.195, .59)), "R": dict(x=2.0, hip=(-.35, 5.45), hock=(1.85, 3.1), ankle=(-.035, .55))}
TURRET_RING = .93  # Place of the tank's turret ring along the hull.
TWIST, WAIST = 5.0, (.38, -.5, 6.05)  # The author turned the torso on the hips by this many degrees.
PARENT = {"Turret": "Root", "Gun": "Turret", "Torso": "Root", "GunL": "Torso", "GunR": "Torso"} | {f"{b}{s}": "Root" for b in ("Thigh", "Shin", "Foot") for s in "LR"}
PARENT_ORDER = ["Root", *PARENT]
# Frames of each clip at 20 per second.
CLIPS = {"atomic_tank": {"idle": 161, "move": 25, "attack": 41}, "atomic_mech": {"idle": 121, "move": 41, "attack": 21}}


def limb(centre, gun):
    """The mech's bone for a solid part, by its centre as (x, towards the rear, up)."""
    x, y, z = centre
    side = "L" if x < .15 else "R"
    if z > 6.05:
        return f"Gun{side}" if gun and z < 7.6 else "Torso"
    if z > 5.45 and abs(x - .34) < 1.3:
        return "Root"
    if z < .95:
        return f"Foot{side}"
    return ("Thigh" if z > 3.35 or z > 2.75 and y < .4 else "Shin") + side


def turn(pivot, degrees, axis="X"):
    from mathutils import Matrix, Vector
    pivot = Vector(pivot)
    return Matrix.Translation(pivot) @ Matrix.Rotation(math.radians(degrees), 4, axis) @ Matrix.Translation(-pivot)


def leg(side, hips, step, lift, pitch):
    """Places of the three leg bones for hips moved by (rear, up) and a foot moved by step and lift."""
    from mathutils import Matrix, Vector
    spec = LEGS[side]
    rest = [Vector(spec[k]) for k in ("hip", "hock", "ankle")]
    hip, ankle = rest[0] + Vector(hips), rest[2] + Vector((step, lift))
    upper, lower = (rest[1] - rest[0]).length, (rest[2] - rest[1]).length
    reach = ankle - hip
    far = min(reach.length, (upper + lower) * .995)
    along = (far ** 2 + upper ** 2 - lower ** 2) / (2 * far)
    ahead = reach.normalized()
    hock = hip + ahead * along + Vector((-ahead.y, ahead.x)) * math.sqrt(max(upper ** 2 - along ** 2, 0))
    out = {}
    for bone, a, b, start, end in (("Thigh", rest[0], rest[1], hip, hock), ("Shin", rest[1], rest[2], hock, ankle)):
        angle = math.atan2(*(end - start).yx) - math.atan2(*(b - a).yx)
        out[bone + side] = Matrix.Translation((0, *(start - a))) @ turn((0, *a), math.degrees(angle))
    out["Foot" + side] = Matrix.Translation((0, step, lift)) @ turn((0, *rest[2]), pitch)
    return out


def pose(name, clip, i, count, pivots):
    """Place of every bone at frame i, in the space of the model."""
    from mathutils import Matrix
    t = 2 * math.pi * i / (count - 1)
    move = lambda y=0, z=0: Matrix.Translation((0, y, z))
    if name == "atomic_tank":
        root, swing, kick = move(), 0, 0
        if clip == "idle":
            swing = 12 * math.sin(t)
        if clip == "move":
            root = move(0, .014 * math.sin(2 * t)) @ turn((0, 0, .5), .35 * math.sin(t))
        if clip == "attack":  # The railgun slides back at once and returns slowly.
            kick = .75 * (min(i / 2, 1) if i < 3 else max(0, 1 - (i - 3) / 24) ** 1.6)
            root = turn((0, 0, .5), -.9 * kick)
        turret = root @ turn(pivots["Turret"], swing, "Z")
        return {"Root": root, "Turret": turret, "Gun": turret @ move(kick)}
    if clip == "move":
        out, hips = {}, (0, -.16 + .09 * math.cos(2 * t))
        for side, shift in (("L", 0), ("R", .5)):
            phase, stride = (i / (count - 1) + shift) % 1, 1.15
            centre = .1 - LEGS[side]["ankle"][0]
            if phase < .58:  # On the ground, carried back at an even speed.
                step, lift, pitch = -stride + 2 * stride * phase / .58, 0, 0
            else:
                k = (phase - .58) / .42
                step, lift = stride - 2 * stride * (k * k * (3 - 2 * k)), .95 * math.sin(math.pi * k) ** 1.2
                pitch = -20 * math.sin(2 * math.pi * k) * (1 - k * .5)
            out |= leg(side, hips, centre + step, lift, pitch)
        root = move(*hips)
        return out | {"Root": root, "Torso": root @ turn(WAIST, 3 * math.sin(t), "Z") @ turn(WAIST, 1.2 * math.cos(2 * t)), "GunL": None, "GunR": None}
    hips = (0, -.05 + .05 * math.cos(t)) if clip == "idle" else (.05 * abs(math.sin(t)), -.04 * abs(math.sin(t)))
    root = move(*hips)
    torso = root @ (turn(WAIST, 7 * math.sin(t), "Z") if clip == "idle" else turn(WAIST, -1.6 * abs(math.sin(t))))
    out = leg("L", hips, 0, 0, 0) | leg("R", hips, 0, 0, 0) | {"Root": root, "Torso": torso, "GunL": None, "GunR": None}
    if clip == "attack":  # The left rifle fires at 0.33 seconds and the right one at 0.67.
        for bone, start in (("GunL", 6), ("GunR", 13)):
            k = i - start
            out[bone] = torso @ move(.42 * max(0, 1 - k / 6) if k > 0 else 0)
    return out


def atlas(name):
    from PIL import Image

    raw = next((DATA / name).glob("*.glb")).read_bytes()
    size = struct.unpack("<I", raw[12:16])[0]
    doc, blob = json.loads(raw[20:20 + size]), raw[28 + size:]
    images = {}
    for m in doc["materials"]:
        view = doc["bufferViews"][doc["images"][doc["textures"][m["pbrMetallicRoughness"]["baseColorTexture"]["index"]]["source"]]["bufferView"]]
        at = view.get("byteOffset", 0)
        images[m["name"]] = Image.open(io.BytesIO(blob[at:at + view["byteLength"]])).convert("RGB").resize((TILE, TILE))
    if name == "atomic_tank":
        images["Turret"].paste((25, 25, 25), (404, 412, 494, 496))  # The author's skull emblem would smudge under camouflage.
    out = Image.new("RGB", (4 * TILE, 2 * TILE), (90, 90, 90))
    painted, bare = ATLAS[name]
    for k, m in enumerate(painted):
        out.paste(images[m], (k * TILE, 0))
    for k, (m, gain) in enumerate(bare.items()):
        image = images[m] if m == "MainGunDetail" else images[m].convert("L").convert("RGB")  # Only the coils keep their colour.
        out.paste(image.point(lambda v, g=gain: min(255, round(v * g + 14))), (k * TILE, TILE))
    # Plain metals for rebuilt parts, in the last tile.
    for k, tone in enumerate(((44, 42, 40), (74, 75, 76))):
        out.paste(tone, (3 * TILE, TILE + k * TILE // 2, 4 * TILE, TILE + (k + 1) * TILE // 2))
    out.save(CACHE / f"{name}_atlas.png")
    subprocess.run(["magick", str(CACHE / f"{name}_atlas.png"), "-define", "dds:compression=none", "-define", "dds:mipmaps=0", str(CACHE / f"{name}_atlas.dds")], check=True)


def wheel(points, faces, x0, x1, y, z, radius, sides=18):
    """A road wheel with a raised rim and hub on its outer face, x1."""
    rings = [(x0, radius), (x1, radius), (x1, radius * .8), (x1 - (x1 - x0) * .18, radius * .72), (x1 - (x1 - x0) * .18, radius * .36), (x1, radius * .3)]
    at = len(points)
    for x, r in rings:
        points += [(x, y + r * math.cos(2 * math.pi * k / sides), z + r * math.sin(2 * math.pi * k / sides)) for k in range(sides)]
    for j in range(len(rings) - 1):
        for k in range(sides):
            n = (k + 1) % sides
            faces.append(([at + j * sides + k, at + j * sides + n, at + (j + 1) * sides + n, at + (j + 1) * sides + k], 0 if j < 2 else 1))
    faces.append(([at + (len(rings) - 1) * sides + k for k in range(sides)], 1))
    faces.append(([at + k for k in reversed(range(sides))], 0))


def belt(points, faces, x0, x1, outline, thick=.085, links=84):
    """A closed track around a convex outline, with every other link raised."""
    from mathutils import Vector

    loop = [Vector(p) for p in outline]
    lengths = [(loop[(k + 1) % len(loop)] - loop[k]).length for k in range(len(loop))]
    total, path = sum(lengths), []
    for i in range(links * 2):
        # Each link is a raised pad and a narrow gap.
        want = total * (i // 2 + (.72 if i % 2 else 0)) / links
        k = 0
        while want > lengths[k] and k < len(loop) - 1:
            want -= lengths[k]
            k += 1
        path.append(loop[k].lerp(loop[(k + 1) % len(loop)], want / lengths[k]))
    centre = sum(path, Vector((0, 0))) / len(path)
    at, n = len(points), len(path)
    for i, p in enumerate(path):
        along = (path[(i + 1) % n] - path[i - 1]).normalized()
        out = Vector((along.y, -along.x))
        out = out if out.dot(p - centre) > 0 else -out
        for x, depth in ((x0, 0), (x1, 0), (x1, thick), (x0, thick)):
            q = p - out * depth
            points.append((x, q.x, q.y))
    for i in range(n):
        a, b = at + i * 4, at + ((i + 1) % n) * 4
        for k in range(4):
            faces.append(([a + k, a + (k + 1) % 4, b + (k + 1) % 4, b + k], 1 if k == 0 and i % 2 == 0 else 0))


def hull2d(points):
    points = sorted(set((round(a, 3), round(b, 3)) for a, b in points))
    def half(seq):
        out = []
        for p in seq:
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 0:
                out.pop()
            out.append(p)
        return out[:-1]
    return half(points) + half(points[::-1])


def simplify(obj, budget):
    """Reduce solid parts one by one, so that small fittings keep their shape. Returns the remaining objects."""
    import bpy

    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=max(obj.dimensions) * 1e-5)
    bpy.ops.mesh.quads_convert_to_tris()
    bpy.ops.mesh.separate(type="LOOSE")
    bpy.ops.object.mode_set(mode="OBJECT")
    pieces = list(bpy.context.selected_objects)
    whole = sum(len(o.data.polygons) for o in pieces)
    if whole <= budget:
        return pieces
    kept, weight = [], {}
    for o in pieces:
        # Hanging cables and hidden crumbs cost triangles, break up and flicker on the map.
        size = sorted(o.dimensions)
        area = sum(f.area for f in o.data.polygons)
        cable = obj.name.startswith(CABLES) and size[2] > 1 and area < .07 * size[2] ** 2
        if cable or size[2] < .05 * SCALE_NOW:
            bpy.data.objects.remove(o)
            continue
        kept.append(o)
        weight[o] = area ** .55
    share = {o: len(o.data.polygons) for o in kept}
    low, high = 0.0, 1e6
    for _ in range(60):  # Find the scale at which capped shares add up to the budget.
        mid = (low + high) / 2
        share = {o: min(len(o.data.polygons), max(12, mid * weight[o])) for o in kept}
        low, high = (mid, high) if sum(share.values()) < budget else (low, mid)
    for o in kept:
        if share[o] < len(o.data.polygons):
            m = o.modifiers.new("fewer", "DECIMATE")
            m.ratio = share[o] / len(o.data.polygons)
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.modifier_apply(modifier=m.name)
    return kept


def build(name):
    import bpy
    from bl_ext.user_default.io_pdx_mesh.pdx_blender import blender_import_export as pdx
    from mathutils import Matrix, Vector

    global SCALE_NOW
    SCALE_NOW = 1 / SCALE[name]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(next((DATA / name).glob("*.glb"))))
    source = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    for o in source:
        world = o.matrix_world.copy()
        o.parent = None
        o.data = o.data.copy()
        o.data.transform(world)
        o.matrix_world.identity()
        if world.determinant() < 0:
            o.data.flip_normals()
    for o in source:
        if name == "atomic_tank" and o.name.startswith("Turret_Turret"):
            import bmesh
            cut = bmesh.new()
            cut.from_mesh(o.data)
            bmesh.ops.delete(cut, geom=[v for v in cut.verts if v.co.z > ANTENNA], context="VERTS")
            cut.to_mesh(o.data)
            cut.free()
    bpy.context.view_layer.update()
    painted, bare = ATLAS[name]
    place = {m: (k, 1) for k, m in enumerate(bare)} | {m: (k, 0) for k, m in enumerate(painted)}
    points, faces, uvs, owner = [], [], [], []
    floor = min(v.co.z for o in source for v in o.data.vertices) * SCALE[name]
    wheels, track = [], []
    for o in source:
        budget = next(v for k, v in BUDGET[name].items() if o.name.startswith(k))
        if budget is None:
            corners = [v.co.copy() for v in o.data.vertices]
            if o.name.startswith(("Wheel", "Tread")):
                right = [c for c in corners if c.x > 0]
                lo, hi = ([f(c[k] for c in right) for k in range(3)] for f in (min, max))
                wheels.append((lo[0], hi[0], (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2, (hi[2] - lo[2]) / 2))
            elif o.name.startswith("Track_"):
                track = [c for c in corners if c.x > 0]
            continue
        bone = "Gun" if o.name.startswith("MainGun") else "Turret" if o.name.startswith("Turret") else "Root"
        key = o.material_slots[0].material.name.split(".")[0]
        limit = next((v for k, v in JOINTS.items() if o.name.startswith(k)), 0)
        for piece in simplify(o, budget):
            column, row = place[key]
            if sum(f.area for f in piece.data.polygons) < limit:
                column, row = list(bare).index(key), 1
            at, layer = len(points), piece.data.uv_layers.active.data
            if name == "atomic_mech":
                spots = [v.co for v in piece.data.vertices]
                middle = [(min(c[k] for c in spots) + max(c[k] for c in spots)) / 2 * SCALE[name] for k in range(3)]
                middle[2] -= floor
                bone = limb(middle, o.name.startswith("gun"))
                if bone == "Torso" or bone.startswith("Gun"):
                    straight = turn([(c + (floor if k == 2 else 0)) / SCALE[name] for k, c in enumerate(WAIST)], TWIST, "Z")
                    piece.data.transform(straight)
            points += [tuple(v.co) for v in piece.data.vertices]
            owner += [bone] * len(piece.data.vertices)
            for f in piece.data.polygons:
                q = [layer[k].uv for k in f.loop_indices]
                base = [math.floor(min(c[k] for c in q) + 1e-4) for k in range(2)]
                inside = lambda v: min(max(v, .002), .998)
                faces.append([at + k for k in f.vertices])
                uvs.append([((column + inside(c[0] - base[0])) / 4, (row + 1 - inside(c[1] - base[1])) / 2) for c in q])
            # Armour made as a single sheet vanishes from behind, so give it an inner face.
            total = sum((f.normal * f.area for f in piece.data.polygons), Vector())
            area = sum(f.area for f in piece.data.polygons)
            if name == "atomic_mech" and area > 4 and total.length > .25 * area:
                back = len(points)
                points += [tuple(v.co - v.normal * .06) for v in piece.data.vertices]
                owner += [bone] * len(piece.data.vertices)
                for f in piece.data.polygons:
                    faces.append([back + k for k in reversed(f.vertices)])
                    uvs.append([(.875, .5 + 1.5 / 4)] * len(f.vertices))
    if track:
        made, sides = [], []
        x0, x1 = min(c.x for c in track), max(c.x for c in track)
        for side in (1, -1):
            for w in wheels:
                wheel(made, sides, side * (w[0] + .1), side * (w[1] - .06), w[2], w[3], w[4] - .07)
            belt(made, sides, side * x0, side * x1, hull2d([(c.y, c.z) for c in track]))
        at = len(points)
        points += made
        owner += ["Root"] * len(made)
        for f, tone in sides:
            faces.append([at + k for k in f])
            uvs.append([(.875, .5 + (tone + .5) / 4)] * len(f))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mesh = bpy.data.meshes.new(name)
    size = SCALE[name]
    ground = min(p[2] for p in points)
    mesh.from_pydata([(p[0] * size, p[1] * size, (p[2] - ground) * size) for p in points], [], faces)
    layer = mesh.uv_layers.new()
    for face, uv in zip(mesh.polygons, uvs):
        for k, c in zip(face.loop_indices, uv):
            layer.data[k].uv = (c[0], 1 - c[1])
    model = bpy.data.objects.new(name, mesh)
    scene = bpy.context.scene
    scene.collection.objects.link(model)
    bones = [b for b in PARENT_ORDER if b in owner]
    for b in bones:
        model.vertex_groups.new(name=b).add([k for k, v in enumerate(owner) if v == b], 1, "REPLACE")
    bpy.context.view_layer.objects.active = model
    model.select_set(True)
    if track:  # The rebuilt running gear needs its normals turned outwards.
        for v in mesh.vertices:
            v.select = v.index >= at
        for f in mesh.polygons:
            f.select = f.vertices[0] >= at
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.normals_make_consistent(inside=False)
        bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.delete_loose()
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.dissolve_degenerate(threshold=1e-5)
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.quads_convert_to_tris()
    bpy.ops.object.mode_set(mode="OBJECT")
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.set_sharp_from_angle(angle=math.radians(35))
    image = bpy.data.images.load(str(CACHE / f"{name}_atlas.png"))
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    material[pdx.PDX_SHADER] = "PdxMeshAdvanced"
    for slot in ("Base Color", "Normal", "Roughness"):
        node = material.node_tree.nodes.new("ShaderNodeTexImage")
        node.image = image
        material.node_tree.links.new(node.outputs[0], material.node_tree.nodes["Principled BSDF"].inputs[slot])
    mesh.materials.append(material)
    rig = bpy.data.objects.new("rig", bpy.data.armatures.new("rig"))
    scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for b in bones:
        made = rig.data.edit_bones.new(b)
        made.head, made.tail = (0, 0, 0), (0, 1, 0)
        if b != "Root":
            made.parent = rig.data.edit_bones[PARENT[b]]
    bpy.ops.object.mode_set(mode="OBJECT")
    model.parent = rig
    model.modifiers.new("Skin", "ARMATURE").object = rig
    bpy.context.view_layer.update()
    # Muzzles for the flashes, at the front end of each gun.
    pivots = {"Turret": (0, TURRET_RING, 0)}
    for node, b in (("barrel", "Gun"), ("muzzleL", "GunL"), ("muzzleR", "GunR")):
        if b in bones:
            own = [v.co for v, k in zip(mesh.vertices, (g.groups[0].group for g in mesh.vertices)) if bones[k] == b]
            front = min(c.y for c in own)
            tip = [c for c in own if c.y < front + .12]
            empty = bpy.data.objects.new(node, None)
            scene.collection.objects.link(empty)
            empty.parent, empty.parent_type, empty.parent_bone = rig, "BONE", b
            bpy.context.view_layer.update()
            empty.matrix_world = Matrix.Translation(((min(c.x for c in tip) + max(c.x for c in tip)) / 2, front, (min(c.z for c in tip) + max(c.z for c in tip)) / 2))
    bpy.context.view_layer.update()
    pdx.export_meshfile(str(CACHE / f"{name}_source.mesh"))
    scene.render.fps = 20
    for clip, frames in CLIPS[name].items():
        rig.animation_data_clear()
        scene.frame_start, scene.frame_end = 1, frames
        for i in range(frames):
            places = pose(name, clip, i, frames, pivots)
            for b in bones:
                if places[b] is None:
                    places[b] = places[PARENT[b]]
                own = rig.pose.bones[b]
                own.matrix_basis = places[b] if b == "Root" else places[PARENT[b]].inverted() @ places[b]
                for prop in ("location", "rotation_quaternion", "scale"):
                    own.keyframe_insert(data_path=prop, frame=i + 1)
        scene.frame_set(1)
        pdx.export_animfile(str(CACHE / f"{name}_{clip}.anim"), frame_start=1, frame_end=frames)
    print("BUILT", name, len(mesh.polygons), "triangles, bones", bones, "size", [round(d, 2) for d in model.dimensions])


def sheet():
    """The chassis from the painted tank, then every unit, scheme and icon on one page."""
    import chassis_icons as C
    import numpy as np
    import vehicle_camo as V
    from PIL import Image, ImageDraw, ImageFilter

    tank, hull = "atomic_tank", "atomic_tank_hull"
    schemes = list(V.SCHEMES)
    C.TURRET[tank] = (1, 2)
    share = C.build(tank)
    # The tank's shading holds the shadow of the turret, so swap it for that of the bare hull.
    V.VEHICLES[hull] = dict(mesh=CACHE / hull, unwrap=False)
    V.split(hull)
    V.blender("unwrap", [hull])
    old, new = (.62 + .38 * np.asarray(Image.open(CACHE / f"{n}_ao.png").convert("L").resize((V.SIZE, V.SIZE)).filter(ImageFilter.GaussianBlur(b)), float) / 255
                for n, b in ((tank, 0), (hull, 2)))
    for scheme in schemes:
        image = np.asarray(Image.open(CACHE / f"{tank}_{scheme}.png").convert("RGB"), float)
        step = V.SIZE // len(image)  # Later colours are half size.
        image = image * (new / old)[::step, ::step, None]
        Image.fromarray(image.clip(0, 255).round().astype(np.uint8)).save(CACHE / f"{hull}_{scheme}.png", compress_level=1)
    V.blender("render", {hull: dict(mesh=str(CACHE / f"{hull}.mesh"), view=V.SIDE, idle=None)}, schemes=schemes)
    # The hull keeps the scale it has in the designed tank's icon.
    solid = np.asarray(V.icon(tank, "grey")[None])[..., 3] > 200
    rows, cols = np.nonzero(solid.any(1))[0], np.nonzero(solid.any(0))[0]
    width = round((cols[-1] - cols[0]) * share)
    left = (solid.shape[1] - width) // 2
    V.VEHICLES[hull] = dict(label="Atomic Tank chassis (no turret)", frame=(left - 2, left + width + 2, rows[0], rows[-1]), tiers=[None])
    V.OUTPUT.mkdir(parents=True, exist_ok=True)
    units = (tank, hull, "atomic_mech")
    page = Image.new("RGB", (480 * len(schemes), 34 + 440 * len(units)), (102, 102, 68))
    draw = ImageDraw.Draw(page)
    for c, scheme in enumerate(schemes):
        draw.text((c * 480 + 12, 10), scheme.upper(), fill="white", font_size=18)
        for r, unit in enumerate(units):
            x, y = c * 480, 34 + r * 440
            page.paste(Image.open(CACHE / f"{unit}_{scheme}_view.png").convert("RGB"), (x, y))
            small = V.icon(unit, scheme)[None]
            small.save(V.OUTPUT / f"{unit}_{scheme}_icon.png")
            big = small.resize((small.width * 2, small.height * 2), Image.LANCZOS)
            page.paste(small, (x + 12, y + 352), small)
            page.paste(big, (x + 176, y + 324), big)
            if not c:
                draw.text((10, y + 8), V.VEHICLES[unit]["label"], fill=(20, 24, 30), font_size=18)
    path = V.OUTPUT / "proposal_atomic_units.png"
    page.save(path)
    print("Wrote", path)


def verify(name):
    """Reimport each clip: it must loop, and planted feet must neither slide nor sink."""
    import bpy
    import numpy as np
    from bl_ext.user_default.io_pdx_mesh.pdx_blender import blender_import_export as pdx

    for clip, frames in CLIPS[name].items():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        pdx.import_meshfile(str(CACHE / f"{name}_source.mesh"), join_materials=False)
        pdx.import_animfile(str(CACHE / f"{name}_{clip}.anim"))
        scene = bpy.context.scene
        model, = [o for o in scene.objects if o.type == "MESH"]
        groups = {g.index: g.name for g in model.vertex_groups}
        owner = np.array([groups[v.groups[0].group] for v in model.data.vertices])
        shapes = []
        for frame in range(1, frames + 1):
            scene.frame_set(frame)
            data = model.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
            flat = np.empty(len(data.vertices) * 3)
            data.vertices.foreach_get("co", flat)
            shapes.append(flat.reshape(-1, 3))
        shapes = np.array(shapes)
        loop = np.abs(shapes[0] - shapes[-1]).max()
        travel = {b: round(float(np.linalg.norm(shapes - shapes[:1], axis=-1).max(0)[owner == b].max()), 2) for b in dict.fromkeys(owner)}
        print("BUILT", name, clip, "loop error", round(float(loop), 4), "lowest", shapes[..., 2].min().round(3), "travel", travel, "locators", [o.name for o in scene.objects if o.type == "EMPTY"])
        assert np.isfinite(shapes).all() and loop < .01, f"{name} {clip} does not loop"
        assert shapes[..., 2].min() > -.35, f"{name} {clip} sinks into the ground"


def install():
    """Copy the clips. install_camo.py installs the painted meshes."""
    import shutil
    for name, clips in CLIPS.items():
        for clip in clips:
            shutil.copyfile(CACHE / f"{name}_{clip}.anim", ROOT / f"gfx/models/units/{name}/lok_{name}_{clip}.anim")
    print("Installed clips")


if "bpy" in sys.modules or "--" in sys.argv:
    for unit in sys.argv[sys.argv.index("--") + 1:]:
        build(unit)
        verify(unit)
elif __name__ == "__main__":
    units = [a for a in sys.argv[1:] if a in ATLAS] or list(ATLAS)
    sys.path.insert(0, str(ROOT / "agent_tools"))
    import vehicle_camo as V
    if "--install" in sys.argv:
        install()
        sys.exit()
    if "sheet" in sys.argv:
        sheet()
        sys.exit()
    for unit in units:
        atlas(unit)
    run = subprocess.run([str(V.BLENDER), "-b", "--python-exit-code", "1", "-P", __file__, "--", *units], capture_output=True, text=True, errors="replace")
    print("\n".join(l for l in run.stdout.splitlines() if l.startswith("BUILT")) if not run.returncode else (run.stdout + run.stderr)[-3500:])
