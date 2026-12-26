"""Superregion palette, startup-rule preview and explicit state overrides."""
import re
from collections import defaultdict, Counter
from model import child, scalar, parse, value

MAP = 'common/map_modes/LOK_superregion_map_mode.txt'
LOC = 'localisation/english/global/LOK_map_mode_l_english.yml'
NAMES = 'common/scripted_localisation/LOK_scripted_localisation.txt'
START = 'common/on_actions/LOK_on_actions.txt'
BEGIN = '#New Superregion Map Mode Arrays'
END = '#AI Nuclear Research Boost'
MARK = '# Painter superregion overrides'
AUTO = '(automatic)'
NONE = '(unassigned)'
ARRAY = r'global\.(\w+)_superregion_states'
RGB = r'\b(red|green|blue)\s*=\s*([0-9.]+)'


def dialog(parent, world, key, create):
    from tkinter import colorchooser, simpledialog, messagebox
    regions = definitions(world)
    if not create and key not in regions:
        messagebox.showinfo('Superregions', 'Select a named superregion first.', parent=parent)
        return
    if create:
        key = simpledialog.askstring('New superregion', 'Permanent ID (lowercase, underscores allowed)', parent=parent)
        if not key:
            return
    name, rgb = regions.get(key, ('', (128,128,128)))
    name = simpledialog.askstring('Superregion ' + key, 'Tooltip name (including any colour codes)', initialvalue=name, parent=parent)
    if not name:
        return
    color = colorchooser.askcolor('#%02x%02x%02x' % rgb, title='Map colour', parent=parent)[0]
    if color:
        try:
            edit(world, key, name, tuple(map(int, color)), create)
            return key
        except ValueError as exc:
            messagebox.showerror('Superregion', str(exc), parent=parent)


def branches(text):
    for branch in re.finditer(r'(?m)^(?P<indent>[ \t]*)(?:else_)?if\s*=\s*\{.*?^(?P=indent)\}', text, re.S):
        match = re.search(ARRAY, branch[0])
        if match:
            yield match[1], branch


def label_pattern(key):
    return re.compile(r'(?m)^[ \t]*LOK_superregion_' + re.escape(key) + r':\d*\s*"([^"]*)"')


def definitions(world):
    loc = world.docs.text(LOC)
    result = {}
    for key, branch in branches(world.docs.text(MAP)):
        name = label_pattern(key).search(loc)
        channels = dict(re.findall(RGB, branch[0]))
        if name and len(channels) == 3:
            result[key] = (name[1], tuple(round(float(channels[c])*255) for c in ('red','green','blue')))
    return result


def edit(world, key, name, rgb, create=False):
    docs = world.docs
    regions = definitions(world)
    if not re.fullmatch('[a-z][a-z0-9_]*', key) or (key in regions) == create:
        raise ValueError('Choose a unique lowercase ID using letters, digits and underscores.')
    if not name.strip() or re.search(r'["\r\n\\]', name):
        raise ValueError('Enter a single name without quotes or backslashes.')
    if len(rgb) != 3 or any(not 0 <= c <= 255 for c in rgb):
        raise ValueError('Invalid colour')
    mode, names, loc = map(docs.text, (MAP, NAMES, LOC))
    array = f'global.{key}_superregion_states'
    label = 'LOK_superregion_' + key
    with docs.grouped():
        if create:
            if (label_pattern(key).search(loc) or label in world.localisation or
                    any(array in s for s in (mode, names, docs.text(START)))):
                raise ValueError('Superregion ID already used')
            pos = mode.index('\t\t\t\telse =', mode.index('alpha_temp'))
            lines = ['else_if = {', f'\tlimit = {{ FROM = {{ is_in_array = {{ array = {array} value = THIS }} }} }}']
            lines += [f'\tset_temp_variable = {{ {c} = {v/255:.3f} }}' for c,v in zip(('red','green','blue'),rgb)]
            lines += ['\tset_temp_variable = { alpha = alpha_temp }', '}']
            mode = mode[:pos] + ''.join('\t'*4 + line + '\n' for line in lines) + mode[pos:]
            pos = names.rindex('\ttext = {', names.index('name = GetSuperregionName'), names.index('"LOK_superregion_unknown"'))
            block = ('\ttext = {\n\t\ttrigger = { is_in_array = { array = ' + array +
                     ' value = THIS } }\n\t\tlocalization_key = "' + label + '"\n\t}\n')
            docs.replace(NAMES, names[:pos] + block + names[pos:])
            pos = loc.index(' LOK_superregion_unknown:')
            loc = loc[:pos] + f' {label}:0 "{name}"\n' + loc[pos:]
        else:
            branch = dict(branches(mode))[key]
            colors = dict(zip(('red','green','blue'), rgb))
            def update(m):
                if round(float(m[2])*255) == colors[m[1]]:
                    return m[0]
                return m[0][:m.start(2)-m.start()] + format(colors[m[1]]/255,'.3f')
            mode = mode[:branch.start()] + re.sub(RGB, update, branch[0]) + mode[branch.end():]
            match = label_pattern(key).search(loc)
            loc = loc[:match.start(1)] + name + loc[match.end(1):]
        docs.replace(MAP, mode)
        docs.replace(LOC, loc)


