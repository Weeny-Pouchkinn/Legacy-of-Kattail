"""Large pictures of the mod's vehicles from eight sides, as raw material for focus icons.

    python agent_tools/focus_assets.py [NAME ...] [--looks tint paint] [--library]

Draws the models of mio_icons.py in the style of the user's focus icon pieces: dark photographed metal with a soft black halo.
The look "tint" makes them grey, and green for land, red for aircraft and blue for ships. "paint" gives their default colours in
the game: woodland camouflage, light grey aircraft, and grey ships with a red bottom. Transparent 512x512 PNGs go to
agent_tools/output/focus_assets/<grey|colour|paint>/<name>_<view>.png, the same at the size of the pieces (about 100 pixels) to
<grey|colour|paint>_small, the preview sheets next to those folders. With names, only those are drawn, into sheet_test_*.png.
--library draws nothing and copies the finished pictures at 256 pixels into the Painter's focus icon library, see LIBRARY.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import distance_transform_edt, gaussian_filter, maximum_filter, zoom
from scipy.special import ndtr

import mio_icons as M

OUTPUT = M.V.ROOT / "agent_tools/output/focus_assets"
SIDE = 512
LOOKS = {"tint": ("grey", "colour"), "paint": ("paint",)}
# Folders of the Painter's library, whose pictures never need to be larger than the icon (100x88).
LIBRARY_SIDE = 256
LIBRARY_DIR = M.V.ROOT / "legacy_of_kattail_painter/painter_data/focus_icon_library"
LIBRARY = {("grey", "land"): "equip_greyscale_land", ("grey", "air"): "equip_greyscale_planes", ("grey", "sea"): "equip_greyscale_ships",
           ("colour", "land"): "equip_monochrome_land", ("colour", "air"): "equip_monochrome_planes", ("colour", "sea"): "equip_monochrome_ships",
           ("paint", "land"): "equip_colored_land_woodlands", ("paint", "air"): "equip_colored_planes_greyscale", ("paint", "sea"): "equip_colored_ships_default"}
UNIT, MARGIN = 14, 6  # One pixel of a focus icon piece, and the room for the halo in such pixels.
RASTER = 110 * UNIT
# Measured from the grey vehicles of the user's icon repo: brightness at each share of the pixels, and the halo's alpha by distance.
BRIGHTNESS = ((0, 2, 10, 25, 40, 50, 60, 75, 90, 98, 100), (0, 7, 20, 41, 63, 79, 98, 130, 182, 236, 255))
HALO = ((0, .5, 1.5, 2.5, 3.5, 4.5, 6), (235, 212, 120, 58, 24, 9, 0))
# Red, green and blue as shares of the brightness, for dark to bright: the repo's green artillery, red star and blue bomber.
TINTS = {"land": ((10, 40, 90, 165, 255), ((1, 1.02, .88), (1, 1.05, .78), (1, 1.05, .72), (1, 1.04, .78), (1, 1.01, .92))),
         "air": ((10, 40, 90, 165, 255), ((1.9, .65, .5), (1.98, .62, .46), (1.72, .74, .58), (1.32, .88, .8), (1.02, 1, .97))),
         "sea": ((10, 40, 90, 165, 255), ((.8, 1, 1.35), (.74, 1, 1.5), (.77, 1.01, 1.42), (.86, 1.02, 1.24), (.98, 1, 1.03)))}
VIEWS = {  # Azimuth, elevation, roll, perspective. The nose is at 180.
    "front_right": (132, 16, 0, .16), "front_left": (228, 16, 0, .16), "side_right": (90, 5, 0, .05), "side_left": (270, 5, 0, .05),
    "front": (172, 10, 0, .22), "rear": (48, 18, 0, .16), "high": (138, 42, 0, .16), "top": (180, 88, 42, 0)}
TILTED = {"m16", "rpg7", "harpoon"}  # Thin things held at an angle, so that they fill the picture.
TILT = {"front_right": -38, "front_left": 38, "rear": 38, "high": -38}
SETS = {
    "tanks": ("land", "light_tank medium_tank heavy_tank atomic_tank light_amphibious medium_amphibious heavy_amphibious light_thermobaric medium_thermobaric "
                      "heavy_thermobaric light_spg medium_spg heavy_spg atomic_spg light_spaa medium_spaa"),
    "land": ("land", "motorized mechanized amphibious_mechanized armored_car armored_car_missile himars himars_raised anti_air artillery artillery_raised apache "
                     "train railway_gun m16 rpg7 harpoon"),
    "air": ("air", "f16 mig31 a10 viking f111 b1 c17 zvezda"),
    "sea": ("sea", "ship_destroyer ship_light_cruiser ship_heavy_cruiser ship_battleship ship_super_heavy_battleship ship_carrier ship_supercarrier "
                   "ship_battlecarrier ship_submarine ship_ballistic_submarine")}
TITLES = dict(light_tank="IFV", medium_tank="MBT", heavy_tank="Siegebreaker", atomic_tank="Atomic Tank", light_amphibious="Amphibious IFV",
              medium_amphibious="Amphibious MBT", heavy_amphibious="Amphibious Siegebreaker", light_thermobaric="Thermobaric IFV", medium_thermobaric="Thermobaric MBT",
              heavy_thermobaric="Thermobaric Siegebreaker", light_spg="IFV Artillery", medium_spg="MBT Artillery", heavy_spg="Siegebreaker Artillery",
              atomic_spg="Atomic Artillery", light_spaa="IFV Anti-Air", medium_spaa="MBT Anti-Air", motorized="Truck", mechanized="APC", amphibious_mechanized="Amtrac",
              armored_car="Armored Car", armored_car_missile="Missile Car", himars="Rocket Truck", himars_raised="Rocket Truck, firing", anti_air="Anti-Air",
              artillery="Artillery", artillery_raised="Artillery, raised", apache="Helicopter", train="Train", railway_gun="Railway Gun", m16="Rifle", rpg7="Launcher",
              harpoon="Missile", f16="Light Fighter", mig31="Interceptor", a10="Light Bomber", viking="Naval Bomber", f111="Tactical Bomber", b1="Strategic Bomber",
              c17="Transport", zvezda="Atomic Airframe", ship_destroyer="Frigate", ship_light_cruiser="Destroyer", ship_heavy_cruiser="Cruiser", ship_battleship="Battleship",
              ship_super_heavy_battleship="Super Heavy Battleship", ship_carrier="Carrier", ship_supercarrier="Supercarrier", ship_battlecarrier="Battlecarrier",
              ship_submarine="Submarine", ship_ballistic_submarine="Missile Submarine")
GROUP = {name: group for group, names in SETS.values() for name in names.split()}


def smooth(tri, limit):
    """Normals at each corner, rounded over edges flatter than limit degrees, so that hulls do not show their triangles."""
    flat = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    unit = flat / np.maximum(np.linalg.norm(flat, axis=1, keepdims=True), 1e-12)
    points = np.round((tri - tri.min((0, 1))) / np.ptp(tri, axis=(0, 1)).max() * 20000).astype(np.int64).reshape(-1, 3)
    place = points @ np.array([1, 1 << 20, 1 << 40])
    order = np.argsort(place, kind="stable")
    place, owner = place[order], order // 3
    total = flat[owner].copy()
    for step in range(1, 40):
        same = np.nonzero(place[step:] == place[:-step])[0]
        if not len(same):
            break
        i, j = same, same + step
        dot = (unit[owner[i]] * unit[owner[j]]).sum(1)
        close = np.abs(dot) > np.cos(np.radians(limit))
        i, j, side = i[close], j[close], np.sign(dot[close])[:, None]  # Winding differs between parts.
        np.add.at(total, i, flat[owner[j]] * side)
        np.add.at(total, j, flat[owner[i]] * side)
    result = np.empty_like(total)
    result[order] = total
    return (result / np.maximum(np.linalg.norm(result, axis=1, keepdims=True), 1e-12)).reshape(-1, 3, 3)


def paint(name):
    """Texture places and colours of a model as it looks in the game by default. None for the missile, which has no texture."""
    source, files = name.removesuffix("_raised"), M.V.CACHE
    if name == "harpoon":
        return None
    if GROUP[name] == "sea":  # The colours before the camouflage, on the same triangles.
        ship = name.removeprefix("ship_")
        _, uv, image = M.mesh(M.V.UNITS / ship / f"lok_{ship}.mesh", M.V.UNITS / ship / f"lok_{ship}_diffuse.dds")
    elif name in ("m16", "rpg7", "train", "railway_gun"):  # Not camouflaged in the game.
        rails, weapons = M.V.GAME / "gfx/models/units/railway_guns/generic_railway_gun", M.V.UNITS / "weapons"
        mesh, texture = {"m16": (weapons / "lok_m16.mesh", weapons / "lok_m16_diff.dds"), "rpg7": (weapons / "lok_rpg7.mesh", weapons / "lok_rpg7_diffuse.dds"),
                         "train": (M.V.UNITS / "train/lok_train.mesh", M.V.UNITS / "train/lok_train_diffuse.dds"),
                         "railway_gun": (rails.with_suffix(".mesh"), rails.with_name(rails.name + "_diffuse.dds"))}[name]
        _, uv, image = M.mesh(mesh, texture)
    else:
        uv = np.load(files / f"{source}_uv.npy").astype(float)
        image = Image.open(files / f"{source}_{'woodland' if GROUP[name] == 'land' else 'normal'}.png")
    return uv, np.asarray(image.convert("RGB")).astype(float)


def sample(uv, texture, hit, s, t):
    a, b, c = np.moveaxis(uv[hit], 1, 0)
    spot = ((a + s * (b - a) + t * (c - a)) % 1 * len(texture)).astype(int).clip(0, len(texture) - 1)
    return texture[spot[:, 1], spot[:, 0]]


def shaded(name, view, look):
    """Brightness (0 to 255) of a model lit like the pieces of the icon repo, where it is solid, and for "paint" its red, green
    and blue as shares of the brightness."""
    group = GROUP[name]
    tri, uv, texture = M.model(name, group)
    q = M.placed(tri, *view)
    q[..., 2] /= 1 - view[3] * q[..., 2] / np.abs(q[..., 2]).max()  # Depth in the same perspective keeps flat surfaces flat.
    lo, hi = q[..., :2].min((0, 1)), q[..., :2].max((0, 1))
    size = (RASTER - 2 * MARGIN * UNIT) / (hi - lo).max()
    q = (q - [*(lo + hi) / 2, 0]) * size + [RASTER / 2, RASTER / 2, 0]
    depth, face = M.B.raster(q, RASTER, RASTER)
    solid = face >= 0
    straight = M.placed(tri, *view[:3])  # Perspective would bend the surfaces.
    corner = smooth(straight, 30 if group == "land" else 40)
    gy, gx = np.nonzero(solid)
    hit = face[gy, gx]
    a, b, c = np.moveaxis(q[hit], 1, 0)
    e, f, g = (b - a)[:, :2], (c - a)[:, :2], np.stack([gx, gy], -1) + .5 - a[:, :2]
    det = e[:, 0] * f[:, 1] - e[:, 1] * f[:, 0]
    s, t = ((g[:, 0] * f[:, 1] - g[:, 1] * f[:, 0]) / det)[:, None], ((e[:, 0] * g[:, 1] - e[:, 1] * g[:, 0]) / det)[:, None]
    flat = np.cross(straight[:, 1] - straight[:, 0], straight[:, 2] - straight[:, 0])[hit]
    n = corner[hit]
    n = n * np.sign((n * flat[:, None]).sum(2, keepdims=True))
    n = n[:, 0] * (1 - s - t) + n[:, 1] * s + n[:, 2] * t
    n *= np.where(flat[:, 2:] < 0, -1, 1)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    # Painted metal: a lamp above and in front, a bright sky and a dark ground in the reflection.
    key = (n @ np.array([-.42, -.78, .47])).clip(0)
    shine = (n @ np.array([-.24, -.56, .79])).clip(0) ** 22
    mirror = 2 * n[:, 2] * n[:, 1]  # Down is positive.
    sky = 1 / (1 + np.exp(7 * (mirror + .25)))
    light = .03 + .75 * key ** 1.5 + .3 * sky + .9 * shine + .1 * (n @ np.array([.9, -.1, .4])).clip(0)
    shade, hue = sample(uv, texture, hit, s, t), None
    if look == "paint" and (own := paint(name)):
        colour = sample(*own, hit, s, t).clip(4)
        bright = colour @ np.array([.299, .587, .114])
        shade = shade * bright if group == "sea" else bright  # Ship colours have no baked shade.
        hue = np.ones((*solid.shape, 3))
        hue[gy, gx] = colour / bright[:, None]
        if name == "light_spg":  # Its near-black tyres are brown, which shows as rust once brightened.
            hue[gy, gx] = 1 + (hue[gy, gx] - 1) * np.interp(bright, (24, 40), (.15, 1))[:, None]
    light *= (shade / np.percentile(shade, 75)).clip(.15, 1.3)
    tone = np.zeros(solid.shape)
    tone[gy, gx] = light * (1.12 - .5 * (gy - gy.min()) / np.ptp(gy))
    # Gaps and the ground under overhangs go nearly black.
    weight = solid.astype(float)
    for reach, strength in ((.7, .55), (2, .5), (6, .4)):
        near = gaussian_filter(np.where(solid, depth, 0), reach * UNIT) / np.maximum(gaussian_filter(weight, reach * UNIT), 1e-6)
        sunk = ((near - depth) / (reach * UNIT)).clip(0)
        tone *= 1 - strength * np.where(solid, np.minimum(sunk * 1.6, 1) / (1 + (sunk / 2.5) ** 2), 0)
    # Crisp at the size of a focus icon: each pixel there is UNIT wide.
    for reach, strength in ((.9, .55), (.3, .5)):
        soft = gaussian_filter(tone, reach * UNIT) / np.maximum(gaussian_filter(weight, reach * UNIT), 1e-6)
        tone += strength * (tone - soft)
    values = tone[solid] + np.random.default_rng(1).normal(0, 1, (RASTER // 5 + 1,) * 2).repeat(5, 0).repeat(5, 1)[:RASTER, :RASTER][solid] * .012
    first, last = np.percentile(values, (1, 99))
    plain = ((values - first) / (last - first)).clip(0, 1)
    rank = np.empty(len(values))
    rank[np.argsort(values, kind="stable")] = np.linspace(0, 100, len(values))
    tone[solid] = .8 * np.interp(rank, *BRIGHTNESS) + .2 * 235 * plain ** 1.3
    return np.where(solid, tone, 0), solid, hue


def painted(tone, solid, tint, hue=None):
    """The model in one tint or its own colours, with the soft black halo of the pieces. Returns the large picture and one at piece size."""
    away = distance_transform_edt(~solid) / UNIT
    halo = np.interp(away, *HALO)
    share = gaussian_filter(solid.astype(float), 1.5 * UNIT) / ndtr(-away / 1.5).clip(1e-6)  # Hair-thin parts get a fainter halo.
    halo *= (1.5 * share).clip(.15, 1)
    inside = distance_transform_edt(solid) / UNIT
    rim = np.interp(inside, (0, .5, 1.1), (.45, .8, 1))  # Darker where the surface turns away,
    thin = zoom(maximum_filter(inside[::7, ::7], UNIT * 2 // 7 | 1), 7, order=1)[:RASTER, :RASTER] < 1.3
    rim, tone = np.where(thin, 1, rim), np.where(thin & solid, (tone * 1.25).clip(85, 180), tone)  # but masts and antennas stay visible.
    tone = gaussian_filter(np.where(solid, tone * rim, 0), 1.2)
    if hue is not None:
        weight = np.maximum(gaussian_filter(solid.astype(float), 1.2), 1e-6)
        hue = np.stack([gaussian_filter(np.where(solid, hue[..., i], 0), 1.2) / weight for i in range(3)], -1)
        rgb = tone[..., None] * (1 + (hue - 1) * np.interp(tone, (0, 150, 255), (1.1, 1, .35))[..., None])  # Highlights are white.
    elif tint is None:
        rgb = tone[..., None].repeat(3, 2)
    else:
        level = np.array(tint[0], float)
        rgb = np.stack([tone * np.interp(tone, level, [r[i] for r in tint[1]]) for i in range(3)], -1)
    page = np.dstack([rgb, np.where(solid, 255, halo)]).clip(0, 255).astype(np.uint8)
    image = Image.fromarray(page).convert("RGBa")
    large, small = (image.resize((side, side), Image.LANCZOS).convert("RGBA") for side in (SIDE, RASTER // UNIT))
    crisp = small.convert("RGB").filter(ImageFilter.UnsharpMask(.6, 60, 0))
    return large, Image.merge("RGBA", (*crisp.split(), small.getchannel("A")))


def draw(job):
    name, view, look = job
    M.TEXELS = 2048
    azimuth, elevation, roll, near = VIEWS[view]
    if name in TILTED:
        roll = TILT.get(view, roll)
    tone, solid, hue = shaded(name, (azimuth, elevation, roll, near), look)
    for folder in LOOKS[look]:
        large, small = painted(tone, solid, TINTS[GROUP[name]] if folder == "colour" else None, hue)
        large.save(OUTPUT / folder / f"{name}_{view}.png")
        small.crop(small.getbbox()).save(OUTPUT / f"{folder}_small" / f"{name}_{view}.png")


def sheet(names, folder, file, wide=250, high=190):
    left, top = 150, 34
    page = Image.new("RGB", (left + len(VIEWS) * wide, top + len(names) * high), (70, 72, 66))
    pen = ImageDraw.Draw(page)
    for x, view in enumerate(VIEWS):
        pen.text((left + x * wide + wide / 2, top / 2), view.replace("_", " "), fill="white", font_size=16, anchor="mm")
    for y, name in enumerate(names):
        pen.multiline_text((8, top + y * high + high / 2), TITLES[name].replace(", ", ",\n").replace(" ", "\n"), fill="white", font_size=17, anchor="lm")
        pen.line((0, top + y * high, page.width, top + y * high), fill=(96, 98, 90))
        for x, view in enumerate(VIEWS):
            image = Image.open(OUTPUT / folder / f"{name}_{view}.png")
            image = image.crop(image.getbbox())
            image.thumbnail((wide - 14, high - 12), Image.LANCZOS)
            page.paste(image, (left + x * wide + (wide - image.width) // 2, top + y * high + (high - image.height) // 2), image)
    page.save(OUTPUT / file)


def stock(job):
    """Put one finished picture into the Painter's library."""
    folder, name, view = job
    image = Image.open(OUTPUT / folder / f"{name}_{view}.png").convert("RGBa").resize((LIBRARY_SIDE,) * 2, Image.LANCZOS).convert("RGBA")
    title = TITLES[name].replace(",", "")
    image.crop(image.getbbox()).save(LIBRARY_DIR / LIBRARY[folder, GROUP[name]] / f"{title} {view.replace('_', ' ')}.png", optimize=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("names", nargs="*", help="models, all by default")
    parser.add_argument("--looks", nargs="+", choices=list(LOOKS), default=list(LOOKS))
    parser.add_argument("--library", action="store_true", help="copy the finished pictures into the Painter's library")
    args = parser.parse_args()
    names, folders = args.names or list(GROUP), [f for look in args.looks for f in LOOKS[look]]
    if args.library:
        for (folder, _), target in LIBRARY.items():
            if folder in folders:
                (LIBRARY_DIR / target).mkdir(parents=True, exist_ok=True)
        with ProcessPoolExecutor(8) as pool:
            list(pool.map(stock, jobs := [(f, n, v) for f in folders for n in names for v in VIEWS], chunksize=8))
        print("Filed", len(jobs), "pictures in", LIBRARY_DIR)
        return
    for folder in folders:
        for end in ("", "_small"):
            (OUTPUT / (folder + end)).mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(8) as pool:
        list(pool.map(draw, [(n, v, look) for look in args.looks for n in names for v in VIEWS]))
    for folder in folders:
        if args.names:
            sheet(names, folder, f"sheet_test_{folder}.png")
        else:
            for key, (_, members) in SETS.items():
                sheet(members.split(), folder, f"sheet_{key}_{folder}.png")
    print("Drew", len(names), "models from", len(VIEWS), "sides in", OUTPUT)


if __name__ == "__main__":
    main()
