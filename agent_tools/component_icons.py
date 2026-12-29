"""Icons for every tank designer component, in the game's blue steel and at the size of the icon each one replaces.

    python agent_tools/component_icons.py [NAME ...]    PNGs and review sheets in agent_tools/output/component_icons
    python agent_tools/component_icons.py --install     draw all of them and write the .dds files that the sprites use

One function per component below, drawn after its name in the mod. Shapes are our own, or turrets and guns of the mod's own vehicles, or the credited models of icon_models.py.
Axes: x sideways, y up, z towards the muzzle. The gold badges (numerals, crew, landcruiser, atom) come from the original icon: the game's, or the copy in model_sources/component_icons.
Needs "project_icons.py pose" for the vehicle parts. Sizes follow the rule in file_layout.md and are checked.
"""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import re
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_dilation

import module_icons as M
import project_icons as P
from blueprint_lines import box, dome, lathe, moved, tube
from icon_models import solid

OUTPUT = P.ROOT / "agent_tools/output/component_icons"
SOURCE = P.ROOT / "common/units/equipment/modules/00_tank_modules.txt"
RIGHT, SIDE, FRONT, TOP = (-48, 14), (-68, 10), (-28, 16), (-40, 38)  # Views: turn and height of the eye.
ICONS = {}
NUMERAL = dict.fromkeys(("tank_high_velocity_cannon_4", "tank_anti_air_cannon_4"), "gfx/interface/equipmentdesigner/naval/modules/icons/radar_icn_4.dds")  # Badge from another of the game's icons.
SHARED = ("NOR_tank_rikstanken_armor", "NOR_rikstanken_turret")  # No technology unlocks them, and their sprites use the file of another component.
ATOMIC = ("tank_repurposed_naval_reactor", "tank_modular_vehicle_reactor", "tank_liquid_metal_reactor", "tank_gas_core_reactor", "tank_compact_fusion_core")  # Their sign has a black ground.


def icon(*names, view=RIGHT):
    def keep(function):
        for name in names:
            ICONS[name] = (function, view)
        return function
    return keep


def join(*shapes):
    flat = []
    for s in shapes:
        flat += s if isinstance(s, list) else [s]
    return np.concatenate(flat)


# --- Shapes ---------------------------------------------------------------------------------------------------
def cyl(at, radius, length, axis="z", sides=24, hollow=0.):
    """A cylinder round its middle, open at the front if hollow is a share of the radius."""
    a, b, r = -length / 2, length / 2, radius
    end = [(b, r), (b, r * hollow), (b - min(length * .6, r * 2), r * hollow), (b - min(length * .6, r * 2), 0)] if hollow else [(b, r), (b, 0)]
    return lathe([(a, 0), (a, r), *end], sides, axis=axis) + np.array(at, float)


def turned(profile, axis="z", at=(0, 0, 0), sides=28):
    return lathe(profile, sides, axis=axis) + np.array(at, float)


def bolts(points, radius=.08, thick=.08, axis="y"):
    return [cyl(p, radius, thick, axis, 8) for p in points]


def spring(radius, height, turns, wire):
    t = np.linspace(0, turns * 2 * np.pi, int(turns * 14))
    return tube(np.stack([radius * np.cos(t), t / t[-1] * height, radius * np.sin(t)], -1), wire, 7)


def slab(outline, thick, axis="x"):
    """A flat convex shape. The outline is (z, y) for axis x, (x, y) for axis z and (x, z) for axis y."""
    p = np.array(outline, float)
    a, b = (np.insert(p, 1, s * thick / 2, axis=1) for s in (1, -1))
    fan = [np.stack([s[0], s[i], s[i + 1]]) for s in (a, b) for i in range(1, len(p) - 1)]
    for i in range(len(p)):
        j = (i + 1) % len(p)
        fan += [np.stack([a[i], a[j], b[j]]), np.stack([a[i], b[j], b[i]])]
    tri = np.array(fan)  # Columns: first, thickness, second.
    return {"y": tri, "x": tri[..., [1, 2, 0]], "z": tri[..., [0, 2, 1]]}[axis]


def wheel(at, radius=1., width=.5):
    return join(turned([(-width / 2, 0), (-width / 2, radius * .55), (-width * .3, radius * .72), (-width / 2, radius * .78), (-width / 2, radius), (width / 2, radius),
                        (width / 2, radius * .78), (width * .25, radius * .72), (width * .25, radius * .3), (width / 2, radius * .24), (width / 2, 0)], "x", at))


def gun(length, radius, brake=None, evac=None, sleeve=False, breech=1., recoil=1):
    """A tank gun from its breech at z = 0. evac: place of the fume extractor as a share of the length."""
    r = radius
    line = [(0, 0), (0, r * 1.7), (length * .16, r * 1.6), (length * .18, r * 1.2)]
    if evac:
        z = length * evac
        line += [(z - r * 3.2, r * 1.12), (z - r * 2.4, r * 1.75), (z + r * 2.4, r * 1.75), (z + r * 3.2, r * 1.05)]
    if sleeve:
        for s in (.36, .56, .76, .9):
            if not evac or abs(s - evac) > .1:
                line += [(length * s, r * 1.12), (length * s, r * 1.32), (length * s + r * .5, r * 1.32), (length * s + r * .5, r * 1.1)]
    line = sorted(line[:4], key=lambda p: p[0]) + sorted(line[4:], key=lambda p: p[0])
    line += [(length, r), (length, r * .62), (length - r * 2, r * .62), (length - r * 2, 0)]
    b = r * 1.55 * breech
    parts = [turned(line), box((0, 0, -b * .9), (b * 2, b * 2.1, b * 2.4)), box((0, 0, -b * 2.3), (b * 1.1, b * 1.4, b * .7))]
    if recoil:
        parts += [cyl((s * r * 1.5, -r * 1.9 if recoil == 1 else r * 1.9, length * .12), r * .62, length * .34) for s in (-1, 1)]
    if brake == "double":
        parts += [turned([(length - r * 4.6, r), (length - r * 4.4, r * 1.9), (length - r * 3, r * 1.9), (length - r * 2.8, r * 1.1), (length - r * 2, r * 1.1),
                          (length - r * 1.8, r * 1.9), (length - r * .3, r * 1.9), (length, r * 1.5), (length, r * .7)])]
    if brake == "slots":
        for k in range(4):
            z = length - r * (1 + 1.5 * k)
            parts.append(turned([(z - r * .45, r), (z - r * .45, r * 1.6), (z + r * .45, r * 1.6), (z + r * .45, r)]))
    if brake == "wide":
        parts += [box((0, 0, length - r * 1.6), (r * 4.4, r * 2, r * 1.1)), box((0, 0, length - r * 3.6), (r * 4.4, r * 2, r * 1.1))]
    return join(parts)


def dart(length, radius):
    """A fin-stabilised penetrator."""
    parts = [turned([(0, 0), (0, radius), (length * .85, radius), (length, 0)], sides=14)]
    for a in range(4):
        parts.append(moved(slab([(0, 0), (length * .16, 0), (0, radius * 4.4)], radius * .4), turn=(0, 0, 45 + 90 * a)))
    return join(parts)


def shell(length, radius, axis="z"):
    s = turned([(0, 0), (0, radius * 1.08), (length * .05, radius * 1.08), (length * .05, radius), (length * .55, radius), (length * .62, radius * .86),
                (length * .78, radius * .8), (length * .9, radius * .5), (length, 0)], sides=20)
    return s if axis == "z" else s[..., [0, 2, 1]]


def missile(length, radius):
    parts = [turned([(0, 0), (0, radius * .8), (length * .04, radius), (length * .82, radius), (length * .93, radius * .6), (length, 0)], sides=18)]
    for z, h in ((0, 2.3), (length * .55, 1.9)):
        for a in range(4):
            parts.append(moved(slab([(z, radius * .8), (z + length * .14, radius * .8), (z + length * .05, radius * h), (z, radius * h)], radius * .22), turn=(0, 0, 45 + 90 * a)))
    return join(parts)


def turret(half, height, back, front, nose=.45, hatches=1, barrel=0., thick=.16, lean=.72, at=0., extra=()):
    """A faceted turret: half width, height, length behind and ahead of the ring, and one hatch for each man."""
    low = [(-half * .8, -back), (half * .8, -back), (half, -back * .3), (half, front * .35), (half * nose, front), (-half * nose, front), (-half, front * .35), (-half, -back * .3)]
    rows = [[(x * k, y, z * kz) for x, z in low] for y, k, kz in ((0, .9, .92), (height * .35, 1, 1), (height, lean, lean + .06))]
    rows.append([(0, height, -back * .1)] * 8)
    parts = [P.B.grid(rows, close_v=True), cyl((0, -.1, 0), half * .78, .3, "y")]
    spots = {1: [(0, -.2)], 2: [(-.36, -.25), (.36, -.25)], 3: [(-.38, .05), (.38, .05), (0, -.55)], 4: [(-.38, .15), (.38, .15), (-.38, -.55), (.38, -.55)]}[hatches]
    for x, z in spots:
        parts += [cyl((x * half, height + .06, z * back), half * .21, .16, "y", 16), cyl((x * half, height + .16, z * back), half * .14, .08, "y", 12)]
    if barrel:
        parts += [moved(gun(barrel, thick, evac=.55, breech=.6, recoil=0), to=(0, height * .48, front * .9)), box((0, height * .48, front * .95), (thick * 5, height * .6, .4))]
    return join(parts, list(extra))


