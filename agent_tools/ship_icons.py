"""Icons for every ship designer component, drawn like the tank ones of component_icons.py.

    python agent_tools/ship_icons.py [NAME ...] [--install]    PNGs and review sheets in agent_tools/output/ship_icons

--install writes one texture per component, its sprite, and the component's gfx line. The base game shares icons
between components, so ours have names of their own instead of replacing its files.

The shapes are our own or come from the credited models of icon_models.py. The gold numerals, the atom and the dual-purpose sign come from the icon in use, so sizes stay the same.
Axes: x sideways, y up, z towards the muzzle or bow.
"""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import re
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_dilation

import component_icons as C
from component_icons import FRONT, M, P, RIGHT, SIDE, aimed, bolts, chaingun, cyl, director, dish, gun, missile, panel, pedestal, pod, rack, screen, sight, slab, turned, vee
from blueprint_lines import box, dome, moved, tube
from icon_models import pieces, raised, solid

OUTPUT = P.ROOT / "agent_tools/output/ship_icons"
SOURCE = P.ROOT / "common/units/equipment/modules/00_ship_modules.txt"
ICONS = {}
FOLDER = "gfx/interface/equipmentdesigner/naval/modules/icons"
SPRITES = P.ROOT / "interface/LOK_ui_naval_designer.gfx"
# The icon each component had before ours. Its numeral and signs are copied into the new one.
BEFORE = {name: f"{FOLDER}/{file}.dds" for file, names in {
    "light_battery_icn_1": "ship_light_battery_1",
    "light_battery_icn_2": "ship_light_battery_2",
    "light_battery_icn_3": "ship_light_battery_3",
    "light_battery_icn_4": "ship_light_battery_4",
    "dp_light_battery_icn_1": "dp_light_battery_1",
    "dp_light_battery_icn_2": "dp_light_battery_2",
    "dp_light_battery_icn_3": "dp_light_battery_3",
    "dp_light_battery_icn_4": "dp_light_battery_4",
    "heavy_battery_icn_1": "ship_heavy_battery_1",
    "heavy_battery_icn_2": "ship_heavy_battery_2",
    "heavy_battery_icn_3": "ship_heavy_battery_3",
    "heavy_battery_icn_4": "ship_heavy_battery_4",
    "heavy_battery_icn_5": "ship_super_heavy_battery_1",
    "medium_battery_icn_1": "ship_medium_battery_1",
    "medium_battery_icn_2": "ship_medium_battery_2",
    "medium_battery_icn_3": "ship_medium_battery_3",
    "medium_battery_icn_4": "ship_medium_battery_4",
    "medium_light_battery_icn_1": "ship_light_medium_battery_1",
    "medium_light_battery_icn_2": "ship_light_medium_battery_2",
    "medium_light_battery_icn_3": "ship_light_medium_battery_3",
    "medium_light_battery_icn_4": "ship_light_medium_battery_4",
    "dp_medium_light_battery_icn": "dp_ship_medium_1",
    "secondary_battery_icn_1": "ship_secondaries_1",
    "secondary_battery_icn_2": "ship_secondaries_2",
    "dp_secondary_battery_icn_1": "dp_ship_secondaries_1",
    "dp_secondary_battery_icn_2": "dp_ship_secondaries_2",
    "dp_secondary_battery_icn_3": "dp_ship_secondaries_3",
    "dp_secondary_battery_icn_4": "dp_ship_secondaries_4",
    "anti_air_icn_1": "ship_anti_air_1",
    "anti_air_icn_2": "ship_anti_air_2",
    "anti_air_icn_3": "ship_anti_air_3",
    "anti_air_icn_4": "ship_anti_air_4",
    "fire_control_system_icn": "ship_fire_control_system_0",
    "fire_control_system_icn_1": "ship_fire_control_system_1",
    "fire_control_system_icn_2": "ship_fire_control_system_2",
    "fire_control_system_icn_3": "ship_fire_control_system_3",
    "radar_icn_1": "ship_radar_1",
    "radar_icn_2": "ship_radar_2",
    "radar_icn_3": "ship_radar_3",
    "radar_icn_4": "ship_radar_4",
    "engine_icn_1": "light_ship_engine_1 sub_ship_engine_1 cruiser_ship_engine_1 heavy_ship_engine_1 carrier_ship_engine_1",
    "engine_icn_2": "light_ship_engine_2 sub_ship_engine_2 cruiser_ship_engine_2 heavy_ship_engine_2 carrier_ship_engine_2",
    "engine_icn_3": "light_ship_engine_3 sub_ship_engine_3 cruiser_ship_engine_3 heavy_ship_engine_3 carrier_ship_engine_3",
    "engine_icn_4": "light_ship_engine_4 sub_ship_engine_4 cruiser_ship_engine_4 heavy_ship_engine_4 carrier_ship_engine_4",
    "ship_torpedo_launcher_icn_1": "ship_torpedo_1",
    "ship_torpedo_launcher_icn_2": "ship_torpedo_2",
    "ship_torpedo_launcher_icn_3": "ship_torpedo_3",
    "ship_torpedo_launcher_icn_4": "ship_torpedo_4",
    "sub_torpedo_launcher_icn_1": "ship_torpedo_sub_1",
    "sub_torpedo_launcher_icn_2": "ship_torpedo_sub_2",
    "sub_torpedo_launcher_icn_3": "ship_torpedo_sub_3",
    "sub_torpedo_launcher_icn_4": "ship_torpedo_sub_4",
    "minelaying_rails_icn": "ship_mine_layer_1",
    "minelaying_tubes_icn": "ship_mine_layer_sub",
    "minesweeping_gear_icn": "ship_mine_sweeper_1",
    "depth_charge_icn_1": "ship_depth_charge_1",
    "depth_charge_icn_2": "ship_depth_charge_2",
    "depth_charge_icn_3": "ship_depth_charge_3",
    "depth_charge_icn_4": "ship_depth_charge_4",
    "submarine_snorkel_icn_1": "ship_sub_snorkel_1",
    "submarine_snorkel_icn_2": "ship_sub_snorkel_2",
    "airplane_launcher_icn_1": "ship_airplane_launcher_1",
    "airplane_launcher_icn_2": "ship_airplane_launcher_2",
    "deck_space_icn": "ship_deck_space",
    "fuel_tank_icn": "ship_extra_fuel_tank",
    "sonar_icn_1": "ship_sonar_1",
    "sonar_icn_2": "ship_sonar_2",
    "armor_thick_icn_1": "ship_armor_bb_1",
    "armor_icn_1": "lok_light_plating_1",
    "armor_thick_icn_2": "ship_armor_bb_2",
    "armor_icn_2": "lok_light_plating_2",
    "armor_thick_icn_3": "ship_armor_bb_3 ship_armor_shbb",
    "armor_icn_3": "lok_light_plating_3",
    "armor_thin_icn_1": "ship_armor_cruiser_1",
    "armor_thin_icn_2": "ship_armor_cruiser_2",
    "armor_thin_icn_3": "ship_armor_cruiser_3",
    "armor_thin_icn_4": "ship_armor_cruiser_4",
    "armor_thin_icn": "ship_armor_carrier_deck",
    "sub_nuclear_engine": "lok_cruiser_core_1 lok_cruiser_core_2 lok_heavy_core_1 lok_heavy_core_2 lok_titan_core_1 lok_titan_core_2",
}.items() for name in names.split()}


