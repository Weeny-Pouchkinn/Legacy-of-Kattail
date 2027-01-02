"""Wonder icons in the style of the base game's landmarks: flat silhouettes with one orange gradient.

    python agent_tools/wonder_icons.py      draws every icon and the preview sheet, nothing in the mod changes

Output: agent_tools/output/wonder_icons. Each NN_name.png is 64 by 32 pixels like the base game's
gfx/interface/buildings/historical_buildings/small: the intact landmark, then its ruin.
Every wonder is a function below, drawn from plain shapes in icon pixels (32 by 32, baseline at 28).
Numbers are the `wonder` variable of the state.
"""
import math
from pathlib import Path
import random
import re

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

import building_icons as shapes
from building_icons import GAME, ROOT, Ink, missile, turned

shapes.N = N = 32
K = shapes.K
OUTPUT = ROOT / "agent_tools/output/wonder_icons"
SMALL = GAME / "gfx/interface/buildings/historical_buildings/small"
LOC = ROOT / "localisation/english/global/LOK_wonders_l_english.yml"
SPRITES = ROOT / "interface/LOK_wonder_icons.gfx"
# Top to bottom, sampled from the base game's landmarks.
GRADIENT = [(253, 190, 44), (249, 166, 37), (247, 138, 29), (246, 118, 23), (246, 98, 18)]


def dome(ink, cx, base, r, h=None, on=1):
    """Half an ellipse standing on base."""
    h = h or r
    return ink.poly(*[(cx + r * math.cos(a), base - h * math.sin(a)) for a in np.linspace(0, math.pi, 40)], on=on)


def arch(ink, x0, x1, top, bottom, on=1):
    """Rectangle with a round top."""
    r = (x1 - x0) / 2
    return dome(ink, (x0 + x1) / 2, top + r, r, on=on).rect(x0, top + r, x1, bottom, on=on)


def hexagon(ink, cx, cy, rx, ry=None, on=1, start=0):
    ry = ry or rx
    return ink.poly(*[(cx + rx * math.cos(math.radians(a + start)), cy + ry * math.sin(math.radians(a + start))) for a in range(0, 360, 60)], on=on)


def spike(ink, cx, top, bottom, w, on=1):
    return ink.poly((cx, top), (cx + w / 2, bottom), (cx - w / 2, bottom), on=on)


def katown_pyramid():
    i = Ink().poly((16, 3), (30, 27), (2, 27)).rect(1, 26, 31, 28)
    i.rect(8, 9, 24, 10, on=0).rect(15.5, 11, 16.5, 20, on=0).rect(11, 21.5, 21, 26, on=0)
    for x in (12.2, 15.25, 18.3):
        i.rect(x, 21.5, x + 1.5, 26)
    return [i.rect(11, 21, 21, 22)]


def lionsburg_factory():
    stacks = Ink()
    for x, top in ((15, 7), (19, 3), (23, 8)):
        stacks.poly((x, top + 1), (x + 3, top), (x + 3, 14), (x, 14))
    block = Ink().poly((12, 13), (29, 13), (30, 16), (30, 25), (11, 25), (11, 16)).rect(10, 26, 31, 28)
    for x in (14.5, 17.5, 20.5, 23.5, 26.5):
        block.rect(x, 14.5, x + 1, 18.5, on=0)
    block.rect(14, 20, 28, 21, on=0)
    wheel = Ink().oval(7.5, 21, 6.7).oval(7.5, 21, 4.3, on=0).oval(7.5, 21, 1.8)
    for a in (30, 150, 270):
        wheel.line((7.5, 21), (7.5 + 5 * math.cos(math.radians(a)), 21 + 5 * math.sin(math.radians(a))), w=1.1)
    return [stacks, block, wheel]


def auralian_shipyards():
    yard = Ink().rect(2, 23, 30, 28).rect(3, 7, 7, 24).rect(4, 4, 6, 8).rect(24, 9, 28, 24)
    yard.rect(15, 6, 30, 8.2).poly((26, 2.5), (28.5, 6.5), (23.5, 6.5)).rect(16, 8, 17, 11.5).rect(28, 8, 30, 10.5)
    yard.rect(4.5, 10, 5.5, 20, on=0).line((24.5, 12), (27.5, 16), (24.5, 20), w=.9, on=0)
    for x in (5, 10, 15, 20, 25):
        yard.rect(x, 25, x + 2.5, 26.2, on=0)
    ship = Ink().poly((8.5, 17.5), (23, 17.5), (21, 22), (10.5, 22)).rect(12, 14.5, 18, 18).rect(13.5, 12.5, 15.5, 15)
    return [yard, ship]


