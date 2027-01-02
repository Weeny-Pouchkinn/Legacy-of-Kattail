"""Equipment category icons of the military industrial organizations, drawn from the mod's own models.

    python agent_tools/mio_icons.py [NAME ...] [--dry-run | --install]    PNGs and review sheets in agent_tools/output/mio_icons

One colour each, as in the base game: green for land equipment, red for aircraft, blue for ships. The colours are measured
from the base game's icons. Shapes and textures come from the caches of vehicle_camo.py, aircraft_paint.py and ship_camo.py
(the _geometry.npz, _uv.npy and painted texture of each model), so no Blender is needed.
--install writes lok_mio_*.dds, a copy of the base game's sprite list that points at them, and the trait icons of SUBJECTS, where our
vehicle stands before the base game's sign. --dry-run writes the same files to output/mio_icons/install.
"""
from concurrent.futures import ProcessPoolExecutor
import re
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import binary_dilation, gaussian_filter

import blueprint_lines as B
import vehicle_camo as V

OUTPUT = V.ROOT / "agent_tools/output/mio_icons"
ICONS = V.GAME / "gfx/interface/military_industrial_organization/department_icons"
PREFIX = "generic_mio_department_icon_"
SIZE, SCALE, TEXELS = 48, 8, 1024
INK = (12, 14, 12)
# Base game icons whose colours make the ramp of each group.
SAMPLES = {"land": ("medium_tank", "heavy_tank", "light_tank", "mechanized", "artillery", "motorized"),
           "air": ("plane_fighter", "plane_cas", "plane_strategic_bomber", "plane_heavy_fighter", "air_transport"),
           "sea": ("ship_battleship_ship", "ship_destroyer_ship", "ship_light_cruiser_ship", "ship_carrier", "ship_submarine")}
LAND, AIR, SEA = (128, 16, 0, .14), (122, 36, -24, .1), (154, 11, -7, .34)
LONG = (143, 18, 0, .2)  # Tanks with a long gun, turned to us so that the hull stays large.
TOP = (180, 88, 42, 0)  # Aircraft seen from above, for whole weight classes.
WIDE, LOW = (1, 5, 47, 43), (1, 15, 46, 46)
BACK, FRONT = (1, 3, 36, 27), (7, 17, 47, 45)  # Two vehicles or ships in one icon.
# Icon: group and the models in it, back to front. Each model: name, view (azimuth, elevation, roll, perspective), box (left, top, right, bottom).
ICONS_MADE = {name: (group, [(source, LONG if source in ("medium_tank", "heavy_tank", "atomic_tank", "medium_amphibious", "heavy_amphibious") else view, WIDE)]) for group, view, rows in (
    ("land", LAND, dict(ifv="light_tank", mbt="medium_tank", siegebreaker="heavy_tank", atomic_tank="atomic_tank", truck="motorized", apc="mechanized",
                        amtrac="amphibious_mechanized", armored_car="armored_car", at_armored_car="armored_car_missile", rocket_truck="himars", rockets="himars_raised",
                        anti_air="anti_air", helicopter="apache", ifv_artillery="light_spg", mbt_artillery="medium_spg", siegebreaker_artillery="heavy_spg",
                        atomic_artillery="atomic_spg", ifv_anti_air="light_spaa", mbt_anti_air="medium_spaa", ifv_thermobaric="light_thermobaric",
                        mbt_thermobaric="medium_thermobaric", siegebreaker_thermobaric="heavy_thermobaric", amphibious_ifv="light_amphibious",
                        amphibious_mbt="medium_amphibious", amphibious_siegebreaker="heavy_amphibious", train="train")),
    ("air", AIR, dict(fighter="f16", interceptor="mig31", cas="a10", naval_bomber="viking", tactical_bomber="f111", strategic_bomber="b1", transport="c17",
                      atomic_airframe="zvezda")),
    ("air", TOP, dict(light_aircraft="f16", medium_aircraft="f111", heavy_aircraft="b1")),
    ("sea", AIR, dict(carrier_fighter="f16", carrier_cas="a10", carrier_naval_bomber="viking")), ("sea", TOP, dict(carrier_aircraft="f16")),
    ("sea", SEA, dict(frigate="ship_destroyer", destroyer="ship_light_cruiser", cruiser="ship_heavy_cruiser", battleship="ship_battleship",
                      super_heavy_battleship="ship_super_heavy_battleship", carrier="ship_carrier", supercarrier="ship_supercarrier", battlecarrier="ship_battlecarrier",
                      submarine="ship_submarine", missile_submarine="ship_ballistic_submarine"))) for name, source in rows.items()}