def own(name):
    return name if name.startswith("lok_") else f"lok_{name}"


def put(name, function, view=RIGHT):
    ICONS[name] = (function, view)


def join(*shapes):
    flat = []
    for s in shapes:
        flat += ([join(*s)] if s else []) if isinstance(s, list) else [s]
    return np.concatenate(flat)


# --- Shapes ---------------------------------------------------------------------------------------------------
def house(w, h, l, slope=.5, ring=True):
    """A gunhouse: half width, height, half length. A large slope gives the faceted look of a stealth mount."""
    rows = [[(-w * a, y, -l * b), (w * a, y, -l * b), (w * a, y, l * c), (-w * a, y, l * c)] for y, a, b, c in ((0, 1, 1, 1), (h * .3, 1.06, 1.04, 1.08), (h, 1 - slope * .55, .9 - slope * .2, 1 - slope))]
    return join(P.B.grid(rows + [[(0, h, 0)] * 4], close_v=True), [cyl((0, -.15, 0), w * .95, .35, "y")] if ring else [])


def rails(length, k=1.):
    """A railgun barrel: two rails held by ribs."""
    parts = [box((0, s * .24, length / 2), (.42, .2, length)) for s in (-1, 1)] + [box((0, 0, -.2), (.95, .95, 1))]
    parts += [box((s * .27, 0, z), (.12, .9, .2)) for s in (-1, 1) for z in np.arange(.55, length, .62)] + [box((0, s * .42, z), (.6, .12, .2)) for s in (-1, 1) for z in np.arange(.55, length, .62)]
    return join(parts) * k


def railguns(count=1, wide=1., up=0, k=1.):
    """The railgun turret with one or more barrels."""
    body, gun_ = pieces("railgun_turret", ["Barrel_"])
    spread = {1: (0,), 2: (-.42, .42)}[count]
    gun_ = raised(gun_, up, (.5, -.1))
    return join(body * [wide, 1, 1], [gun_ + [x, .12 if up else 0, 0] for x in spread]) * k


def heavy_railguns(offsets, k=1.3):
    """Railgun barrels on a battleship turret."""
    body = solid("heavy_turret", ["Guns"])
    one = pieces("railgun_turret", ["Barrel_"])[1]
    one = (one - [0, .5, one[..., 2].min()]) * k
    return join(body, [one + [x, .68, .45] for x in offsets])


def siege():
    body = solid("quad_turret", ["barbette", "gun", "canvas", "port"])
    one = pieces("railgun_turret", ["Barrel_"])[1]
    one = (one - [0, .5, one[..., 2].min()]) * 1.75
    return join(body * 1.35, cyl((0, -.15, 0), 1.35, .4, "y"), [one + [x, .4, .5] for x in (-.62, .62)])


def raised_gun(name, guns, up, pivot, drop=(), extra=()):
    body, weapon = pieces(name, guns, drop=drop)
    return join(body, raised(weapon, up, pivot), list(extra))


def on_ring(shape, r=1., h=.3):
    return join(shape, cyl((0, -h / 2, 0), r, h, "y"))


def open_cells():
    """The top of a launcher block with one hatch open."""
    tri = solid("vls_open")
    middle = tri[..., 1].mean(1)
    block = tri[(middle > 1.35) & (middle < 2.35)] - [0, 1.35, 0]
    return join(block, tri[middle >= 2.35] - [0, 1.75, 0])


def deck_cells(places, extra=()):
    """A deck launcher with missiles leaving some of its cells."""
    deck = solid("vls_deck")
    half = deck[deck[..., 2].mean(1) > 0] - [0, 0, 1]
    rise = [turned([(0, .17), (.6, .17), (1., .07), (1.08, 0)], "y", (x, .15, z)) for x, z in places]
    return join(half, box((0, -.2, 0), (1.55, .5, 2.05)), rise, list(extra))


def pair(shape, gap, back=0):
    return join(shape + [-gap, 0, 0], shape + [gap, 0, back])


def armed(body, weapons, y, z, degrees=8):
    return join(body, [aimed(w, degrees) + [x, y, z] for x, w in weapons])


def barrel(length, r, **more):
    return gun(length, r, breech=.4, recoil=0, **more)


def gatling(length=3., r=.24):
    return join([cyl((np.cos(a) * r, np.sin(a) * r, length / 2), r * .4, length, hollow=.6, sides=9) for a in np.arange(0, 6.2, 1.047)], [cyl((0, 0, z), r * 1.6, .16) for z in (length * .35, length * .9)], cyl((0, 0, -.2), r * 1.9, .9), box((0, 0, -1), (.9, .9, .9)))


def cells(cols, rows, open_cells, h=1.1):
    """A block of vertical launch cells; the open ones show a missile."""
    parts = [box((0, -h / 2, 0), (cols * 1.05 + .3, h, rows * 1.15 + .3))]
    for i in range(cols):
        for j in range(rows):
            x, z = (i - (cols - 1) / 2) * 1.05, (j - (rows - 1) / 2) * 1.15
            parts.append(box((x, .06, z), (.9, .14, 1)))
            if (i, j) in open_cells:
                parts += [turned([(0, .3), (.9, .26), (1.5, 0)], "y", (x, .1, z)), moved(box((0, .5, 0), (.88, 1, .1)), turn=(-12, 0, 0), to=(x, .15, z - .52))]
    return join(parts)


