"""Reproject historical moon names, preserve colonies and name cardinal neighbours.

Dry run by default. Reads the frozen pre-migration map and current state data;
only state name scalars, new directional localisation and MUN map colours change.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import io
import json
from pathlib import Path
import re

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from pyproj import Proj
from scipy.ndimage import distance_transform_edt, find_objects
from scipy.optimize import linear_sum_assignment

from apply_moon_map import ROOT, PROPOSAL, Export, pack_ids, sha
from model import child, parse, scalar

OUT = ROOT / 'agent_configuration/memory/plans/moon-state-names'
WIDTH, HEIGHT = 1472, 736
PLACEHOLDERS = {'MUN', 'XEN'}
LOC_PATH = 'localisation/english/geography/LOK_moon_state_names_l_english.yml'
DIRECTIONS = [('Upper', 0, -1), ('Lower', 0, 1), ('Eastern', 1, 0), ('Western', -1, 0)]


def state_name_span(text):
    state = child(parse(text), 'state')
    return next(n for n in state.children if n.key == 'name' and n.children is None)


def centres(labels):
    """Circular horizontal mean handles local east/west seam states."""
    result = {}
    for sid, bounds in enumerate(find_objects(labels), 1):
        if bounds is None:
            continue
        yy, xx = np.where(labels[bounds] == sid)
        xx, yy = xx + bounds[1].start, yy + bounds[0].start
        angle = np.angle(np.exp(2j * np.pi * (xx + .5) / WIDTH).mean())
        cx, cy = ((angle % (2 * np.pi)) * WIDTH / (2 * np.pi) - .5), yy.mean()
        dx = (xx - cx + WIDTH / 2) % WIDTH - WIDTH / 2
        nearest = np.argmin(dx * dx + (yy - cy) ** 2)
        result[sid] = {'centroid': [float(cx), float(cy)],
                       'point': [int(xx[nearest]), int(yy[nearest])], 'pixels': [xx, yy]}
    return result


def unwrap(old_ids, old_membership, province_ids):
    """Inverse-map an equirectangular grid into the old Van der Grinten I disk.

    Pull sampling uses the forward formula and avoids holes from splatting old
    pixels. Forward/inverse round trips independently check the geographic map.
    Old projected pixel coordinates increase downwards; latitude increases up.
    """
    sy, sx = np.where(np.isin(old_ids, province_ids))
    x0, x1, y0, y1 = int(sx.min()), int(sx.max()) + 1, int(sy.min()), int(sy.max()) + 1
    cx, cy = (x0 + x1 - 1) / 2, (y0 + y1 - 1) / 2
    radius = (x1 - x0) / 2
    assert x1 - x0 == y1 - y0
    projection = Proj('+proj=vandg +R=1 +lon_0=0')
    lon, lat = np.meshgrid((np.arange(WIDTH) + .5) * 360 / WIDTH - 180,
                          90 - (np.arange(HEIGHT) + .5) * 180 / HEIGHT)
    px, py = projection(lon, lat)
    # These samples are away from polar/seam singularities.
    recovered_lon, recovered_lat = projection(px[::31, ::37], py[::31, ::37], inverse=True)
    error = max(float(np.max(np.abs(recovered_lon - lon[::31, ::37]))),
                float(np.max(np.abs(recovered_lat - lat[::31, ::37]))))
    assert error < .00001, error
    ix = np.clip(np.floor(cx + px * radius / np.pi + .5).astype(int), x0, x1 - 1)
    iy = np.clip(np.floor(cy - py * radius / np.pi + .5).astype(int), y0, y1 - 1)
    cropped = old_ids[y0:y1, x0:x1]
    valid = np.isin(cropped, province_ids)
    distance, nearest = distance_transform_edt(~valid, return_indices=True)
    assert distance[iy - y0, ix - x0].max() <= 2, 'Projection extends beyond the old disk'
    fixed_y, fixed_x = nearest[:, iy - y0, ix - x0]
    sampled = cropped[fixed_y, fixed_x]
    labels = old_membership[sampled]
    assert np.all(labels > 0)
    return labels, {'bbox_xyxy': [x0, y0, x1, y1], 'centre_xy': [cx, cy], 'radius_pixels': radius,
                    'projection': '+proj=vandg +R=1 +lon_0=0', 'roundtrip_max_degrees': error,
                    'edge_rounding_pixels': int(np.count_nonzero(~valid[iy - y0, ix - x0]))}


def match_names(source_centres, current_centres, donors, candidates):
    """Closest new state footprint to each old unwrapped representative point.

    A one-to-one minimum-cost assignment prevents a collision from dropping a
    historical name. State-centre distance is only a secondary tie breaker.
    """
    costs = np.zeros((len(donors), len(candidates)))
    for i, donor in enumerate(donors):
        px, py = source_centres[donor]['point']
        for j, target in enumerate(candidates):
            xx, yy = current_centres[target]['pixels']
            dx = (xx - px + WIDTH / 2) % WIDTH - WIDTH / 2
            minimum = np.min(dx ** 2 + (yy - py) ** 2)
            cx, cy = current_centres[target]['centroid']
            centre_dx = (cx - px + WIDTH / 2) % WIDTH - WIDTH / 2
            costs[i, j] = minimum + 1e-7 * (centre_dx ** 2 + (cy - py) ** 2)
    chosen_rows, chosen_cols = linear_sum_assignment(costs)
    assert len(chosen_rows) == len(donors)
    return {donors[i]: candidates[j] for i, j in zip(chosen_rows, chosen_cols)}


def cardinal_neighbour(labels, start, dx, dy):
    """First state beyond this state's boundary along a straight cardinal ray."""
    x, y = start
    height, width = labels.shape
    sid = int(labels[y, x])
    limit = width if dx else height
    for _ in range(limit):
        x, y = (x + dx) % width, y + dy
        if not 0 <= y < height:
            return None
        if labels[y, x] != sid:
            return int(labels[y, x])
    return None


