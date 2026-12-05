"""Preview/apply the bounded province and river repairs from the December playtest.

Default: dry run. --write applies only the inspected Jublio filler splits and
river corrections, preserving BMP headers/palettes, state borders and ownership.
Run validate_map.py afterward; this helper does not replace engine validation.
"""
from __future__ import annotations

import argparse
from collections import Counter, deque
import hashlib
import json
from pathlib import Path
import re
import struct

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
FILLERS = (21455, 21477, 21478, 21479, 21480, 21481)
SMALL_RIVERS = ((2688, 2195), (3645, 2642), (3647, 2638), (2827, 2564),
                (3159, 2448), (1155, 2426), (3413, 2100), (3406, 2085))
MANIFEST = 'modding_documentation/agent_memory/katzenursk_log_audit_20261203/map_repairs.json'


def neighbours(x, y, width, height):
    return [(a, b) for a, b in ((x-1, y), (x+1, y), (x, y-1), (x, y+1))
            if 0 <= a < width and 0 <= b < height]


def component(pixels, start, omitted=None):
    height, width = pixels.shape
    found = {start}
    todo = [start]
    while todo:
        x, y = todo.pop()
        for point in neighbours(x, y, width, height):
            if point != omitted and point not in found and pixels[point[1], point[0]] < 12:
                found.add(point)
                todo.append(point)
    return found


def river_repairs(original):
    pixels = original.copy()
    height, width = pixels.shape
    affected = set()

    def degree(point):
        return sum(pixels[b, a] < 12 for a, b in neighbours(*point, width, height))

    def background(point):
        values = [int(pixels[b, a]) for a, b in neighbours(*point, width, height) if pixels[b, a] >= 12]
        return Counter(values).most_common(1)[0][0] if values else 255

    # A two-by-two filled square violates the one-pixel river-path contract.
    # Remove only a non-marker vertex whose removal preserves connectivity.
    while True:
        mask = pixels < 12
        ys, xs = np.where(mask[:-1, :-1] & mask[1:, :-1] & mask[:-1, 1:] & mask[1:, 1:])
        if not len(xs):
            break
        x, y = int(xs[0]), int(ys[0])
        square = [(x, y), (x+1, y), (x, y+1), (x+1, y+1)]
        candidates = sorted((p for p in square if pixels[p[1], p[0]] >= 3), key=lambda p: (degree(p), p))
        for point in candidates:
            network = component(pixels, point)
            remaining = network - {point}
            if component(pixels, next(iter(remaining)), omitted=point) == remaining:
                affected.update(remaining)
                pixels[point[1], point[0]] = background(point)
                break
        else:
            raise ValueError(f'No safe river thinning at {x},{y}')

    # Repair the logged short branches: their merge/split markers are a pixel
    # away from the actual three-way junction, or are isolated source pixels.
    for x, y in SMALL_RIVERS:
        nearby = [(a, b) for a in range(x-2, x+3) for b in range(y-2, y+3)
                  if 0 <= a < width and 0 <= b < height and pixels[b, a] < 12]
        for point in nearby:
            affected.update(component(pixels, point))
        markers = [p for p in nearby if pixels[p[1], p[0]] in (1, 2) and degree(p) != 3]
        for point in markers:
            candidates = [p for p in nearby if pixels[p[1], p[0]] >= 3 and degree(p) == 3
                          and abs(p[0]-point[0])+abs(p[1]-point[1]) <= 2]
            if candidates:
                destination = min(candidates, key=lambda p: (abs(p[0]-point[0])+abs(p[1]-point[1]), p))
                pixels[point[1], point[0]], pixels[destination[1], destination[0]] = (
                    pixels[destination[1], destination[0]], pixels[point[1], point[0]])

    # The affected components must retain one start marker, not extra starts at
    # confluences. Tributary direction remains represented by the merge markers.
    visited = set()
    for point in sorted(affected):
        if point in visited or pixels[point[1], point[0]] >= 12:
            continue
        network = component(pixels, point)
        visited.update(network)
        if len(network) == 1:
            pixels[point[1], point[0]] = background(point)
            continue
        starts = sorted(p for p in network if pixels[p[1], p[0]] == 0)
        if len(starts) > 1:
            endpoints = [p for p in starts if degree(p) == 1]
            keep = endpoints[0] if endpoints else starts[0]
            for start in starts:
                if start == keep:
                    continue
                blues = [int(pixels[b, a]) for a, b in neighbours(*start, width, height) if 3 <= pixels[b, a] < 12]
                pixels[start[1], start[0]] = 1 if degree(start) == 3 else (blues[0] if blues else 3)

    changes = [{'x': int(x), 'y': int(y), 'before': int(original[y, x]), 'after': int(pixels[y, x])}
               for y, x in zip(*np.where(pixels != original))]
    return pixels, changes


