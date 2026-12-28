"""Draw undesigned chassis icons: the light, medium and heavy tank hulls without their turrets, in plain grey.

    python agent_tools/chassis_icons.py [--dest FOLDER]

Uses the grey textures from vehicle_camo.py, so run its prepare and paint stages first. The hull keeps the
scale it has in the designed tank's icon. Results go to agent_tools/output/vehicle_camo/proposal_chassis.png.
"""
import argparse
from pathlib import Path
import shutil

import numpy as np
from PIL import Image, ImageDraw

import vehicle_camo as V

# Bones that carry the turret and gun in each source model.
TURRET = {"light_tank": (2, 3, 4), "medium_tank": (2, 3), "heavy_tank": (2, 3)}
LABEL = {"light_tank": "Light (Bradley hull)", "medium_tank": "Medium (Leopard 2 hull)", "heavy_tank": "Heavy (Siegebreaker hull)"}


def build(name):
    """Write the hull mesh and return its share of the whole tank's length."""
    data, a = V.read_mesh(V.CACHE / f"{name}.mesh")
    bone = a["ix"][np.arange(len(a["ix"])), a["w"].argmax(1)]
    faces = ~np.isin(bone[a["tri"]], TURRET[name]).any(1)
    # Antennas and other thin rods on the hull would shrink the icon.
    part = V.parts(a["p"], a["tri"])
    top = a["p"][np.unique(a["tri"][faces])][:, 1]
    for k in np.unique(part[faces]):
        q = a["p"][np.unique(a["tri"][part == k])]
        if np.ptp(q[:, 1]) > 6 * max(np.ptp(q[:, 0]), np.ptp(q[:, 2])) and q[:, 1].max() > np.quantile(top, .99):
            faces &= part != k
    used, tri = np.unique(a["tri"][faces], return_inverse=True)
    arrays = {k: v[used] for k, v in a.items() if k != "tri"}
    arrays["tri"] = tri.reshape(-1, 3).astype("<i4")
    V.write_mesh(V.CACHE / f"{name}_hull.mesh", data, arrays, "hull.dds")
    shutil.copy(V.CACHE / f"{name}_grey.png", V.CACHE / f"{name}_hull_grey.png")
    print(name, f"{faces.sum()} of {len(faces)} triangles kept")
    return np.ptp(arrays["p"][:, 2]) / np.ptp(a["p"][:, 2])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dest", type=Path)
    args = parser.parse_args()
    share = {name: build(name) for name in TURRET}
    V.blender("render", {f"{n}_hull": dict(mesh=str(V.CACHE / f"{n}_hull.mesh"), view=V.SIDE, idle=None) for n in TURRET}, schemes=["grey"])
    sheet = Image.new("RGB", (1290, 34 + 3 * 330), (102, 102, 68))
    draw = ImageDraw.Draw(sheet)
    for x, text in ((12, "HULL"), (500, "CURRENT UNDESIGNED"), (760, "NEW UNDESIGNED"), (1020, "DESIGNED, GREY")):
        draw.text((x, 8), text, fill="white", font_size=18)
    for r, name in enumerate(TURRET):
        full = V.icon(name, "grey")[1]
        spec = V.VEHICLES[name]
        body = np.asarray(Image.open(V.ROOT / spec["icon"].format(1)).convert("RGBA"))[..., 3] > 40
        body[34:, 108:] = False
        cols, rows = np.nonzero(body.any(0))[0], np.nonzero(body.any(1))[0]
        width = round((cols[-1] - cols[0]) * share[name])
        left = (body.shape[1] - width) // 2
        V.VEHICLES[f"{name}_hull"] = dict(frame=(left, left + width, rows[0], rows[-1]), size=body.shape)
        new = next(iter(V.icon(f"{name}_hull", "grey").values()))
        if args.dest:
            args.dest.mkdir(parents=True, exist_ok=True)
            new.save(args.dest / f"lok_{name}_undesigned.dds")
        y = 34 + r * 330
        sheet.paste(Image.open(V.CACHE / f"{name}_hull_grey_view.png").convert("RGB"), (0, y))
        draw.text((10, y + 8), LABEL[name], fill=(20, 24, 30), font_size=18)
        old = Image.open(V.ROOT / V.PROFILES / f"lok_{name}_1_tech.dds").convert("RGBA")
        for x, image in ((500, old), (760, new), (1020, full)):
            sheet.paste(image, (x, y + 30), image)
            big = image.resize((image.width * 3 // 2, image.height * 3 // 2), Image.LANCZOS)
            sheet.paste(big, (x, y + 150), big)
    path = V.OUTPUT / "proposal_chassis.png"
    sheet.save(path)
    print("Wrote", path)


if __name__ == "__main__":
    main()
