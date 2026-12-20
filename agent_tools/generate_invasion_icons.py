"""Generate country-coloured invasion-focus samples from actual state ownership.

Dry run by default. --write creates PNG/DDS samples and a provenance manifest;
--replace-generated permits replacing only outputs matching the previous manifest.
No focus assignments, sprite definitions, history or map files are modified.
"""
from __future__ import annotations

import argparse
import colorsys
import csv
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / 'legacy_of_kattail_painter/painter_data'))
from model import child, parse, scalar

TEMPLATES = ROOT / 'agent_tools/templates/invasion_icons'
DESTINATION = Path('gfx/interface/goals/invasion_samples')
LAYERS = ('BACKGROUND', 'COUNTRY CUTOFF MASK', 'TOP LAYER SHADING', 'GRIME MASK')
SAMPLES = ('SAR', 'WSF', 'LAU', 'DOM', 'NEK', 'KUS')
SCALE = 4
GENERATOR = 'agent_tools/generate_invasion_icons.py'


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def date_key(value: str) -> tuple[int, int, int, int]:
    if not re.fullmatch(r'\d+\.\d+\.\d+(?:\.\d+)?', value):
        raise ValueError(f'Invalid history date: {value}')
    parts = tuple(map(int, value.split('.')))
    return parts if len(parts) == 4 else (*parts, 0)


def start_date(root: Path) -> str:
    dates = []
    for path in sorted((root / 'common/bookmarks').glob('*.txt')):
        text = path.read_text(encoding='utf-8-sig')
        for top in parse(text):
            for bookmark in top.children or []:
                if bookmark.key == 'bookmark':
                    value = scalar(text, bookmark.children, 'date')
                    if value:
                        dates.append(value)
    if not dates:
        raise ValueError('No bookmark date found; supply --date')
    return min(dates, key=date_key)


def effective_owner(text: str, history, at: str) -> str:
    """Direct history owner plus dated direct overrides; comments cannot match."""
    owner = scalar(text, history, 'owner')
    dated = [node for node in history if node.children is not None
             and re.fullmatch(r'\d+\.\d+\.\d+(?:\.\d+)?', node.key)]
    for node in sorted(dated, key=lambda node: date_key(node.key)):
        if date_key(node.key) <= date_key(at):
            owner = scalar(text, node.children, 'owner', owner)
    return owner


def read_color(text: str, nodes) -> tuple[int, int, int]:
    node = child(nodes, 'color')
    if node is None or len(node.children) != 3:
        raise ValueError('Missing three-channel country map color')
    channels = [float(n.key) for n in node.children]
    kind = text[node.value_start:node.end].split('{')[0].strip()
    if kind == 'hsv':
        if not all(0 <= x <= 1 for x in channels):
            raise ValueError('HSV channels must be within 0..1')
        channels = [255 * x for x in colorsys.hsv_to_rgb(*channels)]
    elif kind == 'hsv360':
        h, s, v = channels
        if not (0 <= h <= 360 and 0 <= s <= 100 and 0 <= v <= 100):
            raise ValueError('Invalid hsv360 channels')
        channels = [255 * x for x in colorsys.hsv_to_rgb(h / 360, s / 100, v / 100)]
    elif kind not in ('', 'rgb'):
        raise ValueError(f'Unsupported country color type: {kind}')
    if not all(0 <= x <= 255 for x in channels):
        raise ValueError('RGB channels must be within 0..255')
    return tuple(round(x) for x in channels)


