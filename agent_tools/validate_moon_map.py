"""Validate the installed two-moon migration against its approved input/backup.

This complements validate_map.py with texture, preservation, colony, state-group
and explicit local-wrap checks. It never changes game data.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import struct
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import find_objects, label

ROOT = Path(__file__).resolve().parents[1]
PROPOSAL = ROOT / 'agent_configuration/memory/plans/muno-xenon-map'
sys.path.insert(0, str(ROOT / 'legacy_of_kattail_painter/painter_data'))
from model import child, parse, read_text, scalar


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def decode(path, rows):
    rgb = np.asarray(Image.open(path).convert('RGB'), dtype=np.uint32)
    lookup = np.full(1 << 24, -1, dtype=np.int32)
    for pid, row in rows.items():
        lookup[(int(row[1]) << 16) | (int(row[2]) << 8) | int(row[3])] = pid
    return lookup[(rgb[:, :, 0] << 16) | (rgb[:, :, 1] << 8) | rgb[:, :, 2]]


def validate_dividers(report):
    from install_moon_dividers import floats
    assert report['divider_graphics']['status'] == 'applied'
    for kind, expected in [('horizontal', [[0, 0], [4096, 288]]),
                           ('vertical', [[-64, 0], [64, 736]])]:
        blob = (ROOT / f'gfx/models/lok_moon_divider_{kind}.mesh').read_bytes()
        points = floats(blob, 'p')[1].reshape(-1, 3)
        normals = floats(blob, 'n')[1].reshape(-1, 3)
        tangents = floats(blob, 'ta')[1].reshape(-1, 4)
        assert len(points) == len(normals) == len(tangents) == 4994
        assert np.isfinite(points).all() and np.isfinite(tangents).all()
        assert np.allclose(np.stack([points.min(0)[[0, 2]], points.max(0)[[0, 2]]]), expected, atol=.0001)
        assert np.allclose(floats(blob, 'min')[1], points.min(0))
        assert np.allclose(floats(blob, 'max')[1], points.max(0))
        assert np.allclose(np.linalg.norm(normals, axis=1), 1, atol=.00001)
        assert np.allclose(np.sum(normals * tangents[:, :3], axis=1), 0, atol=.00001)
        assert b'PdxMeshBorder\0' in blob
        for suffix in ['d', 'n', 's']:
            assert f'map_border_{suffix}.dds\0'.encode() in blob
    ambient = read_text(ROOT / 'map/ambient_object.txt')
    instances = defaultdict(list)
    for node in parse(ambient):
        if node.key != 'type':
            continue
        kind = scalar(ambient, node.children, 'type')
        for obj in node.children:
            if obj.key == 'object':
                position = child(obj.children, 'position')
                xyz = [float(n.key) for n in position.children]
                instances[kind].append(xyz)
    assert instances['lok_moon_divider_horizontal_entity'] == [[0, 3, 2048]]
    assert instances['lok_moon_divider_vertical_entity'] == [[x, 3, 2336] for x in [0, 1600, 2496, 4096]]
    assert instances['frame_border_logo_entity'] == [[2048, 15, 3148]]
    assert 'space_border_top_1_entity' not in ambient and 'space_border_top_2_entity' not in ambient
    assert len(instances['frame_border_entity']) == len(instances['frame_border_bottom_entity']) == 1


def validate_disks(root):
    """Check the circular map independently of the retired rectangular export."""
    import re
    rows = {int(f[0]): f for line in (root / 'map/definition.csv').read_text(encoding='utf-8-sig').splitlines()
            if (f := line.split(';'))[0].isdigit()}
    ids = decode(root / 'map/provinces.bmp', rows)
    top = set(np.unique(ids[:856]))
    boxes = find_objects(ids)
    for pid in top:
        sl = boxes[pid - 1]
        assert label(ids[sl] == pid)[1] == 1, ('Disconnected', pid)
    def membership(folder):
        for path in (root / folder).glob('*.txt'):
            t = read_text(path)
            block = re.search(r'\bprovinces\s*=\s*\{([^}]*)', t)
            if block:
                ps = set(map(int, re.findall(r'\d+', block[1])))
                if ps & top:
                    yield int(re.search(r'\bid\s*=\s*(\d+)', t)[1]), ps, t
    regions = {p: rid for rid, ps, _ in membership('map/strategicregions') for p in ps}
    states, owners, impassable = {}, {}, set()
    for sid, ps, t in membership('history/states'):
        states[sid] = ps
        owners[sid] = re.search(r'\bowner\s*=\s*(\w+)', t)[1]
        if re.search(r'\bimpassable\s*=\s*yes', t):
            impassable.add(sid)
        assert len({regions[p] for p in ps}) == 1, ('Split region', sid)
    for sid, tag in {669:'MUN', 671:'XEN', 679:'KTZ', 701:'GAL', 702:'KTN', 703:'ROQ',
                     704:'ROQ', 705:'KTZ', 706:'ROQ', 713:'KTZ', 714:'KTZ'}.items():
        assert owners[sid] == tag and sid not in impassable, sid
    y, x = np.indices((736, 4096)) + .5
    for cx, radius, count, tag, rim, continent in [(1588, 158, 40, 'MUN', 1724, '13'),
                                                   (2356, 310, 80, 'XEN', 1900, '14')]:
        d = np.hypot(x - cx, y - 368)
        face = set(np.unique(ids[:736][d < radius]))
        assert len(face) == count
        assert all(rows[p][4:6] == ['land', 'false'] for p in face)
        assert owners[rim] == tag and rim in impassable
        assert np.array_equal(np.isin(ids[:736], list(states[rim])), (d >= radius) & (d < radius + 5))
        assert face | states[rim] == {p for p in rows if rows[p][7] == continent}
        assert all(rows[p][4:6] == ['land', 'true'] for p in states[rim])
        assert all(s not in impassable and len(ps) == 1 for s, ps in states.items() if ps & face)
        # Trim the circular rim before reading either end of a latitude.
        expected = Counter()
        for line, mask in zip(ids[:736], d < radius):
            cells = line[mask]
            if len(cells) and cells[0] != cells[-1]:
                expected[tuple(sorted((cells[0], cells[-1])))] += 1
        face_ids = np.where(d < radius, ids[:736], 0)
        direct = set()
        for axis in (0, 1):
            other = np.roll(face_ids, 1, axis=axis)
            edges = (face_ids != other) & (face_ids != 0) & (other != 0)
            direct.update(tuple(sorted(pair)) for pair in zip(face_ids[edges], other[edges]))
        name = 'Muno' if tag == 'MUN' else 'Xenon'
        links = [tuple(sorted(map(int, line.split(';')[:2])))
                 for line in read_text(root / 'map/adjacencies.csv').splitlines()
                 if line.endswith('LOK MOON WRAP ' + name)]
        assert len(links) == len(set(links))
        assert set(links) == {pair for pair, n in expected.items() if n >= 2} - direct, name + ' wrap links'
        if tag == 'MUN':
            assert np.array_equal(ids[:736] == 20906, d < 19)
            assert np.array_equal(np.isin(ids[:736], [20901,20906,20895,20903]), d < 32)
            for s, p in zip(range(707,711), [20901,20906,20895,20903]):
                assert states[s] == {p} and owners[s] == 'MON'
    for s, ps in states.items():
        if rows[min(ps)][7] == '15':
            assert s in impassable and owners[s] == 'ZZZ', s
    ambient = read_text(root / 'map/ambient_object.txt')
    assert 'lok_moon_divider_vertical_entity' not in ambient
    assert ambient.count('lok_moon_divider_horizontal_entity') == 1
    assert not (root / 'map/buildings.txt').read_bytes().endswith((b'\r', b'\n'))
    print('Lunar disks passed: 40/80 surface provinces, MON 64 px, ownership, rings, coasts, regions and connectivity.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--textures', type=Path)
    parser.add_argument('--legacy', action='store_true', help='Check the archived rectangular migration instead')
    args = parser.parse_args()
    if not args.legacy:
        return validate_disks(ROOT)
    report = json.loads((PROPOSAL / 'implementation.json').read_text(encoding='utf-8'))
    audit = json.loads((PROPOSAL / 'audit.json').read_text(encoding='utf-8'))
    assert report['status'] == 'applied'
    backup = Path(report['backup']) / 'original'
    for relative, expected in report['changed_files'].items():
        assert digest(ROOT / relative) == expected, 'Post-export change: ' + relative
    validate_dividers(report)
    rows = {int(f[0]): f for line in (ROOT / 'map/definition.csv').read_text(encoding='utf-8-sig').splitlines() if (f := line.split(';'))[0].isdigit()}
    ids = decode(ROOT / 'map/provinces.bmp', rows)
    original = decode(backup / 'map/provinces.bmp', rows)
    approved = decode(PROPOSAL / 'provinces.png', rows)
    assert ids.shape == (3072, 4096)
    fixes = report.get('engine_geometry_repairs', {})
    changed_lower = ids[888:] != original[888:]
    assert all(rows[int(pid)][7] == '15' for pid in np.unique(original[888:][changed_lower])), 'Flusion pixels changed'
    assert np.array_equal(ids[1025:], original[1025:]), 'Pixels below the old divider changed'
    assert set(map(int, np.unique(ids))) == set(map(int, np.unique(original)))
    pool = {p['province_id'] for p in audit['provinces']}
    permutation = np.arange(max(rows) + 1)
    for before, after in report['province_id_permutation'].items():
        permutation[int(before)] = after
    for name, x, continent, count in [('Muno', 64, 13, 210), ('Xenon', 2560, 14, 209)]:
        moon = ids[:736, x:x + 1472]
        expected = permutation[approved[:736, x:x + 1472]]
        changed = moon != expected
        touched = fixes.get('touched_moon_ids', [])
        assert np.all(~changed | np.isin(moon, touched) | np.isin(expected, touched)), name + ' has unrecorded border changes'
        provinces = set(map(int, np.unique(moon)))
        assert len(provinces) == count
        for pid in provinces:
            assert rows[pid][4:] == ['land', 'false', name.lower(), str(continent)], (name, pid, rows[pid])
        for pid, bounds in enumerate(find_objects(moon), start=1):
            if bounds is not None:
                assert label(moon[bounds] == pid)[1] == 1, ('Disconnected province', pid)
                assert bounds[1].stop - bounds[1].start < 512 and bounds[0].stop - bounds[0].start < 384, ('Oversized province', pid)
    mon = {p['province_id'] for p in audit['provinces'] if p['source_owner'] == 'MON'}
    assert np.array_equal(np.isin(ids, list(mon)), np.isin(approved, list(mon)))
    assert np.isin(ids, list(mon)).sum() == 6802
    province_state, states, owners = {}, {}, Counter()
    native_moons = set(audit['old_muno_ids'] + audit['old_xenon_ids'])
    for record in audit['source_states']:
        relative, sid = record['path'], record['id']
        text = read_text(ROOT / relative)
        node = child(parse(text), 'state')
        history = child(node.children, 'history')
        provinces = {int(n.key) for n in child(node.children, 'provinces').children}
        assert provinces == set(record['provinces'])
        assert scalar(text, node.children, 'impassable') != 'yes'
        owner = scalar(text, history.children, 'owner')
        owners[owner] += 1
        if provinces & native_moons:
            assert owner == record['owner']
            if sid not in {669, 671}:
                assert digest(ROOT / relative) == record['sha256'], ('Existing lunar state changed', relative)
        else:
            expected_name = next(p['proposed_moon'] for p in audit['provinces'] if p['province_id'] in provinces)
            assert owner == ('MUN' if expected_name == 'Muno' else 'XEN')
            assert scalar(text, node.children, 'manpower') == '1'
        states[sid] = provinces
        for pid in provinces:
            assert pid not in province_state
            province_state[pid] = sid
    assert set(province_state) == pool
    region_for = {}
    for path in sorted((ROOT / 'map/strategicregions').glob('*.txt')):
        text = read_text(path)
        region = child(parse(text), 'strategic_region')
        rid = int(scalar(text, region.children, 'id'))
        provinces = {int(n.key) for n in child(region.children, 'provinces').children}
        moon_members = provinces & pool
        if moon_members:
            assert moon_members == provinces
            assert len({rows[pid][7] for pid in provinces}) == 1
        for pid in provinces:
            assert pid not in region_for
            region_for[pid] = rid
    for sid, provinces in states.items():
        assert len({region_for[pid] for pid in provinces}) == 1, ('State crosses strategic regions', sid)
    # Existing connected state groups must remain connected under physical borders.
    graph = defaultdict(set)
    for a, b in [(ids[:, :-1], ids[:, 1:]), (ids[:-1], ids[1:])]:
        mask = a != b
        for p, q in np.unique(np.stack((a[mask], b[mask]), axis=1), axis=0):
            graph[int(p)].add(int(q))
            graph[int(q)].add(int(p))
    for sid, provinces in states.items():
        remaining = set(provinces)
        frontier = [remaining.pop()]
        while frontier:
            for pid in graph[frontier.pop()] & remaining:
                remaining.remove(pid)
                frontier.append(pid)
        assert not remaining, ('Disconnected state', sid)
    for path in (ROOT / 'history/states').glob('*.txt'):
        text = read_text(path)
        state = child(parse(text), 'state')
        history = child(state.children, 'history')
        assert scalar(text, history.children, 'owner') not in report['retired_country_starts']
    for path in (ROOT / 'history/countries').glob('*.txt'):
        if path.name[:3] in report['retired_country_starts']:
            text = read_text(path)
            nodes = parse(text)
            assert {n.key for n in nodes} == {'capital', 'set_research_slots'}, ('Retired start has active setup', path)
            native = read_text(backup / path.relative_to(ROOT))
            assert scalar(text, nodes, 'capital') == scalar(native, parse(native), 'capital')
            assert scalar(text, nodes, 'set_research_slots') == '0'
    wraps = defaultdict(set)
    for line in (ROOT / 'map/adjacencies.csv').read_text(encoding='utf-8-sig').splitlines():
        if 'LOK MOON WRAP ' in line:
            fields = line.split(';')
            name = fields[-1].rsplit(' ', 1)[-1]
            a, b = map(int, fields[:2])
            assert fields[2:9] == ['', '-1', '2000', '2250', '2004', '2250', '']
            assert rows[a][7] == rows[b][7]
            wraps[name].add(tuple(sorted((a, b))))
    for name, x in [('Muno', 64), ('Xenon', 2560)]:
        expected = {tuple(sorted((int(a), int(b)))) for a, b in zip(ids[:736, x], ids[:736, x + 1471]) if a != b}
        assert wraps[name] == expected
    for relative in ['map/heightmap.bmp', 'map/terrain.bmp', 'map/rivers.bmp', 'map/cities.bmp', 'map/trees.bmp']:
        if not (backup / relative).exists():
            continue
        current, previous = Image.open(ROOT / relative), Image.open(backup / relative)
        assert current.mode == previous.mode and current.size == previous.size
        start = round(888 * current.height / 3072)
        assert np.array_equal(np.asarray(current)[start:], np.asarray(previous)[start:]), relative
        if previous.mode == 'P':
            assert current.getpalette() == previous.getpalette(), relative + ' palette changed'
    for relative in ['map/terrain/colormap_rgb_cityemissivemask_a.dds', 'map/terrain/colormap_water_0.dds', 'map/terrain/colormap_water_1.dds', 'map/terrain/colormap_water_2.dds']:
        current, previous = Image.open(ROOT / relative), Image.open(backup / relative)
        assert current.mode == previous.mode and current.size == previous.size
        start = round(888 * current.height / 3072)
        assert np.array_equal(np.asarray(current)[start:], np.asarray(previous)[start:]), relative + ' changed Flusion texture'
        a, b = (ROOT / relative).read_bytes()[:128], (backup / relative).read_bytes()[:128]
        for offset in [28, 84, 88]:
            assert a[offset:offset + 4] == b[offset:offset + 4], relative + ' DDS format changed'
    for relative in ['map/buildings.txt', 'map/unitstacks.txt']:
        old = (backup / relative).read_text(encoding='utf-8-sig').splitlines()
        current = (ROOT / relative).read_text(encoding='utf-8-sig').splitlines()
        affected = set(states) | {966, 967, 1902} if 'buildings' in relative else pool | {int(i) for i in np.unique(ids[:888])} | {pid for pid, row in rows.items() if row[7] == '15'}
        def untouched(lines):
            return [l for l in lines if l.split(';')[0].isdigit() and int(l.split(';')[0]) not in affected]
        assert untouched(old) == untouched(current), relative + ' changed unrelated placements'
    if args.textures:
        diffuse = np.asarray(Image.open(ROOT / 'map/terrain/colormap_water_0.dds').convert('RGB'))
        for name, x in [('Muno', 32), ('Xenon', 1280)]:
            path = args.textures / (name + ' color.png')
            assert digest(path) == report['textures']['moon_textures'][path.name]['sha256']
            expected = np.asarray(Image.open(path).convert('RGB').resize((736, 368), Image.Resampling.LANCZOS))
            assert np.array_equal(diffuse[:368, x:x + 736], expected), name + ' texture mismatch'
    assert not (ROOT / 'map/buildings.txt').read_bytes().endswith((b'\r', b'\n')), 'Building reader would see a trailing empty record'
    print(f'Moon migration validation passed: recorded geometry/bounds; MON/colonies; 407 state groups; {sum(map(len, wraps.values()))} wraps; source textures; native formats; unchanged Flusion/placements; landless starts.')


if __name__ == '__main__':
    main()
