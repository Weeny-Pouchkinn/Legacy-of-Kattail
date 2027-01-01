"""Run with Blender 4.3 -b --python-exit-code 1 -P agent_tools/check_vehicle_models.py.

Checks the mod's vehicle model registrations against installed files. Requires
io_pdx_mesh and a local game installation. Set HOI4_ROOT for other Steam paths.
"""
import os
import re
import sys
from pathlib import Path

import bpy
from mathutils import Vector
import numpy as np
from bl_ext.user_default.io_pdx_mesh.pdx_blender import blender_import_export as io


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "agent_tools"))
import unit_layout as L  # noqa: E402

GAME = Path(os.environ.get("HOI4_ROOT", "C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV"))
TEXTURES = L.dds_files()  # The game finds textures by file name in any folder.
UNITS = """light_amphibious medium_amphibious heavy_amphibious light_thermobaric medium_thermobaric heavy_thermobaric atomic_thermobaric em_howitzer em_spg heavy_spg atomic_spg
light_tank medium_tank light_spg light_spaa medium_spg medium_spaa heavy_tank assault_mech heavy_mech landcruiser artillery rocket_artillery
weapons close_air_support fighter heavy_fighter tactical_bomber strategic_bomber attack_helicopter""".split()


def animation_files():
    files = {}
    for asset in [*(GAME / "gfx/models/units").rglob("*.asset"), *L.UNITS.rglob("*.asset")]:
        for block in L.blocks(L.uncomment(L.read(asset)), "animation"):
            if L.value(block, "name") and L.value(block, "file"):
                files[L.value(block, "name")] = asset.parent / L.value(block, "file")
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


def check_rpg_round(model, clip):
    """Check the actual skinned vertices, including the hidden return to the tube."""
    group = model.vertex_groups["Rocket"].index
    moving = np.array([v.groups[0].group == group for v in model.data.vertices])
    rest = np.array([v.co for v in model.data.vertices])
    assert moving.any() and (~moving).any()
    assert rest[moving, 1].max() < -1.8
    scene = bpy.context.scene
    action = clip.stem.removeprefix("lok_rpg7_")
    previous = 0
    for frame in range(1, scene.frame_end + 1):
        scene.frame_set(frame)
        obj = model.evaluated_get(bpy.context.evaluated_depsgraph_get())
        vertices = np.array([v.co for v in obj.data.vertices])
        assert np.allclose(vertices[~moving], rest[~moving], atol=1e-5), (clip, frame)
        rocket = vertices[moving]
        if action == "loaded" or frame <= 8 or frame >= 79:
            assert np.allclose(rocket, rest[moving], atol=1e-5), (clip, frame)
        elif frame <= 24:
            front = rocket[:, 1].min()
            assert front < previous, (clip, frame)
            previous = front
            if frame == 24:
                target = np.array(scene.objects["impact_" + action].location)
                assert np.linalg.norm(rocket - target, axis=1).min() < .01, clip
        else:
            assert np.ptp(rocket, axis=0).max() < .001, (clip, frame)


def check_salvo(model, rig, clip):
    """Each rocket of a thermobaric launcher reaches its own impact point and is back in its tube for the loop."""
    scene, rest = bpy.context.scene, pose(rig, 1)
    own = np.array([model.vertex_groups[v.groups[0].group].name for v in model.data.vertices])
    points = np.array([v.co[:] for v in model.data.vertices])
    away = []
    for frame in range(1, scene.frame_end + 1):
        scene.frame_set(frame)
        row = []
        for i in range(1, 9):
            bone = rig.pose.bones[f"Rocket{i}"]
            middle = bone.matrix @ bone.bone.matrix_local.inverted() @ Vector(points[own == bone.name].mean(0))
            row.append((rig.matrix_world @ middle - scene.objects[f"impact_{i}"].matrix_world.translation).length)
        away.append(row)
    away = np.array(away)
    assert (away.min(0) < .15 * away[0]).all(), (clip, away.min(0), away[0])
    assert (np.diff(away.argmin(0)) > 0).all(), (clip, "the rockets land out of order")
    assert np.allclose(rest, pose(rig, scene.frame_end), atol=1e-3), clip


def validate(mesh, animations):
    for clip in animations or [None]:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        io.import_meshfile(str(mesh), join_materials=False)
        objects = bpy.context.scene.objects
        model, = [obj for obj in objects if obj.type == "MESH"]
        assert all(len(v.groups) == 1 for v in model.data.vertices), mesh
        if mesh.name == "lok_rpg7.mesh":
            assert {a.stem for a in animations} == {"lok_rpg7_loaded", "lok_rpg7_fire", "lok_rpg7_crouch"}
            assert -2 < objects["muzzle"].location.y < -1.7
        if mesh.stem in ("lok_light_spaa", "lok_medium_spaa", "lok_landcruiser", "lok_artillery"):
            assert len(animations) == 3 and "Gun" in model.vertex_groups, mesh
            assert ("muzzle" if mesh.stem == "lok_artillery" else "barrel") in objects, mesh
            if mesh.stem in ("lok_light_spaa", "lok_medium_spaa"):
                assert "barrel_left" in objects, mesh
        if "thermobaric" in mesh.stem:  # The entities fire a salvo from these.
            assert {"barrel", *(f"barrel_{i}" for i in range(1, 5))} <= set(objects.keys()), mesh
        if mesh.name in ("lok_light_tank.mesh", "lok_medium_tank.mesh"):
            check_closed_surface(model)
        if mesh.name in ("lok_medium_tank.mesh", "lok_assault_mech.mesh", "lok_heavy_mech.mesh"):
            check_attachments(model)
        slots = L.materials(mesh.read_bytes())[0][2]
        assert all(slots.get(k) in TEXTURES for k in ("diff", "n", "spec")), (mesh, slots)
        if clip:
            io.import_animfile(str(clip))
            rig = next(obj for obj in objects if obj.type == "ARMATURE")
            if "thermobaric" in mesh.stem and clip.stem.endswith("_attack"):
                check_salvo(model, rig, clip)
            if mesh.name == "lok_rpg7.mesh":
                check_rpg_round(model, clip)
                continue
            sample = 12 if clip.name == "lok_heavy_mech_attack.anim" else 8
            if mesh.name in ("lok_medium_tank.mesh", "lok_assault_mech.mesh", "lok_heavy_mech.mesh"):
                bpy.context.scene.frame_set(sample)
                check_attachments(model.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            if clip.name == "lok_heavy_spg_idle.anim":
                first = pose(rig, 1)
                for frame in range(2, bpy.context.scene.frame_end + 1):
                    assert np.allclose(first, pose(rig, frame), atol=1e-6), clip
            else:
                assert np.max(abs(pose(rig, 1) - pose(rig, sample))) > 1e-6, clip
    print("Validated", mesh.name, len(model.data.polygons), "triangles,", len(animations), "clips")


def main():
    clips, seen = animation_files(), set()
    for unit in UNITS:
        text = L.uncomment(L.read(L.entity_file(unit, ".gfx")))
        for block in L.blocks(text, "pdxmesh"):
            mesh = ROOT / L.value(block, "file")
            if mesh in seen or mesh.stem in ("lok_m16", "lok_coilgun", "lok_railgun", "lok_roqualian_gun"):
                continue
            seen.add(mesh)
            validate(mesh, [clips[key] for key in re.findall(r'type = "([^"]+)"', block)])


if __name__ == "__main__":
    main()

