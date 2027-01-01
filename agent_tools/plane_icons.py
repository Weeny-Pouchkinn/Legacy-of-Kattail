"""Icons for every air designer component and category, drawn like the ship ones of ship_icons.py.

    python agent_tools/plane_icons.py [NAME ...] [--install]    PNGs and review sheets in agent_tools/output/plane_icons

--install writes one texture per component and category, and points the sprites at them. Sprites that the base game defines
are changed in the mod's copy of its interface/plane_modules_icons.gfx, made from the game's file each time. Ours are in
interface/LOK_aviation.gfx. The base game gives plane components no gfx line, so neither do we.

The shapes are our own or come from the credited models of icon_models.py. The gold numerals come from the icons these replace.
An engine component shows as many engines as it gives. Nuclear ones have the radiation sign painted on the casing. Axes: x sideways, y up, z towards the nose or muzzle.
"""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import re
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_dilation

import component_icons as C
import detailed_icons as D
import ship_icons as N
from component_icons import FRONT, M, P, RIGHT, SIDE, bolts, cyl, dish, frame, moved, panel, sight, slab, tube, turned
from blueprint_lines import box, dome
from icon_models import pieces, solid
from detailed_icons import rest
from ship_icons import join

OUTPUT = P.ROOT / "agent_tools/output/plane_icons"
SOURCE = P.ROOT / "common/units/equipment/modules/00_plane_modules.txt"
SPRITES = P.ROOT / "interface/LOK_aviation.gfx"
GAME_SPRITES = "interface/plane_modules_icons.gfx"
FOLDER = "gfx/interface/equipmentdesigner/planes/modules"
ICONS = {}


def own(name):
    return name if name.startswith("lok_") else f"lok_{name}"


def put(name, function, view=RIGHT, old=None, numeral=True):
    """old is the icon this one replaces, which gives the size and the numeral."""
    ICONS[name] = (function, view, old, numeral)


# --- Engines --------------------------------------------------------------------------------------------------
NOSE, TAIL = (-46, 14), (-46, 14)


def centred(tri, length=4.):
    lo, hi = tri.min((0, 1)), tri.max((0, 1))
    return (tri - (lo + hi) / 2) * (length / (hi - lo)[2])


def ring(z, r, wide=.12, high=.1):
    return turned([(z - wide, r), (z - wide, r + high), (z + wide, r + high), (z + wide, r)])


def propeller_engine():
    """The cylinders of the model in front of a plain cowling, with straight blades that stay readable at this size."""
    block = centred(D.crop(centred(solid("radial")), high=(9, 9, .2)))
    block = block * (2.3 / np.ptp(block, axis=(0, 1))[1])
    front = block[..., 2].max()
    blade = moved(slab([(-.16, .2), (.16, .2), (.3, 1.2), (.2, 2.1), (-.2, 2.1), (-.3, 1.2)], .12, "z"), turn=(0, 14, 0))
    return join(block, [moved(blade, turn=(0, 0, a)) + [0, 0, front + .45] for a in (30, 150, 270)], turned([(-.1, .3), (.5, .3), (1., 0)], at=(0, 0, front)), turned([(-2.6, .45), (-1.9, .9), (-.35, 1.2), (-.3, 1.1), (-.4, 0)]))


def turbofan():
    return centred(solid("turbofan"), 4.2)


def petals(z, r, length, n=14, lean=12):
    """The flaps of an exhaust that can open and close."""
    return [moved(moved(box((0, 0, length / 2), (2 * r * np.sin(np.pi / n) * .9, .08, length)), turn=(lean, 0, 0), to=(0, r, z)), turn=(0, 0, a)) for a in np.arange(0, 359, 360 / n)]


def afterburner():
    """Seen from behind: the long jet pipe with its flaps and flame holder."""
    body = turned([(-2.2, .8), (-2.1, 1.02), (-1.2, 1.02), (-1, .8), (1.1, .8), (1.15, .95), (1.3, .95), (1.3, .7), (.5, .68), (.5, 0)])
    pipes = [tube([(np.cos(a) * .9, np.sin(a) * .9, -1), (np.cos(a) * .92, np.sin(a) * .92, 1)], .07, 6) for a in np.arange(.3, 6.2, 1.05)]
    return join(body, ring(-.5, .8), ring(.3, .8), pipes, petals(1.25, .9, 1.1), turned([(.5, .55), (.75, .55), (.75, .45), (.5, .45)]), turned([(.5, .3), (1.1, 0)]), box((0, -1., -.8), (.8, .35, 1.3)))


def fan(r, blades, z):
    return [moved(box((0, r * .58, 0), (.16 * r, r * .8, .1)), turn=(0, 35, 0)) for _ in ()] + [moved(moved(box((0, 0, 0), (.2 * r, r * .78, .07)), turn=(0, 38, 0), to=(0, r * .56, z)), turn=(0, 0, a)) for a in np.arange(0, 359, 360 / blades)]


def variable_cycle():
    """A wide fan in a short duct whose bypass doors stand open."""
    duct = turned([(-.6, 1.2), (.9, 1.5), (1.5, 1.42), (1.55, 1.3), (1.2, 1.28), (.9, 1.3), (.9, 0)])
    doors = [moved(moved(box((0, 0, -.45), (.62, .08, .9)), turn=(-24, 0, 0), to=(0, 1.32, .1)), turn=(0, 0, a)) for a in range(0, 360, 45)]
    core = turned([(-2.6, .35), (-2.5, .62), (-1.4, .9), (-.5, 1.0)])
    return join(duct, doors, core, fan(1.25, 16, 1.12), turned([(1., .36), (1.45, .28), (1.75, 0)]), ring(-1.4, .88))


def adaptive():
    """A slim engine with three nested air streams and a flat thrust-vectoring nozzle at the back."""
    shells = [turned([(a, r), (b, r), (b + .1, r - .05), (b + .1, r - .13), (b - .3, r - .14)]) for a, b, r in ((-1.2, .3, 1.25), (-1.4, 1., 1.02), (-1.6, 1.7, .8))]
    nozzle = [slab([(-1.5, .9), (-2.9, .35), (-2.9, .2), (-1.5, .7)], 1.9), slab([(-1.5, -.9), (-2.9, -.35), (-2.9, -.2), (-1.5, -.7)], 1.9)] + [box((s * .95, 0, -1.9), (.12, 1.5, 1.)) for s in (-1, 1)]
    return join(shells, nozzle, fan(.68, 12, 1.45), turned([(1.3, .24), (1.7, .2), (2.1, 0)]), [box((0, 1.3, -.4), (.6, .25, 1.1))])


