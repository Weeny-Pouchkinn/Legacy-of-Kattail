"""Icons of the unit presence state modifiers: small renders of the installed models.

    python agent_tools/presence_icons.py [--install]

Without --install only the sheet agent_tools/output/presence_icons.png is written.
Reads the installed .mesh files, renders them with Blender (Eevee) and writes 36x36 ARGB DDS files.
"""
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "agent_tools/cache/presence_icons"
BLENDER = os.getenv("BLENDER_EXE", "C:/Program Files/Blender Foundation/Blender 4.3/blender.exe")
SIZE = 36
# hide: bones whose parts are not drawn (cracks in the ground, stowed missiles, planes in the hangar).
# view: camera direction from the model, x is ahead, y is left, z is up. lift: gamma, below 1 is brighter.
UNITS = {
    "riesigerkatzenpanzer": dict(mesh="lok_riesigerkatzenpanzer", icon="LOK_riesigerkatzenpanzer_modifier",
                                 hide=("crack", "missile"), view=(.8, -1, .28), light=6, lift=.7),
    "armored_blimp_carrier": dict(mesh="lok_armored_blimp_carrier", icon="LOK_armored_blimp_carrier_modifier",
                                  hide=(), view=(1, -.42, .62), light=5, lift=.75),
}


def texture(name, folder):
    game = Path("C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV/gfx/models")
    for base in (folder, ROOT / "gfx/models", game):
        found = next(base.rglob(name), None)
        if found:
            return found
    raise FileNotFoundError(name)