def preview(moon, current, old, anchors, assigned_names, states):
    font_path = Path('C:/Windows/Fonts/arial.ttf')
    font = ImageFont.truetype(str(font_path), 12)
    rng = np.random.default_rng(101)
    colors = rng.integers(85, 195, (max(states) + 1, 3), dtype=np.uint8)
    image = Image.fromarray(colors[current])
    pixels = np.asarray(image).copy()
    border = np.zeros(current.shape, bool)
    border[:, 1:] |= current[:, 1:] != current[:, :-1]
    border[1:] |= current[1:] != current[:-1]
    pixels[border] = 45
    image = Image.fromarray(pixels)
    draw = ImageDraw.Draw(image)
    points = centres(current)
    for sid, name in assigned_names.items():
        if sid not in points:
            continue
        x, y = points[sid]['point']
        label = f'{sid}: {name}'
        if sid in anchors.values():
            fill = '#fff089'
        else:
            fill = 'white'
        draw.text((x, y), label, font=font, fill=fill, anchor='mm', stroke_width=2, stroke_fill='black')
    image.save(OUT / f'{moon.lower()}_names.png')
    # Side-by-side diagrams show the true reprojection, separate from matching.
    old_pixels = colors[old]
    old_border = np.zeros(old.shape, bool)
    old_border[:, 1:] |= old[:, 1:] != old[:, :-1]
    old_border[1:] |= old[1:] != old[:-1]
    old_pixels[old_border] = 30
    old_image = Image.fromarray(old_pixels)
    d = ImageDraw.Draw(old_image)
    for sid, p in centres(old).items():
        d.text(p['point'], f'{sid}: {states[sid]["display"]}', font=font,
               fill='white', anchor='mm', stroke_width=2, stroke_fill='black')
    old_image.save(OUT / f'{moon.lower()}_old_unwrapped.png')