def jet(at, angle, s=1.0):
    half = [(0, -6.5), (.9, -3.5), (1, -1.5), (5, 2.6), (5, 3.8), (1.1, 2.8), (1, 4.2), (2.8, 6), (2.8, 6.9), (0, 6.2)]
    return Ink().poly(*turned([(x * s, y * s) for x, y in half + [(-x, y) for x, y in reversed(half)]], angle, at))


def himezulte_airbase():
    base = Ink().poly((6, 11), (10, 11), (11, 22), (5, 22)).poly((3, 6), (13, 6), (11.5, 11), (4.5, 11)).rect(7.5, 2.5, 8.5, 7)
    base.rect(4.8, 7.6, 11.2, 9, on=0)
    hangar = dome(Ink(), 9, 27, 8, 8).rect(1, 26.5, 31, 28)
    dome(hangar, 9, 26.5, 5, 5, on=0)
    for x in (6.4, 8.5, 10.6):
        hangar.rect(x, 21, x + 1, 26.5)
    for x in (19, 23, 27):
        hangar.rect(x, 26.9, x + 2, 27.5, on=0)
    return [base, hangar, jet((21, 9), 62), jet((24, 19), 62)]


def purrlin_exchange():
    """Columned trading hall in front of square office towers."""
    towers = Ink().rect(4, 8, 10, 22).rect(11, 3, 17, 22).rect(19, 6, 27, 22)
    for x, y0 in ((5.4, 10), (7.6, 10), (12.4, 5), (14.6, 5), (20.6, 8), (22.8, 8), (25, 8)):
        towers.rect(x, y0, x + .9, 15, on=0)
    hall = Ink().poly((16, 12), (30, 18), (2, 18)).rect(2, 18, 30, 19.6).rect(1, 26.4, 31, 28).rect(2.5, 25, 29.5, 26)
    for x in (3.5, 8.1, 12.7, 17.3, 21.9, 26.5):
        hall.rect(x, 20, x + 2.2, 25)
    return [towers, hall]


def sudkatzelandisch_university():
    i = arch(arch(Ink(), 5, 13, 3, 26), 19, 27, 3, 26).rect(12, 11, 20, 26).rect(3, 20, 29, 26).rect(1, 26.3, 31, 28)
    for x in (8.3, 22.3):
        i.rect(x, 7, x + 1.4, 18, on=0)
    for y in (13, 15.5, 18):
        i.rect(14, y, 18, y + 1, on=0)
    i.rect(12.6, 11, 13.5, 22, on=0).rect(18.5, 11, 19.4, 22, on=0)
    return [arch(i, 14.2, 17.8, 21.5, 26, on=0)]


def kattensbach_estates():
    i = spike(Ink(), 16, 2, 10, 4).poly((13.5, 8), (18.5, 8), (19.5, 14), (12.5, 14)).poly((11.5, 14), (20.5, 14), (22, 21), (10, 21))
    i.poly((8.5, 20.5), (23.5, 20.5), (25, 26), (7, 26)).rect(3, 25.8, 29, 28)
    for x in (5.5, 26.5):
        spike(i, x, 13, 21, 2.8).rect(x - 1.4, 20.5, x + 1.4, 27)
    for x in (11.3, 20.7):
        spike(i, x, 9.5, 15.5, 2)
    i.rect(15.5, 9.5, 16.5, 12.5, on=0)
    for x in (13.5, 15.5, 17.5):
        arch(i, x, x + 1, 15.5, 19, on=0)
    for x in (10.5, 13, 18, 20.5):
        arch(i, x, x + 1, 22, 24.8, on=0)
    return [arch(i, 14.9, 17.1, 21.8, 28, on=0)]


