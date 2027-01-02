"""Turns the dams of build_dams.py into game models.

    python agent_tools/install_dams.py [katlantropa|great_lake] [--install]    Output in agent_tools/output/dams/export
    python agent_tools/install_dams.py check                                   Reads the installed files back and tests them

Blender drops the faces nobody can see, then bakes colour and ambient shadow into one texture. Blender's (x, y, z) is written as
(x, z, y), because the game's space is left-handed. All meshes of a dam share one shape and one skeleton, like the base game's dam.

The flags wave with eight bones that slide across the cloth, each an eighth of a turn behind the one before. A vertex follows the two
bones nearest to its place in the wave, and the still root takes the rest of its weight, so any number of flags needs no more bones.
"""
import importlib
import os
import subprocess
import sys
import types
import xml.etree.ElementTree as Xml
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_dams as D  # noqa: E402

EXPORT = D.OUTPUT / "export"
MODELS = D.ROOT / "gfx/models/buildings"
LIBRARY = Path(os.environ.get("APPDATA", "")) / "Blender Foundation/Blender/4.3/extensions/user_default"
SIZE = {"katlantropa": 2048, "great_lake": 1024}
BONES, FRAMES, LIMIT = 8, 60, 60000  # Flag bones, frames in one wave (30 per second), vertices in one mesh.
SWING = .8 * .13  # How far the largest flag swings. Flag sizes come from build_dams.py.
SHADER = "PdxMeshAdvancedSnow"


def library():
    """pdx_data of io_pdx_mesh, without the parts that need Blender."""
    package = types.ModuleType("io_pdx_mesh")
    package.__path__ = [str(LIBRARY / "io_pdx_mesh")]
    sys.modules["io_pdx_mesh"] = package
    return importlib.import_module("io_pdx_mesh.pdx_data")


# ---------------------------------------------------------------- Blender

def bake(name):
    import bmesh
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    o = getattr(D, name)()
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    cloth = next((i for i, m in enumerate(o.data.materials) if m.name == "flag"), None)

    bm = bmesh.new()
    bm.from_mesh(o.data)
    uv = bm.loops.layers.uv.active
    quads = [f for f in bm.faces if f.material_index == cloth]  # Still in the order of Build.flag.
    flags = [[(tuple(f.loops[i].vert.co), tuple(f.loops[i][uv].uv)) for i in half] for f in quads for half in ((0, 1, 2), (0, 2, 3))]
    bmesh.ops.delete(bm, geom=quads, context="FACES")
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    before = len(bm.faces)
    bm.faces.ensure_lookup_table()
    tree = BVHTree.FromBMesh(bm)
    rng = np.random.default_rng(1)
    rays = rng.normal(size=(60, 3))
    rays[:, 2] = np.abs(rays[:, 2]) - .1  # The camera is never below the ground.
    rays = [Vector(r).normalized() for r in rays]

    def seen(f):
        normal = f.normal
        open_rays = [r for r in rays if r.dot(normal) > .02]
        a, b, c = (v.co for v in f.verts)
        spots = [(1, 1, 1), (8, 1, 1), (1, 8, 1), (1, 1, 8)] + rng.dirichlet((1, 1, 1), min(400, int(f.calc_area() / .0012))).tolist()
        for i, j, k in spots:  # Large faces may show only through small gaps, such as the wall between the tower's windows.
            start = (a * i + b * j + c * k) / (i + j + k) + normal * .002
            if any(tree.ray_cast(start, r)[0] is None for r in open_rays):
                return True
        return False
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_area() < 1e-8 or not seen(f)], context="FACES")
    print("DAM", name, before, "->", len(bm.faces), "triangles seen from outside,", len(flags), "in flags")
    bm.to_mesh(o.data)
    bm.free()

    for m in o.data.materials:
        for n in m.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                for l in list(n.inputs["Metallic"].links) + list(n.inputs["Alpha"].links):
                    m.node_tree.links.remove(l)
                n.inputs["Metallic"].default_value, n.inputs["Alpha"].default_value = 0, 1
    source = next(l.name for l in o.data.uv_layers if l.active_render)
    layer = o.data.uv_layers.new(name="bake")
    o.data.uv_layers.active = layer
    o.data.uv_layers[source].active_render = True  # The downloaded textures keep their own coordinates.
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=np.radians(60), island_margin=1.5 / SIZE[name], margin_method="ADD", scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, -.02))  # Ground that darkens the foot of the walls.
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    s.render.engine = "CYCLES"
    s.world = bpy.data.worlds.new("w")
    s.world.light_settings.distance = 1.2
    s.render.bake.use_pass_direct = s.render.bake.use_pass_indirect = False
    s.render.bake.use_pass_color, s.render.bake.margin = True, 3
    for kind, samples in (("DIFFUSE", 4), ("AO", 24)):
        image = bpy.data.images.new(kind, SIZE[name], SIZE[name])
        for m in o.data.materials:
            node = m.node_tree.nodes.new("ShaderNodeTexImage")
            node.image, m.node_tree.nodes.active = image, node
        s.cycles.samples = samples
        bpy.ops.object.bake(type=kind)
        image.filepath_raw, image.file_format = str(EXPORT / f"{name}_{kind}.png"), "PNG"
        image.save()
    me = o.data
    me.calc_loop_triangles()
    tri = np.array([t.loops[:] for t in me.loop_triangles])
    vert = np.array([l.vertex_index for l in me.loops])
    co = np.array([v.co[:] for v in me.vertices])
    coords = np.array([d.uv[:] for d in me.uv_layers["bake"].data])
    p = co[vert[tri]]
    n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    np.savez(EXPORT / f"{name}.npz", p=p, n=n[:, None].repeat(3, 1), uv=coords[tri], flag_p=np.array([[c[0] for c in f] for f in flags]), flag_uv=np.array([[c[1] for c in f] for f in flags]))