ICONS_MADE |= {
    "artillery": ("land", [("artillery_raised", (150, 15, 0, .36), (0, 2, 49, 46))]),
    "railway_gun": ("land", [("railway_gun", (138, 14, 0, .2), WIDE)]),
    "launcher": ("land", [("rpg7", (100, 12, -38, 0), (1, 2, 47, 46))]),
    "infantry": ("land", [("m16", (-90, 8, 38, 0), (2, 6, 46, 42)), ("m16", (90, 8, -38, 0), (2, 6, 46, 42))]),
    "missile": ("land", [("harpoon", (115, 15, -35, 0), (3, 3, 45, 45))]),
    "mbt_and_atomic": ("land", [("atomic_tank", LONG, BACK), ("medium_tank", LONG, FRONT)]),
    "armor": ("land", [("light_tank", LAND, BACK), ("medium_tank", LONG, FRONT)]),
    "screens": ("sea", [("ship_light_cruiser", SEA, (9, 1, 47, 27)), ("ship_destroyer", SEA, (1, 18, 40, 46))]),
    "capitals": ("sea", [("ship_carrier", SEA, (9, 1, 47, 27)), ("ship_battleship", SEA, (1, 18, 40, 46))]),
    "warships": ("sea", [("ship_battleship", SEA, (9, 1, 47, 27)), ("ship_destroyer", SEA, (1, 18, 40, 46))]),
}
# A model with one of the base game's signs behind it: model icon and sign. These types have no model of their own.
SIGNED = {f"{size}_anti_tank": (size, "at") for size in ("ifv", "mbt", "siegebreaker", "atomic_tank")} | {
    f"{size}_anti_air": (size, "aa") for size in ("siegebreaker", "atomic_tank")} | {"anti_tank_vehicles": ("mbt", "at")}
# Trait icons of the base game: what their subject becomes. The sign of the trait stays.
SUBJECTS = {"air_transport": "transport", "armored_car": "armored_car", "infantry": "infantry", "mechanized": "apc", "motorized": "truck", "plane_cas": "cas",
            "plane_cv_naval_bomber": "carrier_naval_bomber", "plane_fighter": "fighter", "plane_light": "light_aircraft", "plane_medium": "medium_aircraft",
            "plane_strategic_bomber": "strategic_bomber", "ship_capital_screen": "warships", "ship_capital_ship": "battleship", "ship_carrier": "carrier",
            "ship_screen_ship": "frigate", "ship_submarine": "submarine", "tank_general": "mbt", "tank_light_tank": "ifv",
            "tank_medium_tank": "mbt", "tank_heavy_tank": "siegebreaker"}
SIGNS = ("line_efficiency", "production", "technology", "engine", "combat", "offense", "quality", "armor", "hull", "weapons", "utility", "conversion", "materials", "survivability", "at", "aa")
# Last row of each sign. What stands below it is left over from the old vehicles.
REACH = {"line_efficiency": 24, "production": 26, "technology": 23, "engine": 22, "combat": 21, "offense": 21, "quality": 20, "armor": 22, "hull": 22, "weapons": 23,
         "utility": 19, "survivability": 21, "at": 22, "aa": 25}