def frankfurr_institute():
    i = Ink().poly((6, 7), (26, 7), (30, 11), (2, 11)).rect(4, 11, 28, 24).rect(9, 4.8, 13, 8).rect(20.5, 5, 21.5, 8).poly((17.5, 2), (24.5, 5.2), (21.5, 6.6), (18.6, 5.2))
    for y in (12.2, 16):
        i.rect(5.5, y, 26.5, y + 1.8, on=0)
        for x in (9, 15, 21):
            i.rect(x, y, x + 2, y + 1.8)
    wings = Ink().poly((1, 20.5), (11, 20.5), (12.5, 23), (12.5, 28), (1, 28)).poly((31, 20.5), (21, 20.5), (19.5, 23), (19.5, 28), (31, 28))
    wings.rect(3, 23.5, 9, 24.6, on=0).rect(23, 23.5, 29, 24.6, on=0)
    door = Ink().poly((13.4, 21), (18.6, 21), (18.6, 28), (13.4, 28))
    return [i, wings, arch(door, 14.8, 17.2, 23, 28, on=0)]


def tailsbaden_borehole():
    rig = Ink().poly((3.5, 24), (5.5, 4), (8.5, 4), (10.5, 24)).poly((5.5, 2.5), (20.5, 5), (20.5, 7.5), (5.5, 7.5))
    for y0, y1 in ((9, 13), (14, 18), (19, 23)):
        rig.line((6.1, y0), (8.3, y1), w=.9, on=0).line((8.3, y0), (6.1, y1), w=.9, on=0)
    rig.rect(16.8, 7, 19.8, 10.5).rect(17.8, 10, 18.8, 23.5)
    tank = Ink().rect(25, 12, 29, 23).rect(26, 9.5, 28, 13).rect(25, 15, 29, 16, on=0)
    pit = Ink().oval(18, 23.5, 13, 4.6).oval(18, 23, 9.2, 2.6, on=0).poly((17.2, 20), (19.4, 20), (18.3, 25))
    return [rig, tank, pit]


def stronien_hub():
    tunnel = hexagon(Ink(), 8.5, 18, 7.5, start=30)
    hexagon(tunnel, 8.5, 18, 5, start=30, on=0)
    hexagon(tunnel, 8.5, 18, 2.9, start=30)
    gate = Ink().poly((13, 8), (23, 8), (25, 4), (30, 4), (30, 26), (13, 26)).poly((16.5, 11.5), (26.5, 11.5), (26.5, 26), (16.5, 26), on=0)
    gate.poly((18, 13), (25, 13), (25, 26), (18, 26)).rect(21, 13, 22, 26, on=0).rect(18, 17, 25, 18, on=0)
    road = Ink().rect(1, 26, 31, 28)
    for x in (3, 8, 13, 18, 23):
        road.rect(x + .5, 26.7, x + 3, 27.4, on=0)
    return [tunnel, gate, road]


def punchiestadt_orchards():
    i = []
    for cx, cy in ((8, 19.3), (24, 19.3), (16, 24.3)):
        plot = hexagon(Ink(), cx, cy, 7.6, 4.3)
        i.append(hexagon(hexagon(plot, cx, cy, 5.4, 2.9, on=0), cx, cy, 3.2, 1.5))
    house = dome(Ink(), 10.5, 14, 7, 8).rect(3, 13.5, 18, 15.5)
    house.arc(10.5, 14, 3, 180, 360, w=.9, ry=7.8, on=0)
    apple = Ink().oval(23.4, 9, 2.9, 3.5).oval(26.6, 9, 2.9, 3.5).poly((24.2, 5), (25, 6.8), (25.8, 5), on=0).line((25, 6.3), (25.4, 3), w=1)
    return [*i, house, apple.poly((25.6, 4.3), (28.6, 2.5), (28, 4.8))]


def kiffrance_plants():
    smoke = Ink().oval(7, 6.5, 1.5).oval(9.3, 4.8, 1.9).oval(12.3, 3.9, 1.5)
    back = Ink().rect(5, 9, 8, 22).rect(4.4, 9, 8.6, 10.4)
    towers = arch(Ink(), 11, 17, 7, 24).rect(12.3, 11, 15.7, 12, on=0).rect(12.3, 13.5, 15.7, 14.5, on=0)
    right = arch(Ink(), 18.5, 26, 9, 24).rect(25.5, 15, 30, 16.5).rect(28.4, 12, 30, 24)
    right.rect(20.2, 13.5, 24.3, 14.5, on=0)
    works = Ink().poly((2, 20), (10, 20), (11, 18), (22, 18), (23, 21), (30, 21), (30, 24.5), (2, 24.5))
    dome(works, 16, 24.5, 5, 5, on=0)
    dome(works, 16, 24.5, 3.9, 3.9).rect(15.5, 20, 16.5, 24.5, on=0)
    return [smoke, back, towers, right, works, Ink().rect(4, 25.5, 28, 28).rect(8, 26.4, 24, 27.2, on=0)]


