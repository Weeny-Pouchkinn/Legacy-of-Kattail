"""Building icons in the base game's style: flat silhouettes with the orange gradient, 46 by 46 pixels.

    python agent_tools/building_icons.py draw      frames and the review sheet, nothing in the mod changes
    python agent_tools/building_icons.py install   writes building_icon_strip.dds

Output: agent_tools/output/building_icons. Every new icon is a function below, drawn from plain shapes in
icon pixels. FRAMES gives the source of each frame: a function here or a frame of the base game's strip.
building_icon_empty.png is the empty tile of the base game's icons.

Style, measured on the base game's strip: one gradient for each object over its own height, details cut out
down to the tile, a dark gap between overlapping objects, a soft shadow and at most one accent colour.
"""
import argparse
import math
import os
from pathlib import Path
import struct

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
GAME = Path(os.environ.get("HOI4_ROOT", "C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV"))
STRIP = "gfx/interface/buildings/building_icon_strip.dds"
OUTPUT = ROOT / "agent_tools/output/building_icons"
N, K = 46, 16  # Icon size and supersampling.
# Colours from top to bottom, sampled from the base game's strip.
ORANGE = [(252, 203, 70), (250, 182, 42), (249, 159, 34), (247, 133, 28), (246, 110, 21), (246, 91, 14)]
STEEL = [(212, 212, 208), (168, 168, 166), (122, 122, 122), (92, 92, 92)]
SILVER = [(226, 226, 224), (176, 176, 174)]
GREEN = [(146, 196, 112), (112, 166, 82), (82, 142, 54), (62, 116, 40)]
RED = [(255, 176, 150), (244, 92, 70), (226, 56, 44)]
OIL = [(150, 154, 164), (78, 82, 92), (34, 36, 42)]
PLASMA = [(206, 236, 255), (250, 253, 255), (150, 204, 250)]
YELLOW = [(255, 240, 160), (255, 222, 96), (252, 196, 50)]
BLUE = [(168, 200, 236), (119, 165, 210), (88, 128, 200)]


class Ink:
    """One object: a mask and a gradient."""

    def __init__(self, colours=ORANGE):
        self.colours, self.mask = colours, Image.new("L", (N * K, N * K))
        self.d = ImageDraw.Draw(self.mask)

    def poly(self, *pts, on=1):
        self.d.polygon([(x * K, y * K) for x, y in pts], fill=255 * on)
        return self

    def rect(self, x0, y0, x1, y1, on=1):
        self.d.rectangle((x0 * K, y0 * K, x1 * K - 1, y1 * K - 1), fill=255 * on)
        return self

    def oval(self, cx, cy, rx, ry=None, on=1):
        ry = ry or rx
        self.d.ellipse(((cx - rx) * K, (cy - ry) * K, (cx + rx) * K, (cy + ry) * K), fill=255 * on)
        return self

    def line(self, *pts, w=1, on=1):
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            n = math.hypot(x1 - x0, y1 - y0) or 1
            dx, dy = -(y1 - y0) / n * w / 2, (x1 - x0) / n * w / 2
            self.poly((x0 + dx, y0 + dy), (x1 + dx, y1 + dy), (x1 - dx, y1 - dy), (x0 - dx, y0 - dy), on=on)
        for x, y in pts[1:-1]:
            self.oval(x, y, w / 2, on=on)
        return self

    def arc(self, cx, cy, r, a0, a1, w=1, ry=None, on=1):
        ry = ry or r
        a = np.radians(np.linspace(a0, a1, 40))
        return self.line(*zip(cx + r * np.cos(a), cy + ry * np.sin(a)), w=w, on=on)

    def paint(self):
        """Colour and coverage at icon size."""
        m = np.asarray(self.mask.resize((N, N), Image.BOX), float) / 255
        ys = np.where(np.asarray(self.mask).any(1))[0] / K
        t = np.clip((np.arange(N) + .5 - ys[0]) / max(ys[-1] - ys[0], 1), 0, 1)
        stops = np.linspace(0, 1, len(self.colours))
        c = np.stack([np.interp(t, stops, [s[i] for s in self.colours]) for i in range(3)], 1)
        return np.repeat(c[:, None], N, 1), m