KEPT = {"tank_general_armor", "tank_general_weapons", "support_materials"}  # Show no old vehicle.
# What each sprite of the base game's list shows in the mod. Left out: support equipment, anchors, convoys and harbours, which show nothing outdated.
TYPE = "GFX_military_industrial_organization_"
SPRITES = {icon: names.split() for icon, names in dict(
    infantry="infantry infantry_equipment", anti_air="anti_air anti_air_equipment", artillery="artillery artillery_equipment", launcher="anti_tank anti_tank_equipment",
    rockets="rocket rocket_artillery_equipment", helicopter="helicopter_equipment +attack_helicopter_equipment", train="train train_equipment",
    railway_gun="railway_gun railway_gun_equipment", truck="motorized motorized_equipment", apc="mechanized mechanized_equipment", amtrac="amphibious_mechanized_equipment",
    armored_car="armored_car_equipment gw_armored_car_equipment", at_armored_car="armored_car_at_equipment", rocket_truck="motorized_rocket_equipment",
    ifv="light_tank_chassis mio_cat_eq_all_light_tank", mbt="medium_tank_chassis", armor="armor gw_tank_equipment", siegebreaker="heavy_tank_chassis mio_cat_eq_all_heavy_tank",
    atomic_tank="modern_tank_chassis", mbt_and_atomic="mio_cat_eq_all_medium_tank", anti_tank_vehicles="mio_cat_eq_all_tank_destroyers",
    ifv_anti_air="light_tank_aa_chassis", ifv_artillery="light_tank_artillery_chassis", ifv_anti_tank="light_tank_destroyer_chassis",
    amphibious_ifv="light_tank_amphibious_chassis amphibious_tank_chassis amphibious", ifv_thermobaric="light_tank_flame_chassis",
    mbt_anti_air="medium_tank_aa_chassis", mbt_artillery="medium_tank_artillery_chassis", mbt_anti_tank="medium_tank_destroyer_chassis",
    amphibious_mbt="medium_tank_amphibious_chassis", mbt_thermobaric="medium_tank_flame_chassis flame",
    siegebreaker_anti_air="heavy_tank_aa_chassis", siegebreaker_artillery="heavy_tank_artillery_chassis", siegebreaker_anti_tank="heavy_tank_destroyer_chassis",
    amphibious_siegebreaker="heavy_tank_amphibious_chassis", siegebreaker_thermobaric="heavy_tank_flame_chassis",
    atomic_tank_anti_air="modern_tank_aa_chassis", atomic_artillery="modern_tank_artillery_chassis", atomic_tank_anti_tank="modern_tank_destroyer_chassis",
    missile="missile suicide guided_missile_equipment small_plane_suicide_airframe cv_small_plane_suicide_airframe",
    frigate="destroyer ship_hull_light mio_cat_eq_all_destroyer", screens="screen_ship", destroyer="light_cruiser torpedo_cruiser ship_hull_torpedo_cruiser +ship_hull_light_cruiser",
    cruiser="ship_hull_cruiser mio_cat_eq_all_cruiser +ship_hull_heavy_cruiser", battleship="ship_hull_heavy mio_cat_eq_all_battleship +battleship_hull",
    super_heavy_battleship="+super_heavy_battleship_hull", capitals="capital_ship", carrier="carrier ship_hull_carrier mio_cat_eq_all_carrier",
    submarine="submarine ship_hull_submarine ship_hull_cruiser_submarine ship_hull_midget_submarine", missile_submarine="+ship_hull_ballistic_submarine",
    fighter="fighter small_plane_airframe jet_fighter_equipment mio_cat_eq_only_light_fighter mio_cat_eq_only_light_fighter_no_cv",
    interceptor="interceptor medium_plane_fighter_airframe rocket_interceptor_equipment", cas="cas small_plane_cas_airframe",
    naval_bomber="naval_bomber maritime_patrol_plane small_plane_naval_bomber_airframe", transport="air_transport transport_plane_equipment",
    tactical_bomber="tactical_bomber scout_plane medium_plane_airframe medium_plane_scout_plane_airframe jet_tac_bomber_equipment mio_cat_eq_only_tactical_bomber",
    strategic_bomber="strategic_bomber large_plane_airframe large_plane_maritime_patrol_plane_airframe jet_strat_bomber_equipment mio_cat_eq_only_strategic_bomber",
    atomic_airframe="+lok_atomic_airframe", light_aircraft="mio_cat_eq_all_small_plane", medium_aircraft="mio_cat_eq_all_medium_plane", heavy_aircraft="mio_cat_eq_all_large_plane",
    carrier_aircraft="mio_cat_eq_all_cv_aircraft", carrier_fighter="cv_small_plane_airframe", carrier_cas="cv_small_plane_cas_airframe",
    carrier_naval_bomber="cv_small_plane_naval_bomber_airframe").items()}  # + is a type of the mod that has no sprite yet.
