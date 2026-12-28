"""Draw battalion icons for the division designer from the vehicles' own models.

    python agent_tools/division_icons.py             previews, agent_tools/output/vehicle_camo/proposal_division_icons.png and
                                                     proposal_nato_symbols.png
    python agent_tools/division_icons.py --install   the icons themselves

Each file holds two pictures: the vehicle, then its NATO symbol. Vehicles are silhouettes with the gradient,
lit and dark edges, black halo and notched tracks measured from the game's own icons. The destroyer, artillery and anti-air versions put a drawn superstructure on the Atomic Tank's hull.
The symbols follow the game's: V for anti-tank, triangle for anti-air, oval for armor, wheels for motorized, black bars for
weight, plus for support. New ones are an oval on legs for walkers, a missile for missile units, an airship, and a radiation
sign for atomic units. Power armor carries a breastplate, Paluush masters a medallion with their element. Needs the grey renders of vehicle_camo.py, the blimp of aircraft_paint.py and the RPG-7 and
howitzer of weapon_icons.py.
"""
from functools import lru_cache
import math
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_closing, binary_opening, distance_transform_edt, gaussian_filter

import vehicle_camo as V

LARGE, SMALL, TEXT = "gfx/interface/counters/divisions_large/", "gfx/interface/counters/divisions_small/", "gfx/texticons/"
# Paint at the back and at the front, measured from the game's own icons.
GREEN, GREY = ((154, 176, 154), (76, 111, 77)), ((205, 205, 205), (150, 150, 150))
# How far the light edge goes to white and the dark edge to black.
LIT, DARK = .58, .62
# How dark the engraved emblem is.
ENGRAVED = .42
# The emblem of the small pictures, pixel by pixel: one blade up, two down. Narrow vehicles only have room for a dot a blade.
SMALL_EMBLEM = np.array([[0, 1, 1, 1, 0], [0, 0, 1, 0, 0], [0, 0, 0, 0, 0], [1, 1, 0, 1, 1], [1, 0, 0, 0, 1]]) * 1.5
DOT_EMBLEM = np.array([[0, 1, 0], [0, 0, 0], [1, 0, 1]]) * 1.6
# Opacity of the black halo by distance from the vehicle in pixels, in the large and small pictures.
HALO = ((0, 1, 2, 3, 4, 5), (.85, .5, .28, .13, .04, 0)), ((0, 1, 2, 3), (.8, .32, .08, 0))
# Renders are 1000 by 700. Shapes may leave that frame, so every silhouette gets this margin.
MARGIN = 250
# Hull of the Atomic Tank inside its own render: left, right and bottom.
HULL = (27, 827, 487)
# Gaps between the road wheels: first, last and count of the wheel centres, then width and top of a gap.
WHEELS = (196, 710, 8, 28, 460)
# Superstructures as polygons, and guns as (x, y, x, y, width), in the coordinates of the Atomic Tank's render.
# Cuts are boxes that part the turret from the hull.
# Emblems are the radiation sign engraved on the large icon: centre and radius.
SHAPES = {
    "atomic_tank": dict(cuts=[(0, 304, 110, 330)], emblem=(330, 335, 82)),
    "atomic_mech": dict(cuts=[(500, 0, 1000, 45)], wheels=False, emblem=(425, 150, 88)),
    "atomic_td": dict(polygons=[[(60, 330), (110, 236), (200, 214), (470, 214), (610, 340)], [(250, 220), (250, 188), (320, 188), (320, 220)]],
                      guns=[(480, 274, 1060, 274, 34), (1010, 274, 1075, 274, 56)], emblem=(335, 325, 84)),
    "atomic_spg": dict(polygons=[[(24, 330), (24, 215), (75, 125), (390, 125), (500, 235), (500, 330)], [(180, 130), (180, 95), (255, 95), (255, 130)]],
                       cuts=[(0, 300, 110, 330)], guns=[(400, 215, 930, 45, 42), (868, 65, 935, 43, 64)], emblem=(275, 250, 98)),
    "atomic_aa": dict(polygons=[[(170, 335), (200, 190), (250, 160), (470, 160), (530, 240), (530, 335)], [(150, 165), (120, 40), (165, 30), (235, 165)]],
                      guns=[(400, 215, 760, -65, 44), (485, 270, 845, -10, 44)], emblem=(350, 285, 92)),
    # tilt turns the render, in degrees. detail is how strongly the model's own light and dark shows. thin keeps slender parts and
    # bold thickens them by so many pixels of the finished icon.
    "light_mech": dict(detail=.3), "assault_mech": dict(detail=.3), "heavy_mech": dict(detail=.3), "super_heavy_mech": dict(detail=.3),
    "anti_air": dict(detail=.3, thin=3), "blimp": dict(render=V.CACHE / "blimp_plain_icon.png", detail=.22, thin=3),
    "rpg": dict(render=V.ROOT / "agent_tools/cache/weapon_icons/at_1.png", tilt=24, detail=.2, thin=3, bold=.55), "motorized": dict(),
    "howitzer": dict(render=V.CACHE / "howitzer_grey.png", detail=.2, thin=3, bold=.3), "himars": dict(render=V.CACHE / "himars_raised_grey.png", detail=.3),
}
MODERN = "unit_modern_armor"
# Boxes are left, top, right, bottom of the vehicle in the large (76 by 42) and small (30 by 12) picture. truck adds a small lorry.
# files: the pictures to write for the division designer, the map and texts. None where the game shows another picture.
# symbol: the parts of the NATO symbol, see symbol().
WALKER = dict(oval="high", legs=2)
UNITS = {
    "atomic_tank": dict(label="Atomic Tank", large=(4, 8, 73, 36), small=(1, 1, 28, 11), symbol=dict(oval="mid", bars="left", atom=11.5),
                        files=(MODERN + "_icon", "onmap_" + MODERN + "_icon", MODERN + "_icon_small")),
    "atomic_td": dict(label="Atomic Tank Destroyer", large=(4, 8, 73, 34), small=(1, 1, 28, 11), symbol=dict(oval="mid", bars="left", v=True, dot=True, atom=17),
                      files=(MODERN + "_at_icon", None, MODERN + "_icon_AT_small")),
    "atomic_spg": dict(label="Atomic SP Artillery", large=(8, 5, 70, 36), small=(2, 0, 27, 11), symbol=dict(oval="mid", bars="left", dot=True, atom=11.5),
                       files=(MODERN + "_artillery_icon", None, MODERN + "_icon_art_small")),
    "atomic_aa": dict(label="Atomic SP Anti-Air", large=(8, 3, 68, 37), small=(3, 0, 26, 11), symbol=dict(oval="mid", bars="left", triangle=True, atom=5.5),
                      files=(MODERN + "_antiair_icon", None, MODERN + "_icon_AA_small")),
    "atomic_td_support": dict(label="Atomic TD Support", shape="atomic_td", large=(14, 12, 74, 34), small=(7, 2, 29, 11), symbol=dict(oval="mid", bars="left", v=True, dot=True, atom=17, plus=(9, 17.5)),
                              files=("support_unit_modern_tank_destroyer_icon", None, "support_unit_modern_tank_destroyer_icon_small")),
    "atomic_aa_support": dict(label="Atomic AA Support", shape="atomic_aa", large=(16, 6, 70, 37), small=(7, 0, 28, 11), symbol=dict(oval="mid", bars="left", triangle=True, atom=5.5, plus=(9, 5.5)),
                              files=("support_unit_modern_spaa_icon", None, "support_unit_modern_spaa_icon_small")),
    "atomic_mech": dict(label="Atomic Mech", large=(12, 2, 64, 39), small=(5, 0, 25, 12), symbol=dict(WALKER, bars="left", atom=11.5),
                        files=("unit_atomic_mech_icon", "onmap_unit_atomic_mech_icon", "lok_unit_atomic_mech_icon_small"), old="unit_medium_mech_icon"),
    "light_mech": dict(label="Infantry Walker", large=(12, 2, 64, 39), small=(5, 0, 25, 12), symbol=WALKER,
                       files=("unit_light_mech_icon", "onmap_unit_small_mech_icon", "lok_unit_infantry_walker_icon_small")),
    "medium_mech": dict(label="Battle Walker", shape="assault_mech", large=(12, 2, 64, 39), small=(5, 0, 25, 12), symbol=dict(WALKER, bars="medium"),
                        files=("unit_medium_mech_icon", "onmap_unit_medium_mech_icon", "lok_unit_battle_walker_icon_small")),
    "heavy_mech": dict(label="Siegebreaker Walker", large=(8, 2, 68, 39), small=(3, 0, 27, 12), symbol=dict(WALKER, legs=4, bars="heavy"),
                       files=("unit_heavy_mech_icon", "onmap_unit_heavy_mech_icon", "lok_unit_siegebreaker_walker_icon_small")),
    "super_heavy_mech": dict(label="Titan Mech", large=(12, 1, 64, 40), small=(5, 0, 25, 12), symbol=dict(WALKER, bars="super"),
                             files=("unit_super_heavy_mech_icon", "onmap_super_heavy_mech_icon", None)),
    "cruiser_walker": dict(label="Cruiser Walker (support)", shape="super_heavy_mech", large=(18, 1, 66, 40), small=(9, 0, 27, 12), symbol=dict(WALKER, bars="cruiser"), plus=True,
                           files=("unit_superheavy_mech_support_icon", None, "lok_unit_cruiser_walker_icon_small"), old="unit_super_heavy_mech_icon"),
    "blimp": dict(label="Armored Blimp Carrier", large=(3, 6, 74, 34), small=(0, 1, 29, 11), symbol=dict(airship=True, bars="heavy"),
                  files=("unit_armored_blimp_carrier_icon", "onmap_unit_armored_blimp_carrier_icon", None)),
    "anti_tank": dict(label="Anti-Tank", shape="rpg", large=(10, 7, 68, 36), small=(3, 0, 27, 12), symbol=dict(v=True, missile=(2.5, 14)),
                      files=("unit_at_icon", "onmap_unit_at_icon", "unit_anti_tank_icon_small")),
    "mot_anti_tank": dict(label="Motorized Anti-Tank", shape="rpg", truck=((3, 3, 28, 15), (0, 0, 10, 6)), large=(16, 11, 72, 38), small=(6, 1, 29, 12), symbol=dict(v=True, missile=(2.5, 14), wheels=True),
                          files=("unit_mot_at_icon", "onmap_unit_mot_at_icon", "unit_mot_anti_tank_icon_small")),
    "anti_tank_support": dict(label="Anti-Tank Support", shape="rpg", large=(16, 9, 72, 37), small=(8, 0, 29, 12), symbol=dict(v=True, missile=(2.5, 14), plus=(7, 16.5)), plus=True,
                              files=("support_unit_at_icon", None, "support_AT_small")),
    "anti_air": dict(label="Anti-Air", large=(12, 2, 66, 38), small=(4, 0, 26, 12), symbol=dict(triangle=False, missile=(8, 20.5)),
                     files=("unit_anti_air_icon", "onmap_unit_anti_air_icon", "unit_anti_air_icon_small")),
    "mot_anti_air": dict(label="Motorized Anti-Air", shape="anti_air", truck=((3, 3, 28, 15), (0, 0, 10, 6)), large=(27, 9, 73, 39), small=(10, 0, 29, 12), symbol=dict(triangle=False, missile=(8, 20.5), wheels=True),
                         files=("unit_mot_anti_air_icon", "onmap_unit_mot_anti_air_icon", "unit_mot_anti_air_icon_small")),
    "anti_air_support": dict(label="Anti-Air Support", shape="anti_air", large=(23, 5, 71, 38), small=(9, 0, 29, 12), symbol=dict(triangle=False, missile=(8, 20.5), plus=(7, 6)), plus=True,
                             files=("support_unit_anti_air_icon", None, "support_AA_small")),
    "artillery": dict(label="Artillery", shape="howitzer", large=(4, 6, 73, 37), small=(1, 0, 29, 12), symbol=dict(dot=True),
                      files=("unit_art_icon", "onmap_unit_art_icon", "unit_artillery_icon_small")),
    "mot_artillery": dict(label="Motorized Artillery", shape="howitzer", truck=((3, 3, 28, 15), (0, 0, 10, 6)), large=(9, 11, 73, 38), small=(4, 1, 29, 12), symbol=dict(dot=True, wheels=True),
                          files=("unit_mot_art_icon", "onmap_unit_mot_art_icon", "unit_mot_artillery_icon_small")),
    "artillery_support": dict(label="Artillery Support", shape="howitzer", large=(14, 9, 73, 37), small=(7, 0, 29, 12), symbol=dict(dot=True, plus=(7, 11.5)), plus=True,
                              files=("support_unit_art_icon", None, "support_art_small")),
    "motorized_rocket": dict(label="Motorized Rocket Artillery", shape="himars", large=(7, 3, 69, 38), small=(2, 0, 28, 11), symbol=dict(dot=True, rockets=True, wheels=True),
                             files=("unit_motorized_rocket_brigade_icon", "onmap_unit_motorized_rocket_brigade_icon", "unit_motorized_artillery_icon_small")),
}
for _name in ("atomic_td_support", "atomic_aa_support"):
    UNITS[_name]["plus"] = True