def compose(*inks, gap=1):
    """Objects from back to front on the empty tile. Each cuts a gap into those behind it."""
    for i, front in enumerate(inks):
        if gap:
            wide = front.mask.filter(ImageFilter.GaussianBlur(gap * K / 2)).point(lambda v: 255 if v > 8 else 0)
            for back in inks[:i]:
                back.mask.paste(ImageChops.subtract(back.mask, wide))
    tile = np.asarray(Image.open(Path(__file__).with_name("building_icon_empty.png")).convert("RGBA"), float)
    rgb, alpha = tile[..., :3].copy(), tile[..., 3:]
    whole = Image.new("L", (N * K, N * K))
    for ink in inks:
        whole = ImageChops.lighter(whole, ink.mask)
    shade = np.asarray(whole.filter(ImageFilter.GaussianBlur(1.4 * K)).resize((N, N), Image.BOX), float) / 255
    rgb *= 1 - .75 * np.clip(shade * 1.3, 0, 1)[..., None]
    for ink in inks:
        c, m = ink.paint()
        rgb = rgb * (1 - m[..., None]) + c * m[..., None]
    return Image.fromarray(np.concatenate([rgb, alpha], 2).round().clip(0, 255).astype("uint8"), "RGBA")


def turned(pts, angle, at):
    """Points around the origin, turned (degrees, clockwise on screen) and moved."""
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return [(at[0] + x * c - y * s, at[1] + x * s + y * c) for x, y in pts]


def smoke(ink, x, y, s=1.0):
    for dx, dy, r in ((0, 0, 1.5), (1.7, -1.8, 2), (4.3, -2.6, 2.4), (7.2, -3.0, 1.8)):
        ink.oval(x + dx * s, y + dy * s, r * s)
    return ink


def tower(ink, cx, top, bottom, r):
    """Cooling tower."""
    left, h = [], bottom - top
    for t in np.linspace(0, 1, 30):
        left.append((r * (.60 + .40 * abs((t - .28) / .72) ** 1.7 if t > .28 else .60 + .08 * ((.28 - t) / .28) ** 2), top + h * t))
    return ink.poly(*[(cx - x, y) for x, y in left], *[(cx + x, y) for x, y in reversed(left)])


def trefoil(ink, cx, cy, r, on=0):
    for a in (90, 210, 330):
        ink.poly((cx, cy), *[(cx + r * math.cos(math.radians(a + d)), cy + r * math.sin(math.radians(a + d))) for d in range(-30, 31, 5)], on=on)
    ink.oval(cx, cy, r * .36, on=1 - on)
    return ink.oval(cx, cy, r * .2, on=on)


def missile(ink, at, angle, length, r):
    """Nose up at 0 degrees, centred on its tail."""
    nose = [(r * math.sqrt(max(0, 1 - t ** 1.6)), -length + 3.2 * r * (1 - t)) for t in np.linspace(0, 1, 12)]
    ink.poly(*turned([(r, 0), *nose, *[(-x, y) for x, y in reversed(nose)], (-r, 0)], angle, at))
    return ink.poly(*turned([(-r, -3 * r), (-2.1 * r, -.8 * r), (-2.1 * r, .6 * r), (2.1 * r, .6 * r), (2.1 * r, -.8 * r), (r, -3 * r)], angle, at))


def bolt():
    """The same lightning bolt in the same place on every power plant. Goes last in compose."""
    return Ink(YELLOW).poly((37.5, 23), (29.5, 33), (34, 33), (31, 41), (41, 30), (36, 30), (40, 23))