def preview(name):
    """The exported files themselves, on the terrain, at two moments of the wave."""
    import math

    import bpy
    from mathutils import Euler, Vector
    t = np.load(EXPORT / f"{name}_read.npz")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    place, site = D.land(name), D.SITES[name]
    material = {}
    for k in range(int(t["count"])):
        file = str(t[f"diff{k}"])
        if file not in material:
            m = material[file] = D.material(file, (255, 255, 255))
            node = m.node_tree.nodes.new("ShaderNodeTexImage")
            node.image = bpy.data.images.load(str(EXPORT / file.replace(".dds", ".png")))
            m.node_tree.links.new(node.outputs[0], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
            m.use_backface_culling = True
        me = bpy.data.meshes.new("m")
        p = t[f"p{k}"]
        me.from_pydata(p[:, [0, 2, 1]].tolist(), [], t[f"tri{k}"][:, ::-1].tolist())
        layer = me.uv_layers.new()
        uv = t[f"uv{k}"]
        for loop in me.loops:
            layer.data[loop.index].uv = (uv[loop.vertex_index][0], 1 - uv[loop.vertex_index][1])
        me.materials.append(material[file])
        o = bpy.data.objects.new("m", me)
        o.matrix_world = place(*site["at"], D.FLOOR, site["turn"])
        s.collection.objects.link(o)
    s.render.engine = "BLENDER_EEVEE_NEXT"
    s.view_settings.view_transform = "Standard"
    s.world = bpy.data.worlds.new("w")
    s.world.use_nodes = True
    s.world.node_tree.nodes["Background"].inputs[0].default_value = (.5, .55, .6, 1)
    sun, camera = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")), bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    sun.data.energy, sun.rotation_euler = 3, (.75, .1, .6)
    s.collection.objects.link(sun), s.collection.objects.link(camera)
    s.camera, camera.data.lens = camera, 50
    turn = math.radians(site["turn"])
    views = [(7.6, 15, 66, -22, 1.9), (-4.2, 9, 60, 18, .5)] if name == "katlantropa" else [(0, 8.5, 58, -15, .5), (0, 8.5, 55, 165, .5)]
    for i, (shift, distance, tilt, heading, up) in enumerate(views):
        e = Euler((math.radians(tilt), 0, math.radians(site["turn"] + heading)))
        camera.rotation_euler = e
        camera.location = Vector((shift * math.cos(turn), shift * math.sin(turn), D.FLOOR + up)) + e.to_matrix() @ Vector((0, 0, distance))
        s.render.resolution_x, s.render.resolution_y = 1100, 740
        s.render.filepath = str(EXPORT / f"{name}_game{i}.png")
        bpy.ops.render.render(write_still=True)


# ---------------------------------------------------------------- Files

def weld(p, n, uv, *more):
    """Corners of triangles to shared vertices, in meshes the game can index."""
    rows = np.concatenate([a.reshape(len(p) * 3, -1) for a in (p, n, uv, *more)], 1).round(5)
    for start in range(0, len(p), LIMIT // 3):
        part = rows[start * 3:(start + LIMIT // 3) * 3]
        part, index = np.unique(part, axis=0, return_inverse=True)
        yield part, index.reshape(-1, 3)


def mesh(shape, rows, tri, diffuse, specular, ix, w):
    node = Xml.SubElement(shape, "mesh")
    p, n, uv = rows[:, [0, 2, 1]], rows[:, [3, 5, 4]], rows[:, 6:8].copy()
    uv[:, 1] = 1 - uv[:, 1]
    axis = np.eye(3)[np.argmin(np.abs(n), 1)]
    side = axis - n * (axis * n).sum(1, keepdims=True)
    tangent = np.concatenate([side / np.linalg.norm(side, axis=1, keepdims=True), np.ones((len(n), 1))], 1)
    for key, values in (("p", p), ("n", n), ("ta", tangent), ("u0", uv)):
        node.set(key, [float(v) for v in values.ravel()])
    node.set("tri", [int(v) for v in tri[:, ::-1].ravel()])  # Swapping two axes turned every triangle around.
    box = Xml.SubElement(node, "aabb")
    box.set("min", [float(v) for v in p.min(0)]), box.set("max", [float(v) for v in p.max(0)])
    m = Xml.SubElement(node, "material")
    for key, value in (("shader", SHADER), ("diff", diffuse), ("n", "hangar_flight_normal.dds"), ("spec", specular)):
        m.set(key, [value])
    skin = Xml.SubElement(node, "skin")
    skin.set("bones", [4 if (w[:, 1] > 0).any() else 1])
    skin.set("ix", [int(v) for v in ix.ravel()]), skin.set("w", [float(v) for v in w.ravel()])


def fill(image, good):
    from scipy.ndimage import distance_transform_edt
    return image[tuple(distance_transform_edt(~good, return_distances=False, return_indices=True))]


def brightness(file, p, uv, tri):
    """Mean brightness of the faces above the ground at every mipmap level, out of 255."""
    from PIL import Image
    light = (np.array(Image.open(file).convert("RGB")) / 255) ** 2.2
    corner, middle, out = p[tri], uv[tri].mean(1), []
    area = np.linalg.norm(np.cross(corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0]), axis=1) * (corner[..., 1].mean(1) > .1)
    while True:
        size = len(light)
        x, y = (middle * size).astype(int).clip(0, size - 1).T
        out.append(round(255 * np.average(light[y, x].mean(1), weights=area) ** (1 / 2.2)))
        if size == 1:
            return out
        light = light.reshape(size // 2, 2, size // 2, 2, 3).mean((1, 3))


def write(name):
    data, s = library(), np.load(EXPORT / f"{name}.npz")
    root = Xml.Element("File")
    root.set("pdxasset", [1, 0])
    shape = Xml.SubElement(Xml.SubElement(root, "object"), f"lok_{name}_dam")
    for rows, tri in weld(s["p"], s["n"], s["uv"]):
        still = np.zeros((len(rows), 4))
        mesh(shape, rows, tri, f"lok_{name}_dam_diffuse.dds", f"lok_{name}_dam_specular.dds", np.where([1, 0, 0, 0], 0, -1)[None].repeat(len(rows), 0), still + [1, 0, 0, 0])
    if len(s["flag_p"]):
        p, uv = s["flag_p"].copy(), s["flag_uv"]
        # Every flag starts at its pole. Its size is its length, and the wave in the prototype's shape gives the phase.
        flag, size = np.arange(len(p)) // 96, np.zeros(len(p))
        for k in np.unique(flag):
            use = flag == k
            size[use] = np.ptp(p[use][..., 0]) / .94
            pole = p[use][uv[use][..., 0] < 1e-4][:, 1]
            front = p[use][..., 1] - pole.mean()
            p[use, :, 1] = pole.mean() + np.where(np.arange(use.sum())[:, None] < 48, -.006, .006) * size[use][:, None]
            assert np.abs(front).max() < .2 * size[use][0]
        t = uv[..., 0]
        reach = np.minimum(1, t * 1.6) * size[:, None] / .8
        turn = (t * 8.5 + flag[:, None] * 1.3 + uv[..., 1] * .5) / (2 * np.pi) * BONES % BONES
        normal = np.zeros(p.shape)
        normal[..., 1] = np.sign(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])[:, 1])[:, None]
        for rows, tri in weld(p, normal, uv, reach, turn):
            reach, low = rows[:, 8], np.floor(rows[:, 9]).astype(int)
            part = rows[:, 9] - low
            ix = np.stack([low % BONES + 1, (low + 1) % BONES + 1, 0 * low, 0 * low - 1], 1)
            mesh(shape, rows, tri, "lok_katzen_flag_diffuse.dds", f"lok_{name}_dam_specular.dds", ix, np.stack([reach * (1 - part), reach * part, 1 - reach, 0 * part], 1))
        flat = [1., 0., 0., 0., 1., 0., 0., 0., 1., 0., 0., 0.]
        skeleton = Xml.SubElement(shape, "skeleton")
        for i in range(BONES + 1):
            bone = Xml.SubElement(skeleton, f"flag{i}" if i else "root")
            bone.set("ix", [i])
            if i:
                bone.set("pa", [0])
            bone.set("tx", flat)
        anim = Xml.Element("File")
        anim.set("pdxasset", [1, 0])
        info = Xml.SubElement(anim, "info")
        info.set("fps", [30.]), info.set("sa", [FRAMES + 1]), info.set("j", [BONES + 1])
        swing = [[SWING * np.sin(2 * np.pi * (i / BONES - f / FRAMES)) for i in range(BONES)] for f in range(FRAMES + 1)]
        for i in range(BONES + 1):
            bone = Xml.SubElement(info, f"flag{i}" if i else "root")
            bone.set("sa", ["t" if i else ""]), bone.set("t", [0., 0., float(swing[0][i - 1]) if i else 0.])
            bone.set("q", [0., 0., 0., 1.]), bone.set("s", [1.])
        Xml.SubElement(anim, "samples").set("t", [float(v) for frame in swing for z in frame for v in (0, 0, z)])
        data.write_animfile(str(EXPORT / f"lok_{name}_dam_idle.anim"), anim)
    else:  # No skeleton, so no skin either.
        for node in shape:
            node.remove(node.find("skin"))
    Xml.SubElement(root, "locator")
    data.write_meshfile(str(EXPORT / f"lok_{name}_dam.mesh"), root)

    from PIL import Image
    color, shade = (np.array(Image.open(EXPORT / f"{name}_{k}.png").convert("RGB")).astype(float) for k in ("DIFFUSE", "AO"))
    # Black means nothing was baked there, or a face under the ground. Small mipmaps would mix it into the walls, so the nearest good colour fills it.
    color, shade = fill(color, color.sum(2) > 0), fill(shade, shade.sum(2) > 0)
    light = (.35 + .65 * shade / 255) ** (1 / 2.2)  # The shadow dims light, and the texture stores it with a gamma of 2.2.
    Image.fromarray((color * light).clip(0, 255).astype(np.uint8)).save(EXPORT / f"lok_{name}_dam_diffuse.png")
    Image.new("RGBA", (16, 16), (0, 54, 0, 99)).save(EXPORT / f"lok_{name}_dam_specular.png")  # As on the base game dam. Blue is metal, which darkens the colour.
    textures = [f"lok_{name}_dam_diffuse", f"lok_{name}_dam_specular"]
    if len(s["flag_p"]):
        Image.open(D.DATA / "katzen_flag.png").convert("RGB").resize((512, 256), Image.LANCZOS).save(EXPORT / "lok_katzen_flag_diffuse.png")
        textures.append("lok_katzen_flag_diffuse")
    for file in textures:
        subprocess.run(["magick", str(EXPORT / f"{file}.png"), "-alpha", "set", "-define", "dds:compression=dxt5", str(EXPORT / f"{file}.dds")], check=True)


def read(name, folder, frame=0):
    """Meshes of a written file, with the skeleton posed at one frame, and a test of everything the game would trip over."""
    data = library()
    shape = data.read_meshfile(str(folder / f"lok_{name}_dam.mesh")).find("object")[0]
    skeleton, out, total = shape.find("skeleton"), {}, 0
    move = np.zeros((1, 3))
    if skeleton is not None:
        anim = data.read_meshfile(str(folder / f"lok_{name}_dam_idle.anim"))
        names = [b.tag for b in skeleton]
        assert names == [b.tag for b in anim.find("info")] and anim.find("info").attrib["j"] == [len(names)]
        frames = np.array(anim.find("samples").attrib["t"]).reshape(FRAMES + 1, BONES, 3)
        assert np.allclose(frames[0], frames[-1], atol=1e-5), "the wave does not loop"
        move = np.concatenate([move, frames[frame]])
    meshes = shape.findall("mesh")
    for k, node in enumerate(meshes):
        a = {key: np.array(node.attrib[key]) for key in ("p", "n", "ta", "u0", "tri")}
        p, n, ta, uv, tri = a["p"].reshape(-1, 3), a["n"].reshape(-1, 3), a["ta"].reshape(-1, 4), a["u0"].reshape(-1, 2), a["tri"].reshape(-1, 3)
        assert len(p) == len(n) == len(ta) == len(uv) < 65536 and tri.max() < len(p) and np.isfinite(a["p"]).all()
        assert np.allclose(np.linalg.norm(n, axis=1), 1, atol=1e-3) and np.abs((n * ta[:, :3]).sum(1)).max() < 1e-3
        face = np.cross(p[tri[:, 1]] - p[tri[:, 0]], p[tri[:, 2]] - p[tri[:, 0]])
        way = np.sign((face * n[tri[:, 0]]).sum(1))
        assert (way == way[0]).mean() > .999, "triangles face both ways"
        if skeleton is not None:
            skin = node.find("skin")
            ix, w = np.array(skin.attrib["ix"]).reshape(-1, 4), np.array(skin.attrib["w"]).reshape(-1, 4)
            assert np.allclose(w.sum(1), 1, atol=1e-3) and w.min() > -1e-5 and ix.max() < len(move)
            p = p + (move[np.maximum(ix, 0)] * w[..., None]).sum(1)
        file = node.find("material").attrib["diff"][0]
        for key in ("diff", "n", "spec"):
            texture = node.find("material").attrib[key][0]
            assert (folder / texture).exists() or (MODELS / texture).exists(), texture
        if "_dam_" in file:
            levels = brightness(folder / file, p, uv, tri)
            print("DAM", name, "brightness from near to far", *levels)
            assert min(levels) > 115, "the dam would look black from far away"
        out |= {f"p{k}": p, f"uv{k}": uv, f"tri{k}": tri, f"diff{k}": file}
        total += len(tri)
        print("DAM", name, "mesh", k, file, len(p), "vertices", len(tri), "triangles, winding", way[0])
    print("DAM", name, total, "triangles,", (folder / f"lok_{name}_dam.mesh").stat().st_size // 1024, "KB")
    return out | {"count": len(meshes)}


def reference():
    """Winding of a base game building, which the dams must share."""
    node = library().read_meshfile(str(D.GAME / "gfx/models/buildings/dams/generic_dam.mesh")).find("object")[0].find("mesh")
    p, n, tri = (np.array(node.attrib[k]).reshape(-1, 3) for k in ("p", "n", "tri"))
    face = np.cross(p[tri[:, 1]] - p[tri[:, 0]], p[tri[:, 2]] - p[tri[:, 0]])
    return np.median(np.sign((face * n[tri[:, 0]]).sum(1)))


def ports(out):
    """No port or dockyard of map/buildings.txt may stand on the Great Lake dam. Half width, then length to the sea and to the land, as the game scales them."""
    size = {"naval_base": (1.51, 3.14, 1.0), "naval_base_spawn": (1.89, 3.92, 1.26), "dockyard": (1.36, 2.51, .7), "coastal_bunker": (.6, .6, .6)}
    (x0, z0), turn = D.SITES["great_lake"]["at"], np.radians(D.SITES["great_lake"]["turn"])
    p = out["p0"][out["tri0"]].mean(1)
    p = p[p[:, 1] > .05]
    dam = np.stack([p[:, 0] * np.cos(turn) - p[:, 2] * np.sin(turn) + x0, p[:, 0] * np.sin(turn) + p[:, 2] * np.cos(turn) + z0], 1)
    for line in (D.ROOT / "map/buildings.txt").read_text().splitlines():
        f = line.split(";")
        if f[1] in size and np.hypot(float(f[2]) - x0, float(f[4]) - z0) < 12:
            (side, sea, land), a, d = size[f[1]], float(f[5]), dam - [float(f[2]), float(f[4])]
            x, z = d[:, 0] * np.cos(a) + d[:, 1] * np.sin(a), d[:, 1] * np.cos(a) - d[:, 0] * np.sin(a)
            assert not ((abs(x) < side) & (-sea < z) & (z < land)).any(), ("stands on the Great Lake dam", line)


def blender(step, name):
    run = subprocess.run([D.BLENDER, "-b", "--python-exit-code", "1", "-P", __file__, "--", step, name], capture_output=True, text=True, errors="replace")
    if run.returncode:
        sys.exit(run.stdout[-1500:] + run.stderr[-3000:])
    print(*[line for line in run.stdout.splitlines() if line.startswith("DAM")], sep="\n")


def main():
    names = [n for n in D.SITES if n in sys.argv[1:]] or list(D.SITES)
    if "check" in sys.argv:
        print("DAM base game winding", reference())
        for name in names:
            out = read(name, MODELS)
            if name == "great_lake":
                ports(out)
                print("DAM great_lake ports and dockyards stand clear")
        return
    EXPORT.mkdir(parents=True, exist_ok=True)
    for name in names:
        if "--keep" not in sys.argv:  # Reuse the last bake.
            blender("bake", name)
        write(name)
        np.savez(EXPORT / f"{name}_read.npz", **read(name, EXPORT, 12))
        blender("preview", name)
        if "--install" in sys.argv:
            for file in list(EXPORT.glob(f"lok_{name}_dam*")) + (list(EXPORT.glob("lok_katzen_flag*")) if name == "katlantropa" else []):
                if file.suffix in (".mesh", ".anim", ".dds"):
                    (MODELS / file.name).write_bytes(file.read_bytes())
            print("DAM", name, "installed")


if __name__ == "__main__":
    if "--" in sys.argv:
        {"bake": bake, "preview": preview}[sys.argv[-2]](sys.argv[-1])
    else:
        main()
