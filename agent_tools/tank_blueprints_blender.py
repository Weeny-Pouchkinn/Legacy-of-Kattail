"""Blender half of tank_blueprints.py: saves each vehicle's triangles in its idle pose."""
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from bl_ext.user_default.io_pdx_mesh.pdx_blender import blender_import_export as io

for job in json.loads(Path(sys.argv[-1]).read_text()):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    io.import_meshfile(job["mesh"], join_materials=False)
    scene = bpy.context.scene
    if job["idle"]:
        io.import_animfile(job["idle"])
        scene.frame_set(1)
    graph = bpy.context.evaluated_depsgraph_get()
    corners, bones, names = [], [], []
    for model in [o for o in scene.objects if o.type == "MESH"]:
        shape = model.evaluated_get(graph)
        data = shape.to_mesh()
        world = np.array(shape.matrix_world)
        points = np.array([v.co for v in data.vertices]) @ world[:3, :3].T + world[:3, 3]
        groups = [g.name for g in model.vertex_groups]
        owner = [groups[max(v.groups, key=lambda g: g.weight).group] if v.groups else "" for v in model.data.vertices]
        data.calc_loop_triangles()
        for t in data.loop_triangles:
            corners.append(points[list(t.vertices)])
            bones.append(owner[t.vertices[0]])
    np.savez(job["out"], tri=np.array(corners, np.float32), bone=np.array(bones))
    used, count = np.unique(bones, return_counts=True)
    print("POSED", job["name"], len(corners), dict(zip(used.tolist(), count.tolist())))