def radar():
    dish, waves = Ink(), Ink(SILVER)
    at = (19, 21)
    bowl = [(11.5 * t, 6.5 * (1 - t * t)) for t in np.linspace(-1, 1, 30)]
    dish.poly((17, 24), (20, 26), (25, 37.5), (10, 37.5)).poly((17.6, 30), (18.8, 30), (20.8, 35.3), (14.4, 35.3), on=0)
    dish.poly(*turned(bowl, 45, at))
    feed = turned([(0, -7)], 45, at)[0]
    dish.line(at, feed, w=1.3).oval(*feed, 1.7).rect(7, 37, 28, 39.5)
    for r in (5, 8.5, 12):
        waves.arc(feed[0], feed[1] + .5, r, -75, -5, w=1.6)
    return compose(dish, waves)


def icbm_silo():
    ground, rocket = Ink(), Ink()
    ground.rect(5.5, 25, 15.5, 39.5).rect(30.5, 25, 40.5, 39.5).rect(5.5, 37.3, 40.5, 39.5)
    for s in (-1, 1):  # Hatches, open on their hinges.
        ground.poly(*[(23 + s * x, y) for x, y in ((8.6, 24), (11.4, 24), (17.2, 13.6), (14.4, 12.2))])
        for y in (29, 33):
            ground.rect(*((5.5, y, 12.5, y + 1) if s < 0 else (33.5, y, 40.5, y + 1)), on=0)
    missile(rocket, (23, 34.5), 0, 28, 3.3)
    rocket.rect(18, 15, 28, 16, on=0).rect(18, 23, 28, 24, on=0)
    return compose(ground, rocket, gap=.8)


def fortification():
    base, gun, drone = Ink(), Ink(), Ink(STEEL)
    base.poly((9, 26.5), (37, 26.5), (40, 31), (40, 39.5), (6, 39.5), (6, 31))
    for x in (10, 19.5, 29):
        base.rect(x, 31, x + 7, 33.3, on=0)
    gun.poly((13, 25), (14, 19.5), (18, 17.5), (25, 17.5), (27.5, 20), (28, 25))
    gun.line((25, 20), (39, 15.2), w=1.5).line((25.5, 22.5), (39.6, 17.7), w=1.5)
    gun.rect(16.5, 20.3, 20, 21.8, on=0)
    drone.rect(9, 10, 23, 11.2).poly((12.5, 9.5), (19.5, 9.5), (18.5, 13), (13.5, 13))
    for x in (9.5, 22.5):
        drone.rect(x - .6, 7.5, x + .6, 11.2).rect(x - 4, 7, x + 4, 8.1)
    return compose(base, gun, drone)


def railgun():
    gun, bolt = Ink(), Ink(BLUE)
    at, a = (16, 26), -33
    for s in (-1, 1):
        gun.poly(*turned([(-9, s * 2.3), (28, s * 2.3), (28, s * 4.4), (19, s * 5.2), (-9, s * 5.2)], a, at))
        gun.poly(*turned([(-9, s * 2.3), (-9, s * 6.2), (7, s * 6.2), (7, s * 2.3)], a, at))
    gun.poly(*turned([(-10, -6.2), (-3, -6.2), (-3, 6.2), (-10, 6.2)], a, at))
    gun.poly((13, 29), (22, 28), (28, 36.3), (9, 36.3)).oval(18, 31.3, 1.7, on=0).rect(6, 37.3, 33, 39.5)
    bolt.line(*turned([(-1, 0), (5, -1), (8, 1), (14, -1), (17, 1), (23, -1), (26, .5), (29, 0)], a, at), w=1.4)
    return compose(gun, bolt, gap=0)