# These get a new symbol. The Paluush masters named in ELEMENTS get their element as picture too, the others keep theirs.
MASTER = dict(plus=(5, 11.5))
KEPT = {
    "power_infantry": ("Power Infantry", dict(cross=True, emblem="plate")),
    "power_motorized": ("Power Motorized", dict(cross=True, emblem="plate", wheels=True)),
    "meowrines": ("Meowrines", dict(cross=True, emblem="cat", bars="heavy")),
    "firemasters": ("Firemasters", dict(cross=True, ring=True, emblem="flame")),
    "thundermasters": ("Thundermasters", dict(cross=True, ring=True, emblem="bolt")),
    "lightmaster_interceptors": ("Lightmaster Interceptors", dict(triangle=False, ring=True, emblem="sun", low=True)),
    "earthmaster_sappers": ("Earthmaster Sappers", dict(MASTER, ring=True, emblem="mountain")),
    "watermaster_engineers": ("Watermaster Engineers", dict(MASTER, ring=True, emblem="waves")),
    "healmasters_company": ("Healmasters Company", dict(MASTER, ring=True, emblem="heart")),
    "electromaster_coordinators": ("Electromaster Coordinators", dict(MASTER, ring=True, emblem="magnet")),
    "metalmaster_scrappers": ("Metalmaster Scrappers", dict(MASTER, ring=True, emblem="gear")),
    "airmaster_recon": ("Airmaster Recon", dict(slash=True, plus=(5, 5.5), ring=True, emblem="wind")),
    "ultra_heavy_armor": ("Riesigerkatzenpanzer", dict(oval="mid", ears=True, bars="giant")),
}
ELEMENTS = ("lightmaster_interceptors", "earthmaster_sappers", "watermaster_engineers", "healmasters_company", "electromaster_coordinators", "metalmaster_scrappers", "airmaster_recon")
for _name, (_label, _symbol) in KEPT.items():
    if _name in ELEMENTS:
        SHAPES[_name] = dict(element=_symbol["emblem"], wheels=False)
    UNITS[_name] = dict(label=_label, symbol=_symbol, keep=_name not in ELEMENTS, large=(20, 6, 56, 37), small=(9, 1, 21, 11), files=(f"unit_{_name}_icon", f"onmap_unit_{_name}_icon", None))
