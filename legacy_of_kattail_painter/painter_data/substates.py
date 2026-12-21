"""Substate catalogue, startup overrides and ordered rules. All edits are Documents drafts."""
import json
import re
from copy import deepcopy
from model import colour

START = 'common/on_actions/LOK_on_actions.txt'
COLORS = 'common/on_actions/LOK_substate_colors_on_startup.txt'
MAP = 'common/map_modes/LOK_substates_map_mode.txt'
NAMES = 'common/scripted_localisation/LOK_scripted_localisation.txt'
LOC = 'localisation/english/global/LOK_map_mode_l_english.yml'
FILE = 'common/scripted_effects/LOK_painter_substates.txt'
HEADER = '# Painter substates. Edit through the Substates map mode.'
EVENTS = {'Start': 'lok_painter_start_substates', 'Control': 'lok_painter_control_substates',
          'Acquisition': 'lok_painter_expand_substates', 'Scripted': 'lok_painter_apply_substate_plan'}
ARRAY = r'global\.substate_type_(\w+)_array\s+value\s*=\s*(\d+)\b'
RGB = r'set_temp_variable\s*=\s*\{\s*(?:red|green|blue)\s*=\s*([\d.]+)\s*\}'
TAG = r'[A-Z][A-Z0-9]{2}'
KEY = r'[a-z][a-z0-9_]*'


def condition(kind, arg, country):
    if kind == 'Always' and not arg:
        return 'always = yes'
    if kind == 'Core' and re.fullmatch(TAG, arg):
        return 'is_core_of = ' + arg
    if kind in ('Flag', 'No flag') and re.fullmatch(r'\w+', arg, re.ASCII):
        check = 'has_country_flag = ' + arg
        if kind == 'No flag':
            check = 'NOT = { ' + check + ' }'
        return country + ' = { ' + check + ' }'
    if kind == 'States' and re.fullmatch(r'[1-9]\d*(?: [1-9]\d*)*', arg):
        return 'OR = { ' + ' '.join('state = ' + i for i in arg.split()) + ' }'
    raise ValueError('Use a core tag, flag name, space-separated state IDs or Always with no argument.')


def generate(data):
    lines = [HEADER]
    for key, val in sorted(data.items()):
        lines.append('# ' + key + ' ' + json.dumps(val, sort_keys=True, ensure_ascii=False))
    for event, effect in EVENTS.items():
        lines.extend(['', effect + ' = {'])
        country = 'owner' if event in ('Acquisition','Scripted') else 'controller'
        for key, rules in sorted(data['rules'].items()):
            when, tag = key.split('/')
            if when != event or not rules:
                continue
            start = event == 'Start'
            if start:
                lines.append('\t'+tag+' = { every_controlled_state = {')
            else:
                lines.append('\tif = {')
                lines.append('\t\tlimit = { ' + country + ' = { tag = ' + tag + ' } }')
            for n, (kind, arg, target) in enumerate(rules):
                check = condition(kind, arg, country)
                lines.extend(['\t\t' + ('else_if' if n else 'if') + ' = {',
                              '\t\t\tlimit = { ' + check + ' }',
                              '\t\t\tset_variable = { substate_id = ' + str(target) + ' }',
                              '\t\t}'])
            lines.append('\t} }' if start else '\t}')
        if event == 'Start':
            for sid, target in sorted(data['paint'].items(), key=lambda p: int(p[0])):
                lines.append('\t' + sid + ' = { set_variable = { substate_id = ' + str(target) + ' } }')
        if event == 'Scripted':
            for tag, plan in sorted(data['plans'].items()):
                for sid, i in sorted(plan.items(), key=lambda p:int(p[0])):
                    lines.extend(['\tif = {','\t\tlimit = { is_owned_by = '+tag+' state = '+sid+' }',
                                  '\t\tset_variable = { substate_id = '+str(i)+' }','\t}'])
        lines.append('}')
    return '\r\n'.join(lines) + '\r\n'


