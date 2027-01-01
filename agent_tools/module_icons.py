"""Draw tank designer module icons from the mod's models, in the blue steel of the game's own suspension icons.

    python agent_tools/module_icons.py             preview beside the game's icons, agent_tools/output/module_icons.png
    python agent_tools/module_icons.py --install   the icons in ICONS
    python agent_tools/module_icons.py --check     compare every module icon that the mod's sprites use with LIMITS

Needs the posed models of "project_icons.py pose". The legs are those of Lagst's Light Assault Mech, credited in CREDITS.txt. The thermobaric launcher
is rran81's, credited there too, and needs tos_model.npz of build_thermobaric.py.
"""
import re
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation, gaussian_filter

import blueprint_lines as B
import project_icons as P

MODULES = "gfx/interface/equipmentdesigner/tanks/modules/"
SIZE, SCALE = (56, 42), 8
# Canvas: widest and tallest drawing on it, measured on the game's 115 module icons.
LIMITS = {(56, 42): (56, 40), (76, 42): (64, 40), (70, 43): (66, 41)}
STEEL = ("tank_module_torsion_bar", "tank_module_christie_suspension", "tank_module_bogie_suspension")


def ramp():
    """The game's steel from dark to light, by brightness."""
    pixels = np.concatenate([np.asarray(Image.open(P.GAME / MODULES / f"{n}.dds").convert("RGBA")).reshape(-1, 4) for n in STEEL])
    pixels = pixels[pixels[:, 3] > 250][:, :3].astype(float)
    pixels = pixels[np.argsort(pixels.sum(1))]
    return np.array([part.mean(0) for part in np.array_split(pixels, 24)])


def legs():
    parts = [P.model("assault_mech", only=("hipL", "hipR", "kneeL", "kneeR", "footL", "footR"))]
    parts.append(P.moved(P.lathe([(-1.5, 0), (-1.5, .55), (-1.1, .75), (1.1, .75), (1.5, .55), (1.5, 0)], 24, axis="x"), to=(0, 5.6, -.4)))
    parts.append(P.lathe([(5.6, .8), (6.5, .8), (6.5, 1.5), (6.9, 1.5), (6.9, 0)], 28) + [0, 0, -.4])
    return np.concatenate(parts)


def draw(tri, view, box, canvas=SIZE, paint=None):
    """box: left, top, right and bottom of the drawing in the finished icon. paint(points) gives the colour of each point
    of the model and how much of it covers the metal, so that markings follow the surface and take its light."""
    model = tri
    w, h = canvas[0] * SCALE, canvas[1] * SCALE
    q = B.project(tri, *view)
    lo, hi = q[..., :2].min((0, 1)), q[..., :2].max((0, 1))
    area = np.array(box) * SCALE
    size = min((area[2] - area[0]) / (hi[0] - lo[0]), (area[3] - area[1]) / (hi[1] - lo[1]))
    q = (q - [*(lo + hi) / 2, 0]) * size + [(area[0] + area[2]) / 2, (area[1] + area[3]) / 2, 0]
    depth, face = B.raster(q, w, h)
    solid = face >= 0
    n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    n = n * np.where(n[:, 2:] < 0, -1, 1)
    # Light from the top left, and a weak one from the right that lifts the shadows.
    light = .16 + .78 * (n @ (np.array([-.5, -.66, .56]))).clip(0) + .2 * (n @ np.array([.85, .1, .5])).clip(0)
    tone = np.where(solid, light[face], 0)
    near = np.where(solid, depth, depth[solid].min())
    tone *= 1 - (.55 * ((gaussian_filter(near, SCALE) - near) / (size * .5)).clip(0, 1))  # Darker where something stands in front.
    # Spread over the whole ramp, with edges picked out, as the game's icons are.
    first, last = np.percentile(tone[solid], (6, 97))
    tone = ((tone - first) / (last - first)).clip(0, 1) ** 1.15
    tone = np.where(solid, tone + .7 * (tone - gaussian_filter(tone, .8 * SCALE)), 0)
    colours = ramp()
    place = (tone.clip(0, 1) * (len(colours) - 1))
    low = place.astype(int).clip(0, len(colours) - 2)
    rgb = colours[low] + (place - low)[..., None] * (colours[low + 1] - colours[low])
    if paint:
        gy, gx = np.nonzero(solid)
        a, b, c = np.moveaxis(q[face[gy, gx]], 1, 0)
        e, f, g = (b - a)[:, :2], (c - a)[:, :2], np.stack([gx, gy], -1) + .5 - a[:, :2]
        det = e[:, 0] * f[:, 1] - e[:, 1] * f[:, 0]
        s, t = ((g[:, 0] * f[:, 1] - g[:, 1] * f[:, 0]) / det)[:, None], ((e[:, 0] * g[:, 1] - e[:, 1] * g[:, 0]) / det)[:, None]
        a, b, c = np.moveaxis(model[face[gy, gx]], 1, 0)
        colour, cover = paint(a + s * (b - a) + t * (c - a))
        lit = colour * (.5 + .65 * tone.clip(0, 1)[gy, gx, None])
        rgb[gy, gx] += (lit - rgb[gy, gx]) * cover[:, None]
    line = binary_dilation(solid, iterations=round(1.1 * SCALE)).astype(float)
    shadow = gaussian_filter(np.roll(line, (SCALE, SCALE), (0, 1)), 1.2 * SCALE) * .45
    alpha = np.maximum(line, shadow)
    page = np.dstack([np.where(solid[..., None], rgb, (9, 14, 20)), alpha * 255]).clip(0, 255).astype(np.uint8)
    return Image.fromarray(page).convert("RGBa").resize(canvas, Image.LANCZOS).convert("RGBA")


