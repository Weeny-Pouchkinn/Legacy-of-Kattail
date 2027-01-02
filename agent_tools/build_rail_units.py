"""Prototype map models of the trains, the armored train, the railway gun and the rail missile system.

    python agent_tools/build_rail_units.py [NAME ...]           bake, paint and render (all five by default)
    python agent_tools/build_rail_units.py --paint [NAME ...]   repaint and render again from the stored bake

Blender 4.3 (or BLENDER_EXE) drops the unwanted parts of the downloaded models, reduces them, bakes their colours, relief and
shadows into one texture each, and Pillow repaints it. Everything lands in agent_tools/output/rail_units, nothing is installed.
Models are in metres, with the front at -Y and the rails at Z = 0. The parts in the group "raise" turn around PIVOT when firing.
The sources (SOURCE_DIR, by default Downloads) are CC BY 4.0. Their authors are in MODELS.
"""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "agent_tools/output/rail_units"
SOURCES = Path(os.environ.get("SOURCE_DIR", Path.home() / "Downloads"))
BLENDER = os.environ.get("BLENDER_EXE", "C:/Program Files/Blender Foundation/Blender 4.3/blender.exe")
SIZE = 1024

# tag: what the paint sees. Each row is file, scale, shift, {tag: (test, triangles, raised when firing)}.
# 0 triangles means that the part is only baked into the texture, "skin" that a new closed shell is measured around it.
MODELS = {
    "diesel": dict(label="Diesel Train", author="aocrisan - 060 DA Diesel Locomotive", rows=[
        ("060_da_diesel_locomotive", 1, (0, 0, 0), {"body": (lambda n, m, a, b: "glass" not in m, 8000, False), "glass": (lambda n, m, a, b: "glass" in m, 300, False)})]),
    "electric": dict(label="War Austerity Train", author="fabirbige - Electric Freight Locomotive", rows=[
        ("electric_freight_locomotive", 1, (0, 0, 0), {
            "gear": (lambda n, m, a, b: b[0] < 3 and -10 < a[1] and b[1] < 10 and m.split(".")[0] in ("1", "bogey", "p1"), 3200, False),
            "body": (lambda n, m, a, b: b[0] < 3 and -10 < a[1] and b[1] < 10 and m.split(".")[0] not in ("1", "bogey", "p1", "o1"), 5600, False)})]),
    "armored": dict(label="Armored Train", author="Jesper Landin - GG-1 Prototype Locomotive", rows=[
        ("gg-1_prototype_locomotive", 21.4, (0, 0, 0), {
            "rivets": (lambda n, m, a, b: "detail" in m or "Roof_02" in m, 0, False),
            "body": (lambda n, m, a, b: m != "Front", "skin", False)})],
        skirts=True),
    "armored_wagon": dict(label="Armored Train wagon", author="Nadir Alishly - Soviet armoured train wagon with guns", rows=[
        ("soviet_armoured_train_wagon_with_guns", .0265, (0, -564.8, 0), {
            "gear": (lambda n, m, a, b: "wheel" in n, 900, False), "guns": (lambda n, m, a, b: "gun" in n, 1800, False),
            "body": (lambda n, m, a, b: "wheel" not in n and "gun" not in n, 6000, False)})]),
    "gun": dict(label="Railway Gun", author="trolosqlfod - Railway Gun Howitzer", pivot=(0, 2.7, 3.85), angle=38, rows=[
        ("railway_gun_howitzer", .35, (0, 0, 0), {"body": (lambda n, m, a, b: n == "Object_4", 6600, False), "barrel": (lambda n, m, a, b: n == "Object_6", 740, True)})]),
    "missile": dict(label="Rail Missile System", author="JacobGroneman - Desert SCUD Missile Launcher, zairiq zairiq - Train_flatcar", pivot=(0, 5.6, 2.75), angle=45, rows=[
        ("train_flatcar", 1, (0, 0, 0), {"car": (lambda n, m, a, b: n == "Object_6", 2600, False)}),
        ("desert_scud_missile_launcher", 1.636, (-4.35, 0, -.93), {
            "rocket": (lambda n, m, a, b: n == "Object_7", 1500, True), "erector": (lambda n, m, a, b: n == "Object_6", 2000, True),
            "table": (lambda n, m, a, b: n in ("Object_15", "Object_16"), 900, True),
            "boxes": (lambda n, m, a, b: n in ("Object_4", "Object_10", "Object_19"), 1800, False)})]),
}