def screen(at, w, h, turn=(0, 0, 0)):
    """A display: a frame with a sunk pane and lines on it."""
    f = min(w, h) * .09
    parts = [box((0, 0, -.12), (w, h, .12)), box((0, h / 2 - f / 2, 0), (w, f, .2)), box((0, -h / 2 + f / 2, 0), (w, f, .2)), box((w / 2 - f / 2, 0, 0), (f, h, .2)), box((-w / 2 + f / 2, 0, 0), (f, h, .2))]
    return moved(join(parts), turn=turn, to=at)


def rack(units, w=3.2, h=.75, depth=1.8):
    """Radio units over each other, each with knobs and a display."""
    parts = [box((s * (w / 2 + .1), units * h / 2, 0), (.14, units * h + .3, depth)) for s in (-1, 1)]
    for k in range(units):
        y = h * (k + .5)
        parts += [box((0, y, 0), (w, h * .9, depth * .96)), box((-w * .18, y + .05, depth / 2), (w * .4, h * .46, .1))]
        parts += [cyl((w * x, y, depth / 2 + .08), h * .17, .2, "z", 14) for x in (.13, .28, .41)] + [cyl((-w * .44, y, depth / 2 + .08), h * .1, .16, "z", 10)]
    return join(parts)


def sight(at=(0, 0, 0), k=1.):
    """A stabilised electro-optical head."""
    return moved(join(cyl((0, .15, 0), .5, .3, "y"), box((0, .75, 0), (1.1, .95, .95)), cyl((.24, .82, .5), .24, .2, "z", 18, .7), cyl((-.27, .72, .5), .15, .2, "z", 14, .7)), k, to=at)


def dish(at, radius, turn=(0, 0, 0)):
    return moved(turned([(0, 0), (.05, radius * .5), (radius * .32, radius), (radius * .4, radius), (radius * .12, radius * .45), (radius * .08, 0)]), turn=turn, to=at)


def panel(at, w, h, n=4, turn=(0, 0, 0)):
    """A phased-array face."""
    parts = [box((0, 0, 0), (w, h, .25))]
    parts += [box((w * ((i + .5) / n - .5), h * ((j + .5) / n - .5), .16), (w / n * .72, h / n * .72, .08)) for i in range(n) for j in range(n)]
    return moved(join(parts), turn=turn, to=at)


def pedestal(height=1., radius=.8):
    return join(cyl((0, .12, 0), radius, .24, "y"), turned([(.2, radius * .7), (height, radius * .5), (height, 0)], "y"))


def machinegun(at=(0, 0, 0), k=1., ammo=True):
    parts = [box((0, 0, -.3), (.42, .5, 1.7)), cyl((0, .04, 1.1), .15, 1.2), cyl((0, .04, 2.3), .075, 1.6), cyl((0, .04, 3.1), .12, .22, hollow=.5), box((0, -.1, -1.35), (.16, .3, .5))]
    parts += [turned([(z, .15), (z, .19), (z + .08, .19), (z + .08, .15)]) for z in (.7, 1.0, 1.3, 1.6)]
    if ammo:
        parts += [box((-.55, -.15, .1), (.5, .7, .8)), box((-.3, .2, .1), (.3, .1, .5))]
    return moved(join(parts), k, to=at)


def chaingun(length, radius, feeds=1, brake=False):
    parts = [box((0, 0, -.9), (.85, .85, 2.1)), cyl((0, 0, .6), radius * 1.9, 1.2), turned([(1, radius * 1.4), (length, radius), (length, radius * .5), (length - .2, 0)]), cyl((0, -.35, .2), .13, 1.8)]
    for s in (-1, 1)[:feeds]:
        parts += [tube([(s * .4, .1, -.7), (s * .8, .35, -.7), (s * 1.15, .1, -.75), (s * 1.3, -.6, -.8)], .2, 8), box((s * 1.35, -.9, -.8), (.75, .7, 1.2))]
    if brake:
        parts += [turned([(length - .7, radius), (length - .7, radius * 2), (length - .1, radius * 2), (length, radius * 1.4)])]
    return join(parts)


def vee(cylinders, w=1., long=None):
    """A V engine with its fan towards the viewer."""
    n = long or cylinders * .72
    parts = [box((0, .1, 0), (1.3 * w, 1.1, n)), box((0, -.6, 0), (.9 * w, .45, n * .9))]
    for s in (-1, 1):
        bank = [box((0, .55, 0), (.75, .95, n * .96)), box((0, 1.12, 0), (.62, .22, n * .9))]
        bank += [cyl((s * -.52, .55, n * ((k + .5) / cylinders - .5)), .16, .5, "x", 10) for k in range(cylinders)]
        parts.append(moved(join(bank), turn=(0, 0, -s * 38), to=(s * .42 * w, .35, 0)))
    parts += [cyl((0, .15, n / 2 + .12), .5, .2), cyl((0, .95, n / 2 + .1), .28, .2), cyl((.5, -.25, n / 2 + .1), .2, .2), tube([(0, 1.15, -n * .42), (0, 1.15, n * .42)], .2, 10)]
    return join(parts)


def snail(at, k=1., turn=(0, 0, 0)):
    """A turbocharger."""
    t = np.linspace(0, 1.75 * np.pi, 22)
    path = np.stack([np.cos(t) * .5, np.sin(t) * .5, 0 * t], -1)
    return moved(join(tube(path, .24, 10), cyl((0, 0, .2), .34, .5, hollow=.75), tube([path[-1], path[-1] + [.2, .8, 0]], .22, 10)), k, turn, at)


def frame(w, h, d, bar=.1):
    parts = [box((x * w / 2, 0, z * d / 2), (bar, h, bar)) for x in (-1, 1) for z in (-1, 1)]
    parts += [box((0, y * h / 2, z * d / 2), (w, bar, bar)) for y in (-1, 1) for z in (-1, 1)] + [box((x * w / 2, y * h / 2, 0), (bar, bar, d)) for x in (-1, 1) for y in (-1, 1)]
    return join(parts)


def part(name, *bones):
    """A turret or gun of one of our vehicles, muzzle towards +z and standing at the origin."""
    tri = P.model(name, only=bones)
    middle = (tri.min((0, 1)) + tri.max((0, 1))) / 2
    if P.model(name, only=bones[-1:])[..., 2].mean() < P.model(name, only=bones[:1])[..., 2].mean():
        tri = tri * [-1, 1, -1]
        middle = middle * [-1, 1, -1]
    return tri - [middle[0], tri[..., 1].min(), 0]


# --- Engines --------------------------------------------------------------------------------------------------
@icon("tank_gasoline_engine", view=FRONT)
def _():
    return join(vee(3, 1.1), snail((-1.1, .1, 1.2), .8), box((0, -.95, 0), (2.4, .18, 2.4)))


@icon("tank_diesel_engine")
def _():
    return join(vee(6, 1.), snail((1.05, .2, 1.7), 1.), snail((1.05, .2, -.6), 1.))


@icon("tank_petrol_electric_engine")
def _():
    motor = [turned([(-1.3, 0), (-1.3, .8), (-1.1, 1), (1.1, 1), (1.3, .8), (1.3, .35), (1.8, .35), (1.8, 0)], at=(0, 0, 1.6))]
    motor += [moved(box((0, 1.06, 1.6), (.09, .2, 2)), turn=(0, 0, a)) for a in range(0, 360, 24)]
    return join(motor, moved(vee(3), .95, to=(0, .05, -1.4)), box((0, 1.35, 1.6), (.9, .5, 1)), tube([(.3, 1.4, 1), (.6, 1.7, 0), (.4, 1.3, -.8)], .1, 8), tube([(-.3, 1.4, 1), (-.1, 1.9, 0), (0, 1.3, -.8)], .1, 8))


@icon("tank_gas_turbine_engine")
def _():
    body = turned([(-2.6, .75), (-2.4, 1), (-1.5, 1), (-1.2, .72), (.2, .72), (.4, 1.05), (1.4, 1.15), (2.2, 1.15), (2.3, 1), (1.8, .9), (1.8, 0)])
    blades = [moved(box((0, .62, 1.9), (.07, .6, .3)), turn=(0, 0, a)) for a in range(0, 360, 24)]
    return join(body, blades, turned([(1.7, .32), (2.1, .28), (2.5, 0)]), box((0, 1.05, -.5), (.8, .5, 1.3)), tube([(.7, -.4, -2), (.95, -.5, -.5), (.95, -.4, 1.2)], .11, 8),
                [turned([(z, .7), (z, .84), (z + .1, .84), (z + .1, .7)]) for z in (-.9, -.3, .1)])


# --- Reactors -------------------------------------------------------------------------------------------------
@icon("tank_repurposed_naval_reactor", view=FRONT)
def _():
    vessel = [cyl((0, 1.3, 0), 1, 2.6, "y"), dome((0, 2.6, 0), 1, .7), turned([(2.45, 1), (2.45, 1.2), (2.7, 1.2), (2.7, 1)], "y")]
    vessel += [cyl((np.cos(a) * .5, 3.5, np.sin(a) * .5), .09, .9, "y", 8) for a in np.arange(0, 6.2, 1.05)]
    loops = [j for s in (-1, 1) for j in (cyl((s * 2.1, 1.7, 0), .6, 2.6, "y"), dome((s * 2.1, 3, 0), .6, .4), tube([(s * .9, 1.8, .3), (s * 1.6, 1.8, .3)], .24, 10), tube([(s * .9, .5, .3), (s * 2.1, .1, .3)], .2, 10))]
    return join(vessel, loops, box((0, -.1, 0), (5.6, .25, 2.4)))


