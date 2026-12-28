"""Focus tree prototypes: plans for an agent to implement. Never writes mod files.

A prototype is a JSON file in painter_data/focus_prototypes. Focuses are stored under an
internal key: the script ID for imported focuses, "+1", "+2"... for planned ones. Links use
these keys, so changing the ID of a planned focus never breaks a link. "base" holds the
values an imported focus had in the real tree and is None for planned focuses.
"""
from collections import Counter
from contextlib import contextmanager
from datetime import date
import copy
import hashlib
import json
from pathlib import Path
import re
import unicodedata

from character_model import LOC, unescape
from focus_tree_model import Graph, trees
from model import parse, read_text, scalar, value
from source_io import atomic_bytes

HERE = Path(__file__).resolve().parent
STORE = HERE / 'focus_prototypes'
TREES = 'common/national_focus'
VERSION = 1
UNCHANGED = 'Effects unchanged'
DAYS_PER_COST = 7
DEFAULT_COST = '10'     # what the game uses when a focus has no cost
SCALARS = ('icon', 'title', 'desc', 'days', 'effects')
LINKS = ('all', 'any', 'exclusive')
KINDS = {'all': 'mandatory prerequisite', 'any': 'optional prerequisite', 'exclusive': 'mutually exclusive focus'}
HISTORY = 200


# ---- reading the mod (disk only, so a prototype shows what an agent will see) ----

def disk_localisations(root):
    """Every English key on disk. The replace folder wins."""
    out = {}
    folder = Path(root) / 'localisation/english'
    for path in sorted(folder.rglob('*.yml'), key=lambda p: ('replace' in p.parts, str(p))):
        for line in read_text(path).splitlines():
            if match := LOC.match(line):
                out[match[1]] = unescape(match[3])
    return out


def tree_list(root):
    """[(path, index in file, tree ID, focus count)] for every tree that has focuses.

    A file that cannot be parsed is listed with an empty tree ID, so it does not vanish.
    """
    out = []
    for path in sorted((Path(root) / TREES).glob('*.txt')):
        text = read_text(path)
        try:
            found = trees(text)
        except ValueError:
            out.append((TREES + '/' + path.name, 0, '', 0))
            continue
        for i, node in enumerate(found):
            count = sum(n.key.lower() == 'focus' and n.children is not None for n in node.children)
            if count:
                out.append((TREES + '/' + path.name, i, scalar(text, node.children, 'id'), count))
    return out


def focus_ids(root):
    ids = set()
    for path in (Path(root) / TREES).glob('*.txt'):
        text = read_text(path)
        try:
            nodes = parse(text)
        except ValueError:
            continue                # tree_list reports the file
        for top in nodes:
            for node in [top, *(top.children or [])]:
                if node.children and node.key.lower() in ('focus', 'shared_focus', 'joint_focus'):
                    ids.update(value(text, n).strip('"') for n in node.children if n.key.lower() == 'id')
    return ids


def load_tree(root, path, tree):
    """The Graph of one tree, found by ID because its order in the file may change."""
    file = Path(root) / path
    if file.is_file():
        text = read_text(file)
        for i, node in enumerate(trees(text)):
            if scalar(text, node.children, 'id') == tree:
                return Graph(text, i)
    raise ValueError(f'Tree {tree} not found in {path}')


def fingerprint(graph):
    return hashlib.sha1(' '.join(value(graph.text, graph.tree).split()).encode()).hexdigest()[:12]


# ---- links ----

def normal_links(groups):
    """Script groups to (mandatory, optional groups)."""
    groups = [list(dict.fromkeys(g)) for g in groups if g]
    return list(dict.fromkeys(g[0] for g in groups if len(g) == 1)), [g for g in groups if len(g) > 1]


def link_key(focus):
    """Order-free form: an optional group of one equals a mandatory prerequisite."""
    return (frozenset([frozenset([k]) for k in focus['all']] + [frozenset(g) for g in focus['any'] if g]),
            frozenset(focus['exclusive']))


def days_text(cost):
    try:
        return f'{float(cost) * DAYS_PER_COST:g}'
    except ValueError:
        return cost         # a script constant


def cost_text(days):
    return f'{float(days) / DAYS_PER_COST:.6g}'