def country_colors(root: Path, tags: list[str]) -> dict:
    files = {}
    for path in sorted((root / 'common/country_tags').glob('*.txt')):
        text = path.read_text(encoding='utf-8-sig')
        for node in parse(text):
            if node.key in tags:
                files[node.key] = root / 'common' / scalar(text, [node], node.key)
    result = {}
    overrides = root / 'common/countries/colors.txt'
    text = overrides.read_text(encoding='utf-8-sig') if overrides.is_file() else ''
    overrides_by_tag = {node.key: node for node in parse(text)}
    for tag in tags:
        if tag not in files:
            raise ValueError(f'Unknown country tag: {tag}')
        path = files[tag]
        source = path.read_text(encoding='utf-8-sig')
        if tag in overrides_by_tag and child(overrides_by_tag[tag].children, 'color'):
            rgb = read_color(text, overrides_by_tag[tag].children)
            color_source = overrides
        else:
            rgb = read_color(source, parse(source))
            color_source = path
        result[tag] = {'rgb': rgb, 'source': color_source.relative_to(root).as_posix(),
                       'source_sha256': digest(color_source.read_bytes())}
    return result


def country_provinces(root: Path, tags: list[str], at: str) -> tuple[dict, dict]:
    provinces, states = {tag: [] for tag in tags}, {tag: [] for tag in tags}
    for path in sorted((root / 'history/states').glob('*.txt')):
        blob = path.read_bytes()
        text = blob.decode('utf-8-sig')
        for state in parse(text):
            if state.key != 'state' or state.children is None:
                continue
            history = child(state.children, 'history')
            if history is None:
                continue
            owner = effective_owner(text, history.children, at)
            if owner not in tags:
                continue
            block = child(state.children, 'provinces')
            if block is None:
                raise ValueError(f'No provinces for owned state: {path}')
            provinces[owner].extend(int(node.key) for node in block.children)
            states[owner].append({'id': int(scalar(text, state.children, 'id')),
                                  'path': path.relative_to(root).as_posix(),
                                  'sha256': digest(blob)})
    for tag in tags:
        if not provinces[tag]:
            raise ValueError(f'{tag} owns no states at {at}')
    return provinces, states


def crop_wrapped(mask: np.ndarray) -> Image.Image:
    """Preserve all islands, holes and relative positions; unwrap the map seam."""
    columns = np.flatnonzero(mask.any(axis=0))
    if not len(columns):
        raise ValueError('Country has no land pixels in provinces.bmp')
    # The largest empty longitude interval is outside the country's minimal box.
    gaps = np.diff(np.r_[columns, columns[0] + mask.shape[1]])
    cut = int(columns[(int(np.argmax(gaps)) + 1) % len(columns)])
    shifted = np.roll(mask, -cut, axis=1)
    ys, xs = np.nonzero(shifted)
    return Image.fromarray(shifted[ys.min():ys.max() + 1, :xs.max() + 1].astype('uint8') * 255)


def load_shapes(root: Path, provinces: dict) -> tuple[dict, dict]:
    definitions = {}
    with (root / 'map/definition.csv').open(encoding='utf-8-sig', newline='') as handle:
        for row in csv.reader(handle, delimiter=';'):
            if row and row[0].isdigit():
                definitions[int(row[0])] = (row[4], (int(row[1]) << 16)
                                            | (int(row[2]) << 8) | int(row[3]))
    with Image.open(root / 'map/provinces.bmp') as image:
        rgb = np.asarray(image.convert('RGB'), dtype=np.uint32)
    packed = (rgb[:, :, 0] << 16) | (rgb[:, :, 1] << 8) | rgb[:, :, 2]
    shapes, details = {}, {}
    for tag, ids in provinces.items():
        undefined = sorted(set(ids) - definitions.keys())
        if undefined:
            raise ValueError(f'{tag} references undefined provinces: {undefined}')
        colors = [definitions[p][1] for p in ids if definitions[p][0] == 'land']
        mask = np.isin(packed, colors)
        present = set(map(int, np.unique(packed[mask])))
        if present != set(colors):
            raise ValueError(f'{tag} has land provinces missing from bitmap')
        shapes[tag] = crop_wrapped(mask)
        details[tag] = {'land_pixel_count': int(mask.sum()), 'province_ids': sorted(ids),
                        'source_shape_size': shapes[tag].size}
    return shapes, details