def ramjet():
    """Open cycle: air goes straight through the core between an intake spike and the exhaust."""
    body = turned([(-2.4, .6), (-2.1, .75), (-1.3, .95), (1.2, .95), (1.75, .82), (1.8, .74), (1.2, .8), (.9, .8), (.9, 0)])
    return join(body, turned([(.9, .5), (1.6, .46), (2.7, 0)]), [moved(box((0, .64, 1.35), (.07, .35, .8)), turn=(0, 0, a)) for a in (45, 135, 225, 315)], [ring(z, .95) for z in (-1.15, 1.05)], [moved(slab([(-2.3, .7), (-1.3, .9), (-1.9, 1.5), (-2.3, 1.5)], .09), turn=(0, 0, a)) for a in (45, 135, 225, 315)])


def helix(r, a, b, turns, wire):
    t = np.linspace(0, 1, int(turns * 16))
    return tube(np.stack([r * np.cos(t * turns * 6.283), r * np.sin(t * turns * 6.283), a + (b - a) * t], -1), wire, 7)


def closed_cycle():
    """The core is sealed in a vessel above the duct and passes its heat on through a coil."""
    duct = turned([(-2.4, .7), (-2.2, .85), (-1.5, .8), (-1.4, .62), (1.2, .62), (1.3, .95), (1.9, .88), (1.95, .8), (1.4, .8), (1.2, 0)])
    vessel = [turned([(-1.5, 0), (-1.4, .55), (-1.15, .85), (1.05, .85), (1.3, .55), (1.4, 0)], at=(0, 1.6, 0)), ring(.98, .85, .08) + [0, 1.6, 0], ring(-1.08, .85, .08) + [0, 1.6, 0]]
    return join(duct, helix(.82, -1.3, 1.1, 7, .12), vessel, [tube([(0, 1.55, z), (s * .7, 1.4, z), (s * .85, .5, z)], .11, 7) for s, z in ((-1, .2), (1, -.4))], turned([(1.3, .45), (1.7, .4), (2.5, 0)]))


def tokamak():
    """A ring of magnets round the jet pipe it heats."""
    t = np.linspace(0, 2 * np.pi, 40)[:-1]
    u = np.linspace(0, 2 * np.pi, 18)[:-1]
    torus = tube(np.stack([1.45 * np.cos(t), 1.45 * np.sin(t), 0 * t], -1), .48, 14, closed=True)
    coils = [moved(tube(np.stack([0 * u, 1.45 + .68 * np.cos(u), .68 * np.sin(u)], -1), .13, 6, closed=True), turn=(0, 0, a)) for a in range(0, 360, 36)]
    pipe = turned([(-2.8, .75), (-2.6, .85), (-1.8, .65), (1.5, .65), (2.2, .85), (2.3, .78), (1.8, .62), (1.4, .55), (1.4, 0)])
    return join(torus, coils, pipe, turned([(1.4, .32), (2., .28), (2.8, 0)]), ring(-1.7, .65, .15), shell(2.25, 125, 205, -.95, .95, .14, 20))


SIGNS = {ramjet: (0, 0, -.05, .95, 160, .95), closed_cycle: (0, 1.6, -.05, .85, 165, .88), tokamak: (0, 0, 0, 2.39, 165, .86)}


def trefoil(name, points):
    """The radiation sign painted on each casing. SIGNS: the axis x and y of the casing, the middle of the sign along it, the
    radius of the casing, the angle of the sign round it and the radius of the sign."""
    one = next(f for f in SIGNS if f in (ICONS[name][0], getattr(ICONS[name][0], "args", (0,))[0]))
    x, y, z, casing, angle, size = SIGNS[one]
    places = [(0, 0, 0)]
    if one is not tokamak and ICONS[name][0].args[1] > 1:
        wide = np.ptp(one(), axis=(0, 1))
        places = [np.array(at) * [wide[0], wide[1], wide[0]] for at in PLACES[ICONS[name][0].args[1]]]
    colour, cover = np.zeros((len(points), 3)), np.zeros(len(points))
    for at in places:
        p = points - at - [x, y, z]
        far = np.hypot(p[:, 0], p[:, 1])
        along = (np.arctan2(p[:, 1], p[:, 0]) - np.radians(angle) + np.pi) % (2 * np.pi) - np.pi
        u, v = -p[:, 2] / size, -along * casing / size
        r, turn = np.hypot(u, v), np.degrees(np.arctan2(v, u))
        on = (np.abs(far - casing) < .04) & (r < 1)
        black = (r > .9) | (r < .17) | ((r > .27) & (r < .8) & ((turn - 60) % 120 < 60))
        colour[on] = np.where(black[on, None], (16, 16, 18), (255, 196, 20))
        cover[on] = 1
    return colour, cover


def paint_of(name):
    if name.startswith("aircraft_cannon_2"):
        return partial(seeker, 2 * int(name[-2]))
    return partial(trefoil, name) if name in NUCLEAR else None


PLACES = {1: [(0, 0, 0)], 2: [(-.3, .42, -.1), (.3, -.42, .1)], 3: [(-.5, .74, -.3), (0, 0, 0), (.5, -.74, .3)], 4: [(x, y, 0) for y in (.56, -.56) for x in (-.62, .62)],
          6: [(x, y, 0) for y in (.56, -.56) for x in (-1.16, 0, 1.16)]}


PROPS = {2: [(-.34, .1, 0), (.34, -.1, .2)], 3: [(-.56, .16, -.1), (0, 0, 0), (.56, -.16, .1)], 4: [(-.66, .22, -.1), (-.22, -.2, .1), (.22, .2, 0), (.66, -.22, .2)],
         6: [(x, y, 0) for y in (.3, -.3) for x in (-.62, 0, .62)]}


def engines(one, count):
    shape = one()
    if count == 1:
        return shape
    if one is propeller_engine:
        return join([shape + np.array(at) * [4.2, 4.2, 4.2] for at in PROPS[count]])
    wide = np.ptp(shape, axis=(0, 1))
    return join([shape + np.array(at) * [wide[0], wide[1], wide[0]] for at in PLACES[count]])


FILES = {"lok_prop_%s": ("airplane_engine_1_%s_icon", propeller_engine, False), "engine_1_%sx": ("airplane_engine_1_%s_icon", turbofan, True), "engine_2_%sx": ("airplane_engine_2_%s_icon", afterburner, True),
         "engine_3_%sx": ("airplane_engine_3_%s_icon", variable_cycle, True), "engine_4_%sx": ("airplane_engine_4_%s_icon", adaptive, True),
         "jet_engine_%sx": ("jet_engine_%sx", ramjet, True), "jet_engine_axial_%sx": ("jet_engine_axial_%sx", closed_cycle, True)}
for pattern, (file, one, numeral) in FILES.items():
    for count in (1, 2, 3, 4) if "axial" in pattern else (1, 2, 3, 4, 6):
        put(pattern % count, partial(engines, one, count), NOSE if "prop" not in pattern else (-38, 10), file % count, numeral)