def gruyettburg_pharmaceutics():
    slab = Ink().poly((11, 4), (22, 3), (22, 25), (11, 25)).rect(13.2, 3, 14.1, 20, on=0)
    slab.rect(17, 7, 19, 13.5, on=0).rect(14.9, 9.2, 21.1, 11.3, on=0)
    flue = Ink().rect(25, 11, 27.5, 24).rect(25, 13, 27.5, 14, on=0)
    left = dome(Ink(), 8.5, 27, 7.5, 9.5)
    for y in (21, 24):
        left.rect(2.5, y, 14.5, y + .9, on=0)
    return [slab, flue, left, dome(Ink(), 25, 27, 5.5, 7), dome(Ink(), 17, 28, 4, 5), Ink().rect(1, 27, 13, 28).rect(21, 27, 31, 28)]


def unterflusionian_monument():
    """Statue: a katzen with one foot on a cowering humanoid plants a flag."""
    flag = Ink().rect(19.6, 1, 20.9, 20).poly((20.9, 1.6), (24, 2.6), (27, 1.6), (30.5, 2.4), (30.5, 9), (27, 8.2), (24, 9.2), (20.9, 8.2))
    katzen = Ink().oval(11.5, 7.6, 3.3, 2.9).poly((8.2, 6.8), (8.3, 2), (11, 5)).poly((14.8, 6.8), (14.7, 2), (12, 5))
    katzen.poly((9, 10.6), (14, 10.6), (14.2, 18), (8.8, 18))
    katzen.line((13, 11.8), (16.4, 13.4), (20.2, 11.4), w=1.9).line((10, 12), (15, 15.8), (20.2, 14.6), w=1.9)
    katzen.line((10, 17), (9, 21.5), (9.2, 25.8), w=2.5).rect(8, 24.8, 11.4, 26).line((12.8, 17), (16.6, 17.8), (16.8, 20.2), w=2.4).rect(15.8, 19.2, 19, 20.4)
    katzen.line((9.4, 17), (5.4, 18.4), (3.6, 15.6), (4.8, 12.6), w=1.5)
    # On its knees and one elbow, head down, the other arm over it.
    victim = Ink().line((16.4, 22.2), (23.4, 21.6), w=2.8).line((16.2, 22), (19.2, 25.2), w=2.2).rect(14, 24.9, 20, 26)
    victim.line((23.2, 21.8), (23.4, 25.4), w=1.6).rect(22.6, 24.9, 25.4, 26).oval(27.6, 24, 1.9)
    victim.line((23, 21), (26.4, 19.9), (30.2, 21), (30.6, 23), w=1.4)
    return [flag, victim, katzen, Ink().rect(1.5, 26.7, 30.5, 28)]


def charles():
    i = Ink()
    for k, (top, half) in enumerate(((23.2, 13), (18.8, 10.4), (14.4, 7.8), (10, 5.2), (6.4, 2.6))):
        bottom = top + 4.8
        i.rect(16 - half, top + 1.4, 16 + half, bottom)
        n = [7, 5, 4, 3, 1][k]
        for x in np.linspace(16 - half + .9, 16 + half - .9, n) if n > 1 else []:
            i.rect(x - .8, top, x + .8, top + 2)
            spike(i, x, top - 2.2, top + .2, 1.7)
        i.rect(16 - half, bottom - .9, 16 + half, bottom - .2, on=0) if k else None
        for x in np.linspace(16 - half + 2.6, 16 + half - 2.6, max(n - 1, 0)) if 1 < n else []:
            arch(i, x - .45, x + .45, top + 2.3, top + 3.9, on=0)
    return [spike(i, 16, 2, 9, 2.2)]


def rakvir_supercomputer():
    core = arch(Ink(), 11.5, 20.5, 3, 27)
    arch(core, 13.5, 18.5, 5.2, 9, on=0).rect(13.5, 11, 14.5, 27, on=0).rect(17.5, 11, 18.5, 27, on=0)
    core.rect(15.5, 20, 16.5, 27, on=0)
    sides = Ink()
    for s in (-1, 1):
        def m(*p): return [(16 + s * x, y) for x, y in p]
        sides.poly(*m((5.2, 7), (9, 7), (9.6, 14), (9.6, 26), (5.2, 26)))
        sides.poly(*m((10.4, 14), (12, 15), (15, 27), (10.4, 27)))
        sides.poly(*m((6.7, 10), (7.7, 10), (7.7, 18), (6.7, 18)), on=0).poly(*m((5.2, 20), (9.6, 20), (9.6, 21), (5.2, 21)), on=0)
    return [sides, core, Ink().rect(5, 27.6, 27, 28.6)]


