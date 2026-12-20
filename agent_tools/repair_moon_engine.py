"""Repair engine-discovered bounds/record constraints after the moon export.

Dry-run by default; --apply commits a hash-guarded repair and updates the
original migration manifest. Only the exported space area and metal divider
are editable; no Flusion province pixels or supplied texture pixels change.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import importlib.util
import io
import json
from pathlib import Path
import shutil

import numpy as np
from PIL import Image
from scipy.ndimage import find_objects, label

from apply_moon_map import (ROOT, PROPOSAL, H, W, MOON_H, MOON_W, MOONS,
                            Export, graph_for, interior_points, pack_ids,
                            export_regions, sha)
from model import World, child, parse, read_text, scalar
from state_positions import StatePositions

# The engine reports a box equal to map-width/8 as too large, too.
BOX_W, BOX_H = W // 8 - 1, H // 8 - 1


def read_ids(out):
    rows = {int(f[0]): f for line in out.source('map/definition.csv').decode('utf-8-sig').splitlines() if (f := line.split(';'))[0].isdigit()}
    image = Image.open(io.BytesIO(out.source('map/provinces.bmp')))
    return pack_ids(image, rows), rows


def bound_moon_provinces(ids, rows, audit):
    """Reuse IDs from tiny NPC cells to split oversized polar projection cells."""
    pool = {p['province_id'] for p in audit['provinces']}
    fixed = set(audit['old_muno_ids'] + audit['old_xenon_ids'])
    grouped = {pid for state in audit['source_states'] if len(state['provinces']) > 1 for pid in state['provinces']}
    boxes = find_objects(ids)
    oversized = [pid for pid in sorted(pool) if boxes[pid - 1][1].stop - boxes[pid - 1][1].start > BOX_W or boxes[pid - 1][0].stop - boxes[pid - 1][0].start > BOX_H]
    graph = graph_for(ids)
    touched, operations = set(), []
    for pid in oversized:
        bounds = boxes[pid - 1]
        assert bounds[0].stop - bounds[0].start <= BOX_H
        pieces = int(np.ceil((bounds[1].stop - bounds[1].start) / 400))
        reused = []
        for _ in range(pieces - 1):
            sizes = np.bincount(ids.ravel(), minlength=max(rows) + 1)
            candidates = sorted(pool - fixed - grouped - set(oversized) - touched, key=lambda p: (sizes[p], p))
            found = None
            for donor in candidates:
                if rows[donor][7] != rows[pid][7]:
                    continue
                for recipient in sorted(graph[donor] & pool - fixed - grouped - set(oversized) - touched):
                    if rows[recipient][7] != rows[pid][7]:
                        continue
                    yy, xx = np.where((ids == donor) | (ids == recipient))
                    if xx.max() - xx.min() + 1 <= BOX_W and yy.max() - yy.min() + 1 <= BOX_H:
                        found = donor, recipient
                        break
                if found:
                    break
            if found is None:
                raise RuntimeError('No small NPC province can release an ID for polar splitting')
            donor, recipient = found
            ids[ids == donor] = recipient
            for neighbour in list(graph[donor]):
                graph[neighbour].discard(donor)
                if neighbour != recipient:
                    graph[neighbour].add(recipient)
                    graph[recipient].add(neighbour)
            graph[recipient].discard(donor)
            graph.pop(donor)
            touched.update((donor, recipient))
            reused.append(donor)
            operations.append({'operation': 'merge_small_npc_cell', 'donor_id': donor, 'recipient_id': recipient})
        target = [pid] + reused
        local = ids[bounds]
        mask = local == pid
        yy, xx = np.indices(local.shape)
        divisions = np.zeros(mask.shape, dtype=int)
        for k in range(1, pieces):
            cut = local.shape[1] * k / pieces + 3 * np.sin(yy * .17 + k)
            divisions += xx >= cut
        for k, new_pid in enumerate(target):
            piece = mask & (divisions == k)
            assert piece.sum() > 64 and label(piece)[1] == 1
            local[piece] = new_pid
        touched.add(pid)
        operations.append({'operation': 'split_polar_cell', 'original_id': pid, 'result_ids': target, 'bbox_yx': [[s.start, s.stop] for s in bounds]})
    return touched, operations


def retile_metal(ids, rows, original_wall_ids):
    """Keep each metal cell strictly below the engine's one-eighth bounds."""
    # Eight short vertical segments plus nine horizontal segments. Three existing
    # lower-divider IDs extend upward; no land ID is added or removed.
    wall_ids = sorted(original_wall_ids)
    top = [(0, 64), (1536, 1664), (2432, 2560), (4032, 4096)]
    for band, (y0, y1) in enumerate([(0, 368), (368, 736)]):
        for index, (x0, x1) in enumerate(top):
            ids[y0:y1, x0:x1] = wall_ids[band * 4 + index]
    extra = [20852, 20865, 20971]
    cuts = [0, 511, 1022, 1533, 2044, 2555, 3066, 3430, 3750, W]
    for k, pid in enumerate(wall_ids[8:] + extra):
        x0, x1 = cuts[k:k + 2]
        assert all(rows[int(v)][7] == '15' for v in np.unique(ids[888:896, x0:x1]))
        ids[736:896, x0:x1] = pid
    # Stagger the global-seam junction vertically. Never copy a label from the
    # opposite edge, which would give it a world-wide bounding box.
    for _ in range(20):
        a, c = ids[:-1], ids[1:]
        b, d = np.roll(a, -1, axis=1), np.roll(c, -1, axis=1)
        cross = (a != b) & (a != c) & (a != d) & (b != c) & (b != d) & (c != d)
        ys, xs = np.where(cross)
        if not len(xs):
            return set(wall_ids + extra)
        for y, x in zip(ys, xs):
            right = (x + 1) % W
            if y >= 896:
                raise RuntimeError('Crossing outside editable space/divider geometry')
            if y + 1 < 897 and rows[int(ids[y, right])][7] == '15' and rows[int(ids[y + 1, right])][7] == '15':
                width = 4 if x == W - 1 else 1
                ids[y + 1, right:right + width] = ids[y, right]
            else:
                ids[y + 1, right] = ids[y, right]
    raise RuntimeError('Crossing repair did not converge')