put("lok_tokamak_jet", tokamak, NOSE, "jet_engine_1x", False)
NUCLEAR = {n for n in ICONS if n.startswith("jet_engine_") or n == "lok_tokamak_jet"}  # The radiation sign is painted on their casings.


# --- Guns and missiles ----------------------------------------------------------------------------------------
def stacked(one, count, gap, back=.25):
    """Guns or missiles over each other, each a little further back."""
    return join([one + [0, gap * ((count - 1) / 2 - k), back * ((count - 1) / 2 - k)] for k in range(count)])


def machine_gun():
    return rest(D.browning(), 4.) - [0, .5, 0]


def belt(at, count=9, r=.1, long=.9, drop=.33):
    """Cartridges hanging out of a feed."""
    x, y, z = at
    spots = [(x - np.sin(a) * .8, y - k * .05 - (1 - np.cos(a)) * 1.1, z) for k, a in enumerate(np.linspace(0, 1.9, count))]
    return join([join(cyl(s, r, long * .62), turned([(0, r * .75), (long * .3, r * .5), (long * .42, 0)], at=(s[0], s[1], s[2] + long * .31), sides=10)) for s in spots])


def autocannon():
    """A short, thick cannon with its belt."""
    body = [box((0, 0, -.9), (.85, .95, 2.)), box((0, .55, -.9), (.5, .2, 1.5)), box((0, 0, -2.05), (.6, .6, .35)), cyl((0, 0, .5), .36, .9), ring(.25, .36, .07, .08), ring(.7, .36, .07, .08)]
    tube_ = turned([(.9, .24), (2.1, .2), (2.1, .36), (2.7, .36), (2.8, .28), (2.8, .14), (2.3, 0)])
    return join(body, tube_, cyl((0, -.34, .9), .11, 1.5), [belt((s * .55, .2, -.9)) * [-s if s > 0 else 1, 1, 1] + ([1.1, 0, 0] if s > 0 else [0, 0, 0]) for s in (-1, 1)])


def rotary():
    """Six clear barrels, the drive behind them and the ammunition drum."""
    barrels = [cyl((np.cos(a) * .36, np.sin(a) * .36, 1.35), .15, 2.7, hollow=.6, sides=10) for a in np.arange(.52, 6.8, 1.047)]
    return join(barrels, [cyl((0, 0, z), .56, .2) for z in (.55, 1.9)], cyl((0, 0, -.55), .68, 1.2), ring(-.2, .68, .08, .08), box((0, .1, -1.5), (.9, .9, 1.)), cyl((0, -.95, -1.1), .55, 1.9), ring(-.5, .55, .07, .06) + [0, -.95, 0], ring(-1.7, .55, .07, .06) + [0, -.95, 0], box((0, -.5, -.5), (.4, .6, .5)))


AIR = (-64, 20)
put("lok_air_mg", lambda: stacked(machine_gun(), 1, 1), SIDE, "airplane_light_mg_2_icon")
put("lok_air_twin_mg", lambda: stacked(machine_gun(), 2, 1.25, .6), SIDE, "airplane_light_mg_4_icon")
put("light_mg_2x", lambda: C.aimed(stacked(autocannon(), 1, 1), 8), SIDE, "airplane_light_mg_2_icon")
put("light_mg_4x", lambda: C.aimed(stacked(autocannon(), 2, 1.5, .7), 8), SIDE, "airplane_light_mg_4_icon")
put("heavy_mg_2x", lambda: C.aimed(stacked(rotary(), 1, 1), 8), SIDE, "airplane_heavy_mg_2_icon")
put("heavy_mg_4x", lambda: C.aimed(stacked(rotary(), 2, 1.6, .9), 8), SIDE, "airplane_heavy_mg_4_icon")
def missiles(model, thick, count, gap=None):
    return C.aimed(stacked(centred(solid(model, drop=DROPPED.get(model, ()))) * [thick, thick, 1], count, gap or (.8 if count == 4 else 1.05), .3), 10)


def seeker(count, points):
    """The blue glass of the imaging seekers. The rest keeps the metal of the other icons."""
    gap = .8 if count == 4 else 1.05
    tips = C.aimed(np.array([[[0, gap * k, .3 * k + 2]] * 3 for k in np.arange(count) - (count - 1) / 2]), 10)[:, 0]
    near = np.min([np.linalg.norm(points - tip, axis=1) for tip in tips], 0) < .42
    return np.tile((70., 178., 226.), (len(points), 1)), near * .8


DROPPED = {"iris_t": (6,)}  # Its launcher rail, which hid the missile.
# Basic and radar missiles keep these drawings (user). Only the numeral of the radar ones is new.
for name, model, thick, file, numeral in (("aircraft_cannon_1", "aim_9l", 1.5, "airplane_cannon_1", True), ("large_aircraft_cannon", "aim_120", 1.7, "airplane_cannon_large", "airplane_engine_2_1_icon"),
                                          ("aircraft_cannon_2", "iris_t", 2.1, "airplane_cannon_2", "airplane_engine_3_1_icon")):
    for row, count in ((1, 2), (2, 4)):
        put(f"{name}_{row}x", partial(missiles, model, thick, count), SIDE, f"{file}_{row}_icon" if "large" not in file else f"{file}_{row}_2", numeral)


# --- Bombs, rockets and torpedoes -----------------------------------------------------------------------------
def iron_bomb(length=3.2, r=.5, nose=.3):
    fins = [moved(slab([(0, r * .3), (length * .2, r * .6), (length * .1, r * 1.45), (0, r * 1.45)], .07), turn=(0, 0, 45 + a)) for a in range(0, 360, 90)]
    return join(turned([(0, 0), (0, r * .35), (length * .3, r * .95), (length * .45, r), (length * (1 - nose), r), (length * (1 - nose * .4), r * .62), (length, .04), (length, 0)]), fins, ring(length * .5, r, .05, .05)) - [0, 0, length / 2]


def rack_of(one, places, rail=3.):
    return join([one + np.array(at, float) for at in places], box((0, max(p[1] for p in places) + .72, 0), (.5, .3, rail)))


def boost_bomb(guided):
    if guided:
        return centred(solid("agm_130"))
    motor_ = join(cyl((0, -.66, -.5), .28, 2.2), turned([(-2., .3), (-1.6, .18)], at=(0, -.66, 0)))
    return join(iron_bomb(3.8, .46), motor_, [box((0, -.45, z), (.2, .3, .25)) for z in (-1, .2)], slab([(-1.9, -.4), (1.9, -.4), (1.6, .3), (-1.6, .3)], .07, "y") + [0, .1, 0])


