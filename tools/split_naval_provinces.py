"""Repartition planetary seas from the pre-split map. Dry run unless --write.
Run from the mod root with Python, numpy, Pillow and scipy. Keep land, space,
small provinces, terrain boundaries and all existing IDs. See agent decisions.
"""
import argparse
from collections import Counter, defaultdict
from pathlib import Path
import re

import numpy as np
from PIL import Image
from scipy import ndimage as nd
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist
from validate_map import x_crossing_coordinates

MAP = Path('map')
NEIGHBORS = Path('modding_documentation/province_adjacencies.csv')
TARGET = 2122
LIMIT = 3200


def read(path):
    with path.open(encoding='utf-8', newline='') as stream:
        return stream.read()


def pixels(grid, pid, boxes):
    box = boxes[pid - 1]
    return np.argwhere(grid[box] == pid) + [s.start for s in box]


def partition(mask, rng):
    """Balance a slightly warped power diagram, then reattach detached pieces."""
    pts = np.argwhere(mask)
    count = max(1, round(len(pts) / TARGET))
    centers = pts[rng.choice(len(pts), count, replace=False)].astype(float)
    smooth = [nd.gaussian_filter(rng.normal(size=mask.shape), 7)[mask] * 33 for _ in range(2)]
    warped = pts + np.column_stack(smooth)
    weights = np.zeros(count)
    for step in range(33):
        labels = (cdist(warped, centers, 'sqeuclidean') - weights).argmin(1)
        sizes = np.bincount(labels, minlength=count)
        weights += .39 * (len(pts) / count - sizes)
        if step < 15:
            for axis in range(2):
                sums = np.bincount(labels, weights=warped[:, axis], minlength=count)
                np.divide(sums, sizes, out=centers[:, axis], where=sizes > 0)
    tiles = np.zeros(mask.shape, dtype=int)
    tiles[mask] = labels + 1
    # Keep one connected core per seed. Grow only into unassigned fragments.
    for i, bounds in enumerate(nd.find_objects(tiles), 1):
        if not bounds:
            continue
        part = tiles[bounds]
        groups, num = nd.label(part == i)
        if num > 1:
            biggest = 1 + np.argmax(np.bincount(groups.ravel())[1:])
            part[(groups > 0) & (groups != biggest)] = 0
    while True:
        holes = mask & (tiles == 0)
        if not holes.any():
            break
        tiles[holes] = nd.maximum_filter(tiles, footprint=nd.generate_binary_structure(2, 1))[holes]
    return tiles


def connected(grid, i):
    y, x = np.where(grid == i)
    return len(y) and nd.label(grid[y.min():y.max()+1, x.min():x.max()+1] == i)[1] == 1


def fix_crossings(grid, group):
    """Change only a shared internal edge. Check connectivity after each move."""
    h, w = grid.shape
    for _ in range(10):
        bad = x_crossing_coordinates(grid)
        if not bad:
            return
        for x, y in bad:
            cells = [(y + dy, (x + dx) % w) for dy, dx in [(0,0),(0,1),(1,1),(1,0)]]
            if len({grid[p] for p in cells}) < 4:
                continue
            for j in range(8):
                pt = cells[j % 4]
                old = grid[pt]
                new = grid[cells[(j + (1 if j < 4 else -1)) % 4]]
                if abs(pt[1] - cells[(j + (1 if j < 4 else -1)) % 4][1]) > 1:
                    continue
                if not group[old] or group[old] != group[new]:
                    continue
                grid[pt] = new
                r, c = pt
                patch = grid[max(0,r-1):r+2, [(c-1)%w,c,(c+1)%w]]
                if not any(cx < 2 for cx, cy in x_crossing_coordinates(patch)) and connected(grid, old):
                    break
                grid[pt] = old
    assert not x_crossing_coordinates(grid), x_crossing_coordinates(grid)[:10]


def edges(grid):
    neighbors = defaultdict(set)
    for axis in [0, 1]:
        other = np.roll(grid, -1, axis)
        diff = grid != other
        if not axis:
            diff[-1] = False
        for y, x in zip(*np.where(diff)):
            a, b = int(grid[y,x]), int(other[y,x])
            neighbors[a].add(b)
            neighbors[b].add(a)
    return neighbors



