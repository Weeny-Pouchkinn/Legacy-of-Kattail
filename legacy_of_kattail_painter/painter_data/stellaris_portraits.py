"""Read-only Stellaris portrait catalogue and still renderer.

Stellaris portraits are flat textured layers on a 2D skeleton. The .mesh/.anim
files use the PDX binary asset format; gfx/FX/pdxmesh.shader (PixelPdxMeshPortrait)
defines how skin, clothes, hair and evolution decals are combined. Nothing here
writes to the Stellaris or HOI4 folders.
"""
from collections import OrderedDict
from dataclasses import dataclass, field
from pathlib import Path
import io
import re
import struct

import numpy as np
from PIL import Image

ART_SIZE = 1100          # longest side of a rendered portrait, in pixels
PORTRAIT_FILES = 'gfx/portraits/portraits'
SELECTOR_FILES = 'gfx/portraits/asset_selectors'
MODEL_FILES = 'gfx/models'
IMAGE = 'image:'         # entity prefix of portraits that are one flat picture
SCOPES = ('game_setup', 'species', 'pop', 'leader', 'ruler')
OUTFITS = ('general', 'admiral', 'scientist', 'governor', 'ruler')
TOKEN = re.compile(r'#[^\n]*|"([^"\n]*)"|([{}])|([<>!]?=|[<>])|([^\s{}=<>"#]+)')


# --- script -----------------------------------------------------------------

def read_script(path):
    """Tolerant Clausewitz reader: a list of (key or None, value), blocks as lists."""
    text = Path(path).read_bytes().decode('utf-8-sig', 'replace')
    root = []; stack = [root]; pending = None; assign = False
    def flush():
        nonlocal pending, assign
        if pending is not None: stack[-1].append((None, pending))
        pending = None; assign = False
    for match in TOKEN.finditer(text):
        quoted, brace, operator, bare = match.groups()
        if brace == '{':
            block = []
            if assign: stack[-1].append((pending, block)); pending = None; assign = False
            else: flush(); stack[-1].append((None, block))
            stack.append(block)
        elif brace == '}':
            flush()
            if len(stack) > 1: stack.pop()
        elif operator: assign = pending is not None
        elif quoted is not None or bare is not None:
            token = quoted if quoted is not None else bare
            if assign: stack[-1].append((pending, token)); pending = None; assign = False
            else: flush(); pending = token
    flush()
    return root


def first(block, key, default=None):
    return next((v for k, v in block if k == key), default) if isinstance(block, list) else default


def every(block, key):
    return [v for k, v in block if k == key] if isinstance(block, list) else []


def blocks(block, key):
    """Every nested block with this key, at any depth."""
    for k, v in block:
        if isinstance(v, list):
            if k == key: yield v
            else: yield from blocks(v, key)


# --- PDX binary assets --------------------------------------------------------

@dataclass
class Asset:
    name: str
    props: dict = field(default_factory=dict)
    kids: list = field(default_factory=list)

    def kid(self, name): return next((k for k in self.kids if k.name == name), None)
    def all(self, name): return [k for k in self.kids if k.name == name]


def read_asset(path):
    data = Path(path).read_bytes()
    if data[:4] != b'@@b@': raise ValueError('Not a PDX binary asset: '+Path(path).name)
    root = Asset('root'); stack = [root]; at = 4
    try:
        while at < len(data):
            mark = data[at]
            if mark == 0x21:      # !name type count values
                size = data[at+1]; name = data[at+2:at+2+size].decode('latin1'); at += 2+size
                kind = data[at:at+1]; count = struct.unpack_from('<I', data, at+1)[0]; at += 5
                if kind == b'f' or kind == b'i':
                    values = np.frombuffer(data, '<f4' if kind == b'f' else '<i4', count, at); at += 4*count
                elif kind == b's':
                    values = []
                    for _ in range(count):
                        length = struct.unpack_from('<I', data, at)[0]; at += 4
                        values.append(data[at:at+length].rstrip(b'\0').decode('latin1')); at += length
                else: raise ValueError('Unknown property type')
                stack[-1].props[name] = values
            elif mark == 0x5b:    # one [ per depth level, then a zero-terminated name
                depth = 0
                while data[at] == 0x5b: depth += 1; at += 1
                end = data.index(b'\0', at)
                node = Asset(data[at:end].decode('latin1')); at = end+1
                del stack[depth:]
                stack[-1].kids.append(node); stack.append(node)
            else: raise ValueError('Unknown marker')
    except (struct.error, IndexError, ValueError) as exc:
        raise ValueError(f'Damaged PDX asset {Path(path).name}: {exc}') from exc
    return root


