"""Run with Blender 4.3 -b --python-exit-code 1 -P agent_tools/check_vehicle_models.py.

Checks the mod's vehicle model registrations against installed files. Requires
io_pdx_mesh and a local game installation. Set HOI4_ROOT for other Steam paths.
"""
import os
import re
from pathlib import Path

import bpy
import numpy as np
from bl_ext.user_default.io_pdx_mesh.pdx_blender import blender_import_export as io


ROOT = Path(__file__).resolve().parents[1]
GAME = Path(os.environ.get("HOI4_ROOT", "C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV"))
MODELS = ROOT / "gfx/models/units"


def animation_files():
    files = {}
    for folder in ("planes", "tanks", "modern"):
        for base in (GAME / "gfx/models/units", MODELS):
            for asset in (base / folder).glob("*.asset"):
                text = asset.read_text(encoding="utf-8-sig", errors="replace")
                for name, filename in re.findall(r'animation\s*=\s*\{\s*name\s*=\s*"([^"]+)"\s+file\s*=\s*"([^"]+)"', text):
                    local = MODELS / folder / filename
                    files[name] = local if local.exists() else asset.parent / filename
    return files


def pose(rig, frame):
    bpy.context.scene.frame_set(frame)
    return np.array([np.array(bone.matrix) for bone in rig.pose.bones])


def check_closed_surface(model):
    """Weld exported UV and normal seams for topology checks only."""
    vertices = np.array([v.co[:] for v in model.data.vertices])
    assert np.isfinite(vertices).all()
    _, index = np.unique(vertices.round(5), axis=0, return_inverse=True)
    faces = index.ravel()[np.array([t.vertices[:] for t in model.data.loop_triangles])]
    assert len(np.unique(np.sort(faces, axis=1), axis=0)) == len(faces), "Duplicate faces"
    edges = faces[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)
    assert np.all(edges[:, 0] != edges[:, 1]), "Collapsed edge"
    _, counts = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
    assert np.all(counts == 2), "Open or non-manifold edge"


def check_attachments(model):
    """Connect UV-split faces through shared positions and contacting solids."""
    from mathutils.bvhtree import BVHTree

    mesh = model.data
    tree = BVHTree.FromPolygons(
        [v.co for v in mesh.vertices], [p.vertices[:] for p in mesh.polygons],
        all_triangles=True, epsilon=0.0003,
    )
    neighbors = [set() for _ in mesh.polygons]
    for a, b in tree.overlap(tree):
        neighbors[a].add(b)
        neighbors[b].add(a)
    owner = {}
    for face in mesh.polygons:
        for index in face.vertices:
            key = tuple(round(v, 5) for v in mesh.vertices[index].co)
            other = owner.setdefault(key, face.index)
            neighbors[other].add(face.index)
            neighbors[face.index].add(other)
    seen = {0}
    pending = [0]
    while pending:
        for index in neighbors[pending.pop()] - seen:
            seen.add(index)
            pending.append(index)
    assert len(seen) == len(neighbors), f"{len(neighbors) - len(seen)} disconnected triangles"


def validate(mesh, animations):
    for clip in animations or [None]:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        io.import_meshfile(str(mesh), join_materials=False)
        objects = bpy.context.scene.objects
        model, = [obj for obj in objects if obj.type == "MESH"]
        assert all(len(v.groups) == 1 for v in model.data.vertices), mesh
        if mesh.name in ("generic_tank_light.mesh", "generic_tank_medium.mesh"):
            check_closed_surface(model)
        if mesh.name in ("generic_tank_medium.mesh", "assault_mech.mesh", "quadruped.mesh"):
            check_attachments(model)
        nodes = model.data.materials[0].node_tree.nodes
        images = [node.image for node in nodes if node.type == "TEX_IMAGE"]
        assert len(images) == 3 and all(i.size[0] and Path(i.filepath).is_file() for i in images), mesh
        if clip:
            io.import_animfile(str(clip))
            rig = next(obj for obj in objects if obj.type == "ARMATURE")
            sample = 12 if clip.name == "quadruped_attack.anim" else 8
            if mesh.name in ("generic_tank_medium.mesh", "assault_mech.mesh", "quadruped.mesh"):
                bpy.context.scene.frame_set(sample)
                check_attachments(model.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            assert np.max(abs(pose(rig, 1) - pose(rig, sample))) > 1e-6, clip
    print("Validated", mesh.name, len(model.data.polygons), "triangles,", len(animations), "clips")


def main():
    clips = animation_files()
    for filename in ("lok_modern_units.gfx", "lok_vehicle_models.gfx"):
        source = (ROOT / "gfx/entities" / filename).read_text()
        blocks = source.split("pdxmesh = {")[1:]
        assert blocks, filename
        for block in blocks:
            mesh = ROOT / re.search(r'file = "([^"]+)"', block)[1]
            validate(mesh, [clips[key] for key in re.findall(r'type = "([^"]+)"', block)])


if __name__ == "__main__":
    main()