def propeller(r=1.2, blades=5, at=(0, 0, 0)):
    one = moved(slab([(-.12 * r, .15 * r), (.12 * r, .15 * r), (.38 * r, .7 * r), (.2 * r, r), (-.16 * r, .95 * r), (-.3 * r, .6 * r)], .07 * r, "z"), turn=(0, 32, 0))
    return join([moved(one, turn=(0, 0, a)) for a in np.arange(0, 359, 360 / blades)], turned([(-.3 * r, .2 * r), (.2 * r, .2 * r), (.5 * r, 0)])) + np.array(at, float)


def torpedo(length=4., r=.3):
    return join(turned([(0, r * .25), (length * .14, r), (length * .9, r), (length * .97, r * .7), (length, 0)], sides=18), propeller(r * 1.1, 4) + [0, 0, -.05], [moved(slab([(length * .05, 0), (length * .16, 0), (length * .05, r * 1.6)], .06), turn=(0, 0, a)) for a in (0, 90, 180, 270)])


def ball(at, r, n=12):
    a = np.linspace(-np.pi / 2, np.pi / 2, n)
    return turned(np.stack([np.sin(a) * r, np.cos(a) * r], -1), "y", at, 20)


def mine(at, r=.62):
    return (solid("sea_mine") - [0, 2, 0]) * r * .72 + np.array(at, float)


def motor(length=2.4, r=1.):
    return (solid("electric_motor") - [0, 1.7, 0]) * [r * .62, r * .62, length * .29]


def turbine(length=4.4, r=1.):
    q = length / 4.4
    return join(turned([(z * q, w * r) for z, w in ((-2.2, .7), (-2, 1), (-1.1, 1), (-.8, .7), (.4, .7), (.6, 1.05), (1.8, 1.1), (2.1, 1), (1.7, .88), (1.7, 0))]), [moved(box((0, .58 * r, 1.8 * q), (.08, .6 * r, .25)), turn=(0, 0, a)) for a in range(0, 360, 26)], turned([(1.6 * q, .3 * r), (2.2 * q, 0)]), box((0, r, -.2 * q), (.7, .45, 1.1)), box((0, -r * 1.05, 0), (r * 1.6, .2, length * .85)))


def pump_jet():
    return join(turned([(-1.1, 1.15), (-.9, 1.35), (.6, 1.25), (1.1, 1), (1.1, .85), (.4, 1.1), (-.9, 1.15), (-1.1, 1.15)]), [moved(box((0, .65, .35), (.1, 1, .5)), turn=(0, 28, a)) for a in range(0, 360, 36)], turned([(-2.2, .75), (-1, .55), (.4, .5), (1.3, 0)]))


def fuel_cell():
    plates = [box((0, 0, z), (2, 1.9, .16)) for z in np.arange(-1.3, 1.31, .29)]
    return join(plates, [box((0, 0, z), (2.3, 2.2, .22)) for z in (-1.55, 1.55)], [cyl((x, y, 0), .09, 3.5, sides=8) for x in (-1, 1) for y in (-.95, .95)], [cyl((1.75, y, 0), .42, 3, sides=18) for y in (-.5, .5)], tube([(1.75, .9, 1), (1.5, 1.4, 1), (.6, 1.35, 1), (.6, .9, 1)], .1, 8))


def batteries():
    return join([box((x, 0, z), (.8, 1, .62)) for x in (-.45, .45) for z in (-1.1, -.37, .37, 1.1)], [cyl((x, .6, z), .1, .25, "y", 8) for x in (-.45, .45) for z in (-1.1, -.37, .37, 1.1)])


def hybrid():
    return join(moved(vee(3), .95, to=(0, .05, -1.35)), motor(2., 1.) + [0, 0, 1.4])


def electric():
    return motor(3.4, 1.35)


def plant(kind, size):
    """An engine room. size: 1 light, 2 fleet, 3 heavy, 4 titan."""
    one = {"diesel": lambda: vee((3, 5, 5, 6)[size - 1]), "turbine": lambda: turbine((3.6, 5, 4.6, 5)[size - 1]), "hybrid": hybrid, "electric": electric}[kind]()
    wide = np.ptp(one[..., 0])
    if size == 1:
        return one
    if size == 2:
        z = one[..., 2].min()
        return join(one, box((0, 0, z - .5), (1.6, 1.7, .9)), cyl((0, -.1, z - 1.3), .3, .9)) if kind != "electric" else join(one, one * [.72, .72, .8] + [0, -.45, -3.4])
    gap = wide * .53
    parts = [one + [s * gap, 0, 0] for s in (-1, 1)]
    if size == 4:  # A third set behind and above on a common bed.
        parts += [one + [0, np.ptp(one[..., 1]) * .62, -np.ptp(one[..., 2]) * .3], box((0, one[..., 1].min() - .1, 0), (wide * 2.2, .25, np.ptp(one[..., 2]) * .95))]
    return join(parts)


def core(size, better):
    r, h = ((.95, 1.8), (1.05, 2.2), (1.2, 2.5))[size - 1]
    parts = [cyl((0, h / 2, 0), r, h, "y"), dome((0, h, 0), r, r * .65), turned([(h * .92, r), (h * .92, r * 1.2), (h * 1.03, r * 1.2), (h * 1.03, r)], "y"), box((0, -.12, 0), (r * 3 + size, .24, r * 2.6))]
    parts += [cyl((np.cos(a) * r * .45, h + r * .7, np.sin(a) * r * .45), .08, .8, "y", 8) for a in np.arange(0, 6.2, 1.26)]
    if better:
        t = np.linspace(0, 6 * np.pi, 60)
        parts.append(tube(np.stack([r * 1.17 * np.cos(t), .15 + t / t[-1] * h * .7, r * 1.17 * np.sin(t)], -1), .12, 6))
    for s in (-1, 1)[:size]:
        x = s * r * 1.95
        parts += [cyl((x, h * .42, 0), r * .5, h * .84, "y"), dome((x, h * .84, 0), r * .5, r * .35), tube([(s * r * .8, h * .6, .2), (x, h * .6, .2)], .18, 8)]
    if size == 3:
        parts += [cyl((s * r * .95, h * .3, r * 1.5), r * .36, h * .6, "y") for s in (-1, 1)] + [dome((s * r * .95, h * .6, r * 1.5), r * .36, r * .25) for s in (-1, 1)]
    return join(parts)