def _matrix(t=(0, 0, 0), q=(0, 0, 0, 1), s=1.0):
    q = np.asarray(q, float); x, y, z, w = q/(np.linalg.norm(q) or 1)
    out = np.eye(4)
    out[:3, :3] = np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
                            [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
                            [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])*s
    out[:3, 3] = t
    return out


def short(name): return name.rsplit(':', 1)[-1].casefold()


def bone_keys(bones):
    """Names without rig namespaces; a few rigs repeat a name, so number them."""
    seen = {}; result = []
    for bone in bones:
        name = short(bone.name); result.append(f'{name}#{seen.get(name, 0)}'); seen[name] = seen.get(name, 0)+1
    return result


def bind_poses(shapes):
    """The game poses one skeleton per model. Some parts were exported with a stray
    bind pose, so take the value most parts agree on for each bone. A tie goes to the
    part that is with the majority most often: mixing two skeletons bends faces."""
    votes = {}
    for index, shape in enumerate(shapes):
        skeleton = shape.kid('skeleton'); bones = skeleton.kids if skeleton else []
        for key, bone in zip(bone_keys(bones), bones):
            matrix = np.eye(4); matrix[:3] = np.asarray(bone.props['tx'], float).reshape(4, 3).T
            votes.setdefault(key, []).append((index, matrix))
    agree = {key: [sum(np.abs(a-b).max() < .05 for _, b in found) for _, a in found] for key, found in votes.items()}
    trust = [0]*len(shapes)
    for key, found in votes.items():
        for (index, _), count in zip(found, agree[key]): trust[index] += 2*count > len(found)
    return {key: found[max(range(len(found)), key=lambda n: (agree[key][n], trust[found[n][0]], -n))][1] for key, found in votes.items()}


class Animation:
    def __init__(self, path):
        root = read_asset(path); info = root.kid('info'); samples = root.kid('samples')
        if info is None: raise ValueError('Animation without info: '+Path(path).name)
        self.frames = max(1, int(info.props['sa'][0])); self.bones = []
        streams = {'t': 3, 'q': 4, 's': 1}; order = {k: [] for k in streams}
        for bone in info.kids:
            flags = ''.join(bone.props.get('sa', ['']))
            self.bones.append((f'{short(bone.name)}#{sum(short(b.name) == short(bone.name) for b in info.kids[:len(self.bones)])}', {k: np.asarray(bone.props.get(k, {'t': (0, 0, 0), 'q': (0, 0, 0, 1), 's': (1,)}[k])) for k in streams}))
            for key in streams:
                if key in flags: order[key].append(self.bones[-1][0])
        self.samples = {}
        for key, width in streams.items():
            values = samples.props.get(key) if samples else None
            count = len(order[key])
            if values is None or not count or len(values) < self.frames*count*width: continue
            table = values[:self.frames*count*width].reshape(self.frames, count, width)
            for index, name in enumerate(order[key]): self.samples[name, key] = table[:, index]

    def pose(self, frame):
        frame = min(max(0, int(frame)), self.frames-1); out = {}
        for name, base in self.bones:
            part = {k: self.samples[name, k][frame] if (name, k) in self.samples else base[k] for k in base}
            out[name] = _matrix(part['t'], part['q'], float(part['s'][0]))
        return out


# --- catalogue ------------------------------------------------------------------

@dataclass(frozen=True)
class Source:
    key: str
    name: str
    root: Path
    workshop: str = ''


@dataclass(frozen=True)
class Stage:
    name: str
    decal: str = ''
    mask: str = ''
    variant: int = -1


PLAIN = Stage('Plain')


@dataclass
class Portrait:
    key: str
    entity: str
    colours: list            # texture paths, or [''] for the model's own textures
    clothes: OrderedDict     # texture path -> set of outfit roles
    hair: list
    stages: list             # evolution decals; the first entry is the plain portrait
    genders: frozenset       # subset of {'male', 'female'}
    ties: dict = field(default_factory=dict)   # colour -> evolution variants it belongs to

    def fits(self, colour, stage): return stage.variant < 0 or colour not in self.ties or stage.variant in self.ties[colour]


