"""Shared file ownership for Painter and the repository checks."""
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
CONFIG = json.loads((ROOT / 'agent_configuration/file_layout.json').read_text(encoding='utf8'))
SPRITES = CONFIG['sprites']
LOC = 'localisation/english/'


def tag_of(key):
    tag = key.split('_', 1)[0]
    return tag if re.fullmatch('[A-Z0-9]{3}', tag) and tag != 'LOK' else ''


def characters(tag):
    if tag and not tag_of(tag) == tag:
        raise ValueError('Invalid home tag: ' + tag)
    return 'common/characters/' + (tag or 'LOK_shared') + '.txt'


def country_loc(tag):
    if not tag or tag_of(tag) != tag:
        raise ValueError('Invalid country tag: ' + tag)
    return LOC + 'countries/' + tag + '_l_english.yml'


def insert(text, section, line):
    """Append inside a section without reordering authored text."""
    nl = '\r\n' if '\r\n' in text else '\n'
    text = text or 'l_english:' + nl
    if not text.endswith('\n'):
        text += nl
    heading = ' # === ' + section + ' ==='
    headers = list(re.finditer(r'(?m)^ # === .+? ===(?=\r?$)', text))
    for i, match in enumerate(headers):
        if match[0] == heading:
            pos = headers[i + 1].start() if i + 1 < len(headers) else len(text)
            return text[:pos] + line + nl + text[pos:]
    return text + nl + heading + nl + line + nl


NAME_FOLDERS = {"KTZ": "katzen", "ROQ": "roqualian", "KUS": "estalai", "BASILISK": "basilisk"}


def name_paths(suffix):
    """Folder IDs stay stable when a display label is edited."""
    if not re.fullmatch(r"[A-Z][A-Z0-9_]*", suffix):
        raise ValueError("Invalid name list suffix")
    folder = NAME_FOLDERS.get(suffix, suffix.lower())
    return tuple(f"{LOC}geography/{folder}/LOK_{folder}_{kind}_l_english.yml"
                 for kind in ("state_names", "victory_points"))


def problem(path):
    if path.startswith('common/characters/') and not re.fullmatch(r'common/characters/(?:[A-Z0-9]{3}|LOK_shared)\.txt', path):
        return 'use common/characters/TAG.txt'
    if path.startswith(LOC) and path.endswith('.yml'):
        rel = path[len(LOC):]
        if rel in CONFIG["vanilla_loc_stubs"]:
            return
        if rel.startswith('replace/') or rel == 'misc_and_generated/LOK_name_list_MACHINE_l_english.yml' or path in ATTRS.values():
            return
        if re.fullmatch(r'geography/([a-z][a-z0-9_]*)/LOK_\1_(state_names|victory_points)_l_english\.yml', rel):
            return
        if not re.fullmatch(r'(?:countries/[A-Z0-9]{3}|(?:global|geography|misc_and_generated)/LOK_[a-z0-9_]+)_l_english\.yml', rel):
            return 'use countries/TAG or global/LOK_mechanic'
    if path.startswith('interface/') and path.endswith(('.gui', '.gfx')):
        if path not in CONFIG['exceptions'] and not re.fullmatch(r'interface/LOK_[a-z0-9_]+\.(?:gfx|gui)', path):
            return 'use a registered sprite file or LOK_feature interface'

GLOBAL_TRAITS = LOC + 'global/LOK_traits_l_english.yml'
ATTR = LOC + 'national_attributes/'
ATTRS = {kind: ATTR + 'LOK_' + kind + '_l_english.yml'
         for kind in ('countries', 'characters', 'parties', 'character_traits')}
KEY = re.compile(r'^[ \t]*([^\s#:]+):')
HEADER = re.compile(r'^[ \t]*# ?(?:[A-Z0-9_]{3,}|Shared) - .+$')
SECTION = re.compile(r'^ # === (.+?) ===$')


def names_from(text):
    names = dict(re.findall(r'(?m)^[ \t]*([A-Z0-9]{3}):\d*\s*"([^"]*)"', text))
    names = {k: re.sub(r'[§\x15].', '', v) for k, v in names.items() if v}
    for tag, name in CONFIG['names'].items():
        names.setdefault(tag, name)
    for key in (*CONFIG["cosmetics"], *CONFIG["shared_cosmetics"]):
        m = re.search(r'(?m)^[ \t]*' + re.escape(key) + r':\d*\s*"([^"]+)"', text)
        if m:
            names[key] = m[1]
    return names


def title(tag, names):
    return tag + ' - ' + names.get(tag, 'Unassigned') if tag else 'Shared - General'