def regenerate_positions(out, ids, rows, affected):
    points = interior_points(ids, affected)
    # Engine-generated missing stack types use the pixel centroid. Keep supplied
    # stacks near that same point rather than at an arbitrary end of a long cell.
    boxes = find_objects(ids)
    stack_points = {}
    for pid in sorted(affected):
        bounds = boxes[pid - 1]
        yy, xx = np.where(ids[bounds] == pid)
        nearest = np.argmin((xx - xx.mean()) ** 2 + (yy - yy.mean()) ** 2)
        assert np.hypot(xx[nearest] - xx.mean(), yy[nearest] - yy.mean()) < 100
        stack_points[pid] = (int(xx[nearest] + bounds[1].start), int(yy[nearest] + bounds[0].start))
    text = out.source('map/unitstacks.txt').decode('utf-8-sig')
    lines = []
    for line in text.splitlines(keepends=True):
        fields = line.rstrip('\r\n').split(';')
        if fields[0].isdigit() and int(fields[0]) in stack_points:
            x, y = stack_points[int(fields[0])]
            fields[2:5] = [f'{x:.2f}', '9.70', f'{H - 1 - y:.2f}']
            line = ';'.join(fields) + ('\r\n' if line.endswith('\r\n') else '')
        lines.append(line)
    out.text('map/unitstacks.txt', ''.join(lines))
    for folder in ['history/states', 'map/strategicregions', 'common/buildings']:
        out.clone(folder)
    for relative in ['map/definition.csv', 'map/provinces.bmp', 'map/buildings.txt', 'map/railways.txt', 'map/supply_nodes.txt']:
        path = out.stage / relative
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(out.source(relative))
    world = World(out.stage)
    world.map_ids = ids

    class Geography:
        def definitions(self, folder, container):
            result = {}
            for path in sorted((out.stage / folder).glob('*.txt')):
                text = read_text(path)
                node = child(parse(text), container)
                if node:
                    for n in node.children:
                        result[n.key] = (text, n)
            return result

        def province_points(self):
            return points

        def victory_points(self):
            return {}

    positions = StatePositions(world, Geography())
    sids = {world.province_states[pid] for pid in affected if pid in world.province_states}
    positions.regenerate(sids)
    # The engine record reader treats an EOF empty record as malformed.
    out.put('map/buildings.txt', world.docs.binary('map/buildings.txt').rstrip(b'\r\n'))