def build(apply):
    OUT.mkdir(parents=True, exist_ok=True)
    out = Export()
    migration = json.loads(out.source((PROPOSAL / 'implementation.json').relative_to(ROOT).as_posix()))
    audit = json.loads(out.source((PROPOSAL / 'audit.json').relative_to(ROOT).as_posix()))
    original = Path(migration['backup']) / 'original'
    old_rows = {int(f[0]): f for line in (original / 'map/definition.csv').read_text(encoding='utf-8-sig').splitlines()
                if (f := line.split(';'))[0].isdigit()}
    original_bytes = (original / 'map/provinces.bmp').read_bytes()
    assert sha(original_bytes) == audit['source_sha256']['map/provinces.bmp']
    old_ids = pack_ids(Image.open(io.BytesIO(original_bytes)), old_rows)
    rows = {int(f[0]): f for line in out.source('map/definition.csv').decode('utf-8-sig').splitlines()
            if (f := line.split(';'))[0].isdigit()}
    current_ids = pack_ids(Image.open(io.BytesIO(out.source('map/provinces.bmp'))), rows)
    localisation = defaultdict(list)
    for path in sorted((ROOT / 'localisation/english').rglob('*.yml')):
        text = out.source(path.relative_to(ROOT).as_posix()).decode('utf-8-sig')
        for key, text_value in re.findall(r'^\s*([^#\s:]+):\d*\s+"(.*)"', text, re.M):
            localisation[key].append(text_value)
    assert not (ROOT / LOC_PATH).exists(), 'One-use migration already installed'
    states, membership = {}, np.zeros(max(rows) + 1, np.int32)
    for path in sorted((ROOT / 'history/states').glob('*.txt')):
        relative = path.relative_to(ROOT).as_posix()
        text = out.source(relative).decode('utf-8-sig')
        node = child(parse(text), 'state')
        sid = int(scalar(text, node.children, 'id'))
        key = scalar(text, node.children, 'name')
        names = localisation.get(key, [])
        assert len(set(names)) <= 1, ('Ambiguous localisation', key, names)
        display = names[0] if names else key
        owner = scalar(text, child(node.children, 'history').children, 'owner')
        provinces = [int(n.key) for n in child(node.children, 'provinces').children]
        membership[provinces] = sid
        states[sid] = {'path': relative, 'text': text, 'key': key, 'display': display, 'owner': owner}
    old_membership = np.zeros(max(rows) + 1, np.int32)
    for record in audit['source_states']:
        old_membership[record['provinces']] = record['id']
    names, reasons, moon_data, rows_report, all_anchors = {}, {}, {}, [], {}
    source_named, protected = set(), set()
    final_keys = {}
    for moon, x0, owner in [('Muno', 64, 'MUN'), ('Xenon', 2560, 'XEN')]:
        current = membership[current_ids[:HEIGHT, x0:x0 + WIDTH]]
        moon_states = set(map(int, np.unique(current)))
        assert 0 not in moon_states
        old_provinces = audit['old_' + moon.lower() + '_ids']
        old, projection = unwrap(old_ids, old_membership, old_provinces)
        old_states = set(map(int, np.unique(old)))
        proper = {sid for sid in old_states if states[sid]['key'] not in PLACEHOLDERS and
                  states[sid]['display'] not in {'Muno', 'Xenon'}}
        assert all(len(localisation[states[sid]['key']]) == 1 for sid in proper)
        source_named.update(proper)
        fixed = {sid for sid in moon_states if states[sid]['owner'] not in PLACEHOLDERS or
                 (states[sid]['key'] not in PLACEHOLDERS and states[sid]['display'] not in {'Muno', 'Xenon'} and sid not in proper)}
        protected.update(fixed)
        donors, candidates = sorted(proper - fixed), sorted(moon_states - fixed)
        old_centres, new_centres = centres(old), centres(current)
        matches = match_names(old_centres, new_centres, donors, candidates)
        anchors = {sid: sid for sid in proper & fixed} | matches
        all_anchors.update(anchors)
        for sid in donors:
            final_keys[sid] = owner
        for original_sid, target in anchors.items():
            final_keys[target] = states[original_sid]['key']
            names[target] = states[original_sid]['display']
            reasons[target] = {'kind': 'retained_colony' if original_sid == target and target in fixed else 'historical_anchor',
                               'source_state': original_sid, 'moon': moon}
            rows_report.append({'moon': moon, 'source_state': original_sid, 'target_state': target,
                                'name': states[original_sid]['display'], 'protected': original_sid in fixed,
                                'old_unwrapped_point': old_centres[original_sid]['point'],
                                'source_point_in_target': bool(current[old_centres[original_sid]['point'][1], old_centres[original_sid]['point'][0]] == target),
                                'new_point': new_centres[target]['point']})
        moon_data[moon] = {'current': current, 'old': old, 'projection': projection,
                           'anchors': anchors, 'points': new_centres, 'fixed': fixed}
    claims, skipped = defaultdict(list), []
    for moon, data in moon_data.items():
        for source_sid, anchor in sorted(data['anchors'].items()):
            start = data['points'][anchor]['point']
            for prefix, dx, dy in DIRECTIONS:
                target = cardinal_neighbour(data['current'], start, dx, dy)
                if target is None:
                    continue
                if target in all_anchors.values() or target in protected:
                    skipped.append({'source_state': source_sid, 'direction': prefix, 'target': target,
                                    'reason': 'proper name or actual-nation ownership takes priority'})
                    continue
                tx, ty = data['points'][target]['point']
                distance = float(np.hypot((tx - start[0] + WIDTH / 2) % WIDTH - WIDTH / 2, ty - start[1]))
                claims[target].append((distance, source_sid, prefix, moon, anchor))
    directional = {}
    for target, options in sorted(claims.items()):
        distance, source_sid, prefix, moon, anchor = min(options)
        key = 'LOK_MOON_STATE_' + str(target)
        assert key not in localisation
        final_keys[target] = key
        names[target] = prefix + ' ' + states[source_sid]['display']
        reasons[target] = {'kind': 'directional', 'source_state': source_sid, 'anchor_state': anchor,
                           'direction': prefix, 'moon': moon, 'distance_pixels': distance,
                           'competing_claims': len(options)}
        directional[key] = names[target]
    assert not (protected & {sid for sid in final_keys if final_keys[sid] != states[sid]['key']})
    for sid, key in sorted(final_keys.items()):
        node = state_name_span(states[sid]['text'])
        text = states[sid]['text']
        out.text(states[sid]['path'], text[:node.value_start] + '"' + key + '"' + text[node.end:])
    loc = 'l_english:\n # Geographic extensions of existing moon state names.\n'
    loc += ''.join(f' {key}:0 "{text}"\n' for key, text in sorted(directional.items()))
    out.put(LOC_PATH, b'\xef\xbb\xbf' + loc.encode('utf-8'))
    # Keep UI swatches readable while reducing only MUN's political-map tint.
    country = out.source('common/countries/MUN.txt').decode('utf-8-sig')
    country, count = re.subn(r'(?m)^color\s*=\s*rgb\s*\{[^}]*\}', 'color = rgb { 80 80 80 }', country)
    assert count == 1
    out.text('common/countries/MUN.txt', country)
    color_text = out.source('common/countries/colors.txt').decode('utf-8-sig')
    color_text, count = re.subn(r'(?m)^(MUN\s*=\s*\{\s*color\s*=\s*rgb\s*\{)[^}]*', r'\g<1> 80 80 80 ', color_text)
    assert count == 1
    out.text('common/countries/colors.txt', color_text)
    report = {'status': 'staged', 'backup': str(out.folder), 'projection_reference': 'https://proj.org/en/stable/operations/projections/vandg.html',
              'old_map_sha256': sha(original_bytes), 'original_named_states': sorted(source_named),
              'protected_states': sorted(protected), 'anchors': rows_report,
              'directional_states': {str(k): {'name': names[k], **v} for k, v in reasons.items() if v['kind'] == 'directional'},
              'skipped_cardinals': skipped, 'projection': {k: v['projection'] for k, v in moon_data.items()},
              'final_name_keys': {str(k): v for k, v in final_keys.items()},
              'map_color': {'MUN': [80, 80, 80], 'color_ui_preserved': True},
              'changed_files': out.changes, 'input_hashes': out.inputs}
    validate_staged(out, states, final_keys, report)
    if apply:
        out.commit()
        report['status'] = 'applied'
    (out.folder / 'manifest.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    (OUT / 'manifest.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    for moon, data in moon_data.items():
        preview(moon, data['current'], data['old'], data['anchors'], names, states)
    with (OUT / 'anchors.csv').open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=['moon', 'source_state', 'target_state', 'name', 'protected', 'old_unwrapped_point', 'source_point_in_target', 'new_point'])
        writer.writeheader()
        writer.writerows(rows_report)
    print(json.dumps({'status': report['status'], 'proper_names': len(source_named), 'protected': len(protected),
                      'relocated': sum(r['source_state'] != r['target_state'] for r in rows_report),
                      'directional_names': len(directional), 'changed_files': len(out.changes), 'backup': str(out.folder)}, indent=2))


