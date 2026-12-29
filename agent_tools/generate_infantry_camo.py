"""Repaint the vanilla default soldier with woodland camouflage and modern gear.

    python agent_tools/generate_infantry_camo.py [output folder]

Reads the installed western_europe_infantry textures. The diffuse stays a paint
source. The installed normal and specular maps have unique names for the mod.
The pattern is seeded numpy noise. Set HOI4_ROOT for other Steam paths.
Coordinates below are pixels on a 1024 canvas over the vanilla UV layout.
"""
import os
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from install_city_styles import dxt5, halve

ROOT = Path(__file__).resolve().parents[1]
GAME = Path(os.environ.get('HOI4_ROOT', 'C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV'))
UNITS = 'gfx/models/units'
N = 1024
SIZE = 512

SAND, GREEN, BROWN, BLACK = (128, 119, 88), (80, 94, 58), (86, 67, 48), (42, 42, 37)
VEST, WEBBING, GLOVE, PAD = (84, 88, 64), (70, 73, 54), (58, 57, 50), (66, 68, 54)
BOOT, SOLE, SHIRT = (102, 84, 62), (62, 52, 42), (98, 92, 68)

SLEEVE = [(236, 0), (516, 0), (516, 50), (484, 312), (330, 344)]
LEGS = [(526, 0), (830, 0), (868, 140), (868, 372), (812, 424), (800, 492), (548, 492), (530, 415), (488, 372), (488, 120), (526, 96)]
BOOTS = [(548, 484), (812, 484), (812, 700), (572, 700), (545, 625), (512, 560), (512, 520)]
HAND = [(828, 0), (1024, 0), (1024, 146), (828, 146)]
POUCH = [(874, 280), (1006, 280), (1006, 472), (874, 472)]
COLLAR = [(846, 690), (1024, 690), (1024, 800), (846, 800)]
HELMET = [(596, 735), (680, 715), (820, 715), (904, 820), (904, 900), (830, 1024), (660, 1024), (596, 900)]
SOLES = [(918, 800), (1024, 800), (1024, 1024), (918, 1024)]
TUNIC = [(0, 600), (600, 600), (600, 1024), (0, 1024)]
WEAPON = [(0, 0), (244, 0), (252, 95), (292, 380), (240, 580), (150, 600), (60, 640), (0, 645)]


def load(name):
    image = Image.open(GAME / UNITS / name).convert('RGBA')
    return np.asarray(image.resize((N, N), Image.Resampling.BICUBIC)).astype(float)


def blur(a, radius):
    """Gaussian blur of a 0..1 field."""
    image = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    return np.asarray(image.filter(ImageFilter.GaussianBlur(radius))).astype(float) / 255


def mask(*shapes, soft=1.2, radius=0):
    image = Image.new('L', (N, N))
    draw = ImageDraw.Draw(image)
    for shape in shapes:
        if len(shape) == 4 and not isinstance(shape[0], tuple):
            draw.rounded_rectangle(shape, radius, fill=255)
        else:
            draw.polygon(shape, fill=255)
    return blur(np.asarray(image) / 255, soft)


def ellipse(box, soft=1.5):
    image = Image.new('L', (N, N))
    ImageDraw.Draw(image).ellipse(box, fill=255)
    return blur(np.asarray(image) / 255, soft)


def noise(rng, cell_x, cell_y):
    """Smooth value noise with two octaves, ranked to a uniform 0..1 spread."""
    total = np.zeros((N, N))
    for octave, weight in ((1, 1), (2, .42), (4, .16)):
        shape = (max(2, int(N * octave / cell_y)), max(2, int(N * octave / cell_x)))
        grid = Image.fromarray(rng.random(shape).astype(np.float32))
        total += weight * np.asarray(grid.resize((N, N), Image.Resampling.BICUBIC))
    rank = np.empty(N * N)
    rank[total.ravel().argsort()] = np.linspace(0, 1, N * N)
    return rank.reshape(N, N)


def camouflage():
    """Four-colour woodland: broad green and brown over sand, thin black branches."""
    rng = np.random.default_rng(1981)
    pattern = np.ones((N, N, 3)) * SAND
    pattern[noise(rng, 88, 62) > .52] = GREEN
    pattern[noise(rng, 80, 56) > .67] = BROWN
    pattern[noise(rng, 70, 38) > .84] = BLACK
    return pattern


