"""Map model of the Space Center, converted from the Buran Energia Launchpad (CC BY 4.0, credited in CREDITS.txt).

    python agent_tools/build_space_center.py [--install]    previews in agent_tools/output/space_center

Blender 4.3 (or BLENDER_EXE) drops the landscape, lightens the round parts, adds a concrete apron and measures how open to the sky
every corner is. The texture is a ramp: one column per colour, dark to light downwards, so the thin trusses need no atlas. The mesh
file takes its layout from lok_power_solar.mesh, and the flat normal and specular textures are those of the hangar.
--install writes the mesh and the texture into gfx/models/buildings.
"""
import os
import struct
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "agent_tools/output/space_center"
BUILDINGS = ROOT / "gfx/models/buildings"
BLENDER = os.environ.get("BLENDER_EXE", "C:/Program Files/Blender Foundation/Blender 4.3/blender.exe")
SCALE = .062  # The model is 54 wide; 3.3 on the map is the width of the fusion power plant.
GROUND = -23.8  # Height of the ground in the model.
# Material of the model: colour on the map (sRGB). The model's pure white and near black would not hold up under the map's light.
COLORS = {"material_3": (112, 118, 108), "material_0": (70, 72, 72), "material_4": (150, 150, 144), "material_5": (128, 128, 124),
          "material_1": (70, 72, 72), "material_6": (186, 186, 178), "material_7": (134, 56, 40), "apron": (134, 132, 122)}
RAMP = (.38, 1.08)  # Brightness of a fully hidden and a fully open corner.
SIDE = 256


def extract():
    import bmesh
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(ROOT / "agent_tools/data/buran_energia_launchpad.glb"))
    names, verts, tris, color = list(COLORS), [], [], []

    def add(bm, name):
        bmesh.ops.triangulate(bm, faces=list(bm.faces))
        bm.verts.index_update()
        start = len(verts)
        verts.extend(v.co.copy() for v in bm.verts)
        tris.extend([start + v.index for v in f.verts] for f in bm.faces if f.calc_area() > 1e-6)
        color.extend([names.index(name)] * (len(tris) - len(color)))
        bm.free()

    for o in [o for o in bpy.data.objects if o.type == "MESH"]:
        points = [o.matrix_world @ v.co for v in o.data.vertices]
        low, high = [min(p[k] for p in points) for k in range(3)], [max(p[k] for p in points) for k in range(3)]
        if max(high[0] - low[0], high[1] - low[1]) > 60 or high[2] < GROUND + .3:
            continue  # Landscape, flame trench and ground markings.
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.transform(o.matrix_world)
        if o.matrix_world.determinant() < 0:
            bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
        bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=.002)
        if len(bm.faces) > 40:
            mesh = bpy.data.meshes.new("part")
            bm.to_mesh(mesh)
            bm.free()
            part = bpy.data.objects.new("part", mesh)
            bpy.context.collection.objects.link(part)
            part.modifiers.new("reduce", "DECIMATE").ratio = .4
            bm = bmesh.new()
            bm.from_object(part, bpy.context.evaluated_depsgraph_get())
        add(bm, o.data.materials[0].name.split(".")[0])
    p = np.array(verts)
    low, high = p.min(0) - 1.5, p.max(0) + 1.5
    bm = bmesh.new()
    cells = 26
    grid = [[bm.verts.new((low[0] + (high[0] - low[0]) * i / cells, low[1] + (high[1] - low[1]) * j / cells, GROUND + .05)) for j in range(cells + 1)] for i in range(cells + 1)]
    for i in range(cells):
        for j in range(cells):
            bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
    # Sides that reach into the terrain, which is never quite flat.
    corners = [(low[0], low[1]), (high[0], low[1]), (high[0], high[1]), (low[0], high[1])]
    for (x, y), (x2, y2) in zip(corners, corners[1:] + corners[:1]):
        bm.faces.new([bm.verts.new(c) for c in ((x, y, GROUND - 3), (x2, y2, GROUND - 3), (x2, y2, GROUND + .05), (x, y, GROUND + .05))])
    add(bm, "apron")

    tree = BVHTree.FromPolygons(verts, tris)
    rng = np.random.default_rng(1)
    rays = rng.normal(size=(40, 3))
    rays = [Vector(r) for r in rays / np.linalg.norm(rays, axis=1, keepdims=True)]
    light = []
    for t in tris:
        a, b, c = (verts[i] for i in t)
        normal, middle = (b - a).cross(c - a).normalized(), (a + b + c) / 3
        for v in (a, b, c):
            start = v.lerp(middle, .08) + normal * .03
            weight = free = 1e-6
            for r in rays:
                lit = r.dot(normal)
                if lit > 0 and r.z > -.3:
                    weight += lit
                    if tree.ray_cast(start, r, 14)[0] is None:
                        free += lit
            light.append(free / weight)
    np.savez(OUTPUT / "parts.npz", p=np.array(verts), tri=np.array(tris), color=np.array(color), light=np.array(light))