def lutecie_tower():
    i = Ink().poly((16, 2), (22.5, 26), (19, 28), (9.5, 26.5)).line((16, 5), (18.6, 27.9), w=.9, on=0)
    for y, a, b in ((12, 14.3, 16), (17, 13, 16.5), (22, 11.8, 17)):
        i.rect(a, y, b, y + .9, on=0)
    return [i]


def steelloft():
    i = Ink()
    for s in (-1, 1):
        def m(*p): return [(16 + s * x, y) for x, y in p]
        i.poly(*m((1, 19), (13, 19), (15, 22), (15, 27), (3.5, 27), (1, 24.5)))
        i.poly(*m((9.5, 7), (12, 7), (13, 19), (8.5, 19))).poly(*m((3.5, 6), (12.5, 4), (12.5, 8), (3.5, 8))).poly(*m((3.5, 7), (5.5, 7), (5.5, 11), (3.5, 11)))
        i.poly(*m((13.3, 11), (15, 11), (15, 19), (13.3, 19)))
        i.poly(*m((8, 21.5), (13, 21.5), (13, 23.8), (8, 23.8)), on=0).poly(*m((3, 21), (6, 21), (6, 22), (3, 22)), on=0)
        i.poly(*m((10.2, 10), (11.2, 10), (11.2, 16), (10.2, 16)), on=0)
    return [i.rect(15.5, 19, 16.5, 25, on=0).rect(14, 22.5, 18, 23.5)]


def katlantropa_dam():
    i = Ink().rect(1, 9, 31, 12)
    for k in range(4):
        x = 1 + k * 8.5
        i.poly((x, 7), (x + 4.5, 7), (x + 4.5, 27), (x, 27)).rect(x + 1.6, 13.5, x + 2.9, 15, on=0).rect(x, 18, x + 4.5, 19, on=0)
    for k in range(3):
        x = 5.5 + k * 8.5
        i.rect(x + .9, 13, x + 3.1, 25.5)
    return [i.rect(1, 9, 31, 9.8, on=0), Ink().rect(1, 27.4, 31, 28.6)]


def great_lake_dam():
    wall = Ink().poly(*[(x, 8 + 4 * math.sin(math.pi * (x - 4) / 24)) for x in np.linspace(4, 28, 30)],
                      *[(x, 21 + 5 * math.sin(math.pi * (x - 9) / 14)) for x in np.linspace(23, 9, 30)])
    wall.line(*[(x, 11 + 4 * math.sin(math.pi * (x - 4) / 24)) for x in np.linspace(3, 29, 30)], w=1, on=0)
    for x0, x1, y in ((11, 12.5, 16.5), (15.4, 15.8, 17.5), (21, 19.5, 16.5)):
        wall.line((x0, y), (x1, y + 6), w=1.3, on=0)
    banks = Ink().poly((1, 5), (3.5, 6), (8.5, 21), (11, 28), (1, 28)).poly((31, 5), (28.5, 6), (23.5, 21), (21, 28), (31, 28))
    return [wall, banks]


def harelyne_spire():
    i = Ink().poly((16, 2), (18, 5), (16, 8.5), (14, 5)).poly((15, 9.5), (17, 9.5), (19, 24), (13, 24))
    i.line((13, 8), (14.6, 11.5), (15.5, 12), w=1).line((19, 8), (17.4, 11.5), (16.5, 12), w=1)
    for x, top, w in ((10.5, 13.5, 3), (21.5, 13.5, 3), (7, 17, 2.8), (25, 17, 2.8), (4.2, 20.5, 2.2), (27.8, 20.5, 2.2)):
        spike(i, x, top, 26, w)
    i.oval(16, 25.2, 14, 3.2)
    for x in (8, 12, 20, 24):
        i.rect(x - .5, 24, x + .5, 26, on=0)
    return [arch(i, 14.9, 17.1, 21.5, 28.5, on=0)]