# Thin signs need their map picture pixel by pixel.
for _name, _box, _rows in (("lightmaster_interceptors", (10, 1, 21, 12), ("#....#....#", ".#...#...#.", "...........", "....###....", "...#####...", "##.#####.##", "...#####...", "....###....", "...........", ".#...#...#.", "#....#....#")),
                           ("airmaster_recon", (9, 1, 21, 11), ("......###...", ".....#...#..", ".........#..", "########....", "............", "###########.", "...........#", "######.....#", "......#..##.", "....##......"))):
    SHAPES[_name + "_small"] = dict(element="", pixels=_rows, wheels=False)
    UNITS[_name].update(small=_box, small_shape=_name + "_small")
FOLDERS = (LARGE, SMALL, TEXT)


def game(file):
    return Image.open(V.GAME / file).convert("RGBA")


def load(file):
    return Image.open(V.ROOT / file).convert("RGBA") if (V.ROOT / file).exists() else game(file)


def trefoil(draw, x, y, r, fill=255):
    """The radiation sign: a dot and three blades."""
    box = (x - r, y - r, x + r, y + r)
    for start in (240, 0, 120):
        draw.pieslice(box, start, start + 60, fill=fill)
    for part, colour in ((.36, 255 - fill), (.22, fill)):
        draw.ellipse((x - r * part, y - r * part, x + r * part, y + r * part), fill=colour)