# --- Guns -----------------------------------------------------------------------------------------------------
def deck_gun(level, up=4):
    if level == 1:
        return raised_gun("deck_gun", ["Turret Gun", "Mod4 Gun"], up, (.75, .1))
    if level == 2:
        return raised_gun("hpj_26", ["Object_19", "Object_21"], up, (1.3, .3))
    if level == 3:
        return raised_gun("oto_76", ["Object_8", "Object_9", "Object_10", "Object_11"], up, (.75, .1))
    return railguns(up=up)


for i in range(1, 5):
    put(f"ship_light_battery_{i}", partial(deck_gun, i))
    put(f"dp_light_battery_{i}", partial(deck_gun, i, 32))


def big_gun(level):
    if level == 1:
        return solid("heavy_turret")
    if level == 5:
        return siege()
    return heavy_railguns({2: (0,), 3: (-.5, .5), 4: (-.72, 0, .72)}[level])


for i in range(1, 5):
    put(f"ship_heavy_battery_{i}", partial(big_gun, i), (-38, 34))
put("ship_super_heavy_battery_1", partial(big_gun, 5), (-38, 34))
put("ship_medium_battery_1", lambda: on_ring(solid("cruiser_turret", [2]), .62, .35), (-42, 24))
put("ship_medium_battery_2", open_cells, (-35, 30))
put("ship_medium_battery_3", lambda: deck_cells([(-.4, .75), (.4, .25), (-.4, -.75)]), (-40, 30))
put("ship_medium_battery_4", lambda: deck_cells([(-.4, .75), (.4, .25)], [dish((.1, .95, -.85), .6, (-35, 0, 0)), cyl((.1, .4, -.95), .12, .9, "y")]), (-40, 28))


def destroyer_gun(level, up=4):
    if level == 1:
        return raised_gun("ak_130", ["Dulo"], up, (.7, .2), drop=["ograda", "material"])
    if level == 2:
        body = solid("hpj_26", ["Object_19", "Object_21"])
        return join(body * [1.25, 1, 1], [aimed(chaingun(1.9, .08, 0, True), up) + [x, 1.35, .3] for x in (-.35, .35)])
    if level == 3:
        return raised_gun("oto_76", ["Object_8", "Object_9", "Object_10", "Object_11"], up, (.75, .1), extra=[dish((0, 1.75, -.45), .45, (-12, 0, 0)), box((0, 1.4, -.6), (.2, .5, .2))])
    return railguns(2, 1.2, up)


for i in range(1, 5):
    put(f"ship_light_medium_battery_{i}", partial(destroyer_gun, i), (-42, 28))
put("dp_ship_medium_1", partial(destroyer_gun, 4, 32))


def mount(weapons, up, extra=()):
    """An open mount on a pedestal."""
    return join(pedestal(1.1, .95), [box((s * .62, 1.35, -.1), (.16, 1, .8)) for s in (-1, 1)], [aimed(w, up) + [x, 1.55, 0] for x, w in weapons], list(extra))


def small_gun(level, up=10):
    shield = slab([(-1.3, -.7), (1.3, -.7), (1.05, .9), (-1.05, .9)], .12, "z") + [0, 1.6, .6]
    if level == 1:
        return mount([(0, gun(3.4, .17, breech=1., recoil=1))], up, [shield] if up < 20 else [shield, sight((-1.2, 1.2, -.3), .5)])
    if level == 2:
        return mount([(x, chaingun(3.1, .12, 0, True)) for x in (-.4, .4)], up, [box((1.05, 1.4, -.3), (.6, .8, 1))])
    if level == 3:
        return mount([(0, gun(3.2, .16, "slots", sleeve=True, breech=1.2))], up, [dish((-1.35, 1.9, .1), .7, (-12, 0, 0)), sight((1.15, 1.2, -.1), .7)])
    return mount([(0, rails(3.3, .85))], up, [box((s * 1., 1.3, -.4), (.5, .9, 1.1)) for s in (-1, 1)])


for i in (1, 2):
    put(f"ship_secondaries_{i}", partial(small_gun, i))
for i in range(1, 5):
    put(f"dp_ship_secondaries_{i}", partial(small_gun, i, 34))


def radome(at):
    return join(cyl((at[0], at[1], at[2]), .55, 1., "y"), dome((at[0], at[1] + .5, at[2]), .55, .55))


def base():
    return join(pedestal(.7, 1.15), box((0, .85, -.3), (2, .5, 1.5)), [box((s * .85, 1.5, -.4), (.25, 1.2, 1)) for s in (-1, 1)])


put("ship_anti_air_1", lambda: on_ring(solid("phalanx", ["Stand"]), .8), (-72, 10))
put("ship_anti_air_2", lambda: on_ring(solid("searam", ["Stand", "Plane"]), .8), (-60, 12))
put("ship_anti_air_3", lambda: solid("type_1130"))
put("ship_anti_air_4", partial(solid, "laser_turret"))

# --- Sensors --------------------------------------------------------------------------------------------------
put("ship_fire_control_system_0", partial(solid, "control_console"), FRONT)
put("ship_fire_control_system_1", lambda: join([screen((x, 1.6, .1 - abs(x) * -.15), 1.5, 1.3, (-8, -x * 14, 0)) for x in (-1.75, 0, 1.75)], [rack(2, 1.3, .42, 1.2) + [x, -.1, 0] for x in (-1.75, 0, 1.75)], tube([(-1.75, 2.4, 0), (-1.75, 2.8, 0), (1.75, 2.8, 0), (1.75, 2.4, 0)], .09, 7)), FRONT)
put("ship_fire_control_system_2", lambda: join(sight((0, 1.6, .2), 1.), pedestal(1.6, 1.), panel((-1.7, 1.5, .1), 1.4, 1.6, 4, (-10, 20, 0)), dish((1.6, 1.7, .2), .95, (-10, -15, 0)), box((0, 1., -.2), (3.2, .3, .4))), FRONT)
put("ship_fire_control_system_3", lambda: join(screen((0, 1.6, 0), 3.8, 2.4, (-8, 0, 0)), tube([(-1.5, .9, .25), (-.7, 1.75, .15), (.2, 2.1, .1), (1.2, 1.7, .15)], .09, 7), [turned([(-.08, .3), (-.08, .42), (.08, .42), (.08, .3)], at=(1.25, 1.65, .25))], bolts([(-1.5, .9, .3)], .18, .2, "z"), box((0, .1, .2), (2.2, .4, 1.2))), FRONT)