LIST = "interface/military_industrial_organization/industrial_organization_department_icons.gfx"
FOLDER = "gfx/interface/military_industrial_organization/department_icons"
PAINT = {"land": "grey", "air": "normal", "sea": "ao"}
TALL = 1.3  # Ships are drawn taller than they are, as in the base game.


def base_icon(name):
    return Image.open(ICONS / f"{PREFIX}{name}.dds").convert("RGBA")


def ramp(group, steps=24):
    """Mean colour of the base game's icons at each brightness, dark to bright."""
    pixels = np.concatenate([a[a[..., 3] > 250][:, :3] for a in (np.asarray(base_icon(n)) for n in SAMPLES[group])]).astype(float)
    pixels = pixels[np.argsort(pixels @ [.3, .59, .11])]
    return np.array([part.mean(0) for part in np.array_split(pixels, steps)])


def mesh(path, texture):
    """Every shape of a .mesh file, with its colour texture."""
    found, shapes = {}, []
    for _, _, name, kind, payload, count in V.tokens(data := path.read_bytes()):
        if name in ("p", "u0", "tri") and kind in "if" and name not in found:
            found[name] = np.frombuffer(data, "<f4" if kind == "f" else "<i4", count, payload).reshape(-1, V.WIDTH[name])
        if len(found) == 3:
            shapes.append((found["p"][found["tri"]], found["u0"][found["tri"]]))
            found = {}
    return np.concatenate([a for a, _ in shapes]).astype(float), np.concatenate([b for _, b in shapes]).astype(float), Image.open(texture)


def lifted(tri, moving, pivot, degrees):
    """Raise part of a model about a hinge at (height, place along the hull). The nose is at -z."""
    c, s = np.cos(np.radians(degrees)), np.sin(np.radians(degrees))
    y, z = tri[..., 1] - pivot[0], tri[..., 2] - pivot[1]
    turned = np.stack([tri[..., 0], pivot[0] + y * c - z * s, pivot[1] + y * s + z * c], -1)
    return np.where(moving[..., None], turned, tri)


def model(name, group):
    """Triangles with y up and the nose at -z, their texture places and the brightness of the texture."""
    weapons, rails = V.UNITS / "weapons", V.GAME / "gfx/models/units/railway_guns"
    files = {"m16": (weapons / "lok_m16.mesh", weapons / "lok_m16_diff.dds"), "rpg7": (weapons / "lok_rpg7.mesh", weapons / "lok_rpg7_diffuse.dds"),
             "train": (V.UNITS / "train/lok_train.mesh", V.UNITS / "train/lok_train_diffuse.dds"),
             "railway_gun": (rails / "generic_railway_gun.mesh", rails / "generic_railway_gun_diffuse.dds")}
    if name == "harpoon":
        import icon_models
        tri = icon_models.solid(name) * [1, 1, -1]
        return tri, np.zeros((*tri.shape[:2], 2)), np.full((1024, 1024), 128.)
    if name in files:
        tri, uv, image = mesh(*files[name])
        if name == "rpg7":
            tri = tri * [1.5, 1.5, 1]  # Too thin to read otherwise.
    else:
        source = name.removesuffix("_raised")
        d = np.load(V.CACHE / f"{source}_geometry.npz")
        tri, uv = d["p"][d["tri"]].astype(float), np.load(V.CACHE / f"{source}_uv.npy").astype(float)
        paint = "ao" if source.startswith("ship_") else "grey" if group == "land" else "normal"
        image = Image.open(V.CACHE / f"{source}_{paint}.png")
        if name == "artillery_raised":
            tri = lifted(tri, (abs(tri[..., 0]) < .27) & (tri[..., 1] > 1.11), (1.43, 3.2), 26)
        elif name == "himars_raised":
            _, a = V.read_mesh(V.SOURCES / f"{V.VEHICLES[source]['mesh']}.mesh")
            tri = lifted(tri, a["ix"][:, 0][d["tri"]] == 1, (1.9, 4.6), 35)
    if name.startswith("ship_"):
        tri = tri * [1, TALL, 1]
    return tri, uv, np.asarray(image.convert("L").resize((TEXELS, TEXELS), Image.BOX)).astype(float)