def bunville_palace():
    tower = spike(arch(Ink(), 12.5, 19.5, 5, 22), 16, 2, 7, 1.4).rect(14.3, 8, 15.2, 16, on=0).rect(16.8, 8, 17.7, 16, on=0)
    flank = arch(Ink(), 20.5, 23.5, 12, 22)
    ring = Ink().poly((8, 17), (24, 17), (26, 21), (6, 21)).poly((5, 21.9), (27, 21.9), (30, 28), (2, 28))
    for x in (9.5, 12.5, 18.5, 21.5):
        ring.rect(x, 18.4, x + 1, 20, on=0)
    for a, b in ((7, 5.2), (25, 26.8)):
        ring.line((a, 22), (b, 28), w=.9, on=0)
    stairs = Ink().poly((14, 19), (18, 19), (21, 28), (11, 28))
    for y in (21, 23.2, 25.4):
        stairs.rect(10, y, 22, y + .8, on=0)
    return [tower, flank, ring, stairs]


def missile_array():
    rockets = Ink()
    for x, y, h in ((9.5, 20, 13), (16, 18, 16), (22.5, 20, 13)):
        missile(rockets, (x, y), 0, h, 1.5)
    i = [rockets]
    for cx, r, h in ((5.8, 5, 6.5), (26.2, 5, 6.5), (16, 8.2, 10.5)):
        ball = dome(Ink(), cx, 27, r, h)
        # Panel seams of a geodesic dome.
        ball.arc(cx, 27, r * .4, 180, 360, w=.8, ry=h, on=0).line((cx - r, 27 - h * .5), (cx + r, 27 - h * .5), w=.8, on=0)
        i.append(ball)
    return i + [Ink().rect(1, 27.6, 31, 28.6)]


def blimp_carrier():
    """Airship, nose in the ground, flight deck on its back."""
    def t(*p): return turned(p, 24, (15.5, 17.5))
    hull = Ink().poly(*t(*[(13.5 * math.cos(a), 5.6 * math.sin(a) * (1 - .15 * math.cos(a))) for a in np.linspace(0, 2 * math.pi, 60)]))
    for x in (-7, -1, 5):
        hull.line(*t((x, -6), (x + .8, 0), (x, 6)), w=.9, on=0)
    fins = Ink().poly(*t((-14, -8), (-9, -7), (-7, -2), (-12, -1))).poly(*t((-14, 8), (-9, 7), (-7, 2), (-12, 1)))
    deck = Ink().poly(*t((-5, -8.3), (9, -8.3), (10, -6.5), (-5, -6.5))).poly(*t((1, -11), (4, -11), (5, -8), (1, -8)))
    ground = Ink().poly((1, 28), (4, 26.5), (12, 26.5), (17, 25), (22, 26), (27, 23.5), (29.5, 25.5), (31, 28))
    return [fins, hull, deck, ground]


def kattenburg():
    """Flying battleship, broken in two."""
    def front(*p): return turned(p, 14, (23, 20))
    def back(*p): return turned(p, -13, (9, 20))
    bow = Ink().poly(*front((-6, -2.5), (8, -2), (5, 3), (-4, 3.5), (-6.5, .5))).poly(*front((-4, -5), (1, -5), (2, -2), (-4, -2))).poly(*front((0, -4.6), (7, -4.9), (7, -4), (0, -3.4)))
    bow.line(*front((-5, .6), (5.5, .6)), w=.8, on=0)
    stern = Ink().poly(*back((-8, -3), (6, -3), (5, 0), (7, 3.5), (-5, 3.5))).poly(*back((-4, -7), (3, -7), (4, -2), (-4, -2))).poly(*back((-2, -11), (1, -11), (2, -6), (-3, -6)))
    stern.poly(*back((-.9, -15), (0, -15), (0, -10), (-.9, -10))).poly(*back((-8, -6), (-6, -6), (-5, -2), (-8, -2)))
    stern.line(*back((-6, .6), (4.5, .6)), w=.8, on=0).line(*back((-3, -4.6), (2.6, -4.6)), w=.9, on=0)
    ground = Ink().poly((1, 28.5), (4, 26), (9, 27), (14, 24.8), (18, 26.6), (24, 27), (29, 26), (31, 28.5))
    return [stern, bow, ground]