def installed_sources(stellaris, documents=None):
    """Base game first, then every installed mod that defines portraits."""
    stellaris = Path(stellaris); result = []
    if (stellaris/PORTRAIT_FILES).is_dir(): result.append(Source('base', 'Stellaris (base game and DLC)', stellaris))
    found = []
    workshop = stellaris.parents[1]/'workshop/content/281990' if len(stellaris.parents) > 1 else None
    if workshop and workshop.is_dir():
        found += [(p, p.name) for p in sorted(workshop.iterdir()) if p.is_dir()]
    if documents and (Path(documents)/'mod').is_dir():
        for descriptor in sorted((Path(documents)/'mod').glob('*.mod')):
            data = read_script(descriptor); path = first(data, 'path')
            if isinstance(path, str):
                path = Path(path) if Path(path).is_absolute() else Path(documents)/path
                found.append((path, first(data, 'remote_file_id') or ''))
    seen = set()
    for path, ident in found:
        real = str(path).casefold()
        if real in seen or not any((path/PORTRAIT_FILES).glob('*.txt')): continue
        seen.add(real); name = path.name
        if (path/'descriptor.mod').is_file(): name = first(read_script(path/'descriptor.mod'), 'name') or name
        result.append(Source(str(path), str(name), path, str(ident)))
    return result