def preview():
    import math

    import bpy
    from mathutils import Euler, Vector
    store = np.load(OUTPUT / "mesh.npz")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mesh = bpy.data.meshes.new("m")
    p = store["p"]
    mesh.from_pydata(np.stack([p[:, 0], -p[:, 2], p[:, 1]], 1).tolist(), [], store["front"].tolist())
    layer = mesh.uv_layers.new()
    for loop in mesh.loops:
        u, v = store["u0"][loop.vertex_index]
        layer.data[loop.index].uv = (u, 1 - v)
    o = bpy.data.objects.new("m", mesh)
    m = bpy.data.materials.new("m")
    m.use_nodes = True
    n, links = m.node_tree.nodes, m.node_tree.links
    image, hide, geometry, mix = n.new("ShaderNodeTexImage"), n.new("ShaderNodeBsdfTransparent"), n.new("ShaderNodeNewGeometry"), n.new("ShaderNodeMixShader")
    image.image = bpy.data.images.load(str(OUTPUT / "diffuse.png"))
    links.new(image.outputs[0], n["Principled BSDF"].inputs[0])
    links.new(geometry.outputs["Backfacing"], mix.inputs[0]), links.new(n["Principled BSDF"].outputs[0], mix.inputs[1]), links.new(hide.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], n["Material Output"].inputs[0])
    mesh.materials.append(m)
    s = bpy.context.scene
    s.collection.objects.link(o)
    s.render.engine, s.cycles.samples, s.cycles.transparent_max_bounces = "CYCLES", 24, 64
    s.view_settings.view_transform = "Standard"
    s.world = bpy.data.worlds.new("w")
    s.world.use_nodes = True
    s.world.node_tree.nodes["Background"].inputs[0].default_value = (.35, .4, .36, 1)
    camera, sun = bpy.data.objects.new("c", bpy.data.cameras.new("c")), bpy.data.objects.new("l", bpy.data.lights.new("l", "SUN"))
    s.collection.objects.link(camera), s.collection.objects.link(sun)
    s.camera, camera.data.type, camera.data.ortho_scale = camera, "ORTHO", 4.6
    sun.data.energy, sun.rotation_euler = 3, (.7, .3, .5)
    for i, turn in enumerate((30, 210)):
        e = Euler((math.radians(50), 0, math.radians(turn)))
        camera.rotation_euler, camera.location = e, Vector((0, 0, .7)) + e.to_matrix() @ Vector((0, 0, 20))
        s.render.resolution_x = s.render.resolution_y = 700
        s.render.filepath = str(OUTPUT / f"view{i}.png")
        bpy.ops.render.render(write_still=True)


def blender(step):
    run = subprocess.run([BLENDER, "-b", "--python-exit-code", "1", "-P", __file__, "--", step], capture_output=True, text=True, errors="replace")
    if run.returncode:
        sys.exit(run.stdout[-1500:] + run.stderr[-3000:])


def numbers(data, key, kind="f"):
    mark = b"!" + bytes([len(key)]) + key + kind.encode()
    assert data.count(mark) == 1, key
    start = data.index(mark)
    count, = struct.unpack_from("<I", data, start + len(mark))
    return start, start + len(mark) + 4 + 4 * count, np.frombuffer(data, "<f4" if kind == "f" else "<i4", count, start + len(mark) + 4)