def rocket_pod():
    r = .15
    spots = [(0, 0)] + [(np.cos(a) * .42, np.sin(a) * .42) for a in np.arange(0, 6.2, 1.047)] + [(np.cos(a) * .8, np.sin(a) * .8) for a in np.arange(.26, 6.5, .5236)]
    tips = [turned([(0, r * .85), (.25, r * .7), (.5, 0)], at=(x, y, 1.6), sides=10) for x, y in spots]
    return join(turned([(-1.9, .5), (-1.6, .9), (-1.4, 1.02), (1.6, 1.02), (1.68, .98), (1.6, .94), (1.6, 0)]), tips, ring(.6, 1.02, .07, .06), ring(-.6, 1.02, .07, .06), box((0, 1.15, 0), (.35, .35, 1.8)))


def shell(r, start, stop, z0, z1, thick=.1, steps=14):
    """A curved plate round the z axis, from one angle to another in degrees. r is its radius at z0 and at z1."""
    a = np.radians(np.linspace(start, stop, steps))
    r0, r1 = r if isinstance(r, tuple) else (r, r)
    arc = lambda q, z: np.stack([q * np.cos(a), q * np.sin(a), 0 * a + z], -1)
    loop = [arc(r0 + thick, z0), arc(r1 + thick, z1), arc(r1, z1), arc(r0, z0), arc(r0 + thick, z0)]
    ends = [np.array([loop[k][e] for k in range(4)])[[0, 1, 2, 0, 2, 3]].reshape(2, 3, 3) for e in (0, -1)]
    return join(P.B.grid(loop), ends)


def bay(bombs):
    """A belly with its doors open, and the bombs on their way down."""
    body = [shell(1.1, 20, 160, -2.9, 2.9, .12, 22), [shell(1.15, 20, 160, z - .08, z + .08, .14, 22) for z in (-2.8, 0, 2.8)], box((0, .32, 0), (2.1, .12, 5.6))]
    doors = [moved(box((s * .4, 0, 0), (.85, .1, 4.8)), turn=(0, 0, s * (24 if s < 0 else -60)), to=(s * 1.15, .3, 0)) for s in (-1, 1)]
    return join(*body, doors, [moved(iron_bomb(size, size * .2), turn=(tilt, 0, 0), to=at) for at, tilt, size in bombs])


MEDIUM_BAY = [((0, -1., -1.5), 34, 2.6), ((0, -1.35, 1.1), 34, 2.6)]


def torpedo(length, r, nose, blades=2, strakes=False):
    """nose: 'flat' for a listening head, 'round' for a warhead."""
    head = {"flat": [(length - .5, r), (length - .12, r * .82), (length, r * .7), (length, 0)], "round": [(length - r * 1.6, r), (length - r * .8, r * .86), (length - r * .2, r * .45), (length, 0)]}[nose]
    body = turned([(0, .06), (.15, r * .4), (.8, r), *head])
    fins = [moved(slab([(.15, r * .4), (.75, r * .9), (.55, r * 1.75), (.15, r * 1.75)], .09), turn=(0, 0, a)) for a in (0, 90, 180, 270)]
    screws = [moved(slab([(-.08, 0), (.08, 0), (.24, r * 1.2), (-.14, r * 1.25)], .1, "z"), turn=(0, 20 * (1 - 2 * k), a + 45 * k)) + [0, 0, -.12 - .3 * k] for k in range(blades) for a in range(0, 360, 90)]
    lines = [moved(box((0, r + .03, length * .55), (.1, .1, length * .5)), turn=(0, 0, a)) for a in (45, 135, 225, 315)] if strakes else []
    return join(body, fins, screws, cyl((0, 0, -.25), .1, .7), [ring(length * q, r, .05, .05) for q in (.38, .72)], lines) - [0, 0, length / 2]


def parachute_torpedo():
    """A short torpedo braked by its parachute."""
    a = np.linspace(0, 2 * np.pi, 9)[:-1]
    canopy = turned([(-3.5, 0), (-3.45, .5), (-3.2, .95), (-2.75, 1.25), (-2.65, 1.2), (-3.1, .85), (-3.3, .4), (-3.35, 0)], sides=16)
    return join(torpedo(2.9, .46, "round", 1), canopy, [tube([(1.2 * np.cos(x), 1.2 * np.sin(x), -2.7), (0, 0, -1.5)], .045, 5) for x in a])


put("lok_basic_bombs", lambda: rack_of(iron_bomb(), [(-.62, 0, 0), (.62, 0, 0), (0, -.85, .3)]), RIGHT, "airplane_bomb_lock_icon")
put("bomb_locks", lambda: C.aimed(centred(solid("gbu_12")) * [1.35, 1.35, 1], -6), SIDE, "airplane_bomb_lock_icon")
put("heavy_bomb_locks", lambda: rack_of(centred(solid("gbu_12")) * [1.9, 1.9, 1], [(0, 0, 0)]), RIGHT, "airplane_heavy_bomb_locks_icon")
put("rocket_rails", rocket_pod, (-38, 12), "airplane_rocket_rail_icon")
put("small_bomb_bay", partial(bay, MEDIUM_BAY), (-64, -12), "airplane_small_bomb_bay_icon")
put("medium_bomb_bay", partial(bay, MEDIUM_BAY), (-64, -12), "airplane_medium_bomb_bay_icon")
put("large_bomb_bay", partial(bay, MEDIUM_BAY), (-64, -12), "airplane_large_bomb_bay_icon")
put("tank_buster_1", lambda: rack_of(C.missile(3.6, .34) - [0, 0, 1.8], [(-.75, 0, 0), (.75, 0, 0), (-.75, -1.25, 0), (.75, -1.25, 0)]), (-42, 12), "airplane_tank_buster_1_icon")
put("tank_buster_2", lambda: C.aimed(centred(solid("spike")) * [1.25, 1.25, 1], -6), SIDE, "airplane_tank_buster_2_icon")
put("torpedo_mounting", lambda: C.aimed(parachute_torpedo(), -10), SIDE, "airplane_torpedo_icon")
put("torpedo_mounting_2", lambda: C.aimed(torpedo(4.4, .42, "flat", 1, True), -10), SIDE, "airplane_torpedo_2_icon")
put("torpedo_mounting_3", lambda: C.aimed(torpedo(4.2, .68, "round", 2), -10), SIDE, "airplane_torpedo_3_icon")
put("guided_anti_ship_missile", lambda: C.aimed(centred(solid("harpoon")) * [1.3, 1.3, 1], -8), SIDE, "airplane_anti_ship_missile_icon")
put("airdropped_mines", lambda: join(solid("sea_mine") * .8, [solid("sea_mine") * .5 + [2.5, .2, -.8]]), (-20, 14), "airplane_mines_icon")
put("fixed_explosive_charge", lambda: join(turned([(-1.6, 1.0), (-1.5, 1.15), (.5, 1.15), (.7, 1.0), (1.3, .7), (1.35, .3), (2.3, .3), (2.35, .42), (2.6, .42), (2.6, 0)]), [ring(z, 1.15, .08) for z in (-1, 0)], bolts([(np.cos(a) * .8, np.sin(a) * .8, .95) for a in np.arange(0, 6.2, .785)], .12, .2, "z"), box((0, 1.3, -.5), (.5, .3, .8))), RIGHT, "airplane_fixed_explosive_charge_icon")
put("earthshaker_bomb_release", lambda: C.aimed(iron_bomb(5, .85, .5), -24), SIDE, "earthshaker_bomb_release")
put("rocket_propelled_bombs", lambda: C.aimed(boost_bomb(False), -6), (-58, 20), "rocket_propelled_bombs_1")
put("improved_rocket_propelled_bombs", lambda: C.aimed(boost_bomb(True), -6), (-58, 20), "improved_rocket_propelled_bombs")