def food_silo():
    silo, wheat = Ink(), Ink(GREEN)
    for x0, x1, top in ((6, 15.5, 16), (17, 28, 12)):
        mid = (x0 + x1) / 2
        silo.rect(x0, top, x1, 39.5).poly((x0 - .6, top - .9), (mid - 1, top - 5), (mid + 1, top - 5), (x1 + .6, top - .9))
        for y in range(int(top) + 5, 38, 6):
            silo.rect(x0, y, x1, y + 1, on=0)
    wheat.line((33.5, 40), (33.5, 22), (34, 17), w=1.3)
    for y in (20, 24, 28, 32):
        for s in (-1, 1):
            wheat.poly((33.5, y + 3), (33.5 + s * 1.2, y - .6), (33.5 + s * 4.6, y - 3.2), (33.5 + s * 4.4, y + .8))
    wheat.poly((33.8, 18.5), (32, 15), (33.9, 11), (35.8, 15))
    return compose(silo, wheat)


def hydroponics():
    frame, plant, water = Ink(), Ink(GREEN), Ink(BLUE)
    frame.arc(23, 24, 16.5, 180, 360, w=2).rect(5.5, 24, 7.5, 31).rect(38.5, 24, 40.5, 31)
    for a in (-120, -60):
        x, y = math.cos(math.radians(a)), math.sin(math.radians(a))
        frame.line((23 + 16 * x, 24 + 16 * y), (23 + 12.4 * x, 24 + 12.4 * y), w=1.2)
    frame.rect(5.5, 29, 40.5, 32.5)
    for x in (14, 23, 32):
        big = 1.35 if x == 23 else .9
        plant.line((x, 29), (x, 29 - 9 * big), w=1.2)
        for s in (-1, 1):
            plant.poly((x, 29 - 3.5 * big), (x + s * 2 * big, 29 - 6.8 * big), (x + s * 4.4 * big, 29 - 7.4 * big), (x + s * 3.4 * big, 29 - 4.2 * big))
            plant.poly((x, 29 - 7.5 * big), (x + s * 1.2 * big, 29 - 10.6 * big), (x + s * 3 * big, 29 - 11.4 * big), (x + s * 2.5 * big, 29 - 8.4 * big))
    for y in (35.5, 39):
        xs = np.linspace(5.5, 40.5, 60)
        water.line(*[(x, y - .9 * abs(math.sin((x - 5.5) / 35 * math.pi * 4)) ** .8 + .4) for x in xs], w=1.3)
    return compose(frame, plant, water, gap=.5)


def refinery():
    """Distillation column and pressure sphere, with the oil drop of the base game's icon."""
    works, drop, shine = Ink(), Ink(OIL), Ink(SILVER)
    works.rect(8, 9, 14, 37).oval(11, 9, 3, 2.5).rect(10.3, 5, 11.7, 8)
    for y in (13, 20, 27):  # Platforms.
        works.rect(6, y, 16, y + 1.4).rect(8, y + 1.4, 14, y + 2.2, on=0)
    works.line((14, 10.5), (19.5, 10.5), (19.5, 36), w=1.7)
    works.oval(31, 27.5, 7.6).rect(22, 27, 40, 28, on=0)
    for x in (25, 30, 35):
        works.rect(x, 33, x + 2, 37)
    works.line((19.5, 24), (25, 24), w=1.7).rect(5, 37, 41, 39.5)
    x, y, r = 33, 14.3, 4.7
    a = np.radians(np.linspace(-28, 208, 40))
    drop.poly((x, y - 9.3), *zip(x + r * np.cos(a), y + r * np.sin(a)))
    shine.arc(x, y, r - 1.7, 90, 200, w=1.4)
    return compose(works, drop, shine, gap=0)