SLIM = {"gg-1_prototype_locomotive": ("lambert19", "Bogie", "Driving", "Underside", "Front_0", "Front.")}  # Very dense sources are saved once without these materials.


# --- Blender ---------------------------------------------------------------------------

def slim(file):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(SOURCES / f"{file}.glb"))
    for o in list(bpy.data.objects):
        if o.type != "MESH":
            continue
        if any(m and m.name.startswith(SLIM[file]) for m in o.data.materials):
            bpy.data.objects.remove(o)
            continue
        o.data.transform(o.matrix_world)
        o.parent = None
        o.matrix_world.identity()
    for o in [o for o in bpy.data.objects if o.type != "MESH"]:
        bpy.data.objects.remove(o)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / f"{file}_slim.blend"), compress=True)


def bake(name):
    import bpy
    import bmesh
    import numpy as np
    from mathutils import Matrix, Vector
    bpy.ops.wm.read_factory_settings(use_empty=True)
    spec, scene = MODELS[name], bpy.context.scene
    high, low = [], []

    def join(objects, title):
        bpy.ops.object.select_all(action="DESELECT")
        for o in objects:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objects[0]
        if len(objects) > 1:
            bpy.ops.object.join()
        objects[0].name = title
        return objects[0]

    def tagged(o, tag, raised):
        layer = o.data.attributes.new("tag", "FLOAT", "POINT")
        layer.data.foreach_set("value", [(tags.index(tag) + 1) / 16] * len(o.data.vertices))
        group = o.vertex_groups.new(name="raise" if raised else "fixed")
        group.add(range(len(o.data.vertices)), 1, "REPLACE")

    def decimate(o, ratio):
        bpy.ops.object.select_all(action="DESELECT")
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        o.modifiers.new("reduce", "DECIMATE").ratio = ratio
        bpy.ops.object.modifier_apply(modifier="reduce")

    def skin(o, floor=1.3, centre=2.1, stations=96, rays=33):
        """Closed shell around a long body: each cross section is measured with rays from outside."""
        from mathutils.bvhtree import BVHTree
        tree = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get())
        first, last = -11.2, 11.2  # Behind the door fittings at both noses.
        down = np.arctan2(floor - centre, 1.5)
        angles = np.linspace(down, np.pi - down, rays)
        radius = np.full((stations, rays), np.nan)
        places = np.linspace(first, last, stations)
        for i, y in enumerate(places):
            for k, angle in enumerate(angles):
                way = Vector((np.cos(angle), 0, np.sin(angle)))
                hit = tree.ray_cast(Vector((0, y, centre)) + way * 6, -way, 5.6)[0]
                if hit:
                    radius[i, k] = (hit - Vector((0, y, centre))).length
        both = np.nanmedian(np.stack([radius, radius[:, ::-1], radius[::-1], radius[::-1, ::-1]]), axis=0)  # The body is symmetric, holes in one side are not.
        for k in range(rays):
            good = ~np.isnan(both[:, k])
            both[:, k] = np.interp(places, places[good], both[good, k])
        pad = np.pad(both, 1, mode="edge")
        both = np.median(np.stack([pad[1 + a:pad.shape[0] - 1 + a, 1:-1] for a in (-1, 0, 1)]), axis=0)
        bm = bmesh.new()
        grid = [[bm.verts.new((both[i, k] * np.cos(a), y, centre + both[i, k] * np.sin(a))) for k, a in enumerate(angles)] for i, y in enumerate(places)]
        for i in range(stations - 1):
            for k in range(rays - 1):
                bm.faces.new((grid[i][k], grid[i][k + 1], grid[i + 1][k + 1], grid[i + 1][k]))
            bm.faces.new((grid[i][0], grid[i + 1][0], grid[i + 1][-1], grid[i][-1]))
        for row in (grid[0], grid[-1]):
            bm.faces.new(row)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        mesh = bpy.data.meshes.new("shell")
        bm.to_mesh(mesh)
        bm.free()
        shell = bpy.data.objects.new("low_shell", mesh)
        scene.collection.objects.link(shell)
        decimate(shell, .8)
        return shell

    def reduce(o, goal):
        """Small loose parts go first. Reducing them would leave torn triangles and eat the share of the large panels."""
        size = len(o.data.polygons)
        if size > 400000:
            decimate(o, 400000 / size)
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=.003)
        bmesh.ops.triangulate(bm, faces=list(bm.faces))
        bm.to_mesh(o.data)
        bm.free()
        count = len(o.data.vertices)
        points = np.empty(count * 3, np.float32)
        o.data.vertices.foreach_get("co", points)
        points = points.reshape(-1, 3)
        edges = np.empty(len(o.data.edges) * 2, np.int32)
        o.data.edges.foreach_get("vertices", edges)
        edges = edges.reshape(-1, 2)
        part = np.arange(count)
        while True:
            least = np.minimum(part[edges[:, 0]], part[edges[:, 1]])
            new = part.copy()
            np.minimum.at(new, edges[:, 0], least)
            np.minimum.at(new, edges[:, 1], least)
            new = new[new]
            if (new == part).all():
                break
            part = new
        low_, high_ = np.full((count, 3), np.inf), np.full((count, 3), -np.inf)
        np.minimum.at(low_, part, points)
        np.maximum.at(high_, part, points)
        extent = np.sort((high_ - low_)[part], axis=1)
        faces = np.empty(len(o.data.polygons) * 3, np.int32)
        o.data.polygons.foreach_get("vertices", faces)
        faces = faces.reshape(-1, 3)
        keep = np.ones(count, bool)
        for limit in (.12, .2, .28, .36, .45, .55):
            if keep[faces[:, 0]].sum() < goal * 2.2:
                break
            keep = (extent[:, 2] > limit) & (extent[:, 1] > limit * .22)
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.nonzero(~keep)[0]], context="VERTS")
        bm.to_mesh(o.data)
        bm.free()
        left = len(o.data.polygons)
        if left > goal:
            decimate(o, goal / left)

    tags = sorted({t for row in spec["rows"] for t in row[3]} | {"plate", "gear"})
    for file, scale, shift, groups in spec["rows"]:
        before = set(bpy.data.objects)
        if file in SLIM:
            with bpy.data.libraries.load(str(OUT / f"{file}_slim.blend")) as (there, here):
                here.objects = there.objects
            for o in here.objects:
                scene.collection.objects.link(o)
            bpy.context.view_layer.update()
        else:
            bpy.ops.import_scene.gltf(filepath=str(SOURCES / f"{file}.glb"))
        fresh = [o for o in bpy.data.objects if o not in before]
        move = Matrix.Scale(scale, 4) @ Matrix.Translation(shift)
        found = {t: [] for t in groups}
        for o in [o for o in fresh if o.type == "MESH"]:
            p = [o.matrix_world @ Vector(c) for c in o.bound_box]
            a, b = [[f(v[k] for v in p) for k in range(3)] for f in (min, max)]
            material = o.data.materials[0].name if o.data.materials and o.data.materials[0] else ""
            tag = next((t for t, (test, _, _) in groups.items() if test(o.name.split(".")[0] if name == "missile" else o.name, material, a, b)), None)
            if tag:
                world = o.matrix_world.copy()
                o.parent = None
                o.modifiers.clear()
                if o.data.users > 1:
                    o.data = o.data.copy()
                o.data.transform(move @ world)
                if (move @ world).determinant() < 0:
                    o.data.flip_normals()
                o.matrix_world = Matrix()
                found[tag].append(o)
        for o in fresh:
            if not any(o in v for v in found.values()):
                bpy.data.objects.remove(o)
        for tag, objects in found.items():
            assert objects, tag
            o = join(objects, f"high_{tag}")
            o.vertex_groups.clear()
            if tag == "table":  # Only the launch table at the tail. The rest stood on the truck.
                bm = bmesh.new()
                bm.from_mesh(o.data)
                bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y < 5.3], context="VERTS")
                bm.to_mesh(o.data)
                bm.free()
            tagged(o, tag, groups[tag][2])
            high.append(o)
            if not groups[tag][1]:
                continue
            if groups[tag][1] == "skin":
                shell = skin(o)
                tagged(shell, tag, False)
                low.append(shell)
                print("PART", name, tag, len(shell.data.polygons))
                continue
            small = o.copy()
            small.data = o.data.copy()
            small.name = f"low_{tag}"
            scene.collection.objects.link(small)
            reduce(small, groups[tag][1])
            count = len(small.data.polygons)
            print("PART", name, tag, count)
            low.append(small)

    def plate(corners, thick):
        """A sloped steel plate, the same in both versions."""
        bm = bmesh.new()
        inner = [Vector(c) for c in corners]
        normal = (inner[1] - inner[0]).cross(inner[2] - inner[0]).normalized() * thick
        ring = [bm.verts.new(v) for v in inner], [bm.verts.new(v + normal) for v in inner]
        bm.faces.new(ring[0][::-1])
        bm.faces.new(ring[1])
        for i in range(4):
            bm.faces.new((ring[0][i], ring[0][(i + 1) % 4], ring[1][(i + 1) % 4], ring[1][i]))
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        for store in (high, low):
            mesh = bpy.data.meshes.new("plate")
            bm.to_mesh(mesh)
            o = bpy.data.objects.new("plate", mesh)
            scene.collection.objects.link(o)
            tagged(o, "plate", False)
            store.append(o)
        bm.free()

    def solid(build, tag):
        """A part made here, the same in both versions. build fills a bmesh."""
        bm = bmesh.new()
        build(bm)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        for store in (high, low):
            mesh = bpy.data.meshes.new(tag)
            bm.to_mesh(mesh)
            o = bpy.data.objects.new(tag, mesh)
            scene.collection.objects.link(o)
            tagged(o, tag, False)
            store.append(o)
        bm.free()

    def hull(points):
        def build(bm):
            for q in points:
                bm.verts.new(q)
            bmesh.ops.convex_hull(bm, input=list(bm.verts))
        return build

    if spec.get("skirts"):
        for side in (-1, 1):
            for a, b in ((-11.0, -6.7), (-6.6, -2.25), (-2.15, 2.15), (2.25, 6.6), (6.7, 11.0)):
                solid(hull([(side * x, y, z) for y in (a, b) for x, z in ((1.50, 1.62), (1.60, 1.62), (1.66, .42), (1.76, .42))]), "plate")
        solid(hull([(x, y, z) for x in (-1.1, 1.1) for y in (-11.3, 11.3) for z in (.7, 1.32)]), "gear")
        for y in (-10.1, -8.0, -5.7, -3.7, -1.7, 1.7, 3.7, 5.7, 8.0, 10.1):
            r = .46 if abs(y) > 7 else .62
            for side in (-1, 1):
                turn = Matrix.Translation((side * 1.2, y, r)) @ Matrix.Rotation(np.pi / 2, 4, "Y")
                solid(lambda bm: bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=r, radius2=r, depth=.16, matrix=turn), "gear")
        for end in (-1, 1):  # Ploughs and couplers.
            solid(hull([(x, end * y, z) for x in (-1.6, 1.6) for y, z in ((11.25, 1.5), (11.75, 1.5), (11.4, .25), (12.25, .25))] +
                       [(0, end * 12.75, .25), (0, end * 12.1, 1.45)]), "plate")
            solid(hull([(x, end * y, z) for x in (-.16, .16) for y in (11.9, 12.9) for z in (.85, 1.15)]), "gear")
    if name == "missile":
        for y0, y1, z0, z1, w in ((-4.1, -1.7, 1.15, 2.05, 1.25), (-6.9, -4.9, 1.15, 2.1, 1.35), (.6, 5.0, 1.15, 1.5, 1.35)):
            for s in (-1, 1):  # Plinths on the deck under the saddles, and a control cabin at the front.
                plate([(s * w, y0, z0), (s * w, y1, z0), (s * w, y1, z1), (s * w, y0, z1)], .06)
            plate([(-w, y0, z1), (w, y0, z1), (w, y1, z1), (-w, y1, z1)], .06)
            for y in (y0, y1):
                plate([(-w, y, z0), (w, y, z0), (w, y, z1), (-w, y, z1)], .06)

    low = join(low, "unit")
    low.data.materials.clear()
    bpy.ops.object.shade_smooth_by_angle(angle=.6)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    for layer in list(low.data.uv_layers)[::-1]:
        low.data.uv_layers.remove(layer)
    low.data.uv_layers.new(name="atlas")
    bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.0015)
    bpy.ops.object.mode_set(mode="OBJECT")
    ground = min(v.co.z for v in low.data.vertices)
    for o in [low, *high]:
        o.data.transform(Matrix.Translation((0, 0, -ground)))

    target = bpy.data.materials.new("atlas")
    target.use_nodes = True
    low.data.materials.append(target)
    for f in low.data.polygons:
        f.material_index = 0
    node = target.node_tree.nodes.new("ShaderNodeTexImage")
    target.node_tree.nodes.active = node
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.use_denoising = False
    scene.render.threads_mode, scene.render.threads = "FIXED", max(2, (os.cpu_count() or 4) // int(os.environ.get("RAIL_JOBS", 4)))
    world = scene.world = bpy.data.worlds.new("w")
    world.light_settings.distance = 1.6

    materials = {m for o in high for m in o.data.materials if m}
    plain = bpy.data.materials.new("plain")
    plain.use_nodes = True
    for o in high:
        if not o.data.materials:
            o.data.materials.append(plain)
    materials.add(plain)

    def emit(kind):
        for m in materials:
            m.use_nodes = True
            tree = m.node_tree
            out = next((n for n in tree.nodes if n.type == "OUTPUT_MATERIAL"), None) or tree.nodes.new("ShaderNodeOutputMaterial")
            light = tree.nodes.get("bake") or tree.nodes.new("ShaderNodeEmission")
            light.name = "bake"
            if kind == "colour":
                shader = next((n for n in tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
                entry = shader.inputs["Base Color"] if shader else None
                if entry and entry.is_linked:
                    tree.links.new(entry.links[0].from_socket, light.inputs[0])
                else:
                    light.inputs[0].default_value = entry.default_value if entry else (.5, .5, .5, 1)
            else:
                reader = tree.nodes.new("ShaderNodeAttribute")
                reader.attribute_name = "tag"
                tree.links.new(reader.outputs["Fac"], light.inputs[0])
            tree.links.new(light.outputs[0], out.inputs[0])

    store = {}

    def run(key, kind, samples, colour="Non-Color", own=False):
        image = bpy.data.images.new(key, SIZE, SIZE, float_buffer=True)
        image.colorspace_settings.name = colour
        node.image = image
        scene.cycles.samples = samples
        bpy.ops.object.select_all(action="DESELECT")
        if not own:
            for o in high:
                o.select_set(True)
        for o in high:
            o.hide_render = own
        low.select_set(True)
        bpy.context.view_layer.objects.active = low
        bpy.ops.object.bake(type=kind, use_selected_to_active=not own, cage_extrusion=.09, max_ray_distance=.25, margin=6, use_clear=True)
        data = np.empty(SIZE * SIZE * 4, np.float32)
        image.pixels.foreach_get(data)
        store[key] = data.reshape(SIZE, SIZE, 4)[::-1].copy()

    emit("colour")
    run("colour", "EMIT", 1)
    run("normal", "NORMAL", 1)
    emit("tag")
    run("tag", "EMIT", 1)
    run("ao", "AO", 24, own=True)
    tree = target.node_tree
    place, light = tree.nodes.new("ShaderNodeNewGeometry"), tree.nodes.new("ShaderNodeEmission")
    lift = tree.nodes.new("ShaderNodeVectorMath")
    lift.operation = "ADD"
    lift.inputs[1].default_value = (50, 50, 50)
    tree.links.new(place.outputs["Position"], lift.inputs[0])
    tree.links.new(lift.outputs[0], light.inputs[0])
    tree.links.new(light.outputs[0], next(n for n in tree.nodes if n.type == "OUTPUT_MATERIAL").inputs[0])
    run("place", "EMIT", 1, own=True)
    np.savez_compressed(OUT / f"{name}_bake.npz", tags=tags, **{k: v[..., :3].astype(np.float32 if k == "place" else np.float16) for k, v in store.items()})
    for o in high:
        bpy.data.objects.remove(o)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    print("TOTAL", name, len(low.data.polygons), "size", [round(d, 2) for d in low.dimensions])
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / f"{name}.blend"), compress=True)


def render(name):
    import math
    import bpy
    from mathutils import Matrix, Vector
    bpy.ops.wm.open_mainfile(filepath=str(OUT / f"{name}.blend"))
    spec, scene, unit = MODELS[name], bpy.context.scene, bpy.data.objects["unit"]
    tree = unit.data.materials[0].node_tree
    tree.nodes.clear()
    out, shader = tree.nodes.new("ShaderNodeOutputMaterial"), tree.nodes.new("ShaderNodeBsdfPrincipled")
    shader.inputs["Roughness"].default_value = .62
    shader.inputs["Metallic"].default_value = .1
    tree.links.new(shader.outputs[0], out.inputs[0])
    for file, space in (("diffuse", "sRGB"), ("normal", "Non-Color")):
        node = tree.nodes.new("ShaderNodeTexImage")
        node.image = bpy.data.images.load(str(OUT / f"{name}_{file}.png"), check_existing=False)
        node.image.colorspace_settings.name = space
        if file == "diffuse":
            tree.links.new(node.outputs[0], shader.inputs["Base Color"])
        else:
            bump = tree.nodes.new("ShaderNodeNormalMap")
            tree.links.new(node.outputs[0], bump.inputs["Color"])
            tree.links.new(bump.outputs[0], shader.inputs["Normal"])
    unit.data.materials[0].use_backface_culling = True
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = 24
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    scene.world = bpy.data.worlds.new("sky")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.75, .8, .9, 1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = .75
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.angle = 3.4, .05
    scene.collection.objects.link(sun)
    camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.data.type = "ORTHO"
    camera.data.clip_end = 1000

    def shot(tag, view, width, height):
        points = [v.co for v in unit.data.vertices]
        view = Vector(view).normalized()
        turn = view.to_track_quat("Z", "Y")
        flat = [turn.inverted() @ p for p in points]
        lo, hi = [[f(p[k] for p in flat) for k in range(3)] for f in (min, max)]
        camera.rotation_euler = turn.to_euler()
        camera.location = turn @ Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, hi[2] + 30))
        camera.data.ortho_scale = max(hi[0] - lo[0], (hi[1] - lo[1]) * width / height) * 1.04
        sun.rotation_euler = (view + Vector((-.9 * view.y - .2, .9 * view.x - .2, .9))).to_track_quat("Z", "Y").to_euler()
        scene.render.resolution_x, scene.render.resolution_y = width, height
        scene.render.filepath = str(OUT / f"{name}_{tag}.png")
        bpy.ops.render.render(write_still=True)

    shot("side", (-1, 0, .05), 1100, 360)
    shot("front", (-.75, -.72, .42), 1100, 520)
    shot("back", (.8, .5, .7), 1100, 520)
    if "pivot" in spec:
        group = unit.vertex_groups["raise"].index
        pivot = Vector(spec["pivot"])
        turn = Matrix.Translation(pivot) @ Matrix.Rotation(-math.radians(spec["angle"]), 4, "X") @ Matrix.Translation(-pivot)
        for v in unit.data.vertices:
            if any(g.group == group and g.weight > .5 for g in v.groups):
                v.co = turn @ v.co
        shot("fire", (-.85, -.55, .3), 1100, 800)


