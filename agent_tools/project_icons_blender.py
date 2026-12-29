"""Blender half of project_icons.py: saves each model's triangles in its idle pose.

Game axes: x to the side, y up, z ahead. Every triangle keeps its object number, so parts can be hidden.
"""
import json
import sys
from pathlib import Path

import bpy
import numpy as np

for job in json.loads(Path(sys.argv[-1]).read_text()):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if job["mesh"].endswith(".glb"):
        bpy.ops.import_scene.gltf(filepath=job["mesh"])
    else:
        from bl_ext.user_default.io_pdx_mesh.pdx_blender import blender_import_export as io
        io.import_meshfile(job["mesh"], join_materials=False)
        if job.get("idle"):
            io.import_animfile(job["idle"])
            bpy.context.scene.frame_set(1)
    graph = bpy.context.evaluated_depsgraph_get()
    corners, part, bones, names = [], [], [], []
    for model in [o for o in bpy.context.scene.objects if o.type == "MESH"]:
        shape = model.evaluated_get(graph)
        data = shape.to_mesh()
        world = np.array(shape.matrix_world)
        points = np.array([v.co for v in data.vertices]) @ world[:3, :3].T + world[:3, 3]
        groups = [g.name for g in model.vertex_groups]
        owner = [groups[max(v.groups, key=lambda g: g.weight).group] if v.groups else "" for v in model.data.vertices]
        data.calc_loop_triangles()
        for t in data.loop_triangles:
            corners.append(points[list(t.vertices)])
            part.append(len(names))
            bones.append(owner[t.vertices[0]] if len(owner) == len(points) else "")
        names.append(model.name + "|" + ",".join(m.name for m in model.data.materials if m))
    tri = np.array(corners, np.float32)
    tri = np.stack([tri[..., 0], tri[..., 2], -tri[..., 1]], -1)
    np.savez_compressed(job["out"], tri=tri, part=np.array(part), names=np.array(names), bone=np.array(bones))
    print("POSED", job["name"], len(corners), names[:8], sorted(set(bones))[:40])