def load_layers(directory: Path) -> dict:
    layers = {}
    for name in LAYERS:
        with Image.open(directory / f'{name}.png') as image:
            layers[name] = image.convert('RGBA')
    size = layers['BACKGROUND'].size
    if any(layer.size != size for layer in layers.values()):
        raise ValueError('All compositing layers must share the background dimensions')
    if not layers['GRIME MASK'].getbbox():
        raise ValueError('Grime mask is empty')
    return layers


def fit_shape(shape: Image.Image, size: tuple, box: tuple, max_rotation: int) -> tuple:
    """Uniform scale, no flips; penalise tilt unless it meaningfully improves fit."""
    left, top, right, bottom = box
    width, height = right - left, bottom - top
    best = None
    for angle in range(-max_rotation, max_rotation + 1):
        rotated = shape.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
        rotated = rotated.crop(rotated.getbbox())
        scale = min(width / rotated.width, height / rotated.height)
        score = scale / (1 + 0.10 * (abs(angle) / max(1, max_rotation)) ** 2)
        candidate = (score, -abs(angle), angle, scale, rotated)
        if best is None or candidate[:2] > best[:2]:
            best = candidate
    _, _, angle, scale, rotated = best
    target = (max(1, round(rotated.width * scale * SCALE)),
              max(1, round(rotated.height * scale * SCALE)))
    fitted = rotated.resize(target, Image.Resampling.LANCZOS)
    canvas = Image.new('L', (size[0] * SCALE, size[1] * SCALE))
    xy = (round((left + right) * SCALE / 2 - target[0] / 2),
          round((top + bottom) * SCALE / 2 - target[1] / 2))
    canvas.paste(fitted, xy)
    return canvas, {'rotation_degrees_ccw': angle, 'scale': scale,
                    'fit_box': box, 'position_supersampled': xy}


def tint_country(mask: Image.Image, rgb: tuple) -> Image.Image:
    alpha = np.asarray(mask, dtype=np.float32) / 255
    occupied = np.argwhere(alpha > 0.5)
    y0, y1 = occupied[:, 0].min(), occupied[:, 0].max()
    vertical = np.clip((np.indices(alpha.shape)[0] - y0) / max(1, y1 - y0), 0, 1)
    color = np.asarray(rgb, dtype=float)
    # Country hue survives both the pale metal highlight and the dark lower edge.
    light, dark = color * 0.61 + 255 * 0.39, color * 0.46
    surface = light[None, None, :] * (1 - vertical[:, :, None]) + dark * vertical[:, :, None]
    distance = ndimage.distance_transform_edt(alpha > 0.5)
    bevel = ndimage.gaussian_filter(np.minimum(distance / (1.05 * SCALE), 1), SCALE * 0.2)
    gy, gx = np.gradient(bevel)
    surface += ((-gx - gy) * SCALE * 80)[:, :, None]
    out = np.zeros((*alpha.shape, 4), dtype=np.uint8)
    out[:, :, :3] = np.clip(surface, 0, 255).astype(np.uint8)
    out[:, :, 3] = np.asarray(mask)
    return Image.fromarray(out, 'RGBA')