def placed(tri, azimuth, elevation, roll=0., near=0.):
    """Project with perspective: near is how much larger the closest point gets than the middle."""
    q = B.project(tri - (tri.min((0, 1)) + tri.max((0, 1))) / 2, azimuth, elevation)
    if near:
        q[..., :2] /= 1 - near * q[..., 2:] / np.abs(q[..., 2]).max()
    c, s = np.cos(np.radians(roll)), np.sin(np.radians(roll))
    return np.stack([c * q[..., 0] - s * q[..., 1], s * q[..., 0] + c * q[..., 1], q[..., 2]], -1)


def layer(name, view, box, group):
    """Brightness of one model in the enlarged icon, and where it is solid."""
    side = SIZE * SCALE
    tri, uv, texture = model(name, group)
    q = placed(tri, *view)
    lo, hi = q[..., :2].min((0, 1)), q[..., :2].max((0, 1))
    area = np.array(box) * SCALE
    size = min((area[2] - area[0]) / (hi[0] - lo[0]), (area[3] - area[1]) / (hi[1] - lo[1]))
    q = (q - [*(lo + hi) / 2, 0]) * size + [(area[0] + area[2]) / 2, (area[1] + area[3]) / 2, 0]
    depth, face = B.raster(q, side, side)
    solid = face >= 0
    n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    n *= np.where(n[:, 2:] < 0, -1, 1)
    light = .2 + .8 * (n @ np.array([-.38, -.76, .53])).clip(0) + .18 * (n @ np.array([.85, .1, .5])).clip(0)
    tone = np.where(solid, light[face], 0)
    # The texture's panel lines, tracks, windows and baked shade.
    gy, gx = np.nonzero(solid)
    a, b, c = np.moveaxis(q[face[gy, gx]], 1, 0)
    e, f, g = (b - a)[:, :2], (c - a)[:, :2], np.stack([gx, gy], -1) + .5 - a[:, :2]
    det = e[:, 0] * f[:, 1] - e[:, 1] * f[:, 0]
    s, t = ((g[:, 0] * f[:, 1] - g[:, 1] * f[:, 0]) / det)[:, None], ((e[:, 0] * g[:, 1] - e[:, 1] * g[:, 0]) / det)[:, None]
    a, b, c = np.moveaxis(uv[face[gy, gx]], 1, 0)
    place = ((a + s * (b - a) + t * (c - a)) % 1 * len(texture)).astype(int).clip(0, len(texture) - 1)
    shade = texture[place[:, 1], place[:, 0]]
    tone[gy, gx] *= (shade / np.percentile(shade, 75)).clip(.25, 1.25) ** .8
    near = np.where(solid, depth, depth[solid].min())
    tone *= 1 - .5 * ((gaussian_filter(near, SCALE) - near) / (size * np.ptp(tri, axis=(0, 1)).max() * .05)).clip(0, 1)
    first, last = np.percentile(tone[solid], (4, 97))
    tone = ((tone - first) / (last - first)).clip(0, 1)
    tone += .8 * (tone - gaussian_filter(tone, .9 * SCALE))
    # Mostly as many dark and bright pixels as the base game's icons have, whose ramp has equal shares.
    rank = np.zeros(solid.sum())
    rank[np.argsort(tone[solid])] = np.linspace(0, 1, len(rank))
    tone[solid] = (.3 * tone[solid].clip(0, 1) + .7 * rank) ** .85
    return np.where(solid, tone, 0), solid


