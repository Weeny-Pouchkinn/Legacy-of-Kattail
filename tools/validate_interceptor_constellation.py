"""Read-only interceptor regression checks; run from any working directory.

Executes the relevant numeric/flag subset of the actual Clausewitz effects with
three-decimal arithmetic. This is not an engine or CWTools substitute: graphics,
special-project completion and custom modifier support still need an engine run.
"""
from __future__ import annotations

from collections import Counter
from decimal import Decimal, InvalidOperation, ROUND_DOWN, ROUND_HALF_UP
from pathlib import Path
import re
import sys

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / 'legacy_of_kattail_painter/painter_data'))
from model import child, parse, scalar, walk


def document(relative):
    source = (ROOT / relative).read_text(encoding='utf-8-sig')
    return source, parse(source)


class NumericEffects:
    """Fail closed on unsupported effects rather than silently skipping logic."""

    def __init__(self):
        self.sources = {}
        self.effects = self.load('common/scripted_effects/lok_olc_effects.txt')
        all_effects = self.load('common/scripted_effects/LOK_scripted_effects.txt')
        self.effects['lok_calculate_superweapon_defense'] = all_effects['lok_calculate_superweapon_defense']
        self.triggers = self.load('common/scripted_triggers/lok_olc_triggers.txt')
        self.dynamic = self.load('common/dynamic_modifiers/lok_olc_dynamic_modifiers.txt')
        self.constants = {}
        for relative, group in [('common/script_constants/lok_olc_constants.txt', 'lok_olc'),
                                ('common/script_constants/lok_wmd_constants.txt', 'lok_wmd')]:
            source, nodes = document(relative)
            for node in child(nodes, group).children:
                if node.children is None:
                    self.constants[f'{group}.{node.key}'] = Decimal(source[node.value_start:node.end])
        self.temp = {}
        self.country = {'flags': set(), 'projects': {'sp:sp_lok_orbital_rocketry'},
                        'dynamic': set(), 'states': [], 'tag': 'AUR', 'is_ai': 'no'}
        self.scope = self.country
        self.events = []

    def load(self, relative):
        source, nodes = document(relative)
        for _, node in walk(nodes):
            self.sources[id(node)] = source
        return {n.key: n for n in nodes}

    def token(self, node):
        return self.sources[id(node)][node.value_start:node.end].strip('"')

    def number(self, token):
        try:
            return Decimal(token)
        except InvalidOperation:
            pass
        if token.startswith('constant:'):
            return self.constants[token[9:]]
        if token.startswith('ROOT.'):
            return Decimal(self.country.get(token[5:], 0))
        if token.startswith('modifier@'):
            key = token[9:]
            total = Decimal(self.scope.get(token, 0))
            for modifier in self.scope.get('dynamic', set()):
                for n in self.dynamic[modifier].children:
                    if n.key == key:
                        total += self.number(self.token(n))
            return total
        if token.endswith('^num'):
            return Decimal(len(self.scope.get(token[:-4], [])))
        return Decimal(self.temp.get(token, self.scope.get(token, 0)))

    def condition(self, nodes):
        return all(self.test(n) for n in nodes)

    def test(self, node):
        key, items = node.key, node.children
        if key == 'NOT':
            return not self.condition(items)
        if key == 'OR':
            return any(self.test(n) for n in items)
        if key == 'check_variable':
            fields = {n.key: self.token(n) for n in items}
            if 'var' in fields:
                left, right, op = self.number(fields['var']), self.number(fields['value']), fields.get('compare', 'equals')
            else:
                n = items[0]
                left, right, op = self.number(n.key), self.number(self.token(n)), n.op
            return {'=': left == right, 'equals': left == right, '<': left < right,
                    '>': left > right, 'greater_than_or_equals': left >= right,
                    'less_than_or_equals': left <= right}[op]
        if key == 'has_country_flag':
            return self.token(node) in self.scope['flags']
        if key == 'is_special_project_completed':
            return self.token(node) in self.scope['projects']
        if key == 'always':
            return self.token(node) == 'yes'
        if key in {'is_ai', 'has_war', 'tag'}:
            return self.scope.get(key, 'no') == self.token(node)
        if key in self.triggers:
            return self.condition(self.triggers[key].children)
        raise AssertionError(('unsupported trigger', key))

    def run(self, key):
        self.execute(self.effects[key].children)

    def execute(self, nodes):
        branch_taken = False
        for node in nodes:
            key, items = node.key, node.children
            if key in {'if', 'else_if', 'else'}:
                if key == 'if':
                    branch_taken = False
                matches = key == 'else' or self.condition(child(items, 'limit').children)
                if not branch_taken and matches:
                    self.execute([n for n in items if n.key != 'limit'])
                    branch_taken = True
                continue
            branch_taken = False
            if key in self.effects:
                self.run(key)
            elif key in {'set_country_flag', 'clr_country_flag'}:
                getattr(self.scope['flags'], 'add' if key.startswith('set') else 'discard')(self.token(node))
            elif key == 'add_dynamic_modifier':
                self.scope['dynamic'].add(self.token(items[0]))
            elif key == 'complete_special_project':
                self.scope['projects'].add(self.token(items[0]))
            elif key == 'country_event':
                self.events.append(self.token(items[0]))
            elif key == 'force_update_dynamic_modifier':
                pass  # Modifier reads above always use the current variable values.
            elif key == 'clear_array':
                self.scope[self.token(node)] = []
            elif key in {'every_owned_state', 'for_each_scope_loop', 'random_scope_in_array'}:
                # These test countries have no colonies: do not emulate colony mechanics.
                assert not self.scope.get('lok_colonies')
                if key != 'every_owned_state':
                    assert not self.scope.get(self.token(items[0]))
            elif key in {'every_controlled_state', 'var:controller'}:
                previous = self.scope
                scopes = previous.get('states', []) if key == 'every_controlled_state' else [previous['controller']]
                for scope in scopes:
                    self.scope = scope
                    self.execute(items)
                self.scope = previous
            elif key == 'for_loop_effect':
                fields = {n.key: self.token(n) for n in items if n.children is None}
                for value in range(int(self.number(fields.get('start', '0'))), int(self.number(fields['end'])) + 1):
                    if self.temp.get(fields.get('break'), 0):
                        break
                    self.temp[fields.get('value', 'loop_index')] = Decimal(value)
                    self.execute([n for n in items if n.key not in {'start', 'end', 'value', 'break'}])
            elif key.startswith(('set_', 'add_to_', 'subtract_from_', 'multiply_', 'divide_', 'clamp_', 'round_')):
                target = self.temp if 'temp_variable' in key else self.scope
                if key.startswith('round_'):
                    name = self.token(node)
                    target[name] = self.number(name).quantize(Decimal('1'), rounding=ROUND_HALF_UP)
                elif key.startswith('clamp_'):
                    fields = {n.key: self.token(n) for n in items}
                    name = fields['var']
                    result = self.number(name)
                    if 'min' in fields:
                        result = max(result, self.number(fields['min']))
                    if 'max' in fields:
                        result = min(result, self.number(fields['max']))
                    target[name] = result
                else:
                    field = items[0]
                    name, right = field.key, self.number(self.token(field))
                    left = self.number(name)
                    if key.startswith('set_'): result = right
                    elif key.startswith('add_to_'): result = left + right
                    elif key.startswith('subtract_from_'): result = left - right
                    elif key.startswith('multiply_'): result = left * right
                    elif key.startswith('divide_'): result = left / right
                    else: raise AssertionError(key)
                    target[name] = result.quantize(Decimal('.001'), rounding=ROUND_DOWN)
            else:
                raise AssertionError(('unsupported effect', key))

    def plan(self):
        # Each update starts a new temporary-variable context, as an event/on-action does.
        self.temp = {}
        self.run('lok_olc_load_constants')
        self.run('lok_olc_plan')
        self.run('lok_olc_apply')