@icon("tank_modular_vehicle_reactor")
def _():
    core = [cyl((0, 0, 0), .8, 2.6), turned([(1.3, .95), (1.55, .95), (1.75, .5), (1.75, 0)]), turned([(-1.3, .95), (-1.55, .95), (-1.75, .5)])]
    core += [turned([(z, .8), (z, 1), (z + .14, 1), (z + .14, .8)]) for z in (-.9, -.3, .3, .9)]
    return join(core, frame(2.6, 2.5, 3.6, .2), box((0, -1.1, 0), (2.4, .2, 3.5)))


@icon("tank_liquid_metal_reactor", view=FRONT)
def _():
    t = np.linspace(0, 8 * np.pi, 90)
    coil = tube(np.stack([1.28 * np.cos(t), .1 + t / t[-1] * 2.2, 1.28 * np.sin(t)], -1), .13, 7)
    return join(cyl((0, 1.2, 0), 1.05, 2.6, "y"), dome((0, 2.5, 0), 1.05, .5), coil, cyl((0, 3.15, 0), .3, .5, "y"), tube([(0, 3.2, 0), (1.9, 3.2, 0), (1.9, .2, 0)], .17, 10), cyl((1.9, .4, 0), .45, .8, "y"),
                box((.4, -.2, 0), (3.8, .2, 2.4)))


@icon("tank_gas_core_reactor", view=FRONT)
def _():
    a = np.linspace(-np.pi / 2, np.pi / 2, 14)
    ball = turned(np.stack([np.sin(a) * 1.25, np.cos(a) * 1.25], -1), "y")
    ports = [moved(turned([(1.1, .42), (1.7, .42), (1.7, .55), (1.85, .55), (1.85, .3), (1.5, .3), (1.5, 0)]), turn=t) for t in ((0, 0, 0), (0, 90, 0), (0, -90, 0), (90, 0, 0), (-90, 0, 0))]
    return join(ball, ports, moved(turned([(-.1, 1.3), (-.1, 1.42), (.1, 1.42), (.1, 1.3)], "y"), turn=(0, 0, 0)), frame(3.3, 3.3, 3.3, .13))


@icon("tank_compact_fusion_core", view=(-30, 28))
def _():
    t = np.linspace(0, 2 * np.pi, 40)[:-1]
    ring = tube(np.stack([1.6 * np.cos(t), 0 * t, 1.6 * np.sin(t)], -1), .55, 16, closed=True)
    u = np.linspace(0, 2 * np.pi, 20)[:-1]
    coils = [moved(tube(np.stack([1.6 + .78 * np.cos(u), .78 * np.sin(u), 0 * u], -1), .13, 6, closed=True), turn=(0, a, 0)) for a in range(0, 360, 36)]
    return join(ring, coils, cyl((0, 0, 0), .5, 2.1, "y"), cyl((0, -1.05, 0), 2.3, .2, "y"))


# --- Armor ----------------------------------------------------------------------------------------------------
def leaning(shape):
    return moved(shape, turn=(-22, 0, 0))


@icon("tank_riveted_armor", view=FRONT)
def _():
    edge = [(x, y, .3) for x in np.linspace(-1.75, 1.75, 6) for y in (-1.05, 0, 1.05)]
    return leaning(join(box((0, 0, 0), (4, 2.6, .4)), box((0, 0, .2), (.12, 2.6, .14)), box((-1, .5, .2), (1.9, .1, .1)), bolts(edge, .13, .16, "z")))


@icon("tank_cast_armor", view=FRONT)
def _():
    a = np.linspace(-.95, .95, 16)
    rows = [np.stack([np.sin(a) * w, np.full(16, y), np.cos(a) * d], -1) for y, w, d in ((-1.3, 2.3, 1.6), (-.5, 2.5, 1.9), (.4, 2.3, 1.7), (1.1, 1.8, 1.1), (1.35, 1.5, .6))]
    inner = [r * [.86, 1, .72] for r in rows]
    return join(P.B.grid(rows), P.B.grid(inner), P.B.grid([rows[-1], inner[-1]]), P.B.grid([rows[0], inner[0]]))


@icon("tank_welded_armor", view=(-52, 16))
def _():
    layers = [box((0, 0, z), (2.9, 2.6, t)) for z, t in ((1.5, .22), (.75, .45), (-.2, .3), (-1, .22))]
    tiles = [box((x, y, .78), (.62, .54, .56)) for x in (-1, -.33, .33, 1) for y in (-.93, -.31, .31, .93)]
    return join(layers, tiles, [cyl((x, y, .25), .07, 2.9, sides=8) for x in (-1.3, 1.3) for y in (-1.15, 1.15)])


@icon("NOR_tank_rikstanken_armor", view=FRONT)
def _():
    sheets = [moved(box((0, 0, 0), s), turn=(0, 0, a), to=p) for s, a, p in (((2.2, 1.7, .14), 6, (-.9, .4, 0)), ((2, 1.5, .14), -9, (1, .5, .16)), ((2.6, 1.2, .14), 4, (.2, -.7, .3)), ((.9, .8, .14), 24, (-1.2, -.6, .45)))]
    return leaning(join(sheets, bolts([(-1.7, .9, .12), (-.2, .9, .3), (1.6, .9, .3), (1.7, 0, .3), (-.8, -.5, .42), (1.3, -1, .42), (-1.4, -.4, .56), (-1, -.8, .56)], .11, .14, "z")))


# --- Running gear ---------------------------------------------------------------------------------------------
@icon("tank_torsion_bar_suspension", view=(-40, 24))
def _():
    parts = []
    for z in (-1.2, 1.2):
        parts += [cyl((-1.2, 0, z), .2, 4.4, "x"), cyl((-3.2, 0, z), .42, .5, "x"), cyl((.9, 0, z), .4, .5, "x"), moved(box((0, -.45, .5), (.32, .4, 1.5)), turn=(38, 0, 0), to=(1.2, 0, z)), wheel((1.8, -.95, z + 1), .85, .55)]
    return join(parts, box((-3.4, 0, 0), (.25, 1.1, 4)))


@icon("tank_christie_suspension", view=(-58, 12))
def _():
    strut = moved(join(cyl((0, 1.9, 0), .42, 1.7, "y"), cyl((0, .7, 0), .2, 1.5, "y"), dome((0, 2.75, 0), .42, .3), cyl((0, 1.15, 0), .5, .2, "y")), turn=(-24, 0, 0), to=(.55, -.2, .5))
    ball = np.linspace(-np.pi / 2, np.pi / 2, 9)
    return join(wheel((1.1, -.4, 1.1), 1.15, .6), moved(box((0, 0, 0), (.35, .5, 2.6)), turn=(-14, 0, 0), to=(.4, -.2, .1)), cyl((.3, .1, -1.2), .5, .7, "x"), strut,
                turned(np.stack([np.sin(ball) * .55, np.cos(ball) * .55], -1), "y", (.3, 2.3, -1)), tube([(.3, 2.3, -1), (.4, 2.9, -.6), (.5, 2.5, -.2)], .09, 7))


@icon("tank_bogie_suspension", view=(-60, 12))
def _():
    return join(wheel((.7, 0, 1.25), 1, .6), wheel((.7, 0, -1.25), 1, .6), moved(box((0, 0, 0), (.3, .4, 1.7)), turn=(24, 0, 0), to=(.2, .45, .65)), moved(box((0, 0, 0), (.3, .4, 1.7)), turn=(-24, 0, 0), to=(.2, .45, -.65)),
                cyl((.2, .85, 0), .4, .6, "x"), [spring(.36, 1.1, 4, .1) + [.2, 1, z] for z in (-.75, .75)], box((.2, 2.2, 0), (.9, .25, 2.9)))


@icon("tank_interleaved_suspension", view=(-54, 14))
def _():
    arm = slab([(-1.5, .75), (-.9, 1.05), (1.2, -.3), (1.5, -.9), (.9, -1.1), (-1.7, .1)], .75)
    return join(arm, cyl((0, .45, -1.1), .8, .95, "x"), cyl((.5, .45, -1.1), .5, .3, "x"), wheel((1.05, -.7, 1.1), 1.1, .6), box((-.6, .5, -1.1), (.3, 2, 2)), tube([(.2, 1.2, -1.3), (.1, 1.7, -.6), (-.5, 1.4, -.4)], .1, 8), box((.1, .55, .25), (.8, .25, .7)))


@icon("tank_wheeled_suspension", view=(-50, 24))
def _():
    parts = [box((0, 0, 0), (.6, .3, 7.4))]
    for z in (-3, -1, 1, 3):
        parts += [cyl((0, 0, z), .13, 2.8, "x"), cyl((0, 0, z), .34, .5, "x"), wheel((1.35, 0, z), .92, .55), wheel((-1.35, 0, z), .92, .55)]
    return join(parts)