def fusion():
    """A small sun held between two reactor coils."""
    coils, sun = Ink(), Ink(PLASMA)
    cx, cy = at = (23, 18)
    coils.oval(*at, 16.5, 13).oval(*at, 12, 10.6, on=0).rect(20, 3, 26, 12, on=0)
    for s in (-1, 1):
        coils.poly(*[(cx + s * x, y) for x, y in ((3, 5), (7, 5), (7, 8.5), (3, 10.5))])  # Tips pointing at the sun.
        for a in (-32, 8):  # Joints between the magnets.
            x, y = s * math.cos(math.radians(a)), math.sin(math.radians(a))
            coils.line((cx + 10.5 * x, cy + 9 * y), (cx + 18 * x, cy + 15 * y), w=1.1, on=0)
    coils.poly((12, 27.5), (34, 27.5), (39, 39.5), (7, 39.5)).oval(*at, 12, 10.6, on=0)
    coils.rect(7, 36, 39, 37, on=0)
    sun.oval(*at, 4.6)
    for k in range(8):
        sun.poly(*turned([(-2, -3.6), (0, -8.3), (2, -3.6)], k * 45, at))
    return compose(coils, sun, bolt())


def nuclear():
    back, front, steam = Ink(), Ink(), Ink(SILVER)
    tower(back, 30.5, 18, 37, 8.5)
    tower(front, 17, 14, 37, 11)
    trefoil(front, 17, 27.5, 4.6)
    front.rect(5, 37.6, 36, 39.5)
    smoke(steam, 14.5, 11.2, 1.0)
    smoke(steam, 29, 15.2, .8)
    return compose(back, front, steam, bolt(), gap=.8)


def combustion():
    plant, fumes = Ink(), Ink(STEEL)
    for x, top in ((9, 13), (16, 16)):
        plant.poly((x, top), (x + 4, top), (x + 4.8, 39.5), (x - .8, 39.5)).rect(x - 1, top + 3, x + 5, top + 4, on=0)
        smoke(fumes, x + 2, top - 2.2, 1.0 if x == 9 else .8)
    plant.poly((6, 24), (22, 24), (22, 18), (29, 18), (29, 22), (36, 22), (36, 39.5), (6, 39.5))
    flame = [(17.1, 25.5), (19.9, 29.2), (21.3, 32.4), (19.9, 35.8), (16.9, 37), (13.9, 35.8), (12.7, 32.6), (14.1, 29.6), (15.3, 31.2), (16.9, 28.8)]
    plant.poly(*flame, on=0).poly(*[(17 + (x - 17) * .42, 36.1 + (y - 36.5) * .45) for x, y in flame])
    return compose(plant, fumes, bolt(), gap=.6)