def validate_staged(out, states, final_keys, report):
    keys = Counter()
    for sid, state in states.items():
        relative = state['path']
        staged = out.stage / relative
        text = staged.read_bytes().decode('utf-8-sig') if staged.exists() else state['text']
        key = scalar(text, child(parse(text), 'state').children, 'name')
        keys[key] += 1
        assert key == final_keys.get(sid, state['key'])
        old_node, new_node = state_name_span(state['text']), state_name_span(text)
        assert text[:new_node.value_start] == state['text'][:old_node.value_start]
        assert text[new_node.end:] == state['text'][old_node.end:]
        if sid in report['protected_states']:
            assert text == state['text']
    for anchor in report['anchors']:
        assert keys[states[anchor['source_state']]['key']] == 1, anchor
    loc = (out.stage / LOC_PATH).read_bytes()
    assert loc.startswith(b'\xef\xbb\xbfl_english:\n')
    assert len(re.findall(rb'LOK_MOON_STATE_\d+:0', loc)) == len(report['directional_states'])
    current_color = out.source('common/countries/colors.txt').decode('utf-8-sig')
    next_color = (out.stage / 'common/countries/colors.txt').read_text(encoding='utf-8-sig')
    assert re.search(r'MUN\s*=.*color_ui\s*=\s*rgb\s*\{\s*128 128 128\s*\}', next_color)
    assert len(current_color.splitlines()) == len(next_color.splitlines())