def check_mechanics():
    for level, cost in enumerate([400, 700, 1100, 1600, 2200]):
        vm = NumericEffects()
        vm.run('lok_olc_init_country')
        vm.country['lok_sat_level_interceptor'] = Decimal(level)
        vm.run('lok_olc_start_satellite_interceptor')
        assert vm.country['lok_sat_cost_interceptor'] == cost
        vm.country['lok_sat_progress_interceptor'] = Decimal('123.5')
        vm.run('lok_olc_cancel_satellite_interceptor')
        vm.run('lok_olc_start_satellite_interceptor')
        assert vm.country['lok_sat_progress_interceptor'] == Decimal('123.5')
    for priority in [0, 1, 5, 10]:
        vm = NumericEffects()
        vm.run('lok_olc_init_country')
        vm.country.update(num_of_available_civilian_factories=100, lok_olc_civ_share=100,
                          lok_olc_w_interceptor=priority)
        for kind in ['spy', 'gps', 'relay', 'interceptor']:
            vm.run('lok_olc_start_satellite_' + kind)
        vm.plan()
        assert 0 <= vm.country['lok_olc_used'] <= 100
        rates = [vm.country['lok_olc_rate_' + k] for k in ['spy', 'gps', 'relay', 'interceptor', 'colony', 'upgrade']]
        assert sum(rates) == vm.country['lok_olc_used']
        assert (vm.country['lok_sat_rate_interceptor'] == 0) == (priority == 0)
        if priority == 5:
            assert len(set(rates[:4])) == 1, rates
        if priority == 10:
            assert vm.country['lok_sat_rate_interceptor'] > vm.country['lok_sat_rate_spy']
    vm = NumericEffects()
    vm.run('lok_olc_init_country')
    vm.country.update(num_of_available_civilian_factories=100, lok_olc_civ_share=100)
    vm.run('lok_olc_start_satellite_interceptor')
    vm.plan()
    assert vm.country['lok_sat_rate_interceptor'] == Decimal('61.538')
    vm.country['global.num_days'] = 7
    vm.run('lok_olc_accrue')
    assert vm.country['lok_sat_progress_interceptor'] == Decimal('61.538')
    vm.run('lok_olc_cancel_satellite_interceptor')
    vm.plan()
    assert vm.country['lok_olc_used'] == vm.country['lok_olc_civs_in_use'] == 0
    vm.country['global.num_days'] = 14
    vm.run('lok_olc_accrue')
    assert vm.country['lok_sat_progress_interceptor'] == Decimal('61.538')
    vm.run('lok_olc_start_satellite_interceptor')
    vm.country['lok_sat_progress_interceptor'] = Decimal('399.5')
    vm.run('lok_olc_resolve')
    vm.plan()
    assert vm.country['lok_sat_level_interceptor'] == 1
    assert vm.country['lok_sat_interceptor_defense'] == 2
    assert vm.country['lok_olc_used'] == 0
    assert vm.events == ['lok_olc.6']
    vm.country['lok_sat_level_interceptor'] = 5
    vm.run('lok_olc_start_satellite_interceptor')
    assert 'lok_sat_active_interceptor' not in vm.country['flags']
    # Protection follows the controller even when ROOT and the owner are attackers.
    for level in [0, 1, 5]:
        defender = NumericEffects()
        defender.run('lok_olc_init_country')
        defender.country['lok_sat_level_interceptor'] = level
        defender.plan()
        assert defender.country['lok_sat_interceptor_defense'] == 2 * level
        state = {'controller': defender.country, 'owner': vm.country,
                 'non_damaged_building_level@anti_air_building': 2,
                 'building_level@anti_wmd': 1}
        vm.country['modifier@lok_country_superweapon_defense'] = 99
        vm.country['lok_sat_interceptor_defense'] = 0
        vm.scope = state
        vm.run('lok_calculate_superweapon_defense')
        assert state['lok_superweapon_defense'] == 24 + 2 * level
        defender.country['modifier@lok_country_superweapon_defense'] = 3
        vm.run('lok_calculate_superweapon_defense')
        assert state['lok_superweapon_defense'] == 27 + 2 * level
        state['controller'] = vm.country
        vm.run('lok_calculate_superweapon_defense')
        assert state['lok_superweapon_defense'] == 123
    # Completion refreshes cached defence for all this country's controlled states.
    vm = NumericEffects()
    vm.run('lok_olc_init_country')
    state = {'controller': vm.country}
    vm.country.update(states=[state], lok_sat_level_interceptor=5)
    vm.plan()
    assert state['lok_superweapon_defense'] == 10
    # The AI can build interceptors early and cannot start another tier concurrently.
    vm = NumericEffects()
    vm.run('lok_olc_init_country')
    vm.country['lok_olc_theoretical'] = 100
    vm.run('lok_olc_load_constants')
    vm.run('lok_olc_ai')
    assert vm.country['flags'] & {'lok_sat_active_interceptor', 'lok_sat_active_relay'} == {'lok_sat_active_interceptor'}
    vm.run('lok_olc_ai')
    assert 'lok_sat_active_relay' not in vm.country['flags']


