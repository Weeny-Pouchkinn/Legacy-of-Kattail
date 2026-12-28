"""Check that every ground and air unit has the counter sprites the engine looks up.

The engine builds sprite names from unit IDs: GFX_unit_<id>_icon_medium (large
counter), _icon_medium_white (map) and _icon_small. Wings in naval battles use
GFX_navalcombat_air_icon_<equipment> and GFX_navalcombat_air_small_icon_<equipment>.
Gaps vanilla has for the same unit are ignored. Ships are not checked.
"""
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
GAME = Path('C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV')
# Units nothing unlocks. Remove an entry when the unit becomes available.
UNUSED = {'space_infantry'}
NAVAL_AIR_TYPES = {'fighter', 'heavy_fighter', 'cas', 'naval_bomber', 'tactical_bomber',
                   'strategic_bomber', 'interceptor', 'suicide', 'maritime_patrol_plane'}


def files(roots, sub, pattern):
    """Later roots replace files of the same relative path."""
    found = {}
    for root in roots:
        for p in (root / sub).glob(pattern):
            found[p.relative_to(root).as_posix().lower()] = p
    return [found[k] for k in sorted(found)]


def read(p):
    return re.sub(r'#[^\n]*', '', p.read_text('utf-8-sig', errors='replace'))


def units(roots):
    out = {}
    for p in files(roots, 'common/units', '*.txt'):
        text = read(p)
        head = re.search(r'sub_units\s*=\s*\{', text)
        if not head:
            continue
        depth, name, start = 1, None, 0
        for m in re.compile(r'(?:([\w.\-]+)\s*=\s*)?\{|\}').finditer(text, head.end()):
            if m.group() == '}':
                depth -= 1
                if depth == 1 and name:
                    out[name] = (p.name == 'air.txt', text[start:m.end()])
                if depth == 0:
                    break
            else:
                if depth == 1:
                    name, start = m.group(1), m.start()
                depth += 1
    return out


def sprites(roots):
    out = {}
    for p in files(roots, 'interface', '**/*.gfx'):
        for block in re.findall(r'\{([^{}]*)', read(p)):
            name = re.search(r'\bname\s*=\s*"?([^\s"]+)', block, re.I)
            tex = re.search(r'\btexturefile\s*=\s*(?:"([^"]*)"|(\S+))', block, re.I)
            if name and tex:
                out[name[1]] = re.sub(r'[\\/]+', '/', tex[1] or tex[2])
    return out


def wanted(unit, air, body):
    if re.search(r'map_icon_category\s*=\s*ship', body):
        return
    base = f'GFX_unit_{unit}_icon_'
    yield base + 'small'
    if not air:
        yield base + 'medium'
        # The map counter shows a line battalion, so vanilla support companies lack it.
        if not re.search(r'\bgroup\s*=\s*support\b', body):
            yield base + 'medium_white'
        return
    kind = re.search(r'\btype\s*=\s*(\w+)', body)
    need = re.search(r'\bneed\s*=\s*\{\s*(\w+)', body)
    if kind and need and kind[1] in NAVAL_AIR_TYPES:
        yield 'GFX_navalcombat_air_icon_' + need[1]
        yield 'GFX_navalcombat_air_small_icon_' + need[1]


def errors():
    vanilla = [GAME, *GAME.glob('dlc/*'), *GAME.glob('integrated_dlc/*')]
    roots = vanilla + [ROOT]
    known, base_units, base = sprites(roots), units(vanilla), sprites(vanilla)
    for unit, (air, body) in sorted(units(roots).items()):
        if unit in UNUSED:
            continue
        for name in wanted(unit, air, body):
            if name not in known:
                if unit not in base_units or name in base:
                    yield f'{unit}: missing sprite {name}'
            elif not any((r / known[name]).is_file() for r in roots):
                yield f'{unit}: {name} points to missing texture {known[name]}'


if __name__ == '__main__':
    if not GAME.is_dir():
        sys.exit(f'game install not found: {GAME}')
    found = list(errors())
    print('\n'.join(found) or 'Unit icons OK')
    sys.exit(bool(found))