def startup(world):
    text = world.docs.text(START)
    start = text.index(BEGIN)
    end = text.rindex('\n', start, text.index(END, start)) + 1
    section = text[start:end]
    base, marker, overrides = section.partition('\t\t\t' + MARK)
    suffix = text[end:]
    if marker:
        overrides, stop, tail = overrides.partition('# End Painter superregion overrides')
        if not stop:
            raise ValueError('Missing end of Painter superregion overrides')
        suffix = tail.removeprefix('\r').removeprefix('\n') + suffix
    return text[:start] + base, suffix, base, {
        int(s): k for s,k in re.findall(r'# state (\d+) -> (\S+)', overrides)}


def paint(world, states, target):
    regions = definitions(world)
    if target not in (*regions, AUTO, NONE):
        raise ValueError('Select a superregion')
    before, after, _, overrides = startup(world)
    for sid in states:
        if target == AUTO:
            overrides.pop(sid, None)
        else:
            overrides[sid] = target
    lines = []
    if overrides:
        lines = [MARK, 'every_state = {', '\tlimit = { OR = {']
        lines.extend(f'\t\tstate = {sid}' for sid in sorted(overrides))
        lines.append('\t} }')
        for key in regions:
            array = f'global.{key}_superregion_states'
            lines.extend(['\twhile_loop_effect = {', f'\t\tlimit = {{ is_in_array = {{ array = {array} value = THIS }} }}',
                          f'\t\tremove_from_array = {{ array = {array} value = THIS }}', '\t}'])
        lines.append('}')
        for sid, key in sorted(overrides.items()):
            lines.append(f'# state {sid} -> {key}')
            if key != NONE:
                lines.append(f'{sid} = {{ add_to_array = {{ array = global.{key}_superregion_states }} }}')
        lines.append('# End Painter superregion overrides')
    world.docs.replace(START, before + ''.join('\t'*3 + line + '\n' for line in lines) + after)
    return states


def assignments(world):
    """Evaluate the ownership, continent and exclusion rules in startup order."""
    _, _, base, overrides = startup(world)
    continents = {name: i for i, name in enumerate(
        re.findall(r'(?m)^[ \t]*(\w+)[ \t]*(?=#|\r?$)', world.docs.text('map/continent.txt')), 1)}
    owned = defaultdict(list)
    for sid in world.states:
        text, nodes = world.state_nodes(sid)
        history = child(nodes, 'history')
        if history:
            owned[scalar(text, history.children, 'owner')].append(sid)
    arrays = defaultdict(set)

    def matches(sid, node):
        if node.key == 'NOT':
            return not any(matches(sid, n) for n in node.children)
        if node.key == 'state':
            return sid == int(value(base, node))
        if node.key == 'is_in_array':
            return sid in arrays[scalar(base, node.children, 'array')]
        if node.key == 'is_on_continent':
            ids = Counter(int(world.provinces[p]['continent']) for p in world.states[sid].provinces if p in world.provinces)
            return bool(ids) and ids.most_common(1)[0][0] == continents.get(value(base,node))
        raise ValueError('Unsupported superregion condition ' + node.key)

    for scope in parse(base):
        if scope.key == 'every_state':
            states, body = world.states, scope.children
        elif scope.key.isdigit():
            states, body = [int(scope.key)], scope.children
        else:
            states, body = owned[scope.key], child(scope.children, 'every_owned_state').children
        limit = child(body, 'limit')
        array = scalar(base, child(body, 'add_to_array').children, 'array')
        arrays[array].update(s for s in states if not limit or all(matches(s,n) for n in limit.children))
    result = {}
    for key in definitions(world):
        for sid in arrays[f'global.{key}_superregion_states']:
            result.setdefault(sid, key)
    result.update(overrides)
    return result