@icon("tank_half_track_suspension", view=(-60, 14))
def _():
    ends, t = [], np.linspace(-np.pi / 2, np.pi / 2, 10)
    path = np.concatenate([np.stack([np.sin(t), 2.6 + np.cos(t)], -1)[::-1], np.stack([-np.sin(t), -2.6 - np.cos(t)], -1)[::-1]])  # (y, z)
    rows = [[(x, y * k, z * 1.0 if k == 1 else np.sign(z) * (abs(z) - .16)) for y, z in path] for x, k in ((-.6, 1), (.6, 1), (.6, .84), (-.6, .84))]
    parts = [P.B.grid(rows + rows[:1], close_v=True)]
    for z in np.arange(-2.6, 2.7, .52):
        parts += [box((0, s * 1.05, z), (1.3, .14, .2)) for s in (-1, 1)]
    return join(parts, wheel((.25, 0, 2.6), .82, .7), wheel((.25, 0, -2.6), .82, .7), [wheel((.25, -.35, z), .5, .6) for z in (-1.4, -.47, .47, 1.4)])


@icon("tank_legged_locomotion", view=(-38, 12))
def _():
    return M.legs()


# --- Turrets --------------------------------------------------------------------------------------------------
@icon("tank_light_one_man_tank_turret")
def _():
    return turret(1.1, .9, 1.1, 1.2, .5, 1, 1.7, .1)


@icon("tank_light_two_man_tank_turret")
def _():
    return turret(1.35, .95, 1.5, 1.4, .6, 2, 2., .11, extra=[box((-1.55, .55, .1), (.45, .6, 1.5)), sight((.5, .95, .5), .45)])


@icon("tank_light_three_man_tank_turret")
def _():
    return turret(1.5, 1.05, 1.9, 1.5, .5, 3, 2.2, .13, extra=[sight((-.55, 1.05, .8), .5)] + [cyl((s * 1.5, .75, .7 + .3 * k), .1, .4, "z", 10) for s in (-1, 1) for k in range(3)])


@icon("tank_medium_one_man_tank_turret")
def _():
    return turret(1.25, 1., 1.3, 1.6, .4, 1, 3., .17, extra=[sight((.55, 1, .4), .45)])


@icon("tank_medium_two_man_tank_turret")
def _():
    return turret(1.6, .95, 2.3, 1.7, .55, 2, 3., .19, extra=[box((0, .5, -2.5), (2.2, .6, .5)), sight((.6, .95, .6), .5)])


@icon("tank_medium_three_man_tank_turret")
def _():
    return part("medium_tank", "turret", "gun")


@icon("tank_heavy_two_man_tank_turret")
def _():
    return turret(1.9, 1.15, 2.2, 1.8, .7, 2, 3., .25, lean=.8, extra=[box((s * 2, .6, .2), (.3, .8, 2.2)) for s in (-1, 1)])


@icon("tank_heavy_three_man_tank_turret")
def _():
    return part("heavy_tank", "turret", "gun")


@icon("tank_super_heavy_three_man_tank_turret")
def _():
    twin = [moved(gun(3.4, .2, evac=.5, breech=.5, recoil=0), to=(x, .7, 1.7)) for x in (-.45, .45)]
    return turret(2.1, 1.35, 2.2, 1.9, .7, 3, lean=.82, extra=twin + [box((0, .7, 1.8), (1.7, .8, .4))])


@icon("tank_super_heavy_four_man_tank_turret")
def _():
    return turret(2.4, 1.4, 2.9, 2., .72, 4, 3.8, .32, lean=.84, extra=[box((s * 2.45, .7, -.2), (.35, .9, 3)) for s in (-1, 1)])


@icon("tank_modern_tank_turret")
def _():
    return part("atomic_tank", "Turret", "Gun")


def casemate(half, height, length, barrel, r):
    rows = [[(-half * k, y, -length), (half * k, y, -length), (half * k * .92, y, f), (-half * k * .92, y, f)] for y, k, f in ((0, 1, length), (height, .72, length * .35))]
    body = [P.B.grid(rows + [[(0, height, 0)] * 4], close_v=True), box((0, -.1, 0), (half * 2.3, .2, length * 2.3))]
    return join(body, dome((0, height * .5, length * .62), height * .42, height * .3), moved(gun(barrel, r, "double", breech=.5, recoil=0), to=(0, height * .5, length * .6)), cyl((-half * .3, height, -length * .4), half * .2, .2, "y"), sight((half * .35, height, -length * .1), half * .28))


def compartment(name, drop, low, high, back, side=9.):
    """The fighting compartment and gun of a tank destroyer, trimmed to a box: no running gear, aerials or engine deck."""
    tri = solid(name, drop)
    tri = tri[(tri[..., 1].max(1) > low) & (tri[..., 1].max(1) < high) & (tri[..., 2].max(1) > back) & (np.abs(tri[..., 0]).min(1) < side)]
    return np.clip(tri, (-side, low, back), (side, high, 9))


@icon("tank_light_fixed_superstructure_turret", view=(-42, 18))
def _():
    return compartment("hetzer", ("Tracks", "Wheels"), .45, 1.5, -.75)


@icon("tank_medium_fixed_superstructure_turret", view=(-42, 18))
def _():
    return compartment("stug_iv", ("track_", "chassis", "dop", "Object578"), .6, 1.52, -.9, .75)


@icon("tank_heavy_fixed_superstructure_turret", view=(-42, 18))
def _():
    return compartment("su_100", (), .5, 1.08, -.7)


@icon("NOR_rikstanken_turret", view=FRONT)
def _():
    return join(cyl((0, .1, 0), 1.2, .25, "y"), moved(box((0, .8, 0), (2.1, 1.2, 1.9)), turn=(0, 0, 3)), moved(box((.3, .9, 1), (1.3, .9, .12)), turn=(0, 0, -8)), moved(box((-.3, 1.5, 0), (1.8, .1, 1.7)), turn=(0, 8, 6)),
                cyl((-.2, .8, 1.6), .16, 1.6, hollow=.6), bolts([(-.2, 1.25, 1.1), (.8, .55, 1.1), (.8, 1.15, 1.1), (-.85, .4, 1)], .09, .16, "z"), tube([(.8, 1.4, -.6), (.9, 2.1, -.7), (.7, 2.6, -.6)], .05, 6))


# --- Guns -----------------------------------------------------------------------------------------------------
def aimed(shape, degrees=12):
    return moved(shape, turn=(-degrees, 0, 0))


def with_round(weapon, ammo, at):
    """The round lies below the breech, clear of the numeral, so guns of one family can be told apart."""
    low = weapon[..., 1].min() - np.ptp(ammo[..., 1]) * .5 - .12
    return join(aimed(weapon), aimed(moved(ammo, 1.25, to=(0, low - .1, weapon[..., 2].min()))))


@icon("tank_heavy_machine_gun", view=SIDE)
def _():
    return aimed(join(machinegun(), box((0, -.5, -.2), (.5, .4, .8)), cyl((0, -.85, -.2), .22, .5, "y")), 8)


@icon("tank_auto_cannon", view=SIDE)
def _():
    return aimed(chaingun(4.2, .13, 1))


@icon("tank_auto_cannon_2", view=SIDE)
def _():
    return aimed(chaingun(4.4, .17, 2, True))


@icon("tank_small_cannon", view=SIDE)
def _():
    return with_round(gun(4.6, .15, "slots", breech=1.5), shell(1.1, .15), (0, -.95, 2.3))


@icon("tank_small_cannon_2", view=SIDE)
def _():
    return with_round(gun(5, .2, "slots", sleeve=True, breech=1.4), shell(1.5, .22), (0, -1.15, 2.3))


@icon("tank_close_support_gun", view=SIDE)
def _():
    return with_round(gun(3.2, .24, "wide", breech=1.3), shell(1.2, .28), (0, -1.15, 1.5))


@icon("tank_medium_cannon", view=SIDE)
def _():
    return aimed(gun(5.4, .22, "double", .6))


@icon("tank_medium_cannon_2", view=SIDE)
def _():
    return aimed(gun(5.8, .26, None, .6, True))


@icon("tank_medium_howitzer")
def _():
    return aimed(join([moved(gun(3.2, .24, breech=.9, recoil=0), to=(x, 0, 0)) for x in (-.42, .42)], box((0, 0, .5), (1.9, .9, .5)), box((0, -.7, -.4), (1.5, .4, 1.6))), 34)


@icon("tank_medium_howitzer_2", view=SIDE)
def _():
    return aimed(gun(4, .33, "double", .5, breech=.9), 26)


@icon("tank_high_velocity_cannon", view=SIDE)
def _():
    return with_round(gun(6, .19, "double", .55), dart(1.9, .08), (0, -1, 2.8))


@icon("tank_high_velocity_cannon_2", view=SIDE)
def _():
    return with_round(gun(7, .21, None, .55, True), dart(2.4, .09), (0, -1.1, 3))


@icon("tank_high_velocity_cannon_3", view=SIDE)
def _():
    return with_round(gun(7.2, .27, None, .62, True, 1.1), dart(2.9, .12), (0, -1.4, 2.8))


@icon("tank_high_velocity_cannon_4", view=SIDE)
def _():
    return aimed(part("em_howitzer", "Gun", "Gun"), 0)


@icon("tank_heavy_cannon", view=SIDE)
def _():
    return with_round(gun(5.6, .28, None, .6, breech=1.15), shell(1.7, .27), (0, -1.45, 2.3))


@icon("tank_heavy_cannon_2", view=SIDE)
def _():
    return with_round(gun(5.2, .33, None, .62, breech=1.1), missile(2.6, .22), (0, -1.65, 1.8))