def protect_straits(old, mask, key):
    """Reserve compact water corridors between the Duuhr crossing shores."""
    reserved = np.zeros(old.shape, dtype=int)
    if key not in (235, 256):
        return reserved
    for line in read(MAP/'adjacencies.csv').splitlines():
        if 'Duuhr' not in line:
            continue
        a, b, _, through = line.split(';')[:4]
        if not (old[mask] == int(through)).any():
            continue
        available = mask & (reserved == 0)
        distances = []
        for pid in (a, b):
            shore = nd.binary_dilation(old == int(pid)) & available
            assert shore.any(), (key, pid)
            dist = np.full(mask.shape, 100000, dtype=int)
            dist[shore] = 0
            for n in range(1, 200):
                shore = nd.binary_dilation(shore) & available & (dist == 100000)
                dist[shore] = n
            distances.append(dist)
        remaining = distances[1]
        pt = np.unravel_index(np.argmin(np.where(distances[0] == 0, remaining, 100000)), mask.shape)
        path = np.zeros(mask.shape, dtype=bool)
        path[pt] = True
        assert remaining[pt] < 100000
        while remaining[pt]:
            y,x = pt
            options = [(y+dy,x+dx) for dy,dx in [(0,1),(0,-1),(1,0),(-1,0)]
                       if 0 <= y+dy < mask.shape[0] and 0 <= x+dx < mask.shape[1]]
            pt = min(options, key=lambda p: (remaining[p],abs(p[0]-y)))
            path[pt] = True
        cost = nd.distance_transform_edt(~path)
        corridor = available & (cost <= np.partition(cost[available], TARGET)[TARGET])
        components, count = nd.label(corridor)
        if count > 1:
            corridor = components == 1 + np.argmax(np.bincount(components.ravel())[1:])
        assert all((d[corridor] == 0).any() for d in distances), (a,b)
        reserved[corridor] = int(through)
    return reserved

def overlap_table(original, grid, regions, editable, boxes):
    lines = ['region;old_id;new_id;shared_pixels\r\n']
    for i in sorted(editable):
        box = boxes[i-1]
        ids, counts = np.unique(grid[box][original[box] == i], return_counts=True)
        for j,n in zip(ids,counts):
            lines.append(f'{regions[i]};{i};{j};{n}\r\n')
    return ''.join(lines)


