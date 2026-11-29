"""Install an exact supplied equirectangular Muno texture in native DDS maps.

Dry run unless --apply. Resamples only the Muno rectangle; every other pixel,
including all alpha values, is preserved. Native formats/mip headers retained.
"""
from __future__ import annotations

import argparse
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image

from apply_moon_map import ROOT, Export, sha

OUT = ROOT / 'modding_documentation/agent_memory/plans/moon-state-names'
FILES = ['colormap_rgb_cityemissivemask_a.dds', 'colormap_water_0.dds',
         'colormap_water_1.dds', 'colormap_water_2.dds']


def patch(source, image):
    assert source.width == 2 * source.height
    scale = image.width / 4096
    assert scale == image.height / 3072
    x, w, h = (round(v * scale) for v in [64, 1472, 736])
    pixels = np.asarray(image).copy()
    patch_rgb = np.asarray(source.convert('RGB').resize((w, h), Image.Resampling.LANCZOS))
    pixels[:h, x:x + w, :3] = patch_rgb
    return Image.fromarray(pixels), [x, 0, x + w, h]


def check_pixels(original, current, source, bbox):
    assert original.mode == current.mode and original.size == current.size
    before, after = np.asarray(original), np.asarray(current)
    x0, y0, x1, y1 = bbox
    expected = np.asarray(source.convert('RGB').resize((x1 - x0, y1 - y0), Image.Resampling.LANCZOS))
    assert np.array_equal(after[y0:y1, x0:x1, :3], expected)
    unchanged = np.ones(before.shape[:2], bool)
    unchanged[y0:y1, x0:x1] = False
    assert np.array_equal(before[unchanged], after[unchanged]), 'Pixels outside Muno changed'
    if before.shape[2] == 4:
        assert np.array_equal(before[:, :, 3], after[:, :, 3]), 'Alpha changed'


def build(texture_path, apply):
    out = Export()
    blob = texture_path.read_bytes()
    source = Image.open(io.BytesIO(blob))
    assert source.size == (2048, 1024), source.size
    report = {'status': 'staged', 'source_filename': texture_path.name, 'source_sha256': sha(blob),
              'source_size': list(source.size), 'backup': str(out.folder), 'bounds': {}, 'changed_files': out.changes}
    for name in FILES:
        relative = 'map/terrain/' + name
        original = Image.open(io.BytesIO(out.source(relative)))
        updated, bbox = patch(source, original)
        out.image(relative, updated)
        output = (out.stage / relative).read_bytes()
        check_pixels(original, Image.open(io.BytesIO(output)), source, bbox)
        before = out.source(relative)
        for start, stop in [(12, 20), (28, 32), (76, 108)]:
            assert before[start:stop] == output[start:stop], (relative, 'DDS header changed')
        report['bounds'][relative] = bbox
    assert sha(texture_path.read_bytes()) == report['source_sha256'], 'Input changed during conversion'
    if apply:
        out.commit()
        report['status'] = 'applied'
    (out.folder / 'inputs').mkdir()
    (out.folder / 'inputs' / 'Muno Color Sharp.png').write_bytes(blob)
    (out.folder / 'manifest.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'texture_manifest.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    source.convert('RGB').resize((1472, 736), Image.Resampling.LANCZOS).save(OUT / 'muno_texture.png')
    print(json.dumps(report, indent=2))


def verify():
    report = json.loads((OUT / 'texture_manifest.json').read_text(encoding='utf-8'))
    assert report['status'] == 'applied'
    backup = Path(report['backup'])
    source_bytes = (backup / 'inputs/Muno Color Sharp.png').read_bytes()
    assert sha(source_bytes) == report['source_sha256']
    source = Image.open(io.BytesIO(source_bytes))
    for relative, expected in report['changed_files'].items():
        current = (ROOT / relative).read_bytes()
        assert sha(current) == expected
        check_pixels(Image.open(backup / 'original' / relative), Image.open(io.BytesIO(current)),
                     source, report['bounds'][relative])
    print('Sharp Muno texture verified in all four DDS maps; native dimensions/formats; all pixels outside Muno and all alpha values preserved.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--texture', type=Path)
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    if args.verify:
        verify()
    elif args.texture:
        build(args.texture, args.apply)
    else:
        parser.error('--texture or --verify is required')