@icon("tank_heavy_cannon_3", view=SIDE)
def _():
    return with_round(gun(4.4, .42, None, .6, breech=1.05), missile(2.9, .3), (0, -2, 1.1))


@icon("tank_heavy_howitzer")
def _():
    shield = slab([(-1.5, -.8), (1.5, -.8), (1.3, 1.1), (-1.3, 1.1)], .15, "z") + [0, 0, .7]
    return aimed(join(gun(4.2, .36, "wide", breech=1.), shield, [box((s * .75, -.6, 0), (.3, .9, 1.2)) for s in (-1, 1)]), 26)


@icon("tank_super_heavy_cannon", view=SIDE)
def _():
    bank = [cyl((x, 1., -.4 - .55 * k), .22, .9, "y", 14) for x in (-.4, .4) for k in range(3)]
    return aimed(join(gun(5.4, .4, None, .6, True, 1.), bank, [tube([(x, 1.5, -.6), (x, 1.7, .2), (x * .6, .6, .9)], .1, 7) for x in (-.4, .4)], [turned([(z, .4), (z, .7), (z + .25, .7), (z + .25, .4)]) for z in (1.4, 1.9, 2.4)]))


# --- Air defence ----------------------------------------------------------------------------------------------
@icon("tank_anti_air_cannon")
def _():
    twin = [moved(chaingun(3.4, .11, 0, True), to=(x, 0, 0)) for x in (-.75, .75)]
    return join(aimed(join(twin, box((0, 0, -.6), (1.2, .5, .6))), 30), sight((0, .55, -.7), .75), pedestal(.6, 1.) + [0, -1.5, -.4], box((0, -.65, -.5), (1.2, .9, 1)))


@icon("tank_anti_air_cannon_2")
def _():
    return join(aimed(gun(4., .17, "slots", breech=1.9, recoil=2), 32), box((0, -.5, -.3), (1.3, 1, 1.5)), pedestal(.5, 1.1) + [0, -1.5, -.3], dish((-1.35, .5, .1), .8, (-10, 0, 0)), box((-.95, .3, -.1), (.8, .25, .3)))


@icon("tank_anti_air_cannon_3")
def _():
    barrels = [cyl((np.cos(a) * .24, np.sin(a) * .24, 1.7), .1, 3.2, hollow=.6, sides=10) for a in np.arange(0, 6.2, 1.047)]
    gat = join(barrels, cyl((0, 0, 0), .45, 1), box((0, 0, -.9), (1, 1, 1.2)), [cyl((0, 0, z), .38, .16) for z in (1.3, 2.9)])
    return join(aimed(gat, 26), box((0, -.6, -.6), (1.7, .7, 1.7)), pedestal(.5, 1.1) + [0, -1.4, -.6], panel((-1.35, .6, -.4), 1, 1.4, 4, (-12, 0, 0)), tube([(1, -.3, -1.1), (1, 1.9, -1.2)], .05, 6), cyl((1, 1.3, -1.2), .13, .4, "y"))


def director(k=1., at=(0, 0, 0)):
    """A laser head: a fork with a ball that carries a large and a small aperture."""
    a = np.linspace(-np.pi / 2, np.pi / 2, 14)
    ball = moved(join(turned(np.stack([np.sin(a) * .95, np.cos(a) * .95], -1), "y"), cyl((0, .1, .8), .6, .6, hollow=.82), cyl((0, .1, .7), .3, .3), cyl((-.55, .6, .55), .2, .5, hollow=.7)), turn=(-24, 0, 0), to=(0, 1.5, 0))
    fork = [box((s * 1.12, 1.1, 0), (.28, 1.7, .8)) for s in (-1, 1)] + [cyl((s * 1.12, 1.55, 0), .42, .34, "x") for s in (-1, 1)]
    return moved(join(ball, fork, cyl((0, .15, 0), 1.3, .35, "y")), k, to=at)


@icon("tank_anti_air_cannon_4")
def _():
    return solid("laser_turret")


# --- Rockets --------------------------------------------------------------------------------------------------
def pod(cols, rows, r, length, tips=False, lids=False):
    w, h = cols * r * 2.5, rows * r * 2.5
    parts = [box((0, 0, 0), (w, h, length)), frame(w * 1.06, h * 1.06, length * 1.02, r * .3)]
    for i in range(cols):
        for j in range(rows):
            x, y = (i - (cols - 1) / 2) * r * 2.5, (j - (rows - 1) / 2) * r * 2.5
            parts.append(turned([(0, 0), (0, r), (.25, r), (.25, r * .75), (.05, r * .7), (.05, 0)], at=(x, y, length / 2)))
            if tips:
                parts.append(turned([(0, r * .62), (r * 1.4, r * .5), (r * 2.6, 0)], at=(x, y, length / 2 + .05)))
    return join(parts)


@icon("tank_rocket_launcher")
def _():
    return join(aimed(pod(4, 2, .26, 3.2), 20), box((0, -1.2, -.4), (1.4, .8, 1.3)), cyl((0, -1.65, -.4), 1, .3, "y"))


@icon("tank_rocket_launcher_2")
def _():
    return join(aimed(pod(2, 1, .5, 3., tips=True), 20), box((0, -1.1, -.4), (1.4, .8, 1.3)), cyl((0, -1.55, -.4), 1, .3, "y"), sight((-1.5, -.8, .1), .8))


@icon("flamethrower", view=(-33, 13))
def _():
    return M.launcher("projector")


@icon("advanced_flamethrower")
def _():
    return M.launcher("breacher")


# --- Radios ---------------------------------------------------------------------------------------------------
@icon("tank_radio_1", view=FRONT)
def _():
    handset = moved(join(box((0, 0, 0), (.32, 1.3, .25)), box((0, .55, .15), (.4, .35, .4)), box((0, -.55, .15), (.4, .35, .4))), turn=(0, 0, 14), to=(2.15, .9, .6))
    t = np.linspace(0, 1, 26)
    cord = tube(np.stack([2 - 1.2 * t + .1 * np.sin(t * 50), .2 - .35 * np.sin(t * np.pi), .8 + .1 * np.cos(t * 50)], -1), .05, 6)
    return join(rack(2, 3., .8, 1.6), handset, cord, tube([(-1.3, 1.6, -.3), (-1.3, 3, -.3)], .06, 6), cyl((-1.3, 1.8, -.3), .13, .35, "y"))


@icon("tank_radio_2", view=FRONT)
def _():
    return join(rack(3, 3.4, .68, 1.6), panel((0, 2.55, -.2), 2.6, .8, 5, (-30, 0, 0)), [tube([(s * 1.6, 2, -.5), (s * 1.6, 3.3, -.5)], .06, 6) for s in (-1, 1)])


@icon("tank_radio_3", view=FRONT)
def _():
    return join(screen((0, 1.7, 0), 3.4, 2, (-10, 0, 0)), [screen((s * 2.6, 1.6, .5), 1.7, 1.8, (-10, -s * 32, 0)) for s in (-1, 1)], box((0, .2, .9), (4.2, .2, 1.3)),
                [box((-1.6 + .4 * i, .35, .6 + .3 * j), (.28, .12, .2)) for i in range(9) for j in range(3)], [box((x, 1.7 + y, .15), (w, .1, .1)) for x, y, w in ((-.6, .4, 1.4), (.2, 0, 1.8), (-.4, -.4, 1.2))],
                bolts([(.9, 1.95, .2), (-1, 1.45, .1), (.5, 2.3, .2)], .14, .16, "z"))


# --- Special components ---------------------------------------------------------------------------------------
@icon("amphibious_drive", view=(-35, 12))
def _():
    jets = []
    for x in (-1.25, 1.25):
        jets += [turned([(-1.6, .7), (-1.2, .95), (.7, 1.05), (.9, 1.18), (1.1, 1.18), (1.1, .92), (-.2, .86), (-.2, 0)], at=(x, 0, 0)), turned([(.1, .3), (.7, .22), (1, 0)], at=(x, 0, 0))]
        jets += [moved(box((0, .55, .35), (.4, .75, .07)), turn=(0, 0, a), to=(x, 0, 0)) for a in range(0, 360, 60)]
    return join(jets, box((0, .1, -.6), (1, .5, 1)))


@icon("secondary_turret_hmg")
def _():
    return join(pedestal(.6, 1.), box((0, 1., 0), (1.1, .9, 1)), machinegun((.15, 1.65, .2), .85), sight((-1.05, .75, .2), .9), box((-.8, 1, 0), (.6, .25, .4)))


@icon("secondary_turret_small_cannon")
def _():
    return turret(1.2, .75, 1.3, 1.2, .5, 1, 0, extra=[moved(chaingun(3.4, .13, 0, True), to=(0, .85, .7)), box((0, .85, .2), (1.1, .9, 1.4)), sight((-.85, .7, .1), .7), box((.9, 1, -.1), (.5, .6, 1.2))])


@icon("sloped_armor", view=(-40, 16))
def _():
    tubes = [moved(cyl((0, 0, 0), .26, 1.7, hollow=.8), turn=(-24, a, 0), to=(x, 1.25, .2)) for x, a in ((-.75, -16), (-.25, -5), (.25, 5), (.75, 16))]
    return join(pedestal(.5, 1.15), box((0, .85, -.2), (2.2, .7, 1.3)), tubes, panel((0, .5, .85), 1.4, .7, 4), panel((1.45, .95, -.2), 1, .9, 3, (0, 60, 0)), panel((-1.45, .95, -.2), 1, .9, 3, (0, -60, 0)))


