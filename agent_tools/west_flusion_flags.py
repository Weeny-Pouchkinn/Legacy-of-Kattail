"""Draw the West Flusion regional flags from the real state shapes.

python agent_tools/west_flusion_flags.py    writes output/west_flusion_flags/preview.png

Only a preview. The game flags belong to the Painter, which should receive flag(tag, scheme).
"""
from pathlib import Path
import re

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'agent_tools/output/west_flusion_flags'
REGIONS = {
    'ORE': ('Greater Oredsk', [150, 491, 902, 903, 904, 907, 920]),
    'FKN': ('Belkansavet', [126, 915, 916, 917, 918, 919]),
    'CHE': ('Chesedgrad', [493, 495, 905, 906, 933]),
    'BLA': ('Ballatonne', [196, 927, 928, 929, 939, 940, 946]),
    'NDR': ('Nord-Droogien', [214, 941, 942, 947, 948]),
    'DHA': ('Dhalmaciti', [155, 178, 931, 932, 934, 935, 936]),
    'USR': ('Uststadt', [186, 910, 930]),
    'NVO': ('Novoshia', [180, 259, 949, 950, 951]),
}
# scheme: title, country shape
SCHEMES = {
    'communist': ('Communes of', (214, 16, 24)),
    'democratic': ('Republic of', (96, 184, 244)),
    'neutral': ('State of', (150, 70, 190)),
    'mysticist': ('League of', (206, 138, 10)),
}
BLUE, GREEN, WHITE = (0, 56, 147), (27, 122, 0), (255, 255, 255)  # BLUE and GREEN as on WSF.tga
RING, OUTLINE = (232, 190, 50), (255, 236, 60)
SIZE = (82, 52)
S = 10  # supersampling
RADIUS = 20.5  # outer edge of the emblem in flag pixels, as on WSF.tga


def region_masks():
    provinces = {}
    for path in (ROOT / 'history/states').glob('*.txt'):
        sid = int(path.name.split('-')[0])
        for tag, (_, states) in REGIONS.items():
            if sid in states:
                text = re.sub(r'#.*', '', path.read_text(encoding='utf-8-sig'))
                for pid in re.search(r'provinces\s*=\s*\{([^}]*)', text)[1].split():
                    provinces[int(pid)] = tag
    colours = {tag: [] for tag in REGIONS}
    for row in (ROOT / 'map/definition.csv').read_text(encoding='utf-8-sig', errors='replace').splitlines():
        cell = row.split(';')
        if cell[0].isdigit() and int(cell[0]) in provinces:
            colours[provinces[int(cell[0])]].append(int(cell[1]) << 16 | int(cell[2]) << 8 | int(cell[3]))
    with Image.open(ROOT / 'map/provinces.bmp') as image:
        rgb = np.asarray(image.convert('RGB')).astype(np.uint32)
    key = rgb[..., 0] << 16 | rgb[..., 1] << 8 | rgb[..., 2]
    return {tag: np.isin(key, values) for tag, values in colours.items()}


def fitted(mask, radius):
    """The shape scaled into a circle of this radius, centred on a flag-sized canvas."""
    ys, xs = np.where(mask)
    points = np.stack([xs, ys], 1).astype(float)
    centre = (points.min(0) + points.max(0)) / 2  # equal margins on opposite sides
    scale = radius / np.sqrt(((points - centre) ** 2).sum(1).max())
    image = Image.fromarray(mask.astype(np.uint8) * 255)
    width, height = SIZE[0] * S, SIZE[1] * S
    matrix = (1 / scale, 0, centre[0] - width / 2 / scale, 0, 1 / scale, centre[1] - height / 2 / scale)
    shape = image.transform((width, height), Image.Transform.AFFINE, matrix, Image.Resampling.BICUBIC)
    return shape.filter(ImageFilter.GaussianBlur(S * .35)).point(lambda v: 255 if v > 127 else 0)


def flag(shape, scheme):
    country = SCHEMES[scheme][1]
    width, height = SIZE[0] * S, SIZE[1] * S
    image = Image.new('RGB', (width, height), WHITE)
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, width, 17 * S - 1), fill=BLUE)
    draw.rectangle((0, 35 * S, width, height), fill=GREEN)
    for inset, colour in [(0, WHITE), (1, RING), (2, BLUE)]:
        r = (RADIUS - inset) * S
        draw.ellipse((width / 2 - r, height / 2 - r, width / 2 + r, height / 2 + r), fill=colour)
    image.paste(OUTLINE, mask=shape.filter(ImageFilter.MaxFilter(2 * int(S * .9) + 1)))
    image.paste(country, mask=shape)
    return image.resize(SIZE, Image.Resampling.LANCZOS)


def main():
    shapes = {tag: fitted(mask, (RADIUS - 3.6) * S) for tag, mask in region_masks().items()}
    zoom, left, head = 3, 190, 50
    cell = (SIZE[0] * zoom + 16, SIZE[1] * zoom + 16)
    sheet = Image.new('RGB', (left + cell[0] * 4 + 170, head + cell[1] * len(shapes)), (32, 36, 44))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype('arial.ttf', 19)
    for column, (title, *_) in enumerate(SCHEMES.values()):
        draw.text((left + column * cell[0] + 60, 15), title + ' ...', font=font, fill=WHITE)
    draw.text((left + 4 * cell[0] + 8, 15), 'In-game sizes', font=font, fill=WHITE)
    for row, (tag, shape) in enumerate(shapes.items()):
        y = head + row * cell[1]
        draw.text((12, y + 50), tag, font=font, fill=OUTLINE)
        draw.text((12, y + 76), REGIONS[tag][0], font=font, fill=WHITE)
        for column, scheme in enumerate(SCHEMES):
            small = flag(shape, scheme)
            sheet.paste(small.resize((SIZE[0] * zoom, SIZE[1] * zoom), Image.Resampling.BICUBIC),
                        (left + column * cell[0], y))
            if scheme == 'communist':
                x = left + 4 * cell[0] + 8
                sheet.paste(small, (x, y + 20))
                sheet.paste(small.resize((41, 26), Image.Resampling.LANCZOS), (x, y + 84))
                sheet.paste(small.resize((10, 7), Image.Resampling.LANCZOS), (x + 55, y + 94))
    OUT.mkdir(parents=True, exist_ok=True)
    sheet.save(OUT / 'preview.png')
    print(OUT / 'preview.png', sheet.size)


if __name__ == '__main__':
    main()