def search_radar():
    t = np.linspace(-1, 1, 11)
    rows = [np.stack([t * 2.2, np.full(11, y), .55 * t ** 2 - .15 * abs(y - 2.5)], -1) for y in (1.8, 2.5, 3.2)]
    return join([tube(r, .09, 6) for r in rows], [tube([rows[0][i], rows[1][i], rows[2][i]], .06, 6) for i in range(11)], cyl((0, 1.1, -.2), .22, 1.8, "y"), pedestal(.6, .9), tube([(0, 1.7, -.2), (0, 1.9, 1.4)], .08, 6), box((0, 2., 1.4), (.6, .3, .3)))


def mast(r, h, faces, top=.7):
    a = np.arange(8) * np.pi / 4 + np.pi / 8
    rows = [np.stack([np.cos(a) * r * k, np.full(8, y), np.sin(a) * r * k], -1) for y, k in ((0, 1), (h, top), (h, 0))]
    mid = r * (1 + top) / 2 * np.cos(np.pi / 8)
    lean = np.degrees(np.arctan2(r * (1 - top), h))
    return join(P.B.grid(rows, close_v=True), [moved(moved(panel((0, 0, 0), r * .62, h * .55, 4), turn=(-lean, 0, 0), to=(0, h * .52, mid)), turn=(0, t, 0)) for t in faces])


put("ship_radar_1", search_radar, FRONT)
put("ship_radar_2", lambda: join(panel((0, 2.6, .2), 2.6, 2.2, 6, (-12, 0, 0)), box((0, 2.5, -.3), (1.2, 1.6, .7)), pedestal(1.6, 1.)), FRONT)
put("ship_radar_3", lambda: mast(1.7, 2.8, (0, 45, 90, -45)), FRONT)
put("ship_radar_4", lambda: join(mast(1.7, 1.9, (0, 45, 90, -45), .8), ball((0, 2.9, 0), 1.05), cyl((0, 2, 0), 1.1, .25, "y")), FRONT)
put("ship_sonar_1", lambda: join(P.loft([(-2.4, .5, .9, .5, .7), (-.6, .75, .9, .7, .8), (.6, .9, .8, .85, 1), (1.7, .75, .55, .7, 1), (2.2, .05, .05, .05, 1)], 0), slab([(-2.4, .7), (.7, .7), (1.5, 2.2), (-2.4, 2.2)], .7), [turned([(z, .9), (z, .98), (z + .1, .98), (z + .1, .9)], at=(0, 0, 0)) for z in (.3, .75)]), (-55, 6))
put("ship_sonar_2", lambda: join(cyl((0, .9, -.6), 1.05, 1.9, "x"), [cyl((s * 1.05, .9, -.6), 1.4, .16, "x") for s in (-1, 1)], [turned([(x, 1.05), (x, 1.13), (x + .1, 1.13), (x + .1, 1.05)], "x", (0, .9, -.6)) for x in np.arange(-.8, .8, .22)], box((0, -.55, -.4), (3, .25, 2.8)), tube([(0, 1.95, -.6), (0, 1.5, 1.2), (0, .9, 2.2)], .1, 7), moved(torpedo(2.6, .3), turn=(20, 0, 0), to=(0, .8, 2.2))), (-50, 16))

# --- Engines --------------------------------------------------------------------------------------------------
KINDS = ("diesel", "turbine", "hybrid", "electric")
for size, group in enumerate(("light", "cruiser", "heavy", "carrier"), 1):
    for i, kind in enumerate(KINDS, 1):
        put(f"{group}_ship_engine_{i}", partial(plant, kind, size), (-40, 16) if size < 3 else (-34, 20))
put("sub_ship_engine_1", lambda: join(vee(3) + [0, 0, 1.3], batteries() * 1.15 + [0, -.2, -1.7]))
put("sub_ship_engine_2", fuel_cell, (-40, 16))
put("sub_ship_engine_3", lambda: join(motor(2.2, 1.) + [0, 0, 1.2], batteries() * 1.2 + [0, -.3, -1.6], tube([(0, 1.4, 1), (.2, 1.8, 0), (.2, .7, -1)], .1, 7)))
put("sub_ship_engine_4", pump_jet, (-35, 10))
for size, group in enumerate(("cruiser", "heavy", "titan"), 1):
    for i in (1, 2):
        put(f"lok_{group}_core_{i}", partial(core, size, i == 2), FRONT)


# --- Torpedoes, mines and submarine hunting -------------------------------------------------------------------
def aim_mortar():
    stand, tubes = pieces("rbu_6000", ["Cylinder", "Cube.002"], drop=["Cube_Material", "Circle__0/"])
    return stand, raised(tubes, 24, (2.1, 0)), cyl((0, .05, 0), .9, .3, "y")


def deck_tubes(cols, rows, r, smart):
    tubes = [cyl(((i - (cols - 1) / 2) * r * 2.15, 1.1 + r + j * r * 2.15, 0), r, 4.6, hollow=.82, sides=16) for i in range(cols) for j in range(rows)]
    bands = [box((0, 1.1 + rows * r * 1.07, z), (cols * r * 2.3, rows * r * 2.3, .25)) for z in (-1.3, .9)]
    return join(tubes, bands, cyl((0, .7, -.2), 1.1, .7, "y"), cyl((0, .25, -.2), 1.4, .25, "y"), [torpedo(2., r * .72) + [-(cols - 1) / 2 * r * 2.15, 1.1 + r, 1.7], sight((0, 1.1 + rows * r * 2.2, -.6), .7)] if smart else [])


def stacked():
    one = solid("torpedo_deck")
    return join(one, one + [0, .62, -.25])


def bow_tubes(cols, rows, r, ready=()):
    parts = [box((0, 0, -.3), (cols * r * 2.7 + .3, rows * r * 2.7 + .3, .35))]
    for i in range(cols):
        for j in range(rows):
            x, y = (i - (cols - 1) / 2) * r * 2.7, (j - (rows - 1) / 2) * r * 2.7
            parts += [cyl((x, y, .5), r, 1.9, hollow=.8, sides=20), turned([(.1, r), (.1, r * 1.2), (.35, r * 1.2), (.35, r)], at=(x, y, 0)), cyl((x, y, -1.2), r * .85, 1.6)]
            if (i, j) in ready:
                parts.append(torpedo(2.4, r * .72) + [x, y, .5])
    return join(parts)