@icon("stabilizer", view=FRONT)
def _():
    return join(sight(k=1.3), moved(turned([(-.09, 1.25), (-.09, 1.42), (.09, 1.42), (.09, 1.25)], "x"), to=(0, .95, 0)), moved(turned([(-.09, 1.52), (-.09, 1.68), (.09, 1.68), (.09, 1.52)], "y"), to=(0, .95, 0)))


@icon("smoke_launchers", view=(-35, 16))
def _():
    tubes = [moved(cyl((0, 0, 0), .27, 1.4, hollow=.8, sides=16), turn=(-34, -36 + 24 * i, 0), to=(-1.05 + .7 * i, .75 * j, .3 + .1 * j)) for i in range(4) for j in range(2)]
    return join(tubes, box((0, .2, -.45), (3, 1.4, .3)), box((0, -.65, -.2), (2.2, .25, .9)))


def shells(columns, r, length, y=0.):
    return [shell(length, r, "y") + [x, y, z] for x, z in columns]


@icon("extra_ammo_storage", view=FRONT)
def _():
    spots = [(-1.1 + .73 * i, .4 - .75 * j) for i in range(4) for j in range(2)]
    return join(shells(spots, .27, 2.3), box((0, .1, 0), (3.2, .2, 1.8)), [box((0, 1, z), (3.2, .14, .1)) for z in (.85, -.85)], [box((s * 1.6, .7, 0), (.12, 1.4, 1.8)) for s in (-1, 1)])


@icon("wet_ammo_storage", view=(-35, 20))
def _():
    case = [box((0, .1, 0), (3, .2, 2)), box((0, 2, 0), (3, .2, 2)), box((0, 1.05, -1), (3, 2, .2)), box((1.45, 1.05, 0), (.15, 2, 2)), box((-1.45, 1.05, 0), (.15, 2, 2))]
    noses = [turned([(-.9, .27), (.4, .27), (.75, .18), (1., 0)], at=(-.95 + .63 * i, .6 + .85 * j, -.05), sides=16) for i in range(4) for j in range(2)]
    return join(case, noses, moved(box((-1.5, 1.05, 0), (3, 1.9, .16)), turn=(0, 68, 0), to=(-1.5, 0, 1)), box((0, 2.2, -.3), (1.2, .2, .8)))


@icon("squeezebore_adaptor", view=SIDE)
def _():
    sabot = turned([(1.5, .13), (1.7, .52), (2., .52), (2.15, .3), (2.7, .3), (2.85, .52), (3.1, .52), (3.4, .13)])
    return aimed(join(moved(dart(5.6, .14), 1.), sabot), 10)


@icon("armor_skirts", view=FRONT)
def _():
    bricks = [box((-1.5 + 1. * i, -.75 + .75 * j, .3), (.88, .64, .5)) for i in range(4) for j in range(3)]
    return leaning(join(box((0, 0, 0), (4.3, 2.5, .16)), bricks, bolts([(-1.5 + 1. * i, -.75 + .75 * j, .6) for i in range(4) for j in range(3)], .09, .12, "z")))


@icon("dozer_blade", view=(-35, 20))
def _():
    t = np.linspace(-.9, .9, 9)
    rows = [np.stack([np.full(9, x), np.sin(t) * 1.15, .8 - np.cos(t) * .9 + (.35 if abs(x) > 1.6 else 0)], -1) for x in (-2.3, -1.6, 0, 1.6, 2.3)]
    teeth = [moved(slab([(0, 0), (1.5, -.35), (1.5, -.5), (0, -.35)], .16), to=(x, -.75, .5)) for x in np.linspace(-2, 2, 7)]
    return join(P.B.grid(rows), P.B.grid([r - [0, 0, .16] for r in rows]), P.B.grid([np.array([r[-1] for r in rows]), np.array([r[-1] - [0, 0, .16] for r in rows])]), teeth, [box((s, -.1, -1), (.25, .35, 2)) for s in (-1, 1)], cyl((0, -.1, -1.7), .2, 2.6, "x"))


@icon("auto_loader", view=(-30, 34))
def _():
    ring = [moved(shell(1.5, .22), turn=(0, a, 0), to=(np.sin(np.radians(a)) * .75, .45, np.cos(np.radians(a)) * .75)) for a in range(0, 360, 30)]
    return join(ring, cyl((0, .1, 0), 2.3, .2, "y"), cyl((0, .4, 0), .7, .7, "y"), moved(join(box((0, 0, 0), (.35, .3, 2)), box((0, .1, 1), (.8, .5, .5))), turn=(-32, 0, 0), to=(0, 1.5, .5)))


@icon("easy_maintenance", view=(-38, 16))
def _():
    return join(vee(4), [box((s * 1.35, -.6, 0), (.2, .35, 5)) for s in (-1, 1)], cyl((0, .2, -2), .95, .9), [tube([(x, 1.1, z), (x, 1.75, z + .2), (x, 1.1, z + .4)], .1, 7) for x in (-.8, .8) for z in (-1.1, .7)])


@icon("additional_machine_guns")
def _():
    return aimed(join(machinegun((-.7, 0, 0), 1.), machinegun((.75, -.1, -.3), .8, False), box((0, -.6, -.2), (2, .35, .9)), cyl((0, -1, -.2), .3, .6, "y"), cyl((0, -1.35, -.2), .9, .2, "y")), 8)


@icon("expanded_fuel_tank", view=(-42, 18))
def _():
    drum = lambda y: [cyl((0, y, 0), .75, 3.6, "x")] + [turned([(x, .75), (x, .84), (x + .12, .84), (x + .12, .75)], "x", (0, y, 0)) for x in (-1.75, -.65, .55, 1.65)] + [cyl((1.2, y + .78, 0), .16, .2, "y", 12)]
    return join(drum(0), [t + [0, 0, 1.75] for t in drum(0)], box((0, -.9, .9), (3.2, .2, 3.4)), [box((x, -.5, .9), (.2, .8, 3.5)) for x in (-1.2, 1.2)], tube([(1.2, .9, 0), (1.5, 1.4, .9), (1.2, .9, 1.75)], .08, 8))


# --- Landcruiser ----------------------------------------------------------------------------------------------
@icon("lc_heavy_naval_guns")
def _():
    guns = [aimed(moved(gun(4., .24, evac=.45, breech=.4, recoil=0)), 10) + [x, .85, 1.7] for x in (-.75, .75)]
    return turret(2.3, 1.5, 2.6, 2., .75, 2, lean=.84, extra=guns + [box((0, .85, 1.9), (2.5, .9, .4))])


@icon("lc_super_heavy_railway_gun", view=SIDE)
def _():
    g = aimed(gun(7.6, .38, None, None, True, 1.2), 26)
    return join(g, box((0, -1.8, -.2), (2.4, .5, 4.6)), [slab([(-1.1, -1.7), (1.1, -1.7), (.3, .3), (-.3, .3)], .25) + [s * .95, 0, 0] for s in (-1, 1)], [cyl((0, -2.2, z), .35, 2.8, "x") for z in (-2, -1, 0, 1, 1.8)])


@icon("lc_high_impact_obliterator_cannon")
def _():
    rails = [box((0, s * .42, 2.8), (.8, .34, 7)) for s in (-1, 1)] + [box((s * .52, 0, .2 + .95 * k), (.2, 1.5, .42)) for s in (-1, 1) for k in range(7)] + [box((0, s * .72, .2 + .95 * k), (1.25, .2, .42)) for s in (-1, 1) for k in range(7)]
    return join(aimed(join(rails, box((0, 0, -1.7), (1.7, 1.8, 2.2))), 14), box((0, -1.6, -1.2), (2.6, .9, 2.6)), [cyl((s * 1.35, -.2, -1.9 + .6 * k), .27, 1.5, "y", 14) for s in (-1, 1) for k in range(3)])


@icon("lc_heavy_anti_air_platform", view=FRONT)
def _():
    return join(director(1., (-1.5, .3, 0)), director(1., (1.5, .3, .1)), box((0, 0, 0), (6, .6, 2.9)), panel((0, .95, -1), 1.1, 1.3, 4))


@icon("lc_medium_naval_guns")
def _():
    rows = [[(-1.5 * k, y, -1.9), (1.5 * k, y, -1.9), (1.7 * k, y, .6), (0, y, 2.3 * f), (-1.7 * k, y, .6)] for y, k, f in ((0, 1, 1), (.5, 1.1, 1.05), (1.7, .5, .3))]
    return join(P.B.grid(rows + [[(0, 1.7, -.5)] * 5], close_v=True), cyl((0, -.1, 0), 1.5, .3, "y"), aimed(gun(4.2, .2, "slots", .4, breech=.4, recoil=0), 8) + [0, .8, 1.2])


@icon("lc_hull_mounted_railway_gun")
def _():
    wall = moved(join(box((0, 0, 0), (4.4, 2.8, .4)), bolts([(x, y, .25) for x in (-1.9, 1.9) for y in (-1.1, -.4, .4, 1.1)], .12, .16, "z")), turn=(-10, 0, 0))
    return join(wall, dome((0, 0, 0), 1.05, .9)[..., [0, 2, 1]] + [0, 0, .1], gun(4.6, .42, "double", None, breech=.4, recoil=0) + [0, 0, .5])