def valid_days(days):
    try:
        return 0 < float(days) < 100000
    except ValueError:
        return False


def import_focus(graph, k, loc):
    get = graph.get
    mandatory, optional = normal_links(graph.links(k))
    keys = Counter(n.key for n in graph.nodes[k].children)
    x, y = graph.pos[k]
    title_key, desc_key = get(k, 'text', k), get(k, 'desc', k + '_desc')
    base = dict(x=x, y=y, all=mandatory, any=optional,
                exclusive=list(dict.fromkeys(e for g in graph.links(k, 'mutually_exclusive') for e in g)),
                icon=get(k, 'icon'), title=loc.get(title_key, ''), desc=loc.get(desc_key, ''),
                days=days_text(get(k, 'cost', DEFAULT_COST)), effects=UNCHANGED,
                title_key=title_key, desc_key=desc_key,
                anchor=get(k, 'relative_position_id'), sx=int(get(k, 'x', '0')), sy=int(get(k, 'y', '0')),
                branch=' '.join(' '.join(value(graph.text, n).split()) for n in graph.nodes[k].children
                                if n.key == 'allow_branch'),
                keep=[key for key in ('allow_branch', 'offset') if keys[key]] + (['several icons'] if keys['icon'] > 1 else []))
    focus = {f: copy.deepcopy(base[f]) for f in ('x', 'y', *LINKS, *SCALARS)}
    return dict(focus, id=k, auto_id=False, icon_note='', removed=False, base=base)


def slug(text):
    text = unicodedata.normalize('NFKD', re.sub('§.', '', text))
    text = ''.join(c for c in text if not unicodedata.combining(c)).lower().replace("'", '')
    return re.sub('[^a-z0-9]+', '_', text).strip('_') or 'new_focus'


def check_name(name):
    name = name.strip()
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_ -]{0,60}', name):
        raise ValueError('Use letters, digits, spaces, - and _ in the prototype name')
    return name


def names(folder=None):
    return sorted((p.stem for p in Path(folder or STORE).glob('*.json')), key=str.casefold)