def betharian_power_plant():
    """After the Stellaris power plant: two pylons with an orb held by claws, and pods linked around the foot."""
    def pylon(cx, top, r, w, bottom, rings):
        orb = Ink().oval(cx, top + r, r)
        mast = Ink().rect(cx - w / 2, top + 2 * r + .9, cx + w / 2, bottom)
        for y in rings:
            mast.rect(cx - w / 2 - 2, y, cx + w / 2 + 2, y + 1, on=0).rect(cx - w / 2 - 1.5, y + 1, cx + w / 2 + 1.5, y + 2)
        for s in (-1, 1):
            mast.line((cx + s * w * .4, top + 2 * r + 2.6), (cx + s * (r + 2.3), top + r * 1.25), (cx + s * (r + .7), top + r * .35), w=1.25)
        return orb, mast
    orb, mast = pylon(13, 1, 3, 4, 20, (11, 14, 17))
    small, post = pylon(25, 9, 2, 2, 22, (17,))
    foot = Ink().poly((9, 20), (17, 20), (20, 23), (20, 25), (6, 25), (6, 23)).rect(9, 22, 17, 23, on=0)
    yard = Ink().rect(21, 22, 30, 25).rect(21, 19, 22, 22).rect(29, 19, 30, 22).rect(1, 27, 31, 28)
    pods = [Ink().poly((x - 1.5, 24.4), (x + 1.5, 24.4), (x + 3, 27), (x - 3, 27)) for x in (4, 12, 20, 28)]
    return [post, small, yard, mast, orb, foot, *pods]


WONDERS = {1: katown_pyramid, 2: lionsburg_factory, 3: auralian_shipyards, 4: himezulte_airbase, 5: purrlin_exchange,
           6: sudkatzelandisch_university, 7: kattensbach_estates, 8: frankfurr_institute, 9: tailsbaden_borehole,
           10: stronien_hub, 11: punchiestadt_orchards, 12: kiffrance_plants, 13: gruyettburg_pharmaceutics,
           14: unterflusionian_monument, 15: charles, 16: rakvir_supercomputer, 17: lutecie_tower, 18: steelloft,
           19: katlantropa_dam, 20: great_lake_dam, 21: harelyne_spire, 22: bunville_palace, 23: missile_array,
           24: blimp_carrier, 25: kattenburg, 45: betharian_power_plant}


def flatten(inks, gap=.9):
    """One mask, with a gap where a front object crosses those behind it."""
    whole = Image.new("L", (N * K, N * K))
    for ink in inks:
        # A front object's own holes must not show what is behind it, so its outline is filled first.
        solid = Image.fromarray(ndimage.binary_fill_holes(np.asarray(ink.mask) > 0).astype("uint8") * 255)
        wide = solid.filter(ImageFilter.GaussianBlur(gap * K / 2)).point(lambda v: 255 if v > 30 else 0)
        whole = ImageChops.lighter(ImageChops.subtract(whole, wide), ink.mask)
    return whole


def ruin(mask, seed):
    """The same silhouette broken off along a jagged line, with rubble and the base game's wisp of smoke."""
    rnd = random.Random(seed)
    x0, top, x1, bottom = [v / K for v in mask.getbbox()]
    height = bottom - top
    line, x = [], x0
    while x < x1 + 3:
        line.append((x, max(13.5, top + height * rnd.uniform(.38, .78))))
        x += rnd.uniform(1.6, 3.4)
    keep = Ink().poly((x0, 32), *line, (x1 + 3, 32))
    for _ in range(3):
        x, y = rnd.uniform(x0 + 3, x1 - 3), bottom - height * .5
        pts = [(x, y)]
        while y < bottom - 1:
            x, y = x + rnd.uniform(-1.8, 1.8), y + rnd.uniform(1.5, 2.6)
            pts.append((x, y))
        keep.line(*pts, w=.8, on=0)
    out = Ink()
    out.mask.paste(ImageChops.darker(mask, keep.mask))
    for _ in range(5):
        x, r = rnd.uniform(max(x0 - 1, 2.5), min(x1 + 1, 29.5)), rnd.uniform(1, 1.9)
        out.poly((x - r, bottom), (x - r * .6, bottom - r * 1.1), (x + r * .4, bottom - r * 1.3), (x + r, bottom))
    out.oval(16, 9.6, 1.7).poly((14.4, 9.2), (16.6, 5.6), (17.6, 9.2)).line((16.4, 6.8), (17.2, 5.4), (15.6, 3.8), (16.6, 2), w=.9)
    return out.mask


