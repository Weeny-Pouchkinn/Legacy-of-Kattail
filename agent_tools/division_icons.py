"""Draw battalion icons for the division designer from the vehicles' own models.

    python agent_tools/division_icons.py             previews, agent_tools/output/vehicle_camo/proposal_division_icons.png,
                                                     proposal_nato_symbols.png,
                                                     proposal_tank_icons.png and proposal_vehicle_icons.png
    python agent_tools/division_icons.py UNIT...     draws these units only, proposal_division_icons_chosen.png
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
from scipy.ndimage import binary_closing, binary_fill_holes, binary_opening, distance_transform_edt, gaussian_filter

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
# The division list shows rows 10 to 35 of the large picture and the designer 4 to 40, both around MIDDLE (measured on screenshots,
# the list with its icon at x = 23 in unitview.gui). Pictures are at most ROWS high and centred there. Map and text icons: ROWS and
# MIDDLE's second values, soft-skinned and tracked carriers are lower because they fill their whole outline.
LIST, ROWS, MIDDLE = (4, 10, 70, 35), (23, 10), ((37, 22.5), (15.4, 5.8))
LOW = {"motorized": 8, "mechanized": 8, "amphibious_mechanized": 8, "armored_car": 9, "landcruiser": 9, "riesigerkatzenpanzer": 9}
# The technology tree cuts the large picture off outside FRAME. Vehicles stay inside SAFE, centred.
FRAME, SAFE = (2, 5, 71, 41), (4, 7, 69, 38)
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
    "atomic_tank": dict(hull="atomic_tank_hull", model="atomic_tank", polygons=[], guns=[], cuts=[(0, 304, 110, 330)], emblem=(330, 335, 82)),
    "atomic_mech": dict(cuts=[(500, 0, 1000, 45)], wheels=False, emblem=(425, 150, 88)),
    "atomic_td": dict(polygons=[[(60, 330), (110, 236), (200, 214), (470, 214), (610, 340)], [(250, 220), (250, 188), (320, 188), (320, 220)]],
                      guns=[(480, 274, 980, 274, 34), (925, 274, 990, 274, 56)], emblem=(335, 325, 84)),
    "atomic_spg": dict(polygons=[[(24, 330), (24, 215), (75, 125), (390, 125), (500, 235), (500, 330)], [(180, 130), (180, 95), (255, 95), (255, 130)]],
                       cuts=[(0, 300, 110, 330)], guns=[(400, 225, 900, 100, 42), (838, 115, 905, 98, 64)], emblem=(275, 250, 98)),
    "atomic_aa": dict(polygons=[[(170, 335), (200, 190), (250, 160), (470, 160), (530, 240), (530, 335)], [(235, 165), (200, 80), (250, 70), (318, 165)]],
                      guns=[(400, 225, 750, 85, 44), (485, 282, 835, 142, 44)], emblem=(350, 285, 92)),
    # smooth closes notches and gaps of up to twice so many pixels of the finished icon and rounds the outline. Walkers, anti-air and
    # artillery are plain smooth shapes without detail (user decision).
    # Big vehicles stay smooth like the game's own icons: no detail on the Riesigerkatzenpanzer and the blimp (user decision).
    # tilt turns the render, in degrees. detail is how strongly the model's own light and dark shows. thin keeps slender parts and
    # bold thickens them by so many pixels of the finished icon.
    "light_mech": dict(smooth=1), "assault_mech": dict(smooth=.55), "heavy_mech": dict(smooth=.8, thin=3), "super_heavy_mech": dict(smooth=.8),
    "anti_air": dict(drawn=True, wheels=False), "blimp": dict(render=V.CACHE / "blimp_plain_icon.png", thin=3),
    "rpg": dict(render=V.ROOT / "agent_tools/cache/weapon_icons/at_1.png", tilt=24, detail=.2, thin=3, bold=.55), "motorized": dict(smooth=.4), "em_howitzer": dict(smooth=.3, thin=3, shorten=[(770, 890, 36), (60, 165, 8)], discs=[(450, 452, 82)]), "em_spg": dict(smooth=.45),
    "riesigerkatzenpanzer": dict(render=V.ROOT / "agent_tools/model_sources/riesigerkatzenpanzer/icon_side.png", thin=2, bold=.25),
    "howitzer": dict(render=V.CACHE / "howitzer_grey.png", smooth=.8, thin=3, bold=.3), "himars": dict(render=V.CACHE / "himars_raised_grey.png", smooth=.45),
}
MODERN = "unit_modern_armor"
SHAPES.update({
        "mechanized": dict(smooth=.6), "amphibious_mechanized": dict(smooth=.4, thin=3), "armored_car": dict(smooth=.5, thin=4),
    "chinook": dict(thin=1, bold=.55), "landcruiser": dict(smooth=.5),
})


# Every tank of a family stands on the same pixels: scale, left end and bottom of the hull in the large and small pictures. Support
# versions keep the large place, the plus moves to the corner. The small picture has no room for that.
PLACES = {"atomic": ((.061, 10, 32), (.0215, 5, 10), (.0215, 8, 10)), "light": ((.05, 16, 32), (.02, 7, 10), (.02, 9, 10)),
          "medium": ((.06, 10, 32), (.0215, 5, 10), (.0215, 8, 10)), "heavy": ((.067, 9, 31), (.0235, 4, 10), (.0235, 8, 10))}
# Remote systems need room for the gear and the tool, so their tank is smaller.
REMOTE = (.059, 6, 37)
# How much of the tank's own barrel to leave out, so that the tank fills more of the frame (icons only).
TRIM = {"atomic_tank": 30, "medium_tank": 205, "heavy_tank": 298}
# The part of the drawing that families share, around the hull.
FAMILY = (0, -20, 1180, 500)


def family(shape):
    """light, medium, heavy or atomic for tanks on a shared hull, None for everything else."""
    return shape.split("_")[0] if "polygons" in SHAPES.get(shape, ()) else None


def derived(name, top, size, wheels):
    """The tank itself, and tank destroyer, artillery and anti-air on a tank's own hull, with the turrets of the Atomic Tank's variants. top is the deck."""
    def move(x, y, sink=0):
        return 330 + (x - 330) * size, top + (y - 330) * size + sink
    SHAPES[name + "_tank"] = dict(hull=name + "_tank_hull", model=name + "_tank", polygons=[], guns=[], wheels=wheels, smooth=.35)
    for kind in ("td", "spg", "aa"):
        model = SHAPES["atomic_" + kind]
        SHAPES[f"{name}_{kind}"] = dict(hull=name + "_tank_hull", wheels=wheels, smooth=.35,
                                        polygons=[[move(x, y, 60 if y >= 325 else 0) for x, y in polygon] for polygon in model["polygons"]],
                                        guns=[(*move(a, b), *move(c, d), max(w * size, 34)) for a, b, c, d, w in model["guns"]])


# Flat artillery and anti-air turrets keep the variants inside the frame while the tank itself stays centred.
SQUASH = .66
for _kind in ("spg", "aa"):
    _shape = SHAPES["atomic_" + _kind]
    _flat = lambda y: 330 + (y - 330) * (SQUASH if y < 330 else 1)
    _x, _y, _r = _shape["emblem"]
    _shape.update(polygons=[[(x, _flat(y)) for x, y in polygon] for polygon in _shape["polygons"]], emblem=(_x, _flat(_y) + 26, _r * .9),
                  guns=[(a, _flat(b), c, _flat(d), w) for a, b, c, d, w in _shape["guns"]])
# Renders of build_thermobaric.py.
SHAPES.update({_size + "_thermobaric": dict(smooth=.45, wheels=False) for _size in ("light", "medium", "heavy")})
derived("light", 238, .82, (204, 704, 6, 24, 455))
derived("medium", 296, .88, (158, 677, 7, 24, 455))
derived("heavy", 336, .84, False)
# The Atomic Tank stands further right than the others, which leaves less room for the long barrel.
_td = SHAPES["atomic_td"]
_td["guns"] = [(a - 60 * (a > 900), b, c - 60, d, w) for a, b, c, d, w in _td["guns"]]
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
    "atomic_mech": dict(label="Atomic Mech", large=(10, 9, 64, 38), small=(5, 0, 25, 12), symbol=dict(WALKER, bars="left", atom=11.5),
                        files=("unit_atomic_mech_icon", "onmap_unit_atomic_mech_icon", "lok_unit_atomic_mech_icon_small")),
    "light_mech": dict(label="Infantry Walker", large=(10, 9, 64, 38), small=(5, 0, 25, 12), symbol=WALKER,
                       files=("unit_light_mech_icon", "onmap_unit_small_mech_icon", "lok_unit_infantry_walker_icon_small")),
    "medium_mech": dict(label="Battle Walker", shape="assault_mech", large=(9, 9, 64, 38), small=(4, 0, 24, 12), symbol=dict(WALKER, bars="medium"),
                        files=("unit_medium_mech_icon", "onmap_unit_medium_mech_icon", "lok_unit_battle_walker_icon_small")),
    "heavy_mech": dict(label="Siegebreaker Walker", large=(6, 9, 68, 38), small=(3, 0, 27, 12), symbol=dict(WALKER, legs=4, bars="heavy"),
                       files=("unit_heavy_mech_icon", "onmap_unit_heavy_mech_icon", "lok_unit_siegebreaker_walker_icon_small")),
    "super_heavy_mech": dict(label="Titan Mech", large=(10, 9, 64, 38), small=(5, 0, 25, 12), symbol=dict(WALKER, bars="super"),
                             files=("unit_super_heavy_mech_icon", "onmap_super_heavy_mech_icon", None)),
    "cruiser_walker": dict(label="Cruiser Walker (support)", shape="super_heavy_mech", large=(10, 9, 64, 38), small=(9, 0, 27, 12), symbol=dict(WALKER, bars="cruiser"), plus=True,
                           files=("unit_superheavy_mech_support_icon", None, "lok_unit_cruiser_walker_icon_small")),
    "ultra_heavy_armor": dict(label="Riesigerkatzenpanzer", shape="riesigerkatzenpanzer", large=(2, 5, 74, 37), small=(0, 0, 30, 11), symbol=dict(oval="mid", ears=True, bars="giant"),
                              files=("unit_ultra_heavy_armor_icon", "onmap_unit_ultra_heavy_armor_icon", None)),
    "blimp": dict(label="Armored Blimp Carrier", large=(3, 9, 74, 38), small=(0, 1, 29, 11), symbol=dict(airship=True, bars="heavy"),
                  files=("unit_armored_blimp_carrier_icon", "onmap_unit_armored_blimp_carrier_icon", None)),
    "anti_tank": dict(label="Anti-Tank", shape="rpg", large=(8, 9, 65, 38), small=(3, 0, 27, 12), symbol=dict(v=True, missile=(2.5, 14)),
                      files=("unit_at_icon", "onmap_unit_at_icon", "unit_anti_tank_icon_small")),
    "mot_anti_tank": dict(label="Motorized Anti-Tank", shape="rpg", truck=((6, 10, 24, 18), (1, 0, 10, 5)), large=(16, 11, 72, 38), small=(6, 1, 29, 12), symbol=dict(v=True, missile=(2.5, 14), wheels=True),
                          files=("unit_mot_at_icon", "onmap_unit_mot_at_icon", "unit_mot_anti_tank_icon_small")),
    "anti_tank_support": dict(label="Anti-Tank Support", shape="rpg", large=(16, 9, 72, 37), small=(8, 0, 29, 12), symbol=dict(v=True, missile=(2.5, 14), plus=(7, 16.5)), plus=True,
                              files=("support_unit_at_icon", None, "support_AT_small")),
    "anti_air": dict(label="Anti-Air", large=(8, 13, 66, 38), small=(5, 2, 27, 12), symbol=dict(triangle=False, missile=(8, 20.5)),
                     files=("unit_anti_air_icon", "onmap_unit_anti_air_icon", "unit_anti_air_icon_small")),
    "mot_anti_air": dict(label="Motorized Anti-Air", shape="anti_air", truck=((4, 10, 20, 18), (1, 0, 9, 4)), large=(27, 9, 73, 39), small=(10, 0, 29, 12), symbol=dict(triangle=False, missile=(8, 20.5), wheels=True),
                         files=("unit_mot_anti_air_icon", "onmap_unit_mot_anti_air_icon", "unit_mot_anti_air_icon_small")),
    "anti_air_support": dict(label="Anti-Air Support", shape="anti_air", large=(23, 5, 71, 38), small=(9, 2, 29, 12), symbol=dict(triangle=False, missile=(8, 20.5), plus=(7, 6)), plus=True,
                             files=("support_unit_anti_air_icon", None, "support_AA_small")),
    "artillery": dict(label="Artillery", shape="howitzer", large=(4, 10, 69, 38), small=(1, 0, 29, 12), symbol=dict(dot=True),
                      files=("unit_art_icon", "onmap_unit_art_icon", "unit_artillery_icon_small")),
    "mot_artillery": dict(label="Motorized Artillery", shape="howitzer", truck=((6, 10, 24, 18), (1, 0, 10, 5)), large=(10, 13, 69, 38), small=(4, 1, 29, 12), symbol=dict(dot=True, wheels=True),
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
# Tools of support units, cut from the game's own pictures: file, box in it, scale, place in the large picture and turn in degrees.
TOOLS = {
    "flame": ("unit_light_flamethrower_tank_icon", (12, 17, 31, 37), .8, (56, 21)),
    "binoculars": ("support_unit_armored_recon_icon", (45, 2, 63, 18), 1, (52, 4)),
    "parachute": ("support_unit_airborne_armored_recon_icon", (45, 5, 63, 15), 1, (52, 5)),
    "shovel": ("unit_engineer_icon", (16, 12, 62, 32), .42, (53, 25), 40),
    "wrench": ("support_unit_maintenance_company_icon", (16, 16, 66, 34), .36, (54, 23), 40),
    "radio": ("support_unit_signal_company_icon", (20, 4, 53, 38), .5, (54, 23)),
    "crates": ("unit_helicopter_transport_icon", (3, 27, 25, 39), 1, (3, 27)),
    "tent": ("unit_helicopter_field_hospital_icon", (5, 24, 23, 37), 1, (5, 25)),
    "low_binoculars": ("support_unit_armored_recon_icon", (45, 2, 63, 18), .8, (4, 24)),
}
TANKS, VEHICLES = [], []
SHAPES["bomb"] = dict(element="bomb", wheels=False)


def add(group, name, label, shape, files, large, small=(2, 0, 28, 12), **more):
    """A unit that keeps its NATO symbol and only gets a new picture."""
    group.append(name)
    UNITS[name] = dict(label=label, shape=shape, large=large, small=small, files=files, symbol=None, **more)


for _size, _label, _box, _wide, _old, _text in (("light", "Infantry Fighting Vehicle", (14, 7, 59, 38), (9, 7, 64, 38), "unit_light_tank", ("unit_light_armor_icon_art_AT_small", "unit_light_armor_icon_art_small", "unit_light_armor_icon_art_AA_small")),
                                                ("medium", "Main Battle Tank", (6, 7, 67, 38), (6, 7, 67, 38), "unit_medium_tank", ("unit_medium_armor_icon_AT_small", "unit_medium_armor_icon_art_small", "unit_medium_armor_icon_AA_small")),
                                                ("heavy", "Siegebreaker", (4, 7, 69, 38), (4, 7, 69, 38), "unit_heavy_armor", ("unit_heavy_armor_icon_AT_small", "unit_heavy_armor_icon_art_small", "unit_heavy_armor_icon_AA_small"))):
    _small = (5, 1, 24, 11) if _size == "light" else (1, 1, 29, 11)
    _name = _size.title()
    add(TANKS, _size + "_armor", _label, _size + "_tank", (_old + "_icon", f"onmap_{_old}_icon", f"unit_{_size}_armor_icon_small"), _box, _small)
    add(TANKS, _size + "_tank_destroyer_brigade", _name + " Tank Destroyer", _size + "_td", (_old + "_at_icon", None, _text[0]), _wide)
    add(TANKS, _size + "_sp_artillery_brigade", _name + " SP Artillery", _size + "_spg", (_old + "_artillery_icon", None, _text[1]), _wide)
    add(TANKS, _size + "_sp_anti_air_brigade", _name + " SP Anti-Air", _size + "_aa", (_old + "_antiair_icon", None, _text[2]), _wide)
    add(TANKS, _size + "_tank_destroyer_support", _name + " Tank Destroyer Support", _size + "_td", (f"support_unit_{_size}_tank_destroyer_icon", None, f"support_unit_{_size}_tank_destroyer_icon_small"), (15, 12, 69, 38), (8, 0, 29, 12), plus=True)
    add(TANKS, _size + "_sp_anti_air_support", _name + " SP Anti-Air Support", _size + "_aa", (f"support_unit_{_size}_spaa_icon", None, f"support_unit_{_size}_spaa_icon_small"), (15, 8, 69, 38), (8, 0, 29, 12), plus=True)
    add(TANKS, _size + "_flame_tank", _name + " Thermobaric Vehicle", _size + "_thermobaric", (f"unit_{_size}_flamethrower_tank_icon", f"onmap_unit_{_size}_flamethrower_tank_icon", f"unit_{_size}_flame_tank_icon_small"), (29, 13, 69, 36), (9, 1, 30, 12), plus=True, tool="flame")
# The game's text icons of these miss the second bar of medium tanks.
for _name, _symbol in (("tank_destroyer_brigade", dict(v=True, dot=True)), ("sp_artillery_brigade", dict(dot=True)), ("sp_anti_air_brigade", dict(triangle=True)),
                       ("tank_destroyer_support", dict(v=True, dot=True, plus=(8, 17))), ("sp_anti_air_support", dict(triangle=True, plus=(8, 5)))):
    UNITS["medium_" + _name]["text_symbol"] = dict(_symbol, oval="mid", bars="medium")
SHORT = (9, 1, 29, 12)
# The truck's weight is at its back, so it stands right of the middle. Trucks and carriers end on the armored car's row.
add(VEHICLES, "motorized", "Motorized Infantry", "motorized", ("unit_motorized_icon", "onmap_unit_motorized_icon", "unit_motorized_icon_small"), (16, 11, 63, 38), (4, 1, 26, 12))
add(VEHICLES, "light_motorized", "Light Motorized (only centred)", "motorized", ("unit_light_motorized_icon", "onmap_unit_light_motorized_icon", None), None, None, keep=True)
add(VEHICLES, "mechanized", "Mechanized Infantry", "mechanized", ("unit_mechanized_icon", "onmap_unit_mechanized_icon", "unit_mechanized_icon_small"), (13, 11, 60, 38), (4, 1, 26, 12))
add(VEHICLES, "amphibious_mechanized", "Amtrac Battalion", "amphibious_mechanized", ("unit_amphibious_mechanized_icon", "onmap_unit_amphibious_mechanized_icon", "unit_amphibious_mechanized_icon_small"), (10, 7, 63, 38), (3, 1, 27, 12))
add(VEHICLES, "armored_car", "Armored Car", "armored_car", ("unit_armored_car_icon", "onmap_unit_armored_car_icon", "unit_armored_car_icon_small"), (15, 10, 58, 36), (4, 0, 26, 12))
add(VEHICLES, "land_cruiser", "Land Cruiser", "landcruiser", ("unit_land_cruiser_icon", "onmap_unit_land_cruiser_icon", "land_cruiser_icon_small"), (4, 7, 69, 38), (2, 0, 28, 12))
add(VEHICLES, "armored_car_recon", "Light Armored Recon", "armored_car", ("support_unit_armored_car_recon_icon", None, "support_light_armored_recon"), (15, 10, 58, 36), (8, 1, 24, 12), plus=True, centre=True, tool="binoculars")
add(VEHICLES, "light_tank_recon", "Armored Recon", "light_tank", ("support_unit_armored_recon_icon", None, "support_armored_recon"), (14, 13, 56, 38), (7, 1, 25, 12), plus=True, tool="binoculars")
add(VEHICLES, "airborne_light_armor", "Airborne Light Armor", "light_tank", ("support_unit_airborne_armored_recon_icon", None, "unit_airborne_light_armor_icon_small"), (14, 13, 56, 38), (7, 1, 25, 12), plus=True, tool="parachute")
add(VEHICLES, "super_heavy_artillery", "Heavy EM Howitzer", "em_howitzer", ("unit_super_heavy_artillery_icon", "onmap_unit_super_heavy_artillery_icon", "super_heavy_artillery_icon_small"), (5, 7, 69, 38), (8, 0, 29, 12), plus=True)
add(VEHICLES, "self_propelled_super_heavy_artillery", "Mobile EM Siege Artillery", "em_spg", ("unit_self_propelled_super_heavy_artillery_icon", "onmap_unit_self_propelled_super_heavy_artillery_icon", "self_propelled_super_heavy_artillery_icon_small"), (5, 7, 69, 38), (8, 0, 29, 12), plus=True)
add(VEHICLES, "mot_recon", "Motorized Recon", "motorized", ("support_unit_motorized_recon_icon", None, "support_motorized_recon"), (16, 11, 63, 38), (7, 4, 25, 12), plus=True, centre=True, tool="binoculars")
for _name, _label, _tool in (("armored_engineer", "Remote Breaching Systems", "shovel"), ("armored_maintenance", "Remote Recovery Systems", "wrench"), ("armored_signal", "Remote Signal Systems", "radio"), ("assault_engineer", "Remote Assault Engineers", "bomb")):
    add(VEHICLES, _name, _label, "medium_tank", (f"unit_{_name}_icon", f"onmap_unit_{_name}_icon", f"{_name}_icon_small"), (24, 13, 69, 36), SHORT, plus=True, tool=_tool, gear=True)
for _name, _label, _map, _tool in (("helicopter_brigade", "Helicopter Brigade", "onmap_helicopter_brigade_icon", None), ("helicopter_recon", "Helicopter Recon", "onmap_unit_helicopter_recon_icon", "low_binoculars"),
                                   ("helicopter_transport", "Helicopter Transport", "onmap_unit_helicopter_transport_icon", "crates"), ("helicopter_field_hospital", "Helicopter Field Hospital", "onmap_unit_helicopter_field_hospital_icon", "tent")):
    add(VEHICLES, _name, _label, "chinook", (f"unit_{_name}_icon", _map, f"{_name}_icon_small"), (17, 9, 69, 34), (4, 0, 30, 11), plus=True, centre=False, **({"tool": _tool} if _tool else {}))
for _name in ("anti_tank", "anti_air", "artillery"):  # The motorized weapon is on the same spot too, at both sizes.
    UNITS["mot_" + _name].update(large=UNITS[_name]["large"], small=UNITS[_name]["small"], centre=True)
for _name in ("anti_tank", "anti_air", "artillery"):  # On the same spot as the brigade.
    UNITS[_name + "_support"]["large"] = UNITS[_name]["large"]
# Amphibious tanks: each tank on its usual spot, afloat, with a snorkel and bow vane. The symbols are the game's own.
for _size, _label, _deck, _rise, _box in (("light", "Amphibious IFV", 238, 205, (14, 7, 59, 38)), ("medium", "Amphibious MBT", 296, 160, (6, 7, 67, 38)),
                                          ("heavy", "Amphibious Siegebreaker", 336, 160, (4, 7, 69, 38))):
    _left, _right, _low = HULL
    _top, _file = _deck - _rise, f"{_size}_amphibious_tank_icon"
    SHAPES[_size + "_amphibious"] = dict(SHAPES[_size + "_tank"], waves=_low - 62, wheels=False, polygons=[
        [(_left + 22, _deck + 40), (_left + 22, _top), (_left + 62, _top), (_left + 62, _deck + 40)],
        [(_left + 4, _top - 8), (_left + 80, _top - 8), (_left + 80, _top + 34), (_left + 4, _top + 34)],
        [(_right - 30, _deck + 130), (_right + 62, _deck + 8), (_right + 92, _deck + 30), (_right + 10, _deck + 160)]])
    add(TANKS, f"amphibious_{_size}_armor", _label, _size + "_amphibious", ("unit_" + _file, "onmap_unit_" + _file, f"unit_{_file}_small"), _box, (1, 1, 29, 11))
FOLDERS = (LARGE, SMALL, TEXT)
# Pictures in the division icon selector. Saves and starting templates remember the number, so only ever add at the end. The game has
# 0 to 121. Support units that look like their battalion and
# the Meowrines, who share the power armor fist, are left out.
SELECTOR_START, SELECTOR_FILE = 122, "interface/LOK_division_template_icons.gfx"
SELECTOR = (
    "light_armor", "light_tank_destroyer_brigade", "light_sp_artillery_brigade", "light_sp_anti_air_brigade", "light_flame_tank",
    "medium_armor", "medium_tank_destroyer_brigade", "medium_sp_artillery_brigade", "medium_sp_anti_air_brigade", "medium_flame_tank",
    "heavy_armor", "heavy_tank_destroyer_brigade", "heavy_sp_artillery_brigade", "heavy_sp_anti_air_brigade", "heavy_flame_tank",
    "atomic_tank", "atomic_td", "atomic_spg", "atomic_aa", "atomic_mech", "light_mech", "medium_mech", "heavy_mech", "super_heavy_mech",
    "ultra_heavy_armor", "blimp", "anti_tank", "mot_anti_tank", "anti_air", "mot_anti_air", "artillery", "mot_artillery",
    "motorized_rocket", "power_infantry", "power_motorized", "firemasters", "thundermasters", "lightmaster_interceptors",
    "earthmaster_sappers", "watermaster_engineers", "healmasters_company", "electromaster_coordinators", "metalmaster_scrappers",
    "airmaster_recon", "motorized", "light_motorized", "mechanized", "amphibious_mechanized", "armored_car", "land_cruiser",
    "armored_car_recon", "light_tank_recon", "airborne_light_armor", "mot_recon", "armored_engineer", "armored_maintenance",
    "armored_signal", "assault_engineer", "helicopter_brigade", "helicopter_recon", "helicopter_transport", "helicopter_field_hospital",
    "super_heavy_artillery", "self_propelled_super_heavy_artillery", "amphibious_light_armor", "amphibious_medium_armor", "amphibious_heavy_armor",
)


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


def launcher():
    """The Hawk launcher from the side: the model is seen at an angle and its struts and fins only make a blob at this size."""
    page = Image.new("L", (1000, 640))
    draw = ImageDraw.Draw(page)
    c, s = math.cos(math.radians(-17)), math.sin(math.radians(-17))
    for x, y in ((455, 120), (545, 262)):
        body = ((-345, -30), (-365, -78), (-300, -78), (-200, -30), (190, -30), (365, 0), (190, 30), (-200, 30), (-300, 78), (-365, 78), (-345, 30))
        draw.polygon([(x + a * c - b * s, y + a * s + b * c) for a, b in body], fill=255)
    draw.polygon([(440, 460), (485, 270), (590, 240), (620, 460)], fill=255)
    draw.polygon([(270, 440), (790, 440), (790, 520), (270, 520)], fill=255)
    draw.line((290, 500, 215, 605), fill=255, width=36)
    draw.line((770, 500, 845, 605), fill=255, width=36)
    draw.ellipse((460, 455, 600, 605), fill=255)
    return page.crop(page.getbbox())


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
    if "drawn" in shape:
        page = launcher()
        return page, Image.new("F", page.size), Image.new("L", page.size)
    file = shape.get("render", V.CACHE / f"{shape.get('hull', 'atomic_tank_hull') if 'polygons' in shape else name}_grey_icon.png")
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
        if "model" in shape:  # The whole tank, laid over its hull. Its lower half gives the hull's ends.
            tank = np.asarray(Image.open(V.CACHE / f"{shape['model']}_grey_icon.png").convert("RGBA"))[..., 3] > 128
            tank = binary_opening(np.pad(tank, 9), iterations=4)
            tank = tank[np.ix_(np.flatnonzero(tank.any(1)), np.flatnonzero(tank.any(0)))]
            ends = np.flatnonzero(tank[int(tank.shape[0] * .54):].any(0))
            scale = (HULL[1] - HULL[0]) / (ends[-1] - ends[0] + 1)
            tank = Image.fromarray((tank * 255).astype(np.uint8)).resize((round(tank.shape[1] * scale), round(tank.shape[0] * scale)))
            if trim := TRIM.get(shape["model"]):  # Taken out in front of the hull, which keeps the muzzle.
                pixels, front = np.asarray(tank), round(ends[-1] * scale) + 25
                tank = Image.fromarray(np.hstack([pixels[:, :front], pixels[:, front + trim:]]))
            tank = tank.crop((0, 0, tank.width, tank.height - round(hull.height * .8)))  # The hull itself stays the shared one.
            page.paste(255, (MARGIN + HULL[0] - round(ends[0] * scale), MARGIN + HULL[2] - round(hull.height * .8) - tank.height), tank)
        for polygon in shape["polygons"]:
            draw.polygon([(x + MARGIN, y + MARGIN) for x, y in polygon], fill=255)
        for x, y, x2, y2, width in shape["guns"]:
            draw.line((x + MARGIN, y + MARGIN, x2 + MARGIN, y2 + MARGIN), fill=255, width=round(width))
    else:
        # Aerials and other hairs only blur the outline at this size.
        k = shape.get("thin", 6)
        # Icon only: shorten takes out the columns from x to x2 and moves the right part down by y to meet the left, right to left.
        # discs are larger wheels as x, y and radius, in the render before that.
        for x, y, r in shape.get("discs", ()):
            ImageDraw.Draw(alpha).ellipse((x - r, y - r, x + r, y + r), fill=255)
        for x, x2, down in shape.get("shorten", ()):
            pixels = np.asarray(alpha)
            alpha = Image.fromarray(np.pad(np.hstack([pixels[:, :x], np.roll(pixels, down, 0)[:, x2:]]), ((0, 0), (0, x2 - x))))
        solid = binary_closing(binary_opening(np.pad(np.asarray(alpha) > 128, MARGIN), iterations=k), iterations=k)
        page.paste(Image.fromarray((solid * 255).astype(np.uint8)))
        if "detail" in shape:
            tone = np.pad(np.asarray(render.convert("L"), float), MARGIN)
            weight = gaussian_filter(solid.astype(float), 60)
            around = gaussian_filter(tone * solid, 60) / np.maximum(weight, 1e-3)
            light = np.clip((tone - around) / 35, -1, 1) * solid * shape["detail"]
    gaps = []
    if shape.get("wheels", name.startswith("atomic")):
        first, last, count, width, top = shape["wheels"] if isinstance(shape.get("wheels"), tuple) else WHEELS
        pitch = (last - first) / (count - 1)
        gaps = [(first + (i + .5) * pitch - width / 2, top, first + (i + .5) * pitch + width / 2, HULL[2] + 5) for i in range(count - 1)]
    for box in gaps + shape.get("cuts", []):
        draw.rectangle([v + MARGIN for v in box], fill=0)
    if level := shape.get("waves"):  # Afloat: the hull ends at a wavy waterline with one wave under it.
        x = np.arange(HULL[0] - 50, HULL[1] + 75) + MARGIN
        y = level + MARGIN + 20 * np.cos(x / 200 * 2 * np.pi)
        draw.polygon([(x[0], page.height), *zip(x, y), (x[-1], page.height)], fill=0)
        draw.line(list(zip(x, y + 48)), fill=255, width=40)
    sign = Image.new("L", page.size)
    if "emblem" in shape:
        x, y, r = shape["emblem"]
        trefoil(ImageDraw.Draw(sign), x + MARGIN, y + MARGIN, r)
    box = page.getbbox()
    if family(name):
        box = tuple(v + MARGIN for v in FAMILY)
    return page.crop(box), Image.fromarray(light.astype(np.float32)).crop(box), sign.crop(box)


def vehicle(name, size, box, ramp, centre=False, place_at=None, shift=(0, 0)):
    """The silhouette painted like the game's: lit from the top left, dark underneath, in a black halo."""
    mask, light, emblem = silhouette(name)
    scale = place_at[0] if place_at else min((box[2] - box[0]) / mask.width, (box[3] - box[1]) / mask.height)
    if smooth := SHAPES[name].get("smooth"):
        reach = smooth * (.45 if size[0] < 40 else 1) / scale
        pad = math.ceil(reach * 3)
        solid = np.pad(np.asarray(mask) > 128, pad)
        solid = distance_transform_edt(distance_transform_edt(~solid) <= reach) > reach
        solid = binary_fill_holes(solid) if SHAPES[name].get("filled") else solid
        solid = gaussian_filter(solid.astype(float), reach * .5)[pad:-pad, pad:-pad] > .42
        mask = Image.fromarray((solid * 255).astype(np.uint8))
    if bold := SHAPES[name].get("bold"):
        near = distance_transform_edt(np.asarray(mask) < 128) <= bold / scale
        mask = Image.fromarray((near * 255).astype(np.uint8))
    h, w = round(mask.height * scale), round(mask.width * scale)
    x, y = (box[0] + box[2] - w) // 2, (box[1] + box[3] - h + 1) // 2 if centre else box[3] - h
    if place_at:
        x, y = round(place_at[1] - (HULL[0] - FAMILY[0]) * scale), round(place_at[2] - (HULL[2] - FAMILY[1]) * scale)
    x, y = x + shift[0], y + shift[1]

    def place(picture, peak):
        page = np.zeros((size[1] + 82, size[0] + 82))  # One spare pixel all round for the edges, and room for the empty part of a family.
        page[y + 41:y + 41 + h, x + 41:x + 41 + w] = np.asarray(picture.resize((w, h), Image.BOX), float) / peak
        return page[40:-40, 40:-40]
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
    w = w * .85 if place_at else w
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
    elif name == "bomb":  # A round charge with a burning fuse.
        disc(-.15, .3, .75)
        shape((.12, -.52), (.42, -.75), (.72, -.4), (.42, -.12))
        draw.line(at((.5, -.5), (.72, -.85), (1, -.85)), fill=255, width=line)
        disc(1.05, -.85, .2)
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