class Prototype:
    def __init__(self, data, saved=False):
        if data.get('version', 0) > VERSION:
            raise ValueError('This prototype was saved by a newer Painter')
        self.data = data
        self.known = set()          # focus IDs of the mod, set by the caller
        self.past, self.future = [], []
        self.saved = self.dump() if saved else None

    # ---- creation and files ----
    @classmethod
    def blank(cls, name, tag, tree=''):
        tag = tag.strip()
        if not re.fullmatch('[A-Za-z0-9_]+', tag):
            raise ValueError('Enter a country tag or ID prefix')
        return cls(dict(version=VERSION, name=check_name(name), prefix=tag, tree=tree.strip() or tag + '_TREE',
                        path=f'{TREES}/{tag}.txt', imported=False, fingerprint='', notes='', focuses={}))

    @classmethod
    def from_tree(cls, name, root, path, tree, loc):
        graph = load_tree(root, path, tree)
        prefixes = Counter(k.split('_')[0] for k in graph.nodes)
        prefix = prefixes.most_common(1)[0][0] if prefixes else Path(path).stem
        return cls(dict(version=VERSION, name=check_name(name), prefix=prefix, tree=tree, path=path, imported=True,
                        fingerprint=fingerprint(graph), notes='',
                        focuses={k: import_focus(graph, k, loc) for k in graph.nodes}))

    @classmethod
    def load(cls, name, folder=None):
        return cls(json.loads((Path(folder or STORE) / (check_name(name) + '.json')).read_text(encoding='utf-8')), True)

    def dump(self):
        return json.dumps(self.data, ensure_ascii=False, indent=1)

    @property
    def dirty(self):
        return self.dump() != self.saved

    def save(self, name=None, folder=None):
        old = self.data['name']
        folder = Path(folder or STORE)
        self.data['name'] = check_name(name or old)
        try:
            folder.mkdir(parents=True, exist_ok=True)
            path = folder / (self.data['name'] + '.json')
            atomic_bytes(path, self.dump().encode('utf-8'))
        except OSError:
            self.data['name'] = old
            raise
        self.saved = self.dump()
        return path

    # ---- history ----
    @contextmanager
    def step(self):
        """One undo entry. An exception restores the state before the step."""
        before = self.dump()
        try:
            yield
        except Exception:
            self.data = json.loads(before)
            raise
        if self.dump() != before:
            self.past.append(before)
            del self.past[:-HISTORY]
            self.future.clear()

    def _travel(self, source, target):
        if source:
            name = self.data['name']
            target.append(self.dump())
            self.data = json.loads(source.pop())
            self.data['name'] = name        # Save as is not part of the history

    def undo(self):
        self._travel(self.past, self.future)

    def redo(self):
        self._travel(self.future, self.past)

    # ---- queries ----
    @property
    def focuses(self):
        return self.data['focuses']

    def id(self, k):
        return self.focuses[k]['id'] if k in self.focuses else k

    def live(self, k):
        """False only for focuses this prototype removes. Unknown keys are outside this tree."""
        return not (k in self.focuses and self.focuses[k]['removed'])

    def parents(self, k):
        f = self.focuses[k]
        return list(dict.fromkeys(f['all'] + [p for g in f['any'] for p in g]))

    def effective(self, k):
        """The focus with links to removed focuses dropped."""
        f = dict(self.focuses[k])
        f['all'], f['any'] = normal_links([[p] for p in f['all'] if self.live(p)]
                                          + [[p for p in g if self.live(p)] for g in f['any']])
        f['exclusive'] = [e for e in f['exclusive'] if self.live(e)]
        return f

    def children(self, keys):
        """The keys and all their descendants."""
        found = set(keys)
        while more := {k for k in self.focuses if k not in found and found.intersection(self.parents(k))}:
            found |= more
        return found

    def changes(self, k):
        """Changed fields of an imported focus: position, links, exclusive and SCALARS."""
        f, base = self.effective(k), self.focuses[k]['base']
        if base is None:
            return []
        out = ['position'] if (f['x'], f['y']) != (base['x'], base['y']) else []
        now, was = link_key(f), link_key(base)
        out += ['links'] if now[0] != was[0] else []
        out += ['exclusive'] if now[1] != was[1] else []
        out += [s for s in SCALARS if f[s] != base[s]]
        return out + (['icon'] if f['icon_note'].strip() and 'icon' not in out else [])

    def state(self, k):
        f = self.focuses[k]
        if f['removed']:
            return 'removed'
        if f['base'] is None:
            return 'new'
        changes = self.changes(k)
        return 'same' if not changes else 'moved' if changes == ['position'] else 'changed'

    def counts(self):
        return Counter(map(self.state, self.focuses))

    # ---- edits (wrap in step) ----
    def free_id(self, title, own=None):
        taken = self.known | {f['id'] for k, f in self.focuses.items() if k != own}
        name = base = self.data['prefix'] + '_' + slug(title)
        i = 2
        while name in taken:
            name, i = f'{base}_{i}', i + 1
        return name

    def add(self, x, y, parent=None, like=None):
        k = '+' + str(max((int(k[1:]) for k in self.focuses if re.fullmatch(r'\+\d+', k)), default=0) + 1)
        f = dict(id='', auto_id=True, x=x, y=y, all=[], any=[], exclusive=[], icon='', icon_note='', title='',
                 desc='', days='35', effects='', removed=False, base=None)
        if like:
            f.update({s: copy.deepcopy(self.focuses[like][s]) for s in ('all', 'any', 'icon', 'icon_note', 'title', 'desc', 'days')})
            if self.focuses[like]['effects'] != UNCHANGED:
                f['effects'] = self.focuses[like]['effects']
        if parent:
            f['all'] = [parent]
        f['id'] = self.free_id(f['title'])
        self.focuses[k] = f
        return k

    def free_cell(self, x, y):
        """Nearest free cell on the same row, two columns at a time."""
        used = {(f['x'], f['y']) for f in self.focuses.values()}
        near = {(a, b) for a, b in used if b == y}
        for d in range(0, 400, 2):
            for a in (x + d, x - d):
                if not near.intersection({(a - 1, y), (a, y), (a + 1, y)}):
                    return a, y
        raise ValueError('No free space')

    def edit(self, k, **fields):
        f = self.focuses[k]
        if 'id' in fields and fields['id'] != f['id']:
            if f['base'] is not None:
                raise ValueError('Existing focuses keep their ID')
            self.check_id(fields['id'], k)
            f['auto_id'] = False
        f.update(fields)
        if f['auto_id'] and 'title' in fields:
            f['id'] = self.free_id(f['title'], k)

    def check_id(self, name, own=None):
        if not re.fullmatch('[A-Za-z0-9_]+', name):
            raise ValueError('Focus IDs use letters, digits and _: ' + (name or '(empty)'))
        if name in self.known or any(f['id'] == name for k, f in self.focuses.items() if k != own):
            raise ValueError('Focus ID already used: ' + name)

    def move(self, keys, dx, dy):
        for k in keys:
            self.focuses[k]['x'] += dx
            self.focuses[k]['y'] += dy

    def blocked(self, kind, k, other):
        """Why `other` cannot be linked to `k`, or an empty string."""
        if k == other:
            return 'A focus cannot link to itself'
        if not self.live(other):
            return 'That focus is removed'
        f = self.focuses[k]
        if kind == 'exclusive':
            return 'Already mutually exclusive' if other in f['exclusive'] and k in self.focuses[other]['exclusive'] else ''
        if other in (f['all'] if kind == 'all' else [p for g in f['any'] for p in g]):
            return 'Already linked that way'
        if other in self.children([k]):
            return 'That would make a prerequisite cycle'
        return ''

    def linked(self, kind, k):
        f = self.focuses[k]
        if kind == 'any':
            return {p for g in f['any'] for p in g}
        if kind == 'exclusive':
            return set(f['exclusive']) | {o for o, g in self.focuses.items() if k in g['exclusive']}
        return set(f['all'])

    def link(self, kind, k, other):
        if reason := self.blocked(kind, k, other):
            raise ValueError(reason)
        f = self.focuses[k]
        if kind == 'exclusive':
            for a, b in ((k, other), (other, k)):
                if b not in self.focuses[a]['exclusive']:
                    self.focuses[a]['exclusive'].append(b)
        elif kind == 'all':
            self.unlink('any', k, other)
            f['all'].append(other)
        else:
            self.unlink('all', k, other)
            if f['any']:
                f['any'][-1].append(other)
            else:
                f['any'].append([other])

    def unlink(self, kind, k, other):
        f = self.focuses[k]
        if kind == 'exclusive':
            f['exclusive'] = [e for e in f['exclusive'] if e != other]
            if other in self.focuses:
                g = self.focuses[other]
                g['exclusive'] = [e for e in g['exclusive'] if e != k]
        elif kind == 'all':
            f['all'] = [p for p in f['all'] if p != other]
        else:
            f['any'] = [g for g in ([p for p in g if p != other] for g in f['any']) if g]

    def remove(self, keys):
        """Imported focuses stay as ghosts. Planned ones disappear with their links."""
        for k in keys:
            if self.focuses[k]['base'] is not None:
                self.focuses[k]['removed'] = True
                continue
            for other in self.focuses:
                for kind in ('all', 'any'):
                    self.unlink(kind, other, k)
            self.unlink_all_exclusive(k)
            del self.focuses[k]

    def unlink_all_exclusive(self, k):
        for other in self.linked('exclusive', k):
            self.unlink('exclusive', k, other)

    def reset(self, k):
        f = self.focuses[k]
        if f['base'] is None:
            raise ValueError('Only existing focuses have original values')
        for other in self.linked('exclusive', k) - set(f['base']['exclusive']):
            self.unlink('exclusive', k, other)
        for s in ('x', 'y', *LINKS, *SCALARS):
            f[s] = copy.deepcopy(f['base'][s])
        for other in f['exclusive']:        # the other half of a pair this prototype had broken
            g = self.focuses.get(other)
            if g and g['base'] and k in g['base']['exclusive'] and k not in g['exclusive']:
                g['exclusive'].append(k)
        f.update(icon_note='', removed=False)

    # ---- following the real tree ----
    def rename_key(self, old, new):
        self.data['focuses'] = {new if k == old else k: f for k, f in self.focuses.items()}
        for f in self.focuses.values():
            f['all'] = [new if p == old else p for p in f['all']]
            f['any'] = [[new if p == old else p for p in g] for g in f['any']]
            f['exclusive'] = [new if p == old else p for p in f['exclusive']]

    def update_from(self, graph, loc):
        """Take over source changes to fields the user has not edited. Returns notes to show."""
        notes = []
        for k in graph.nodes:
            fresh = import_focus(graph, k, loc)
            planned = next((key for key, f in self.focuses.items() if f['base'] is None and f['id'] == k), None)
            if planned:
                if planned != k:
                    self.rename_key(planned, k)
                f = self.focuses[k]
                f['base'], f['auto_id'] = fresh['base'], False
                notes.append(f'{k}: now exists in the tree. Your text was kept, so set the effects to '
                             f'"{UNCHANGED}" if it is finished.')
                continue
            if k not in self.focuses:
                self.focuses[k] = fresh
                notes.append(f'{k}: added from the tree')
                continue
            f, new = self.focuses[k], fresh['base']
            old = f['base']
            for fields in (('x', 'y'), ('all', 'any'), ('exclusive',), *((s,) for s in SCALARS)):
                if [old[s] for s in fields] == [new[s] for s in fields]:
                    continue
                if [f[s] for s in fields] == [old[s] for s in fields]:
                    f.update({s: copy.deepcopy(new[s]) for s in fields})
                elif [f[s] for s in fields] != [new[s] for s in fields]:
                    notes.append(f'{k}: {" and ".join(fields)} changed in the tree too. Your version was kept.')
            f['base'] = new
        for k in [k for k, f in self.focuses.items() if f['base'] is not None and k not in graph.nodes]:
            if self.focuses[k]['removed']:
                self.focuses[k]['base'] = None
                self.remove([k])
                notes.append(f'{k}: removed from the tree, as planned')
            else:
                self.focuses[k]['base'] = None
                notes.append(f'{k}: no longer in the tree. Kept here as a new focus.')
        self.data.update(fingerprint=fingerprint(graph), imported=True)
        return notes

    # ---- script positions ----
    def script_positions(self):
        """{key: (anchor key or '', x, y)} as they must be written in the script.

        A focus keeps its anchor while that exists. Otherwise it takes the nearest
        prerequisite, like Graph.layout, or absolute coordinates.
        """
        keys = [k for k in self.focuses if self.live(k)]
        anchors, open_keys = {}, []
        for k in keys:
            base = self.focuses[k]['base']
            if base is not None and (not base['anchor'] or base['anchor'] in keys):
                anchors[k] = base['anchor']
            else:
                open_keys.append(k)

        def leads_to(start, target):
            seen = set()
            while start and start not in seen:
                if start == target:
                    return True
                seen.add(start)
                start = anchors.get(start, '')
            return False
        for k in open_keys:
            f = self.focuses[k]

            def distance(p):
                g = self.focuses[p]
                return (96 * (f['x'] - g['x'])) ** 2 + (130 * (f['y'] - g['y'])) ** 2, g['x']
            choices = [p for p in self.parents(k) if p in self.focuses and self.live(p) and not leads_to(p, k)]
            anchors[k] = min(choices, key=distance, default='')
        out = {}
        for k in keys:
            f, a = self.focuses[k], self.focuses.get(anchors[k], {'x': 0, 'y': 0})
            out[k] = anchors[k], f['x'] - a['x'], f['y'] - a['y']
        return out

    def ordered(self, keys):
        """Parents before children, then top to bottom and left to right."""
        keys, out = set(keys), []
        rank = {k: i for i, k in enumerate(sorted(
            keys, key=lambda k: (self.focuses[k]['y'], self.focuses[k]['x'], self.focuses[k]['id'])))}
        done = set()

        def visit(k):
            if k in done:
                return
            done.add(k)
            for p in sorted(set(self.parents(k)) & keys, key=rank.get):
                visit(p)
            out.append(k)
        for k in rank:
            visit(k)
        return out

    # ---- validation ----
    def problems(self, references=None):
        """(errors that block the export, open points for the user or agent).

        references(ID) returns the mod files outside this tree that mention an ID.
        """
        errors, points = [], []
        live = [k for k in self.ordered(self.focuses) if self.live(k)]
        ids = Counter(self.id(k) for k in live)
        errors += [f'Duplicate focus ID: {name}' for name, n in ids.items() if n > 1]
        cells = {}
        for k in live:
            f, name = self.effective(k), self.id(k)
            raw, base = self.focuses[k], f['base']
            cells.setdefault((f['x'], f['y'], base['branch'] if base else ''), []).append(k)
            if base is None and (not re.fullmatch('[A-Za-z0-9_]+', name) or name in self.known):
                errors.append(f'{name}: this ID is invalid or already used in the mod (Update from tree if it was implemented)')
            if (base is None or f['days'] != base['days']) and not valid_days(f['days']):
                errors.append(f'{name}: "{f["days"]}" is not a length in days')
            if any(k in self.ancestors(p) for p in self.parents(k)):
                errors.append(f'{name}: prerequisite cycle')
            for p in [p for p in self.parents(k) if not self.live(p)]:
                points.append(f'{name}: loses its prerequisite {self.id(p)}, which this plan removes'
                              + ('. It has no prerequisite left.' if not f['all'] and not f['any'] else '.'))
            for g in raw['any']:
                if len(g) == 1:
                    points.append(f'{name}: has a single optional prerequisite, {self.id(g[0])}, which is the same as a mandatory one.')
            changed = base is None or 'position' in self.changes(k) or 'links' in self.changes(k)
            for p in f['all'] + [p for g in f['any'] for p in g]:
                if p in self.focuses and changed and self.focuses[p]['y'] >= f['y']:
                    points.append(f'{name}: is not below its prerequisite {self.id(p)}.')
            if base is None:
                if not f['title'].strip():
                    points.append(f'{name}: has no title.')
                if not f['icon']:
                    points.append(f'{name}: has no icon' + (f' (wanted: {f["icon_note"].strip()}).' if f['icon_note'].strip() else '.'))
            if not f['effects'].strip():
                points.append(f'{name}: the effects box is empty. ' + ('Ask what it should do.' if base is None
                              else 'Ask whether to remove its effects. Until then leave them.'))
            elif base is None and f['effects'].strip() == UNCHANGED:
                points.append(f'{name}: is new but says "{UNCHANGED}". Ask what it should do.')
        for (x, y, _), stacked in cells.items():
            if len(stacked) > 1 and any(self.state(k) != 'same' for k in stacked):
                points.append(f'Overlap at {x},{y}: {", ".join(map(self.id, stacked))}.')
        for k in self.focuses:
            if not self.live(k) and references and (files := references(self.id(k))):
                points.append(f'{self.id(k)}: is removed but still mentioned in {", ".join(files)}.')
        return errors, points

    def ancestors(self, k):
        seen, todo = set(), [k]
        while todo:
            p = todo.pop()
            if p in self.focuses and p not in seen:
                seen.add(p)
                todo += self.parents(p)
        return seen

    # ---- agent export ----
    def export(self, references=None, source_note=''):
        errors, points = self.problems(references)
        if errors:
            raise ValueError('Fix these first:\n\n' + '\n'.join(errors))
        data, scripts = self.data, self.script_positions()
        states = {k: self.state(k) for k in self.focuses}
        order = self.ordered(self.focuses)
        actions = [k for k in order if states[k] in ('new', 'changed')]
        removed = [k for k in order if states[k] == 'removed']

        def position(k):
            anchor, x, y = scripts[k]
            return (f'relative_position_id = {self.id(anchor)}, ' if anchor else 'no relative_position_id, ') + f'x = {x}, y = {y}'

        def script_moved(k):
            base = self.focuses[k]['base']
            return base is not None and scripts[k] != (base['anchor'], base['sx'], base['sy'])
        shifts = [k for k in order if states[k] in ('same', 'moved') and script_moved(k)]
        same = [k for k in order if states[k] == 'same' and k not in shifts]
        out = [f'# Focus tree plan: {data["name"]}', '',
               f'- Tree: {data["tree"]} in {data["path"]}' + ('' if data['imported'] else ' (new tree, create it)'),
               f'- ID prefix: {data["prefix"]}',
               f'- Exported {date.today().isoformat()}' + (f' from tree version {data["fingerprint"]}' if data['fingerprint'] else ''),
               f'- Actions: {sum(states[k] == "new" for k in order)} new, {sum(states[k] == "changed" for k in order)} changed, '
               f'{len(removed)} removed, {len(shifts)} position only. {len(same)} focuses stay untouched.']
        if source_note:
            out.append('- WARNING: ' + source_note)
        out += ['', '## Instructions', '',
                '- Implement exactly the actions below. Positions, links, lengths and IDs are final. Do not rearrange the tree.',
                '- Absolute positions are grid cells from the tree origin. Write the given relative_position_id, x and y.',
                '- "requires ALL of" means one prerequisite block per focus. "requires ANY ONE of" means one block listing them all.',
                '- Quoted effects are the user\'s words: intent to turn into script following the mod\'s rules. Conditions mentioned '
                'there belong in available, bypass or allow_branch as fitting.',
                f'- "{UNCHANGED}" or an effects line that is missing means: keep the existing effect blocks as they are.',
                '- Titles and descriptions here come from the user. Write them literally and leave missing ones empty.',
                '- For a change, edit only the listed fields and keep everything else in the focus.',
                '- Ask about the open points instead of guessing.',
                f'- When done, run: python -B agent_tools/focus_prototype.py check "{data["name"]}"']
        if data['notes'].strip():
            out += ['', '## General notes from the user', '', *quoted(data['notes'])]
        if points:
            out += ['', '## Open points', '', *('- ' + p for p in points)]
        out += ['', '## Actions, parents first']
        if not actions and not removed:
            out += ['', 'None.']
        for k in actions:
            out += ['', *self.action(k, position(k), script_moved(k))]
        for k in removed:
            kids = [self.id(c) for c in order if self.live(c) and k in self.parents(c)]
            out += ['', f'### REMOVE {self.id(k)}',
                    'Delete the focus. ' + (f'Its links to {", ".join(kids)} go too, see those entries.' if kids else 'Nothing else in the tree requires it.')]
        if shifts:
            out += ['', '## Position only', '',
                    'Change just these values. "stays" means the focus must not move on screen, but its anchor did.', '']
            for k in shifts:
                f, base = self.focuses[k], self.focuses[k]['base']
                where = f'{base["x"]},{base["y"]} to {f["x"]},{f["y"]}' if states[k] == 'moved' else f'stays at {f["x"]},{f["y"]}'
                out.append(f'- {self.id(k)}: {where} | {position(k)}')
        moved_only = [k for k in order if states[k] == 'moved' and k not in shifts]
        if moved_only:
            out += ['', '## Moved along with their anchor, no script change needed', '']
            out += [f'- {self.id(k)}: now at {self.focuses[k]["x"]},{self.focuses[k]["y"]}' for k in moved_only]
        if same:
            out += ['', '## Untouched focuses (absolute position, for orientation only)', '']
            out += [f'- {self.focuses[k]["x"]},{self.focuses[k]["y"]} {self.id(k)}' for k in same]
        return '\n'.join(out) + '\n'

    def action(self, k, position, script_moved):
        f = self.effective(k)
        base = f['base']
        new = base is None
        fields = None if new else self.changes(k)
        out = [f'### {"NEW" if new else "CHANGE"} {f["id"]}']
        if new:
            out.append(f'position: absolute {f["x"]},{f["y"]} | {position}')
        elif 'position' in fields:
            out.append(f'position: absolute {base["x"]},{base["y"]} to {f["x"]},{f["y"]} | {position}')
        elif script_moved:
            out.append(f'position: stays at {f["x"]},{f["y"]} but its anchor changed | {position}')
        name_all = lambda keys: ', '.join(map(self.id, keys))
        if new or 'links' in fields:
            groups = [[p] for p in f['all']] + f['any']
            if f['all']:
                out.append('requires ALL of: ' + name_all(f['all']))
            out += ['requires ANY ONE of: ' + name_all(g) for g in f['any']]
            if not groups:
                out.append('requires: nothing (no prerequisite block)')
            if not new:
                out.append('these prerequisites replace all existing prerequisite blocks')
            out += ['    prerequisite = { ' + ' '.join('focus = ' + self.id(p) for p in g) + ' }' for g in groups]
        if (new and f['exclusive']) or (not new and 'exclusive' in fields):
            out.append('mutually exclusive with: ' + (name_all(f['exclusive']) or 'nothing (remove the block)'))
            if f['exclusive']:
                out.append('    mutually_exclusive = { ' + ' '.join('focus = ' + self.id(p) for p in f['exclusive']) + ' }')
        was = lambda s: '' if new else f' (was {base[s] or "empty"})'
        if new or 'days' in fields:
            out.append(f'length: {f["days"]} days (cost = {cost_text(f["days"])})' + ('' if new else f' (was {base["days"]} days)'))
        if new or 'icon' in fields:
            note = f['icon_note'].strip()
            out.append('icon: ' + (f['icon'] or 'not chosen') + (was('icon') if not new and 'icon' in fields and f['icon'] != base['icon'] else '')
                       + (f' | placeholder, wanted art: {" ".join(note.split())}' if note else ''))
        for s, label in (('title', 'title'), ('desc', 'description')):
            if new or s in fields:
                key = '' if new else f' [key {base[s + "_key"]}]'
                lines = f[s].splitlines()
                if len(lines) < 2:
                    out.append(f'{label}{key}: ' + (lines[0] if lines else '(none given, leave empty)'))
                else:
                    out += [f'{label}{key}:', *quoted(f[s])]
        if new or 'effects' in fields:
            text = f['effects'].strip()
            if text and not (new and text == UNCHANGED):
                out += ['effects (user\'s words):' if new else 'effects, change to (user\'s words):', *quoted(text)]
            else:
                out.append('effects: OPEN POINT, ask the user')
        elif not new:
            out.append('effects: unchanged, keep the existing blocks')
        if base and base['keep']:
            out.append('keep as is: ' + ', '.join(base['keep']))
        return out

    def write_export(self, folder=None, **options):
        text = self.export(**options)
        folder = Path(folder or STORE) / 'exports'
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / (self.data['name'] + '.md')
        atomic_bytes(path, text.encode('utf-8'))
        return path

    # ---- checking an implementation ----
    def compare(self, graph, loc):
        """Differences between the real tree and this plan. Effects need a human reader."""
        out = []
        for k in self.ordered(self.focuses):
            name = self.id(k)
            if not self.live(k):
                if name in graph.nodes:
                    out.append(f'{name}: should be removed')
                continue
            if name not in graph.nodes:
                out.append(f'{name}: missing')
                continue
            f, real = self.effective(k), import_focus(graph, name, loc)
            for s in LINKS:
                f[s] = [[self.id(p) for p in g] for g in f[s]] if s == 'any' else [self.id(p) for p in f[s]]
            if (f['x'], f['y']) != (real['x'], real['y']):
                out.append(f'{name}: is at {real["x"]},{real["y"]}, planned at {f["x"]},{f["y"]}')
            want, got = link_key(f), link_key(real)
            show = lambda groups: ' and '.join(sorted(' or '.join(sorted(g)) for g in groups)) or 'nothing'
            if want[0] != got[0]:
                out.append(f'{name}: requires {show(got[0])}, planned {show(want[0])}')
            if want[1] != got[1]:
                out.append(f'{name}: exclusive with {", ".join(sorted(got[1])) or "nothing"}, planned {", ".join(sorted(want[1])) or "nothing"}')
            for s, label in (('days', 'days'), ('icon', 'icon'), ('title', 'title'), ('desc', 'description')):
                if s == 'icon' and (f['icon_note'].strip() or not f['icon']):
                    continue            # bespoke or open art
                a, b = real[s].rstrip(), f[s].rstrip()
                if s == 'days' and valid_days(a) and valid_days(b):
                    a, b = f'{float(a):.2f}', f'{float(b):.2f}'
                if a != b:
                    out.append(f'{name}: {label} is {a or "empty"!r}, planned {b or "empty"!r}')
        planned = {self.id(k) for k in self.focuses}
        out += [f'{name}: in the tree but not in the plan' for name in graph.nodes if name not in planned]
        return out


def quoted(text):
    return ['> ' + line if line else '>' for line in text.strip().splitlines()]


def reference_finder(root, path):
    """references(ID) for problems(): the script files outside the tree that mention it."""
    texts = {}

    def find(name):
        if not texts:
            for folder in ('common', 'events', 'history/countries'):
                for file in (Path(root) / folder).rglob('*.txt'):
                    relative = file.relative_to(root).as_posix()
                    if relative != path:
                        texts[relative] = read_text(file)
        pattern = re.compile(r'(?<!\w)' + re.escape(name) + r'(?!\w)')
        return [relative for relative, text in texts.items() if name in text and pattern.search(text)]
    return find
