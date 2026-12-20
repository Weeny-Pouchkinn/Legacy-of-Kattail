"""Rebuild the transparent Cat Kingdom inlay from the region grid. Requires numpy, opencv-python, Pillow."""
import csv
import math
import re
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / 'modding_documentation/agent_memory/plans'
SIZE = (3024, 2020)
INK = (74, 166, 255, 255)
OUTER = (255, 210, 68, 255)
DASH = (232, 210, 169, 205)
PERIPHERY = {'ZUS': (26, 3)}
SCALE = 1.84
ORIGIN = (2028, 1813)
ANCHOR = (1152, 910)


def split_inlay(image):
    """Retain the editable master but only request sub-1024 textures in game."""
    assert image.size == SIZE
    # Inlays can paint on top of the tree. Cut out the symbol and nameplate
    # on export only, leaving the full border intact in the editable master.
    image = image.convert('RGBA')
    mask = ImageDraw.Draw(image)
    with (PLAN / 'ckg-herzlands-grid.csv').open(encoding='utf-8-sig', newline='') as f:
        positions = [(int(row['pixel_x']), int(row['pixel_y'])) for row in csv.DictReader(f)]
    positions.extend((96*x, 130*y) for x,y in PERIPHERY.values())
    for x,y in positions:
        mask.rounded_rectangle((x-52, y-51, x+52, y+43), 15, fill=(0, 0, 0, 0))
        mask.rounded_rectangle((x-87, y+23, x+87, y+75), 10, fill=(0, 0, 0, 0))
    for i in range(6):
        x, y = i % 3 * 1008, i // 3 * 1010
        tile = image.crop((x, y, x + 1008, y + 1010))
        tile.save(ROOT / f'gfx/interface/focus_inlay_windows/ckg_herzlands_{i}.dds')


def geography(rows):
    """Trace physical land borders and explicit crossings, excluding impassable edges."""
    by_state = {int(i): row['tag'] for row in rows for i in row['provisional_state_ids'].split()}
    province_states = np.zeros(65536, np.uint16)
    group = np.zeros(65536, np.uint8)
    for path in (ROOT / 'history/states').glob('*.txt'):
        body = re.sub('#.*', '', path.read_text(encoding='utf-8-sig'))
        state = re.search(r'\bid\s*=\s*(\d+)', body)
        if not state:
            continue
        i = int(state[1])
        owner = re.search(r'\bowner\s*=\s*(\w+)', body)
        if i in by_state:
            group[i] = 1
        elif owner and owner[1] in ('WAC','SOB','NMI','ZUS'):
            group[i] = 2
        block = re.search(r'\bprovinces\s*=\s*\{([^}]*)', body)[1]
        province_states[list(map(int,block.split()))] = i
    lookup = np.zeros(2**24, np.uint16)
    for line in (ROOT / 'map/definition.csv').read_text(encoding='utf-8-sig').splitlines():
        if line.strip():
            number, r, g, b = map(int, line.split(';')[:4])
            lookup[r * 65536 + g * 256 + b] = number
    rgb = np.asarray(Image.open(ROOT / 'map/provinces.bmp'), np.uint32)
    provinces = lookup[rgb[:, :, 0] * 65536 + rgb[:, :, 1] * 256 + rgb[:, :, 2]]
    states = province_states[provinces]
    adjacent = set()
    for a,b in [(provinces[:-1],provinces[1:]),(provinces[:,:-1],provinces[:,1:])]:
        edge = (province_states[a] != province_states[b]) & (province_states[a] > 0) & (province_states[b] > 0)
        adjacent.update(tuple(sorted(pair)) for pair in zip(a[edge].tolist(),b[edge].tolist()))
    for line in (ROOT / 'map/adjacencies.csv').read_text(encoding='utf-8-sig').splitlines()[1:]:
        if not line.strip():
            continue
        x,y,kind = line.split(';')[:3]
        if not x.isdigit() or not y.isdigit():
            continue
        a,b = int(x), int(y)
        pair = tuple(sorted((a,b)))
        if kind == 'impassable':
            adjacent.discard(pair)
        elif a and b:
            adjacent.add(pair)
    borders = {row['tag']:set() for row in rows}
    for x,y in adjacent:
        a, b = int(province_states[x]), int(province_states[y])
        if not a or not b:
            continue
        for i,j in [(a,b),(b,a)]:
            if i in by_state and by_state[i] != by_state.get(j):
                borders[by_state[i]].add(j)
    borders['MEC'] = {283,577,90,584,1447}
    links = {tuple(sorted((k,by_state[s]))) for k,neighbors in borders.items() for s in neighbors if s in by_state and (k=='MEC' or by_state[s]!='MEC')}
    return group[states], borders, links


def render():
    with (PLAN / 'ckg-herzlands-grid.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    points = {row['tag']: (96 * int(row['grid_x']), 130 * int(row['grid_y'])) for row in rows}
    groups, _, edges = geography(rows)
    points.update({tag: (96*x, 130*y) for tag,(x,y) in PERIPHERY.items()})
    edges.add(("IMF", "ZUS"))
    transform = np.float32([[SCALE, 0, ANCHOR[0] - ORIGIN[0] * SCALE],
                            [0, SCALE, ANCHOR[1] - ORIGIN[1] * SCALE]])
    image = Image.new('RGBA', SIZE)
    draw = ImageDraw.Draw(image)
    # Trace the periphery first. Shared boundaries stay blue.
    for area, color in [(groups == 2, OUTER), (groups == 1, INK)]:
        coast = cv2.warpAffine(cv2.GaussianBlur(np.uint8(area)*255, (5, 5), .85), transform, SIZE)
        for contour in cv2.findContours(np.uint8(coast > 112), cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)[0]:
            path = [tuple(p) for p in cv2.approxPolyDP(contour, 1.3, True).reshape(-1, 2)]
            if len(path) > 2:
                draw.line(path + path[:1], color, 5, joint='curve')
    for u, v in sorted(edges):
        start, end = points[u], points[v]
        length = math.dist(start, end)
        assert length > 115
        count = max(1, round((length - 96) / 26))
        for i in range(count):
            seg = []
            for t in (.16, .84):
                f = (48 + (length - 96) * (i + t) / count) / length
                seg.append(tuple(round(a + (b - a) * f) for a, b in zip(start, end)))
            draw.line(seg, DASH, 4)
    image.save(ROOT / 'gfx/interface/focus_inlay_windows/ckg_herzlands.dds')
    split_inlay(image)
    preview = Image.new('RGB', SIZE, '#101e2b')
    preview.paste(image, mask=image.getchannel('A'))
    preview.save(PLAN / 'ckg-herzlands-preview.png')
    d = ImageDraw.Draw(preview)
    from PIL import ImageFont
    font = ImageFont.truetype('arial.ttf', 29)
    for tag, (x, y) in points.items():
        d.ellipse((x-46, y-46, x+46, y+46), '#101e2b', '#e7d4a9', 3)
        d.text((x, y), {'WSIL': 'W-SIL', 'ESIL': 'E-SIL'}.get(tag, tag), '#ffffff', font=font if len(tag)==3 else ImageFont.truetype("arial.ttf", 25), anchor='mm')
    preview.resize((1512, 1010), Image.Resampling.LANCZOS).save(PLAN / 'ckg-herzlands-overview.png')
    print(len(points), 'positions,', len(edges), 'links')


if __name__ == '__main__':
    import sys
    if '--split-only' in sys.argv:
        with Image.open(ROOT / 'gfx/interface/focus_inlay_windows/ckg_herzlands.dds') as master:
            split_inlay(master)
    else:
        render()
