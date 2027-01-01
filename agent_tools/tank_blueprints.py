"""Draw the tank designer's white line drawings from the mod's own vehicle models.

Lines are the outlines, overlaps and hard edges of each model seen from the side, so they always
match it. Every drawing comes with the overlays that light up when hovering a part: flat shapes for
the gun, turret and suspension, and pointer lines for the armour and engine.

    python agent_tools/tank_blueprints.py pose [--only NAME]     needs vehicle_camo.py prepare first
    python agent_tools/tank_blueprints.py draw [--only NAME] [--ruler]
    python agent_tools/tank_blueprints.py export --dest FOLDER
    python agent_tools/tank_blueprints.py project  special project icons, straight into the mod

The sheet goes to agent_tools/output/vehicle_camo/review_blueprints.png.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_dilation, binary_fill_holes, binary_opening

import vehicle_camo as V

SIZE = (508, 248)
SCALE = 4
LEFT, RIGHT, TOP, GROUND = 40, 470, 40, 211  # Room the base game's drawings use.
FILL = (150, 160, 240, 150)
# Areas are in picture pixels: a box (left, top, right, bottom) or a list of polygon points, cut to the
# vehicle's own shape. Use draw --ruler to read them off. armor and engine are the points that the
# pointer lines touch. Land cruisers and the super-heavy mech have their own set of part slots.
# Earlier parts cover later ones. top lowers the highest point of a drawing whose gun would cross the corner sketch.
SETTINGS = ("solid", "top")
W, H = SIZE
DRAWINGS = {
    "light_tank": dict(gun=[(285, 100, W, 137)], turret=[(160, 60, 285, 137)], suspension=[(0, 181, W, H)], armor=(362, 152), engine=(150, 139)),
    "light_spaa": dict(gun=[(336, 100, W, 128)], turret=[(150, 20, 352, 135)], suspension=[(0, 157, W, H)], armor=(376, 152), engine=(125, 139)),
    "light_spg": dict(gun=[(252, 77, W, 94)], turret=[(108, 40, 310, 103)], suspension=[(0, 148, W, H)], armor=(390, 132), engine=(98, 108)),
    "medium_tank": dict(gun=[(331, 110, W, 140)], turret=[(80, 100, 331, 141)], suspension=[(0, 171, W, H)], armor=(345, 148), engine=(56, 146)),
    "medium_spaa": dict(gun=[[(258, 97), (436, 34), (442, 48), (262, 115)]], turret=[(160, 30, 378, 148)], suspension=[(0, 183, W, H)],
                        armor=(400, 160), engine=(90, 148)),
    "medium_spg": dict(gun=[(256, 66, W, 101)], turret=[(70, 55, 256, 121)], suspension=[(0, 149, W, H)], armor=(386, 141), engine=(82, 128)),
    "heavy_tank": dict(gun=[(282, 130, W, 155)], turret=[(100, 110, 282, 156)], suspension=[(0, 190, W, H)], armor=(338, 176), engine=(62, 160)),
    "atomic_tank": dict(gun=[(264, 95, W, 126)], turret=[(30, 40, 264, 137)], suspension=[(0, 180, W, H)], armor=(338, 152), engine=(98, 148)),
    # The tanks above with floats and snorkels.
    "light_amphibious": dict(gun=[(296, 115, W, 132)], turret=[(180, 60, 296, 137)], suspension=[(122, 181, W, H)], armor=(362, 152), engine=(150, 139)),
    "medium_amphibious": dict(gun=[(368, 126, W, 142)], turret=[(112, 100, 368, 143)], suspension=[(92, 171, W, H)], armor=(345, 152), engine=(140, 150)),
    "heavy_amphibious": dict(gun=[(282, 143, W, 160)], turret=[(120, 110, 282, 160)], suspension=[(80, 190, W, H)], armor=(338, 176), engine=(140, 165)),
    # The rocket box is the weapon and the mount below it the turret.
    "light_thermobaric": dict(gun=[[(164, 63), (303, 33), (312, 72), (240, 92), (192, 107), (178, 100)]], turret=[(120, 60, 320, 127)], suspension=[(0, 180, W, H)],
                              armor=(345, 150), engine=(136, 145)),
    "medium_thermobaric": dict(gun=[[(160, 64), (314, 33), (321, 75), (240, 95), (190, 111), (172, 104)]], turret=[(120, 60, 330, 139)], suspension=[(0, 172, W, H)],
                               armor=(345, 151), engine=(124, 150)),
    "heavy_thermobaric": dict(gun=[[(116, 52), (343, 32), (351, 82), (232, 98), (126, 104)]], turret=[(60, 60, 360, 141)], suspension=[(0, 180, W, H)],
                              armor=(345, 151), engine=(100, 150)),
    "heavy_spg": dict(top=56, turret=[[(113, 118), (160, 114), (167, 101), (180, 81), (202, 80), (245, 141), (254, 146), (254, 149), (116, 149)]],
                      gun=[(100, 40, W, 122)], suspension=[(90, 188, W, H)], armor=(395, 163), engine=(92, 152)),
    "atomic_spg": dict(turret=[[(80, 40), (225, 40), (232, 82), (242, 131), (80, 131)]], gun=[(225, 60, W, 116)], suspension=[(0, 180, W, H)],
                       armor=(338, 145), engine=(64, 140)),
    "atomic_mech": dict(solid=False, gun=[(292, 74, 360, 106)], turret=[(150, 20, 330, 104)], suspension=[(0, 104, W, H)], armor=(278, 64), engine=(212, 72)),
    "landcruiser": dict(main_armament=[(105, 20, 430, 85)], secondary_armament=[(320, 94, 418, 119)],
                        additional_armament=[(222, 122, 334, 138), (44, 84, 112, 104)], structural_features=[(0, 139, W, 197)],
                        suspension=[(0, 197, W, H)]),
    "light_mech": dict(solid=False, gun=[(226, 56, 288, 80)], turret=[(150, 20, 330, 124)], suspension=[(0, 124, W, H)], armor=(300, 94), engine=(219, 78)),
    "assault_mech": dict(solid=False, gun=[(166, 80, 214, 142), (306, 86, 346, 156)], turret=[(150, 20, 346, 130)], suspension=[(214, 130, 306, 175), (0, 160, W, H)],
                         armor=(300, 66), engine=(212, 56)),
    "heavy_mech": dict(solid=False, gun=[(284, 92, 332, 118)], turret=[(198, 56, 300, 112)], suspension=[(0, 20, 198, H), (300, 20, W, H), (198, 112, 300, H)],
                       armor=(262, 72), engine=(206, 74)),
    "super_heavy_mech": dict(solid=False, main_armament=[(272, 58, 304, 158)], secondary_armament=[(206, 58, 238, 162)], additional_armament=[(238, 30, 274, 63)],
                             structural_features=[(238, 63, 272, 124)], suspension=[(0, 124, 206, H), (238, 124, 272, H), (0, 162, W, H)]),
}
# These are drawn on the move: their guns stand high when idle and would cross the armour sketch in the corner.
LOWERED = ("heavy_spg", "atomic_spg")
# Special project icons drawn from a model.
PROJECTS = {"atomic_tank": "gfx/interface/special_project/project_icons/lok_sp_atomic_tank.dds"}


def pose(names):
    jobs = []
    for name in names:
        idle = V.VEHICLES[name].get("idle") if name not in LOWERED else V.CACHE / f"{name}_move"
        jobs.append(dict(name=name, mesh=str(V.CACHE / f"{name}.mesh"), idle=str(V.UNITS / f"{idle}.anim") if idle else None,
                         out=str(V.CACHE / f"{name}_posed.npz")))
    listing = V.CACHE / "posed.json"
    listing.write_text(json.dumps(jobs))
    script = Path(__file__).with_name("tank_blueprints_blender.py")
    run = subprocess.run([str(V.BLENDER), "-b", "--python-exit-code", "1", "-P", str(script), "--", str(listing)],
                         capture_output=True, text=True, errors="replace")
    if run.returncode:
        raise SystemExit((run.stdout + run.stderr)[-2000:])
    print("Posed", len(jobs), "vehicles")


def project(name):
    """Screen x to the right, y down and depth towards the viewer, for each triangle corner."""
    tri = np.load(V.CACHE / f"{name}_posed.npz")["tri"].astype(float)
    # Blender turns the model: its nose points to +y or -y and up is z. Views use the game's axes.
    points = np.stack([tri[..., 0], tri[..., 2], -tri[..., 1]], -1)
    d = np.array(V.VEHICLES[name].get("view", (-1, 0, 0)), float)
    if "view" not in V.VEHICLES[name]:
        d = np.array((-1., 0, 0))
    else:
        d = np.array((d[0], d[2], -d[1]))
    d /= np.linalg.norm(d)
    right = np.cross((0, 1, 0), d)
    right /= np.linalg.norm(right)
    up = np.cross(d, right)
    return np.stack([points @ right, -(points @ up), points @ d], -1), np.cross(points[:, 1] - points[:, 0], points[:, 2] - points[:, 0])


def raster(q, normal):
    w, h = SIZE[0] * SCALE, SIZE[1] * SCALE
    depth, face = np.full((h, w), -1e9), np.full((h, w), -1)
    for i, x in enumerate(q):
        lo = np.floor(x[:, :2].min(0)).astype(int).clip(0)
        hi = np.ceil(x[:, :2].max(0)).astype(int) + 1
        x1, y1 = min(hi[0], w), min(hi[1], h)
        if x1 <= lo[0] or y1 <= lo[1]:
            continue
        gx, gy = np.meshgrid(np.arange(lo[0], x1) + .5, np.arange(lo[1], y1) + .5)
        e, f = x[1] - x[0], x[2] - x[0]
        det = e[0] * f[1] - e[1] * f[0]
        if abs(det) < 1e-6:
            continue
        a = ((gx - x[0, 0]) * f[1] - (gy - x[0, 1]) * f[0]) / det
        b = ((gy - x[0, 1]) * e[0] - (gx - x[0, 0]) * e[1]) / det
        z = x[0, 2] + a * e[2] + b * f[2]
        view = np.s_[lo[1]:y1, lo[0]:x1]
        hit = (a >= 0) & (b >= 0) & (a + b <= 1) & (z > depth[view])
        depth[view][hit] = z[hit]
        face[view][hit] = i
    unit = normal / np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-9)
    return depth, face, unit


def lines(depth, face, unit, length):
    """Pixels where the outline, the depth or the surface direction changes."""
    solid = face >= 0
    n = unit[face] * solid[..., None]
    mark = np.zeros(solid.shape, bool)
    for axis in (0, 1):
        a, b = np.roll(solid, 1, axis), solid
        mark |= a != b
        both = a & b
        before, after = np.roll(depth, 1, axis), np.roll(depth, -1, axis)
        bend = np.abs(before + after - 2 * depth)
        mark |= both & np.roll(solid, -1, axis) & (bend > length * .008)
        turn = np.abs((n * np.roll(n, 1, axis)).sum(-1))
        mark |= both & (turn < .86)
    mark[0], mark[:, 0] = False, False
    return mark, solid


def shrink(mask):
    h, w = mask.shape
    return mask.reshape(h // SCALE, SCALE, w // SCALE, SCALE).mean((1, 3))


def picture(alpha, colour=(255, 255, 255)):
    image = np.zeros((SIZE[1], SIZE[0], 4), np.uint8)
    image[..., :3] = colour
    image[..., 3] = (alpha.clip(0, 1) * 255).round()
    image[image[..., 3] == 0] = 0
    return Image.fromarray(image)


def draw(name):
    spec = DRAWINGS[name]
    q, normal = project(name)
    low, high = q[..., :2].min((0, 1)), q[..., :2].max((0, 1))
    # Fit the body and let thin aerials reach above it.
    body = q[(np.ptp(q[..., 0], axis=1) + np.ptp(q[..., 1], axis=1)) > 0]
    wide = [np.ptp(body[(body[..., 1].min(1) <= y) & (body[..., 1].max(1) >= y)][..., 0]) if ((body[..., 1].min(1) <= y) & (body[..., 1].max(1) >= y)).any() else 0
            for y in np.linspace(low[1], high[1], 120)]
    first = np.nonzero(np.array(wide) > (high[0] - low[0]) * .08)[0][0]
    top = np.linspace(low[1], high[1], 120)[first]
    size = min((RIGHT - LEFT) / (high[0] - low[0]), (GROUND - spec.get("top", TOP)) / (high[1] - top))
    middle = (LEFT + RIGHT) / 2 - size * (low[0] + high[0]) / 2
    q = q.copy()
    q[..., 0] = (q[..., 0] * size + middle) * SCALE
    q[..., 1] = (GROUND + (q[..., 1] - high[1]) * size) * SCALE
    depth, face, unit = raster(q, normal)
    mark, solid = lines(depth, face, unit, np.ptp(q[..., 2]))
    alpha = shrink(binary_dilation(mark, iterations=1)) * 1.35
    drawn = dict(blueprint=picture(alpha))
    shape, taken = binary_fill_holes(solid) if spec.get("solid", True) else solid, np.zeros(solid.shape, bool)
    for part, areas in spec.items():
        if part in SETTINGS:
            continue
        if part in ("armor", "engine"):
            # The base game's pointers start at the small armour and engine sketches in the corners.
            start = (404, 62) if part == "armor" else (84, 52)
            corner = (404, (62 + areas[1]) / 2) if part == "armor" else (max(84, min(107, areas[0])), 74)
            canvas = Image.new("L", (W * SCALE, H * SCALE))
            ImageDraw.Draw(canvas).line([(a * SCALE, b * SCALE) for a, b in (start, corner, areas)], fill=255, width=SCALE)
            drawn[part] = picture(shrink(np.asarray(canvas) / 255.))
            continue
        canvas = Image.new("1", (W * SCALE, H * SCALE))
        for area in areas:
            corners = area if isinstance(area, list) else [(area[0], area[1]), (area[2], area[1]), (area[2], area[3]), (area[0], area[3])]
            ImageDraw.Draw(canvas).polygon([(a * SCALE, b * SCALE) for a, b in corners], fill=1)
        area = np.asarray(canvas) & shape & ~taken
        taken |= area
        if part == "turret":
            area = binary_opening(area, iterations=6)  # Drops aerials.
        drawn[part] = picture(shrink(area) * FILL[3] / 255, FILL[:3])
    folder = V.CACHE / "blueprints"
    folder.mkdir(parents=True, exist_ok=True)
    for part, image in drawn.items():
        image.save(folder / f"{name}_{part}.png")
    return name


def project_icon(name, file):
    """The model as the thin line drawing that special projects use, 161 by 98 pixels."""
    global SIZE
    q, normal = project(name)
    low, high = q[..., :2].min((0, 1)), q[..., :2].max((0, 1))
    full, SIZE = SIZE, (161, 98)
    size = min(143 / (high[0] - low[0]), 76 / (high[1] - low[1]))
    q[..., :2] = ((q[..., :2] - (low + high) / 2) * size + np.array(SIZE) / 2) * SCALE
    q[..., 2] *= size * SCALE
    depth, face, unit = raster(q, normal)
    mark, _ = lines(depth, face, unit, np.ptp(q[..., 2]))
    icon = picture(shrink(binary_dilation(mark, iterations=1)) * .95, (222, 222, 222))
    SIZE = full
    icon.save(V.ROOT / file)
    print("Wrote", file)


def sheet(names, ruler):
    """Each drawing alone and with all of its overlays, on the designer's own background."""
    w, h = SIZE
    back = Image.open(V.GAME / "gfx/interface/equipmentdesigner/tanks/generic_tank_blueprint_background.dds").convert("RGBA")
    shared = [Image.open(V.GAME / f"gfx/interface/equipmentdesigner/tanks/generic_tank_{n}.dds").convert("RGBA") for n in ("armor", "engine")]
    image = Image.new("RGB", (w * 4 + 18, (h + 6) * ((len(names) + 1) // 2)), (30, 30, 34))
    for k, name in enumerate(names):
        for c in range(2):
            tile = back.copy()
            for part in ["blueprint"] + ([p for p in DRAWINGS[name] if p not in SETTINGS] if c else []):
                tile.alpha_composite(Image.open(V.CACHE / "blueprints" / f"{name}_{part}.png"))
            if c and "armor" in DRAWINGS[name]:
                for extra in shared:
                    tile.alpha_composite(extra)
            pen = ImageDraw.Draw(tile)
            pen.text((130, 8), V.VEHICLES[name]["label"], fill="white", font_size=15)
            if ruler and not c:
                for t in range(11):
                    pen.line([(LEFT + 43 * t, 0), (LEFT + 43 * t, h)], fill=(255, 80, 80, 90))
                    pen.line([(0, GROUND - 17.1 * t), (w, GROUND - 17.1 * t)], fill=(80, 255, 80, 90))
            image.paste(tile.convert("RGB"), ((k % 2) * (w * 2 + 12) + c * (w + 2), k // 2 * (h + 6)))
    image.save(V.OUTPUT / "review_blueprints.png")
    print("Wrote", V.OUTPUT / "review_blueprints.png")


def export(names, dest):
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    for name in names:
        for path in sorted((V.CACHE / "blueprints").glob(f"{name}_*.png")):
            Image.open(path).save(dest / f"lok_{path.stem}.dds")
    print("Wrote drawings to", dest)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("stage", choices=["pose", "draw", "export", "project"])
    parser.add_argument("--only", nargs="*", default=list(DRAWINGS), choices=list(DRAWINGS))
    parser.add_argument("--dest")
    parser.add_argument("--ruler", action="store_true", help="show tenths, for setting DRAWINGS")
    args = parser.parse_args()
    if args.stage == "pose":
        pose(args.only)
    elif args.stage == "project":
        for name, file in PROJECTS.items():
            project_icon(name, file)
    elif args.stage == "draw":
        with ProcessPoolExecutor(4) as pool:
            print("Drew", ", ".join(pool.map(draw, args.only)))
        sheet(args.only, args.ruler)
    else:
        export(args.only, args.dest)


if __name__ == "__main__":
    main()