def read(world):
    if getattr(world, '_sub_revision', None) == world.docs.revision:
        return world._sub_catalog
    text = world.docs.text
    source = text(FILE)
    data = {k: json.loads(v) for k, v in re.findall(r'^# ([a-z]+) (.+)$', source, re.M)}
    if not source.startswith(HEADER) or set(data) != {'rules','families','paint','plans','links','restrictions','retired'} or generate(data).splitlines() != source.splitlines():
        raise ValueError('Substate rules differ from their Painter records. Resolve external edits before painting.')
    loc = dict(re.findall(r'^[ \t]*(substate_\w+):\d*\s*"([^\r\n]*)"', text(LOC), re.M))
    startup = text(START)
    types = {int(i): k for k, i in re.findall(ARRAY, startup)}
    names = {int(k[17:]): v for k, v in loc.items() if re.fullmatch('substate_id_name_[0-9]+', k)}
    for i, t in types.items():
        if i < 100:
            names[i] = loc.get('substate_type_' + t, t) + ' (per state)'
    colors = {}
    for part in re.split(r'check_variable\s*=\s*\{\s*substate_id\s*=\s*', text(MAP))[1:]:
        rgb = re.findall(RGB, part.split('else_if')[0])[:3]
        if len(rgb) == 3:
            colors[int(part.split()[0])] = tuple(round(float(c)*255) for c in rgb)
    initial = {int(s): int(i) for s, i in re.findall(
        r'\b(\d+)\s*=\s*\{\s*set_variable\s*=\s*\{\s*substate_id\s*=\s*(\d+)\s*\}', startup)}
    world._sub_catalog = data, names, types, colors, loc, initial
    world._sub_revision = world.docs.revision
    return world._sub_catalog