@lru_cache(None)
def silhouette(name):
    """Mask, the model's light and dark (0 on average) and the emblem, all cropped to the vehicle."""
    shape = SHAPES[name]
    if "element" in shape:
        if "pixels" in shape:
            rows = shape["pixels"]
            page = Image.fromarray(np.array([[255 * (c == "#") for c in row] for row in rows], np.uint8)).resize((len(rows[0]) * 40, len(rows) * 40), Image.NEAREST)
        else:
            page = Image.new("L", (1000, 1000))
            emblem(ImageDraw.Draw(page), shape["element"], 500, 500, 360, 95)
        page = page.crop(page.getbbox())
        return page, Image.new("F", page.size), Image.new("L", page.size)
    file = shape.get("render", V.CACHE / f"{'atomic_tank_hull' if 'polygons' in shape else name}_grey_icon.png")
    render = Image.open(file).convert("RGBA")
    if "tilt" in shape:
        render = render.rotate(shape["tilt"], Image.BICUBIC, expand=True)
    alpha = render.getchannel("A").point(lambda a: 255 * (a > 128))
    page = Image.new("L", (render.width + 2 * MARGIN, render.height + 2 * MARGIN))
    draw, light = ImageDraw.Draw(page), np.zeros((page.height, page.width))
    if "polygons" in shape:
        hull = alpha.crop(alpha.getbbox())
        scale = (HULL[1] - HULL[0]) / hull.width
        hull = hull.resize((round(hull.width * scale), round(hull.height * scale)))
        page.paste(hull, (MARGIN + HULL[0], MARGIN + HULL[2] - hull.height))
        for polygon in shape["polygons"]:
            draw.polygon([(x + MARGIN, y + MARGIN) for x, y in polygon], fill=255)
        for x, y, x2, y2, width in shape["guns"]:
            draw.line((x + MARGIN, y + MARGIN, x2 + MARGIN, y2 + MARGIN), fill=255, width=width)
    else:
        # Aerials and other hairs only blur the outline at this size.
        k = shape.get("thin", 6)
        solid = binary_closing(binary_opening(np.pad(np.asarray(alpha) > 128, MARGIN), iterations=k), iterations=k)
        page.paste(Image.fromarray((solid * 255).astype(np.uint8)))
        if "detail" in shape:
            tone = np.pad(np.asarray(render.convert("L"), float), MARGIN)
            weight = gaussian_filter(solid.astype(float), 60)
            around = gaussian_filter(tone * solid, 60) / np.maximum(weight, 1e-3)
            light = np.clip((tone - around) / 35, -1, 1) * solid * shape["detail"]
    gaps = []
    if shape.get("wheels", name.startswith("atomic")):
        first, last, count, width, top = WHEELS
        pitch = (last - first) / (count - 1)
        gaps = [(first + (i + .5) * pitch - width / 2, top, first + (i + .5) * pitch + width / 2, HULL[2] + 5) for i in range(count - 1)]
    for box in gaps + shape.get("cuts", []):
        draw.rectangle([v + MARGIN for v in box], fill=0)
    sign = Image.new("L", page.size)
    if "emblem" in shape:
        x, y, r = shape["emblem"]
        trefoil(ImageDraw.Draw(sign), x + MARGIN, y + MARGIN, r)
    box = page.getbbox()
    return page.crop(box), Image.fromarray(light.astype(np.float32)).crop(box), sign.crop(box)