def sign(name):
    """A trait sign without its subject: at each point what the base game's icons with that sign have in common."""
    icons = []
    for path in sorted(ICONS.glob(f"{PREFIX}*_{name}.dds")):
        if name in ("production", "engine", "conversion") or path.stem.removeprefix(PREFIX).removesuffix(f"_{name}") in {*SUBJECTS, "tank_general", "plane_heavy"}:
            image = Image.open(path).convert("RGBA")
            if image.size == (SIZE, SIZE):
                icons.append(np.asarray(image).astype(float))
    icons = np.array(icons)
    common = np.median(icons[:, :14], 0)
    icons = icons[np.abs(icons[:, :14, 24:, 3] - common[:, 24:, 3]).mean((1, 2)) < 40]  # Some have it elsewhere.
    alpha = np.sort(icons[..., 3], 0)[min(1, len(icons) - 1)]
    near = np.abs(icons[..., 3] - alpha) < 12
    colour = (icons[..., :3] * near[..., None]).sum(0) / np.maximum(near.sum(0), 1)[..., None]
    result = np.dstack([colour, alpha])
    if name == "conversion":  # Only the ring.
        y, x = np.mgrid[:SIZE, :SIZE] - 23.5
        result[x ** 2 + y ** 2 < 14.5 ** 2, 3] = 0
    else:
        result[REACH[name]:, :, 3] = 0
        if name in ("combat", "offense", "quality", "armor", "hull", "weapons", "utility", "survivability", "at", "aa"):
            result[:, :20, 3] = 0
    return Image.fromarray(result.clip(0, 255).round().astype(np.uint8))


def signed(subject, name):
    """An icon in its lower place with a sign behind it."""
    page = sign(name)
    if name == "conversion":
        return Image.alpha_composite(page, compose(subject, (9, 13, 39, 35)))
    return Image.alpha_composite(page, compose(subject, LOW))


def traits():
    """Trait icons used by the mod's organizations that show an old vehicle: {base game icon: (subject, sign)}."""
    script = "\n".join(p.read_text("utf-8-sig", errors="replace") for p in (V.ROOT / "common/military_industrial_organization").rglob("*.txt"))
    found = {}
    for name in sorted(set(re.findall(r"^[^#\n]*GFX_generic_mio_department_icon_(\w+)", script, re.M)) - KEPT):
        end = next((e for e in SIGNS if name.endswith(f"_{e}")), None)
        if end and name.removesuffix(f"_{end}") in SUBJECTS:
            found[name] = (SUBJECTS[name.removesuffix(f"_{end}")], end)
    return found


