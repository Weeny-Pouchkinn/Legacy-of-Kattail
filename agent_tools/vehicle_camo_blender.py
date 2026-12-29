"""Blender half of vehicle_camo.py: unwraps geometry, bakes occlusion and renders previews."""
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

JOB = json.loads(Path(sys.argv[sys.argv.index("--") + 1]).read_text())
CACHE = Path(JOB["cache"])


def unwrap(vehicle):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    store = np.load(CACHE / f"{vehicle}_geometry.npz")
    p, tri, faces = store["p"], store["tri"], store["weld"].copy()
    points = np.zeros((faces.max() + 1, 3))
    points[faces.ravel()] = p[tri.ravel()]
    # Blender drops duplicate and collapsed faces, so give those their own vertices.
    order = np.sort(faces, axis=1)
    _, first = np.unique(order, axis=0, return_index=True)
    odd = np.ones(len(faces), bool)
    odd[first] = False
    odd |= (order[:, 0] == order[:, 1]) | (order[:, 1] == order[:, 2])
    extra = np.arange(odd.sum() * 3).reshape(-1, 3) + len(points)
    points = np.vstack([points, p[tri[odd]].reshape(-1, 3)])
    faces[odd] = extra
    mesh = bpy.data.meshes.new(vehicle)
    mesh.from_pydata(points.tolist(), [], faces.tolist())
    obj = bpy.data.objects.new(vehicle, mesh)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    layer = mesh.uv_layers.new(name="uv")
    assert len(mesh.polygons) == len(tri)
    if store["unwrap"]:
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.0012, margin_method="ADD", area_weight=.3,
                                 correct_aspect=False, scale_to_bounds=False)
        bpy.ops.object.mode_set(mode="OBJECT")
        layer = mesh.uv_layers.active
        flat = np.empty(len(mesh.loops) * 2, np.float32)
        layer.data.foreach_get("uv", flat)
        corners = np.empty(len(mesh.loops), np.int32)
        mesh.loops.foreach_get("vertex_index", corners)
        assert (corners.reshape(-1, 3) == faces).all(), "Blender changed the triangle order"
        uv = flat.reshape(-1, 3, 2)
        uv[..., 1] = 1 - uv[..., 1]
    else:
        uv = store["uv"].astype(np.float32)
        flipped = uv.copy()
        flipped[..., 1] = 1 - flipped[..., 1]
        layer.data.foreach_set("uv", flipped.ravel())
    np.save(CACHE / f"{vehicle}_uv.npy", uv)

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 12
    scene.world = bpy.data.worlds.new("world")
    scene.world.light_settings.distance = float(np.ptp(p, axis=0).max()) * .06
    image = bpy.data.images.new("ao", 1024, 1024)
    material = bpy.data.materials.new("ao")
    material.use_nodes = True
    node = material.node_tree.nodes.new("ShaderNodeTexImage")
    node.image = image
    material.node_tree.nodes.active = node
    mesh.materials.append(material)
    bpy.ops.object.bake(type="AO", margin=2)
    image.filepath_raw = str(CACHE / f"{vehicle}_ao.png")
    image.file_format = "PNG"
    image.save()


def importer():
    """The mesh add-on with settings of its own, so another Blender running at the same time cannot garble them."""
    import tempfile
    import types
    name = "bl_ext.user_default.io_pdx_mesh.external.appdirs"
    if name not in sys.modules or not getattr(sys.modules[name], "lok", False):
        stub, folder = types.ModuleType("appdirs"), tempfile.mkdtemp(prefix="lok_pdx_")
        stub.user_data_dir, stub.lok = lambda *_, **__: folder + "/settings", True
        sys.modules[name] = stub
    from bl_ext.user_default.io_pdx_mesh.pdx_blender import blender_import_export as io
    return io