def main():
    from PIL import Image
    OUTPUT.mkdir(parents=True, exist_ok=True)
    blender("extract")
    s = np.load(OUTPUT / "parts.npz")
    p = s["p"][s["tri"]]
    centre = (s["p"].min(0) + s["p"].max(0)) / 2
    p = (p - [centre[0], centre[1], GROUND]) * SCALE
    p = np.stack([p[..., 0], p[..., 2], -p[..., 1]], -1)  # Up is y.
    normal = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    normal /= np.linalg.norm(normal, axis=1, keepdims=True)
    data = (BUILDINGS / "lok_power_solar.mesh").read_bytes()
    a = {k: numbers(data, k.encode(), kind)[2] for k, kind in (("p", "f"), ("n", "f"), ("tri", "i"))}
    e, flat = a["p"].reshape(-1, 3)[a["tri"].reshape(-1, 3)], a["n"].reshape(-1, 3)[a["tri"].reshape(-1, 3)[:, 0]]
    way = np.median(np.sign((np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0]) * flat).sum(1)))
    u = (s["color"].repeat(3) + .5) / len(COLORS)
    v = .04 + .92 * np.round(s["light"] * 32) / 32
    rows = np.concatenate([p.reshape(-1, 3), normal.repeat(3, 0), np.stack([u, v], 1)], 1).round(5)
    rows, index = np.unique(rows, axis=0, return_inverse=True)
    front = index.reshape(-1, 3)
    assert len(rows) < 65536
    new = {"p": rows[:, :3], "n": rows[:, 3:6], "u0": rows[:, 6:]}
    axis = np.eye(3)[np.argmin(np.abs(new["n"]), 1)]
    side = axis - new["n"] * (axis * new["n"]).sum(1, keepdims=True)
    new["ta"] = np.concatenate([side / np.linalg.norm(side, axis=1, keepdims=True), np.ones((len(rows), 1))], 1)
    new["tri"] = front if way > 0 else front[:, ::-1]
    new["min"], new["max"] = new["p"].min(0), new["p"].max(0)
    cuts = []
    for key, values in new.items():
        kind = "i" if key == "tri" else "f"
        start, end, _ = numbers(data, key.encode(), kind)
        cuts.append((start, end, b"!" + bytes([len(key)]) + key.encode() + kind.encode() + struct.pack("<I", values.size) + values.astype("<" + kind + "4").tobytes()))
    for start, end, body in sorted(cuts, reverse=True):
        data = data[:start] + body + data[end:]
    for old, text in ((b"lok_power_solar_diffuse.dds", b"lok_space_center_diffuse.dds"), (b"lok_power_solar_normal.dds", b"hangar_flight_normal.dds"), (b"lok_power_solar_specular.dds", b"hangar_flight_specular.dds")):
        old, text = (struct.pack("<I", len(t) + 1) + t + b"\0" for t in (old, text))
        assert data.count(old) == 1
        data = data.replace(old, text)
    data = data.replace(b"lok_power_solar\0", b"lok_space_center\0")

    ramp = np.linspace(*RAMP, SIDE)[:, None, None] * np.array(list(COLORS.values()))[None]
    image = Image.fromarray(np.clip(ramp, 0, 255).astype(np.uint8).repeat(SIDE // len(COLORS), 1)).convert("RGBA")
    image.save(OUTPUT / "diffuse.png")
    (OUTPUT / "lok_space_center.mesh").write_bytes(data)
    np.savez(OUTPUT / "mesh.npz", front=front, **new)
    print(len(front), "triangles,", len(rows), "vertices, from", new["min"].round(2), "to", new["max"].round(2), "winding", way)
    blender("preview")
    sheet = Image.new("RGB", (1400, 700))
    for i in (0, 1):
        sheet.paste(Image.open(OUTPUT / f"view{i}.png"), (700 * i, 0))
    sheet.save(OUTPUT / "sheet.png")
    if "--install" in sys.argv:
        (BUILDINGS / "lok_space_center.mesh").write_bytes(data)
        image.save(BUILDINGS / "lok_space_center_diffuse.dds")
        print("Installed")


if __name__ == "__main__":
    if "--" in sys.argv:
        {"extract": extract, "preview": preview}[sys.argv[-1]]()
    else:
        main()