def solar():
    panel, sun = Ink(), Ink(YELLOW)
    tl, tr, br, bl = (11, 19), (33, 19), (36, 33), (5, 33)
    mix = lambda p, q, t: (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
    panel.poly(tl, tr, br, bl)
    for t in (.25, .5, .75):
        panel.line(mix(tl, tr, t), mix(bl, br, t), w=1, on=0)
    for t in (.3, .63):
        panel.line(mix(tl, bl, t), mix(tr, br, t), w=1, on=0)
    panel.rect(18.5, 33, 21.5, 38).rect(12, 37.3, 28, 39.5)
    sun.oval(32, 11.5, 3.4)
    for a in range(0, 360, 45):
        x, y = math.cos(math.radians(a)), math.sin(math.radians(a))
        sun.line((32 + 5 * x, 11.5 + 5 * y), (32 + 6.8 * x, 11.5 + 6.8 * y), w=1.3)
    return compose(panel, sun, bolt())


def supertensile():
    """Factory and the ring of atoms of the supertensile resource icon."""
    works, ring = Ink(), Ink(BLUE)
    works.poly((6, 39.5), (6, 11), (9, 11), (9.5, 23), (11.5, 23), (12, 11), (15, 11), (15.5, 26), (21, 21.5), (21, 26), (27, 21.5), (27, 26), (33, 21.5), (33, 26), (40, 26), (40, 39.5))
    for x in (11, 18, 25, 32):
        works.rect(x, 32, x + 4, 35, on=0)
    atoms = [(22.3 + (x - 7) * 1.12, 8.5 + (y - 5) * 1.12) for x, y in ((13, 5), (20.3, 5), (21, 13.3), (13.3, 20.5), (6.4, 18.5), (7, 11))]
    works.poly(*atoms, on=0)
    ring.line(*atoms, atoms[0], w=1.7)
    for (x, y), r in zip(atoms, (2.3, 2.7, 2.9, 2.7, 2.3, 2.3)):
        ring.oval(x, y, r)
    return compose(works, ring)


def anti_icbm():
    """Laser turret hitting one of two falling missiles."""
    turret, beam, missiles = Ink(), Ink(RED), Ink(STEEL)
    hit, pivot = (33, 23), (12, 31)
    for x, nose in ((20, 23), (33, 24)):  # Upright and on whole pixels, so that they stay sharp.
        top = nose - 16
        missiles.rect(x - 2, top, x + 2, nose - 4).poly((x - 2, nose - 4), (x + 2, nose - 4), (x + 1.2, nose - 1.2), (x, nose), (x - 1.2, nose - 1.2))
        for s in (-1, 1):  # Swept fins with the tile showing beside the body.
            missiles.poly((x + s * 2, top + 7), (x + s * 5, top + 3), (x + s * 5, top - 1), (x + s * 4, top - 1), (x + s * 2, top + 3))
        missiles.rect(x - 2, nose - 6, x + 2, nose - 5, on=0)
    a = math.degrees(math.atan2(hit[1] - pivot[1], hit[0] - pivot[0]))
    turret.poly((6, 35), (8, 29), (16, 29), (18, 35)).oval(*pivot, 4.5)
    turret.poly(*turned([(0, -2), (9.5, -2), (9.5, 2), (0, 2)], a, pivot)).oval(*pivot, 1.5, on=0)
    turret.rect(5, 36, 41, 39.5)
    beam.line(turned([(10.8, 0)], a, pivot)[0], hit, w=1.9)
    for k in range(8):
        beam.poly(*turned([(0, -1.5), (5.5 if k % 2 else 3.8, 0), (0, 1.5)], k * 45, hit))
    return compose(turret, missiles, beam, gap=.5)


def space_center():
    """Rocket with two boosters beside its service tower, and a satellite in orbit. Gaps are on whole pixels."""
    pad, rocket, satellite = Ink(), Ink(), Ink(BLUE)
    for x in (6, 11):
        pad.rect(x, 13, x + 1, 37)
    for y in (13, 19, 25, 31):  # Lattice.
        pad.rect(6, y, 12, y + 1).line((6.8, y + 6), (11.2, y + 1), w=1)
    pad.rect(8.5, 8, 9.5, 13).rect(12, 15, 18, 16).rect(5, 37, 41, 39.5)
    nose = [(3 * (1 - t * t), 15 - 8.5 * t) for t in np.linspace(0, 1, 20)]
    rocket.poly(*[(22 + x, y) for x, y in nose], *[(22 - x, y) for x, y in reversed(nose)], (19, 33), (25, 33))
    rocket.poly((21, 33), (23, 33), (24.5, 36), (19.5, 36))
    for x in (16.5, 27.5):
        rocket.poly((x - 1.5, 33), (x - 1.5, 23), (x, 18.5), (x + 1.5, 23), (x + 1.5, 33)).poly((x - 1, 33), (x + 1, 33), (x + 1.8, 35.5), (x - 1.8, 35.5))
    rocket.rect(19, 16, 25, 17, on=0).rect(18, 25, 26, 26).rect(19, 28, 25, 29, on=0)
    satellite.rect(33, 10, 36, 15).rect(31, 12, 38, 13)
    for x in (28, 37):
        satellite.rect(x, 10, x + 4, 15).rect(x, 12, x + 4, 13, on=0)
    satellite.poly((32, 18), (37, 18), (35.5, 16), (33.5, 16)).rect(34, 15, 35, 17)
    return compose(pad, rocket, satellite, gap=.5)


# Frame: (building, source). A number is that frame of the base game's strip.
FRAMES = {i: ("base game", i) for i in range(1, 28)}
FRAMES |= {1: ("Industrial Complex", 1), 2: ("Manufacturing Center", 2), 10: ("Synthetic Refinery", refinery), 11: ("Radar Array", radar), 12: ("I.C.B.M. Silo", icbm_silo),
           23: ("Autonomous Fortification Network", fortification), 24: ("Railgun Emplacement", railgun), 28: ("Food Silo", food_silo), 29: ("Hydroponics Farm", hydroponics),
           30: ("Fusion Power Plant", fusion), 31: ("Nuclear Power Plant", nuclear), 32: ("Supertensile Workshop", supertensile), 33: ("Anti-ICBM Network", anti_icbm),
           34: ("Combustion Plant", combustion), 35: ("Solar Farm", solar), 36: ("Naval Supply Hub", 28), 37: ("Naval Headquarters", 29), 38: ("Space Center", space_center)}


def cut(path):
    im = Image.open(path).convert("RGBA")
    return [im.crop((x, 0, x + N, N)) for x in range(0, im.width, N)]


def strip():
    game = cut(GAME / STRIP)
    return [source() if callable(source) else game[source - 1] for _, source in (FRAMES[i] for i in sorted(FRAMES))]


def review(frames):
    """Current icon, proposal enlarged and at game size for every changed building, then the whole strip."""
    now = cut(ROOT / STRIP)
    rows = [i for i, (name, _) in FRAMES.items() if name != "base game" and i not in (36, 37)]
    w, h, cols = 390, 200, 4
    lines = -(-len(rows) // cols)
    sheet = Image.new("RGBA", (w * cols, h * lines + 120), (45, 48, 46, 255))
    d = ImageDraw.Draw(sheet)
    for n, i in enumerate(sorted(rows)):
        x, y = n % cols * w + 8, n // cols * h + 6
        d.text((x, y), f"{i}  {FRAMES[i][0]}", fill="white", font_size=15)
        for k, (im, s, dx) in enumerate(((now[min(i, len(now)) - 1], 2, 0), (frames[i - 1], 3, 102), (frames[i - 1], 1, 250))):
            sheet.alpha_composite(im.resize((N * s, N * s), Image.NEAREST), (x + dx, y + 26))
        big = frames[i - 1].resize((92, 92), Image.LANCZOS)
        sheet.alpha_composite(big, (x + 250, y + 78))
    for n, im in enumerate(frames):
        sheet.alpha_composite(im, (8 + n % 33 * N, h * lines + 8 + n // 33 * 50))
    return sheet


def save_dds(frames, path):
    """Uncompressed 32-bit, as the base game's strip."""
    im = Image.new("RGBA", (N * len(frames), N))
    for i, f in enumerate(frames):
        im.paste(f, (i * N, 0))
    head = struct.pack("<4s7I44x", b"DDS ", 124, 0x100F, N, im.width, im.width * 4, 0, 0)
    head += struct.pack("<2I4s5I5I", 32, 0x41, b"\0" * 4, 32, 0xFF0000, 0xFF00, 0xFF, 0xFF000000, 0x1000, 0, 0, 0, 0)
    Path(path).write_bytes(head + im.tobytes("raw", "BGRA"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("draw", "install"))
    command = ap.parse_args().command
    OUTPUT.mkdir(parents=True, exist_ok=True)
    icons = strip()
    if command == "draw":
        review(icons).save(OUTPUT / "review.png")
        for i, icon in enumerate(icons, 1):
            icon.save(OUTPUT / f"{i:02}.png")
        print(OUTPUT / "review.png")
    else:
        save_dds(icons, ROOT / STRIP)
        print("Installed", len(icons), "frames. Set noOfFrames to it in interface/countrystateview.gfx if it changed.")