def vehicle(name, size, box, ramp):
    """The silhouette painted like the game's: lit from the top left, dark underneath, in a black halo."""
    mask, light, emblem = silhouette(name)
    scale = min((box[2] - box[0]) / mask.width, (box[3] - box[1]) / mask.height)
    if bold := SHAPES[name].get("bold"):
        near = distance_transform_edt(np.asarray(mask) < 128) <= bold / scale
        mask = Image.fromarray((near * 255).astype(np.uint8))
    h, w = round(mask.height * scale), round(mask.width * scale)
    x, y = (box[0] + box[2] - w) // 2, box[3] - h

    def place(picture, peak):
        page = np.zeros((size[1] + 2, size[0] + 2))  # One spare pixel all round for the edges.
        page[y + 1:y + 1 + h, x + 1:x + 1 + w] = np.asarray(picture.resize((w, h), Image.BOX), float) / peak
        return page
    alpha, light, emblem = place(mask, 255), place(light, 1)[1:-1, 1:-1], place(emblem, 255)
    if size[0] < 40 and emblem.any():
        row, column = (int(round((n * emblem.sum(1 - i)).sum() / emblem.sum())) for i, n in enumerate(np.arange(k) for k in emblem.shape))
        emblem = np.zeros_like(emblem)
        stamp = SMALL_EMBLEM if name in ("atomic_tank", "atomic_spg") else DOT_EMBLEM
        reach = len(stamp) // 2
        emblem[row - reach:row + reach + 1, column - reach:column + reach + 1] = stamp
    above, below, back, front = alpha[:-2, 1:-1], alpha[2:, 1:-1], alpha[1:-1, :-2], alpha[1:-1, 2:]
    alpha = alpha[1:-1, 1:-1]
    rows, columns = np.mgrid[:size[1], :size[0]]
    # The gradient ends a little past the middle of the vehicle.
    along = np.clip((columns - x) / w * 1.25 + (rows - y) / h * .55 - .15, 0, 1)
    colour = np.array(ramp[0]) + along[..., None] * (np.array(ramp[1]) - np.array(ramp[0]))
    colour = colour * (1 + light[..., None])
    lit = np.clip((1 - above) + .5 * (1 - back), 0, 1) * LIT
    dark = np.clip((1 - below) + .35 * (1 - front), 0, 1) * (1 - .7 * (1 - above)) * DARK
    # The emblem is sunk into the metal: dark inside, with light caught on its lower edge.
    lip = np.clip(emblem[:-2, :-2] - emblem[1:-1, 1:-1], 0, 1) * .4 * (size[0] > 40)
    colour = colour * (1 - ENGRAVED * emblem[1:-1, 1:-1])[..., None]
    lit = np.maximum(lit, lip)
    colour = colour + (np.array((235, 240, 235)) - colour) * lit[..., None]
    colour = colour * (1 - dark[..., None])
    halo = np.interp(distance_transform_edt(np.pad(alpha, 6) < .5)[6:-6, 6:-6], *HALO[size[0] < 40])
    halo = np.maximum(halo * .9, gaussian_filter(halo, .7))
    total = alpha + halo * (1 - alpha)
    mixed = colour * alpha[..., None] / np.maximum(total, 1e-6)[..., None]
    return Image.fromarray(np.dstack([mixed, total * 255]).clip(0, 255).round().astype(np.uint8))