# --- Armour, tanks, frames ------------------------------------------------------------------------------------
def plated():
    """A fuselage section under thick plates, one of them off."""
    plates = [shell(1.45, a + 2, a + 43, z + .05, z + 1.35, .26, 6) for a in range(-45, 315, 45) for z in (-2.1, -.7, .7) if not (z == .7 and a in (90, 135))]
    studs = [cyl((1.74 * np.cos(np.radians(a)), 1.74 * np.sin(np.radians(a)), z), .1, .14, "x" if abs(np.cos(np.radians(a))) > .7 else "y", 8) for b in range(-45, 315, 45) for a in (b + 10, b + 35) for z in (-1.9, -.9, -.5, .5) if z < .6]
    return join(shell(1.3, 0, 360, -2.2, 2.3, .1, 30), plates, studs, [shell(1.1, 0, 360, z, z + .12, .2, 30) for z in (2.2,)])


def tanks():
    """Two tanks moulded to the back of a fuselage."""
    wing = [slab([(s * 1., -1.5), (s * 3.3, -1.9), (s * 3.3, -1.1), (s * 1., 1.3)], .16, "y") + [0, -.2, 0] for s in (-1, 1)]
    hull = join(turned([(-2.9, .95), (-2.6, 1.1), (1.2, 1.1), (2.3, .8), (3.1, .35), (3.3, 0)], sides=34), ring(-2.2, 1.1, .06, .05))
    pod = turned([(-2.3, 0), (-2., .3), (-1.3, .56), (.9, .56), (1.7, .34), (2.1, 0)])
    return join(hull, wing, [moved(pod * [1, 1.1, 1], turn=(0, 0, -s * 40), to=(s * .78, .86, -.25)) for s in (-1, 1)], [ring(z, .56, .05, .05) * [1.04, 1.1, 1] + [s * .78, .86, -.25] for s in (-1, 1) for z in (-1, .5)], slab([(-2.9, .9), (-1.5, .9), (-2.5, 2.5), (-3., 2.5)], .12))


def inerting():
    """A fuel tank fed with nitrogen from the bottles at its side."""
    tank = join(turned([(-2., 0), (-1.9, .6), (-1.55, .95), (1.55, .95), (1.9, .6), (2., 0)]), [ring(z, .95, .08, .07) for z in (-1.1, 1.1)], cyl((0, 1., -.2), .3, .25, "y", 16), box((0, -1., 0), (1.3, .2, 3.)))
    bottle = join(turned([(-.95, 0), (-.9, .25), (-.7, .4), (.55, .4), (.8, .25), (.9, .13), (1.15, .13), (1.15, 0)]), ring(-.3, .4, .06, .05), cyl((0, 0, 1.1), .22, .14))
    bottles = [moved(bottle, turn=(-90, 0, 0), to=(-1.6, -.1, z)) for z in (-1., 0, 1.)]
    pipes = [tube([(-1.6, 1.05, z), (-1.6, 1.45, z)], .1, 8) for z in (-1., 0, 1.)] + [tube([(-1.6, 1.45, -1.05), (-1.6, 1.45, 1.05)], .13, 8), tube([(-1.6, 1.45, -.2), (-.9, 1.55, -.2), (-.2, 1.5, -.2), (0, 1.1, -.2)], .12, 8)]
    return join(tank, bottles, pipes, [box((-1.6, -.1, z), (.95, .14, .9)) for z in (-1., 0, 1.)])


def printed():
    """A plane printed nose up: its lower half is done and the rest is still a frame, under the nozzle."""
    a = np.linspace(0, 2 * np.pi, 30)[:-1]
    wide = lambda y: .62 * (1 - max(0, y - 1.5) / 2.6) ** .6
    done = [turned([(y, 0), (y, wide(y) + .03), (y + .2, wide(y) + .03), (y + .2, 0)], "y") for y in np.arange(0, 1.9, .26)] + [turned([(0, 0), (0, .58), (2.05, .56), (2.05, 0)], "y")]
    hoops = [tube(np.stack([wide(y) * np.cos(a), 0 * a + y, wide(y) * np.sin(a)], -1), .07, 6, closed=True) for y in (2.45, 2.9, 3.3)]
    ribs = [tube([(wide(y) * np.cos(b), y, wide(y) * np.sin(b)) for y in (2., 2.45, 2.9, 3.3)], .06, 6) for b in np.arange(0, 6.2, .785)]
    wings = [slab([(s * .5, .35), (s * 2.1, .2), (s * 2.1, .65), (s * .5, 1.95)], .16, "z") for s in (-1, 1)] + [slab([(.5, 0), (1.5, 0), (1.5, .45), (.5, 1.1)], .14)]
    gantry = [box((s * 2.6, 2.1, 0), (.26, 4.7, .36)) for s in (-1, 1)] + [box((0, 4.5, 0), (5.45, .34, .45)), box((0, -.2, 0), (5.7, .3, 3.2))]
    nozzle = join(box((.1, 4.45, .1), (1.1, .85, .9)), turned([(3.45, 0), (3.45, .08), (3.75, .3), (4.1, .3)], "y", at=(.1, 0, .1)))
    return join(done, hoops, ribs, wings, gantry, nozzle)


def drop_tank():
    """A faceted tank with flat sides and a sharp edge."""
    rows = [(-2.3, .06, .05), (-1.5, .62, .42), (1., .74, .5), (2.5, .05, .04)]
    hexagon = [(1, 0), (.45, 1), (-.45, 1), (-1, 0), (-.45, -1), (.45, -1)]
    body = P.B.grid([[(x * w, y * h, z) for x, y in hexagon] for z, w, h in rows], close_v=True)
    return join(body, [slab([(-2.3, .1), (-1.4, .35), (-1.9, 1.), (-2.35, 1.)], .07) @ np.array([[np.cos(a), np.sin(a), 0], [-np.sin(a), np.cos(a), 0], [0, 0, 1]]) for a in (np.radians(55), np.radians(-55))], slab([(-.8, .4), (.8, .4), (.5, .95), (-.5, .95)], .2))


