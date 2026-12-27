"""Blank Herzlands state maps on which the user paints the claims of each Regionalist warlord.

python agent_tools/herzlands_claim_maps.py export   writes the missing maps, never overwrites one
python agent_tools/herzlands_claim_maps.py read     lists the painted states of every map

Any colour painted over a white state counts as a claim. Red states are the starting cores.
"""
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'agent_tools/output/herzlands_claim_maps'
REFERENCE = '_reference_starting_owners.png'
SCALE = 4
MARGIN = 12
SKIPPED = {'AUR', 'MEW'}  # by request of the user
VARIANTS = {'TAI': ('Monarchist Non-Kingdom TAI', 'Supremacist TAI')}
WHITE, RED, BLACK, SEA, OUTSIDE = (255, 255, 255), (220, 30, 30), (0, 0, 0), (170, 205, 235), (150, 150, 150)
TOUCHED, WHOLE = 0.02, 0.9  # painted shares of a state: ignored below the first, reported below the second


def code(path):
    return re.sub(r'#[^\r\n]*', '', path.read_text(encoding='utf-8-sig', errors='replace'))


def warlords():
    text = code(ROOT / 'common/scripted_triggers/lok_scripted_triggers.txt')
    tags = []
    for name in ('is_herzlands_warlord', 'is_releasable_herzlands_warlord'):
        body = re.search(rf'(?ms)^{name} = \{{.*?^\}}', text)[0]
        tags += re.findall(r'\btag = (\w{3})\b', body)
    return tags


def country_names():
    names = {}
    for path in (ROOT / 'localisation/english').rglob('*.yml'):
        for tag, name in re.findall(r'(?m)^ ([A-Z]{3}):\d* "([^"]+)"', path.read_text(encoding='utf-8-sig', errors='replace')):
            names.setdefault(tag, name)
    return names


class Map:
    def __init__(self):
        tags = warlords()
        self.cores, self.owner, province_state = {}, {}, {}
        for path in (ROOT / 'history/states').glob('*.txt'):
            text = code(path)
            state = int(re.search(r'\bid\s*=\s*(\d+)', text)[1])
            owner = re.search(r'\bowner\s*=\s*(\w+)', text)
            self.owner[state] = owner[1] if owner else ''
            for province in re.search(r'\bprovinces\s*=\s*\{([^}]*)', text)[1].split():
                province_state[int(province)] = state
            for tag in re.findall(r'\badd_core_of\s*=\s*(\w+)', text):
                self.cores.setdefault(tag, set()).add(state)
        self.tags = [t for t in tags if t not in SKIPPED and self.cores.get(t)]
        self.without_cores = [t for t in tags if not self.cores.get(t)]
        # Same definition as global.herzlands_states_array: what the warlords own at the start
        self.herzlands = {s for s, o in self.owner.items() if o in tags}

        # Colour to state: 0 is land outside, -1 is water
        lookup = np.zeros(1 << 24, np.int32)
        for line in (ROOT / 'map/definition.csv').read_text(encoding='latin-1').splitlines():
            row = line.split(';')
            if len(row) > 4 and row[0].isdigit():
                state = province_state.get(int(row[0]), 0)
                value = state if state in self.herzlands else -1 if row[4] in ('sea', 'lake') else 0
                lookup[int(row[1]) << 16 | int(row[2]) << 8 | int(row[3])] = value
        pixels = np.asarray(Image.open(ROOT / 'map/provinces.bmp').convert('RGB')).astype(np.int32)
        states = lookup[pixels[..., 0] << 16 | pixels[..., 1] << 8 | pixels[..., 2]]
        rows, columns = np.where(states > 0)
        states = states[max(rows.min() - MARGIN, 0):rows.max() + MARGIN, max(columns.min() - MARGIN, 0):columns.max() + MARGIN]
        self.states = states.repeat(SCALE, 0).repeat(SCALE, 1)
        # Both sides of every border, diagonals included, so that a bucket fill cannot leak
        self.border = np.zeros(self.states.shape, bool)
        padded = np.pad(self.states, 1, mode='edge')
        for y in (0, 1, 2):
            for x in (0, 1, 2):
                near = padded[y:y + self.states.shape[0], x:x + self.states.shape[1]]
                self.border |= (near != self.states) & ((near > 0) | (self.states > 0))

    def draw(self, colours):
        """An image from a dictionary of state colours. Other Herzlands states are white."""
        palette = np.full((max(self.owner) + 2, 3), WHITE, np.uint8)
        palette[0], palette[-1] = OUTSIDE, SEA
        for state, colour in colours.items():
            palette[state] = colour
        image = palette[self.states]
        image[self.border] = BLACK
        return image

    def blank(self, tag):
        return self.draw({s: RED for s in self.cores[tag] & self.herzlands})

    def files(self):
        names = country_names()
        for tag in self.tags:
            for label in VARIANTS.get(tag, (names.get(tag, tag),)):
                yield tag, OUT / f'{tag} - {label}.png'


def export(world):
    OUT.mkdir(parents=True, exist_ok=True)
    written = 0
    for tag, path in world.files():
        if path.exists():
            print('kept', path.name)
            continue
        Image.fromarray(world.blank(tag)).save(path, optimize=True)
        written += 1
        outside = world.cores[tag] - world.herzlands
        if outside:
            print(f'{tag}: cores outside the Herzlands are not shown: {sorted(outside)}')
    owners = sorted({world.owner[s] for s in world.herzlands})
    rng = np.random.default_rng(7)
    colours = {t: tuple(int(v) for v in rng.integers(120, 245, 3)) for t in owners}
    image = Image.fromarray(world.draw({s: colours[world.owner[s]] for s in world.herzlands}))
    pen, font = ImageDraw.Draw(image), ImageFont.load_default(size=44)
    for tag in owners:
        rows, columns = np.where(np.isin(world.states, [s for s in world.herzlands if world.owner[s] == tag]))
        middle = np.argmin((rows - rows.mean()) ** 2 + (columns - columns.mean()) ** 2)
        pen.text((int(columns[middle]), int(rows[middle])), tag, fill=BLACK, font=font, anchor='mm', stroke_width=4, stroke_fill=WHITE)
    image.save(OUT / REFERENCE, optimize=True)
    print(f'{written} maps written, {len(world.herzlands)} states, size {image.size}, no cores: {world.without_cores}')


def painted(world, tag, path):
    """States painted on a map, and the painted share of those that are not fully painted."""
    image = np.asarray(Image.open(path).convert('RGB')).astype(np.int16)
    blank = world.blank(tag).astype(np.int16)
    if image.shape != blank.shape:
        raise SystemExit(f'{path.name}: size {image.shape[1::-1]} instead of {blank.shape[1::-1]}')
    inside = (world.states > 0) & ~world.border
    changed = inside & (np.abs(image - blank).max(2) > 24)
    size = max(world.owner) + 1
    total = np.bincount(world.states[inside], minlength=size)
    share = np.bincount(world.states[changed], minlength=size) / np.maximum(total, 1)
    claims = [int(s) for s in np.where(share > TOUCHED)[0] if s not in world.cores[tag]]
    return claims, {s: round(float(share[s]), 2) for s in claims if share[s] < WHOLE}


def read(world):
    for tag, path in world.files():
        if not path.exists():
            print(f'{path.name}: missing')
            continue
        claims, partial = painted(world, tag, path)
        print(f'{path.stem}: {len(claims)} claims {claims}' + (f', partly painted: {partial}' if partial else ''))


if __name__ == '__main__':
    commands = {'export': export, 'read': read}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        raise SystemExit(__doc__)
    commands[sys.argv[1]](Map())
