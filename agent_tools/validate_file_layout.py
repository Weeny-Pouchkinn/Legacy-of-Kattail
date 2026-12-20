"""Verify canonical paths, ordered sections and symbol ownership."""
from pathlib import Path
import re
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'legacy_of_kattail_painter/painter_data'))
import file_layout as layout
from model import parse


def errors():
    names = layout.names_from((ROOT / layout.ATTRS['countries']).read_text('utf-8-sig'))
    registry = ROOT / 'legacy_of_kattail_painter/painter_data/state_name_lists.json'
    for filename in layout.CONFIG['vanilla_loc_stubs']:
        stub = ROOT / layout.LOC / filename
        if not stub.is_file():
            yield f'{filename}: missing vanilla localisation override'
        elif [line.strip() for line in stub.read_text('utf-8-sig').splitlines()
              if line.strip() and not line.lstrip().startswith('#')] != ['l_english:']:
            yield f'{filename}: vanilla override should contain only the language header and comments'
    paired = {}
    for item in json.loads(registry.read_text('utf-8-sig'))['lists']:
        suffix = item['id']
        for path, prefix in zip(layout.name_paths(suffix), ('STATE_', 'VICTORY_POINTS_')):
            if path in paired:
                yield f'{path}: duplicate geography folder'
            paired[path] = re.compile(prefix + r'\d+_' + suffix)
            if not (ROOT / path).is_file():
                yield f'{path}: missing alternate name file'
    seen = {}
    for folder in ('common/characters', 'localisation/english', 'interface'):
        for p in sorted((ROOT / folder).rglob('*')):
            if not p.is_file() or p.suffix not in ('.txt', '.gfx', '.gui', '.yml'):
                continue
            path = p.relative_to(ROOT).as_posix()
            if error := layout.problem(path):
                yield f'{path}: {error}'
                continue
            if path.startswith(layout.LOC) and p.suffix == '.yml':
                for i, line in enumerate(p.read_text('utf-8-sig').splitlines(), 1):
                    if line.strip() and not line.lstrip().startswith('#') and not layout.KEY.match(line):
                        yield f'{path}:{i}: expected a localisation key or comment'
            if path.startswith(layout.LOC + 'geography/') and path.count('/') > 3:
                if path not in paired:
                    yield f'{path}: unregistered alternate name file'
                else:
                    for line in p.read_text('utf-8-sig').splitlines()[1:]:
                        m = layout.KEY.match(line)
                        if m and not paired[path].fullmatch(m[1]):
                            yield f'{path}: misplaced key {m[1]}'
            national = path in layout.ATTRS.values() or path == layout.GLOBAL_TRAITS
            country = path.startswith(layout.LOC + 'countries/')
            character = folder == 'common/characters'
            if not (national or country or character or path in layout.SORTED_GFX):
                continue
            text = p.read_text('utf-8-sig')
            order = layout.ordered_loc if p.suffix == '.yml' else layout.ordered_script
            if order(text, path, names) != text:
                yield f'{path}: check country headers and alphabetical order'
            if character:
                for root in parse(text):
                    for node in root.children:
                        if node.key in seen:
                            yield f'{path}: duplicate {node.key} in {seen[node.key]}'
                        seen[node.key] = path
            if country:
                for line in text.splitlines():
                    m = layout.KEY.match(line)
                    if m and re.search(r'_(?:DEF|ADJ|def|adj|party|party_long)$', m[1]):
                        yield f'{path}: check national attribute {m[1]}'


def main():
    issues = list(errors())
    for issue in issues:
        print(issue)
    print(f'File layout: {len(issues)} issues')
    return int(bool(issues))


if __name__ == '__main__':
    sys.exit(main())