def emblem(draw, name, x, y, r, line):
    """Small filled signs inside a circle of radius r."""
    def at(*points):
        return [(x + a * r, y + b * r) for a, b in points]

    def shape(*points):
        draw.polygon(at(*points), fill=255)

    def disc(a, b, size, fill=255):
        draw.ellipse((x + (a - size) * r, y + (b - size) * r, x + (a + size) * r, y + (b + size) * r), fill=fill)

    def turned(points, angle):
        c, s = math.cos(angle), math.sin(angle)
        return [(a * c - b * s, a * s + b * c) for a, b in points]
    if name == "plate":  # A breastplate with its neck cut out.
        shape((-1.15, -1), (-.5, -1), (-.25, -.5), (.25, -.5), (.5, -1), (1.15, -1), (1.15, -.2), (.7, .05), (.6, .95), (-.6, .95), (-.7, .05), (-1.15, -.2))
    elif name == "cat":
        shape((-1.05, -1.25), (-.35, -.7), (.35, -.7), (1.05, -1.25), (1.1, .1), (.55, .85), (-.55, .85), (-1.1, .1))
        disc(-.42, -.02, .2, 0)
        disc(.42, -.02, .2, 0)
    elif name == "flame":
        shape((.1, -1.1), (.5, -.45), (.75, .15), (.6, .7), (.2, 1), (-.3, 1), (-.7, .65), (-.75, .1), (-.45, -.3), (-.3, .05), (-.1, -.4))
    elif name == "bolt":
        shape((.35, -1.1), (-.65, .2), (-.1, .2), (-.35, 1.1), (.65, -.25), (.1, -.25))
    elif name == "sun":
        disc(0, 0, .48)
        for i in range(8):
            shape(*turned([(.62, -.14), (1.1, 0), (.62, .14)], i * math.pi / 4))
    elif name == "mountain":
        shape((-1.05, .7), (-.3, -.85), (.1, -.1), (.35, -.5), (1.05, .7))
    elif name == "waves":
        for b in (-.5, .1, .7):
            draw.line(at(*[(-1 + i / 12, b + .2 * math.sin(i / 24 * 4 * math.pi)) for i in range(25)]), fill=255, width=round(line * 1.1))
    elif name == "heart":
        disc(-.42, -.3, .5)
        disc(.42, -.3, .5)
        shape((-.89, -.1), (0, -.35), (.89, -.1), (0, 1))
    elif name == "magnet":  # A horseshoe magnet, poles up.
        for low, colour in ((1, 255), (.45, 0)):
            draw.pieslice((x - .85 * low * r, y + (.15 - .85 * low) * r, x + .85 * low * r, y + (.15 + .85 * low) * r), 0, 180, fill=colour)
        for a, b in ((-.85, -.38), (.38, .85)):
            draw.rectangle((x + a * r, y - .3 * r, x + b * r, y + .17 * r), fill=255)
            draw.rectangle((x + a * r, y - .95 * r, x + b * r, y - .5 * r), fill=255)
    elif name == "gear":
        for i in range(8):
            shape(*turned([(-.2, -1.05), (.2, -1.05), (.28, 0), (-.28, 0)], i * math.pi / 4))
        disc(0, 0, .75)
        disc(0, 0, .32, 0)
    elif name == "wind":
        for b, reach, up in ((-.35, .45, -1), (.1, .75, -1), (.5, .3, 1)):
            draw.line(at((-1, b), (reach, b)), fill=255, width=line)
            draw.arc((x + (reach - .3) * r, y + (b - (.6 if up < 0 else 0)) * r, x + (reach + .3) * r, y + (b + (0 if up < 0 else .6)) * r), *((-90 - 90, 90) if up < 0 else (-90, 180)), fill=255, width=line)


# The same signs for the small plates, pixel by pixel, since shrunken ones turn into blobs.
STAMPS = {
    "plate": ("###...###", "####.####", "#########", ".#######.", "..#####..", "..#####..", "..#####.."),
    "cat": ("#.....#", "##...##", "#######", "#.###.#", "#######", ".#####.", "..###.."),
    "flame": ("...#...", "..##...", "..###.#", ".######", "##.####", "##..###", ".##.##.", "..###.."),
    "bolt": ("....##", "...##.", "..##..", ".#####", "...##.", "..##..", ".##...", ".#...."),
    "sun": ("#..#..#", ".......", "..###..", "#.###.#", "..###..", ".......", "#..#..#"),
    "mountain": ("...#.....", "..###....", "..###.#..", ".#######.", ".#######.", "#########"),
    "waves": (".##...##.", "#..#.#..#", "....#....", ".##...##.", "#..#.#..#", "....#...."),
    "heart": (".##.##.", "#######", "#######", "#######", ".#####.", "..###..", "...#..."),
    "magnet": ("##...##", ".......", "##...##", "##...##", "##...##", "###.###", ".#####.", "..###.."),
    "gear": ("...#...", ".#####.", ".##.##.", "##...##", ".##.##.", ".#####.", "...#..."),
    "wind": (".....##..", ".......#.", "#######..", ".........", "########.", "........#", "####..##."),
}


