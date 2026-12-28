"""Blender half of infantry_camo.py: renders each soldier from the front and the back."""
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector
from bl_ext.user_default.io_pdx_mesh.pdx_blender import blender_import_export as io

JOB = json.loads(Path(sys.argv[sys.argv.index("--") + 1]).read_text())
CACHE = Path(JOB["cache"])
for unit, spec in JOB["units"].items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    io.import_meshfile(spec["mesh"], join_materials=False)
    scene = bpy.context.scene
    models = [o for o in scene.objects if o.type == "MESH" and len(o.data.polygons) > 20]  # Not the collision box.
    for k, model in enumerate(models):
        material = bpy.data.materials.new(f"paint{k}")
        material.use_nodes = True
        tree = material.node_tree
        tree.nodes.clear()
        shader, out = tree.nodes.new("ShaderNodeBsdfDiffuse"), tree.nodes.new("ShaderNodeOutputMaterial")
        tree.links.new(shader.outputs[0], out.inputs[0])
        # Only the first part is the soldier. Others are the Loxian grenade or the pickelhaube.
        shader.inputs[0].default_value = (.05, .055, .05, 1)
        if k == 0:
            image = tree.nodes.new("ShaderNodeTexImage")
            tree.links.new(image.outputs[0], shader.inputs[0])
        elif spec["helmet"]:
            cover = tree.nodes.new("ShaderNodeTexImage")
            tree.links.new(cover.outputs[0], shader.inputs[0])
        model.data.materials.clear()
        model.data.materials.append(material)
    io.import_animfile(JOB["idle"])
    scene.frame_set(JOB.get("frame", 1))
    # The second copy below is turned round, so front and back share a picture.
    for obj in scene.objects:
        obj.hide_render = obj not in models
    graph = bpy.context.evaluated_depsgraph_get()
    shown = []
    for model in models:
        data = bpy.data.meshes.new_from_object(model.evaluated_get(graph), depsgraph=graph)
        data.transform(model.matrix_world)
        model.hide_render = True
        shown.append(data)
    points = np.vstack([[v.co for v in d.vertices] for d in shown])
    height = np.ptp(points[:, 2])
    middle = (points.min(0) + points.max(0)) / 2
    for turn, x in ((.45, -.34), (np.pi + .45, .34)):
        for data in shown:
            obj = bpy.data.objects.new("soldier", data)
            obj.rotation_euler = (0, 0, turn)
            obj.location = (x * height, 0, 0)
            scene.collection.objects.link(obj)
    camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.data.type, camera.data.ortho_scale = "ORTHO", height * 1.45
    d = Vector((0, -1, .3)).normalized()
    camera.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    camera.location = Vector((0, 0, middle[2])) + d * height * 4
    camera.data.clip_end = height * 12
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.rotation_euler = 3, (.7, -.3, -.3)
    scene.collection.objects.link(sun)
    scene.world = bpy.data.worlds.new("world")
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes["Background"]
    background.inputs[0].default_value, background.inputs[1].default_value = (.75, .8, .9, 1), .8
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.view_settings.view_transform = "Standard"

    def dress(scheme):
        image.image = bpy.data.images.load(str(CACHE / f"{unit}_{scheme}.png"))
        if spec["helmet"]:
            cover.image = bpy.data.images.load(str(CACHE / f"katzen_helmet_{scheme}.png"))

    scene.render.resolution_x, scene.render.resolution_y = 480, 400
    for scheme in spec["schemes"]:
        dress(scheme)
        scene.render.filepath = str(CACHE / f"{unit}_{scheme}_view.png")
        bpy.ops.render.render(write_still=True)
    # Close views: the head from two sides and the legs in profile, with the soldier facing the camera.
    dress(spec["schemes"][0])
    low, crown = points[:, 2].min(), points[:, 2].max()
    copies = [o for o in scene.objects if o.name.startswith("soldier")]
    for name, turn, level, size in (("front", -.55, crown - height * .12, .36), ("turned", .45, crown - height * .12, .36), ("legs", 1.45, low + height * .2, .5)):
        for k, obj in enumerate(copies):
            obj.hide_render = k >= len(shown)
            obj.location = (0, 0, 0)
            obj.rotation_euler = (0, 0, turn)
        bpy.context.view_layer.update()
        first = np.array(copies[0].matrix_world)[:3, :3]
        near = points[np.abs(points[:, 2] - level) < height * size * .3] @ first.T
        camera.data.ortho_scale = height * size * 1.2
        camera.location = Vector((np.median(near[:, 0]), 0, level)) + d * height * 4
        scene.render.filepath = str(CACHE / f"{unit}_{spec['schemes'][0]}_{name}.png")
        bpy.ops.render.render(write_still=True)
