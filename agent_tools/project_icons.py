"""Special project icons: blueprint line drawings of 3D models, 161 by 98 pixels.

    python agent_tools/project_icons.py pose              models to triangles (Blender), once
    python agent_tools/project_icons.py draw [NAME ...]   PNGs and the review sheet, nothing in the mod changes
    python agent_tools/project_icons.py install [NAME ...]  the drawn PNGs into the mod, one file for each project

Output: agent_tools/output/project_icons. Each icon is a function below, named after its project. Models come
from the mod, the base game and blueprint_lines.py (own shapes). Sources are listed on the review sheet.
Use only models whose licence allows it: check credits.txt beside the model. Not used for that reason: the light mech
(no licence recorded) and the F-16 (non-commercial, share alike).
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
import math
import os
import re
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image, ImageDraw

import blueprint_lines as B
from blueprint_lines import box, centred, dome, lathe, moved, tube

ROOT = Path(__file__).resolve().parents[1]
GAME = Path(os.environ.get("HOI4_ROOT", "C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV"))
BLENDER = os.environ.get("BLENDER_EXE", "C:/Program Files/Blender Foundation/Blender 4.3/blender.exe")
CACHE = ROOT / "agent_tools/cache/project_icons"
OUTPUT = ROOT / "agent_tools/output/project_icons"
ICONS = "gfx/interface/special_project/project_icons"
SIZE = (161, 98)
# The paper has a black frame about 5 pixels wide. Icons are laid out on the full size and shrunk to fit inside it.
FIT, SHIFT = .92, np.array([6.4, 4.9])
PAPER = (6, 6, 155, 92)
UNITS = ROOT / "gfx/models/units"
# name: (mesh, idle animation or None)
MODELS = {n: (UNITS / f"{n}/lok_{n}.mesh", UNITS / f"{n}/lok_{n}_idle.anim") for n in (
    "assault_mech", "atomic_tank", "landcruiser", "medium_tank", "heavy_tank", "armored_blimp_carrier", "medium_thermobaric", "em_howitzer", "em_spg")}
MODELS |= {n: (UNITS / f"{n}/lok_{n}.mesh", None) for n in ("supercarrier", "super_heavy_battleship", "ballistic_submarine", "destroyer", "power_armor", "heavy_fighter")}
MODELS |= {"stronghold": (GAME / "gfx/models/buildings/stronghold_network.mesh", None),
           "clearance": (GAME / "gfx/models/units/armored_engineering_vehicles/medium_clearance_vehicle.mesh", None),
           "nmissile": (GAME / "gfx/models/units/planes/generic_nuclear_missile_2.mesh", None)}
HIDDEN = ("collision", "pcube1")  # Collision boxes and the placeholder box of the base game's infantry.


def model(name, only=None, without=()):
    """Triangles of a posed model, with some bones only or some left out."""
    d = np.load(CACHE / f"{name}.npz")
    keep = np.array([not any(h in n.lower() for h in HIDDEN) for n in d["names"]])[d["part"]]
    if only:
        keep &= np.isin(d["bone"], only)
    if without:
        keep &= ~np.isin(d["bone"], without)
    return d["tri"][keep].astype(float)


def join(*shapes):
    return np.concatenate(shapes)


class Sheet:
    """One icon. Models are fitted into a box in output pixels, extra lines are drawn over or behind them."""

    def __init__(self):
        self.ink = np.zeros((SIZE[1], SIZE[0]))
        self.solid = np.zeros((SIZE[1] * B.SCALE, SIZE[0] * B.SCALE), bool)

    def add(self, tri, view, area=(8, 8, 153, 88), behind=False, **style):
        q = B.project(tri, *view)
        lo, hi = q[..., :2].min((0, 1)), q[..., :2].max((0, 1))
        area = np.array(area) * FIT + np.tile(SHIFT, 2)
        size = min((area[2] - area[0]) / (hi[0] - lo[0]), (area[3] - area[1]) / (hi[1] - lo[1]))
        middle = np.array([(area[0] + area[2]) / 2, (area[1] + area[3]) / 2, 0])
        q = (q - np.array([*(lo + hi) / 2, 0])) * size + middle
        ink, solid = B.strokes(q, SIZE, **style)
        if behind:
            ink = ink * (1 - B.shrink(self.solid.astype(float)))
        else:
            self.ink *= 1 - B.shrink(solid.astype(float))
        self.ink, self.solid = np.maximum(self.ink, ink), self.solid | solid
        self.place = lambda p: tuple(((B.project(np.array(p, float), *view)[:2] - (lo + hi) / 2) * size + middle[:2] - SHIFT) / FIT)
        return self

    def line(self, points, weight=.6, width=1., dash=None, over=False):
        """Points in output pixels. dash: (on, off) in pixels."""
        canvas = Image.new("L", (SIZE[0] * B.SCALE, SIZE[1] * B.SCALE))
        pen, s = ImageDraw.Draw(canvas), B.SCALE
        pts = [np.array(p, float) * FIT + SHIFT for p in points]
        walked = 0.
        for a, b in zip(pts, pts[1:]):
            n = max(1, int(np.linalg.norm(b - a) * 2))
            for k in range(n):
                p, q = a + (b - a) * k / n, a + (b - a) * (k + 1) / n
                if not dash or walked % sum(dash) < dash[0]:
                    pen.line([tuple(p * s), tuple(q * s)], fill=255, width=round(width * s))
                walked += np.linalg.norm(q - p)
        ink = np.asarray(canvas) / 255.
        if not over:
            ink = ink * ~self.solid
        self.ink = np.maximum(self.ink, B.shrink(ink) * weight)
        return self

    def arc(self, centre, radius, start, end, **style):
        t = np.radians(np.linspace(start, end, 90))
        rx, ry = radius if isinstance(radius, tuple) else (radius, radius)
        return self.line(np.stack([centre[0] + rx * np.cos(t), centre[1] + ry * np.sin(t)], -1), **style)

    def measure(self, x0, x1, y, ticks=()):
        """A dimension line with end ticks."""
        self.line([(x0, y), (x1, y)], .42, .8)
        for x, half in [(x0, 2.5), (x1, 2.5)] + [(t, 1.5) for t in ticks]:
            self.line([(x, y - half), (x, y + half)], .42, .8)
        return self

    def symbol(self, name):
        """The mark in the top right corner of a base game icon: radiation, flame or launch."""
        icon = {"nuclear": "sp_nuclear_reactor", "flame": "sp_land_flamethrower_tank"}[name]
        a = np.asarray(Image.open(GAME / ICONS / f"{icon}.dds").convert("RGBA"))[..., 3] / 255.
        self.ink[:26, 132:] = a[:26, 132:]
        return self

    def image(self):
        out = np.zeros((SIZE[1], SIZE[0], 4), np.uint8)
        out[..., :3] = B.COLOUR
        out[..., 3] = (self.ink.clip(0, 1) * 255).round()
        inside = np.zeros(out.shape[:2], bool)
        inside[PAPER[1]:PAPER[3], PAPER[0]:PAPER[2]] = True
        out[~inside | (out[..., 3] < 6)] = 0
        return Image.fromarray(out)


# --- Own shapes -----------------------------------------------------------------------------------------------
def gunship():
    """A compound gunship on two shrouded side rotors, nose towards +z."""
    def hull(rows, y=0.):
        """Eight-sided sections: z, half width, top, bottom, height of the widest line."""
        out = []
        for z, w, top, low, belt in rows:
            half = [(w * .45, top), (w, belt + (top - belt) * .35), (w * .92, belt - (belt - low) * .5), (w * .4, low)]
            out.append([(x, v + y, z) for x, v in half] + [(-x, v + y, z) for x, v in half[::-1]])
        caps = [np.array([(r[0], r[i], r[i + 1]) for i in range(1, 7)], float) for r in (out[0], out[-1])]
        return join(B.grid(np.array(out, float), close_v=True), *caps)

    def shroud(side):
        t = np.linspace(0, 2 * np.pi, 41)[:-1]
        point = 1 + .3 * np.maximum(0, np.cos(t)) ** 5  # The outer end runs out into a point.
        x, z = 2.5 * np.cos(t), 2.75 * np.sin(t)
        band = [np.stack([side * (x * k * (point if k > .9 else 1)), np.full_like(x, h), z * k], -1) for k, h in ((.8, -.38), (.8, .38), (.9, .46), (1.04, .2), (1.04, -.25), (.8, -.38))]
        parts = [B.grid(np.array(band), close_v=True), lathe([(-.45, 0), (-.45, .42), (.3, .42), (.5, .2), (.5, 0)], 16)]
        parts += [moved(box((1.2, 0, 0), (1.75, .06, .42)), turn=(0, 72 * k + 20, 0)) for k in range(5)]
        parts += [box((0, -.2, 0), (.16, .16, 4.3))]
        return moved(join(*parts), turn=(0, 0, side * 7), to=(side * 5.0, 1.35, -.9))

    body = hull([(6.0, .45, -.2, -.85, -.55), (5.0, 1.2, .5, -1.25, -.4), (3.2, 1.65, 1.5, -1.35, -.1), (1.2, 1.55, 1.8, -1.2, .2), (-1.4, 1.15, 1.45, -.8, .3), (-3.2, .55, .95, -.1, .4), (-7.4, .28, .75, .2, .5)])
    canopy = hull([(4.7, .5, .8, .1, .4), (3.2, 1.0, 2.15, .7, 1.3), (1.4, .95, 2.45, 1., 1.7), (-.8, .5, 1.75, 1.2, 1.5)])
    parts = [body, canopy]
    for side in (-1, 1):
        parts += [shroud(side), box((side * 1.9, 1.1, -.9), (1.6, .55, 1.5))]
        parts += [moved(lathe([(-2.3, 0), (-2.3, .42), (-1.9, .6), (1.3, .6), (1.7, .46), (1.7, .3), (1.3, .3)], 18, axis="z"), to=(side * 2.15, -.3, 1.5)),
                  moved(plate([(0, .7), (1.15, .1), (1.15, -.5), (0, -.7)], .1), turn=(0, 0, 0 if side > 0 else 180), to=(side * 2.7, -.35, 1.2))]
        pod = join(box((0, 0, 0), (.95, .62, 2.1)), *[moved(lathe([(0, .16), (.5, .16), (.5, 0)], 10, axis="z"), to=(x, 0, 1.05)) for x in (-.24, .24)])
        parts += [moved(pod, to=(side * 3.75, .15, 2.1)), box((side * 3.75, .6, 1.5), (.3, .5, .9))]
        parts += [moved(plate([(0, .75), (2.1, -.1), (2.1, -.75), (0, -.65)], .1), turn=(0, 0, 0 if side > 0 else 180), to=(side * .2, .6, -7.2))]
    fin = moved(plate([(0, .9), (2.1, -.5), (2.1, -1.1), (0, -.8)], .12), turn=(0, 0, 90), to=(0, .6, -7.2))
    tail = moved(ring(.85, .2, 0, 24), turn=(0, 90, 0), to=(0, .65, -5.2))
    return join(*parts, fin, tail)


def ring(radius, thick, z, sides=36):
    return lathe([(z - thick, radius * .86), (z - thick, radius), (z + thick, radius), (z + thick, radius * .86), (z - thick, radius * .86)], sides, axis="z")


def loft(sections, axis_points):
    """A hull through cross sections: (z, half width, top, bottom, squareness)."""
    t = np.linspace(0, 2 * np.pi, 33)[:-1]
    rows = []
    for z, w, top, low, k in sections:
        c, s = np.cos(t), np.sin(t)
        x = np.sign(c) * np.abs(c) ** k * w
        y = np.where(s > 0, np.abs(s) ** k * top, -np.abs(s) ** k * low)
        rows.append(np.stack([x, y + axis_points, np.full_like(x, z)], -1))
    return B.grid(rows, close_v=True)


def plate(outline, thick):
    """A flat shape in x and z (listed in order, convex), with some thickness."""
    p = np.array(outline, float)
    top = np.stack([p[:, 0], np.full(len(p), thick / 2), p[:, 1]], -1)
    low = top - [0, thick, 0]
    fan = [np.stack([s[0], s[i], s[i + 1]]) for s in (top, low) for i in range(1, len(p) - 1)]
    return join(np.array(fan), B.grid(np.stack([top, low]), close_v=True))


def supply_ship(length=10.):
    hull = []
    for z, w, low in ((-5, .55, .3), (-4.6, .8, .6), (-3, .95, .7), (2.6, .95, .7), (4, .6, .7), (4.8, .18, .55), (5.2, .03, .3)):
        rise = .0 if z < 3 else (z - 3) * .16
        hull.append([(-w, .35 + rise, z), (-w * .88, -low, z), (w * .88, -low, z), (w, .35 + rise, z)])
    parts = [B.grid(hull, close_v=True), box((0, .75, -3.5), (1.6, .8, 1.5)), box((0, 1.35, -3.3), (1.4, .4, .9)), box((0, 1.75, -4), (.6, .7, .6)),
             box((0, .6, 3.2), (.9, .4, .5))]
    for z in (-1.7, .2, 2.0):  # Replenishment gantries.
        parts += [box((x, 1.2, z), (.14, 1.7, .14)) for x in (-.7, .7)] + [box((0, 2.05, z), (2.3, .16, .2))]
        parts += [tube([(x * .95, 2.0, z), (x * 1.5, 1.35, z)], .05, 6) for x in (-1, 1)]
    parts += [box((0, .5, z), (1.3, .3, .9)) for z in (-.75, 1.1)] + [box((0, 2.0, -3.2), (.1, 1.2, .1))]
    return moved(join(*parts), length / 10)


def satellite():
    parts = [box((0, 0, 0), (1.2, 1.5, 1.2)), lathe([(.75, .1), (1.0, .15), (1.15, .5), (1.45, .85), (1.4, .85), (1.1, .45)], 28), tube([(0, 1, 0), (0, 1.9, 0)], .04, 6)]
    for side in (-1, 1):
        parts.append(tube([(side * .6, 0, 0), (side * 1.1, 0, 0)], .07, 6))
        parts += [box((side * (1.75 + 1.25 * k), 0, 0), (1.15, 1.7, .07)) for k in range(3)]
    return join(*parts)


def booster():
    body = [lathe([(0, .5), (9.2, .5), (9.2, .42), (10, .42), (10, 0)], 28), lathe([(-.45, .34), (0, .2)], 20)]
    body += [lathe([(y - .04, .5), (y, .53), (y + .04, .5)], 28) for y in (1.3, 3.6, 6.2, 8.6)]
    for a in range(4):
        body.append(moved(join(tube([(.48, 1.9, 0), (1.75, -.75, 0)], .09, 6), tube([(.48, .25, 0), (1.75, -.75, 0)], .06, 6), box((1.75, -.78, 0), (.5, .08, .35))), turn=(0, 90 * a + 20, 0)))
        body.append(moved(box((.85, 9.0, 0), (.62, .1, .5)), turn=(0, 90 * a + 20, 0)))
    return join(*body)


def robot_dog():
    parts = [box((0, 1.5, 0), (.75, .5, 2.2)), box((0, 1.6, 1.35), (.5, .42, .5)), box((0, 1.95, -.2), (.4, .3, 1.0)), box((0, 2.3, -.75), (.05, .6, .05)),
             tube([(0, 2.2, -.3), (0, 2.2, 1.3)], .07, 8), box((0, 2.2, .0), (.26, .26, .6))]
    for x in (-.5, .5):
        for z in (-.85, .85):
            parts += [moved(lathe([(-.16, 0), (-.16, .24), (.16, .24), (.16, 0)], 16, axis="x"), to=(x, 1.42, z)),
                      tube([(x * 1.2, 1.4, z), (x * 1.2, .75, z - .5)], .13, 8), tube([(x * 1.2, .75, z - .5), (x * 1.2, .05, z - .05)], .08, 8),
                      box((x * 1.2, .05, z), (.2, .1, .3))]
    return join(*parts)


def quadcopter():
    parts = [box((0, 0, 0), (.8, .3, 1.2)), dome((0, -.32, .35), .2, .25, 4, 14), box((0, .2, -.1), (.4, .15, .6))]
    for x in (-1, 1):
        for z in (-1, 1):
            hub = (x * 1.15, .1, z * 1.1)
            parts += [tube([(x * .3, 0, z * .4), hub], .07, 6), moved(lathe([(0, .05), (.25, .1), (.25, 0)], 12), to=(hub[0], .0, hub[2])),
                      moved(lathe([(.22, .62), (.22, .68), (.3, .68), (.3, .62), (.22, .62)], 28), to=(hub[0], 0, hub[2])),
                      moved(box((0, .27, 0), (1.2, .02, .1)), turn=(0, 35 * x * z, 0), to=(hub[0], 0, hub[2]))]
    return join(*parts)


# --- Icons ----------------------------------------------------------------------------------------------------
SOURCES = {}


def source(text):
    def keep(f):
        SOURCES[f.__name__] = text
        return f
    return keep


@source("own shape: nuclear ramjet cutaway")
def sp_air_jet_engine(s):
    cut = dict(start=238, sweep=225, axis="z")  # A wedge is left open towards the viewer.
    shell = [(-5, .95), (-4.2, .8), (-3.2, 1.3), (3.2, 1.3), (4.6, 1.02), (4.6, .95), (3.1, 1.2), (-3.1, 1.2), (-4.2, .7), (-5, .86)]
    parts = [lathe(shell, 48, **cut), lathe([(1.9, .0), (2.2, .42), (3.4, .5), (5.6, 0)], 32, axis="z"), lathe([(-1.7, 0), (-1.7, 1.08), (1.3, 1.08), (1.3, 0)], 36, axis="z")]
    parts += [ring(1.36, .08, z) for z in (-2.9, 2.9)] + [lathe([(-1.4, .12), (-2.8, 0)], 16, axis="z")]
    for k in range(19):  # Fuel channels on the core's face.
        r, a = (0, 0) if not k else (.42, k * 60) if k < 7 else (.82, k * 30)
        parts.append(moved(lathe([(1.3, .13), (1.42, .13), (1.42, 0)], 10, axis="z"), to=(r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), 0)))
    s.add(join(*parts), (-62, 14), (6, 16, 134, 84)).symbol("nuclear")


@source("own shape: waverider spaceplane")
def sp_air_supersonic_jet(s):
    body = loft([(6.2, .02, .02, .02, 1), (4.6, .42, .3, .16, .9), (2.4, .85, .62, .3, .9), (-.5, 1.2, .8, .4, .8), (-3.2, 1.35, .72, .45, .7), (-4.6, 1.3, .55, .42, .6)], 0)
    wing = plate([(.3, 4.6), (1.3, 1.2), (3.9, -3.6), (3.9, -4.4), (1.2, -4.3), (-1.2, -4.3), (-3.9, -4.4), (-3.9, -3.6), (-1.3, 1.2), (-.3, 4.6)], .1) - [0, .15, 0]
    fin = moved(plate([(0, -2.0), (1.7, -4.0), (1.7, -4.8), (0, -4.5)], .1), turn=(0, 0, 68))
    cockpit = loft([(3.6, .05, .05, .02, 1), (2.9, .3, .3, .02, 1), (1.9, .38, .34, .02, 1), (.8, .1, .05, .02, 1)], .5)
    parts = [body, wing, fin + [1.35, .3, 0], fin * [-1, 1, 1] + [-1.35, .3, 0], cockpit]
    parts += [moved(lathe([(-4.4, .34), (-5.1, .27), (-5.1, .22)], 18, axis="z"), to=(x, .05, 0)) for x in (-.75, 0, .75)] + [box((0, -.5, -1.2), (1.7, .35, 3.2))]
    s.add(join(*parts), (-48, 30), (22, 8, 150, 74))
    s.arc((80, 330), 252, 235, 305, weight=.75).arc((80, 330), 257, 235, 305, weight=.32, dash=(3, 3))


@source("own shape: gunship with shrouded side rotors")
def sp_air_helicopter(s):
    s.add(gunship(), (-27, 30), (6, 6, 155, 92), crease=24)


@source("mod: assault mech, from the front and the side")
def sp_land_walker_prototypes(s):
    s.add(model("assault_mech"), (-32, 8), (10, 5, 92, 89)).add(model("assault_mech"), (-90, 0), (98, 26, 150, 89), crease=45)
    s.measure(16, 86, 93, (51,)).measure(103, 145, 93)


@source("mod: atomic tank")
def sp_lok_atomic_tank(s):
    s.add(model("atomic_tank"), (-56, 18), (6, 12, 146, 90)).symbol("nuclear")


@source("mod: medium thermobaric vehicle")
def sp_land_flamethrower_tank(s):
    s.add(model("medium_thermobaric"), (-36, 15), (6, 6, 136, 90), crease=34, gap=.02, weights=(1.25, .85, .5)).symbol("flame")


@source("mod: medium tank; own floats, snorkels and bow vane (build_amphibious.py)")
def sp_lok_amphibious_drive(s):
    import build_amphibious as A  # Only here: it loads the whole vehicle pipeline.
    hull, water = A.HULLS["medium_tank"], .62
    tri = join(model("medium_tank"), *(piece * [-1, 1, -1] for piece, _ in A.parts("medium_tank")))
    while (long := np.linalg.norm(tri - np.roll(tri, -1, 1), axis=2).max(1) > .5).any():  # Small pieces, so the waterline cuts straight.
        a, b, c = tri[long].transpose(1, 0, 2)
        ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2
        tri = join(tri[~long], *(np.stack(t, 1) for t in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))))
    s.add(tri[tri[..., 1].mean(1) > water], (-52, 15), (14, 8, 146, 78), crease=38, gap=.02)
    nose, tail = (-v for v in hull["ends"])
    t = np.linspace(0, 2 * np.pi, 160)
    x, z = np.sign(np.cos(t)) * np.abs(np.cos(t)) ** .6, np.sign(np.sin(t)) * np.abs(np.sin(t)) ** .6
    for k, (grow, weight) in enumerate(((.35, .8), (.95, .55), (1.7, .35))):  # Ripples.
        ripple = np.column_stack([(hull["side"] * 1.25 + grow) * x, water + .05 * np.sin(t * 22 + k), (nose + tail) / 2 + ((nose - tail) / 2 + .6 + grow * 1.3) * z])
        s.line([s.place(p) for p in ripple], weight, dash=(9, 2 + 2 * k))


@source("mod: medium tank hull (Leopard); game: mine roller; own crane")
def sp_land_military_engineering_vehicles(s):
    hull = model("medium_tank", without=("gun", "turret"))
    lo, hi = hull.min((0, 1)), hull.max((0, 1))
    w, top = hi[0] - lo[0], hi[1]
    roller = model("clearance", only=("roller_base", "roller_wheel"))
    roller = moved(roller, w / 3.66)
    roller += [0, lo[1] - roller[..., 1].min(), hi[2] - roller[..., 2].min() - w * .12]
    crane = [box((0, top + w * .1, -w * .25), (w * .55, w * .2, w * .75)), tube([(-w * .18, top + w * .15, -w * .4), (-w * .18, top + w * .62, w * .05), (-w * .18, top + w * .5, w * .85)], w * .045, 8),
             tube([(-w * .18, top + w * .5, w * .85), (-w * .18, top + w * .22, w * .98)], w * .03, 6), box((w * .16, top + w * .36, -w * .2), (w * .06, w * .35, w * .06)),
             box((w * .16, top + w * .56, -w * .2), (w * .24, w * .12, w * .14)), tube([(w * .2, top, -w * .6), (w * .2, top + w * .85, -w * .6)], w * .008, 5)]
    s.add(join(hull, roller, *crane), (-52, 17), (6, 16, 142, 90))
    for r in (5, 9, 13):
        s.arc((132, 26), r, -80, -10, weight=.6)


@source("mod: landcruiser")
def sp_land_land_cruiser(s):
    s.add(model("landcruiser"), (-60, 13), (6, 4, 155, 86)).measure(12, 149, 93, (46, 80, 115))


@source("mod: electromagnetic howitzer (railgun on the Msta's carriage)")
def sp_land_super_heavy_howitzer(s):
    s.add(model("em_howitzer"), (-66, 12), (6, 6, 155, 90), crease=40)


@source("mod: mobile electromagnetic howitzer (Akatsiya and railgun)")
def sp_land_self_propelled_super_heavy_howitzer(s):
    s.add(model("em_spg"), (-58, 14), (6, 8, 155, 90), crease=42)


@source("own shape: inclined mass driver")
def sp_land_multi_charge_large_caliber_gun(s):
    parts = [box((x, 0, 0), (.16, .5, 22)) for x in (-.42, .42)] + [ring(1.15, .22, z, 24) for z in np.arange(-9.5, 10.6, 2.)] + [box((0, -1.25, 0), (.9, .3, 22))]
    rail = moved(join(*parts), turn=(-20, 0, 0), to=(0, 5.0, 0))
    legs = []
    for z in (-6, -1, 4, 9):
        y = 5.0 - 1.35 + z * math.tan(math.radians(20))
        legs += [tube([(x * .4, y, z), (x * 1.7, 0, z)], .13, 6) for x in (-1, 1)] + [tube([(-1.1, y * .5, z), (1.1, y * .5, z)], .08, 6)]
    base = [box((0, .0, 0), (5, .25, 24)), box((0, 1.0, -9.8), (4, 2, 3.6)), box((2.9, .8, -5), (1.6, 1.6, 2.4)), box((2.9, .8, -1.8), (1.6, 1.6, 2.4))]
    s.add(join(rail, *legs, *base), (-64, 14), (6, 6, 150, 88))
    s.line([(146, 10), (158, 4)], .5, dash=(3, 2))


@source("mod: heavy tank turret (Siegebreaker); own bunkers and radar")
def sp_land_stronghold_network(s):
    turret = model("heavy_tank", only=("turret", "gun")) - [0, 1.25, 0]
    bunker = join(lathe([(-1.5, 3.5), (-.35, 3.1), (0, 2.5), (0, 0)], 8), lathe([(0, 1.75), (.12, 1.75), (.12, 0)], 32), box((0, -.9, 3.2), (1.5, .3, .7)))
    post = join(bunker, moved(turret, 1.0, to=(0, .12, 0)))
    mast = join(lathe([(-1.5, 2.2), (-.3, 1.9), (0, 1.5), (0, 0)], 8), tube([(0, 0, 0), (0, 2.6, 0)], .13, 8),
                moved(lathe([(0, .1), (.2, .7), (.65, 1.35), (.58, 1.35), (.15, .6)], 24), turn=(62, 0, 0), to=(0, 2.6, 0)))
    view = (-52, 16)
    s.add(moved(post, turn=(0, 12, 0)), view, (6, 8, 60, 44)).add(moved(mast, turn=(0, -20, 0)), view, (106, 6, 146, 46)).add(post, view, (44, 34, 152, 92))
    for path in ([(60, 34), (76, 40)], [(108, 40), (98, 46)], [(60, 24), (104, 24)]):
        s.line(path, .6, dash=(3, 2))


@source("own shape: supply ship")
def sp_naval_support_ships(s):
    s.add(supply_ship(), (-66, 13), (6, 16, 155, 80))
    wave(s, 88)


@source("mod: destroyer; own supply ship and hoses")
def sp_naval_underway_replenishment(s):
    tanker = supply_ship(10)
    escort = moved(centred(model("destroyer"), 8.4), to=(4.3, .35, .4))
    s.add(join(tanker, escort), (-38, 27), (5, 5, 156, 92))
    for z in (.2, 2.0):
        a, b = np.array(s.place((1.4, 1.4, z))), np.array(s.place((3.95, .9, z)))
        for sag in (0, 7):
            t = np.linspace(0, 1, 30)[:, None]
            s.line(a + (b - a) * t + np.array([0, 1]) * sag * 4 * t * (1 - t), .95, over=True)


@source("own shape: reactor, pipes and turbine")
def sp_lok_atomic_engines(s):
    vessel = join(lathe([(-1.5, 0), (-1.45, .6), (-1.1, 1.0), (1.1, 1.0), (1.1, 1.12), (1.3, 1.12), (1.3, 1.0), (1.75, .6), (1.85, 0)], 32),
                  *[moved(lathe([(1.7, .09), (2.5, .09), (2.5, 0)], 8), to=(r * math.cos(a), 0, r * math.sin(a))) for r, a in ((0, 0), (.4, 0), (.4, 2.1), (.4, 4.2))])
    boiler = moved(lathe([(-1.5, 0), (-1.4, .45), (.4, .45), (.8, .68), (1.7, .68), (2.0, 0)], 24), to=(0, .1, 2.6))
    turbine = join(lathe([(4.0, 0), (4.0, .5), (4.3, .5), (6.3, 1.15), (6.5, 1.15), (6.5, .4), (6.9, .4), (6.9, .8), (9.0, .8), (9.0, .25), (10.2, .25), (10.2, 0)], 32, axis="z"),
                   *[ring(r, .06, z) for r, z in ((.72, 4.7), (.92, 5.3), (1.12, 5.9), (.92, 7.3), (.92, 8.0), (.92, 8.7))]) - [0, .55, 0]
    pipes = [tube([(0, .7, .9), (0, .7, 2.2)], .16, 10), tube([(0, -.8, .9), (0, -.8, 2.2)], .16, 10), tube([(0, 2.0, 2.6), (0, 2.5, 2.7), (0, 2.5, 4.0), (0, 2.2, 4.4), (0, 0, 4.4)], .16, 10)]
    s.add(join(vessel, boiler, turbine, *pipes, box((0, -1.85, 4.4), (2.2, .2, 11.8))), (-70, 14), (6, 20, 148, 88)).symbol("nuclear")


@source("mod: power armor; own reactor pack")
def sp_lok_nuclear_backpacks(s):
    pack = [box((0, 5.6, -1.15), (1.5, 1.9, .6)), box((0, 6.75, -1.1), (1.0, .4, .45))]
    pack += [moved(lathe([(4.7, 0), (4.8, .3), (6.4, .3), (6.6, .2), (6.6, 0)], 18), to=(x, 0, -1.6)) for x in (-.42, .42)]
    pack += [tube([(x * .7, 6.4, -1.2), (x * 1.15, 6.3, -.9), (x * 1.2, 5.6, -.3)], .09, 8) for x in (-1, 1)]
    armour = model("power_armor")
    s.add(join(armour, *pack), (-148, 12), (14, 4, 74, 94), crease=42)
    s.add(join(*pack), (-148, 12), (90, 28, 130, 84))
    a = (60, 32)
    s.line([a, (76, 32), (88, 48)], .55, dash=(3, 2), over=True).symbol("nuclear")


def wave(s, y, weight=.6, x0=5, x1=156):
    x = np.linspace(x0, x1, 200)
    return s.line(np.stack([x, y + 1.6 * np.sin(x * .55)], -1), weight)


@source("mod: ballistic submarine (TK-17); own missile")
def sp_naval_nuclear_missile_submarine(s):
    s.add(model("ballistic_submarine"), (-72, 9), (5, 54, 150, 92))
    missile = lathe([(0, .0), (0, .5), (4.4, .5), (4.4, .46), (6.3, .46), (7.2, .2), (7.4, 0)], 24)
    s.add(join(missile, *[lathe([(y - .03, .5), (y, .54), (y + .03, .5)], 24) for y in (.4, 2.2, 4.4)]), (0, 8, 14), (94, 3, 116, 44))
    for dx in (-3, 0, 3):
        s.line([(97 + dx, 47), (94.5 + dx, 57)], .55, dash=(3, 2))
    wave(s, 51, .55, 5, 86), wave(s, 51, .55, 110, 156)
    s.symbol("nuclear")


@source("mod: supercarrier (Shtorm) and heavy fighter (F-15)")
def sp_naval_modern_carrier(s):
    deck, jet = .56, centred(model("heavy_fighter"), 1.0)
    spots = [(.6, -4.1, 0), (-.3, -2.6, 0), (.45, .6, 0), (-.45, 1.7, 0), (.35, 3.2, 0)]
    jets = [moved(jet, turn=(0, a, 0), to=(x, deck + .1, z)) for x, z, a in spots]
    s.add(join(model("supercarrier"), *jets), (-54, 28), (4, 6, 157, 92), crease=40, gap=.012)


@source("mod: super-heavy battleship (New Hampshire)")
def sp_naval_super_heavy_battleship(s):
    s.add(model("super_heavy_battleship"), (-60, 15), (4, 6, 157, 84), crease=24, gap=.008)
    wave(s, 90)


@source("mod: armored blimp carrier")
def sp_lok_vacuum_airship_refurbishment(s):
    s.add(model("armored_blimp_carrier", without=[f"Jet{k}" for k in range(1, 8)]), (-58, 16), (4, 6, 157, 88), crease=45)


@source("own shape: dilution refrigerator")
def sp_lok_quantum_computing(s):
    parts, decks = [], ((4.6, 2.0), (3.4, 1.75), (2.3, 1.5), (1.3, 1.25), (.45, 1.0))
    for y, r in decks:
        parts.append(lathe([(y - .07, 0), (y - .07, r), (y + .07, r), (y + .07, 0)], 40))
    for (y, _), (low, r) in zip(decks, decks[1:]):
        parts += [tube([(r * .86 * math.cos(a), low, r * .86 * math.sin(a)), (r * .86 * math.cos(a), y, r * .86 * math.sin(a))], .055, 6) for a in np.arange(0, 6.2, math.pi / 4)]
        t = np.linspace(0, 6 * np.pi, 60)
        parts.append(tube(np.stack([.42 * np.cos(t), low + .15 + (y - low - .3) * t / t[-1], .42 * np.sin(t)], -1), .045, 6))
    parts += [lathe([(-1.5, 0), (-1.5, .55), (.4, .55)], 28), lathe([(-1.62, 0), (-1.62, .3), (-1.5, .3)], 20)]
    s.add(join(*parts), (20, 8), (42, 3, 119, 95))
    for side, x in ((-1, 34), (1, 127)):  # A small circuit on each side.
        for k, y in enumerate((30, 49, 68)):
            end = x - side * 0
            s.line([(end, y), (end + side * 18, y)], .6)
            c = end + side * (6 + 6 * ((k + (side > 0)) % 2))
            s.line([(c - 3, y - 3), (c + 3, y - 3), (c + 3, y + 3), (c - 3, y + 3), (c - 3, y - 3)], .8, over=True)
        s.line([(x + side * 15, 30), (x + side * 15, 68)], .5)


@source("game: nuclear missile")
def sp_lok_exo_atmospheric_ballistics(s):
    s.arc((66, 262), 190, 215, 325, weight=.95).arc((66, 262), 195, 215, 325, weight=.35, dash=(3, 3))
    for area in ((14, 34, 66, 64), (84, 30, 136, 60), (34, 4, 118, 52)):  # The last one is in front.
        s.add(model("nmissile"), (-90, 12, -24), area, gap=.02 if area[0] != 34 else .012)
    for r in (20, 38):
        s.arc((66, 262), 190 - r, 215, 325, weight=.22)
    s.symbol("nuclear")


@source("own shape: satellite")
def sp_lok_orbital_rocketry(s):
    s.add(satellite(), (-28, 20, -14), (34, 8, 142, 68))
    s.arc((80, 266), 190, 235, 305, weight=.95)
    s.arc((80, 84), (92, 22), 165, 375, weight=.5, dash=(4, 3))
    for x, y in ((16, 66), (147, 69)):
        s.add(satellite(), (-28, 20, -14), (x - 9, y - 6, x + 9, y + 6), crease=70, gap=.2, weights=(.9, .5, .3))


@source("own shape: landing booster")
def sp_lok_reusable_rocketry(s):
    s.add(booster() * [1.55, 1, 1.55], (0, 8, 0), (78, 4, 134, 86), crease=40)
    s.add(booster()[: 28 * 2 * 4 + 40] * [1.55, 1, 1.55], (0, 6, 38), (10, 6, 50, 44), weights=(.7, .5, .3), crease=60)
    s.arc((50, 60), (54, 46), -78, -20, weight=.6, dash=(4, 3))
    s.arc((106, 87), (34, 4.5), 0, 360, weight=.85).arc((106, 87), (23, 2.8), 0, 360, weight=.5)
    s.line([(6, 88), (155, 88)], .5)


@source("own shape: domed settlement")
def sp_lok_sustained_offworld_habitation(s):
    def geodesic(c, r):
        ribs = [moved(tube(np.stack([r * 1.01 * np.cos(np.linspace(0, np.pi, 24)), r * 1.01 * np.sin(np.linspace(0, np.pi, 24)), np.zeros(24)], -1), r * .018, 5), turn=(0, a, 0), to=c) for a in range(0, 180, 30)]
        rings = [moved(lathe([(r * math.sin(e) - .02, r * math.cos(e)), (r * math.sin(e), r * math.cos(e) * 1.03), (r * math.sin(e) + .02, r * math.cos(e))], 36), to=c) for e in (.45, .9)]
        return join(dome(c, r, rings=10, sides=36), lathe([(0, r * 1.12), (.25, r * 1.12), (.25, r)], 36) + np.array(c, float), *ribs, *rings)
    pod = lambda a, b, r=.45: tube([a, b], r, 14)
    lander = moved(join(lathe([(.7, .55), (3.6, .55), (4.6, .3), (5.1, 0)], 24), lathe([(.3, .4), (.7, .25)], 16), *[moved(tube([(.5, 1.5, 0), (1.15, 0, 0)], .07, 6), turn=(0, 90 * k + 30, 0)) for k in range(4)]), to=(7.4, 0, -2.2))
    dish = moved(join(lathe([(0, .05), (.15, .5), (.5, .95), (.45, .95), (.1, .45)], 24)), turn=(-50, 30, 0), to=(-5.4, 1.5, 1.2))
    parts = [geodesic((0, 0, 0), 2.7), geodesic((-3.9, 0, -1.6), 1.6), geodesic((4.0, 0, .9), 1.5), pod((-2.6, .5, -1), (-1.5, .5, -.6)), pod((2.4, .5, .5), (3.0, .5, .6)),
             lander, dish, tube([(-5.4, 0, 1.2), (-5.4, 1.5, 1.2)], .08, 6)]
    parts += [moved(box((0, 0, 0), (1.5, .07, .9)), turn=(35, 0, 0), to=(1.2 + 1.8 * k, .5, 3.6)) for k in range(3)]
    s.add(join(*parts), (0, 15), (5, 12, 156, 86))
    s.arc((26, 17), 9, 0, 360, weight=.8).arc((31, 15), 9, 95, 240, weight=.4)


@source("own shape: nuclear thermal engine")
def sp_lok_atomic_rocketry(s):
    cut = dict(start=238, sweep=225, axis="z")
    a = np.linspace(0, 1, 14)
    bell = [(-1.6 - 3.6 * k, .32 + 1.35 * k ** .62) for k in a]
    parts = [lathe(bell, 40, axis="z"), *[lathe([(z - .04, r), (z, r + .08), (z + .04, r)], 40, axis="z") for z, r in bell[2::2]],
             lathe([(-1.6, .32), (-1.0, .95), (2.2, .95), (2.2, .88), (-1.0, .88)], 40, **cut), lathe([(-.8, 0), (-.8, .7), (1.8, .7), (1.8, 0)], 28, axis="z"),
             lathe([(2.2, .95), (2.7, .5), (3.4, .4), (3.4, 0)], 28, axis="z"), ring(1.03, .08, 2.1), ring(1.03, .08, -.95),
             lathe([(4.6, 0), (4.7, .8), (5.4, 1.45), (6.4, 1.75), (9.6, 1.75), (9.6, 0)], 40, axis="z"), ring(1.81, .06, 6.5), ring(1.81, .06, 8.0)]
    for k in range(6):
        t = k * math.pi / 3 + .3
        parts.append(tube([(.45 * math.cos(t), .45 * math.sin(t), 3.0), (1.3 * math.cos(t), 1.3 * math.sin(t), 5.3)], .06, 6))
    for k in range(7):
        t = k * math.pi / 3
        r = .42 if k else 0
        parts.append(moved(lathe([(1.8, .12), (1.95, .12), (1.95, 0)], 10, axis="z"), to=(r * math.cos(t), r * math.sin(t), 0)))
    parts += [moved(lathe([(3.4, 0), (3.4, .28), (4.3, .28), (4.3, 0)], 16, axis="z"), to=(.55, .55, 0)), tube([(.55, .55, 3.4), (1.2, .8, 2.6), (1.2, .8, -1.2), (.5, .4, -1.8)], .08, 8)]
    s.add(join(*parts), (-66, 14), (5, 16, 146, 88)).symbol("nuclear")


@source("own shapes: robot hound and drone")
def sp_lok_autonomous_combat_assistance(s):
    s.add(robot_dog(), (-48, 14), (12, 26, 94, 91)).add(quadcopter(), (-35, 24), (98, 8, 154, 42))
    for r in (7, 12, 17):
        s.arc((74, 24), r, -70, -5, weight=.55)
    s.line([(126, 45), (126, 86)], .4, dash=(3, 3)).arc((126, 87), (17, 3), 0, 360, weight=.6)


@source("own shape: tokamak")
def sp_nuclear_reactor(s):
    t = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    # D-shaped coil, inner leg straight.
    d = np.stack([np.maximum(1.15, 2.6 + 1.75 * np.cos(t + .25 * np.sin(t))), 2.15 * np.sin(t)], -1)
    parts = [lathe([(-2.9, 0), (-2.9, .75), (2.9, .75), (2.9, 0)], 28)]
    parts += [lathe([(y - .16, .75), (y - .16, .85), (y + .16, .85), (y + .16, .75)], 28) for y in np.arange(-2.4, 2.5, .8)]
    for a in range(0, 360, 24):
        if a in (72, 96):  # Two coils left out, to see the plasma ring.
            continue
        c, n = math.radians(a), .17
        side = np.array([-math.sin(c), 0, math.cos(c)]) * n
        path = np.stack([d[:, 0] * math.cos(c), d[:, 1], d[:, 0] * math.sin(c)], -1)
        inner = np.stack([(2.62 + (d[:, 0] - 2.62) * .84) * math.cos(c), d[:, 1] * .84, (2.62 + (d[:, 0] - 2.62) * .84) * math.sin(c)], -1)
        parts.append(B.grid(np.stack([path + side, path - side, inner - side, inner + side]), close_u=True, close_v=True))
    u = np.linspace(0, 2 * np.pi, 72, endpoint=False)
    parts.append(tube(np.stack([2.6 * np.cos(u), 0 * u, 2.6 * np.sin(u)], -1), .95, 20, closed=True))
    parts += [lathe([(y - .13, r), (y - .13, r + .3), (y + .13, r + .3), (y + .13, r), (y - .13, r)], 48) for y, r in ((2.55, 2.4), (-2.55, 2.4), (1.5, 4.35), (-1.5, 4.35))]
    parts.append(lathe([(-3.2, 0), (-3.2, 4.7), (-2.95, 4.7), (-2.95, 0)], 48))
    s.add(join(*parts), (5, 24), (22, 4, 132, 94), crease=40).symbol("nuclear")


ORDER = [n for n in SOURCES]


# --- Commands -------------------------------------------------------------------------------------------------
def pose():
    CACHE.mkdir(parents=True, exist_ok=True)
    jobs = [dict(name=n, mesh=str(m), idle=str(a) if a else None, out=str(CACHE / f"{n}.npz")) for n, (m, a) in MODELS.items()]
    listing = CACHE / "jobs.json"
    listing.write_text(json.dumps(jobs))
    run = subprocess.run([BLENDER, "-b", "--python-exit-code", "1", "-P", str(Path(__file__).with_name("project_icons_blender.py")), "--", str(listing)],
                         capture_output=True, text=True, errors="replace")
    if run.returncode:
        raise SystemExit((run.stdout + run.stderr)[-2000:])
    print("Posed", len(jobs), "models")


def draw(name):
    s = Sheet()
    globals()[name](s)
    s.image().save(OUTPUT / f"{name}.png")
    return name


def current_icons():
    """Project to the texture that it uses now."""
    import re
    sprites = dict(re.findall(r'name = "(GFX_\w+)"\s*texture[fF]ile = "([^"]+)"', (ROOT / "interface/LOK_special_project_icons.gfx").read_text(encoding="utf-8-sig")))
    out = {}
    for path in (ROOT / "common/special_projects/projects").glob("*.txt"):
        for name, icon in re.findall(r"^(sp_\w+) = \{.*?^\ticon = (\w+)", path.read_text(encoding="utf-8-sig"), re.M | re.S):
            out[name] = sprites.get(icon, f"{ICONS}/{icon.removeprefix('GFX_')}.dds")
    return out


def names():
    import re
    out = {}
    for path in (ROOT / "localisation/english").rglob("*.yml"):
        out.update(re.findall(r'^ (sp_\w+):\d* "([^"$]+)"', path.read_text(encoding="utf-8-sig"), re.M))
    return out


def sheet():
    """Now and proposed, twice the size in the game, on the blueprint paper of the project window."""
    now, label = current_icons(), names()
    label["sp_land_multi_charge_large_caliber_gun"] = "Fixed mass driver"
    paper = Image.open(GAME / "gfx/interface/special_project/blueprint_bg_straight.dds").convert("RGBA").resize((322, 196))
    cols, w, h = 3, 660, 246
    image = Image.new("RGB", (cols * w + 10, h * -(-len(ORDER) // cols) + 34), (27, 30, 34))
    pen = ImageDraw.Draw(image)
    pen.text((10, 8), "Left: icon now. Right: proposal. Twice the size in the game.", fill=(230, 230, 230), font_size=16)
    for i, name in enumerate(ORDER):
        x, y = 10 + i % cols * w, 34 + i // cols * h
        old = next(p for p in (ROOT / now[name], GAME / now[name]) if p.exists())
        for k, icon in enumerate((old, OUTPUT / f"{name}.png")):
            tile = paper.copy()
            tile.alpha_composite(Image.open(icon).convert("RGBA").resize((322, 196), Image.LANCZOS))
            image.paste(tile.convert("RGB"), (x + k * 324, y + 40))
        pen.text((x, y + 2), label.get(name, name), fill=(255, 215, 120), font_size=17)
        pen.text((x, y + 23), SOURCES[name], fill=(165, 172, 180), font_size=13)
    image.save(OUTPUT / "review.png")
    print("Wrote", OUTPUT / "review.png")


def install(names):
    """A project with a sprite of the mod gets its own file. One with the base game's sprite replaces the game's file by name."""
    scripts = "".join(p.read_text("utf-8-sig") for p in sorted((ROOT / "common/special_projects/projects").glob("*.txt")))
    path = ROOT / "interface/LOK_special_project_icons.gfx"
    text = path.read_bytes().decode("utf-8")
    for name in names:
        sprite = re.search(rf"^{name}\s*=\s*\{{.*?^\ticon\s*=\s*(\w+)", scripts, re.M | re.S)[1]
        entry = re.compile(rf'(name\s*=\s*"{sprite}"\s*texture[Ff]ile\s*=\s*")[^"]+')
        file = f"{name}.dds"
        if entry.search(text):
            file = f"lok_{name.replace('sp_lok_', 'sp_')}.dds"
            text = entry.sub(rf"\g<1>{ICONS}/{file}", text)
        else:
            assert sprite == f"GFX_{name}" and (GAME / ICONS / file).exists(), (name, sprite)
        Image.open(OUTPUT / f"{name}.png").convert("RGBA").save(ROOT / ICONS / file)
        print("Wrote", file)
    path.write_bytes(text.encode("utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("stage", choices=["pose", "draw", "install"])
    parser.add_argument("only", nargs="*", metavar="NAME")
    args = parser.parse_args()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    if args.stage == "pose":
        return pose()
    if args.stage == "install":
        return install(args.only or ORDER)
    with ProcessPoolExecutor(6) as pool:
        print("Drew", len(list(pool.map(draw, args.only or ORDER))))
    sheet()


if __name__ == "__main__":
    main()