def dive_brake():
    """A piece of wing with its split, perforated flaps open above and below."""
    wing = slab([(-.9, .22), (0, .5), (1.2, .56), (2., .36), (2.35, 0), (2., -.22), (1., -.3), (-.9, -.22)], 4.2)
    bars = [box((x, 0, -.95), (.2, .14, 1.9)) for x in np.linspace(-1.9, 1.9, 7)] + [box((0, 0, -z), (4., .14, .2)) for z in (.1, .67, 1.24, 1.8)]
    flap = join(bars)
    return join(wing, [box((x, 0, .7), (.07, 1.15, 2.9)) for x in (-2.1, 2.1)], moved(flap, turn=(48, 0, 0), to=(0, .22, -.9)), moved(flap, turn=(-48, 0, 0), to=(0, -.22, -.9)), [tube([(x, .2, -.4), (x, 1.1, -1.7)], .09, 6) for x in (-.95, .95)])


def floats():
    one = P.loft([(-2.4, .12, .2, .1, 1), (-1, .38, .34, .34, .8), (.8, .45, .36, .42, .8), (2, .3, .3, .2, 1), (2.5, .05, .08, .02, 1)], 0)
    return join([one + [s * 1.15, 0, 0] for s in (-1, 1)], [tube([(s * 1.15, .3, z), (s * .45, 1.5, z * .7)], .08, 7) for s in (-1, 1) for z in (-.9, .9)], [tube([(-1.15, .3, z), (1.15, .3, z)], .07, 7) for z in (-.9, .9)], box((0, 1.55, 0), (1.3, .16, 2)))


def sweeping_plane():
    t = np.linspace(0, 2 * np.pi, 44)[:-1]
    coil = tube(np.stack([2.3 * np.cos(t), 0 * t, 2.3 * np.sin(t)], -1), .14, 8, closed=True)
    return join(N.fighter() * 1.15, coil, [cyl((2.3 * np.cos(a), 0, 2.3 * np.sin(a)), .24, .34, "y", 12) for a in np.arange(.4, 6.5, 1.571)])


for size in ("small", "medium", "large"):  # One icon for every airframe size (user).
    put(f"fuel_tanks_{size}", tanks, (-34, 34), "airplane_extra_fueltank_icon")
    put(f"self_sealing_fuel_tanks_{size}", inerting, (-50, 20), "airplane_self_sealing_fueltank_icon")
    put(f"non_strategic_materials_{size}", printed, (-28, 20), "airplane_non_strategic_materials_icon")
    put(f"armor_plate_{size}", plated, (-48, 16), f"airplane_armor_plate_{size}_icon")
put("drop_tanks", lambda: join([drop_tank() * [1, 1.35, 1] + [s * 1.05, -s * .45, s * .3] for s in (-1, 1)]), (-48, 24), "airplane_drop_tanks_icon")
put("dive_brakes_small", dive_brake, (-142, 24), "airplane_dive_brakes_icon")
put("floats", floats, (-52, 18), "airplane_floats_icon")
put("flying_boat_medium", lambda: solid("lm_328"), (-58, 20), "airplane_flying_boat_icon")
put("flying_boat_large", lambda: solid("lm_328"), (-58, 20), "airplane_flying_boat_icon")
put("demining_coil", sweeping_plane, (-40, 38), "airplane_demining_coil_icon")


# --- Sights, radios, radars -----------------------------------------------------------------------------------
def inertial():
    """A gyro ball in its cage."""
    a = np.linspace(-np.pi / 2, np.pi / 2, 14)
    t = np.linspace(0, 2 * np.pi, 34)[:-1]
    hoop = tube(np.stack([1.25 * np.cos(t), 1.25 * np.sin(t), 0 * t], -1), .11, 7, closed=True)
    return join(turned(np.stack([np.sin(a) * .85, np.cos(a) * .85], -1), "y"), hoop, moved(hoop * .86, turn=(0, 70, 0)), moved(hoop * .92, turn=(75, 0, 0)), frame(3, 3, 3, .16), box((0, -1.6, 0), (3.2, .25, 3.2)))


def beacon():
    radio = rest(solid("field_radio"), 3.4)
    return join(radio, tube([(-1.1, 1.2, -.6), (-1.1, 3.1, -.6)], .07, 6), moved(C.cyl((0, 0, 0), .1, .01), to=(-1.1, 1.3, -.6)), tube([(-1.1 + .55 * np.cos(x), 2.6 + .55 * np.sin(x), -.6) for x in np.linspace(0, 6.28, 20)], .07, 6))


def gimbal(face):
    """An antenna on its drive in the nose."""
    return join(face, cyl((0, 0, -.7), .3, 1.1), box((0, 0, -1.3), (1.1, 1.1, .6)), cyl((0, 0, -1.75), 1.25, .3), [box((s * .55, 0, -.75), (.16, .8, .8)) for s in (-1, 1)])


def array(r=1.5):
    step = .36
    spots = [(i * step, j * step) for i in range(-4, 5) for j in range(-4, 5) if np.hypot(i, j) * step < r * .86]
    return join(cyl((0, 0, 0), r, .3, sides=32), [box((x, y, .18), (step * .68, step * .68, .1)) for x, y in spots])


def half_pod(profile):
    """The far half of a radome and its cut edge, so that the antenna shows."""
    return join([shell((r0, r1), -90, 90, z0, z1, .1, 16) for (z0, r0), (z1, r1) in zip(profile, profile[1:])], [tube([(0, s * (r + .05), z) for z, r in profile], .09, 6) for s in (-1, 1)])


def search_pod(mapping):
    """A radar that looks down, in a cut-open radome: a dish on its drive, or a long flat array."""
    if mapping:
        return join(half_pod([(-2.9, .25), (-2.5, .62), (-1.9, .8), (1.9, .8), (2.5, .62), (2.9, .25)]), box((0, 1.05, 0), (.4, .4, 2.)), [panel((-.12, 0, z), 1.15, 1.15, 3, (0, -90, 0)) for z in (-1.25, 0, 1.25)], [cyl((-.15, 0, z), .3, .5) for z in (-2.05, 2.05)])
    return join(half_pod([(-2.1, .15), (-1.8, .8), (-1.1, 1.3), (0, 1.5), (1.1, 1.3), (1.8, .8), (2.1, .15)]), box((0, 1.75, 0), (.5, .4, 1.8)), moved(join(dish((0, 0, 0), 1.15), cyl((0, 0, .5), .07, .8), cyl((0, 0, .85), .2, .18)), turn=(8, -62, 0), to=(-.1, .05, .1)), cyl((.1, -.9, 0), .55, .35, "y"), cyl((.1, -.4, 0), .2, .9, "y"))


