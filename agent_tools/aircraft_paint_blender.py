"""Blender half of aircraft_paint.py.

glb SOURCE TARGET TRIANGLES LEVEL [DROP]   read a download into plain arrays, simplified and levelled if asked. LEVEL is keep, level, west (nose at -x) or
                                    south (level, nose at -y). West and south keep the materials. DROP is a pattern of object names to leave out
blimp MESH TARGET                   side view of the blimp carrier for its icon
"""
import re
import sys

import bpy
import numpy as np
from mathutils import Vector

mode, source, target, *rest = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)


def spread(points, faces):
    """Principal axes by surface area. A symmetric aircraft gives wings, hull and height."""
    e = points[faces]
    area = np.linalg.norm(np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0]), axis=1)
    centre = e.mean(1)
    middle = (centre * area[:, None]).sum(0) / area.sum()
    axes = np.linalg.eigh(((centre - middle) * area[:, None]).T @ (centre - middle))[1].T
    return centre, middle, axes


def read_glb(triangles, level, west=False, south=False, drop=""):
    bpy.ops.import_scene.gltf(filepath=source)
    p, n, uv, tri, kind, names, extra = [], [], [], [], [], [], {}
    objects = [o for o in bpy.context.scene.objects if o.type == "MESH" and not any("decal" in m.name.lower() for m in o.data.materials)
               and not (drop and re.match(drop, o.name))]
    total = sum(len(o.data.polygons) for o in objects)
    for obj in objects:
        mesh = obj.data
        turn = np.array(obj.matrix_world)
        spin, shift = turn[:3, :3], turn[:3, 3]
        if level:
            mesh.calc_loop_triangles()
            points = np.array([v.co for v in mesh.vertices]) @ spin.T + shift
            faces = np.array([t.vertices[:] for t in mesh.loop_triangles])
            centre, middle, axes = spread(points, faces)
            up = axes[0] * np.sign(axes[0][2])
            nose = axes[1] * np.sign(axes[1][0])  # The Viking's nose points to +x.
            frame = np.stack([np.cross(-nose, up), -nose, up])
            spin, shift = frame @ spin, frame @ (shift - middle)
            colours = np.empty(len(mesh.color_attributes[0].data) * 4)
            mesh.color_attributes[0].data.foreach_get("color_srgb", colours)
            first = [t.loops[0] for t in mesh.loop_triangles]
            extra = dict(old_points=(centre - middle) @ frame.T, old_colours=colours.reshape(-1, 4)[first, :3] * 255)
        if triangles:
            bpy.context.view_layer.objects.active = obj
            obj.select_set(True)
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.select_all(action="SELECT")
            bpy.ops.mesh.remove_doubles(threshold=1e-3)
            bpy.ops.object.mode_set(mode="OBJECT")
            bpy.ops.mesh.customdata_custom_splitnormals_clear()
            change = obj.modifiers.new("simplify", "DECIMATE")
            change.ratio = triangles / total
            bpy.ops.object.modifier_apply(modifier=change.name)
            mesh.shade_smooth()
            mesh.set_sharp_from_angle(angle=.7)
        names.append(f"{obj.name}/{mesh.materials[0].name if mesh.materials else ''}")
        mesh.calc_loop_triangles()
        normal_turn = np.linalg.inv(spin).T
        layer = mesh.uv_layers.active.data if mesh.uv_layers else None
        for face in mesh.loop_triangles:
            start = len(p)
            for loop, normal in zip(face.loops, face.split_normals):
                p.append(spin @ mesh.vertices[mesh.loops[loop].vertex_index].co + shift)
                n.append(normal_turn @ np.array(normal))
                uv.append((layer[loop].uv[0], 1 - layer[loop].uv[1]) if layer else (0, 0))
            tri.append((start, start + 2, start + 1))
            kind.append(len(names) - 1)
    # Installed aircraft have the nose at -z and y up. The Chinook imports with its nose at Blender's +y.
    turn = np.array([[1, 0, 0], [0, 0, 1], [0, 1, 0]] if level else [[-1, 0, 0], [0, 0, 1], [0, -1, 0]], float)
    if west:
        turn = np.array([[0, -1, 0], [0, 0, 1], [1, 0, 0]], float)
    if south:
        turn = np.array([[1, 0, 0], [0, 0, 1], [0, 1, 0]], float)
    if west or south:
        extra.update(kind=np.array(kind), names=np.array(names))
    p, n = np.array(p) @ turn.T, np.array(n) @ turn.T
    if "old_points" in extra:
        extra["old_points"] = extra["old_points"] @ turn.T
    images = [link.from_node.image for m in bpy.data.materials if m.node_tree for link in m.node_tree.links
              if link.to_socket.name == "Base Color" and link.from_node.type == "TEX_IMAGE"]
    image = next((i for i in images + list(bpy.data.images) if i and i.size[0]), None)
    if image is None:
        image = bpy.data.images.new("blank", 64, 64)
        image.generated_color = (.5, .5, .5, 1)
    image.filepath_raw = target + ".png"
    image.file_format = "PNG"
    image.save()
    length = np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    np.savez(target + ".npz", p=p, n=n / length, u0=np.array(uv), tri=np.array(tri), **extra)


def blimp():
    from bl_ext.user_default.io_pdx_mesh.pdx_blender import blender_import_export as io

    io.import_meshfile(source, join_materials=False)
    scene = bpy.context.scene
    models = [o for o in scene.objects if o.type == "MESH"]
    for obj in scene.objects:
        obj.hide_render = obj not in models
    for material in {m for o in models for m in o.data.materials}:
        tree = material.node_tree
        image = next(i.image for i in tree.nodes if i.type == "TEX_IMAGE" and i.image and "diff" in i.image.name.lower())
        tree.nodes.clear()
        shader, out, node = (tree.nodes.new(k) for k in ("ShaderNodeBsdfDiffuse", "ShaderNodeOutputMaterial", "ShaderNodeTexImage"))
        image.alpha_mode = "NONE"
        node.image = image
        tree.links.new(node.outputs[0], shader.inputs[0])
        tree.links.new(shader.outputs[0], out.inputs[0])
    points = np.vstack([np.array([o.matrix_world @ v.co for v in o.data.vertices]) for o in models])
    middle, reach = Vector((points.min(0) + points.max(0)) / 2), float(np.ptp(points, axis=0).max())
    # Seen from +x the bow points right, like every other icon.
    d = Vector((1, 0, .05)).normalized()
    camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    for obj in (camera, sun):
        scene.collection.objects.link(obj)
    scene.camera, camera.data.type, camera.data.ortho_scale, camera.data.clip_end = camera, "ORTHO", reach * 1.06, reach * 9
    camera.rotation_euler, camera.location = (-d).to_track_quat("-Z", "Y").to_euler(), middle + d * reach * 3
    sun.data.energy, sun.rotation_euler = 3, (.6, .6, 0)
    scene.world = bpy.data.worlds.new("world")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.75, .8, .9, 1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = .8
    scene.render.engine, scene.view_settings.view_transform = "BLENDER_EEVEE_NEXT", "Standard"
    scene.render.film_transparent, scene.render.resolution_x, scene.render.resolution_y = True, 1000, 700
    scene.render.filepath = target
    bpy.ops.render.render(write_still=True)


if mode == "glb":
    read_glb(int(rest[0]), rest[1] == "level", rest[1] == "west", rest[1] == "south", rest[2] if len(rest) > 2 else "")
else:
    blimp()