def tool_picture(name, small, grey):
    if name == "bomb":
        size = (30, 12) if small else (76, 42)
        return vehicle("bomb", size, (22, 5, 30, 12) if small else (55, 24, 69, 38), GREY if grey else GREEN), (0, 0)
    file, box, scale, place, *turn = TOOLS[name]
    pixels = np.asarray(game(LARGE + file + ".dds")).copy()
    pixels[pixels[..., 2] > pixels[..., 1].astype(int) + 15] = 0  # The blue plus.
    picture = Image.fromarray(pixels).crop(box)
    if grey:
        picture = Image.merge("RGBA", [picture.convert("L").point(lambda v: min(255, int(v * 1.35)))] * 3 + [picture.getchannel("A")])
    if turn:
        picture = picture.rotate(turn[0], Image.BICUBIC, expand=True)
        picture = picture.crop(picture.getbbox())
    scale *= .42 if small else 1
    picture = picture.resize((round(picture.width * scale), round(picture.height * scale)), Image.BOX)
    return picture, (round(place[0] * 30 / 76), min(12 - picture.height + 1, round(place[1] * 12 / 42))) if small else place


def kept_symbol(files, i):
    """The symbol a unit already has. Text icons get the map icon's, since the game's hold a white vehicle, an engineer's fork or miss a bar."""
    size = 30 if i else 76
    k = 1 if i and files[1] else i
    old = load(FOLDERS[k] + files[k] + ".dds")
    half = old.crop((size, 0, 2 * size, old.height))
    plate = Image.new("RGBA", (size, 12 if i else 42))
    plate.paste(half, (0, (plate.height - half.height) // 2))
    return plate


def fitted(image):
    """A finished large picture, made smaller if it is too tall for the division list."""
    rows = np.nonzero(np.asarray(image)[..., 3].max(1) >= 235)[0]
    high = rows[-1] - rows[0] + 1
    if high <= LIST[3] - LIST[1]:
        return image
    k = (ROWS[0] + 1) / high
    return image.convert("RGBa").resize((round(image.width * k), round(image.height * k)), Image.LANCZOS).convert("RGBA")


def compose(name, i, file, size, box, ramp, spot, shift=(0, 0), bare=False):
    """The vehicle with its lorry, tool and gear, moved by shift."""
    spec = UNITS[name]

    def moved(image, place=(0, 0)):
        page = Image.new("RGBA", (size[0] + 80, size[1] + 80))
        page.paste(image, (max(place[0], 0) + 40 + shift[0], max(place[1], 0) + 40 + shift[1]))
        return page.crop((40, 40, 40 + size[0], 40 + size[1]))
    if spec.get("keep"):
        old = load(file).crop((0, 0, *size))
        return moved(old if i else fitted(old))
    picture = vehicle(spec.get("small_shape" if i else "shape", spec.get("shape", name)), size, box, ramp, centre=spec.get("centre", "truck" not in spec and "tool" not in spec), place_at=spot, shift=shift)
    if "truck" in spec and not bare:
        picture.alpha_composite(vehicle("motorized", size, spec["truck"][i > 0], ramp))
    if "tool" in spec and not bare:
        picture.alpha_composite(moved(*tool_picture(spec["tool"], i > 0, i == 1)))
    if "gear" in spec:  # The Metalmasters' gear marks remote systems.
        picture.alpha_composite(vehicle("metalmaster_scrappers", size, ((53, 7, 66, 19), (22, 0, 28, 6))[i > 0], ramp, shift=shift))
    return picture


def picture(name, i, ramp=None):
    """The picture without plus and symbol for the large (0), map (1) or text (2) icon."""
    spec = UNITS[name]
    shape, size, ramp = spec.get("shape", name), (30, 12) if i else (76, 42), ramp or (GREY if i == 1 else GREEN)
    file = FOLDERS[i] + (spec["files"][i] or "") + ".dds"
    box, kin, gear, plus = spec.get("small" if i else "large"), family(shape), "gear" in spec, spec.get("plus")
    if box and not i:
        box = (max(box[0], SAFE[0]), max(box[1], SAFE[1]), min(box[2], SAFE[2]), min(box[3], SAFE[3]))
    if box and not gear and not (i and "small_shape" in spec):
        rows = LOW.get(shape, ROWS[1]) if i else ROWS[0]
        box = (*box[:3], min(box[3], box[1] + rows))
    spot = (REMOTE if gear and not i else PLACES[kin][2 if i and plus else min(i, 1)]) if kin else None
    made = compose(name, i, file, size, box, ramp, spot)
    # Tanks stand on their family's spot, except on the map. Helicopters and remote systems leave room for their tools.
    if i != 1 and (kin or gear or spec.get("centre") is False):
        return made
    # Lorries and tools don't count, which keeps variants on their base's spot.
    y, x = np.nonzero(np.asarray(compose(name, i, file, size, box, ramp, spot, bare=not gear))[..., 3] >= (200 if i else 235))
    middle = MIDDLE[i > 0]
    shift = [math.floor(m - (v.min() + v.max() + 1) / 2 + .5) for m, v in zip(middle, (x, y))]
    if i == 2 and plus:
        shift[0] = 0
    return compose(name, i, file, size, box, ramp, spot, shift) if any(shift) else made


def icons(name):
    """The large, map and text pictures by file, None where the game shows another picture."""
    spec = UNITS[name]
    out = []
    for i, (folder, file) in enumerate(zip(FOLDERS, spec["files"])):
        if not file:
            out.append(None)
            continue
        size, image = ((30, 12) if i else (76, 42)), picture(name, i)
        if spec.get("plus") and i != 1:  # The game's own blue plus of support companies.
            old = np.asarray(game(LARGE + "support_unit_modern_spaa_icon.dds" if i == 0 else TEXT + "support_unit_modern_spaa_icon_small.dds")).astype(int)[:, :size[0]]
            blue = (old[..., 2] > old[..., 1] + 25) & (old[..., 3] > 60)
            pixels = np.asarray(image).copy()
            if not i:  # Into the corner, clear of the vehicle.
                y, x = np.nonzero(blue)
                move = (6 - y.min(), 3 - x.min())
                old, blue = np.roll(old, move, (0, 1)), np.roll(blue, move, (0, 1))
            pixels[blue] = old[blue]
            image = Image.fromarray(pixels)
        page = Image.new("RGBA", (size[0] * 2, size[1]))
        page.paste(image, (0, 0))
        parts = spec["symbol"] or (spec.get("text_symbol") if i == 2 else None)
        page.paste(symbol(parts, i > 0) if parts else kept_symbol(spec["files"], i), (size[0], 0))
        out.append((folder + file + ".dds", page))
    if name == "amphibious_medium_armor":
        # The game marks medium amphibious tanks with one thin bar. Ours carry two, like every medium tank of the mod.
        for k, (_, page) in enumerate(out):
            light, medium, wave = (np.asarray(icons(n)[k][1]) for n in ("light_armor", "medium_armor", "amphibious_light_armor"))
            half, pixels = page.width // 2, np.asarray(page).copy()
            pixels[:, half:] = np.where((light != medium).any(2, keepdims=True), medium, wave)[:, half:]
            page.paste(Image.fromarray(pixels))
    return out


def selector():
    """Single pictures for the division icon selector by file, and the sprites that offer them. The game lists every GFX_div_templ_<number>."""
    out, lines = [], []
    for number, name in enumerate(SELECTOR, SELECTOR_START):
        for i, size in enumerate(("large", "small")):
            file = f"gfx/interface/counters/division_templates_{size}/lok_template_{name}.dds"
            image = picture(name, i)
            if not i:  # Chosen icons are shown in the division list too, so tools have to fit as well.
                image = fitted(image)
                y, x = np.nonzero(np.asarray(image)[..., 3] >= 235)
                page = Image.new("RGBA", (76, 42))
                page.paste(image, tuple(math.floor(m - (v.min() + v.max() + 1) / 2 + .5) for m, v in zip(MIDDLE[0], (x, y))))
                image = page
            out.append((file, image))
            lines.append(f'\tspriteType = {{ name = "GFX_div_templ_{number}_{size}"\ttextureFile = "{file}" }}')
    text = "# Written by agent_tools/division_icons.py --install. Unit icons that players can choose for a division template.\nspriteTypes = {\n" + "\n".join(lines) + "\n}\n"
    return out, text


def install_selector():
    pictures, text = selector()
    for file, image in pictures:
        (V.ROOT / file).parent.mkdir(parents=True, exist_ok=True)
        image.save(V.ROOT / file)
    (V.ROOT / SELECTOR_FILE).write_bytes(text.replace("\n", "\r\n").encode())
    print("Wrote", SELECTOR_FILE, "and", len(pictures), "pictures")


def main():
    if "--install-selector" in sys.argv:
        return install_selector()
    chosen = [name for name in sys.argv[1:] if name in UNITS]
    made = {name: icons(name) for name in chosen or UNITS}
    if "--install" in sys.argv:
        for file, image in (entry for files in made.values() for entry in files if entry):
            if (V.ROOT / file).exists() and load(file).size == image.size and load(file).tobytes() == image.tobytes():
                continue
            image.save(V.ROOT / file)
            print("Wrote", file)
        if not chosen:
            install_selector()
        return
    if chosen:
        return sheet(made, "proposal_division_icons_chosen.png")
    sheet({n: made[n] for n in TANKS}, "proposal_tank_icons.png")
    sheet({n: made[n] for n in VEHICLES}, "proposal_vehicle_icons.png")
    sheet({n: f for n, f in made.items() if n not in (*KEPT, *TANKS, *VEHICLES)}, "proposal_division_icons.png")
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
        for left, top, k in ((10, 22, 3), (475, 60, 1)):  # The technology tree's box.
            draw.rectangle([(left + x if n % 2 == 0 else top + y) + v * k for n, v in enumerate(FRAME)], fill=(20, 23, 20), outline=(120, 112, 105))
            show(files[0][1], x + left, y + top, k)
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