@icon("lc_super_heavy_howitzer")
def _():
    return join(aimed(gun(3.3, .62, None, None, breech=.85), 46), [slab([(-1.4, -1.7), (1.4, -1.7), (.5, .5), (-.5, .5)], .35) + [s * 1.45, 0, 0] for s in (-1, 1)], cyl((0, -1.85, 0), 2.3, .35, "y"), cyl((0, 0, 0), .4, 3.4, "x"))


@icon("lc_heavy_high_velocity_cannons", view=SIDE)
def _():
    return with_round(gun(7, .33, "double", .5, True, 1.1), dart(3, .14), (0, -1.7, 2.6))


@icon("lc_heavy_anti_air_battery")
def _():
    pods = [aimed(pod(2, 2, .24, 2.4, tips=True), 30) + [s * 1.6, .7, 0] for s in (-1, 1)]
    return join(pods, aimed(chaingun(3.2, .13, 0, True), 30) + [0, .7, .3], box((0, .3, -.3), (3, .7, 1.2)), cyl((0, -.2, -.3), 1.4, .4, "y"), dish((0, 1.9, -.8), .65, (-14, 0, 0)), box((0, 1.2, -1), (.25, 1.2, .25)))


@icon("lc_medium_cannon_turret")
def _():
    return turret(1.5, .95, 1.6, 1.5, .5, 1, 0, extra=[gun(3.9, .16, "slots", sleeve=True, breech=.5, recoil=0) + [0, .5, 1.3], sight((-.7, .95, .2), .65)])


@icon("lc_assault_gun")
def _():
    return aimed(join(gun(2.7, .55, "double", None, breech=.75), slab([(-1.9, -1.2), (1.9, -1.2), (1.6, 1.4), (-1.6, 1.4)], .3, "z") + [0, 0, .3]), 10)


@icon("lc_high_velocity_cannon_turret")
def _():
    return turret(1.7, 1., 2., 1.7, .45, 1, 4.8, .2, extra=[box((0, .5, -2.1), (2, .6, .5)), sight((.7, 1, .2), .55)])


@icon("lc_light_anti_air_battery")
def _():
    gat = lambda x: aimed(join([cyl((np.cos(a) * .18, np.sin(a) * .18, 1.5), .08, 2.6, hollow=.6, sides=8) for a in np.arange(0, 6.2, 1.257)], cyl((0, 0, 0), .36, .9), cyl((0, 0, 2.5), .3, .14), box((0, 0, -.7), (.8, .8, .9))), 28) + [x, 1.1, 0]
    return join(gat(-1.1), gat(1.1), box((0, .75, -.4), (1.3, 1, 1.1)), director(.6, (0, 1.2, -.5)), cyl((0, .1, -.2), 1.7, .3, "y"))


@icon("lc_flamethrower_turret", view=(-40, 14))
def _():
    return join(turret(1.5, .7, 1.5, 1.4, .6, 1), aimed(pod(4, 2, .27, 2.3), 16) + [0, 1.55, .1], box((0, .9, -.3), (.9, .6, .9)))


@icon("lc_rocket_launcher", view=(-35, 32))
def _():
    cells = [box((0, -.5, 0), (4.4, 1.2, 2.6))]
    for i in range(4):
        for j in range(2):
            x, z = -1.6 + 1.07 * i, -.62 + 1.24 * j
            cells += [box((x, .15, z), (.94, .14, 1.08))]
            if (i + j) % 3 == 0:  # Open cells with a rocket in them.
                cells += [turned([(0, .3), (.7, .24), (1.1, 0)], "y", (x, .2, z)), moved(box((0, .5, 0), (.9, 1, .1)), turn=(-14, 0, 0), to=(x, .2, z - .52))]
    return join(cells)


@icon("lc_radio_1", view=FRONT)
def _():
    return join(rack(2, 3.6, .85, 1.7), tube([(1.5, 1.7, -.3), (1.5, 3.2, -.3)], .07, 6), tube([(-1.5, 1.7, -.3), (-1.5, 2.8, -.3)], .07, 6))


@icon("lc_radio_2", view=FRONT)
def _():
    return join(rack(2, 3.8, .85, 1.7), dish((0, 2.55, -.3), .85, (-30, 0, 0)), box((0, 1.95, -.5), (.25, .7, .25)))


@icon("lc_radio_3", view=FRONT)
def _():
    nodes = [(-1.9, 2.4), (0, 3.1), (1.9, 2.4), (-1, 1.5), (1, 1.5)]
    links = [tube([(*nodes[a], 0), (*nodes[b], 0)], .06, 6) for a, b in ((0, 1), (1, 2), (0, 3), (2, 4), (3, 4), (1, 3), (1, 4))]
    a = np.linspace(-np.pi / 2, np.pi / 2, 9)
    return join(links, [turned(np.stack([np.sin(a) * .32, np.cos(a) * .32], -1), "y", (*n, 0), 14) for n in nodes], rack(1, 4.2, 1., 1.5))


@icon("lc_command_center", view=(-30, 26))
def _():
    table = [box((0, .8, .6), (3.4, .25, 2)), box((0, .35, .6), (2.6, .7, 1.3))] + [box((x, 1., z), (w, .16, d)) for x, z, w, d in ((-.9, .3, .7, .5), (.4, .9, .9, .4), (.9, .1, .4, .5), (-.4, 1.1, .4, .3))]
    return join(table, [screen((x, 2.2, -.9), 1.6, 1.3, (0, t, 0)) for x, t in ((-1.75, 24), (0, 0), (1.75, -24))])


@icon("lc_aircraft_catapult")
def _():
    wing = join(P.loft([(-1.5, .08, .08, .08, 1), (-.8, .22, .24, .2, 1), (.7, .26, .3, .24, 1), (1.4, .05, .06, .06, 1)], 0), slab([(-3, -.45), (0, .5), (3, -.45), (3, -.75), (0, -.35), (-3, -.75)][:3] + [(3, -.8), (-3, -.8)], .1, "y"),
                [slab([(-1.5, 0), (-.9, 0), (-1.5, .8)], .08) + [s * .5, .05, 0] for s in (-1, 1)])
    rail = join([box((s * .4, 0, 0), (.16, .3, 6)) for s in (-1, 1)], [box((0, -.05, z), (.9, .14, .16)) for z in np.linspace(-2.8, 2.8, 8)])
    return join(aimed(join(rail, wing + [0, .75, 1.2]), 18), box((0, -.8, 1.4), (.9, 1.4, .3)), box((0, -1.4, 0), (2, .25, 5)))


@icon("lc_helipad", view=(-30, 28))
def _():
    marks = [box((s * .75, .16, 0), (.3, .08, 2)) for s in (-1, 1)] + [box((0, .16, 0), (1.5, .08, .3))]
    return join(cyl((0, 0, 0), 2.7, .25, "y"), turned([(.12, 2.2), (.18, 2.2), (.18, 2.4), (.12, 2.4)], "y"), marks, P.quadcopter() * 1.15 + [0, 2.3, 0])


@icon("lc_armored_skirts", view=FRONT)
def _():
    parts = [slab([(-.95, -1), (.95, -1), (.95, .8), (.7, 1.05), (-.7, 1.05), (-.95, .8)], .35, "z") + [-2.1 + 2.1 * i, 0, .15 * (i == 1)] for i in range(3)]
    parts += [box((-2.1 + 2.1 * i, .1, .35 + .15 * (i == 1)), (1.2, .9, .3)) for i in range(3)]
    return join(parts, box((0, 1.2, -.2), (6.4, .3, .4)), bolts([(-2.1 + 2.1 * i + s * .75, y, .28 + .15 * (i == 1)) for i in range(3) for s in (-1, 1) for y in (-.75, .75)], .1, .16, "z"))


@icon("lc_smoke_generators", view=(-36, 14))
def _():
    cones = [aimed(turned([(-.6, .3), (0, .32), (.6, .75), (.75, .75), (.75, .62), (.1, .22), (.1, 0)]), 26) + [x, .9, .6] for x in (-1.6, 0, 1.6)]
    return join(cones, cyl((0, .4, -.6), .8, 4.4, "x"), [turned([(x, .8), (x, .9), (x + .14, .9), (x + .14, .8)], "x", (0, .4, -.6)) for x in (-1.5, 0, 1.4)], [tube([(x, .9, -.3), (x, 1.1, .1)], .18, 8) for x in (-1.6, 0, 1.6)], box((0, -.5, -.3), (4.8, .25, 1.8)))


@icon("lc_obstacle_clearance_gear", view=(-35, 18))
def _():
    crane = [box((0, .6, -1.4), (1.2, 1.4, 1.2)), moved(box((0, 0, 1.7), (.3, .4, 3.6)), turn=(-42, 0, 0), to=(0, 1.2, -1.4)), tube([(0, 3.55, 1.1), (0, 2.4, 1.1)], .06, 6), box((0, 2.2, 1.1), (.4, .5, .4))]
    return join(ICONS["dozer_blade"][0](), crane)


@icon("lc_radar", view=FRONT)
def _():
    mast = turned([(0, 1.1), (.3, 1.), (1.6, .5), (1.6, 0)], "y", sides=8)
    return join(mast, panel((0, 2.7, .3), 2.3, 2.1, 6, (-12, 0, 0)), box((0, 2.6, -.2), (1.2, 1.6, .7)), box((0, 4, -.1), (2, .25, .3)), tube([(0, 4.1, -.1), (0, 4.8, -.1)], .05, 6))