def check_startup():
    source, nodes = document('common/on_actions/LOK_on_actions.txt')
    grants = [n for _, n in walk(nodes) if n.key == 'every_country' and n.children
              and any(x.key == 'complete_special_project' and
                      scalar(source, x.children, 'project') == 'sp:sp_lok_orbital_rocketry'
                      for _, x in walk(n.children))]
    assert len(grants) == 1, 'Orbital Rocketry must have one guarded starting grant'
    all_grants = [n for _, n in walk(nodes) if n.key == 'complete_special_project' and
                  scalar(source, n.children, 'project') == 'sp:sp_lok_orbital_rocketry']
    assert len(all_grants) == 1, 'Colony setup must not bypass the exclusions'
    for tag in ['AUR', 'KTN', 'MUN', 'PLR', 'HAR', 'KAR']:
        vm = NumericEffects()
        vm.sources.update({id(n): source for _, n in walk([grants[0]])})
        vm.country.update(tag=tag, projects=set())
        limit = child(grants[0].children, 'limit')
        if vm.condition(limit.children):
            vm.execute([n for n in grants[0].children if n.key != 'limit'])
        granted = 'sp:sp_lok_orbital_rocketry' in vm.country['projects']
        assert granted == (tag not in {'PLR', 'HAR', 'KAR'}), tag
        assert vm.country.get('lok_sat_level_interceptor', 0) == 0
        assert vm.country.get('lok_olc_civ_share', 0) == 0
        assert 'sp:sp_lok_sustained_offworld_habitation' not in vm.country['projects']