put("ship_torpedo_1", partial(solid, "torpedo_deck"), (-52, 26))
put("ship_torpedo_2", lambda: stacked(), (-50, 18))
put("ship_torpedo_3", lambda: join(solid("torpedo_deck"), torpedo(1.7, .16) + [-.55, .3, 1.7], dish((.1, 1.15, -.5), .42, (-12, 0, 0))), (-50, 24))
put("ship_torpedo_4", lambda: join(stacked(), torpedo(1.7, .16) + [-.55, .3, 1.7], dish((.1, 1.85, -.5), .42, (-12, 0, 0))), (-48, 18))
put("ship_torpedo_sub_1", lambda: bow_tubes(2, 1, .62), (-38, 12))
put("ship_torpedo_sub_2", lambda: bow_tubes(2, 2, .5), (-38, 12))
put("ship_torpedo_sub_3", lambda: bow_tubes(2, 1, .72, {(0, 0)}), (-44, 12))
put("ship_torpedo_sub_4", lambda: bow_tubes(3, 2, .46, {(0, 0), (2, 1)}), (-42, 12))
put("ship_mine_layer_1", lambda: join([box((s * .4, 0, 0), (.14, .2, 6.4)) for s in (-1, 1)], [box((0, -.12, z), (1.3, .12, .2)) for z in np.arange(-2.8, 3, .8)], [mine((0, .85, z)) for z in (-2.1, -.4, 1.3)], moved(join([box((s * .4, 0, .6), (.14, .2, 1.3)) for s in (-1, 1)]), turn=(28, 0, 0), to=(0, 0, 3.1))), (-55, 18))
put("ship_mine_layer_sub", lambda: join(box((0, 0, -.4), (4.2, 2.9, .5)), [cyl((x, 0, .2), .78, 1., hollow=.9) for x in (-1.05, 1.05)], [mine((x, 0, .75), .5) for x in (-1.05, 1.05)], [cyl((x, y, 0), .13, .5, sides=8) for x in (-1.85, 0, 1.85) for y in (-1.15, 1.15)]), FRONT)
put("ship_mine_sweeper_1", lambda: join(solid("dive_ld"), tube([(0, .5, -1.9), (.3, .3, -2.6), (.6, 0, -3.1)], .05, 6), torpedo(1.2, .17) + [.6, 0, -4.2]), (-55, 18))
put("ship_depth_charge_1", lambda: join(*aim_mortar()))
put("ship_depth_charge_2", partial(solid, "asw_rockets"))
put("ship_depth_charge_3", lambda: join(aimed(join(pod(2, 2, .42, 2.8), missile(3., .3) + [-.52, .52, .6]), 24) + [0, 1.8, 0], pedestal(1., 1.2), box((0, 1., -.3), (1.6, .6, 1))))
put("ship_depth_charge_4", lambda: join(solid("hexacopter") + [0, .75, 0], torpedo(3.2, .28) + [0, .45, -1.5]), (-42, 18))


def sail(masts, faceted):
    hull = P.loft([(-1.8, .06, 1., .9, 1), (-1, .5, 1., .9, .9), (.6, .62, 1., .9, .9), (1.4, .06, 1., .9, 1)], .9) if not faceted else join(P.B.grid([[(-.62, 0, -1.8), (.62, 0, -1.8), (.75, 0, .8), (0, 0, 1.8), (-.75, 0, .8)], [(-.35, 1.7, -1.5), (.35, 1.7, -1.5), (.4, 1.7, .5), (0, 1.7, 1.1), (-.4, 1.7, .5)], [(0, 1.7, 0)] * 5], close_v=True))
    return join(hull, masts, box((0, .7, .3), (2.6, .1, .7)), box((0, -.05, -.1), (1.9, .2, 4.6)))


put("ship_sub_snorkel_1", lambda: sail([cyl((0, 2.4, -.5), .2, 1.8, "y"), box((0, 3.3, -.4), (.5, .4, .8)), cyl((0, 2.2, .2), .1, 1.4, "y"), box((0, 2.95, .25), (.24, .3, .24))], False), (-55, 12))
put("ship_sub_snorkel_2", lambda: sail([slab([(-.3, 1.7), (.3, 1.7), (.18, 3.4), (-.18, 3.4)], .3) + [0, 0, -.6], slab([(-.4, 3.3), (.35, 3.3), (.1, 3.8), (-.3, 3.8)], .5) + [0, 0, -.6], slab([(-.15, 1.7), (.15, 1.7), (.1, 3), (-.1, 3)], .2) + [0, 0, .25]], True), (-55, 12))


# --- Aircraft and hull ----------------------------------------------------------------------------------------
def small_helicopter():
    body = P.loft([(-1.2, .3, .35, .3, 1), (-.5, .7, .75, .6, .9), (.7, .7, .7, .65, .9), (1.6, .4, .25, .4, 1), (1.9, .05, .05, .05, 1)], 0)
    blades = [moved(box((0, 1.15, 1.6), (.22, .06, 3.1)), turn=(0, a, 0)) for a in (20, 110, 200, 290)]
    return join(body, tube([(0, .2, -1), (0, .4, -3.3)], .17, 8), slab([(-3.6, .3), (-3., .4), (-3.3, 1.4), (-3.7, 1.4)], .1), cyl((0, .95, 0), .16, .5, "y"), blades, cyl((.2, 1.1, -3.4), .55, .06, "x"), [tube([(s * .65, -1, -1), (s * .65, -1, 1.3)], .08, 6) for s in (-1, 1)], [tube([(s * .4, -.4, z), (s * .65, -1, z)], .06, 6) for s in (-1, 1) for z in (-.5, .7)])


def fighter():
    return join(P.loft([(-1.9, .22, .22, .18, 1), (0, .32, .32, .25, 1), (1.4, .2, .25, .18, 1), (2.3, .03, .03, .03, 1)], 0), slab([(0, .9), (-1.8, -.9), (-1.8, -1.35), (1.8, -1.35), (1.8, -.9)], .09, "y"), [slab([(-1.9, 0), (-1.1, 0), (-1.8, .9)], .08) + [s * .32, .1, 0] for s in (-1, 1)], slab([(0, -1.2), (-.95, -1.8), (-.95, -2.1), (.95, -2.1), (.95, -1.8)], .07, "y"))