# --- paint -----------------------------------------------------------------------------

def paint(name):
    import numpy as np
    from PIL import Image
    from scipy.ndimage import gaussian_filter
    store = np.load(OUT / f"{name}_bake.npz")
    tags = list(store["tags"])
    linear = store["colour"].astype(np.float32).clip(0, 1)
    source = np.where(linear < .0031308, linear * 12.92, 1.055 * linear ** (1 / 2.4) - .055) * 255
    p = store["place"] - 50
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    tag = (store["tag"][..., 0].astype(np.float32) * 16).round().astype(int) - 1
    is_ = lambda *names: np.isin(tag, [tags.index(n) for n in names if n in tags])
    light = source.mean(-1)
    grain = (light / np.maximum(gaussian_filter(light, 24), 6)).clip(.55, 1.04 if name == "missile" else 1.45)  # Lettering on the flatcar is brighter than the paint.
    ao = store["ao"][..., 0].astype(np.float32).clip(0, 1)
    rng = np.random.default_rng(7)

    def noise(size, seed):
        r, total = np.random.default_rng(seed), 0
        for k in range(14):
            d = r.normal(size=3)
            total = total + np.sin(p @ (d / np.linalg.norm(d)) * 6.283 / (size * r.uniform(.7, 1.5)) + r.uniform(0, 6.283))
        return total / 14 ** .5

    image = np.zeros((SIZE, SIZE, 3), np.float32)

    def coat(where, colour, detail=.6):
        image[where] = (np.array(colour, np.float32) * (1 + (grain[..., None] - 1) * detail))[where]

    def camo(where, detail=.5):
        coat(where, (92, 98, 70), detail)
        coat(where & (noise(5.2, 3) > .55), (88, 74, 56), detail)
        coat(where & (noise(4.3, 11) > .8), (58, 70, 50), detail)

    metal, dark = (70, 70, 70), (46, 44, 43)
    if name == "diesel":
        coat(tag >= -1, (64, 84, 66), .9)
        coat(z > 3.62, (74, 76, 76), .8)
        flat = (z > 1.9) & (z < 2.68)  # The source has company lettering here.
        coat(flat, (64, 84, 66), 0)
        coat((z > 1.98) & (z < 2.34), (206, 190, 146), 0)
        coat(z < 1.3, dark, .8)
        coat((z > 1.3) & (z < 1.42), (150, 48, 38), .2)
        coat(is_("glass"), (58, 76, 88), 0)
    elif name == "electric":
        grey = light[..., None]
        image[:] = grey + (source - grey) * .8
        coat(is_("gear") | (z < 1.25), dark, .5)
        front = (y < -7.2) & (source[..., 0] > source[..., 2] * 1.25) & (light > 60)
        coat(front, (196, 186, 160), .2)
        coat((y < -7.5) & (abs(x) < 1.15) & (z > 1.95) & (z < 2.95), (112, 148, 184), 0)  # Emblem and number.
        side = abs(x) > 1.35
        for place, height in (((-6.2, -5.1), (3.15, 3.65)), ((-6.5, -4.7), (1.8, 2.3))):  # The same on the sides, covered with the paint beside them.
            for low in np.arange(*height, .05):  # In thin strips, so that the stripes go on.
                band = side & (z > low) & (z <= low + .05) & (tag >= 0)
                beside = band & (y > place[1] + .1) & (y < place[1] + 1.2)
                if beside.any():
                    image[band & (y > place[0]) & (y < place[1])] = np.median(image[beside], axis=0)
    elif name in ("armored", "armored_wagon"):
        camo(is_("body", "plate", "rivets"), .55 if name == "armored" else .35)
        coat(is_("gear"), dark, .7)
        coat(is_("guns"), metal, .3)
        if name == "armored":
            camo((abs(y) > 11.05) & (z > 1.3) & ~is_("plate"), 0)  # The flat noses, where the bake finds no surface.
            violet = is_("body") & (source[..., 0] > source[..., 1] * 1.3) & (source[..., 2] > source[..., 1] * 1.3)
            coat(violet, (48, 52, 52), 0)
            skirt = is_("plate")
            coat(skirt, (76, 79, 79), 0)
            image[skirt & (abs((abs(y) % 1.1) - .55) < .03) & (abs((z % .5) - .25) < .06)] = (40, 41, 42)  # Bolts.
            slit = is_("body") & (abs(x) > .9) & (abs(abs(y) - 4.9) < .62) & (z > 2.72) & (z < 2.98)
            port = is_("body") & (abs(x) > .9) & (abs(y) < 3.1) & (abs((abs(y) % 1.5) - .75) < .24) & (z > 2.5) & (z < 2.68)
            lamp = (abs(y) > 11.05) & (x ** 2 + (z - 3.05) ** 2 < .2 ** 2)
            rim = (abs(y) > 11.05) & (x ** 2 + (z - 3.05) ** 2 < .29 ** 2)
            grille = (abs(y) > 11.05) & (abs(x) < .75) & (z > 1.75) & (z < 2.45)
            coat(slit | port | rim, (34, 38, 42), 0)
            coat(grille, (58, 60, 60), 0)
            image[grille & (z % .14 < .06)] = (30, 31, 32)
            coat(lamp, (226, 210, 92), 0)
            trim = slit | port | rim | grille
    elif name == "gun":
        coat(is_("body"), (88, 94, 80), 0)
        coat(is_("body") & (z < 1.75), dark, 0)
        coat(is_("barrel"), (78, 84, 74), 0)
        coat(is_("barrel") & (y < -12.9), metal, 0)
    elif name == "missile":
        coat(is_("car"), (70, 66, 58), .8)
        coat(is_("car") & (z < .95), dark, .8)
        coat(is_("plate", "boxes", "table"), (90, 96, 70), .5)
        coat(is_("erector"), (74, 78, 66), .5)
        coat(is_("rocket"), (214, 212, 202), .35)
        coat(is_("rocket") & (y < -4.25), (96, 98, 97), .2)
        coat(is_("rocket") & (((y > -2.9) & (y < -2.55)) | ((y > 2.6) & (y < 2.95))), (40, 42, 44), .2)
    # For rail_camo.py: the livery without shadows, a neutral version whose relief survives under any paint, and where camouflage goes.
    relief = .62 + .38 * store["normal"][..., 2].astype(np.float32).clip(.5, 1) * 2 - .38
    bare = is_("gear", "guns", "glass", "rocket", "erector")
    if name == "diesel":
        bare |= z < 1.3
    elif name == "electric":
        plain = np.ptp(source, axis=-1) < 24
        bare |= (z < 1.25) | (z > 3.98) | (light < 62) | (plain & (light < 112)) | (plain & (light < 165) & (y < -6.9) & (z > 2.75))
    elif name == "armored":
        bare |= is_("plate") | trim
    elif name == "armored_wagon":
        bare |= z < .95
        image[is_("body") & (z < .95)] = (62, 64, 64)
    elif name == "gun":
        sleeve = is_("barrel") & ((y < -12.9) | (abs(y + 6.2) < .22) | (abs(y + 9.4) < .16))
        image[sleeve] = metal
        bare |= (is_("body") & (z < 1.75)) | sleeve
    elif name == "missile":
        bare |= is_("car") & (z < .95)
    grey = np.where((z > 1.3) & (z < 2.9), 1, grain.clip(.6, 1.06)) if name == "diesel" else grain
    grey = (90 * (1 + (grey - 1) * .6) * relief)[..., None]
    for kind, pixels in (("livery", image * relief[..., None]), ("neutral", np.where(bare[..., None], image * relief[..., None], grey))):
        Image.fromarray(pixels.clip(0, 255).astype(np.uint8)).save(OUT / f"{name}_{kind}.png")
    Image.fromarray((~bare * 255).astype(np.uint8)).save(OUT / f"{name}_mask.png")
    dust = noise(1.6, 5) * .018
    image *= (.5 + .5 * ao ** 1.15)[..., None] * (1 + dust)[..., None]
    Image.fromarray(image.clip(0, 255).astype(np.uint8)).save(OUT / f"{name}_diffuse.png")
    Image.fromarray((store["normal"].astype(np.float32).clip(0, 1) * 255).astype(np.uint8)).save(OUT / f"{name}_normal.png")