def check_assets():
    source, nodes = document('interface/lok_olc.gui')
    names = Counter(scalar(source, n.children, 'name') for _, n in walk(nodes) if n.children)
    for prefix in ['lok_olc_sat_interceptor_group', 'lok_olc_legend_interceptor_group', 'lok_olc_pie_interceptor']:
        assert names[prefix] == 1, prefix
    assert not {name: count for name, count in names.items() if name and count > 1}, 'Duplicate GUI names'
    gui_source, gui_nodes = document('common/scripted_guis/lok_olc_guis.txt')
    panel = child(child(gui_nodes, 'scripted_gui').children, 'lok_olc_panel')
    for section in ['properties', 'effects', 'triggers']:
        keys = [n.key for n in child(panel.children, section).children]
        assert len(keys) == len(set(keys)), ('Duplicate scripted GUI binding', section)
    for name in ['interceptor', 'colony']:
        with Image.open(ROOT / f'gfx/interface/olc/lok_olc_pie_{name}.png') as image:
            assert image.size == (128 * 51, 128)
    with Image.open(ROOT / 'gfx/interface/olc/lok_olc_pie_swatches.png') as image:
        assert image.size == (16 * 7, 16)
        assert image.getpixel((16 * 3 + 8, 8))[:3] == (226, 64, 52)
        assert image.getpixel((16 * 4 + 8, 8))[:3] == (160, 90, 210)
    path = ROOT / 'localisation/english/lok_olc_l_english.yml'
    raw = path.read_bytes()
    assert raw.startswith(b'\xef\xbb\xbfl_english:')
    keys = re.findall(r'^\s*([^\s:#]+):\d*\s*"', raw.decode('utf-8-sig'), re.M)
    assert len(keys) == len(set(keys)), 'Duplicate OLC localisation keys'
    assert all(k in keys for k in ['lok_country_superweapon_defense', 'lok_olc_sat_interceptor_tt', 'lok_olc.6.t'])
    # Check the cached defence refresh remains on the existing state-control hook.
    source, nodes = document('common/on_actions/LOK_on_actions.txt')
    hook = next(n for _, n in walk(nodes) if n.key == 'on_state_control_changed')
    state_scope = next(n for _, n in walk(hook.children) if n.key == 'FROM.FROM')
    assert any(n.key == 'lok_calculate_superweapon_defense' for n in state_scope.children)


def main():
    check_mechanics()
    check_startup()
    check_assets()
    print('PASS: interceptor costs, allocation, pause/resume, completion, cap, controller defence, AI, starting grants and assets.')
    print('Numeric/static regression checks only; not engine validation.')


if __name__ == '__main__':
    main()