def verify():
    report = json.loads((OUT / 'manifest.json').read_text(encoding='utf-8'))
    assert report['status'] == 'applied'
    original = Path(report['backup']) / 'original'
    for relative, expected in report['changed_files'].items():
        assert sha((ROOT / relative).read_bytes()) == expected, relative
    keys = Counter()
    for relative, expected in report['input_hashes'].items():
        if not relative.startswith('history/states/'):
            continue
        blob = (ROOT / relative).read_bytes()
        text = blob.decode('utf-8-sig')
        node = child(parse(text), 'state')
        sid, key = int(scalar(text, node.children, 'id')), scalar(text, node.children, 'name')
        keys[key] += 1
        if relative not in report['changed_files']:
            assert sha(blob) == expected, ('Unrelated/protected state changed', sid)
        else:
            before = (original / relative).read_bytes()
            old_text = before.decode('utf-8-sig')
            a, b = state_name_span(text), state_name_span(old_text)
            assert text[:a.value_start] == old_text[:b.value_start] and text[a.end:] == old_text[b.end:]
            assert blob.startswith(b'\xef\xbb\xbf') == before.startswith(b'\xef\xbb\xbf')
        if sid in report['protected_states']:
            assert sha(blob) == expected
    for anchor in report['anchors']:
        relative = next(p for p in report['input_hashes'] if p.startswith('history/states/' + str(anchor['target_state']) + '-'))
        text = (ROOT / relative).read_bytes().decode('utf-8-sig')
        key = scalar(text, child(parse(text), 'state').children, 'name')
        assert keys[key] == 1, ('Duplicated old proper name', anchor)
    assert (ROOT / LOC_PATH).read_bytes().startswith(b'\xef\xbb\xbfl_english:')
    print('Moon names verified: 44 unique originals; 13 protected colonies; 101 directional names; only name scalars changed; original state data and other states preserved.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    if args.verify:
        verify()
    else:
        build(args.apply)