put("ship_airplane_launcher_1", partial(solid, "ka_25"), (-55, 14))
put("ship_airplane_launcher_2", lambda: join(solid("hexacopter"), solid("hexacopter") * .62 + [-1.9, 1.5, -2.4]), FRONT)
put("ship_deck_space", lambda: join(P.B.grid([[(-2.7, 0, z), (-2.7, 1.6, z), (-1.9, 2.4, z), (1.9, 2.4, z), (2.7, 1.6, z), (2.7, 0, z)] for z in (-2.2, 1.2)]), P.B.grid([[(-2.4, 0, z), (-2.4, 1.5, z), (-1.75, 2.15, z), (1.75, 2.15, z), (2.4, 1.5, z), (2.4, 0, z)] for z in (1.2, -2.1)]), slab([(-2.7, 0), (2.7, 0), (2.7, 1.6), (1.9, 2.4), (-1.9, 2.4), (-2.7, 1.6)], .1, "z") + [0, 0, -2.2], box((0, -.1, .4), (6, .2, 5.6)), fighter() * 1.05 + [0, .75, 1.]), (-24, 22))
put("ship_extra_fuel_tank", lambda: pair(solid("pressure_tank"), .68), (-40, 20))

# --- Armour ---------------------------------------------------------------------------------------------------
GRID = lambda w, h, z: bolts([(x, y, z) for x in (-w, 0, w) for y in (-h, h)], .15, .16, "z")


def plate(kind, thick):
    """1 steel, 2 composite, 3 laminate. The light versions are thinner and have a lower edge."""
    h = 2.6 if thick > .5 else 2.2
    if kind == 1:
        return join(box((0, 0, 0), (3.8, h, thick)), box((0, 0, thick / 2), (.14, h, .12)), GRID(1.55, h * .38, thick / 2 + .05))
    if kind == 2:
        n = 4 if thick > .5 else 3
        tiles = [box((-1.42 + .95 * i, (j - 1) * h / 3, thick / 2 + .12), (.84, h / 3 - .1, .24)) for i in range(4) for j in range(3)]
        return join(box((0, 0, 0), (3.8, h, thick * .7)), tiles, [box((0, 0, -thick * .35 - .28 * k), (3.8, h, .12)) for k in range(1, n - 1)])
    layers = 5 if thick > .5 else 3
    return join([box((.25 * k, .22 * k, -.42 * k), (3.4, h * .85, .2)) for k in range(layers)], GRID(1.35, h * .32, .12))


for i in (1, 2, 3):
    put(f"ship_armor_bb_{i}", partial(plate, i, .95), (36, 16))
    put(f"lok_light_plating_{i}", partial(plate, i, .35), (36, 16))
put("ship_armor_shbb", lambda: join(slab([(-2.1, -1.4), (2.1, -1.4), (2.4, 0), (2.1, 1.4), (-2.1, 1.4), (-2.4, 0)], .8, "z"), slab([(-1.4, -.95), (1.4, -.95), (1.65, 0), (1.4, .95), (-1.4, .95), (-1.65, 0)], .5, "z") + [0, 0, .55], slab([(-.7, -.5), (.7, -.5), (.85, 0), (.7, .5), (-.7, .5), (-.85, 0)], .4, "z") + [0, 0, .9], bolts([(s * 1.75, y, .45) for s in (-1, 1) for y in (-1., 1.)], .17, .2, "z")), (34, 14))


def belt(front):
    """A piece of hull side with its armour belt."""
    y = np.linspace(-1.5, 1.5, 9)
    x = .45 * np.cos(y * .9) + .1 * y
    skin = P.B.grid([np.stack([np.full(9, s * 2.3), y, x], -1) for s in (-1, 1)])
    ends = [P.B.grid([np.stack([np.full(9, s * 2.3), y, x + d], -1) for d in (0, -.35)]) for s in (-1, 1)] + [P.B.grid([[(-2.3, y[-1], x[-1]), (2.3, y[-1], x[-1])], [(-2.3, y[-1], x[-1] - .35), (2.3, y[-1], x[-1] - .35)]])]
    return join(skin, ends, front)


put("ship_armor_cruiser_1", lambda: join(belt([]) - [0, 0, .5], moved(box((.5, 0, .7), (3.4, 2.4, .22)), turn=(0, 0, 0)), [box((.5, -1. + .4 * k, .84), (3.4, .16, .1)) for k in range(6)]), (34, 14))
put("ship_armor_cruiser_2", lambda: belt([box((0, 0, .62), (4.6, 1.2, .5)), bolts([(x, s * .4, .9) for x in (-1.8, -.6, .6, 1.8) for s in (-1, 1)], .13, .14, "z")]), (34, 14))
put("ship_armor_cruiser_3", lambda: belt([box((-1.5 + 1.5 * i, 0, .62 + .02), (1.36, 1.5, .5)) for i in range(3)] + [box((-1.5 + 1.5 * i, 0, .95), (.9, .95, .2)) for i in range(3)]), (34, 14))
put("ship_armor_cruiser_4", lambda: belt([moved(cyl((0, 0, 0), .36, .5, sides=6), to=(-1.95 + .65 * i, -.65 + .62 * j + (.31 if i % 2 else 0), .62)) for i in range(7) for j in range(3)]), (34, 14))
put("ship_armor_carrier_deck", lambda: join(box((0, 0, 0), (3.6, .5, 6)), box((0, -.45, 0), (3.6, .12, 6)), box((0, -.75, 0), (3.6, .12, 6)), box((0, .28, 0), (.18, .08, 5.4)), [box((s * 1.2, .28, 0), (.1, .08, 5.8)) for s in (-1, 1)], [tube([(-1.7, .34, z), (1.7, .34, z)], .06, 6) for z in (-2.2, -1.6, -1)]), (-38, 30))


# --- Drawing --------------------------------------------------------------------------------------------------
def components():
    """Every component as {name: (name shown in the mod, file of the icon in use)}."""
    sprites, shown = {}, {}
    for folder in (P.GAME / "interface", P.ROOT / "interface"):
        for file in sorted(folder.glob("*.gfx")):
            sprites |= dict(re.findall(r'name\s*=\s*"(GFX_[ES]MI_\w+)"\s*texture[Ff]ile\s*=\s*"([^"]+)"', file.read_text("utf-8-sig", errors="replace")))
    for file in (P.ROOT / "localisation/english").rglob("*_l_english.yml"):
        shown |= dict(re.findall(r'^\s*(\w+):\d*\s*"(.*)"', file.read_text("utf-8-sig", errors="replace"), re.M))
    found = {}
    for name, body in re.findall(r"^\t(\w+)\s*=\s*\{(.*?)^\t\}", re.sub(r"#[^\n]*", "", SOURCE.read_text("utf-8-sig")), re.M | re.S):
        if name == "limit":
            continue
        gfx = re.search(r"(?<!\w)gfx\s*=\s*(\w+)", body)
        if gfx and gfx[1] == own(name):  # Installed: compare with the base game's icon, which also has the signs.
            found[name] = (shown.get(name, name), BEFORE[name])
            continue
        keys = [f"GFX_EMI_{name}"] + ([f"GFX_EMI_{gfx[1]}", f"GFX_SMI_{gfx[1]}"] if gfx else []) + [f"GFX_SMI_{name}"]
        found[name] = (shown.get(name, name), next(sprites[k] for k in keys if k in sprites))
    return found