class Catalogue:
    """Portrait definitions of one source. Mods are layered over the base game."""
    def __init__(self, source, base=None):
        self.source = source
        self.roots = [source.root]+([Path(base)] if base and Path(base) != source.root else [])
        self.entities, self.meshes, self.animations = {}, {}, {}
        self.selectors, self.portraits, self.groups = {}, OrderedDict(), OrderedDict()
        self._textures = None; self.warnings = []
        self._load()

    def files(self, folder, suffix, recursive=False):
        """Base files first so that later definitions win; same-path mod files replace base files."""
        chosen = {}
        for root in reversed(self.roots):
            top = root/folder
            for path in sorted(top.rglob('*'+suffix) if recursive else top.glob('*'+suffix)) if top.is_dir() else ():
                chosen[path.relative_to(root).as_posix().casefold()] = path
        return list(chosen.values())

    def resolve(self, path, folder=None):
        """A texture or model path, by exact path, beside its model, then by file name."""
        path = str(path).replace('\\', '/')
        if not path: return None
        for root in self.roots:
            if (root/path).is_file(): return root/path
        if folder is not None:
            for name in (path, path.rsplit('/', 1)[-1]):
                if (Path(folder)/name).is_file(): return Path(folder)/name
        if self._textures is None:
            self._textures = {}
            for root in self.roots:
                for item in (root/MODEL_FILES).rglob('*.dds') if (root/MODEL_FILES).is_dir() else ():
                    self._textures.setdefault(item.name.casefold(), item)
        return self._textures.get(path.rsplit('/', 1)[-1].casefold())

    def _load(self):
        for suffix in ('.gfx', '.asset'):
            for path in self.files(MODEL_FILES, suffix, True):
                if 'portrait' not in path.as_posix().casefold(): continue
                data = read_script(path)
                for block in blocks(data, 'pdxmesh'):
                    if first(block, 'name'): self.meshes[first(block, 'name')] = (block, path.parent)
                for block in every(data, 'entity'):
                    if isinstance(block, list) and first(block, 'name'): self.entities[first(block, 'name')] = block
                for block in blocks(data, 'animation'):
                    if first(block, 'name') and first(block, 'file'): self.animations[first(block, 'name')] = (first(block, 'file'), path.parent)
        for path in self.files(SELECTOR_FILES, '.txt'):
            for key, value in read_script(path):
                if key and isinstance(value, list): self.selectors[key] = value
        definitions = OrderedDict(); groups = OrderedDict(); local = set()
        for path in self.files(PORTRAIT_FILES, '.txt'):
            data = read_script(path); own = path.is_relative_to(self.source.root)
            for key, value in data:
                if not isinstance(value, list): continue
                if key == 'portraits':
                    for name, block in value:
                        if name and isinstance(block, list):
                            definitions[name] = block; local.discard(name)
                            if own: local.add(name)
                elif key == 'portrait_groups':
                    groups.update((n, b) for n, b in value if n and n not in SCOPES and isinstance(b, list))
        genders = {}
        members = OrderedDict()
        for name, block in groups.items():
            found = OrderedDict()
            for add in blocks(block, 'add'):
                sexes = self._genders(first(add, 'trigger', []))
                for listed in every(add, 'portraits'):
                    for _, portrait in listed if isinstance(listed, list) else ():
                        if portrait in definitions:
                            found[portrait] = None
                            genders.setdefault(portrait, set()).update(sexes)
            default = first(block, 'default')
            if not found and default in definitions: found[default] = None
            members[name] = [p for p in found if p in local]
        for name in definitions:
            if name not in local: continue
            entry = self._portrait(name, definitions[name], genders.get(name, set()))
            if entry: self.portraits[name] = entry
        used = set()
        for name, found in members.items():
            found = [p for p in found if p in self.portraits]
            if found: self.groups[name] = found; used.update(found)
        for name in self.portraits:
            if name not in used: self.groups.setdefault(name, [name])

    @classmethod
    def _genders(cls, trigger):
        found = set()
        for key, value in trigger if isinstance(trigger, list) else ():
            if key in ('gender', 'species_gender') and value in ('male', 'female'): found.add(value)
            elif isinstance(value, list) and key not in ('NOT', 'NOR', 'NAND'): found |= cls._genders(value)
        return found or set()

    def _portrait(self, name, block, genders):
        entity = first(block, 'entity'); picture = first(block, 'texturefile')
        if entity not in self.entities:
            # Many mods use one flat picture instead of a model.
            if not isinstance(picture, str) or self.resolve(picture) is None: return None
            entity = IMAGE+picture
        listed = first(block, 'character_textures', []); colours = []; ties = {}
        for key, value in listed if isinstance(listed, list) else ():
            if isinstance(value, str) and value.casefold().endswith('.dds'): colours.append(value)
            elif isinstance(value, list) and first(value, 'texture'):
                colours.append(first(value, 'texture'))
                ties[colours[-1]] = {int(v) for _, v in first(value, 'evolution_variants', []) if str(v).isdigit()}
        colours = [c for c in colours if self.resolve(c)]
        clothes = self.outfits(first(block, 'clothes_selector'))
        hair = list(self.outfits(first(block, 'attachment_selector')))
        stages = [PLAIN]
        for values in blocks(first(block, 'portrait_evolution', []), 'value'):
            for index, (_, entry) in enumerate(values):
                decal = first(entry, 'decal')
                if decal and self.resolve(decal): stages.append(Stage(Path(decal).stem, decal, first(entry, 'mask', ''), index))
        if len(genders) != 1:
            match = re.search(r'(?:^|_)(female|male|f|m)(?:_|\d|$)', name)
            genders = {{'f': 'female', 'm': 'male'}.get(match[1], match[1])} if match and not genders else {'male', 'female'}
        return Portrait(name, entity, list(dict.fromkeys(colours)) or [''], clothes, hair, list(dict.fromkeys(stages)), frozenset(genders), ties)

    def outfits(self, selector):
        """Every texture a selector can show, with the leader roles that wear it."""
        result = OrderedDict()
        def roles(trigger, scope):
            if scope == 'ruler': return {'ruler'}
            found = set()
            if scope != 'leader' or not isinstance(trigger, list): return found
            classes = {v for v in self._values(trigger, 'leader_class')}
            uniform = set(self._values(trigger, 'leader_should_wear_general_uniform'))
            if 'scientist' in classes: found.add('scientist')
            if classes & {'official', 'governor'}: found.add('governor')
            if 'general' in classes: found.add('general')
            if 'admiral' in classes: found.add('admiral')
            if 'commander' in classes:
                found |= {'general'} if uniform == {'yes'} else {'admiral'} if uniform == {'no'} else {'general', 'admiral'}
            return found
        def visit(block, scope, inherited):
            own = inherited
            for trigger in every(block, 'trigger'): own = own | roles(trigger, scope)
            for key, value in block:
                if key and key.casefold().endswith('.dds'): result.setdefault(key, set()).update(own | roles(value, scope))
                elif isinstance(value, str) and value.casefold().endswith('.dds'): result.setdefault(value, set()).update(own)
                elif isinstance(value, list) and key != 'trigger':
                    visit(value, key if key in SCOPES else scope, own)
        visit(self.selectors.get(selector, []), '', set())
        for path, tags in result.items():
            named = {o for o in OUTFITS if o in Path(path).stem.casefold()}
            # Triggers are often reused loosely; an explicit uniform name is the better hint.
            if named: tags.clear(); tags.update(named)
        for path in [p for p in result if self.resolve(p) is None]: del result[path]
        return result

    @classmethod
    def _values(cls, block, key):
        for k, v in block:
            if k == key and isinstance(v, str): yield v
            elif isinstance(v, list) and k not in ('NOT', 'NOR', 'NAND'): yield from cls._values(v, key)