def paint(mask):
    """Gradient over the whole object and a soft dark edge, as on the base game's landmarks."""
    cover = np.asarray(mask.resize((N, N), Image.BOX), float) / 255
    rows = np.where(cover.max(1) > .1)[0]
    t = np.clip((np.arange(N) - rows[0]) / max(rows[-1] - rows[0], 1), 0, 1)
    colour = np.stack([np.interp(t, np.linspace(0, 1, len(GRADIENT)), [c[i] for c in GRADIENT]) for i in range(3)], 1)[:, None]
    edge = np.asarray(mask.filter(ImageFilter.GaussianBlur(.8 * K)).resize((N, N), Image.BOX), float) / 255
    edge = np.clip(edge * 1.1, 0, .7)
    alpha = cover + edge * (1 - cover)
    rgb = colour * (cover / np.maximum(alpha, 1e-6))[..., None]
    return Image.fromarray(np.concatenate([rgb, alpha[..., None] * 255], 2).round().clip(0, 255).astype("uint8"), "RGBA")


def names():
    return {int(n): t for n, t in re.findall(r'^\s*var_wonder\.(\d+):\d*\s*"([^"]+)"', LOC.read_text("utf-8-sig"), re.M)}


def current():
    """Picture each wonder uses in game now."""
    text = SPRITES.read_text("utf-8-sig")
    return {int(n): ROOT / p for n, p in re.findall(r'"?GFX_wonder_(\d+)"?\s+texturefile\s*=\s*"([^"]+)"', text, re.I)}


def sheet(icons):
    font, small = (ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", s) for s in (17, 13))
    title, name, old, back = ImageFont.truetype("C:/Windows/Fonts/seguisb.ttf", 26), names(), current(), (30, 32, 34)
    cols, w, h, top = 5, 372, 196, 236
    rows = math.ceil(len(icons) / cols)
    im = Image.new("RGB", (cols * w + 20, top + rows * h + 14), back)
    d = ImageDraw.Draw(im)

    def put(pic, x, y, scale=1):
        pic = pic.resize((pic.width * scale, pic.height * scale), Image.BICUBIC) if scale > 1 else pic
        im.paste(pic, (x, y), pic)

    d.text((20, 14), "Wonders as landmarks", font=title, fill=(240, 236, 228))
    d.text((20, 50), "Each card: current icon, new icon, new ruin, and both at game size (32 px). Top row: base game landmarks for comparison.", font=font, fill=(170, 170, 168))
    for k, f in enumerate(("big_ben", "eiffel_tower", "colosseum", "kremlin", "taj_mahal", "tokyo_imperial_palace", "dam")):
        put(Image.open(SMALL / f"{f}_icon_small.dds").convert("RGBA"), 20 + k * 262, 88, 4)
    for k, (n, icon) in enumerate(sorted(icons.items())):
        x, y = 10 + k % cols * w, top + k // cols * h
        d.rounded_rectangle((x + 5, y + 5, x + w - 5, y + h - 5), 6, fill=(41, 43, 46))
        d.text((x + 16, y + 10), f"{n}. {name[n]}", font=font, fill=(236, 232, 224))
        if n in old:
            put(Image.open(old[n]).convert("RGBA"), x + 10, y + 62)
        put(icon.crop((0, 0, N, N)), x + 112, y + 40, 4)
        put(icon.crop((N, 0, 2 * N, N)), x + 236, y + 40, 4)
        put(icon.crop((0, 0, N, N)), x + 16, y + 142)
        put(icon.crop((N, 0, 2 * N, N)), x + 52, y + 142)
        d.text((x + 156, y + 168), "intact", font=small, fill=(150, 150, 148))
        d.text((x + 284, y + 168), "ruin", font=small, fill=(150, 150, 148))
    im.save(OUTPUT / "preview.png")


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    icons = {}
    for n, draw in WONDERS.items():
        mask = flatten(draw())
        icon = Image.new("RGBA", (2 * N, N))
        icon.paste(paint(mask), (0, 0))
        icon.paste(paint(ruin(mask, n)), (N, 0))
        icon.save(OUTPUT / f"{n:02}_{draw.__name__}.png")
        icons[n] = icon
    missing = set(names()) ^ set(icons)
    assert not missing, f"wonders without an icon or a name: {sorted(missing)}"
    sheet(icons)
    print(f"{len(icons)} icons and preview.png in {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