def main(write):
    defs = [line.split(';') for line in read(MAP/'definition.csv').splitlines()]
    assert len(defs) == 21546, 'Expected pre-split definitions'
    rgb = np.array([row[1:4] for row in defs], dtype=np.uint8)
    lut = np.zeros(1 << 24, dtype=np.int32)
    lut[rgb.astype(int) @ [65536,256,1]] = np.arange(len(defs))
    original = lut[np.asarray(Image.open(MAP/'provinces.bmp')).astype(int) @ [65536,256,1]]
    h, w = original.shape
    boxes = nd.find_objects(original)
    sizes = np.bincount(original.ravel())
    groups = defaultdict(list)
    files = {}
    regions = {}
    for path in sorted((MAP/'strategicregions').glob('*.txt')):
        text = read(path)
        key = int(re.search(r'\bid\s*=\s*(\d+)', text)[1])
        files[key] = path
        block = re.search(r'provinces\s*=\s*\{([^}]*)', text)[1]
        for i in map(int, re.findall(r'\d+', block)):
            if defs[i][4] != 'sea':
                continue
            regions[i] = key
            if 'water_space' not in text and sizes[i] > LIMIT:
                groups[key, defs[i][6]].append(i)
    editable = {i for ids in groups.values() for i in ids}
    assert len(editable) == 384 and not editable.intersection(i for i in regions if regions[i] == 51)
    grid = original.copy()
    group = defaultdict(int)
    added = defaultdict(list)
    for number, ((key, terrain), ids) in enumerate(sorted(groups.items()), 1):
        rng = np.random.default_rng(key)
        coords = np.vstack([pixels(original, i, boxes) for i in ids])
        lo = np.maximum(0, coords.min(0) - 12)
        hi = coords.max(0) + 13
        if key in (101, 231, 265):  # match the approved sample windows
            ref = np.vstack([pixels(original,i,boxes) for i in regions if regions[i] == key])
            lo = ref.min(0) + (np.ptp(ref, axis=0) - [410,440]) // 2
            hi = lo + [410,440]
        bounds = tuple(slice(a,b) for a,b in zip(lo,hi))
        old = original[bounds]
        dest = grid[bounds]
        # Never give one ID a box spanning the horizontal seam.
        parts, num = nd.label(np.isin(old, ids))
        for index, box in enumerate(nd.find_objects(parts), 1):
            if key in (101,231,265,235,256):
                box = np.s_[:,:]
            mask = parts[box] == index
            before = old[box][mask]
            prior = np.unique(before)
            assert all((before == i).sum() == sizes[i] for i in prior), (key, prior)
            reserved = protect_straits(old[box], mask, key)
            if reserved.any():
                parts_left, nleft = nd.label(mask & (reserved == 0))
                cells = np.zeros(mask.shape, dtype=int)
                for part in range(1,nleft+1):
                    component = parts_left == part
                    if component.sum() < 1000:
                        border = reserved[nd.binary_dilation(component) & (reserved != 0)]
                        reserved[component] = np.bincount(border).argmax()
                        continue
                    tile = partition(component, rng)
                    cells[component] = tile[component] + cells.max()
                for pid in np.unique(reserved[reserved > 0]):
                    cells[reserved == pid] = cells.max() + 1
            else:
                cells = partition(mask, rng)
            labels = cells[mask]
            unique = np.unique(labels)
            overlap = np.array([np.bincount(labels[before == i], minlength=cells.max()+1)[unique] for i in prior])
            rows, cols = linear_sum_assignment(overlap, maximize=True)
            assert len(rows) == len(prior)
            lookup = dict(zip(unique[cols], prior[rows]))
            for label in unique:
                if label not in lookup:
                    pid = len(defs)
                    lookup[label] = pid
                    added[key].append(pid)
                    regions[pid] = key
                    defs.append([str(pid),'','','','sea','false',terrain,'0'])
                group[lookup[label]] = number
            table = np.zeros(cells.max()+1, dtype=int)
            for label, pid in lookup.items():
                table[label] = pid
            dest[box][mask] = table[labels]
    fix_crossings(grid, group)
    after = nd.find_objects(grid)
    changed = editable | {i for ids in added.values() for i in ids}
    assert np.array_equal(grid[~np.isin(original,list(editable))], original[~np.isin(original,list(editable))])
    counts = np.bincount(grid.ravel())
    for i in changed:
        assert nd.label(grid[after[i-1]] == i)[1] == 1, i
    print(len(added), 'regions,',len(changed),'redrawn',np.percentile(counts[list(changed)],[0,1,50,99,100]))
    assert all(1000 <= counts[i] <= LIMIT for i in changed)
    neighbors = edges(grid)

    outputs = {NEIGHBORS.with_name('naval_province_overlap.csv'): overlap_table(original, grid, regions, editable, boxes)}
    # Use the old shore segment, not the closest water in an arbitrary direction.
    shores = defaultdict(list)
    for axis in [0,1]:
        other = np.roll(original, -1, axis)
        diff = (original != other) & np.isin(other,list(editable))
        for y,x in zip(*np.where(diff)):
            shores[original[y,x],other[y,x]].append((int(y)+int(axis==0),(int(x)+axis)%w))
        diff = (original != other) & np.isin(original,list(editable))
        for y,x in zip(*np.where(diff)):
            shores[other[y,x],original[y,x]].append((int(y),int(x)))
    lines = read(MAP/'buildings.txt').splitlines(keepends=True)
    total = Counter()
    for j,line in enumerate(lines):
        fields = line.rstrip('\r\n').split(';')
        i = int(fields[-1])
        if i not in editable:
            continue
        kind = fields[1]
        assert kind in ('naval_base','naval_base_spawn')
        x, y = round(float(fields[2])), h - 1 - round(float(fields[4]))
        land = original[y,x]
        assert defs[land][4] == 'land'
        def distance(pt):
            dx = abs(x - pt[1])
            return (y-pt[0])**2 + min(dx,w-dx)**2
        pt = min(shores[land,i],key=distance)
        pid = grid[pt]
        assert pid in neighbors[land] and regions[pid] == regions[i]
        total[kind] += 1
        lines[j] = line[:line.rfind(';')+1] + str(pid) + line[len(line.rstrip('\r\n')):]
    outputs[MAP/'buildings.txt'] = ''.join(lines)
    print('Checked port exits',total)
    lines = read(MAP/'adjacencies.csv').splitlines(keepends=True)
    from scipy.spatial import cKDTree
    for j,line in enumerate(lines):
        fields = line.split(';')
        if fields[2] != 'sea':
            continue
        a,b,t = map(int,(fields[0],fields[1],fields[3]))
        if t in editable:
            choices = neighbors[a] & neighbors[b] & changed
            candidates = [i for i in choices if regions[i] == regions[t]]
            assert candidates, (a,b,t,choices)
            fields[3] = str(max(sorted(candidates),key=lambda i: np.sum(original[after[i-1]][grid[after[i-1]]==i] == t)))
        for index,i in enumerate((a,b)):
            if i not in editable:
                continue
            # Canals can span several land provinces. Use the closest original
            # water to the through province for each mouth, including the seam.
            water = pixels(original,i,boxes)
            land = pixels(original,t,boxes)
            tree = cKDTree(np.vstack([land,land+[0,w],land-[0,w]]))
            distances = tree.query(water)[0]
            pid = grid[tuple(water[distances.argmin()])]
            assert regions[pid] == regions[i]
            if shores[t,i]:
                assert pid in neighbors[t]
            fields[index] = str(pid)
        assert fields[0] != fields[1]
        if a in editable or b in editable:
            assert int(fields[0]) not in neighbors[int(fields[1])], line
        lines[j] = ';'.join(fields)
    outputs[MAP/'adjacencies.csv'] = ''.join(lines)

    # A Gulf tile supplies the fleet, convoy and combat stack layout. Project
    # every offset onto interior water of its own tile, including concave bays.
    stacks = read(MAP/'unitstacks.txt').splitlines(keepends=True)
    template = [line.strip().split(';') for line in stacks if line.startswith('225;')]
    offsets = np.array([[-float(f[4]),float(f[2])] for f in template])
    offsets -= offsets[0].copy()
    def positions(i):
        points = pixels(grid,i,after)
        depth = nd.distance_transform_edt(np.pad(grid[after[i-1]] == i,1))[1:-1,1:-1]
        inside = points[depth[grid[after[i-1]] == i] >= 2]
        center = points.mean(0)
        tree = cKDTree(inside)
        anchor = inside[tree.query(center)[1]]
        coords = inside[tree.query(anchor + offsets)[1]]
        result = []
        for f,(y,x) in zip(template,coords):
            assert grid[y,x] == i
            result.append(f'{i};{f[1]};{x:.2f};9.50;{h-1-y:.2f};{f[5]};{f[6]}\r\n')
        return ''.join(result)
    result = []
    for line in stacks:
        i = int(line.partition(';')[0])
        if i not in editable:
            result.append(line)
        elif line.split(';')[1] == '0':
            result.append(positions(i))
    result.extend(positions(i) for i in range(len(rgb),len(defs)))
    outputs[MAP/'unitstacks.txt'] = ''.join(result)
    for k, ids in added.items():
        path = files[k]
        text = read(path)
        block = re.search(r'provinces\s*=\s*\{([^}]*)',text)
        pos = block.start(1) + len(block[1].rstrip())
        nl = '\r\n' if '\r\n' in text else '\n'
        extra = ''.join(nl + '\t\t' + ' '.join(map(str, ids[n:n+16])) for n in range(0,len(ids),16))
        outputs[path] = text[:pos] + extra + text[pos:]
    # Append unique colors; never recolor a pre-existing ID.
    taken = {tuple(c) for c in rgb}
    colors = iter((r,g,b) for r in range(12,100) for g in range(20,100) for b in range(1,255))
    for i in sorted(changed):
        if i >= len(rgb):
            color = next(c for c in colors if c not in taken)
            defs[i][1:4] = map(str,color)
        defs[i][5] = 'true' if any(defs[n][4]=='land' for n in neighbors[i]) else 'false'
    outputs[MAP/'definition.csv'] = ''.join(';'.join(row)+'\r\n' for row in defs)
    outputs[NEIGHBORS] = ''.join(';'.join(map(str,[i,*sorted(neighbors[i])]))+'\r\n' for i in range(len(defs)))
    colors = np.array([row[1:4] for row in defs], dtype=np.uint8)
    assert len(set(map(tuple,colors))) == len(defs)
    print('Planetary seas:',len(regions)-93,'last ID:',len(defs)-1)
    if write:
        for path,text in outputs.items():
            with path.open('w',encoding='utf-8',newline='') as stream:
                stream.write(text)
        Image.fromarray(colors[grid]).save(MAP/'provinces.bmp')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    main(parser.parse_args().write)