def signs(old, file):
    """Masks of the gold signs, and of the white and red dual-purpose sign."""
    a = np.asarray(old).astype(int)
    gold = (a[..., 0] > a[..., 2] + 70) & (a[..., 3] > 120)
    dual = np.zeros_like(gold)
    if "/dp_" in file:
        red = (a[..., 0] > 120) & (a[..., 1] < a[..., 0] * .45) & (a[..., 2] < a[..., 0] * .5) & (a[..., 1] - a[..., 2] < 25) & (a[..., 3] > 100)
        y, x = np.nonzero(red)
        near = np.zeros_like(gold)
        near[max(0, y.min() - 1):y.max() + 2, max(0, x.min() - 13):x.min() + 8] = True
        dual = red | (near & (a[..., :3].min(-1) > 165) & (np.ptp(a[..., :3], axis=-1) < 45) & (a[..., 3] > 100))
        gold &= ~binary_dilation(red, iterations=1)
    return gold, dual


def drawing(name):
    import detailed_icons  # It builds on the shapes of this file.
    return detailed_icons.SHIP.get(name) or ICONS[name]


def make(job):
    name, file = job
    function, view = drawing(name)
    old = C.original(file)
    gold, dual = signs(old, file)
    if name == "ship_armor_shbb":  # The only armour of its kind; the III belonged to the borrowed icon.
        gold[:] = False
    mark = gold | dual
    w, h = old.size
    y, x = np.nonzero((np.asarray(old)[..., 3] > 60) & ~binary_dilation(mark, iterations=2))
    if w == 56:
        left, right = 3, 53
    else:
        middle = 36 if "core" not in name else 42
        left, right = (middle - 25, middle + 25) if "core" not in name else (17, 58)
        if dual.any() and np.nonzero(dual)[1].mean() < 38:
            left, right = 18, 65
    new = np.asarray(M.draw(function(), view, (left, 3.6, right, 37 if mark.any() else 38.4), old.size)).copy()
    source = np.asarray(old)
    new[binary_dilation(mark, iterations=1) & ~mark] = (9, 14, 20, 255)
    new[mark] = source[mark]
    if "core" in name:  # Both cores share one icon in the mod, so tell them apart with a numeral.
        numeral = np.asarray(Image.open(P.GAME / f"gfx/interface/equipmentdesigner/naval/modules/icons/radar_icn_{name[-1]}.dds").convert("RGBA"))
        numeral = np.pad(numeral, ((h, 0), (w, 0), (0, 0)))[-h:, -w:]
        gold = signs(numeral, "")[0]
        new[binary_dilation(gold, iterations=1) & ~gold] = (9, 14, 20, 255)
        new[gold] = numeral[gold]
    result = Image.fromarray(new)
    result.save(OUTPUT / f"{name}.png")
    return name, None if dual.any() else M.fault(result)  # The sign makes these as wide as the icon in use.


def sheets(items):
    pages = []
    for start in range(0, len(items), 36):
        page = Image.new("RGB", (4 * 470, 9 * 132), (44, 47, 42))
        pen = ImageDraw.Draw(page)
        for i, (name, (shown, file)) in enumerate(items[start:start + 36]):
            x, y = i % 4 * 470, i // 4 * 132
            pen.rectangle([x + 2, y + 2, x + 466, y + 128], fill=(62, 66, 58))
            pen.text((x + 8, y + 5), shown, fill="white", font_size=15)
            for k, image in enumerate((C.original(file), Image.open(OUTPUT / f"{name}.png"))):
                big = image.resize((image.width * 2, image.height * 2), Image.LANCZOS)
                page.paste(big, (x + 8 + k * 165, y + 30), big)
                page.paste(image, (x + 385, y + 32 + k * 46), image)
        path = OUTPUT / f"review_{start // 36 + 1}.png"
        page.save(path)
        pages.append(path.name)
    return pages


def install(names):
    (P.ROOT / FOLDER).mkdir(parents=True, exist_ok=True)
    for name in names:
        Image.open(OUTPUT / f"{name}.png").save(P.ROOT / FOLDER / f"{own(name)}.dds")
    text = SOURCE.read_bytes().decode("utf-8")
    sprites = SPRITES.read_bytes().decode("utf-8")
    for name in names:
        start = re.search(rf"^\t{name}\s*=\s*\{{[^\r\n]*\r?\n", text, re.M)
        end = re.search(r"^\t\}", text[start.end():], re.M).start() + start.end()
        body = re.sub(r"^\t\tgfx\s*=[^\r\n]*\r?\n", "", text[start.end():end], flags=re.M)
        text = text[:start.end()] + f"\t\tgfx = {own(name)}\r\n" + body + text[end:]
        line = f'\tspriteType = {{ name = "GFX_SMI_{own(name)}" texturefile = "{FOLDER}/{own(name)}.dds" }}\r\n'
        if line not in sprites:
            close = sprites.rindex("}")
            sprites = sprites[:close] + line + sprites[close:]
    SOURCE.write_bytes(text.encode("utf-8"))
    SPRITES.write_bytes(sprites.encode("utf-8"))


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    known = components()
    assert set(known) == set(ICONS), ("no drawing", set(known) - set(ICONS), "no component", set(ICONS) - set(known))
    names = [a for a in sys.argv[1:] if a != "--install"] or list(known)
    with ProcessPoolExecutor(6) as pool:
        for name, why in pool.map(make, [(n, known[n][1]) for n in names]):
            if why:
                print(name, why)
    if "--install" in sys.argv:
        install(names)
    print("Drew", len(names), *(sheets(list(known.items())) if len(names) == len(known) else []))


if __name__ == "__main__":
    main()
