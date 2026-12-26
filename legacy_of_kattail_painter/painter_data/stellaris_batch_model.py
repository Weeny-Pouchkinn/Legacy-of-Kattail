"""Batches of generic portraits made from Stellaris art: variants, finish and pools."""
from collections import OrderedDict
from dataclasses import asdict, dataclass, fields, replace
import io
import json
import math
from pathlib import Path
import random

import numpy as np
from PIL import Image, ImageColor, ImageFilter, ImageOps

from character_model import LARGE_SIZE
from generic_portrait_model import IDEOLOGIES
from small_portrait import generate_small_portrait
from stellaris_portraits import PLAIN

HERE = Path(__file__).resolve().parent
BACKGROUND = HERE/'focus_icon_assets/PORTRAIT BACKGROUND.png'
# Vanilla portraits of these roles have their own background (Hearts of Iron IV, tools/art).
ROLE_BACKGROUNDS = {'scientist': HERE/'focus_icon_assets/PORTRAIT BACKGROUND SCIENTIST.png',
                    'spy': HERE/'focus_icon_assets/PORTRAIT BACKGROUND OPERATIVE.png'}
LOOKS = HERE/'stellaris_looks.json'
OVERSAMPLE = 3
GENDERS = ('male', 'female')
MILITARY_IDEOLOGIES = ('communism', 'fascism')


@dataclass(frozen=True)
class Batch:
    key: str                 # also the sprite name part: GFX_portrait_species_1_<key>_7
    label: str
    outfits: tuple           # Stellaris roles ticked at first


BATCHES = OrderedDict((b.key, b) for b in (
    Batch('military', 'Military', ('general',)),
    Batch('navy', 'Admiral', ('admiral',)),
    Batch('civilian', 'Civilian', ('governor', 'ruler')),
    Batch('scientist', 'Scientist', ('scientist',)),
    Batch('spy', 'Spy', ('governor',)),   # own files, pools and background; plain clothes
))


# --- finish -------------------------------------------------------------------

@dataclass(frozen=True)
class Look:
    zoom: float = 1.0        # 1 = automatic framing on the head
    x: float = 0.0           # percent of the frame, right is positive
    y: float = 0.0           # percent of the frame, down is positive
    mirror: bool = False
    outline: float = 1.0     # final pixels
    outline_colour: str = '#1b1a17'
    shadow: float = 0.65     # opacity
    shadow_blur: float = 6.0
    shadow_x: float = 0.0
    shadow_y: float = 2.0
    background: str = 'kattail'   # kattail, colour, transparent or image
    background_colour: str = '#d9d5c3'
    background_image: str = ''
    role_background: bool = True  # scientists and spies get theirs instead

    LIMITS = {'zoom': (.2, 6), 'x': (-200, 200), 'y': (-200, 200), 'outline': (0, 8), 'shadow': (0, 1),
              'shadow_blur': (0, 40), 'shadow_x': (-40, 40), 'shadow_y': (-40, 40)}

    @classmethod
    def load(cls, data):
        """Ignore unknown or damaged values, so an old preset never blocks the window."""
        base = cls(); good = {}
        for f in fields(cls):
            value = data.get(f.name) if isinstance(data, dict) else None
            default = getattr(base, f.name)
            if f.name in cls.LIMITS and isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value):
                low, high = cls.LIMITS[f.name]; good[f.name] = min(high, max(low, float(value)))
            elif isinstance(default, bool) and isinstance(value, bool): good[f.name] = value
            elif isinstance(default, str) and isinstance(value, str):
                if f.name.endswith('_colour'):
                    try: ImageColor.getrgb(value)
                    except ValueError: continue
                if f.name == 'background' and value not in ('kattail', 'colour', 'transparent', 'image'): continue
                good[f.name] = value
        return cls(**good)


def load_looks(path=LOOKS):
    try: data = json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError): return {}
    return {str(k): Look.load(v) for k, v in data.items()} if isinstance(data, dict) else {}


def save_look(name, look, path=LOOKS):
    """Editor-only presets, written at once like other saved setups."""
    name = name.strip()
    if not name: raise ValueError('Give the look a name')
    data = {k: asdict(v) for k, v in load_looks(path).items()}; data[name] = asdict(look)
    Path(path).write_text(json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False)+'\n', encoding='utf-8')