def family(data, i):
    base = data['families'][data['links'].get(str(i), str(i//100))]
    return dict(base, tags=data['restrictions'].get(str(i), base['tags']))


def allocate(world, block, procedural=False):
    data, names, types, colors, _, _ = read(world)
    base = 0 if procedural else 100 * int(block)
    used = set(names) | set(types) | set(colors) | set(data['retired'])
    for i in [*range(base+1, base+100), base]:
        if i == 0:
            continue
        if i not in used:
            return i
    raise ValueError('This ID block is full.')


def save(world, data):
    _, names, types, colors, loc, initial = read(world)
    ids = set(names) | {0}
    for i in ids-{0}:
        if 100 <= i < 200:
            continue
        if (i not in types or 'substate_type_'+types[i] not in loc or i>=100 and i not in colors):
            raise ValueError(f'Substate {i} has no type, type name or colour.')
    if set(initial.values()) & set(data['retired']):
        raise ValueError('A starting assignment still uses this ID.')
    for key, rules in data['rules'].items():
        event, tag = key.split('/')
        if event not in EVENTS or not re.fullmatch(TAG, tag) or tag not in world.countries:
            raise ValueError('Choose a valid country tag.')
        for n, (kind, arg, target) in enumerate(rules):
            condition(kind, arg, tag)
            if kind == 'Core' and arg not in world.countries:
                raise ValueError('Unknown core country.')
            if kind == 'States' and not set(map(int, arg.split())) <= world.states.keys():
                raise ValueError('Unknown state.')
            if kind == 'Always' and n != len(rules)-1:
                raise ValueError('Always must be last.')
            if target not in ids or 100 <= target < 200 or target in data['retired']:
                raise ValueError('Invalid or protected rule target.')
            if target and family(data, target)['tags'] and tag not in family(data, target)['tags']:
                raise ValueError('Rule target belongs to another country.')
    for tag in data['plans']:
        if tag not in world.countries:
            raise ValueError('Choose a country for the scripted plan.')
    for s, i in [*data['paint'].items(), *((s,i) for p in data['plans'].values() for s,i in p.items())]:
        if not re.fullmatch(r'[1-9][0-9]*',s) or int(s) not in world.states or i not in ids or 100 <= i < 200 or i in data['retired']:
            raise ValueError('Invalid painted assignment at state ' + s)
    world.docs.replace(FILE, generate(data))


def resolve(rules, sid, rel, flags, default):
    for n, (kind, arg, target) in enumerate(rules, 1):
        if (kind == 'Always' or kind == 'Core' and arg in rel['cores']
                or kind == 'States' and str(sid) in arg.split()
                or kind == 'Flag' and arg in flags or kind == 'No flag' and arg not in flags):
            return target, f'Rule {n}: {kind} {arg}'
    return default, 'No matching rule'


def assignments(world):
    data, _, _, _, _, initial = read(world)
    view, tag, event, flags = getattr(world, 'sub_view', ('Substates', '', 'Acquisition', ''))
    cache = (world.docs.revision, view, tag, event, flags)
    if getattr(world, '_sub_key', None) == cache:
        return world._sub_result
    result = {}
    for sid in world.states:
        rel = world.state_relations(sid)
        owner = rel['owner']
        i, why = resolve(data['rules'].get('Start/'+owner, []), sid, rel, set(), initial.get(sid, 0))
        if str(sid) in data['paint']:
            i, why = data['paint'][str(sid)], 'Painted override'
        if view == 'Expansion' and tag and owner != tag:
            i, why = resolve(data['rules'].get('Control/'+tag, []), sid, rel, flags.split(),
                             i if event == 'Control' else 0)
            if event == 'Acquisition':
                new, reason = resolve(data['rules'].get(event+'/'+tag, []), sid, rel, flags.split(), i)
                if reason != 'No matching rule':
                    i, why = new, 'Acquisition '+reason
        if view == 'Scripted' and tag:
            i, why = resolve(data['rules'].get('Scripted/'+tag, []),sid,rel,flags.split(),0)
            if str(sid) in data['plans'].get(tag,{}):
                i, why = data['plans'][tag][str(sid)], 'Scripted plan'
        result[sid] = i, owner, why
    world._sub_key, world._sub_result = cache, result
    return result


def paint(world, states, target, foreign=False):
    data, names, *_ = read(world)
    if getattr(world, 'sub_view', ('',))[0] == 'Expansion':
        raise ValueError('Expansion is a preview. Switch to Substates to paint.')
    if not states:
        return states
    if target not in (-1, 0) and (target not in names or 100 <= target < 200 or target in data['retired']):
        raise ValueError('Estate grants are protected. Choose a managed substate.')
    tags = family(data, target)['tags'] if target > 0 else []
    data = deepcopy(data)
    view, country = getattr(world, 'sub_view', ('',''))[:2]
    dest = data['paint']
    if view == 'Scripted':
        if not country or tags and country not in tags:
            raise ValueError('Select a matching country for this plan.')
        dest = data['plans'].setdefault(country,{})
        foreign = True
    for sid in states:
        if 100 <= read(world)[5].get(sid,0) < 200:
            raise ValueError('This state has a protected estate assignment.')
        if tags and not foreign and world.state_relations(sid)['owner'] not in tags:
            raise ValueError('Foreign state. Enable foreign painting to override.')
        if target == -1:
            dest.pop(str(sid), None)
        else:
            dest[str(sid)] = target
    save(world, data)
    return states


def palette(world):
    data, names, types, colors, loc, _ = read(world)
    view, tag, event, flags = getattr(world,'sub_view',('Substates','','Acquisition',''))
    raw = world.docs.text(COLORS)
    if getattr(world, '_sub_color_source', None) is not raw:
        table = {}
        for key, r, g, b in re.findall(
                r'^\s*([0-9]+)\s*=\s*\{\s*' +
                ''.join(r'set_variable\s*=\s*\{\s*state_color_' + c +
                        r'\s*=\s*([\d.]+)\s*\}\s*' for c in ('red', 'green', 'blue')), raw, re.M):
            table[key] = tuple(round(float(v)*255) for v in (r, g, b))
        world._sub_color_source, world._sub_colors = raw, table
    table = world._sub_colors
    result = {}
    for sid, (i, owner, _) in assignments(world).items():
        if not i:
            rgb = (135,)*3
        elif i not in names:
            rgb = (255, 0, 255)
        elif view == 'Families':
            rgb = colour(family(data, i)['name'])
        elif view == 'Types':
            rgb = colour(types.get(i, 'unknown'))
        elif i < 100:
            rgb = table.get(str(sid), (128,)*3)
        else:
            rgb = colors.get(i, (255, 0, 255))
        if view not in ('Scripted','Expansion') and tag and owner != tag:
            rgb = tuple(c//3 for c in rgb)
        result[sid] = rgb
    return result


def before(text, anchor, block):
    if text.count(anchor) != 1:
        raise ValueError('Missing or ambiguous insertion point: ' + anchor)
    at = text.rfind('\n', 0, text.index(anchor))+1
    nl = '\r\n' if '\r\n' in text else '\n'
    return text[:at] + block.replace('\n', nl) + nl + text[at:]


def localize(world, values):
    text = world.docs.text(LOC)
    for key, val in sorted(values.items()):
        if any(c in val for c in '"\r\n'):
            raise ValueError('Use literal \\n for line breaks and avoid double quotes.')
        pat = r'^([ \t]*' + key + r':\d*\s*")[^\r\n]*(".*)$'
        if re.search(pat, text, re.M):
            text = re.sub(pat, lambda m: m[1]+val+m[2], text, flags=re.M)
        else:
            if key in world.localisation:
                raise ValueError('Localisation key already in use: '+key)
            nl = '\r\n' if '\r\n' in text else '\n'
            text = text.rstrip('\r\n') + nl + f' {key}:0 "{val}"' + nl
    world.docs.replace(LOC, text)


def add_branch(text, function, fallback, trigger, key):
    start = text.index('name = ' + function + '\n') if 'name = '+function+'\n' in text else text.index('name = '+function+'\r')
    end = text.index('localization_key = "'+fallback+'"', start)
    at = text.rfind('\n\ttext = {', start, end)
    if at < start:
        raise ValueError('Missing fallback for '+function)
    nl = '\r\n' if '\r\n' in text else '\n'
    branch = '\ttext = { trigger = { '+trigger+' } localization_key = "'+key+'" }'
    return text[:at]+nl+branch+text[at:]


def edit_type(world, key, name, desc):
    if not re.fullmatch(KEY, key) or not name.strip() or key.endswith(('_desc','fallback')):
        raise ValueError('Enter a lowercase type ID and a display name.')
    d = world.docs
    prefix = 'substate_type_'+key
    with d.grouped():
        text = d.text(NAMES)
        if prefix not in read(world)[4]:
            for fn, var, suffix in [('type','substate_id',''), ('temp_type','substate_id_temp',''),
                                    ('type_desc','substate_id','_desc')]:
                trigger = 'is_in_array = { array = global.'+prefix+'_array value = '+var+' }'
                text = add_branch(text, 'get_substate_id_'+fn, 'substate_type'+suffix+'_fallback',
                                  trigger, prefix+suffix)
            d.replace(NAMES, text)
        localize(world, {prefix:name, prefix+'_desc':desc})


def edit(world, i, block, kind, name, desc, rgb, tags=None):
    data, names, types, colors, loc, _ = read(world)
    data = deepcopy(data)
    if (str(block) not in data['families'] or block == 1 or i in data['retired']
            or i <= 0 or i >= 100 and i//100 != block
            or kind == 'noble_family' or 'substate_type_'+kind not in loc or not re.fullmatch(KEY, kind)
            or i >= 100 and not name.strip()):
        raise ValueError('Invalid family, type, ID or name. Estate IDs are protected.')
    if len(rgb)!=3 or any(not 0<=v<=255 for v in rgb):
        raise ValueError('Invalid colour.')
    if tags and not set(tags) <= world.countries.keys():
        raise ValueError('Unknown country.')
    if tags:
        data['restrictions'][str(i)] = tags
    else:
        data['restrictions'].pop(str(i), None)
    if i < 100:
        data['links'][str(i)] = str(block)
    d = world.docs
    with d.grouped():
        start, text, mode = d.text(START), d.text(NAMES), d.text(MAP)
        if i not in names:
            if i != allocate(world, block, i < 100):
                raise ValueError('ID reserved or no longer available.')
            array = '\t\t\tadd_to_array = { array = global.substate_type_'+kind+'_array value = '+str(i)+' }'
            if i < 100:
                array += '\n\t\t\tadd_to_array = { array = global.substates_take_country_color_array value = '+str(i)+' }'
            start = before(start, '# Noble estates are granted', array)
            for fn, var in [('name','substate_id'), ('temp_name','substate_id_temp')]:
                trigger = 'check_variable = { '+var+' = '+str(i)+' }'
                text = add_branch(text, 'get_substate_id_'+fn, 'substate_id_name_fallback',
                                  trigger, 'substate_id_name_'+('state_itself' if i < 100 else str(i)))
            lines = ['\t'*5+'else_if = {', '\t'*6+'limit = { FROM = { check_variable = { substate_id = '+str(i)+' } } }']
            for c, v in zip(('red','green','blue'), rgb):
                val = 'FROM.state_color_'+c if i < 100 else f'{v/255:.3f}'
                lines.append('\t'*6+'set_temp_variable = { '+c+' = '+val+' }')
            mode = before(mode, '# Average with country color', '\n'.join(lines+['\t'*5+'}']))
        else:
            if types.get(i) != kind:
                start, count = re.subn(r'global\.substate_type_\w+_array(?=\s+value\s*=\s*'+str(i)+r'\b)',
                                       'global.substate_type_'+kind+'_array', start)
                if count != 1:
                    raise ValueError('Ambiguous type assignment.')
            if i >= 100 and colors.get(i) != rgb:
                vals = iter(rgb)
                pat = r'check_variable\s*=\s*\{\s*substate_id\s*=\s*'+str(i)+r'\b[^#]*?(?=\belse_if|# Average)'
                def recolor(m):
                    if len(re.findall(RGB,m[0])) != 3:
                        raise ValueError('Custom colour branch. Cannot safely edit.')
                    return re.sub(RGB,lambda v:v[0].replace(v[1],f'{next(vals)/255:.3f}'),m[0])
                mode, count = re.subn(pat,recolor,mode)
                if count != 1:
                    raise ValueError('Missing or ambiguous colour branch.')
        values = {} if i < 100 else {'substate_id_name_'+str(i):name}
        key = 'substate_id_desc_'+str(i)
        if desc or key in loc:
            if key not in loc:
                text = add_branch(text, 'get_substate_id_desc', 'substate_id_desc_fallback',
                                  'check_variable = { substate_id = '+str(i)+' }', key)
            values[key] = desc
        localize(world, values)
        d.replace(START,start)
        d.replace(NAMES,text)
        d.replace(MAP,mode)
        save(world,data)