@icon("lc_internal_fuel_tanks", view=(-36, 20))
def _():
    cell = lambda x: join(slab([(-.75, -.9), (.75, -.9), (.95, -.7), (.95, .7), (.75, .9), (-.75, .9), (-.95, .7), (-.95, -.7)], 1.3, "x") + [x, 0, 0], cyl((x, .95, .2), .2, .2, "y", 12), [box((x, 0, s * .97), (1.36, .16, .1)) for s in (-1, 1)])
    return join([cell(x) for x in (-1.55, 0, 1.55)], tube([(-1.55, 1.05, .2), (-1.55, 1.45, .2), (1.55, 1.45, .2), (1.55, 1.05, .2)], .1, 8), box((0, -1.05, 0), (5, .2, 2.3)))


@icon("lc_internal_ammunition_compartments", view=(-34, 18))
def _():
    belt = [shell(1.9, .3) + [-1.75 + .7 * i, .75 * j, -.9] for i in range(6) for j in range(2)]
    return join(belt, [box((0, y, 0), (4.6, .1, 1.7)) for y in (-.37, .38, 1.13)], [box((s * 2.3, .4, 0), (.14, 1.8, 1.8)) for s in (-1, 1)], [cyl((s * 2.45, .4, 0), .55, .16, "x") for s in (-1, 1)])


@icon("lc_wet_ammunition_storage", view=FRONT)
def _():
    door = turned([(0, 0), (0, 1.35), (.25, 1.35), (.25, 1.1), (.35, 1.1), (.35, 0)], at=(0, 0, .55))
    spokes = [moved(box((0, .45, 1.05), (.12, .9, .12)), turn=(0, 0, a)) for a in range(0, 360, 60)]
    return join(slab([(-2.1, -1.7), (2.1, -1.7), (2.1, 1.3), (1.6, 1.8), (-1.6, 1.8), (-2.1, 1.3)], 1.3, "z"), door, spokes, moved(turned([(.98, .8), (.98, .95), (1.12, .95), (1.12, .8)]), to=(0, 0, 0)), bolts([(s * 1.75, y, .7) for s in (-1, 1) for y in (-1.3, -.4, .5)], .13, .16, "z"))


@icon("lc_bunker_emplacement", view=(-34, 18))
def _():
    a = np.arange(8) * np.pi / 4 + np.pi / 8
    rows = [np.stack([np.cos(a) * r, np.full(8, y), np.sin(a) * r], -1) for y, r in ((0, 2.5), (.5, 2.5), (1.5, 1.8), (1.5, 1.2), (2.2, 1.), (2.2, 0))]
    slits = [moved(box((0, 1.85, 1.05), (.7, .2, .2)), turn=(0, t, 0)) for t in range(0, 360, 45)]
    return join(P.B.grid(rows, close_v=True), slits, moved(box((0, .55, 2.2), (.9, .9, .3)), turn=(0, 0, 0)), tube([(.4, 2.2, -.3), (.4, 3.2, -.3)], .05, 6))


@icon("lc_stabilizers", view=(-30, 16))
def _():
    ring = lambda r, turn: moved(turned([(-.12, r), (-.12, r * 1.13), (.12, r * 1.13), (.12, r)], "z", sides=36), turn=turn)
    return join(ring(1.75, (0, 0, 0)), ring(1.4, (0, 62, 0)), ring(1.08, (66, 0, 0)), turned([(-.3, 0), (-.3, .8), (.3, .8), (.3, 0)], "y"), cyl((0, 0, 0), .1, 2.1, "y"), box((0, -2.05, 0), (1.6, .3, 1.2)), box((0, -1.85, 0), (.4, .4, .4)))


# --- Drawing --------------------------------------------------------------------------------------------------
def components():
    """Every component as {name: (name shown in the mod, file of the icon in use)}."""
    sprites, shown = {}, {}
    for folder in (P.GAME / "interface", P.ROOT / "interface"):
        for file in folder.glob("*.gfx"):
            sprites |= dict(re.findall(r'name\s*=\s*"(GFX_EMI_\w+)"\s*texture[Ff]ile\s*=\s*"([^"]+)"', file.read_text("utf-8-sig", errors="replace")))
    files = [P.GAME / "localisation/english" / f"{n}_l_english.yml" for n in ("tank_modules", "equipment")]
    for file in [f for f in files if f.exists()] + sorted((P.ROOT / "localisation/english").rglob("*_l_english.yml")):
        shown |= dict(re.findall(r'^\s*(\w+):\d*\s*"(.*)"', file.read_text("utf-8-sig", errors="replace"), re.M))
    text = re.sub(r"#[^\n]*", "", SOURCE.read_text("utf-8-sig"))
    names = [n for n in re.findall(r"^\t(\w+)\s*=\s*\{", text, re.M) if n != "limit"]
    return {n: (shown.get(n, n), sprites[f"GFX_EMI_{n}"]) for n in names}


def original(file):
    """The icon before ours replaced it."""
    choices = [P.GAME / file, P.ROOT / "agent_tools/model_sources/component_icons" / Path(file).name, P.ROOT / file,
               P.ROOT / "agent_tools/model_sources/component_icons/lok_modular_vehicle_reactor.dds"]  # The later reactors shared this one.
    return Image.open(next(p for p in choices if p.exists())).convert("RGBA")


def badges(old):
    """Mask of the gold badges, and of the round atom sign with its black ground."""
    a = np.asarray(old).astype(int)
    warm = (a[..., 0] > a[..., 2] + 70) & (a[..., 3] > 120)
    if not warm.any():
        return warm, False
    y, x = np.nonzero(warm)
    return warm, False


def drawing(name):
    import detailed_icons  # It builds on the shapes of this file.
    return detailed_icons.TANK.get(name) or ICONS[name]


def make(job):
    name, file = job
    function, view = drawing(name)
    old = original(file)
    warm, atom = badges(old)
    atom = name in ATOMIC
    if "_engine" in name:  # Letters such as G for gasoline no longer fit the engines' names.
        warm[:] = False
    if name in ("tank_anti_air_cannon_4", "tank_legged_locomotion"):
        warm[:] = False
    steel = (np.asarray(old)[..., 3] > 60) & ~binary_dilation(warm, iterations=2)
    y, x = np.nonzero(steel)
    w, h = old.size
    if warm.any() and not atom and w > 56:
        left, right = max(3, x.min()), min(w - 4, max(x.max() + 1, x.min() + 50))
    else:
        left, right = (3, 53) if w == 56 else (w - 66 if w == 76 else 4, w - 5)
    top, bottom = 3.6, 38.4 if not warm.any() else 37
    if name in NUMERAL and w == 56:  # The numeral needs the wider canvas, with the drawing at its left.
        w, left, right, bottom = 76, 6, 56, 37
    new = M.draw(function(), view, (left, top, right, bottom), (w, h))
    page = np.asarray(new).copy()
    source = np.asarray(old)
    if name in NUMERAL:
        source = np.asarray(Image.open(P.GAME / NUMERAL[name]).convert("RGBA"))
        warm, atom = badges(source)
    if warm.any():
        if atom:
            yy, xx = np.nonzero(warm)
            cy, cx = (yy.min() + yy.max()) / 2, (xx.min() + xx.max()) / 2
            gy, gx = np.mgrid[:h, :w]
            keep = (gy - cy) ** 2 + (gx - cx) ** 2 <= (max(np.ptp(yy), np.ptp(xx)) / 2 + 2) ** 2
            page[keep & (source[..., 3] > 0)] = source[keep & (source[..., 3] > 0)]
        else:
            page[binary_dilation(warm, iterations=1) & ~warm] = (9, 14, 20, 255)
            page[warm] = source[warm]
    result = Image.fromarray(page)
    why = M.fault(result)
    result.save(OUTPUT / f"{name}.png")
    return name, why


def sheets(items):
    """The original icon and ours side by side, enlarged and at real size, 40 to a sheet."""
    pages = []
    for start in range(0, len(items), 40):
        some = items[start:start + 40]
        page = Image.new("RGB", (4 * 470, 10 * 132), (44, 47, 42))
        pen = ImageDraw.Draw(page)
        for i, (name, (shown, file)) in enumerate(some):
            x, y = i % 4 * 470, i // 4 * 132
            pen.rectangle([x + 2, y + 2, x + 466, y + 128], fill=(62, 66, 58))
            pen.text((x + 8, y + 5), shown, fill="white", font_size=15)
            for k, image in enumerate((original(file), Image.open(OUTPUT / f"{name}.png"))):
                big = image.resize((image.width * 2, image.height * 2), Image.LANCZOS)
                page.paste(big, (x + 8 + k * 165, y + 30), big)
                page.paste(image, (x + 385, y + 32 + k * 46), image)
        path = OUTPUT / f"review_{start // 40 + 1}.png"
        page.save(path)
        pages.append(path.name)
    return pages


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
        for name in names:
            if name not in SHARED:
                Image.open(OUTPUT / f"{name}.png").save(P.ROOT / known[name][1])
    print("Drew", len(names), *sheets(list(known.items()) if len(names) == len(known) else [(n, known[n]) for n in names]))


if __name__ == "__main__":
    main()