def symbol(parts, small):
    """A NATO symbol on the game's empty plate. Parts are placed on the 45 by 23 pixels inside the large frame."""
    size = 30 if small else 76
    plate = game(SMALL + "onmap_unit_light_tank_icon.dds" if small else LARGE + "unit_light_tank_icon.dds").crop((size, 0, 2 * size, 12 if small else 42))
    pixels = np.asarray(plate).copy()
    x0, y0, w, h = (3, 1, 23, 10) if small else (15, 11, 45, 23)
    pixels[y0:y0 + h, x0 + 2:x0 + w - 2] = pixels[y0:y0 + h, x0 + 2:x0 + 3]
    k = 16
    page = Image.new("L", (w * k, h * k))
    draw = ImageDraw.Draw(page)
    sx, sy = w / 45 * k, h / 23 * k
    unit = (sx + sy) / 2
    line = round(k * (.9 if small else 1.15))

    def at(*points):
        return [(x * sx, y * sy) for x, y in points]

    def ring(box, radius=None):
        a, b = at(box[:2], box[2:])
        if radius is None:
            draw.ellipse((*a, *b), outline=255, width=line)
        else:
            draw.rounded_rectangle((*a, *b), radius * unit, outline=255, width=line)

    def disc(x, y, r):
        draw.ellipse((x * sx - r * unit, y * sy - r * unit, x * sx + r * unit, y * sy + r * unit), fill=255)
    for left, right in {"left": [(2, 5)], "medium": [(2, 5), (40, 43)], "heavy": [(2, 6)], "super": [(1, 7)], "cruiser": [(1, 7), (38, 44)], "giant": [(0, 9)]}.get(parts.get("bars"), []):
        a, b = round(left * w / 45) * k, max(round(right * w / 45), round(left * w / 45) + 1) * k
        draw.rectangle((a, 0, b - 1, h * k), fill=255)
    middle = 26 if parts.get("bars") == "giant" else 22.5
    if parts.get("oval") == "mid":
        ring((middle - 11, 3.5, middle + 11, 19.5), 7.5)
    if parts.get("ears"):
        for side in (-1, 1):
            draw.polygon(at((middle + 8.5 * side, .3), (middle + 9.2 * side, 6), (middle + 3.5 * side, 4)), fill=255)
    if parts.get("cross"):
        draw.line(at((0, 0), (45, 23)), fill=255, width=line)
        draw.line(at((0, 23), (45, 0)), fill=255, width=line)
    if parts.get("slash"):
        draw.line(at((0, 23), (45, 0)), fill=255, width=line)
    if parts.get("oval") == "high":
        ring((10.5, 1.5, 34.5, 13.5), 6)
    legs = {2: (15.5, 29.5), 4: (13, 19, 26, 32)}.get(parts.get("legs"), ())
    for x in legs:  # Hip, knee, ankle and a foot, bent outwards.
        out = -1 if x < 22.5 else 1
        draw.line(at((x, 13), (x + 2.8 * out, 17), (x, 21), (x + 2.6 * out, 21.6)), fill=255, width=round(line * 1.15), joint="curve")
    if parts.get("v"):
        draw.line(at((0, 0), (22.5, 23), (45, 0)), fill=255, width=line)
    if "triangle" in parts:
        draw.line(at((0, 23), (22.5, 0), (45, 23)), fill=255, width=line)
        if parts["triangle"]:
            draw.line(at((11.5, 11.5), (33.5, 11.5)), fill=255, width=line)
    if parts.get("dot"):
        disc(22.5, 14.5 if parts.get("rockets") else 11.5, 2.4)
    if "missile" in parts:  # A tall arch closed by a fin line.
        top, bottom = parts["missile"]
        a, b = at((19.4, top), (25.6, top + 7))
        draw.arc((*a, *b), 180, 360, fill=255, width=line)
        half = line / 2 / sx
        for x in (19.4 + half, 25.6 - half):
            draw.line(at((x, top + 3.4), (x, bottom)), fill=255, width=line)
        draw.line(at((17.6, bottom), (27.4, bottom)), fill=255, width=line)
    if "emblem" in parts and small:
        stamp = STAMPS[parts["emblem"]]
        left, top = (w - len(stamp[0])) // 2, h - len(stamp) if parts.get("low") else (h - len(stamp)) // 2
        cells = [(left + i, top + j) for j, row in enumerate(stamp) for i, c in enumerate(row) if c == "#"]
        for value, grow in ((0, 1), (255, 0)):  # Clear the lines around the sign first.
            for i, j in cells:
                draw.rectangle(((i - grow) * k, (j - grow) * k, (i + 1 + grow) * k - 1, (j + 1 + grow) * k - 1), fill=value)
    elif "emblem" in parts:
        x, y = 22.5 * sx, (14 if parts.get("low") else 11.5) * sy
        radius = (5.2 if parts.get("low") else 6.2) * unit
        clear = radius + 2.4 * k
        draw.ellipse((x - clear, y - clear, x + clear, y + clear), fill=0)
        if parts.get("ring"):
            draw.ellipse((x - clear, y - clear, x + clear, y + clear), outline=255, width=line)
        emblem(draw, parts["emblem"], x, y, radius, line)
    if parts.get("rockets"):  # Two chevrons over the dot mark rocket launchers.
        for y in (2.2, 5.4):
            draw.line(at((17, y + 3.6), (22.5, y), (28, y + 3.6)), fill=255, width=line)
    if parts.get("wheels"):
        disc(12.5, 21.6, 2.4)
        disc(32.5, 21.6, 2.4)
    if parts.get("airship"):
        ring((11, 5, 41, 18))
        for up in (-1, 1):
            draw.polygon(at((8.5, 11.5 + 7.5 * up), (12, 11.5 + 7.5 * up), (17, 11.5 + 4 * up), (12.5, 11.5 + 2 * up)), fill=255)
        draw.polygon(at((20, 8.5), (20, 14.5), (26.5, 11.5)), fill=255)
        draw.polygon(at((33, 8.5), (33, 14.5), (26.5, 11.5)), fill=255)
    if "plus" in parts:
        x, y = parts["plus"]
        # On whole pixels, or it turns into a blob in the small symbols.
        x, y, arm, thick = (int(x * w / 45), int(y * h / 23), 1, 1) if small else (int(x), int(y), 3, 2)
        far = arm + thick
        draw.rectangle(((x - arm) * k, y * k, (x + far) * k - 1, (y + thick) * k - 1), fill=255)
        draw.rectangle((x * k, (y - arm) * k, (x + thick) * k - 1, (y + far) * k - 1), fill=255)
    if "atom" in parts:
        trefoil(draw, 39.4 * sx, parts["atom"] * sy, (5 if not small else 5.4) * unit)
    ink = np.asarray(page.resize((w, h), Image.BOX), float)[..., None] / 255
    inside = pixels[y0:y0 + h, x0:x0 + w]
    inside[..., :3] = (inside[..., :3] * (1 - ink) + 12 * ink).round()
    return Image.fromarray(pixels)