def frame_box(size, head, look):
    """The art rectangle that fills the portrait. Heads take about half the height."""
    width, height = size; ratio = LARGE_SIZE[0]/LARGE_SIZE[1]
    if head and head[3]-head[1] > height*.04:
        left, top, right, bottom = head
        tall = max((bottom-top)/.52, (right-left)/.80/ratio); middle = (left+right)/2; up = top-tall*.09
    else:
        tall = max(height*.72, width*.62/ratio); middle = width/2; up = -tall*.05
    # Never show the flat cut at the bottom of the art, unless the user moves there.
    if up+tall > height*.995:
        tall = min(tall, height*1.04); up = height*.995-tall
    centre = up+tall/2; tall /= look.zoom; wide = tall*ratio
    left = middle-wide/2-look.x/100*wide; up = centre-tall/2-look.y/100*tall
    return left, up, left+wide, up+tall


def _crop(art, box, size):
    """Resize any box, also one that reaches outside the art, onto a clear canvas."""
    left, top, right, bottom = box; sx, sy = size[0]/(right-left), size[1]/(bottom-top)
    x0, y0, x1, y1 = max(0, left), max(0, top), min(art.width, right), min(art.height, bottom)
    canvas = Image.new('RGBa', size)
    if x1-x0 < 1 or y1-y0 < 1: return canvas
    at = round((x0-left)*sx), round((y0-top)*sy)
    to = max(1, min(size[0]-at[0], round((x1-x0)*sx))), max(1, min(size[1]-at[1], round((y1-y0)*sy)))
    canvas.paste(art.convert('RGBa').resize(to, Image.Resampling.LANCZOS, (x0, y0, x1, y1)), at)
    return canvas


def _grow(alpha, radius):
    """Round, soft-edged dilation."""
    if radius <= 0: return alpha
    result = alpha; steps = max(12, int(radius*4)); pad = math.ceil(radius)+1
    padded = np.pad(alpha, pad); height, width = alpha.shape
    for ring in (radius, radius/2):
        for i in range(steps):
            dx, dy = (round(ring*f(2*math.pi*i/steps)) for f in (math.cos, math.sin))
            result = np.maximum(result, padded[pad+dy:pad+dy+height, pad+dx:pad+dx+width])
    return result


_backgrounds = {}


def background(look, size, batch=''):
    role = ROLE_BACKGROUNDS.get(batch) if look.role_background else None
    if role: look = replace(look, background='image', background_image=str(role))
    if look.background == 'transparent': return Image.new('RGBA', size)
    if look.background == 'colour': return Image.new('RGBA', size, ImageColor.getrgb(look.background_colour))
    path = Path(look.background_image) if look.background == 'image' else BACKGROUND
    if not path.is_file(): raise ValueError('Choose a background image')
    key = str(path), path.stat().st_mtime_ns, size
    if key not in _backgrounds:
        if len(_backgrounds) > 8: _backgrounds.clear()
        with Image.open(path) as image: _backgrounds[key] = ImageOps.fit(image.convert('RGBA'), size, Image.Resampling.LANCZOS)
    return _backgrounds[key].copy()