def bombsight():
    """A cockpit sight: a round screen with its crosshair, two knobs and an eyepiece hood."""
    t = np.linspace(0, 2 * np.pi, 34)[:-1]
    circle = lambda r, wire, z: tube(np.stack([r * np.cos(t), .25 + r * np.sin(t), 0 * t + z], -1), wire, 7, closed=True)
    cross = [box((x, .25, .78), (.8, .2, .14)) for x in (-.72, .72)] + [box((0, .25 + y, .78), (.2, .8, .14)) for y in (-.72, .72)]
    return join(box((0, 0, -.45), (2.9, 2.9, 1.9)), cyl((0, .2, .6), 1.3, .5, "z", 34, .87), circle(1.25, .15, .88), cross, circle(.62, .09, .8), [cyl((s * 1.08, -1.14, .6), .22, .35) for s in (-1, 1)], [box((x, -1.2, .55), (.3, .2, .12)) for x in (-.4, 0, .4)], box((0, 1.55, -.3), (1.2, .2, 1.2)), bolts([(x, y, .52) for x in (-1.25, 1.25) for y in (1.25,)], .1, .1, "z"), box((0, -1.65, -.5), (1.4, .4, 1.2)))


put("bomb_sights_1", lambda: solid("gyro"), (-26, 14), "airplane_bomb_sights_1_icon")
put("bomb_sights_2", bombsight, (-16, 8), "airplane_bomb_sights_2_icon")
put("radio_navigation_1", beacon, FRONT, "airplane_radio_navigation_1_icon")
put("radio_navigation_2", inertial, FRONT, "airplane_radio_navigation_2_icon")
put("air_ground_radar_1", partial(search_pod, False), (-58, 8), "airplane_air_ground_radar_1_icon")
put("air_ground_radar_2", partial(search_pod, True), (-62, 4), "airplane_air_ground_radar_2_icon")
put("air_air_radar_1", lambda: gimbal(join(dish((0, 0, 0), 1.55), cyl((0, 0, .6), .07, 1.1), cyl((0, 0, 1.1), .22, .2))), (-42, 12), "airplane_air_air_radar_1_icon")
put("air_air_radar_2", lambda: gimbal(array()), (-36, 12), "airplane_air_air_radar_2_icon")


def camera():
    """A camera ball in its yoke under a mount."""
    a = np.linspace(-np.pi / 2, np.pi / 2, 16)
    ball = turned(np.stack([np.sin(a) * 1.3, np.cos(a) * 1.3], -1), "x")
    lens = [cyl((.18, .08, 1.15), .78, .7, "z", 26, .8), turned([(1.05, .58), (1.25, .42), (1.32, 0)], at=(.18, .08, 0)), cyl((-.86, .5, .85), .27, .5, "z", 16, .7), cyl((-.86, -.3, .85), .22, .5, "z", 16, .7)]
    return join(ball, lens, [box((s * 1.45, .55, 0), (.28, 1.9, 1.)) for s in (-1, 1)], [cyl((s * 1.62, 0, 0), .42, .14, "x") for s in (-1, 1)], cyl((0, 1.6, 0), 1.65, .4, "y", 30), cyl((0, 1.95, 0), 1.2, .4, "y", 30))


put("recon_camera", camera, (-24, 2), "airplane_recon_camera_icon")


# --- Turrets --------------------------------------------------------------------------------------------------
def mount(r=1.5):
    """The ring in the skin of the plane that a turret turns on."""
    return join(cyl((0, -.1, 0), r * 1.18, .3, "y", 30), cyl((0, .15, 0), r, .25, "y", 30))


def light_turret():
    """An unmanned gun in a fork, with its sight beside it."""
    gun = join(box((0, 0, -.5), (.75, .8, 2.1)), cyl((0, 0, 1.), .24, 1.), turned([(1.4, .16), (3., .14), (3., .27), (3.5, .27), (3.55, .16), (3.3, 0)]), box((0, .48, -.5), (.45, .18, 1.5)))
    return join(mount(1.35), [slab([(-.8, .2), (.7, .2), (.45, 1.75), (-.4, 1.75)], .25) + [s * .62, 0, 0] for s in (-1, 1)], cyl((0, 1.35, 0), .32, 1.7, "x"), C.aimed(gun, 12) + [0, 1.35, 0], sight((-1.15, .85, .1), .75), box((1.1, 1.1, -.2), (.65, 1., 1.2)))


def heavy_turret():
    """A rotary gun under the radar dome that aims it."""
    barrels = [cyl((np.cos(a) * .3, np.sin(a) * .3, 1.9), .13, 2.6, hollow=.6, sides=9) for a in np.arange(.52, 6.8, 1.047)]
    gun = join(barrels, [cyl((0, 0, z), .48, .18) for z in (1.3, 2.7)], cyl((0, 0, .2), .58, 1.), box((0, 0, -.7), (.95, .95, 1.2)))
    return join(mount(1.4), [slab([(-1., .2), (.9, .2), (.6, 2.), (-.8, 2.)], .32) + [s * .78, 0, 0] for s in (-1, 1)], C.aimed(gun, 10) + [0, 1.2, 0], box((0, 2.1, -.2), (1.9, .25, 1.6)), turned([(2.2, .78), (3.1, .78), (3.5, .62), (3.75, .35), (3.85, 0)], "y", at=(0, 0, -.2)))


def cannon_turret():
    """A turning box of small missiles, some of them just showing."""
    w, h = .62, .62
    spots = [(x * w, y * h) for x in (-1, 0, 1) for y in (-.5, .5)]
    tubes = [join(box((x + s * w / 2, y, 1.25), (.08, h + .08, .5)), box((x, y + s * h / 2, 1.25), (w + .08, .08, .5))) for x, y in spots for s in (-1, 1)]
    tips = [turned([(.9, .19), (1.45, .19), (1.7, .13), (1.85, 0)], at=(x, y, 0), sides=14) for x, y in spots]
    pod = join(box((0, 0, -.2), (w * 3 + .1, h * 2 + .1, 2.4)), tubes, tips, [box((0, 0, z), (w * 3 + .25, h * 2 + .25, .14)) for z in (-1.2, .2)])
    return join(mount(1.45), [slab([(-.8, .2), (.8, .2), (.45, 1.9), (-.45, 1.9)], .28) + [s * 1.18, 0, 0] for s in (-1, 1)], C.aimed(pod, 20) + [0, 1.55, 0], sight((-1.75, .7, .2), .7))


for name, one, file in (("lmg", light_turret, "lmg_turret"), ("hmg", heavy_turret, "hmg_turret"), ("cannon", cannon_turret, "cannon_turret")):
    put(f"{name}_defense_turret", one, (-44, 16), f"airplane_{file}_1_icon")
    put(f"{name}_defense_turret_2x", lambda one=one: join(one() + [-1., 1.5, -1.6], one() + [1., -.3, .9]), (-44, 16), f"airplane_{file}_2_icon")