def legged():
    return draw(legs(), (-38, 12), (3, 4.2, 53, 37.8))


def lifted(tri, degrees, up, ahead):
    """Raise a launcher box about a hinge."""
    c, s = np.cos(np.radians(degrees)), np.sin(np.radians(degrees))
    y, z = tri[..., 1] - up, tri[..., 2] - ahead
    return np.stack([tri[..., 0], up + y * c + z * s, ahead - y * s + z * c], -1)


def launcher(kind):
    """The rocket box on the TOS-1A's mount, or a heavier six-tube launcher with a sight on the same mount."""
    d = np.load(P.ROOT / "agent_tools/cache/vehicle_camo/tos_model.npz")
    part = lambda *names: d["p"][d["tri"][np.isin(d["part"], names)]].astype(float) * [1, 1, -1]  # Its nose points to -z.
    mount = part("mount")
    pipe = lambda x, y, z0, z1, r: P.lathe([(z0, 0), (z0, r), (z1, r), (z1, r * .74), (z1 - .5, r * .7), (z1 - .5, 0)], 20, axis="z") + [x, y, 0]
    if kind == "projector":  # Fewer and larger tubes than the real box, or they vanish at this size.
        shapes = [P.box((0, 2.25, -.5), (2.6, 1.5, 4.1))]
        shapes += [pipe(x, y, 1.4, 1.75, .22) for x in (-.99, -.495, 0, .495, .99) for y in (1.78, 2.25, 2.72)]
        return np.concatenate([mount, lifted(np.concatenate(shapes), 14, 1.5, -2.45)])
    shapes = [P.box((0, 2.35, -.8), (2.3, 1.2, 3))]
    for x in (-.74, 0, .74):
        for y in (2.07, 2.65):
            shapes.append(pipe(x, y, -2.45, 1.75, .27))
            shapes.append(pipe(x, y, 1.4, 1.6, .34))
    shapes += [P.box((0, 3.05, -.6), (.3, .3, .3)), P.box((0, 3.4, -.6), (.9, .45, .8))]  # The sight.
    return np.concatenate([mount, lifted(np.concatenate(shapes), 14, 1.5, -2.45)])


def badge(icon, name):
    """The game's flame and gold numeral, taken from its own flamethrower icon."""
    theirs = np.asarray(Image.open(P.GAME / MODULES / f"{name}.dds").convert("RGBA")).astype(int)
    warm = (theirs[..., 0] > theirs[..., 2] + 70) & (theirs[..., 3] > 120)
    page = np.asarray(icon).copy()
    rim = binary_dilation(warm, iterations=1) & ~warm
    page[rim] = (9, 14, 20, 255)
    page[warm] = theirs[warm]
    return Image.fromarray(page)


def projector(kind, numeral=None):
    view = (-48, 12) if kind == "breacher" else (-33, 13)
    if numeral is None:
        return draw(launcher(kind), view, (3, 5, 53, 38), (56, 42))
    return badge(draw(launcher(kind), view, (9, 3.5, 58, 37), (70, 43)), numeral)


# The last three replace the game's pictures by file name: Thermobaric Assault Projector, Programmable Breaching System and their slot.
ICONS = {
    "lok_legged_locomotion": legged,
    "tank_module_flamethrower": lambda: projector("projector", "tank_module_flamethrower"),
    "tank_module_flamethrower_2": lambda: projector("breacher", "tank_module_flamethrower_2"),
    "EMI_tank_flamethrower": lambda: projector("projector"),
}


def fault(image):
    """Why an icon does not fit the designer's slot, or None."""
    if image.size not in LIMITS:
        return f"canvas {image.size[0]}x{image.size[1]}, not one of the game's"
    y, x = np.nonzero(np.asarray(image.convert("RGBA"))[..., 3] > 60)
    w, h = np.ptp(x) + 1, np.ptp(y) + 1
    most = LIMITS[image.size]
    return f"drawing {w}x{h}, at most {most[0]}x{most[1]}" if w > most[0] or h > most[1] else None


def check():
    text = "".join(p.read_text("utf-8-sig", errors="replace") for p in (P.ROOT / "interface").glob("*.gfx"))
    bad = 0
    for name in sorted(set(re.findall(MODULES + r"([\w.]+)", text))):
        file = P.ROOT / MODULES / name
        if file.exists() and (why := fault(Image.open(file))):
            bad += 1
            print(name, why)
    print(bad, "module icons do not fit")
    return bad > 0


def main():
    if "--check" in sys.argv:
        return check()
    icons = {name: make() for name, make in ICONS.items()}
    for name, icon in icons.items():
        assert not fault(icon), (name, fault(icon))
        if "--install" in sys.argv:
            icon.save(P.ROOT / MODULES / f"{name}.dds")
            print("Wrote", name)
    others = [Image.open(P.GAME / MODULES / f"{n}.dds").convert("RGBA") for n in (*STEEL, "tank_module_flamethrower", "tank_module_flamethrower_2")]
    shown = [*icons.values(), *others]
    page = Image.new("RGB", (len(shown) * 220, 190), (62, 66, 58))
    for i, image in enumerate(shown):
        big = image.resize((image.width * 3, image.height * 3), Image.LANCZOS)
        page.paste(big, (i * 220 + 4, 4), big)
        page.paste(image, (i * 220 + 70, 140), image)
    page.save(P.ROOT / "agent_tools/output/module_icons.png")


if __name__ == "__main__":
    sys.exit(main())