def icons(name):
    """The large, map and text pictures by file, None where the game shows another picture."""
    spec = UNITS[name]
    out = []
    for i, (folder, file) in enumerate(zip(FOLDERS, spec["files"])):
        if not file:
            out.append(None)
            continue
        size, box, ramp = ((30, 12), spec.get("small"), GREY if i == 1 else GREEN) if i else ((76, 42), spec.get("large"), GREEN)
        picture = load(folder + file + ".dds").crop((0, 0, *size)) if spec.get("keep") else vehicle(spec.get("small_shape" if i else "shape", spec.get("shape", name)), size, box, ramp)
        if "truck" in spec:
            picture.alpha_composite(vehicle("motorized", size, spec["truck"][i > 0], ramp))
        if spec.get("plus"):  # The game's own blue plus of support companies.
            old = np.asarray(game(LARGE + "support_unit_modern_spaa_icon.dds" if i == 0 else TEXT + "support_unit_modern_spaa_icon_small.dds")).astype(int)[:, :size[0]]
            blue = (old[..., 2] > old[..., 1] + 25) & (old[..., 3] > 60)
            pixels = np.asarray(picture).copy()
            pixels[blue] = old[blue]
            picture = Image.fromarray(pixels)
        image = Image.new("RGBA", (size[0] * 2, size[1]))
        image.paste(picture, (0, 0))
        image.paste(symbol(spec["symbol"], i > 0), (size[0], 0))
        out.append((folder + file + ".dds", image))
    return out


def main():
    made = {name: icons(name) for name in UNITS}
    if "--install" in sys.argv:
        for file, image in (entry for files in made.values() for entry in files if entry):
            image.save(V.ROOT / file)
            print("Wrote", file)
        return
    sheet({n: f for n, f in made.items() if n not in KEPT}, "proposal_division_icons.png")
    sheet({n: made[n] for n in KEPT}, "proposal_nato_symbols.png")


def sheet(made, file):
    half = (len(made) + 1) // 2
    page = Image.new("RGB", (2 * 1010, 40 + 170 * half), (90, 90, 70))
    draw = ImageDraw.Draw(page)

    def show(image, x, y, k):
        big = image.resize((image.width * k, image.height * k), Image.NEAREST)
        page.paste(big, (x, y), big)
    for column in range(2):
        for x, text in ((14, "NEW"), (480, "NEW, REAL SIZE"), (640, "MAP AND TEXT"), (845, "CURRENT")):
            draw.text((column * 1010 + x, 8), text, fill=(210, 210, 190), font_size=15)
    for r, (name, files) in enumerate(made.items()):
        x, y = r // half * 1010, 40 + r % half * 170
        draw.text((x + 14, y), UNITS[name]["label"], fill="white", font_size=17)
        show(files[0][1], x + 10, y + 22, 3)
        show(files[0][1], x + 475, y + 60, 1)
        for k, entry in enumerate(files[1:]):
            if entry:
                show(entry[1], x + 640, y + 38 + 56 * k, 3)
            else:
                draw.text((x + 640, y + 46 + 56 * k), ("text icon" if k else "map icon") + " is shared", fill=(180, 180, 160), font_size=14)
        show(load(LARGE + UNITS[name].get("old", UNITS[name]["files"][0]) + ".dds"), x + 838, y + 60, 1)
    path = V.OUTPUT / file
    page.save(path)
    print("Wrote", path)


if __name__ == "__main__":
    main()
