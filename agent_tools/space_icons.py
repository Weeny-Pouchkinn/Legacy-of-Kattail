"""Satellite Bus and Habitat Module icons, rendered from downloaded models.

    python agent_tools/space_icons.py [look] [--install]    previews in agent_tools/output/space_icons

look renders several views of each model. Without it, the chosen view becomes the 146x60 equipment icon and the 40x24 icon of the
space panel; --install writes them into gfx/interface/olc. Needs Blender 4.3 (or BLENDER_EXE). The models are in agent_tools/data,
CC BY 4.0, credited in CREDITS.txt.
"""
import math
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "agent_tools/output/space_icons"
BLENDER = os.environ.get("BLENDER_EXE", "C:/Program Files/Blender Foundation/Blender 4.3/blender.exe")
# Name: model, parts left out (pieces of object names), camera turn and height in degrees, roll.
ICONS = {"satellite_bus": ("satria-1_satellite__indonesia_3d_model", ("Object_4", "Object_6", "Object_7", "Object_11", "Object_19", "Object_21", "Object_23", "Object_25"), (35, 20, 0)),
         "habitat_module": ("habitat_lander_pod", ("Object_4", "Object_5", "sunDirection"), (0, 10, 0))}
LOOKS = [(0, 10, 0), (35, 20, 0), (65, 25, 0), (-35, 15, 0)]
PANEL = {"satellite_bus": "bus", "habitat_module": "module"}


def render():
    import bpy
    from mathutils import Euler, Vector
    jobs = sys.argv[sys.argv.index("--") + 1:]
    for name, (model, drop, _) in ICONS.items():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(ROOT / f"agent_tools/data/{model}.glb"))
        for o in [o for o in bpy.data.objects if o.type == "MESH" and any(o.name == d or o.name.startswith(d + ".") for d in drop)]:
            bpy.data.objects.remove(o)
        bpy.context.view_layer.update()
        points = [o.matrix_world @ v.co for o in bpy.data.objects if o.type == "MESH" for v in o.data.vertices]
        scene = bpy.context.scene
        scene.render.engine, scene.cycles.samples, scene.render.film_transparent = "CYCLES", 64, True
        scene.cycles.use_denoising = True
        scene.view_settings.view_transform = "Standard"
        scene.world = bpy.data.worlds.new("w")
        scene.world.use_nodes = True
        scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.75, .8, .9, 1)
        scene.world.node_tree.nodes["Background"].inputs[1].default_value = .7
        camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
        camera.data.type, scene.camera = "ORTHO", camera
        camera.data.clip_end = 1e6
        sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        sun.data.energy, sun.data.angle = 4, .1
        scene.collection.objects.link(camera), scene.collection.objects.link(sun)
        for job in jobs:
            index, turn, high, roll = (float(v) for v in job.split(","))
            if int(index) >= 0 and list(ICONS)[int(index)] != name:
                continue
            e = Euler((math.radians(90 - high), 0, math.radians(turn)))
            m = e.to_matrix() @ Euler((0, 0, math.radians(roll))).to_matrix()
            flat = [m.transposed() @ p for p in points]
            lo, hi = [min(p[k] for p in flat) for k in range(3)], [max(p[k] for p in flat) for k in range(3)]
            w, h = hi[0] - lo[0], hi[1] - lo[1]
            camera.rotation_euler = m.to_euler()
            camera.location = m @ Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, hi[2] + 1 + (hi[2] - lo[2]) * .1))
            camera.data.ortho_scale = max(w, h)
            k = 560 / max(w, h)
            scene.render.resolution_x, scene.render.resolution_y = max(8, round(w * k)), max(8, round(h * k))
            sun.rotation_euler = (m @ Euler((math.radians(-40), math.radians(-35), 0)).to_matrix()).to_euler()
            scene.render.filepath = str(OUTPUT / f"{name}_{turn:g}_{high:g}_{roll:g}.png")
            bpy.ops.render.render(write_still=True)


def fit(image, size, gap=1):
    """Shrink to the size, keeping the shape, with a thin dark edge so it reads on any background."""
    from PIL import Image, ImageFilter
    image = image.crop(image.getbbox())
    k = min((size[0] - 2 * gap) / image.width, (size[1] - 2 * gap) / image.height)
    image = image.convert("RGBa").resize((max(1, round(image.width * k)), max(1, round(image.height * k))), Image.LANCZOS).convert("RGBA")
    page = Image.new("RGBA", size)
    page.alpha_composite(image, ((size[0] - image.width) // 2, (size[1] - image.height) // 2))
    edge = Image.new("RGBA", size, (8, 9, 12, 255))
    edge.putalpha(page.getchannel("A").filter(ImageFilter.MaxFilter(3)).point(lambda a: a * 7 // 10))
    edge.alpha_composite(page)
    return edge


def main():
    from PIL import Image
    OUTPUT.mkdir(parents=True, exist_ok=True)
    look = "look" in sys.argv
    jobs = [f"-1,{t},{h},{r}" for t, h, r in LOOKS] if look else [f"{i},{t},{h},{r}" for i, (_, _, (t, h, r)) in enumerate(ICONS.values())]
    run = subprocess.run([BLENDER, "-b", "--python-exit-code", "1", "-P", __file__, "--", *jobs], capture_output=True, text=True, errors="replace")
    if run.returncode:
        sys.exit(run.stdout[-2000:] + run.stderr[-3000:])
    sheet = Image.new("RGBA", (620, 320 if look else 160), (62, 66, 58, 255))
    for row, (name, (_, _, view)) in enumerate(ICONS.items()):
        for col, (t, h, r) in enumerate(LOOKS if look else [view]):
            image = Image.open(OUTPUT / f"{name}_{t:g}_{h:g}_{r:g}.png").convert("RGBA")
            big, small = fit(image, (146, 60)), fit(image, (40, 24), 0)
            sheet.alpha_composite(big, (5 + 153 * col, 10 + row * (150 if look else 75)))
            sheet.alpha_composite(small, (5 + 153 * col, 80 + row * 150) if look else (170, 25 + row * 75))
            if "--install" in sys.argv and not look:
                big.save(ROOT / f"gfx/interface/olc/equipment/{name}_equipment.png")
                small.save(ROOT / f"gfx/interface/olc/lok_olc_icon_{PANEL[name]}.png")
    sheet.resize((sheet.width * 2, sheet.height * 2)).save(OUTPUT / "sheet.png")
    print("Drew", OUTPUT / "sheet.png")


if __name__ == "__main__":
    render() if "bpy" in sys.modules or "--" in sys.argv else main()