# --- textures -------------------------------------------------------------------

def read_texture(path, wanted=0):
    """RGBA pixels of a texture. ``wanted`` picks the smallest stored size that still has
    that many pixels on its longest side. Pillow decodes uncompressed DDS files one pixel
    at a time in Python (half a second each), so those are read directly."""
    data = Path(path).read_bytes()
    if data[:4] == b'DDS ' and len(data) > 128:
        height, width = struct.unpack_from('<2I', data, 12); mips = max(1, struct.unpack_from('<I', data, 28)[0])
        flags, code, bits, *masks = struct.unpack_from('<I4sI4I', data, 80)
        block = {b'DXT1': 8, b'DXT3': 16, b'DXT5': 16}.get(code); raw = flags & 0x40 and not flags & 4 and bits in (24, 32)
        at, level = 128, 0
        def length(w, h): return max(1, (w+3)//4)*max(1, (h+3)//4)*block if block else w*h*bits//8
        while (block or raw) and level+1 < mips and max(width, height)//2 >= wanted > 0:
            following = at+length(width, height); w, h = max(1, width//2), max(1, height//2)
            if following+length(w, h) > len(data): break
            at, width, height, level = following, w, h, level+1
        if raw and at+length(width, height) <= len(data):
            pixels = np.frombuffer(data, np.uint8, width*height*bits//8, at).reshape(height, width, bits//8)
            places = {0xff: 0, 0xff00: 1, 0xff0000: 2, 0xff000000: 3}
            if all(m in places and places[m] < bits//8 for m in masks[:3]):
                out = np.full((height, width, 4), 255, np.uint8)
                for channel in range(3): out[..., channel] = pixels[..., places[masks[channel]]]
                if flags & 1 and masks[3] in places and bits == 32: out[..., 3] = pixels[..., places[masks[3]]]
                return out
        if block and level:
            header = bytearray(data[:128]); struct.pack_into('<2I', header, 12, height, width); struct.pack_into('<I', header, 28, 1)
            data = bytes(header)+data[at:at+length(width, height)]
    with Image.open(io.BytesIO(data)) as image:
        image = image.convert('RGBA'); factor = max(image.size)//wanted if wanted else 1
        if factor > 1: image = image.convert('RGBa').reduce(factor).convert('RGBA')
        return np.asarray(image, np.uint8)


# --- renderer ---------------------------------------------------------------------

@dataclass
class Layer:
    order: float
    shape: str
    shader: str
    texture: object          # own diffuse path or None
    points: np.ndarray
    uv: np.ndarray
    triangles: np.ndarray
    head: np.ndarray         # vertices that follow the head bone
    passes: list = field(default_factory=list)   # (pixels, u, v), back to front

    @property
    def slot(self):
        name = self.shader
        if 'Portrait' not in name: return 'own'
        if 'Clothes' in name: return 'clothes'
        if 'Hair' in name: return 'hair'
        return 'own' if 'CustomDiffuse' in name else 'skin'


@dataclass
class Geometry:
    layers: list
    size: tuple
    head: tuple              # normalised pixel box of the head: left, top, right, bottom
    frames: int


class Renderer:
    def __init__(self, catalogue, size=ART_SIZE):
        self.catalogue, self.size = catalogue, size
        self._geometry, self._textures, self._assets = OrderedDict(), OrderedDict(), {}; self._frames = {}

    def _asset(self, path, kind):
        if path not in self._assets: self._assets[path] = kind(path)
        return self._assets[path]

    def texture(self, path):
        """Flat premultiplied pixels and their (height, width)."""
        if path not in self._textures:
            pixels = read_texture(path, round(self.size*1.2)); alpha = pixels[..., 3:].astype(np.uint16)
            rgb = ((pixels[..., :3]*alpha+127)//255).astype(np.uint8)
            self._textures[path] = np.dstack([rgb, pixels[..., 3:]]).reshape(-1, 4), pixels.shape[:2]
            while len(self._textures) > 32: self._textures.popitem(last=False)
        self._textures.move_to_end(path)
        return self._textures[path]

    def frames(self, entity):
        """Length of the idle animation."""
        if entity not in self._frames:
            block = self.catalogue.entities.get(entity); mesh, folder = self.catalogue.meshes.get(first(block, 'pdxmesh'), (None, None))
            animation = self._animation(block, mesh, folder) if mesh else None
            self._frames[entity] = animation.frames if animation else 1
        return self._frames[entity]

    def _animation(self, entity, mesh, folder):
        states = [s for s in every(entity, 'state') if isinstance(s, list)]
        wanted = first(entity, 'default_state', 'idle')
        states.sort(key=lambda s: first(s, 'name') != wanted)
        named = {first(a, 'id'): first(a, 'type') for a in every(mesh, 'animation') if isinstance(a, list)}
        for ident in [first(s, 'animation') for s in states]+['idle']:
            entry = self.catalogue.animations.get(named.get(ident))
            if entry:
                path = Path(entry[1])/entry[0]
                path = path if path.is_file() else self._file(entry[0])
                if path: return self._asset(path, Animation)
        return None

    def _file(self, name):
        for root in self.catalogue.roots:
            if (root/name).is_file(): return root/name
        return None

    def _layers(self, name, frame, transform, seen):
        catalogue = self.catalogue; entity = catalogue.entities.get(name)
        if entity is None or name in seen: return [], 1
        layers = []; frames = 1; bones = {}
        mesh, folder = catalogue.meshes.get(first(entity, 'pdxmesh'), (None, None))
        if mesh:
            path = self._file(first(mesh, 'file', ''))
            if path is None: raise ValueError('Missing Stellaris model: '+str(first(mesh, 'file')))
            data = self._asset(path, read_asset)
            animation = self._animation(entity, mesh, folder)
            pose = animation.pose(frame) if animation else {}
            frames = animation.frames if animation else 1
            settings = [s for s in every(mesh, 'meshsettings') if isinstance(s, list)]
            shapes = data.kid('object').kids if data.kid('object') else []
            binds = bind_poses(shapes); fixed = []; start = len(layers)
            for shape in shapes:
                skeleton = shape.kid('skeleton'); world = []; skinning = []; head = set()
                parts = skeleton.kids if skeleton else []
                for index, (key, bone) in enumerate(zip(bone_keys(parts), parts)):
                    parent = int(bone.props['pa'][0]) if 'pa' in bone.props else -1; rooted = 0 <= parent < len(world)
                    if key in pose:
                        world.append(world[parent]@pose[key] if rooted else pose[key]); skinning.append(world[-1]@binds[key])
                    else:   # not animated: follow the parent rigidly
                        skinning.append(skinning[parent] if rooted else np.eye(4)); world.append(skinning[-1]@np.linalg.pinv(binds[key]))
                    bones[bone.name] = world[-1]
                    if re.search(r'(?:^|[_:\s])head(?:$|[_\d])', bone.name.casefold()) or parent in head: head.add(index)
                for position, part in enumerate(shape.all('mesh')):
                    points = np.asarray(part.props['p'], float).reshape(-1, 3)
                    if 'u0' not in part.props or 'tri' not in part.props: continue
                    uv = np.asarray(part.props['u0'], float).reshape(-1, 2)
                    skin = part.kid('skin'); follows = np.zeros(len(points), bool)
                    homogeneous = np.c_[points, np.ones(len(points))]
                    if skin and skinning:
                        width = len(skin.props['ix'])//len(points)
                        index = np.asarray(skin.props['ix']).reshape(-1, width); weight = np.asarray(skin.props['w'], float).reshape(-1, width)*(index >= 0)
                        weight /= np.maximum(weight.sum(1, keepdims=True), 1e-6); index = np.clip(index, 0, len(skinning)-1)
                        homogeneous = np.einsum('vb,vbij,vj->vi', weight, np.array(skinning)[index], homogeneous)
                        follows = (weight*np.isin(index, list(head))).sum(1) > .5
                    elif skinning or binds: fixed.append(len(layers))
                    moved = (homogeneous@transform.T)[:, :3]
                    material = part.kid('material'); props = material.props if material else {}
                    shader = (props.get('shader') or ['PdxMeshPortrait'])[0]; diffuse = (props.get('diff') or [''])[0]
                    for setting in settings:
                        target = first(setting, 'name')
                        if target not in (None, shape.name) or int(first(setting, 'index', position)) != position: continue
                        shader = first(setting, 'shader', shader); diffuse = first(setting, 'texture_diffuse', diffuse)
                    layers.append(Layer(float(moved[:, 2].mean()), shape.name, shader, catalogue.resolve(diffuse, path.parent),
                                        moved, uv, np.asarray(part.props['tri']).reshape(-1, 3), follows))
            # Unskinned leftovers of a posed model that sit outside the figure are never on screen.
            posed = [l.points for i, l in enumerate(layers[start:], start) if i not in fixed]
            if fixed and posed:
                low, high = np.concatenate(posed).min(0)[:2], np.concatenate(posed).max(0)[:2]
                layers = [l for i, l in enumerate(layers) if i not in fixed or ((l.points.max(0)[:2] > low) & (l.points.min(0)[:2] < high)).all()]
            for locator in (data.kid('locator').kids if data.kid('locator') else ()):
                local = _matrix(locator.props.get('p', (0, 0, 0)), locator.props.get('q', (0, 0, 0, 1)))
                parent = (locator.props.get('pa') or [''])[0]
                bones[locator.name] = bones[parent]@local if parent in bones else local
        for attached in every(entity, 'attach'):
            for where, child in attached if isinstance(attached, list) else ():
                if isinstance(child, str):
                    more, _ = self._layers(child, frame, transform@bones.get(where, np.eye(4)), seen | {name})
                    layers += more
        return layers, frames

    def geometry(self, entity, frame=0):
        key = entity, frame
        if key in self._geometry: self._geometry.move_to_end(key); return self._geometry[key]
        if entity.startswith(IMAGE): return Geometry([], self._picture(entity).size, (), 1)
        layers, frames = self._layers(entity, frame, np.eye(4), frozenset())
        # Black additive glows and full-scene rooms have no place on a portrait background.
        layers = [l for l in layers if 'Additive' not in l.shader and l.shader != 'Collision' and len(l.triangles)]
        if not layers: raise ValueError('No drawable layers in '+entity)
        layers.sort(key=lambda l: -l.order)
        # One model stores its pupils behind the eyeballs; the game shows them in front.
        eyes = [i for i, l in enumerate(layers) if re.search('iris|white|eyeball', l.shape.casefold())]
        hidden = [l for l in layers[:max(eyes, default=0)] if 'pupil' in l.shape.casefold()]
        for layer in hidden: layers.remove(layer); layers.insert(max(eyes), layer)
        points = np.concatenate([l.points for l in layers]); low, high = points.min(0), points.max(0)
        scale = self.size/max(high[0]-low[0], high[1]-low[1], 1e-6)
        width, height = (max(1, int(np.ceil((high[i]-low[i])*scale))+2) for i in (0, 1))
        heads = []
        for layer in layers:
            xy = np.c_[(layer.points[:, 0]-low[0])*scale+1, (high[1]-layer.points[:, 1])*scale+1]
            if layer.head.any(): heads.append(xy[layer.head])
            self._rasterise(layer, xy, width, height)
        if heads:
            joined = np.concatenate(heads); head = (*joined.min(0), *joined.max(0))
        else: head = ()
        result = self._geometry[key] = Geometry(layers, (width, height), tuple(map(float, head)), frames)
        while len(self._geometry) > 8: self._geometry.popitem(last=False)
        return result

    def _picture(self, entity):
        path = self.catalogue.resolve(entity[len(IMAGE):])
        if path is None: raise ValueError('Missing portrait picture: '+entity[len(IMAGE):])
        image = Image.fromarray(read_texture(path)); box = image.getchannel('A').getbbox()
        if box: image = image.crop(box)
        image.thumbnail((self.size, self.size), Image.Resampling.LANCZOS)
        return image

    @staticmethod
    def _rasterise(layer, xy, width, height):
        """Covered pixels and their UVs. Triangles of one mesh can overlap (whole
        figures are often one mesh), so the nth triangle over a pixel goes to pass n."""
        pixels, us, vs = [], [], []
        for triangle in layer.triangles:
            a, b, c = xy[triangle]
            area = (b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
            if abs(area) < 1e-9: continue
            x0, y0 = max(0, int(min(a[0], b[0], c[0]))), max(0, int(min(a[1], b[1], c[1])))
            x1, y1 = min(width-1, int(max(a[0], b[0], c[0]))+1), min(height-1, int(max(a[1], b[1], c[1]))+1)
            if x1 < x0 or y1 < y0: continue
            x = np.arange(x0, x1+1)[None, :]; y = np.arange(y0, y1+1)[:, None]
            w1 = ((x-a[0])*(c[1]-a[1])-(c[0]-a[0])*(y-a[1]))/area
            w2 = ((b[0]-a[0])*(y-a[1])-(x-a[0])*(b[1]-a[1]))/area
            inside = (w1 >= 0) & (w2 >= 0) & (w1+w2 <= 1)
            if not inside.any(): continue
            row, column = np.nonzero(inside); uv = layer.uv[triangle]
            p, q = w1[inside], w2[inside]
            pixels.append((row+y0)*width+column+x0)
            us.append(uv[0, 0]+p*(uv[1, 0]-uv[0, 0])+q*(uv[2, 0]-uv[0, 0]))
            vs.append(uv[0, 1]+p*(uv[1, 1]-uv[0, 1])+q*(uv[2, 1]-uv[0, 1]))
        if pixels:
            pixels, us, vs = np.concatenate(pixels), np.concatenate(us), np.concatenate(vs)
            order = np.argsort(pixels, kind='stable'); ranked = pixels[order]
            begins = np.r_[True, ranked[1:] != ranked[:-1]]; index = np.arange(len(ranked))
            rank = index-np.maximum.accumulate(np.where(begins, index, 0))
            for level in range(rank.max()+1):
                chosen = order[rank == level]
                layer.passes.append((pixels[chosen], us[chosen].astype(np.float32), vs[chosen].astype(np.float32)))

    @staticmethod
    def sample(texture, u, v):
        texels, (height, width) = texture
        x, y = u*width-.5, v*height-.5; x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
        fx, fy = (x-x0)[:, None], (y-y0)[:, None]
        # Clamp inside the sheet: wrapping would pull a line from its opposite edge.
        inside = (u >= 0) & (u <= 1) & (v >= 0) & (v <= 1)
        xa, xb = (np.where(inside, x.clip(0, width-1), x % width) for x in (x0, x0+1))
        ya, yb = (np.where(inside, y.clip(0, height-1), y % height) for y in (y0, y0+1))
        # Colours are already weighted by alpha, so clear texels do not bleed a fringe.
        total = np.zeros((len(u), 4), np.float32); fx, fy = fx.astype(np.float32), fy.astype(np.float32)
        for ty, tx, weight in ((ya, xa, (1-fx)*(1-fy)), (ya, xb, fx*(1-fy)), (yb, xa, (1-fx)*fy), (yb, xb, fx*fy)):
            total += np.take(texels, ty*width+tx, axis=0)*weight
        total /= 255
        return total             # premultiplied

    def _skin(self, skin, decal, mask, u, v):
        if not decal: return self.sample(self.texture(skin), u, v) if skin else None
        over = self.sample(self.texture(decal), u, v)
        if not mask or not skin: return over
        under = self.sample(self.texture(skin), u, v); cover = self.sample(self.texture(mask), u, v)
        keep = (np.abs(cover-np.array([0, 1, 1, 1], np.float32)) < .1).all(1)[:, None]
        return np.where(keep, over+under*(1-over[:, 3:]), over)

    def render(self, portrait, colour='', clothes='', hair='', stage=PLAIN, frame=0):
        if portrait.entity.startswith(IMAGE): return self._picture(portrait.entity)
        geometry = self.geometry(portrait.entity, frame); width, height = geometry.size
        canvas = np.zeros((width*height, 4), np.float32); find = self.catalogue.resolve
        skin, cloth, locks, decal, mask = (find(p) if p else None for p in (colour, clothes, hair, stage.decal, stage.mask))
        for layer in geometry.layers:
            texture = {'clothes': cloth, 'hair': locks, 'own': layer.texture, 'skin': skin or layer.texture}[layer.slot]
            for pixels, u, v in layer.passes:
                if layer.slot == 'skin': colours = self._skin(texture, decal, mask, u, v)
                else: colours = self.sample(self.texture(texture), u, v) if texture else None
                if colours is None: break
                canvas[pixels] = colours+canvas[pixels]*(1-colours[:, 3:])
        canvas = canvas.clip(0, 1)
        canvas[:, :3] /= np.maximum(canvas[:, 3:], 1e-6)
        return Image.fromarray((canvas.clip(0, 1)*255+.5).astype(np.uint8).reshape(height, width, 4))
