"""Stage/apply the approved two-moon map, preserving native IDs and Flusion.

Dry run is the default. Inputs and every replacement are hash guarded; originals
and staged outputs are retained under the painter's ignored backups directory.
The approved proposal raster is an input, never regenerated against migrated data.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict, deque
from datetime import datetime
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import re
import shutil
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation, distance_transform_edt, find_objects, label
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
PROPOSAL = ROOT / 'modding_documentation/agent_memory/plans/muno-xenon-map'
sys.path.insert(0, str(ROOT / 'legacy_of_kattail_painter/painter_data'))
from model import World, child, parse, read_text, scalar, value
from source_io import encode_source
from state_positions import StatePositions

W, H, TOP = 4096, 3072, 888
MOON_W, MOON_H = 1472, 736
MOONS = {'Muno': (64, 'MUN', 13), 'Xenon': (2560, 'XEN', 14)}


def sha(data):
    return hashlib.sha256(data).hexdigest()


class Export:
    def __init__(self):
        stamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
        self.folder = ROOT / 'legacy_of_kattail_painter/painter_data/backups' / ('moon_map_' + stamp)
        self.stage = self.folder / 'staged'
        self.original = self.folder / 'original'
        self.inputs = {}
        self.changes = {}
        self.stage.mkdir(parents=True)

    def source(self, relative):
        path = ROOT / relative
        blob = path.read_bytes() if path.is_file() else None
        self.inputs.setdefault(relative, sha(blob) if blob is not None else None)
        return blob

    def put(self, relative, blob):
        original = self.source(relative)
        if blob == original:
            return
        path = self.stage / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(blob)
        self.changes[relative] = sha(blob)

    def text(self, relative, text):
        self.put(relative, encode_source(text, self.source(relative) or b''))

    def image(self, relative, image):
        native = self.source(relative)
        if native is not None and relative.endswith('.bmp'):
            previous = Image.open(io.BytesIO(native))
            if previous.mode == image.mode and previous.size == image.size and np.array_equal(np.asarray(previous), np.asarray(image)):
                if image.mode != 'P' or previous.getpalette() == image.getpalette():
                    return
        output = io.BytesIO()
        image.save(output, format=Path(relative).suffix.lstrip('.').upper())
        blob = output.getvalue()
        if native is not None and relative.endswith('.dds'):
            # Pillow writes 0 for a single mip; these native maps explicitly use 1.
            assert native[28:32] == b'\x01\x00\x00\x00'
            blob = blob[:28] + native[28:32] + blob[32:]
        self.put(relative, blob)

    def clone(self, folder):
        for path in sorted((ROOT / folder).rglob('*')):
            if path.is_file():
                relative = path.relative_to(ROOT).as_posix()
                target = self.stage / relative
                if not target.exists():
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(self.source(relative))

    def commit(self):
        for relative, expected in self.inputs.items():
            path = ROOT / relative
            actual = sha(path.read_bytes()) if path.exists() else None
            if actual != expected:
                raise RuntimeError('Source changed during export: ' + relative)
        for relative in self.changes:
            path = ROOT / relative
            if path.exists():
                backup = self.original / relative
                backup.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, backup)
        applied = []
        try:
            for relative in sorted(self.changes):
                path = ROOT / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes((self.stage / relative).read_bytes())
                applied.append(relative)
        except Exception:
            for relative in reversed(applied):
                path, backup = ROOT / relative, self.original / relative
                if backup.exists():
                    path.write_bytes(backup.read_bytes())
                else:
                    path.unlink()
            raise


def replace_fields(text, container, changes):
    patches = []
    for key, replacement in changes.items():
        matches = [n for n in container.children if n.key == key]
        if not matches:
            raise ValueError('Missing field: ' + key)
        node = matches[0]
        patches.append((node.value_start, node.end, replacement))
    for start, end, replacement in sorted(patches, reverse=True):
        text = text[:start] + replacement + text[end:]
    return text


def pack_ids(image, rows):
    array = np.asarray(image.convert('RGB'), dtype=np.uint32)
    lookup = np.full(1 << 24, -1, dtype=np.int32)
    for pid, row in rows.items():
        lookup[(int(row[1]) << 16) | (int(row[2]) << 8) | int(row[3])] = pid
    ids = lookup[(array[:, :, 0] << 16) | (array[:, :, 1] << 8) | array[:, :, 2]]
    return ids


def graph_for(ids):
    graph = defaultdict(set)
    for a, b in [(ids[:, :-1], ids[:, 1:]), (ids[:-1], ids[1:])]:
        different = a != b
        pairs = np.unique(np.stack((a[different], b[different]), axis=1), axis=0)
        for x, y in pairs:
            graph[int(x)].add(int(y))
            graph[int(y)].add(int(x))
    return graph


def interior_points(ids, pool):
    boxes = find_objects(ids)
    result = {}
    for pid in sorted(pool):
        bounds = boxes[pid - 1]
        mask = ids[bounds] == pid
        padded = np.pad(mask, 1)
        depth = distance_transform_edt(padded)[1:-1, 1:-1]
        y, x = np.unravel_index(np.argmax(depth), depth.shape)
        result[pid] = (int(x + bounds[1].start), int(y + bounds[0].start))
    return result


def relabel_connected_states(ids, audit):
    """Only permute recycled IDs; preserve all approved province boundaries."""
    fixed = set(audit['old_muno_ids'] + audit['old_xenon_ids'])
    graph = graph_for(ids[:TOP])
    available = {p['province_id'] for p in audit['provinces']} - fixed
    by_moon = {name: {p['province_id'] for p in audit['provinces'] if p['proposed_moon'] == name} for name in MOONS}
    mapping = {pid: pid for pid in fixed}
    allocations = []
    for state in audit['source_states']:
        group = state['provinces']
        if len(group) == 1:
            continue
        name = next(name for name, group_ids in by_moon.items() if group[0] in group_ids)
        choices = sorted(available & by_moon[name])
        cluster = None
        for start in choices:
            queue, seen = deque([start]), {start}
            while queue and len(seen) < len(group):
                for neighbour in sorted(graph[queue.popleft()] & available & by_moon[name]):
                    if neighbour not in seen:
                        seen.add(neighbour)
                        queue.append(neighbour)
                        if len(seen) == len(group):
                            break
            if len(seen) == len(group):
                cluster = sorted(seen)
                break
        if cluster is None:
            raise RuntimeError('No connected cell cluster for state ' + str(state['id']))
        for cell, pid in zip(cluster, group):
            mapping[cell] = pid
        available.difference_update(cluster)
        allocations.append({'state': state['id'], 'old_cell_ids': cluster, 'province_ids': group})
    used = set(mapping.values())
    for name, group in by_moon.items():
        free_cells = sorted(group - set(mapping))
        free_ids = sorted(group - used)
        common = set(free_cells) & set(free_ids)
        for pid in common:
            mapping[pid] = pid
        for cell, pid in zip(sorted(set(free_cells) - common), sorted(set(free_ids) - common)):
            mapping[cell] = pid
    lut = np.arange(int(ids.max()) + 1, dtype=np.int32)
    for cell, pid in mapping.items():
        lut[cell] = pid
    assert len(mapping) == 419 and len(set(mapping.values())) == 419
    return lut[ids], allocations, mapping


def connected_partition(nodes, graph, region_ids):
    """Multi-source graph flood gives a connected set to each existing region ID."""
    import heapq
    nodes = set(nodes)
    seeds = [min(nodes)]
    while len(seeds) < len(region_ids):
        distances = {n: 0 for n in seeds}
        queue = deque(seeds)
        while queue:
            node = queue.popleft()
            for neighbour in sorted(graph[node] & nodes):
                if neighbour not in distances:
                    distances[neighbour] = distances[node] + 1
                    queue.append(neighbour)
        remaining = nodes - set(seeds)
        seeds.append(max(sorted(remaining, reverse=True), key=lambda n: distances.get(n, len(nodes))))
    heap = [(0, rid, seed) for rid, seed in zip(region_ids, seeds)]
    heapq.heapify(heap)
    assigned = {}
    while heap:
        distance, region, node = heapq.heappop(heap)
        if node in assigned:
            continue
        assigned[node] = region
        for neighbour in sorted(graph[node] & nodes - set(assigned)):
            heapq.heappush(heap, (distance + 1, region, neighbour))
    assert set(assigned) == nodes and set(assigned.values()) == set(region_ids)
    return assigned


def fix_crossings(ids):
    for _ in range(20):
        a, c = ids[:-1], ids[1:]
        b, d = np.roll(a, -1, axis=1), np.roll(c, -1, axis=1)
        mask = (a != b) & (a != c) & (a != d) & (b != c) & (b != d) & (c != d)
        ys, xs = np.where(mask)
        if not len(xs):
            return
        for y, x in zip(ys, xs):
            right = (x + 1) % W
            if y >= TOP:
                raise RuntimeError('Unexpected crossing outside export footprint')
            if y + 1 == TOP:
                ids[y, right] = ids[y, x]
            else:
                ids[y + 1, right] = ids[y, right]
    raise RuntimeError('Could not resolve map crossings')


def export_states(out, audit):
    paths = {}
    native_moon = set(audit['old_muno_ids'] + audit['old_xenon_ids'])
    destination = {p['province_id']: p['proposed_moon'] for p in audit['provinces']}
    retired = set()
    for state in audit['source_states']:
        relative, sid = state['path'], state['id']
        paths[sid] = relative
        source = out.source(relative)
        text = source.decode('utf-8-sig')
        if set(state['provinces']) & native_moon:
            # The two former orbit states become ordinary moon-surface provinces.
            if sid in {669, 671}:
                text = re.sub(r'(?m)^\s*impassable\s*=\s*yes[^\r\n]*(?:\r?\n)?', '', text)
                out.text(relative, text)
            continue
        name = destination[state['provinces'][0]]
        tag = MOONS[name][1]
        retired.add(state['owner'])
        # Keep the native ID and membership, and use an existing body-name key.
        # Removed-world narrative localisation is retained in its original file.
        template = ('state = {\n\tid = %d\n\tname = "%s"\n\tprovinces = { %s }\n'
                    '\thistory = {\n\t\towner = %s\n\t\tadd_core_of = %s\n'
                    '\t\t# LOK PAINTER DEMOGRAPHICS BEGIN\n\t\tclear_array = state_cultures\n'
                    '\t\tset_variable = { species = 0 }\n\t\tset_variable = { minority = 1000 }\n'
                    '\t\t# LOK PAINTER DEMOGRAPHICS END\n\t}\n\tmanpower = 1\n'
                    '\tstate_category = %s\n\tbuildings_max_level_factor = 1.000\n'
                    '\tlocal_supplies = 0.000\n}\n')
        category = 'space' if name == 'Muno' else 'wasteland'
        out.text(relative, template % (sid, tag, ' '.join(map(str, state['provinces'])), tag, tag, category))
    # No retired country has territory outside the removed-body pool.
    for path in sorted((ROOT / 'history/states').glob('*.txt')):
        text = read_text(path)
        node = child(parse(text), 'state')
        history = child(node.children, 'history')
        if scalar(text, history.children, 'owner') in retired:
            assert int(scalar(text, node.children, 'id')) in paths
    for path in sorted((ROOT / 'history/countries').glob('*.txt')):
        if path.name[:3] in retired:
            source = read_text(path)
            capital = scalar(source, parse(source), 'capital')
            assert capital.isdigit()
            out.text(path.relative_to(ROOT).as_posix(), '# Retired, landless start; retain its original nominal capital.\ncapital = ' + capital + '\nset_research_slots = 0\n')
    return paths, retired


def export_regions(out, ids, rows, audit, states, water, dividers, seams):
    graph = graph_for(ids)
    for pairs in seams.values():
        for a, b in pairs:
            graph[a].add(b)
            graph[b].add(a)
    state_for = {pid: s['id'] for s in audit['source_states'] for pid in s['provinces']}
    state_graph = defaultdict(set)
    for pid, sid in state_for.items():
        for neighbour in graph[pid]:
            other = state_for.get(neighbour)
            if other is not None and other != sid:
                state_graph[sid].add(other)
    body = {s['id']: next(p['proposed_moon'] for p in audit['provinces'] if p['province_id'] == s['provinces'][0]) for s in audit['source_states']}
    assignments = {}
    extra = [284] + list(range(392, 407))
    region_groups = {'Muno': [149] + extra[::2], 'Xenon': [148] + extra[1::2]}
    for name in MOONS:
        partition = connected_partition({sid for sid in states if body[sid] == name}, state_graph, region_groups[name])
        for pid, sid in state_for.items():
            if sid in partition:
                assignments[pid] = partition[sid]
    assignments.update(connected_partition(water, graph, [150, 151, 152] + list(range(407, 413))))
    # Preserve divider region membership and off-map state identities.
    paths, groups = {}, defaultdict(list)
    for path in sorted((ROOT / 'map/strategicregions').glob('*.txt')):
        text = read_text(path)
        node = child(parse(text), 'strategic_region')
        rid = int(scalar(text, node.children, 'id'))
        paths[rid] = path.relative_to(ROOT).as_posix()
        for p in child(node.children, 'provinces').children:
            pid = int(p.key)
            if pid in dividers:
                assignments[pid] = rid
    for pid, rid in assignments.items():
        groups[rid].append(pid)
    for name, region_ids in region_groups.items():
        template_path = paths[149 if name == 'Muno' else 148]
        template = read_text(ROOT / template_path)
        for rid in region_ids:
            node = child(parse(template), 'strategic_region')
            text = replace_fields(template, node, {'id': str(rid), 'name': '"' + MOONS[name][1] + '"', 'provinces': '{\n\t\t' + ' '.join(map(str, sorted(groups[rid]))) + '\n\t}'})
            out.text(paths[rid], text)
    water_template = read_text(ROOT / paths[152])
    for rid in [150, 151, 152] + list(range(407, 413)):
        node = child(parse(water_template), 'strategic_region')
        text = replace_fields(water_template, node, {'id': str(rid), 'name': '"STRATEGICREGION_152"', 'provinces': '{\n\t\t' + ' '.join(map(str, sorted(groups[rid]))) + '\n\t}'})
        out.text(paths[rid], text)
    # Existing divider lists and provinces are unchanged; update weather locations.
    points = interior_points(ids, set(assignments))
    old = out.source('map/weatherpositions.txt').decode('utf-8-sig')
    result = []
    for line in old.splitlines(keepends=True):
        fields = line.rstrip('\r\n').split(';')
        if fields and fields[0].isdigit() and int(fields[0]) in groups:
            rid = int(fields[0])
            pid = max(groups[rid], key=lambda p: int((ids[:TOP] == p).sum()))
            x, y = points[pid]
            fields[1:4] = [f'{x:.2f}', '10.00', f'{H - 1 - y:.2f}']
            line = ';'.join(fields) + ('\r\n' if line.endswith('\r\n') else '\n')
        result.append(line)
    out.text('map/weatherpositions.txt', ''.join(result))
    return assignments


def clear_retired_scripts(out):
    relative = 'common/scripted_triggers/lok_scripted_triggers.txt'
    text = out.source(relative).decode('utf-8-sig')
    for key, condition in [('is_space_state', 'is_on_continent'), ('is_space_nation', 'tag')]:
        node = next(n for n in parse(text) if n.key == key)
        values = ['muno', 'xenon'] if key == 'is_space_state' else ['MUN', 'XEN']
        replacement = key + ' = {\n\tOR = {\n' + ''.join('\t\t' + condition + ' = ' + v + '\n' for v in values) + '\t}\n}'
        text = text[:node.start] + replacement + text[node.end:]
    out.text(relative, text)
    relative = 'common/scripted_triggers/LOK_geography_triggers.txt'
    text = out.source(relative).decode('utf-8-sig')
    for key, predicates in [('is_space_tag', ['is_muno_tag', 'is_xenon_tag']), ('is_playable_space_tag', ['is_playable_muno_tag', 'is_playable_xenon_tag']), ('is_npc_space_tag', ['is_npc_muno_tag', 'is_npc_xenon_tag'])]:
        node = next(n for n in parse(text) if n.key == key)
        replacement = key + ' = {\n\tOR = {\n' + ''.join('\t\t' + p + ' = yes\n' for p in predicates) + '\t}\n}'
        text = text[:node.start] + replacement + text[node.end:]
    node = next(n for n in parse(text) if n.key == 'is_muno_tag')
    part = text[node.start:node.end].replace('is_npc_tag = yes', 'is_npc_muno_tag = yes')
    text = text[:node.start] + part + text[node.end:]
    out.text(relative, text)
    relative = 'common/on_actions/LOK_on_actions.txt'
    text = out.source(relative).decode('utf-8-sig')
    text = re.sub(r'(?m)^\s*# Merries\r?\n\s*MRI = \{ every_owned_state = \{ add_to_array = \{ array = global\.merries_superregion_states \} \} \}[^\r\n]*\r?\n', '\n', text)
    out.text(relative, text)


def build_textures(out, old_ids, textures):
    source = Image.open(io.BytesIO(out.source('map/terrain/colormap_water_0.dds'))).convert('RGBA')
    # Find the widest uninterrupted full-height sea strip of the old chart.
    definition = {int(f[0]): f for line in out.source('map/definition.csv').decode('utf-8-sig').splitlines() if (f := line.split(';'))[0].isdigit()}
    sea = np.array([definition.get(i, ['', '', '', '', ''])[4] == 'sea' for i in range(max(definition) + 1)])
    clean = sea[old_ids[:TOP:2, ::2]].all(axis=0)
    runs = []
    start = None
    for x, valid in enumerate(np.r_[clean, False]):
        if valid and start is None:
            start = x
        if not valid and start is not None:
            runs.append((x - start, start, x))
            start = None
    _, x0, x1 = max(runs)
    background = source.crop((x0, 0, x1, TOP // 2))
    if background.width < 2:
        raise RuntimeError('No clean native star/nebula strip found')
    # Retire dashed orbital annotations while retaining the native star/nebula RGBs.
    pixels = np.asarray(background).copy()
    rgb = pixels[:, :, :3].astype(np.int16)
    grey = (rgb.min(axis=2) > 75) & (rgb.max(axis=2) < 235) & (np.ptp(rgb, axis=2) < 45)
    components, _ = label(grey, structure=np.ones((3, 3)))
    erase = np.zeros(grey.shape, dtype=bool)
    for component, bounds in enumerate(find_objects(components), start=1):
        if bounds is None:
            continue
        height, width = bounds[0].stop - bounds[0].start, bounds[1].stop - bounds[1].start
        mask = components[bounds] == component
        if int(mask.sum()) >= 3 and max(height, width) >= 3 and max(height, width) >= 1.5 * min(height, width):
            erase[bounds] |= mask
    erase = binary_dilation(erase)
    if erase.any():
        nearest = distance_transform_edt(erase, return_distances=False, return_indices=True)
        pixels[erase] = pixels[nearest[0][erase], nearest[1][erase]]
    background = Image.fromarray(pixels)
    # Tile native pixels, reversing alternate strips to avoid a hard repeat seam.
    void = Image.new('RGBA', (384, 368))
    band = background.resize((background.width, 368), Image.Resampling.LANCZOS)
    for x in range(0, 384, band.width):
        tile = band if (x // band.width) % 2 == 0 else band.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        void.paste(tile, (x, 0))
    # Metal uses a deterministic brushed-steel panel, with edge bevels and rivets.
    yy, xx = np.indices((444, 2048))
    metal = np.zeros((444, 2048, 4), dtype=np.uint8)
    grain = ((xx * 17 + yy * 31) % 7) - 3
    metal[:, :, :3] = np.clip(43 + grain[:, :, None] + 5 * np.sin(yy[:, :, None] * .7), 0, 255)
    metal[:, :, 3] = 255
    for edge in [0, 32, 768, 832, 1216, 1280, 2016, 2048]:
        if 0 <= edge < 2048:
            metal[:368, max(0, edge):min(2048, edge + 2), :3] = 88
        if 0 <= edge - 2 < 2048:
            metal[:368, edge - 2:edge, :3] = 22
    metal[368:370, :, :3] = 90
    plate = Image.fromarray(metal)
    plate.paste(void, (832, 0))
    inputs = {}
    for name, (x, _, _) in MOONS.items():
        path = textures / (name + ' color.png')
        raw = path.read_bytes()
        inputs[path.name] = {'sha256': sha(raw), 'size': list(Image.open(io.BytesIO(raw)).size)}
        image = Image.open(io.BytesIO(raw)).convert('RGB').resize((736, 368), Image.Resampling.LANCZOS).convert('RGBA')
        plate.paste(image, (x // 2, 0))
    for relative in ['map/terrain/colormap_water_0.dds', 'map/terrain/colormap_water_1.dds', 'map/terrain/colormap_water_2.dds', 'map/terrain/colormap_rgb_cityemissivemask_a.dds']:
        original = Image.open(io.BytesIO(out.source(relative))).convert('RGBA')
        size = (original.width, round(TOP * original.height / H))
        tile = plate.resize(size, Image.Resampling.LANCZOS)
        if 'cityemissive' in relative:
            tile.putalpha(0)
        original.paste(tile, (0, 0))
        out.image(relative, original)
    plate.resize((2048, 444)).convert('RGB').save(PROPOSAL / 'applied_texture_preview.png')
    return {'moon_textures': inputs, 'native_star_strip_xyxy': [x0, 0, x1, TOP // 2], 'metal': 'Brushed-steel panel with bevel edges; existing lower frame retained.'}


def build(args):
    audit = json.loads((PROPOSAL / 'audit.json').read_text(encoding='utf-8'))
    assert audit['revision'] == 3
    for relative, expected in audit['source_sha256'].items():
        if sha((ROOT / relative).read_bytes()) != expected:
            raise RuntimeError('Approved proposal input changed: ' + relative)
    out = Export()
    definition = out.source('map/definition.csv').decode('utf-8-sig')
    rows = {int(f[0]): f for line in definition.splitlines() if (f := line.split(';'))[0].isdigit()}
    old_ids = pack_ids(Image.open(io.BytesIO(out.source('map/provinces.bmp'))), rows)
    approved = pack_ids(Image.open(PROPOSAL / 'provinces.png'), rows)
    pool = {p['province_id'] for p in audit['provinces']}
    ids = old_ids.copy()
    ids[:TOP] = 0
    for x, _, _ in MOONS.values():
        ids[:MOON_H, x:x + MOON_W] = approved[:MOON_H, x:x + MOON_W]
    ids, state_clusters, permutation = relabel_connected_states(ids, audit)
    top = set(map(int, np.unique(old_ids[:TOP])))
    water = {i for i in top if rows[i][4] == 'sea'}
    dividers = set(audit['excluded_top_band_divider_ids'])
    # Reuse all 93 water IDs in a bounded void-ocean tessellation.
    rng = np.random.default_rng(20261128)
    k = np.arange(len(water))
    seeds = np.column_stack(((k % 11 + .5) * 768 / 11, (k // 11 + .5) * MOON_H / 9))
    seeds += rng.uniform(-12, 12, seeds.shape)
    yy, xx = np.indices((MOON_H, 768))
    void_ids = np.asarray(sorted(water))[cKDTree(seeds).query(np.column_stack((xx.ravel(), yy.ravel())))[1]].reshape(MOON_H, 768)
    ids[:MOON_H, 1664:2432] = void_ids
    metal = np.ones((TOP, W), dtype=bool)
    metal[:MOON_H, 64:1536] = False
    metal[:MOON_H, 1664:2432] = False
    metal[:MOON_H, 2560:4032] = False
    wall_ids = np.asarray(sorted(dividers))[np.minimum(np.arange(W) * len(dividers) // W, len(dividers) - 1)]
    new_walls = np.broadcast_to(wall_ids, (TOP, W))
    ids[:TOP][metal] = new_walls[metal]
    fix_crossings(ids)
    assert np.array_equal(ids[TOP:], old_ids[TOP:])
    assert set(map(int, np.unique(ids))) == set(map(int, np.unique(old_ids)))
    for name, (x, _, _) in MOONS.items():
        assert set(map(int, np.unique(ids[:MOON_H, x:x + MOON_W]))) == {p['province_id'] for p in audit['provinces'] if p['proposed_moon'] == name}
    colours = np.zeros((max(rows) + 1, 3), dtype=np.uint8)
    for pid, row in rows.items():
        colours[pid] = list(map(int, row[1:4]))
    out.image('map/provinces.bmp', Image.fromarray(colours[ids]))
    # Recompute the exact coastal flags, including the global map seam.
    graph = graph_for(ids)
    for a, b in zip(ids[:, 0], ids[:, -1]):
        if a != b:
            graph[int(a)].add(int(b))
            graph[int(b)].add(int(a))
    coastal = {pid for pid, neighbours in graph.items() if any({rows[pid][4], rows[n][4]} == {'land', 'sea'} for n in neighbours)}
    target = {p['province_id']: p['proposed_moon'] for p in audit['provinces']}
    lines = []
    for line in definition.splitlines(keepends=True):
        fields = line.rstrip('\r\n').split(';')
        if fields[0].isdigit():
            pid = int(fields[0])
            fields[5] = 'true' if pid in coastal else 'false'
            if pid in pool:
                fields[6], fields[7] = target[pid].lower(), str(MOONS[target[pid]][2])
            line = ';'.join(fields) + ('\r\n' if line.endswith('\r\n') else '\n')
        lines.append(line)
    out.text('map/definition.csv', ''.join(lines))
    # Space is already flat and uses palette 31 / river exclusion 254.
    for relative, pixel in [('map/heightmap.bmp', 97), ('map/terrain.bmp', 31), ('map/rivers.bmp', 254), ('map/cities.bmp', 2)]:
        image = Image.open(io.BytesIO(out.source(relative)))
        array = np.array(image)
        array[:TOP] = pixel
        result = Image.fromarray(array)
        if image.mode == 'P':
            result = Image.fromarray(array, mode='P')
            result.putpalette(image.getpalette())
        out.image(relative, result)
    tree = Image.open(io.BytesIO(out.source('map/trees.bmp')))
    array = np.array(tree)
    array[:round(TOP * tree.height / H)] = 0
    result = Image.fromarray(array, mode='P')
    result.putpalette(tree.getpalette())
    out.image('map/trees.bmp', result)
    states, retired = export_states(out, audit)
    seams = {}
    for name, (x, _, _) in MOONS.items():
        seam = sorted({tuple(sorted((int(a), int(b)))) for a, b in zip(ids[:MOON_H, x], ids[:MOON_H, x + MOON_W - 1]) if a != b})
        seams[name] = seam
    region_assignments = export_regions(out, ids, rows, audit, states, water, dividers, seams)
    original_adj = out.source('map/adjacencies.csv').decode('utf-8-sig')
    lines = []
    for line in original_adj.splitlines(keepends=True):
        fields = line.strip().split(';')
        if fields[0] == '-1':
            continue
        if fields[0].isdigit() and (int(fields[0]) in top or int(fields[1]) in top):
            continue
        lines.append(line)
    for name in MOONS:
        for a, b in seams[name]:
            lines.append(f'{a};{b};;-1;2000;2250;2004;2250;;LOK MOON WRAP {name}\n')
    lines.append('-1;-1;;-1;-1;-1;-1;-1;-1\n')
    out.text('map/adjacencies.csv', ''.join(lines))
    shader = (args.game / 'gfx/FX/strait.shader').read_bytes().decode('utf-8-sig')
    needle = 'float4 vColor = tex2D( DiffuseTexture, v.vUV );'
    assert shader.count(needle) == 1
    shader = shader.replace(needle, needle + '\n\t\t\t// Moon wrap graphics are parked inside the metal divider.\n'
                            '\t\t\tif (v.vPos.x > 1996.0f && v.vPos.x < 2008.0f && v.vPos.z > 2246.0f && v.vPos.z < 2254.0f)\n'
                            '\t\t\t{\n\t\t\t\tvColor.a = 0.0f;\n\t\t\t}')
    out.text('gfx/FX/strait.shader', shader)
    # Retired starts must not leave their supply networks on the new moons.
    for relative in ['map/railways.txt', 'map/supply_nodes.txt']:
        text = out.source(relative).decode('utf-8-sig')
        kept = []
        for line in text.splitlines(keepends=True):
            fields = line.split()
            numbers = list(map(int, fields)) if fields else []
            provinces = numbers[2:] if 'railways' in relative else numbers[1:2]
            if set(provinces) & pool:
                continue
            kept.append(line)
        out.text(relative, ''.join(kept))
    # Move all native stack/spawn rows to actual interior pixels of their IDs.
    points = interior_points(ids, pool | water | dividers)
    text = out.source('map/unitstacks.txt').decode('utf-8-sig')
    lines = []
    for line in text.splitlines(keepends=True):
        fields = line.rstrip('\r\n').split(';')
        if fields and fields[0].isdigit() and int(fields[0]) in points:
            x, y = points[int(fields[0])]
            fields[2:5] = [f'{x:.2f}', '9.70', f'{H - 1 - y:.2f}']
            line = ';'.join(fields) + ('\r\n' if line.endswith('\r\n') else '\n')
        lines.append(line)
    out.text('map/unitstacks.txt', ''.join(lines))
    clear_retired_scripts(out)
    texture_report = build_textures(out, old_ids, args.textures)
    # Generate native building/spawn coverage using the existing painter writer.
    for folder in ['history/states', 'map/strategicregions', 'common/buildings']:
        out.clone(folder)
    for relative in ['map/buildings.txt', 'map/railways.txt', 'map/supply_nodes.txt']:
        if not (out.stage / relative).exists():
            path = out.stage / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(out.source(relative))
    world = World(out.stage)
    world.map_ids = ids

    class Geography:
        def definitions(self, folder, container):
            definitions = {}
            for path in sorted((out.stage / folder).glob('*.txt')):
                text = read_text(path)
                block = child(parse(text), container)
                if block:
                    for node in block.children:
                        definitions[node.key] = (text, node)
            return definitions

        def province_points(self):
            return points

        def victory_points(self):
            return {}

    positions = StatePositions(world, Geography())
    affected_states = set(states) | {967, 1902}
    positions.regenerate(affected_states)
    out.put('map/buildings.txt', world.docs.binary('map/buildings.txt').rstrip(b'\r\n'))
    # Keep reference adjacency data synchronized with bitmap and explicit wraps.
    for pairs in seams.values():
        for a, b in pairs:
            graph[a].add(b)
            graph[b].add(a)
    adjacency = '\n'.join(';'.join(map(str, [pid] + sorted(graph[pid]))) for pid in sorted(rows)) + '\n'
    out.text('modding_documentation/province_adjacencies.csv', adjacency)
    # Run the production validator against the complete staged history/map view.
    spec = importlib.util.spec_from_file_location('moon_map_validation', ROOT / 'tools/validate_map.py')
    validator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(validator)
    validator.ROOT = out.stage
    assert validator.main() == 0
    # Additional province/state topology and MON checks beyond the generic validator.
    boxes = find_objects(ids)
    for pid in pool:
        bounds = boxes[pid - 1]
        assert label(ids[bounds] == pid)[1] == 1
    for state in audit['source_states']:
        group = set(state['provinces'])
        if len(group) > 1:
            queue, visited = deque([min(group)]), {min(group)}
            while queue:
                for n in graph[queue.popleft()] & group - visited:
                    visited.add(n)
                    queue.append(n)
            assert visited == group
    mon = {p['province_id'] for p in audit['provinces'] if p['source_owner'] == 'MON'}
    assert np.array_equal(np.isin(ids, list(mon)), np.isin(approved, list(mon)))
    report = {'status': 'staged', 'branch': audit['branch'], 'backup': str(out.folder), 'textures': texture_report,
              'moon_provinces': {'Muno': 210, 'Xenon': 209}, 'water_provinces': len(water), 'divider_provinces': len(dividers),
              'connected_state_clusters': state_clusters, 'province_id_permutation': {str(a): b for a, b in permutation.items() if a != b},
              'retired_country_starts': sorted(retired), 'wrap_pairs': seams, 'regions': dict(Counter(region_assignments.values())),
              'changed_files': out.changes, 'input_hashes': out.inputs, 'validation': 'Staged production map validator and additional topology checks pass; engine not yet exercised.'}
    manifest = out.folder / 'manifest.json'
    manifest.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    if args.apply:
        out.commit()
        report['status'] = 'applied'
        manifest.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    (PROPOSAL / 'implementation.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': report['status'], 'changed_files': len(out.changes), 'backup': str(out.folder), 'wraps': {name: len(pairs) for name, pairs in seams.items()}}, indent=2))
    if args.apply:
        # The approved visual tessellation also needs the engine-size repair.
        from repair_moon_engine import repair
        repair(True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--textures', type=Path, required=True)
    parser.add_argument('--game', type=Path, required=True)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    for name in MOONS:
        path = args.textures / (name + ' color.png')
        with Image.open(path) as image:
            if image.width != 2 * image.height:
                raise ValueError('Moon texture must be 2:1: ' + str(path))
    build(args)


if __name__ == '__main__':
    main()