# --- Categories: the icon each one had, and the component whose drawing it gets, without the numeral ---------------
COUNTS = {"": 1, "twin_": 2, "medium_": 3, "quad_large_": 4, "large_": 6}
CATEGORIES = {f"{size}plane_engine_type": (f"airplane_{n}_engine_category_icon", f"engine_1_{n}x") for size, n in COUNTS.items()} | {
    f"{size}plane_jet_engine_type": (f"airplane_jet_engine_{n}_icon", f"jet_engine_{n}x") for size, n in COUNTS.items()} | {
    "cas_weapon": ("airplane_bomb_lock_icon", "bomb_locks"), "fighter_weapon": ("airplane_heavy_mg_4_icon", "aircraft_cannon_1_1x"), "nav_bomber_weapon": ("airplane_torpedo_icon", "torpedo_mounting_2"),
    "tac_weapon": ("airplane_medium_bomb_bay_icon", "medium_bomb_bay"), "strat_weapon": ("airplane_large_bomb_bay_icon", "large_bomb_bay"), "mine_warfare_offense": ("airplane_mines_icon", "airdropped_mines"),
    "mine_warfare_defense": ("airplane_demining_coil_icon", "demining_coil"), "plane_special_module_defense_turret": ("airplane_lmg_turret_2_icon", "lmg_defense_turret"),
    "plane_special_module_small": ("airplane_self_sealing_fueltank_icon", "fuel_tanks_small"), "plane_special_module_medium": ("airplane_self_sealing_fueltank_icon", "fuel_tanks_medium"),
    "plane_special_module_large": ("airplane_self_sealing_fueltank_icon", "fuel_tanks_large"), "lok_closed_cycle": ("jet_engine_1x", "jet_engine_axial_1x"),
    "lok_fusion_engine": ("jet_engine_1x", "lok_tokamak_jet")}  # recon_camera is a component and a category with one sprite.


# --- Drawing --------------------------------------------------------------------------------------------------
def components():
    """Every component as {name: name shown in the mod}."""
    shown = {}
    for file in [P.GAME / "localisation/english/plane_designer_l_english.yml", *sorted((P.ROOT / "localisation/english").rglob("*_l_english.yml"))]:
        shown |= dict(re.findall(r'^\s*(\w+):\d*\s*"(.*)"', file.read_text("utf-8-sig", errors="replace"), re.M))
    text = re.sub(r"#[^\n]*", "", SOURCE.read_text("utf-8-sig"))
    return {n: shown.get(n, n) for n in re.findall(r"^\t(\w+)\s*=\s*\{", text, re.M) if n != "limit"}


def original(file):
    """The icon before ours, always from the base game."""
    return Image.open(P.GAME / FOLDER / f"{file}.dds").convert("RGBA")


def make(job):
    """One icon. A category's job names the texture too, and leaves the numeral out."""
    target, name = job
    function, view, file, numeral = ICONS[name]
    old = original(CATEGORIES[target][0] if target in CATEGORIES else file)
    source = np.asarray(old)
    gold = N.signs(old, "")[0]
    if target in CATEGORIES or not numeral:
        gold = np.zeros_like(gold)
    elif isinstance(numeral, str):  # The numeral of another icon, in the same corner.
        other = original(numeral)
        sign = N.signs(other, "")[0]
        ys, xs = np.nonzero(sign)
        canvas = Image.new("RGBA", old.size)
        box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
        mask = Image.fromarray((sign * 255).astype(np.uint8)).crop(box)
        canvas.paste(other.crop(box), (old.width - 5 - mask.width, old.height - 3 - mask.height), mask)
        source = np.asarray(canvas)
        gold = source[..., 3] > 0
    w, h = old.size
    left, right = {56: (3, 53), 76: (11, 67), 70: (4, 66)}[w]
    new = np.asarray(M.draw(function(), view, (left, 3.6, right, 37 if gold.any() else h - 3.6), old.size, paint_of(name))).copy()
    new[binary_dilation(gold, iterations=1) & ~gold] = (9, 14, 20, 255)
    new[gold] = source[gold]
    result = Image.fromarray(new)
    result.save(OUTPUT / f"{target}.png")
    return target, M.fault(result)


def sheets(items):
    pages = []
    for start in range(0, len(items), 36):
        page = Image.new("RGB", (4 * 470, 9 * 132), (44, 47, 42))
        pen = ImageDraw.Draw(page)
        for i, (name, shown) in enumerate(items[start:start + 36]):
            x, y = i % 4 * 470, i // 4 * 132
            pen.rectangle([x + 2, y + 2, x + 466, y + 128], fill=(62, 66, 58))
            pen.text((x + 8, y + 5), shown, fill="white", font_size=15)
            for k, image in enumerate((original(ICONS[name][2]), Image.open(OUTPUT / f"{name}.png"))):
                big = image.resize((image.width * 2, image.height * 2), Image.LANCZOS)
                page.paste(big, (x + 8 + k * 165, y + 30), big)
                page.paste(image, (x + 385, y + 32 + k * 46), image)
        path = OUTPUT / f"review_{start // 36 + 1}.png"
        page.save(path)
        pages.append(path.name)
    return pages


def install(names):
    """names holds components and categories."""
    (P.ROOT / FOLDER).mkdir(parents=True, exist_ok=True)
    for name in names:
        Image.open(OUTPUT / f"{name}.png").save(P.ROOT / FOLDER / f"{own(name)}.dds")
    done = set()

    def point(match):
        name = match[3]
        if name not in ICONS and name not in CATEGORIES:
            return match[0]
        done.add(name)
        return f"{match[1]}{FOLDER}/{own(name)}.dds{match[4]}"

    for source, target in ((P.GAME / GAME_SPRITES, P.ROOT / GAME_SPRITES), (SPRITES, SPRITES)):
        text = source.read_bytes().decode("utf-8-sig")
        text = re.sub(r'(name\s*=\s*"GFX_(EMI|SMI)_(\w+)"\s*texture[Ff]ile\s*=\s*")[^"]+(")', point, text)
        target.write_bytes("\r\n".join(text.splitlines()).encode("utf-8") + b"\r\n")
    assert done == set(ICONS) | set(CATEGORIES), ("no sprite", (set(ICONS) | set(CATEGORIES)) - done)


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    known = components()
    assert set(known) == set(ICONS), ("no drawing", set(known) - set(ICONS), "no component", set(ICONS) - set(known))
    names = [a for a in sys.argv[1:] if a != "--install"] or list(known)
    jobs = [(n, n) for n in names] + ([(c, n) for c, (_, n) in CATEGORIES.items()] if len(names) == len(known) else [])
    with ProcessPoolExecutor(6) as pool:
        for name, why in pool.map(make, jobs):
            if why:
                print(name, why)
    if "--install" in sys.argv:
        install([target for target, _ in jobs])
    print("Drew", len(jobs), *sheets([(n, known[n]) for n in names]))


if __name__ == "__main__":
    main()