def patch_bmp(raw, pixels):
    """Change pixel bytes only; retain the exact DIB header and indexed palette."""
    offset = struct.unpack_from('<I', raw, 10)[0]
    width, signed_height = struct.unpack_from('<ii', raw, 18)
    bits, compression = struct.unpack_from('<HI', raw, 28)
    assert compression == 0 and bits in (8, 24)
    height = abs(signed_height)
    assert pixels.shape[:2] == (height, width)
    stride = ((width * bits + 31) // 32) * 4
    data = bytearray(raw)
    for y in range(height):
        row = pixels[y, :, ::-1].tobytes() if bits == 24 else pixels[y].tobytes()
        at = offset + (height-1-y if signed_height > 0 else y) * stride
        data[at:at+len(row)] = row
    assert data[:offset] == raw[:offset] and len(data) == len(raw)
    return bytes(data)


def prepare():
    original = {}
    output = {}

    def read(name):
        original[name] = (ROOT/name).read_bytes()
        return original[name].decode('utf-8-sig')

    def text(name, value):
        before = original[name]
        output[name] = (b'\xef\xbb\xbf' if before.startswith(b'\xef\xbb\xbf') else b'') + value.encode('utf-8')

    definition = read('map/definition.csv')
    newline = '\r\n' if '\r\n' in definition else '\n'
    rows = {int(parts[0]): parts for line in definition.splitlines() if (parts := line.split(';'))[0].isdigit()}
    assert max(rows) == 21515, 'Filler split is already applied or map revision changed'
    province_name = 'map/provinces.bmp'
    original[province_name] = (ROOT/province_name).read_bytes()
    rgb = np.array(Image.open(ROOT/province_name))
    packed = (rgb[:, :, 0].astype(np.uint32) << 16) | (rgb[:, :, 1].astype(np.uint32) << 8) | rgb[:, :, 2]
    previous = packed.copy()
    colors = {tuple(map(int, row[1:4])) for row in rows.values()}
    splits = []
    for i, old in enumerate(FILLERS):
        color = tuple(map(int, rows[old][1:4]))
        value = (color[0] << 16) | (color[1] << 8) | color[2]
        ys, xs = np.where(packed == value)
        left, right, top, bottom = int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())
        assert right-left+1 == 511 and top == 736 and bottom == 895
        cut = left + (right-left+1)//2
        new = 21516+i
        new_color = (17, 253, i+1)
        assert new_color not in colors
        colors.add(new_color)
        mask = (packed == value) & (np.arange(packed.shape[1])[None, :] >= cut)
        rgb[mask] = new_color
        packed[mask] = (new_color[0] << 16) | (new_color[1] << 8) | new_color[2]
        rows[new] = [str(new), *map(str, new_color), *rows[old][4:]]
        splits.append(dict(old=old, new=new, cut=cut, old_center=(left+cut-1)/2, new_center=(cut+right)/2))

    # Rebuild adjacency/coastal data from the resulting bitmap, including wrap.
    reverse = {(int(r[1]) << 16) | (int(r[2]) << 8) | int(r[3]): i for i, r in rows.items()}
    adjacency = {i: set() for i in rows}
    for a, b in [(packed[:, :-1], packed[:, 1:]), (packed[:-1], packed[1:]), (packed[:, -1:], packed[:, :1])]:
        different = a != b
        for c, d in np.unique(np.stack((a[different], b[different]), axis=1), axis=0):
            u, v = reverse[int(c)], reverse[int(d)]
            adjacency[u].add(v)
            adjacency[v].add(u)
    for entry in splits:
        for number in [entry['old'], entry['new']]:
            rows[number][5] = 'true' if any(rows[n][4] == 'sea' for n in adjacency[number]) else 'false'
    text('map/definition.csv', newline.join(';'.join(rows[i]) for i in sorted(rows))+newline)
    output[province_name] = patch_bmp(original[province_name], rgb)
    for name in ['history/states/1902-Jublio.txt', 'map/strategicregions/413-Jublio Walls.txt']:
        source = read(name)
        for entry in splits:
            source, count = re.subn(r'\b'+str(entry['old'])+r'\b', str(entry['old'])+' '+str(entry['new']), source)
            assert count == 1
        source = re.sub(r'(?m)(\b'+str(splits[-1]['new'])+r')[ \t]+(?=\r?$)', r'\1', source)
        text(name, source)

    cache_name = 'modding_documentation/province_adjacencies.csv'
    cache = read(cache_name)
    nl = '\r\n' if '\r\n' in cache else '\n'
    text(cache_name, nl.join(';'.join(map(str, [i, *sorted(adjacency[i])])) for i in sorted(rows))+nl)
    stack_name = 'map/unitstacks.txt'
    stacks = read(stack_name)
    mapping = {s['old']: s for s in splits}
    changed, extra = [], []
    for line in stacks.splitlines():
        fields = line.split(';')
        entry = mapping.get(int(fields[0])) if fields[0].isdigit() else None
        if entry:
            fields[2] = f"{entry['old_center']:.2f}"
            line = ';'.join(fields)
            fields = fields.copy()
            fields[0], fields[2] = str(entry['new']), f"{entry['new_center']:.2f}"
            extra.append(';'.join(fields))
        changed.append(line)
    nl = '\r\n' if '\r\n' in stacks else '\n'
    text(stack_name, nl.join(changed+extra)+nl)
    river_name = 'map/rivers.bmp'
    original[river_name] = (ROOT/river_name).read_bytes()
    river_pixels = np.array(Image.open(ROOT/river_name))
    repaired, river_changes = river_repairs(river_pixels)
    output[river_name] = patch_bmp(original[river_name], repaired)
    # The new province IDs subdivide the same impassable state footprint exactly.
    old_values = [k for k, v in reverse.items() if v in FILLERS]
    all_values = [k for k, v in reverse.items() if v in (*FILLERS, *range(21516, 21522))]
    assert np.array_equal(np.isin(previous, old_values), np.isin(packed, all_values))
    from validate_map import x_crossing_coordinates
    assert not x_crossing_coordinates(packed)
    metadata = dict(splits=splits, river_pixels=river_changes,
                    preserved='State footprint, ownership, impassability, bitmap dimensions, palette and headers',
                    before_sha256={k: hashlib.sha256(v).hexdigest() for k, v in original.items()},
                    after_sha256={k: hashlib.sha256(v).hexdigest() for k, v in output.items()})
    output[MANIFEST] = (json.dumps(metadata, indent=2)+'\n').encode('utf-8')
    return original, output, metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    manifest_path = ROOT/MANIFEST
    if manifest_path.exists():
        applied = json.loads(manifest_path.read_text(encoding='utf-8'))
        if all(hashlib.sha256((ROOT/name).read_bytes()).hexdigest() == sha
               for name, sha in applied['after_sha256'].items()):
            print('Map repairs already applied; recorded output hashes match')
            return
    original, output, metadata = prepare()
    print(f"Six filler splits; {len(metadata['river_pixels'])} river pixels; {len(output)} outputs")
    for name in output:
        print(name)
    if args.write:
        for name, before in original.items():
            assert (ROOT/name).read_bytes() == before, f'Concurrent change: {name}'
        for name, data in output.items():
            (ROOT/name).write_bytes(data)
    else:
        print('Dry run; no files changed')


if __name__ == '__main__':
    main()
