"""Check common/names: no placeholders, no nation twice, every nation on the map has a list.

Also checks that the species copies of silent_workhorse are not drawn at random.
Usage: python agent_tools/validate_names.py
"""
import collections
import glob
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VANILLA_LISTS = {'ALT', 'PAR', 'TUN'}  # these three use vanilla name lists


def clean(path):
    return re.sub(r'#.*', '', Path(path).read_text(encoding='utf-8-sig', errors='replace'))


def main():
    lists = collections.Counter()
    problems = []
    for path in glob.glob(str(ROOT / 'common/names/*.txt')):
        text = clean(path)
        if text.count('{') != text.count('}'):
            problems.append(f'unbalanced braces: {path}')
        if 'REPLACE_ME' in text:
            problems.append(f'placeholder names: {path}')
        lists.update(re.findall(r'^(\w{3})\s*=\s*\{', text, re.M))
    problems += [f'{tag} has {count} name lists' for tag, count in lists.items() if count > 1]
    owners = set()
    for path in glob.glob(str(ROOT / 'history/states/*.txt')):
        owners.update(re.findall(r'\bowner\s*=\s*(\w{3})\b', clean(path)))
    problems += [f'{tag} is on the map without a name list' for tag in sorted(owners - set(lists) - VANILLA_LISTS)]
    traits = clean(ROOT / 'common/country_leader/LOK_generic_traits.txt')
    for match in re.finditer(r'^\t(silent_workhorse_\w+) = \{(.*?)^\t\}', traits, re.M | re.S):
        if not re.search(r'random\s*=\s*no', match[2]):
            problems.append(f'{match[1]} can be drawn at random')
    print('\n'.join(problems) or f'Names OK: {len(lists)} lists, {len(owners)} nations on the map.')
    return bool(problems)


if __name__ == '__main__':
    raise SystemExit(main())