def ordered_loc(text, path, names):
    """Sort whole rows. Carry standalone comments with the following entry."""
    national = path in ATTRS.values() or path == GLOBAL_TRAITS
    country = path.startswith(LOC + 'countries/')
    if not national and not country:
        return text
    lines = text.splitlines()
    if not lines or lines[0].strip() != 'l_english:':
        return text
    output = [lines[0]]
    if country:
        output.append(' # ' + title(Path(path).name[:3], names))
    rows, notes, heading = [], [], ''

    def flush():
        if heading:
            output.extend(['', heading])
        previous = None
        for key, comments, line in sorted(rows, key=lambda x: (x[0].casefold(), x[0])):
            group = tag_of(key) or next((base for base in names if len(base) > 3 and (key == base or key.startswith(base + '_'))), '')
            if national and group != previous:
                output.extend(['', ' # ' + title(group, names)])
            previous = group
            output.extend(comments)
            output.append(line)
        output.extend(notes)
        rows.clear()
        notes.clear()

    for line in lines[1:]:
        if not line.strip() or HEADER.match(line) or re.fullmatch(r'\s*#\s*[A-Z0-9]{3}\s*', line):
            continue
        if national and re.fullmatch(
                r'\s*#(?:#+|##\s*[^#:]+?\s*###|\s*~+\s*#|\s*The Abyss Lies Below Here, Tread With Caution\s*#|\s*Leaders, Advisors)\s*',
                line, re.I):
            continue
        if SECTION.match(line):
            flush()
            heading = line
        elif match := KEY.match(line):
            rows.append((match[1], notes.copy(), ' ' + line.lstrip(' \t')))
            notes.clear()
        else:
            notes.append(' ' + line.lstrip(' \t') if line.lstrip().startswith('#') else line)
    flush()
    nl = '\r\n' if '\r\n' in text else '\n'
    return nl.join(output) + nl


def ordered_script(text, path, names):
    """Sort whole definitions, never their internal fields or duplicate precedence."""
    from model import parse
    character = path.startswith('common/characters/')
    if not character and path not in SORTED_GFX:
        return text
    roots = parse(text)
    if len(roots) != 1 or roots[0].children is None:
        return text
    root = roots[0]
    cursor = root.value_start + 1
    head = text[:cursor].rstrip()
    if character:
        head = '\n'.join(l for l in head.splitlines() if not HEADER.match(l))
        head = '# ' + title(tag_of(Path(path).stem), names) + '\n' + head
    rows = []
    for node in root.children:
        prefix = text[cursor:node.start]
        comments = [l for l in prefix.splitlines() if l.strip() and not HEADER.match(l)]
        raw = text[node.start:node.end]
        key = node.key
        if not character:
            match = re.search(r'(?i)\bname\s*=\s*"?([^\s"]+)', raw)
            if not match:
                return text
            key = match[1]
        tag = next((t for t in key.split('_') if t in names and t != 'LOK'), '') if not character else ''
        cursor = node.end
        comment = re.match(r'[ \t]*#[^\r\n]*', text[cursor:cursor + 2048])
        if comment:
            raw += comment[0]
            cursor += len(comment[0])
        rows.append((tag, key.casefold(), comments, raw))
    output = [head]
    previous = None
    for tag, _, comments, raw in sorted(rows, key=lambda r: r[:2]):
        if not character and tag != previous:
            output.extend(['', '\t# ' + title(tag, names)])
        previous = tag
        output.extend(comments)
        output.append('\t' + raw)
    tail = text[cursor:root.end - 1].strip()
    if tail:
        output.append(tail)
    output.append(text[root.end - 1:].rstrip())
    result = '\n'.join(output).replace('\r\n', '\n') + '\n'
    return result.replace('\n', '\r\n') if '\r\n' in text else result


SORTED_GFX = {v for k, v in SPRITES.items() if k not in ('portrait', 'generic')}


def prepare(docs):
    """Called after normal script formatting and before disk writes."""
    paths = [p for p in docs.changed if p == GLOBAL_TRAITS or p in ATTRS.values() or p.startswith(
        ('common/characters/', LOC + 'countries/')) or p in SORTED_GFX]
    if not paths:
        return
    names = names_from(docs.text(ATTRS['countries']))
    if ATTRS['countries'] in paths:
        before = names_from(docs.originals[ATTRS['countries']])
        renamed = {tag for tag in names.keys() | before.keys() if names.get(tag) != before.get(tag)}
        if renamed:
            candidates = set(ATTRS.values()) | SORTED_GFX | {GLOBAL_TRAITS, SPRITES['portrait']}
            for tag in renamed:
                if tag_of(tag) == tag:
                    candidates.update((characters(tag), country_loc(tag)))
            pattern = re.compile(r'(?m)^([ \t]*# ?)([A-Z0-9_]+) - [^\r\n]*')
            for path in sorted(candidates):
                if path in paths or not (docs.root / path).is_file():
                    continue
                text = docs.text(path)
                updated = pattern.sub(lambda m: m[1] + title(m[2], names)
                                      if m[2] in renamed else m[0], text)
                if updated != text:
                    docs.replace(path, updated)
    for path in paths:
        if docs.drafts.get(path) is None:
            continue
        text = docs.text(path)
        order = ordered_loc if path.endswith('.yml') else ordered_script
        docs.replace(path, order(text, path, names))