def main(out):
    diffuse, normal, spec = (load(f'western_europe_infantry_{k}.dds') for k in ('diffuse', 'normal', 'spec'))
    light = diffuse[..., :3] @ (.3, .59, .11) / 255
    height = np.zeros((N, N))
    flat = np.zeros((N, N))

    def shade(area, strength=1., low=.45, high=1.3):
        """Vanilla folds and occlusion relative to the area's own brightness."""
        ratio = light / np.median(light[area > .5])
        return np.clip(1 + (ratio - 1) * strength, low, high)[..., None]

    def paint(area, colour):
        diffuse[..., :3] += area[..., None] * (colour - diffuse[..., :3])

    def cloth(area, gloss=59, shine=65):
        spec[:] += area[..., None] * (np.array([0, shine, 0, gloss]) - spec)

    def raise_panel(area, amount, smooth=True):
        """Lift a panel for the normal map, with a dark contact line around it."""
        nonlocal height, flat
        height = height + area * amount
        if smooth:
            flat = np.maximum(flat, area)
        edge = np.clip(blur(area, 5) - area, 0, 1)
        diffuse[..., :3] *= 1 - .75 * edge[..., None]

    camo = camouflage()

    # Uniform. Hide the vanilla insignia, buttons and sleeve stripe before taking the folds.
    trim = mask([(350, 198), (398, 190), (404, 216), (366, 256), (348, 246)],
                (268, 612, 340, 662), (468, 612, 540, 662), (335, 600, 480, 705), (386, 690, 416, 850), soft=3)
    tunic, sleeve, legs, helmet = mask(TUNIC), mask(SLEEVE), mask(LEGS), mask(HELMET)
    for area, strength in ((tunic, .9), (sleeve, 1), (legs, .9), (helmet, .75)):
        folds = shade(area, strength)
        folds += trim[..., None] * (1 - folds)
        paint(area, camo * folds * 1.02)
        cloth(area)
    # The trouser hem now falls below the vanilla boot top.
    shaft = mask((520, 408, 830, 492), soft=5)
    paint(shaft, camo * np.clip(.88 + .1 * np.sin(np.arange(N) / 7)[:, None, None], 0, 1))
    flat = np.maximum(flat, np.maximum(shaft, trim))

    # Helmet cover: seam, elastic band and rim.
    yy, xx = np.mgrid[:N, :N]
    crown = np.hypot((xx - 748) / 142, (yy - 872) / 150)
    band = helmet * blur(((crown > .74) & (crown < .82)).astype(float), 1.2)
    paint(band, np.array(WEBBING) * .8)
    paint(helmet * blur((crown > .985).astype(float), 1.5), np.array(BLACK) * .9)

    # Boots, soles, gloves and undershirt.
    boots = mask(BOOTS)
    paint(boots, np.array(BOOT) * shade(boots, .9, .4, 1.35))
    cloth(boots, 70, 80)
    top = mask((505, 486, 830, 500), soft=2)
    paint(top, np.array(BOOT) * .55)
    laces = mask(*[(566, y, 612, y + 4) for y in range(512, 590, 12)])
    paint(laces, np.array(SOLE) * .8)
    soles = mask(SOLES)
    paint(soles, np.array(SOLE) * shade(soles, .8))
    hand = mask(HAND)
    paint(hand, np.array(GLOVE) * shade(hand, 1.1, .45, 1.6))
    cloth(hand)
    collar = mask(COLLAR)
    paint(collar, np.array(SHIRT) * np.clip(shade(collar, .4), .75, 1.1))

    # Plate carrier. Front centre is x=400, back centre x=120, sides near 250 and 0/575.
    vest = np.maximum(mask((0, 764, 600, 852)),
                      np.maximum(mask((316, 700, 486, 852), radius=16), mask((38, 672, 204, 852), radius=16)))
    vest_folds = .9 + .1 * shade(tunic, .5, .7, 1.2)
    paint(vest, np.array(VEST) * vest_folds)
    raise_panel(vest, 5)
    # Raised strap geometry on the front, painted continuations over the shoulders.
    straps = mask([(332, 640), (362, 640), (364, 852), (334, 852)], [(440, 640), (472, 640), (468, 852), (438, 852)],
                  (56, 636, 84, 690), (158, 636, 186, 690))
    paint(straps, np.array(WEBBING) * 1.0)
    raise_panel(straps, 2)
    # Load-bearing webbing rows.
    for y in range(690, 846, 22):
        rows = mask((52, y, 190, y + 9)) if y > 680 else 0
        if y < 760:
            rows = np.maximum(rows, mask((366, y + 14, 436, y + 22)))
        else:
            rows = np.maximum(rows, mask((206, y, 312, y + 9), (490, y, 600, y + 9), (0, y, 36, y + 9)))
        paint(rows, np.array(VEST) * 1.2)
        height = height + rows * 1.2
    for x in range(56, 190, 22):
        stitch = mask((x, 690, x + 2, 846), soft=.7)
        diffuse[..., :3] *= 1 - .35 * stitch[..., None]
    # Magazine pouches between and beside the straps, with flaps.
    for x in (322, 367, 402, 443):
        pouch = mask((x, 768, x + 33, 844), radius=5)
        raise_panel(pouch, 5)
        paint(pouch, np.array(VEST) * np.linspace(1.25, .85, 77)[np.clip(np.arange(N) - 768, 0, 76)][:, None, None])
        flap = mask((x, 768, x + 33, 790), radius=4)
        raise_panel(flap, 2)
        paint(flap, np.array(VEST) * 1.32)
        paint(mask((x + 13, 786, x + 20, 800)), np.array(BLACK))
    cloth(np.maximum(vest, straps))

    # Belt, belt pouches and the front of the knees.
    belt = mask((0, 852, 600, 880))
    paint(belt, np.array(WEBBING) * .95)
    raise_panel(belt, 3)
    cloth(belt)
    pouch = mask(POUCH)
    paint(pouch, np.array(VEST) * shade(pouch, .75, .4, 1.6))
    cloth(pouch)
    knee = ellipse((506, 282, 618, 398))
    raise_panel(knee, 6)
    paint(knee, np.array(PAD) * np.linspace(1.3, .75, 117)[np.clip(np.arange(N) - 282, 0, 116)][:, None, None])
    cap = ellipse((526, 302, 598, 378))
    raise_panel(cap, 4)
    paint(cap, np.array(PAD) * .72)
    kneestrap = mask((600, 300, 868, 311), (600, 366, 868, 377)) * (1 - knee)
    paint(kneestrap, np.array(WEBBING) * .8)

    # Keep the gun and stock area, which western_european_infantry_weapon_mg.mesh shares.
    vanilla = [load(f'western_europe_infantry_{k}.dds') for k in ('diffuse', 'normal', 'spec')]
    weapon = mask(WEAPON, soft=.5)[..., None]

    # Vanilla packs +X in red and green, up in alpha. Blue is glow and stays 0.
    for channel in (0, 1, 3):
        normal[..., channel] += flat * (128 - normal[..., channel])
    down, right = np.gradient(blur(height / 24, 1) * 24)
    normal[..., 0] -= right * 60
    normal[..., 1] -= right * 60
    normal[..., 3] += down * 60
    diffuse[..., 3] = 255

    for kind, pixels, original in zip(('diffuse', 'normal', 'spec'), (diffuse, normal, spec), vanilla):
        pixels = np.clip(pixels, 0, 255) * (1 - weapon) + original * weapon
        # The diffuse is only a source for infantry_camo.py.
        folder = out if len(sys.argv) > 1 else ROOT / ('agent_tools/model_sources' if kind == 'diffuse' else UNITS + '/infantry_human')
        stem = 'western_europe_infantry' if kind == 'diffuse' else 'lok_human_gear_infantry'
        save(folder / f'{stem}_{kind}.dds', pixels, SIZE // 2 if kind == 'spec' else SIZE)


def save(path, pixels, size):
    """Write DXT5 with a full mipmap chain, padding levels under 4 px to one block."""
    while len(pixels) > size:
        pixels = halve(pixels)
    levels = []
    while True:
        level = np.rint(pixels).clip(0, 255).astype(np.uint8)
        side = max(4, len(level))
        levels.append(dxt5(np.pad(level, ((0, side - len(level)), (0, side - len(level)), (0, 0)), mode='edge')))
        if len(level) == 1:
            break
        pixels = halve(pixels)
    header = struct.pack('<4s7I44x', b'DDS ', 124, 0xA1007, size, size, len(levels[0]), 0, len(levels))
    header += struct.pack('<2I4s5I', 32, 4, b'DXT5', 0, 0, 0, 0, 0) + struct.pack('<5I', 0x401008, 0, 0, 0, 0)
    assert len(header) == 128
    path.write_bytes(header + b''.join(levels))
    check = Image.open(path)
    assert check.size == (size, size) and np.asarray(check.convert('RGBA')).shape[2] == 4
    print(path, path.stat().st_size)


if __name__ == '__main__':
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / UNITS
    target.mkdir(parents=True, exist_ok=True)
    main(target)