def finish(art, head, look, target=LARGE_SIZE, batch=''):
    """Rendered art to a finished portrait. Thumbnails pass a smaller target of the same shape."""
    size = target[0]*OVERSAMPLE, target[1]*OVERSAMPLE; pixel = OVERSAMPLE*target[0]/LARGE_SIZE[0]
    if look.mirror:
        art = ImageOps.mirror(art); head = (art.width-head[2], head[1], art.width-head[0], head[3]) if head else head
    figure = _crop(art, frame_box(art.size, head, look), size)
    alpha = np.asarray(figure.getchannel('a'), np.float32)/255
    # Faint haze in the art must not grow a hard outline of its own.
    body = _grow(((alpha-.1)/.8).clip(0, 1), look.outline*pixel)
    result = np.zeros((size[1], size[0], 4), np.float32)     # premultiplied
    def over(rgb, a): result[:] = np.dstack([rgb*a[..., None] if rgb.ndim == 1 else rgb, a])+result*(1-a[..., None])
    if look.shadow > 0:
        # Blur on a padded copy: a figure cut by the frame must not get a light rim there.
        pad = math.ceil(look.shadow_blur*pixel*3); reach = pad+math.ceil(max(abs(look.shadow_x), abs(look.shadow_y))*pixel)+1
        shade = Image.fromarray((np.pad(body, reach, mode='edge')*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(look.shadow_blur*pixel))
        dx, dy = round(look.shadow_x*pixel), round(look.shadow_y*pixel)
        shade = np.asarray(shade, np.float32)[reach-dy:reach-dy+size[1], reach-dx:reach-dx+size[0]]/255
        over(np.zeros(3, np.float32), shade*look.shadow)
    if look.outline > 0: over(np.array(ImageColor.getrgb(look.outline_colour)[:3], np.float32)/255, body)
    over(np.asarray(figure, np.float32)[..., :3]/255, alpha)
    layer = Image.frombytes('RGBa', size, (result.clip(0, 1)*255+.5).astype(np.uint8).tobytes())
    layer = layer.resize(target, Image.Resampling.BOX).convert('RGBA')
    canvas = background(look, target, batch); canvas.alpha_composite(layer)
    return canvas


# --- variants -------------------------------------------------------------------

@dataclass(frozen=True)
class Variant:
    batch: str
    portrait: str
    colour: str = ''
    clothes: str = ''
    hair: str = ''
    stage: object = PLAIN
    genders: tuple = GENDERS


def variants(catalogue, portraits, batches, genders, colours, clothes, hair, stages):
    """Every ticked combination. ``clothes`` maps a batch to its ticked outfits.

    Art without separate sexes goes to both pools. Outfits that show the same
    texture under several names are only used once."""
    result = []
    for batch in batches:
        for key in portraits:
            portrait = catalogue.portraits[key]
            sexes = tuple(g for g in GENDERS if g in portrait.genders and g in genders)
            if not sexes: continue
            tints = [c for c in portrait.colours if c in colours or not c]
            outfits = [c for c in portrait.clothes if c in clothes.get(batch, ())] if portrait.clothes else ['']
            styles = [h for h in portrait.hair if h in hair] if portrait.hair else ['']
            for stage in (s for s in portrait.stages if s in stages):
                for colour in tints:
                    if not portrait.fits(colour, stage): continue
                    result += [Variant(batch, key, colour, outfit, style, stage, sexes) for outfit in outfits for style in styles]
    return result


def limit(items, count, seed=0):
    """At most ``count`` per batch and sex, spread at random but repeatable. 0 keeps all."""
    if count <= 0: return list(items)
    order = list(range(len(items))); random.Random(seed).shuffle(order); used = {}; keep = set()
    for index in order:
        item = items[index]; slots = [(item.batch, g) for g in item.genders]
        if any(used.get(s, 0) < count for s in slots):
            keep.add(index)
            for s in slots: used[s] = used.get(s, 0)+1
    return [item for index, item in enumerate(items) if index in keep]


def pose_frame(variant, frames, moment=0.0, shuffle=None):
    """Animation frame of a portrait. ``moment`` is 0 to 1, so one setting suits animations of
    any length. With ``shuffle`` (any number) each portrait gets its own repeatable frame."""
    if shuffle is not None:
        key = '|'.join((str(shuffle), variant.batch, variant.portrait, variant.colour, variant.clothes, variant.hair, variant.stage.name))
        moment = random.Random(key).random()
    return min(frames-1, max(0, int(moment*frames)))


def default_outfits(clothes, batch):
    """Outfits to tick at first: the batch's roles, else nothing to choose from means all."""
    wanted = [path for path, roles in clothes.items() if roles & set(BATCHES[batch].outfits)]
    return wanted or list(clothes)


# --- pools --------------------------------------------------------------------------

def pool_paths(batch, gender, existing=()):
    """Where a batch goes. Every ideology that is not military-led shows civilians."""
    if batch == 'navy': return ['navy/'+gender]
    if batch == 'scientist': return ['scientist/'+gender]
    if batch == 'spy': return ['operative/'+gender]
    known = list(dict.fromkeys([*IDEOLOGIES, *(p.split('/')[1] for p in existing if p.startswith('political/'))]))
    chosen = [i for i in known if (i in MILITARY_IDEOLOGIES) == (batch == 'military')]
    return (['army/'+gender] if batch == 'military' else [])+['political/'+i+'/'+gender for i in chosen]


def is_placeholder(store, sprite):
    entries = store.characters.sprite_entries(sprite)
    return bool(entries) and all('/placeholder/' in e['texture'].replace('\\', '/') for e in entries)


def add_portraits(store, groups, results, replace_all=False):
    """Stage finished portraits as drafts and put them into each group's pools.

    ``results`` is a list of (Variant, 156 x 210 image). Like the existing art, files are
    named by role and number in the group's generic folder. New art first takes over the
    group's placeholder sprites, then new numbers. With ``replace_all`` it also takes over
    sprites that only the replaced pools use. Returns the new portraits per group."""
    if not results: raise ValueError('Keep at least one portrait')
    if not groups: raise ValueError('Choose at least one species')
    counts = {}; known = store.groups()
    missing = [key for key in groups if key not in known]
    if missing: raise ValueError('Unknown portrait group: '+missing[0])
    encoded = []
    for variant, image in results:
        if image.size != LARGE_SIZE: raise ValueError('Portraits must be 156 x 210')
        pair = []
        for item in (image, generate_small_portrait(image)):
            data = io.BytesIO(); item.save(data, format='TGA'); pair.append(data.getvalue())
        encoded.append((variant, pair))
    with store.docs.grouped():
        sprites = store.characters.sprites(); names = {name.casefold(): name for name in sprites}
        placed = []; plans = []
        for key in groups:
            current = known[key].pools; used = set(); pools = {}; uses = {}
            for path, refs in current.items():
                for ref in refs: uses.setdefault(ref, set()).add(path)
            def free(sprite, paths, variant):
                present = [names[n.casefold()] for n in (sprite, sprite+'_small') if n.casefold() in names]
                empty = all(store.docs.binary(p) is None for p in paths)
                if not present: return empty
                placeholder = all(is_placeholder(store, n) for n in present)
                if placeholder: return empty and all(p.split('/')[-1] in variant.genders for p in uses.get(sprite, ()))
                targets = {p for g in variant.genders for p in pool_paths(variant.batch, g, current)}
                own = {t['texture'] for n in present for t in sprites[n]} <= set(paths)
                return replace_all and own and bool(uses.get(sprite)) and uses[sprite] <= targets
            for variant, blobs in encoded:
                number = 1
                while True:
                    sprite = f'GFX_portrait_{store.prefix(key)}_{variant.batch}_{number}'; paths = store.art_paths(key, f'{variant.batch}_{number}')
                    if sprite not in used and free(sprite, paths, variant): break
                    number += 1
                used.add(sprite)
                for name, path, blob in zip((sprite, sprite+'_small'), paths, blobs):
                    name = names.get(name.casefold(), name); placed.append((name, path, blob))
                for gender in variant.genders: pools.setdefault((variant.batch, gender), []).append(sprite)
            changes = {}
            for (batch, gender), new in pools.items():
                for path in pool_paths(batch, gender, current):
                    kept = [] if replace_all else [r for r in current.get(path, ()) if not is_placeholder(store, r)]
                    changes[path] = list(dict.fromkeys([*kept, *new]))
            plans.append((key, changes)); counts[key] = len(encoded)
        for _, path, blob in placed: store.docs.stage_bytes(path, blob)
        store.place_sprites([(name, path) for name, path, _ in placed])
        for key, changes in plans: store.set_pools(key, changes)
    return counts


def pretty(path):
    """Readable label from a texture path."""
    name = Path(path).stem.replace('_', ' ') if path else 'Default'
    return 'None' if name.casefold() == 'transparent' else name


def labels(paths):
    """Drop the words every texture of a list shares, so the difference stands out."""
    words = [pretty(p).split() for p in paths]
    if len(words) < 2: return {p: ' '.join(w) for p, w in zip(paths, words)}
    start = 0
    while all(len(w) > start+1 for w in words) and len({w[start] for w in words}) == 1: start += 1
    return {p: ' '.join(w[start:]) for p, w in zip(paths, words)}