def repair(apply):
    report_path = PROPOSAL / 'implementation.json'
    report = json.loads(report_path.read_text(encoding='utf-8'))
    audit = json.loads((PROPOSAL / 'audit.json').read_text(encoding='utf-8'))
    assert report['status'] == 'applied'
    out = Export()
    ids, rows = read_ids(out)
    before = ids.copy()
    # Remove only the prior repair's extensions into the original lower metal
    # strip before retessellating it; preserve all land and all lower pixels.
    original = Path(report['backup']) / 'original'
    native = pack_ids(Image.open(original / 'map/provinces.bmp'), rows)
    reset = (ids[888:897] != native[888:897])
    assert all(rows[int(pid)][7] == '15' for pid in np.unique(native[888:897][reset]))
    ids[888:897][reset] = native[888:897][reset]
    pool = {p['province_id'] for p in audit['provinces']}
    touched, operations = bound_moon_provinces(ids, rows, audit)
    metals = {pid for pid, row in rows.items() if row[7] == '15'}
    changed_walls = retile_metal(ids, rows, audit['excluded_top_band_divider_ids'])
    assert np.array_equal(ids[1025:], before[1025:])
    changed = ids != before
    assert all(rows[int(pid)][7] == '15' for pid in np.unique(before[888:][changed[888:]]))
    assert set(map(int, np.unique(ids))) == set(map(int, np.unique(before)))
    boxes = find_objects(ids)
    for pid in pool | metals:
        bounds = boxes[pid - 1]
        assert bounds[1].stop - bounds[1].start <= BOX_W, (pid, bounds)
        assert bounds[0].stop - bounds[0].start <= BOX_H, (pid, bounds)
        assert label(ids[bounds] == pid)[1] == 1, pid
    colours = np.zeros((max(rows) + 1, 3), dtype=np.uint8)
    for pid, row in rows.items():
        colours[pid] = list(map(int, row[1:4]))
    out.image('map/provinces.bmp', Image.fromarray(colours[ids]))
    graph = graph_for(ids)
    for a, b in zip(ids[:, 0], ids[:, -1]):
        if a != b:
            graph[int(a)].add(int(b))
            graph[int(b)].add(int(a))
    coastal = {pid for pid, neighbours in graph.items() if any({rows[pid][4], rows[n][4]} == {'land', 'sea'} for n in neighbours)}
    definition = out.source('map/definition.csv').decode('utf-8-sig')
    lines = []
    for line in definition.splitlines(keepends=True):
        fields = line.rstrip('\r\n').split(';')
        if fields[0].isdigit():
            fields[5] = 'true' if int(fields[0]) in coastal else 'false'
            line = ';'.join(fields) + ('\r\n' if line.endswith('\r\n') else '\n')
        lines.append(line)
    out.text('map/definition.csv', ''.join(lines))
    seams = {}
    for name, (x, _, _) in MOONS.items():
        seams[name] = sorted({tuple(sorted((int(a), int(b)))) for a, b in zip(ids[:736, x], ids[:736, x + 1471]) if a != b})
    water = {pid for pid in np.unique(ids[:888]) if rows[int(pid)][4] == 'sea'}
    export_regions(out, ids, rows, audit, {s['id']: s['path'] for s in audit['source_states']}, water, metals, seams)
    adjacency = out.source('map/adjacencies.csv').decode('utf-8-sig')
    kept = [line for line in adjacency.splitlines() if 'LOK MOON WRAP' not in line and not line.startswith('-1;')]
    for name, pairs in seams.items():
        kept.extend(f'{a};{b};;-1;2000;2250;2004;2250;;LOK MOON WRAP {name}' for a, b in pairs)
    kept.append('-1;-1;;-1;-1;-1;-1;-1;-1')
    out.text('map/adjacencies.csv', '\n'.join(kept) + '\n')
    for path in sorted((ROOT / 'history/countries').glob('*.txt')):
        if path.name[:3] in report['retired_country_starts']:
            relative = path.relative_to(ROOT).as_posix()
            text = read_text(original / relative)
            capital = scalar(text, parse(text), 'capital')
            assert capital.isdigit()
            out.text(relative, '# Retired, landless start; retain its original nominal capital.\ncapital = ' + capital + '\nset_research_slots = 0\n')
    affected = pool | water | metals
    regenerate_positions(out, ids, rows, affected)
    for pairs in seams.values():
        for a, b in pairs:
            graph[a].add(b)
            graph[b].add(a)
    out.text('agent_configuration/province_adjacencies.csv', '\n'.join(';'.join(map(str, [pid] + sorted(graph[pid]))) for pid in sorted(rows)) + '\n')
    spec = importlib.util.spec_from_file_location('moon_repair_validation', ROOT / 'agent_tools/validate_map.py')
    validator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(validator)
    validator.ROOT = out.stage
    assert validator.main() == 0
    previous_fixes = report.get('engine_geometry_repairs', {})
    touched.update(previous_fixes.get('touched_moon_ids', []))
    operations = previous_fixes.get('operations', []) + operations
    fix_report = {'status': 'staged', 'backup': str(out.folder), 'touched_moon_ids': sorted(touched), 'operations': operations,
                  'bounds': {'width': BOX_W, 'height': BOX_H}, 'editable_old_divider_rows': [888, 897],
                  'extra_divider_ids_reused': [20852, 20865, 20971], 'wrap_syntax': 'existing blank Type / Through=-1',
                  'unitstacks': 'nearest interior pixel to province centroid',
                  'changed_files': out.changes, 'input_hashes': out.inputs}
    if apply:
        out.commit()
        fix_report['status'] = 'applied'
        for relative, expected in out.changes.items():
            initial_original = original / relative
            repair_original = out.original / relative
            if not initial_original.exists() and repair_original.exists():
                initial_original.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(repair_original, initial_original)
            report['changed_files'][relative] = expected
        report['wrap_pairs'] = seams
        report['engine_geometry_repairs'] = fix_report
        report.setdefault('repair_backups', []).append(str(out.folder))
        report_path.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        (Path(report['backup']) / 'manifest.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    (out.folder / 'manifest.json').write_text(json.dumps(fix_report, indent=2) + '\n', encoding='utf-8')
    (PROPOSAL / 'engine_repair.json').write_text(json.dumps(fix_report, indent=2) + '\n', encoding='utf-8')
    Image.fromarray(colours[ids]).resize((2048, 1536), Image.Resampling.NEAREST).save(PROPOSAL / 'applied_provinces.png')
    print(json.dumps({'status': fix_report['status'], 'splits': sum(o['operation'] == 'split_polar_cell' for o in operations),
                      'changed_files': len(out.changes), 'wraps': {n: len(p) for n, p in seams.items()}, 'backup': str(out.folder)}, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true')
    repair(parser.parse_args().apply)