def compose(name, place=None):
    group, models = ICONS_MADE[name]
    colours, side = ramp(group), SIZE * SCALE
    rgb, cover, body = np.zeros((side, side, 3)) + INK, np.zeros((side, side)), np.zeros((side, side), bool)
    for each, view, box in models:
        if place and name == "warships":  # A pair moves down and closer together.
            box = (box[0], place[1] + (box[1] - 1) * .68, box[2], place[1] + (box[3] - 1) * .68)
        elif place:
            box = place
        tone, solid = layer(each, view, box, group)
        spot = tone * (len(colours) - 1)
        low = spot.astype(int).clip(0, len(colours) - 2)
        paint = colours[low] + (spot - low)[..., None] * (colours[low + 1] - colours[low])
        line = binary_dilation(solid, iterations=round(.8 * SCALE))
        rgb[line] = INK
        rgb[solid] = paint[solid]
        cover, body = np.maximum(cover, line), body & ~line | solid
    shadow = gaussian_filter(np.roll(cover, (SCALE, SCALE // 2), (0, 1)), 1.3 * SCALE) * .6
    page = np.dstack([rgb, np.where(body, 1, np.maximum(cover * .9, shadow)) * 255])
    image = Image.fromarray(page.clip(0, 255).astype(np.uint8)).convert("RGBa").resize((SIZE, SIZE), Image.LANCZOS).convert("RGBA")
    sharp = image.convert("RGB").filter(ImageFilter.UnsharpMask(.7, 70, 0))
    return Image.merge("RGBA", (*sharp.split(), image.getchannel("A")))


def draw(job):
    name, recipe = job
    image = signed(*recipe) if recipe else compose(name)
    image.save(OUTPUT / f"{name}.png")
    return name


def sheet(names, file="review.png", columns=8):
    cell, row = 170, 126
    page = Image.new("RGB", (columns * cell, -(-len(names) // columns) * row), (40, 41, 36))
    pen = ImageDraw.Draw(page)
    for i, name in enumerate(names):
        x, y = i % columns * cell, i // columns * row
        icon = Image.open(OUTPUT / f"{name}.png")
        big = icon.resize((96, 96), Image.LANCZOS)
        pen.text((x + 4, y + 3), name, fill="white", font_size=12)
        page.paste(big, (x + 4, y + 22), big)
        page.paste(icon, (x + 108, y + 46), icon)
    page.save(OUTPUT / file)


def comparison():
    """The base game's icon, ours, and ours at its real size for every sprite we replace."""
    old = dict(re.findall(r'name\s*=\s*"(GFX_\w+)"\s*texture[Ff]ile\s*=\s*"[^"]*icon_(\w+)\.dds"', (V.GAME / LIST).read_text("utf-8-sig")))
    cells = []
    for icon, names in SPRITES.items():
        first = names[0]
        sprite = f"GFX_{first}" if first.startswith("mio_cat") else TYPE + first
        cells.append((icon.replace("_", " "), None if first[0] == "+" else base_icon(old[sprite]), Image.open(OUTPUT / f"{icon}.png")))
    cells += [(name.replace("_", " "), base_icon(name), Image.open(OUTPUT / f"{name}.png")) for name in traits()]
    columns, cell, row = 6, 236, 100
    page = Image.new("RGB", (columns * cell, -(-len(cells) // columns) * row), (40, 41, 36))
    pen = ImageDraw.Draw(page)
    for i, (title, before, after) in enumerate(cells):
        x, y = i % columns * cell, i // columns * row
        pen.text((x + 4, y + 3), title, fill="white", font_size=12)
        for image, left, wide in ((before, 4, 72), (after, 92, 72), (after, 176, SIZE)):
            if image:
                image = image.resize((wide, wide), Image.LANCZOS)
                page.paste(image, (x + left, y + 20 + (72 - wide) // 2), image)
        pen.text((x + 78, y + 48), ">", fill=(170, 170, 150), font_size=13)
    page.save(OUTPUT / "proposal.png")


def install(root):
    """Our own textures for the sprite list, which replaces the base game's file, and the trait icons at the base game's paths."""
    text = (V.GAME / LIST).read_bytes().decode("utf-8-sig").replace("\r\n", "\n")
    (root / FOLDER).mkdir(parents=True, exist_ok=True)
    (root / LIST).parent.mkdir(parents=True, exist_ok=True)
    added = []
    for icon, names in SPRITES.items():
        target = f"{FOLDER}/lok_mio_{icon}.dds"
        Image.open(OUTPUT / f"{icon}.png").save(root / target)
        for name in names:
            new, name = name.startswith("+"), name.removeprefix("+")
            sprite = f"GFX_{name}" if name.startswith("mio_cat") else TYPE + name
            text, n = re.subn(rf'(name\s*=\s*"{sprite}"\s*texture[Ff]ile\s*=\s*")[^"]*', lambda m: m[1] + target, text)
            assert n == (0 if new else 1), (sprite, n)
            if new:
                added.append(f'\tspriteType = {{\n\t\tname = "{sprite}"\n\t\ttexturefile = "{target}"\n\t}}\n')
    end = text.rindex("}")
    text = "# Base game file with the textures of agent_tools/mio_icons.py. Run it again after a game update.\n" + text[:end] + "\n" + "\n".join(added) + text[end:]
    (root / LIST).write_bytes(text.replace("\n", "\r\n").encode("utf-8"))
    for name in traits():
        Image.open(OUTPUT / f"{name}.png").save(root / f"{FOLDER}/{PREFIX}{name}.dds")
    print("Installed", len(SPRITES), "category and", len(traits()), "trait icons in", root)


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    categories = {**dict.fromkeys(ICONS_MADE), **SIGNED}
    jobs = {**categories, **traits()}
    if chosen := [a for a in sys.argv[1:] if not a.startswith("--")]:
        jobs = {n: jobs[n] for n in chosen}
    with ProcessPoolExecutor(8) as pool:
        list(pool.map(draw, jobs.items()))
    if chosen:
        sheet(chosen)
    else:
        sheet(list(categories))
        sheet(list(traits()), "traits.png")
        comparison()
    if "--install" in sys.argv:
        install(V.ROOT)
    elif "--dry-run" in sys.argv:
        install(OUTPUT / "install")
    print("Drew", len(jobs), "in", OUTPUT)


if __name__ == "__main__":
    main()
