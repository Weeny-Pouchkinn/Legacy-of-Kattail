"""Stage/install native blank-metal moon dividers; dry run unless --apply.

Transforms the installed game's bottom frame without changing its UVs, indices,
materials or texture references. The local model bounds are baked so ambient
instances can use scale 1. Originals and hashes use the moon export backup chain.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import struct

import numpy as np

from apply_moon_map import ROOT, PROPOSAL, Export, child, parse, scalar, sha


def floats(blob, key):
    header = b'!' + bytes([len(key)]) + key.encode('ascii') + b'f'
    offset = blob.find(header)
    assert offset >= 0 and blob.find(header, offset + 1) == -1, key
    count = struct.unpack_from('<I', blob, offset + len(header))[0]
    offset += len(header) + 4
    assert offset + count * 4 <= len(blob)
    return offset, np.frombuffer(blob, dtype='<f4', count=count, offset=offset).copy()


def transform_mesh(source, vertical):
    """Bake a positive-determinant transform; preserve winding and tangent sign."""
    assert source[:4] == b'@@b@' and b'PdxMeshBorder\0' in source
    po, points = floats(source, 'p')
    points = points.reshape(-1, 3)
    low, high = points.min(axis=0), points.max(axis=0)
    span = high - low
    matrix = np.zeros((3, 3))
    matrix[1, 1] = 72.730003
    if vertical:
        matrix[0, 2], matrix[2, 0] = 128 / span[2], -736 / span[0]
        offset = np.array([-64 - low[2] * matrix[0, 2], 0, 736])
    else:
        matrix[0, 0], matrix[2, 2] = 4096 / span[0], 288 / span[2]
        offset = np.array([0, 0, -low[2] * matrix[2, 2]])
    assert np.linalg.det(matrix) > 0 and low[0] == 0
    transformed = points @ matrix.T + offset
    result = bytearray(source)

    def put(position, data):
        data = np.asarray(data, dtype='<f4').tobytes()
        result[position:position + len(data)] = data

    put(po, transformed)
    no, normals = floats(source, 'n')
    normals = normals.reshape(-1, 3) @ np.linalg.inv(matrix)
    normals /= np.linalg.norm(normals, axis=1)[:, None]
    put(no, normals)
    to, tangents = floats(source, 'ta')
    tangents = tangents.reshape(-1, 4)
    tangent_xyz = tangents[:, :3] @ matrix.T
    # Maintain an orthogonal tangent frame after nonuniform scaling.
    tangent_xyz -= np.sum(tangent_xyz * normals, axis=1)[:, None] * normals
    tangent_xyz /= np.linalg.norm(tangent_xyz, axis=1)[:, None]
    tangents[:, :3] = tangent_xyz
    put(to, tangents)
    for key, bounds in [('min', transformed.min(axis=0)), ('max', transformed.max(axis=0))]:
        position, previous = floats(source, key)
        assert len(previous) == 3
        put(position, bounds)
    assert len(source) == len(result)
    for texture in [b'map_border_d.dds\0', b'map_border_n.dds\0', b'map_border_s.dds\0']:
        assert texture in result
    return bytes(result), [transformed.min(axis=0).tolist(), transformed.max(axis=0).tolist()]


def install(game, apply):
    report_path = PROPOSAL / 'implementation.json'
    report = json.loads(report_path.read_text(encoding='utf-8'))
    out = Export()
    source = (game / 'gfx/models/border_bottom_mesh.mesh').read_bytes()
    for suffix in ['d', 'n', 's']:
        assert (game / f'gfx/models/map_border_{suffix}.dds').is_file()
    bounds = {}
    for name in ['horizontal', 'vertical']:
        blob, bounds[name] = transform_mesh(source, name == 'vertical')
        out.put(f'gfx/models/lok_moon_divider_{name}.mesh', blob)
    gfx, assets = ['objectTypes = {'], []
    for name in bounds:
        prefix = 'lok_moon_divider_' + name
        gfx += ['\tpdxmesh = {', f'\t\tname = "{prefix}_mesh"',
                f'\t\tfile = "gfx/models/{prefix}.mesh"', '\t\tscale = 1.0',
                '\t\tcull_distance = 99999.0', '\t}']
        assets += ['entity = {', f'\tname = "{prefix}_entity"',
                   f'\tpdxmesh = "{prefix}_mesh"', '}']
    out.text('gfx/entities/lok_moon_dividers.gfx', '\n'.join(gfx + ['}']) + '\n')
    out.text('gfx/entities/lok_moon_dividers.asset', '\n'.join(assets) + '\n')
    ambient = out.source('map/ambient_object.txt').decode('utf-8-sig')
    patches = []
    for node in parse(ambient):
        if node.key != 'type':
            continue
        for obj in node.children:
            if obj.key != 'object':
                continue
            obj_name = scalar(ambient, obj.children, 'name')
            if obj_name in {'space_border_top_1_entity', 'space_border_top_2_entity'}:
                # Preserve every unrelated object and the native top/bottom frame.
                line_start = ambient.rfind('\n', 0, obj.start) + 1
                patches.append((line_start, obj.end, ''))
            if obj_name == 'frame_border_logo_entity_top':
                position = child(obj.children, 'position')
                patches.append((position.value_start, position.end, '{\n\t\t\t2048.000 15.000 3148.000\n\t\t}'))
    assert len(patches) == 3, 'Expected the two existing middle frames and one logo'
    for start, end, replacement in sorted(patches, reverse=True):
        ambient = ambient[:start] + replacement + ambient[end:]
    for kind, positions in [('horizontal', [(0, 3, 2048)]),
                            ('vertical', [(x, 3, 2336) for x in [0, 1600, 2496, 4096]])]:
        block = ['type={', f'\ttype="lok_moon_divider_{kind}_entity"', '\tuse_animation=no',
                 '\tscale=1.000000', '\talways_visible=yes']
        for index, (x, y, z) in enumerate(positions):
            block += ['\tobject={', f'\t\tname="lok_moon_divider_{kind}_{index}"',
                      f'\t\tposition={{ {x:.3f} {y:.3f} {z:.3f} }}',
                      '\t\trotation={ 0.000 0.000 0.000 }', '\t}']
        ambient += '\n' + '\n'.join(block + ['}']) + '\n'
    out.text('map/ambient_object.txt', ambient)
    fix_report = {'status': 'staged', 'backup': str(out.folder), 'native_blank_frame_sha256': sha(source),
                  'local_bounds': bounds, 'horizontal_image_y': [736, 1024], 'vertical_width': 128,
                  'logo_world_position': [2048, 15, 3148], 'changed_files': out.changes}
    if apply:
        out.commit()
        fix_report['status'] = 'applied'
        original = Path(report['backup']) / 'original'
        for relative, expected in out.changes.items():
            previous = out.original / relative
            initial = original / relative
            if previous.exists() and not initial.exists():
                initial.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(previous, initial)
            report['changed_files'][relative] = expected
        report['divider_graphics'] = fix_report
        report.setdefault('repair_backups', []).append(str(out.folder))
        report_path.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        (Path(report['backup']) / 'manifest.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        (PROPOSAL / 'divider_graphics.json').write_text(json.dumps(fix_report, indent=2) + '\n', encoding='utf-8')
    (out.folder / 'manifest.json').write_text(json.dumps(fix_report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(fix_report, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--game', type=Path, required=True)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    install(args.game, args.apply)
