"""Draw undesigned chassis icons: the light, medium and heavy tank hulls without their turrets, in every colour.

    python agent_tools/chassis_icons.py [--dest FOLDER]

Uses the textures from vehicle_camo.py, so run its prepare and paint stages first. The hull keeps the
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
    for scheme in V.SCHEMES:
        shutil.copy(V.CACHE / f"{name}_{scheme}.png", V.CACHE / f"{name}_hull_{scheme}.png")
    print(name, f"{faces.sum()} of {len(faces)} triangles kept")
    return np.ptp(arrays["p"][:, 2]) / np.ptp(a["p"][:, 2])


def undesigned(name, share, scheme):
    """The hull's icon, as long as the hull is in the designed tank's icon."""
    body = np.asarray(Image.open(V.ROOT / V.VEHICLES[name]["icon"].format(1)).convert("RGBA"))[..., 3] > 40
    body[34:, 108:] = False
    cols, rows = np.nonzero(body.any(0))[0], np.nonzero(body.any(1))[0]
    width = round((cols[-1] - cols[0]) * share)
    left = (body.shape[1] - width) // 2
    V.VEHICLES[f"{name}_hull"] = dict(frame=(left, left + width, rows[0], rows[-1]), size=body.shape)
    image = next(iter(V.icon(f"{name}_hull", scheme).values()))
    del V.VEHICLES[f"{name}_hull"]
    return image


def export(dest, schemes=None):
    """Save the icons from the last render, for install_camo.py."""
    dest.mkdir(parents=True, exist_ok=True)
    for name in TURRET:
        share = build(name)
        for scheme in schemes or V.SCHEMES:
            undesigned(name, share, scheme).save(dest / f"lok_{name}_undesigned_{scheme}.dds")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dest", type=Path)
    args = parser.parse_args()
    share = {name: build(name) for name in TURRET}
    schemes = list(V.SCHEMES)
    V.blender("render", {f"{n}_hull": dict(mesh=str(V.CACHE / f"{n}_hull.mesh"), view=V.SIDE, idle=None) for n in TURRET}, schemes=schemes)
    sheet = Image.new("RGB", (480 * len(schemes), 34 + len(TURRET) * 440), (102, 102, 68))
    draw = ImageDraw.Draw(sheet)
    for c, scheme in enumerate(schemes):
        draw.text((c * 480 + 12, 10), scheme.upper(), fill="white", font_size=18)
        for r, name in enumerate(TURRET):
            x, y = c * 480, 34 + r * 440
            sheet.paste(Image.open(V.CACHE / f"{name}_hull_{scheme}_view.png").convert("RGB"), (x, y))
            small = undesigned(name, share[name], scheme)
            big = small.resize((small.width * 2, small.height * 2), Image.LANCZOS)
            sheet.paste(small, (x + 12, y + 352), small)
            sheet.paste(big, (x + 176, y + 324), big)
            if not c:
                draw.text((10, y + 8), LABEL[name], fill=(20, 24, 30), font_size=18)
    path = V.OUTPUT / "proposal_chassis.png"
    sheet.save(path)
    print("Wrote", path)
    if args.dest:
        export(args.dest)


if __name__ == "__main__":
    main()