def extract(unit):
    """Save every part of the installed mesh, without the hidden bones, and its texture as PNG."""
    from PIL import Image
    import install_ships
    folder = ROOT / "gfx/models/units" / unit
    parts, bones = [], {}
    for row in install_ships.records(folder / (UNITS[unit]["mesh"] + ".mesh")):
        path = row[0]
        if len(row) == 1:
            if path[-1] == "mesh":
                parts.append(dict(object=path[1]))
            continue
        if "skeleton" in path and row[1] == "ix":
            bones.setdefault(path[1], {})[int(row[3][0])] = path[-1]
        elif row[1] in ("p", "tri", "u0", "ix", "diff") and "mesh" in path:
            parts[-1][row[1]] = row[3]
    out = {"count": len(parts)}
    print(unit, "bones", sorted({n for b in bones.values() for n in b.values()}))
    for k, part in enumerate(parts):
        tri, ix = part["tri"].reshape(-1, 3), part["ix"].reshape(len(part["p"]) // 3, -1)[:, 0]
        names = bones[part["object"]]
        hidden = np.array([any(h in names[int(i)].lower() for h in UNITS[unit]["hide"]) for i in ix])
        out[f"p{k}"], out[f"u{k}"] = part["p"].reshape(-1, 3), part["u0"].reshape(-1, 2)
        out[f"tri{k}"] = tri[~hidden[tri].any(1)]
        file = texture(part["diff"][0], folder)
        Image.open(file).convert("RGB").save(WORK / f"{unit}_{k}.png")
        print(" part", k, file.name, len(tri), "triangles,", len(out[f"tri{k}"]), "drawn")
    np.savez(WORK / f"{unit}.npz", **out)


def render(unit):
    """Runs inside Blender."""
    import bpy
    from mathutils import Vector
    settings, data = UNITS[unit], np.load(WORK / f"{unit}.npz")
    axes = np.array([[0, 1, 0], [0, 0, 1], [-1, 0, 0.]])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene, points = bpy.context.scene, []
    for k in range(int(data["count"])):
        tri = data[f"tri{k}"][:, ::-1]
        if not len(tri):
            continue
        p, uv = data[f"p{k}"] @ axes, data[f"u{k}"][tri.ravel()].copy()
        uv[:, 1] = 1 - uv[:, 1]
        me = bpy.data.meshes.new(f"part{k}")
        me.from_pydata(p.tolist(), [], tri.tolist())
        me.uv_layers.new().data.foreach_set("uv", uv.ravel().astype("f"))
        mat = bpy.data.materials.new(f"part{k}")
        mat.use_nodes = True
        tree, shader = mat.node_tree, mat.node_tree.nodes["Principled BSDF"]
        image = tree.nodes.new("ShaderNodeTexImage")
        image.image = bpy.data.images.load(str(WORK / f"{unit}_{k}.png"))
        tree.links.new(image.outputs[0], shader.inputs["Base Color"])
        shader.inputs["Roughness"].default_value = .6
        me.materials.append(mat)
        scene.collection.objects.link(bpy.data.objects.new(f"part{k}", me))
        points.append(p[np.unique(tri)])
    points = np.concatenate(points)
    turn = Vector(settings["view"]).to_track_quat("Z", "Y")
    flat = points @ np.array(turn.to_matrix())
    lo, hi = flat.min(0), flat.max(0)
    middle = np.array(turn.to_matrix()) @ np.array([*(lo + hi)[:2] / 2, hi[2] + 10])
    camera = bpy.data.cameras.new("camera")
    camera.type, camera.ortho_scale, camera.clip_end = "ORTHO", float((hi - lo)[:2].max()) * 1.02, 1000
    eye = bpy.data.objects.new("camera", camera)
    eye.location, eye.rotation_euler = middle, turn.to_euler()
    scene.collection.objects.link(eye)
    scene.camera = eye
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy = settings["light"]
    lamp = bpy.data.objects.new("sun", sun)
    lamp.rotation_euler = Vector((.15, -.8, 1)).to_track_quat("Z", "Y").to_euler()
    scene.collection.objects.link(lamp)
    world = bpy.data.worlds.new("world")
    scene.world, world.use_nodes = world, True
    world.node_tree.nodes["Background"].inputs[1].default_value = .9
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.film_transparent = True
    scene.render.resolution_x = scene.render.resolution_y = SIZE * 20
    scene.view_settings.view_transform = "Standard"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.filepath = str(WORK / f"{unit}_render.png")
    bpy.ops.render.render(write_still=True)


def shrink(unit):
    """Trim the render, scale it to fit inside a one pixel margin and add a soft dark edge."""
    from PIL import Image, ImageFilter
    big = Image.open(WORK / f"{unit}_render.png").convert("RGBA")
    big = big.crop(big.getchannel("A").getbbox())
    scale = (SIZE - 2) / max(big.size)
    a = np.asarray(big.convert("RGBa").resize([max(1, round(v * scale)) for v in big.size], Image.BOX).convert("RGBA"))
    lit = a.copy()
    lit[..., :3] = 255 * (a[..., :3] / 255.) ** UNITS[unit]["lift"]
    small = Image.fromarray(lit).filter(ImageFilter.UnsharpMask(.6, 90, 0))
    small.putalpha(Image.fromarray(a[..., 3]))
    model = Image.new("RGBA", (SIZE, SIZE))
    model.paste(small, ((SIZE - small.width) // 2, (SIZE - small.height) // 2))
    edge = Image.new("RGBA", (SIZE, SIZE))
    edge.putalpha(model.getchannel("A").filter(ImageFilter.MaxFilter(3)).point(lambda v: int(v * .7)))
    return Image.alpha_composite(edge, model)


def save_dds(image, path):
    """Uncompressed ARGB8888, no mipmaps, like the other icons in state_modifiers."""
    header = np.zeros(32, "<u4")
    header[0] = int.from_bytes(b"DDS ", "little")
    header[1:6] = 124, 0x100F, SIZE, SIZE, SIZE * 4
    header[19:21] = 32, 0x41                                          # pixel format: RGB with alpha
    header[22:28] = 32, 0xFF0000, 0xFF00, 0xFF, 0xFF000000, 0x1000
    path.write_bytes(header.tobytes() + image.tobytes("raw", "BGRA"))


def main():
    from PIL import Image
    WORK.mkdir(parents=True, exist_ok=True)
    runs = []
    for unit in UNITS:
        extract(unit)
        runs.append(subprocess.Popen([BLENDER, "--factory-startup", "-b", "--python-exit-code", "1", "-P", __file__, "--", unit],
                                     stdout=subprocess.DEVNULL))
    assert not any([run.wait(100) for run in runs]), "Blender failed"
    sheet = Image.new("RGBA", (SIZE * 14 * len(UNITS), SIZE * 14), (62, 66, 70, 255))
    for k, unit in enumerate(UNITS):
        icon = shrink(unit)
        sheet.alpha_composite(icon.resize((SIZE * 12,) * 2, Image.NEAREST), (SIZE * 14 * k, 0))
        sheet.alpha_composite(icon, (SIZE * 14 * k + 8, SIZE * 12 + 8))
        if "--install" in sys.argv:
            target = ROOT / "gfx/interface/state_modifiers" / (UNITS[unit]["icon"] + ".dds")
            save_dds(icon, target)
            assert Image.open(target).convert("RGBA").tobytes() == icon.tobytes(), target
            print("wrote", target.relative_to(ROOT))
    sheet.save(ROOT / "agent_tools/output/presence_icons.png")


if __name__ == "__main__":
    if "--" in sys.argv:
        render(sys.argv[-1])
    else:
        main()
