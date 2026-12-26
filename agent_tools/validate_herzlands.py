"""Static checks for the Herzlands warlord types. Run: python agent_tools/validate_herzlands.py"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OWNER = 'lok_herzlands_effects.txt'
TYPES = 'uniter|regionalist'
RETIRED = re.compile(r'herzlands_warlord_(hegemon|independentist|stabilizer)')
WRITE = re.compile(rf'(set|clr|modify)_country_flag\s*=\s*(\{{\s*flag\s*=\s*)?herzlands_warlord_(?:{TYPES})\b')


def read(path):
    return path.read_text(encoding='utf-8-sig', errors='replace')


def code(text):
    return re.sub(r'#[^\r\n]*', '', text)


def block(text, name):
    start = re.search(rf'(?m)^[ \t]*{re.escape(name)}\s*=\s*\{{', text)
    assert start, f'{name} is missing'
    depth = 0
    for i in range(start.end() - 1, len(text)):
        depth += (text[i] == '{') - (text[i] == '}')
        if not depth:
            return text[start.start():i + 1]
    raise AssertionError(f'{name} is not closed')


def main():
    errors = []
    for folder in ('common', 'events', 'history', 'localisation/english'):
        for path in (ROOT / folder).rglob('*'):
            if path.suffix not in ('.txt', '.yml'):
                continue
            text = code(read(path))
            if RETIRED.search(text):
                errors.append(f'{path.relative_to(ROOT)}: retired warlord type {RETIRED.search(text)[0]}')
            if path.name != OWNER and WRITE.search(text):
                errors.append(f'{path.relative_to(ROOT)}: writes a type flag, use the effects in {OWNER}')

    cores = {}
    for path in (ROOT / 'history/states').glob('*.txt'):
        text = code(read(path))
        state = int(re.search(r'\bid\s*=\s*(\d+)', text)[1])
        for tag in re.findall(r'\badd_core_of\s*=\s*(\w+)', text):
            cores.setdefault(tag, set()).add(state)

    effects = code(read(ROOT / 'common/scripted_effects' / OWNER))
    claims = block(effects, 'lok_grant_herzlands_regionalist_claims')
    lists = {}
    for part in re.split(r'limit\s*=\s*\{\s*tag\s*=\s*', claims)[1:]:
        lists[part[:3]] = [int(s) for s in re.findall(r'\bstate\s*=\s*(\d+)', part)]
    for tag, states in lists.items():
        if len(states) != len(set(states)):
            errors.append(f'{tag}: a claimed state is listed twice')
    # Lists the user defined through starting cores. A map edit can make them stale.
    for tag, sources in {'CLE': ('TAI', 'PAW'), 'PAW': ('SIL',)}.items():
        wanted = set().union(*(cores[s] for s in sources))
        if set(lists.get(tag, ())) != wanted:
            errors.append(f'{tag}: claims differ from the starting cores of {" and ".join(sources)}: '
                          f'{sorted(set(lists.get(tag, ())) ^ wanted)}')

    waits = block(code(read(ROOT / 'common/scripted_triggers/lok_herzlands_triggers.txt')), 'lok_waits_for_herzlands_content')
    if set(re.findall(r'\btag\s*=\s*(\w+)', waits)) != {'AUR', 'TAI'}:
        errors.append('only AUR and TAI wait for their content instead of the five year event')
    for name in ('uniter', 'regionalist'):
        body = block(effects, f'lok_become_herzlands_{name}')
        other = 'regionalist' if name == 'uniter' else 'uniter'
        if f'clr_country_flag = herzlands_warlord_{other}' not in body:
            errors.append(f'lok_become_herzlands_{name} can leave two types on one country')

    for error in errors:
        print('ERROR:', error)
    print('Herzlands warlords:', f'{len(errors)} errors' if errors else 'OK')
    return bool(errors)


if __name__ == '__main__':
    raise SystemExit(main())