def extend_layer(layer: Image.Image, mask: Image.Image, mode: str) -> Image.Image:
    """Map the original layer's content across the complete fitted country."""
    bounds = layer.getbbox()
    crop = layer.crop(bounds)
    if mode == 'grime':
        # Transparent outside the original oval is not part of the grime texture.
        # Fill its exterior with the nearest genuine texture pixel before stretching.
        a = np.array(crop)
        outside = a[:, :, 3] == 0
        nearest = ndimage.distance_transform_edt(outside, return_distances=False,
                                                return_indices=True)
        a[outside] = a[nearest[0][outside], nearest[1][outside]]
        crop = Image.fromarray(a)
    destination = mask.getbbox()
    resized = crop.resize((destination[2] - destination[0], destination[3] - destination[1]),
                          Image.Resampling.BICUBIC)
    result = Image.new('RGBA', mask.size)
    result.paste(resized, destination[:2])
    a = np.asarray(result).copy()
    a[:, :, 3] = (a[:, :, 3].astype(float) * np.asarray(mask) / 255).astype('uint8')
    if mode == 'grime':
        # Neutral multiply-like grime keeps the country's hue rather than whitening it.
        gray = np.mean(a[:, :, :3], axis=2) / 255
        a[:, :, :3] = 0
        a[:, :, 3] = (a[:, :, 3] * (1 - gray) * 0.72).astype('uint8')
    return Image.fromarray(a)


def render(shape: Image.Image, color: tuple, layers: dict, rotation: int) -> tuple:
    background = layers['BACKGROUND']
    size = background.size
    # The authored grime footprint defines the intended silhouette region.
    box = layers['GRIME MASK'].getbbox()
    mask, placement = fit_shape(shape, size, box, rotation)
    country = tint_country(mask, color)
    # The requested order is country, then top shading, then grime.
    country = Image.alpha_composite(country, extend_layer(layers['TOP LAYER SHADING'], mask, 'shading'))
    country = Image.alpha_composite(country, extend_layer(layers['GRIME MASK'], mask, 'grime'))
    outline_alpha = mask.filter(ImageFilter.MaxFilter(2 * SCALE + 1))
    outline_alpha = outline_alpha.point(lambda v: round(v * 0.72))
    outline = Image.new('RGBA', mask.size, (14, 12, 12, 0))
    outline.putalpha(outline_alpha)
    shadow_alpha = mask.filter(ImageFilter.GaussianBlur(1.0 * SCALE))
    shadow = Image.new('RGBA', mask.size)
    shadow.paste(Image.new('RGBA', mask.size, (0, 0, 0, 130)),
                 (round(0.5 * SCALE), round(1.1 * SCALE)), shadow_alpha)
    stack = Image.alpha_composite(Image.alpha_composite(shadow, outline), country)
    # Cut the complete country stack, including its outline/shadow, behind the guns.
    cutoff = layers['COUNTRY CUTOFF MASK'].getchannel('A').resize(mask.size, Image.Resampling.BICUBIC)
    cutoff = cutoff.filter(ImageFilter.GaussianBlur(0.32 * SCALE))
    a = np.array(stack)
    a[:, :, 3] = (a[:, :, 3].astype(float) * (1 - np.asarray(cutoff) / 255)).astype('uint8')
    stack = Image.fromarray(a).resize(size, Image.Resampling.LANCZOS)
    output = Image.alpha_composite(background, stack)
    return output, placement


def encode_image(image: Image.Image, format_name: str) -> bytes:
    buffer = BytesIO()
    # Pillow's uncompressed RGBA DDS preserves alpha and all 100x88 pixels exactly.
    image.save(buffer, format=format_name)
    return buffer.getvalue()