def sheet():
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype("arialbd.ttf", 26)
    names = [n for n in MODELS if (OUT / f"{n}_side.png").exists()]
    page = Image.new("RGB", (1680, len(names) * 400), (122, 130, 112))
    draw = ImageDraw.Draw(page)
    for row, name in enumerate(names):
        views = [OUT / f"{name}_{t}.png" for t in ("side", "front", "fire" if "pivot" in MODELS[name] else "back")]
        for column, path in enumerate(views):
            picture = Image.open(path).convert("RGBA")
            picture.thumbnail((550, 345))
            page.paste(picture, (column * 560 + (560 - picture.width) // 2, row * 400 + 45 + (350 - picture.height) // 2), picture)
        draw.text((14, row * 400 + 8), MODELS[name]["label"], fill="white", font=font)
    page.save(OUT / "prototypes.png")


def blender(task, name):
    run = subprocess.run([BLENDER, "-b", "--python-exit-code", "1", "-P", __file__, "--", task, name], capture_output=True, text=True, errors="replace")
    lines = [l for l in run.stdout.splitlines() if l.startswith(("PART", "TOTAL"))]
    return "\n".join(lines) if not run.returncode else f"{task} {name} FAILED\n" + (run.stdout + run.stderr)[-2500:]


def one(name, again):
    for file, *_ in MODELS[name]["rows"]:
        if file in SLIM and not (OUT / f"{file}_slim.blend").exists():
            blender("slim", file)
    log = "" if again else blender("bake", name)
    if "FAILED" in log:
        return log
    paint(name)
    return log + blender("render", name)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    again = "--paint" in sys.argv
    names = [a for a in sys.argv[1:] if not a.startswith("--")] or list(MODELS)
    wrong = [a for a in sys.argv[1:] if a not in MODELS and a != "--paint"]
    if wrong:  # Anything unknown used to rebuild every model.
        raise SystemExit(f"Unknown {wrong}. Use --paint and the names {list(MODELS)}")
    with ThreadPoolExecutor(3) as pool:
        for log in pool.map(lambda n: one(n, again), names):
            print(log)
    sheet()


if __name__ == "__main__" and "--" in sys.argv:
    {"slim": slim, "bake": bake, "render": render}[sys.argv[-2]](sys.argv[-1])
elif __name__ == "__main__":
    main()