def render(vehicle, spec):
    io = importer()

    bpy.ops.wm.read_factory_settings(use_empty=True)
    # Plain names keep the importer from looking for textures that are not exported yet.
    io.import_meshfile(spec["mesh"], join_materials=False)
    scene = bpy.context.scene
    models = [o for o in scene.objects if o.type == "MESH"]
    material = bpy.data.materials.new("paint")
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.clear()
    shader, out, image = (tree.nodes.new(k) for k in ("ShaderNodeBsdfDiffuse", "ShaderNodeOutputMaterial", "ShaderNodeTexImage"))
    tree.links.new(image.outputs[0], shader.inputs[0])
    tree.links.new(shader.outputs[0], out.inputs[0])
    for model in models:
        model.data.materials.clear()
        model.data.materials.append(material)
    if spec["idle"]:
        io.import_animfile(spec["idle"])
        scene.frame_set(1)
    if spec.get("pose"):  # Turn one bone about a point, such as a gun raised for its icon.
        bone, pivot, degrees, (reach, low) = spec["pose"]
        for model in models:  # Parts on the centre line above low turn too, such as the recoil cradle.
            for vertex in model.data.vertices:
                if abs(vertex.co.x) < reach and vertex.co.z > low:
                    for group in model.vertex_groups:
                        group.remove([vertex.index])
                    model.vertex_groups[bone].add([vertex.index], 1, "REPLACE")
        rig = next(o for o in scene.objects if o.type == "ARMATURE")
        move = Matrix.Translation(pivot) @ Matrix.Rotation(np.radians(degrees), 4, "X") @ Matrix.Translation(-Vector(pivot))
        rig.animation_data_clear()  # Otherwise the clip sets the bone again.
        rig.pose.bones[bone].matrix = rig.matrix_world.inverted() @ move @ rig.matrix_world @ rig.pose.bones[bone].matrix
        bpy.context.view_layer.update()
    for obj in scene.objects:
        obj.hide_render = obj not in models
    graph = bpy.context.evaluated_depsgraph_get()
    points = []
    for model in models:
        shape = model.evaluated_get(graph)
        data = shape.to_mesh()
        flat = np.empty(len(data.vertices) * 3, np.float32)
        data.vertices.foreach_get("co", flat)
        world = np.array(shape.matrix_world)
        points.append(flat.reshape(-1, 3) @ world[:3, :3].T + world[:3, 3])
    points = np.vstack(points)
    camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.data.type = "ORTHO"
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3
    scene.collection.objects.link(sun)
    scene.world = bpy.data.worlds.new("world")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.75, .8, .9, 1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = .8
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.view_settings.view_transform = "Standard"
    for name, direction, (w, h), light in (("view", (-1, -1, .6), (480, 320), (.7, -.3, -.5)),
                                          ("icon", spec["view"], (1000, 700), (.6, -.6, 0)),
                                          *([("below", (-1, -1, -.6), (480, 320), (2.2, -.3, -.5))] if spec.get("below") else [])):
        d = Vector(direction).normalized()
        turn = (-d).to_track_quat("-Z", "Y")
        axes = np.array(turn.to_matrix())
        flat = points @ axes
        lo, hi = flat.min(0), flat.max(0)
        centre = axes @ ((lo + hi) / 2)
        reach = float(np.ptp(points, axis=0).max())
        camera.rotation_euler = turn.to_euler()
        camera.location = Vector(centre) + d * reach * 3
        camera.data.clip_end = reach * 9
        camera.data.ortho_scale = max(hi[0] - lo[0], (hi[1] - lo[1]) * w / h) * 1.06
        sun.rotation_euler = light
        scene.render.resolution_x, scene.render.resolution_y = w, h
        scene.render.film_transparent = name == "icon"
        for scheme in JOB["schemes"]:
            image.image = bpy.data.images.load(str(CACHE / f"{vehicle}_{scheme}.png"))
            scene.render.filepath = str(CACHE / f"{vehicle}_{scheme}_{name}.png")
            glow = CACHE / f"{vehicle}_{scheme}_glow.png"
            if not glow.exists():
                bpy.ops.render.render(write_still=True)
                continue
            # Lamps show their own colour. Night turns the lights down and leaves only that.
            lit, blend, mask = (tree.nodes.new(k) for k in ("ShaderNodeEmission", "ShaderNodeMixShader", "ShaderNodeTexImage"))
            mask.image = bpy.data.images.load(str(glow))
            mask.image.colorspace_settings.name = "Non-Color"
            amount = tree.nodes.new("ShaderNodeMath")
            amount.operation = "MULTIPLY"
            for a, b in ((image.outputs[0], lit.inputs[0]), (mask.outputs[0], amount.inputs[0]), (amount.outputs[0], blend.inputs[0]),
                         (shader.outputs[0], blend.inputs[1]), (lit.outputs[0], blend.inputs[2]), (blend.outputs[0], out.inputs[0])):
                tree.links.new(a, b)
            amount.inputs[1].default_value = 0  # The game does not light them by day.
            bpy.ops.render.render(write_still=True)
            if name == "view":
                world = scene.world.node_tree.nodes["Background"].inputs[1]
                amount.inputs[1].default_value, sun.data.energy, world.default_value = 1, .25, .06
                scene.render.filepath = str(CACHE / f"{vehicle}_{scheme}_night.png")
                bpy.ops.render.render(write_still=True)
                sun.data.energy, world.default_value = 3, .8
            tree.links.new(shader.outputs[0], out.inputs[0])


for name in JOB["vehicles"]:
    if JOB["task"] == "unwrap":
        unwrap(name)
    else:
        render(name, JOB["vehicles"][name])