def contact_sheet(images: dict, colors: dict, placements: dict) -> Image.Image:
    width, height = 260, 355
    sheet = Image.new('RGB', (width * len(images), height), (46, 48, 54))
    draw = ImageDraw.Draw(sheet)
    for index, (tag, image) in enumerate(images.items()):
        x = index * width
        draw.text((x + 12, 12), tag, fill='white')
        draw.rectangle((x + 205, 10, x + 242, 25), fill=tuple(colors[tag]['rgb']))
        enlarged = image.resize((image.width * 2, image.height * 2), Image.Resampling.NEAREST)
        sheet.paste(enlarged, (x + 30, 38), enlarged)
        sheet.paste(image, (x + 80, 228), image)
        angle = placements[tag]['rotation_degrees_ccw']
        draw.text((x + 12, 327), f'100x88 | rotation {angle:+d} deg', fill=(194, 196, 202))
    return sheet


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tags', nargs='*', default=list(SAMPLES))
    parser.add_argument('--root', type=Path, default=ROOT, help='Source mod repository')
    parser.add_argument('--templates', type=Path, default=TEMPLATES)
    parser.add_argument('--output-root', type=Path, default=ROOT, help='Destination repository or staging folder')
    parser.add_argument('--date', help='Defaults to earliest current bookmark date')
    parser.add_argument('--max-rotation', type=int, default=25, help='Maximum tilt from north-up, 0..45 degrees')
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--replace-generated', action='store_true', help='Only overwrite unchanged manifest-owned files')
    args = parser.parse_args()
    if not 0 <= args.max_rotation <= 45:
        parser.error('--max-rotation must be within 0..45')
    tags = list(dict.fromkeys(args.tags))
    if any(not re.fullmatch('[A-Z0-9]{3}', tag) for tag in tags):
        parser.error('Country tags must contain three uppercase letters/digits')
    root, output = args.root.resolve(), args.output_root.resolve()
    at = args.date or start_date(root)
    date_key(at)
    layers = load_layers(args.templates)
    colors = country_colors(root, tags)
    provinces, states = country_provinces(root, tags, at)
    shapes, details = load_shapes(root, provinces)
    images, placements, files = {}, {}, {}
    for tag in tags:
        images[tag], placements[tag] = render(shapes[tag], colors[tag]['rgb'], layers, args.max_rotation)
        for extension in ('png', 'dds'):
            files[DESTINATION / f'goal_invade_{tag}.{extension}'] = encode_image(images[tag], extension.upper())
    files[DESTINATION / 'preview.png'] = encode_image(contact_sheet(images, colors, placements), 'PNG')
    sources = {p: digest((root / p).read_bytes()) for p in ('map/definition.csv', 'map/provinces.bmp')}
    manifest = {'generator': GENERATOR, 'date': at, 'max_rotation': args.max_rotation,
                'supersampling': SCALE, 'layer_order': ['BACKGROUND', 'country', 'TOP LAYER SHADING', 'GRIME MASK', 'cutoff'],
                'source_hashes': sources,
                'template_hashes': {name: digest((args.templates / f'{name}.png').read_bytes()) for name in LAYERS},
                'countries': {tag: {**details[tag], **placements[tag], 'color': colors[tag], 'states': states[tag]}
                              for tag in tags},
                'outputs': {p.as_posix(): digest(blob) for p, blob in files.items()}}
    manifest_path = output / DESTINATION / 'manifest.json'
    old = json.loads(manifest_path.read_text(encoding='utf-8')) if manifest_path.is_file() else {}
    files[DESTINATION / 'manifest.json'] = (json.dumps(manifest, indent=2) + '\n').encode('utf-8')
    # Preflight the entire batch before the first write, including manual edits.
    for relative, blob in files.items():
        target = output / relative
        if not target.resolve().is_relative_to(output):
            raise ValueError(f'Output escapes destination: {target}')
        if not target.exists() or target.read_bytes() == blob:
            continue
        owned = old.get('generator') == GENERATOR
        if relative.name != 'manifest.json':
            owned = owned and old.get('outputs', {}).get(relative.as_posix()) == digest(target.read_bytes())
        if not args.replace_generated or not owned:
            raise ValueError(f'Refusing to replace {target}; use a clean output folder or --replace-generated')
    if args.write:
        for relative, blob in files.items():
            target = output / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            if not target.exists() or target.read_bytes() != blob:
                target.write_bytes(blob)
    print(f'{"Wrote" if args.write else "Dry run:"} {len(images)} country icons, {len(files)} files at {at}')
    for tag in tags:
        print(f"{tag}: RGB {colors[tag]['rgb']}, {len(states[tag])} states, tilt {placements[tag]['rotation_degrees_ccw']:+d} degrees")
    print(output / DESTINATION / 'preview.png')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
