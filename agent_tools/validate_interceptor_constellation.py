"""Read-only satellite constellation regression checks (interceptor, solar, tiers, unlocks,
Space Centers, resource shortages, equipment, cost/efficiency modifiers, flat OLC, transport cost); run from any working directory.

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
        self.effects.update(self.load('common/scripted_effects/lok_ott_effects.txt'))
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
                        'dynamic': set(), 'states': [], 'tag': 'AUR', 'is_ai': 'no', 'techs': set()}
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
        if key == 'has_variable':
            name = self.token(node)
            return name in self.temp or name in self.scope
        if key == 'has_dynamic_modifier':
            return self.token(items[0]) in self.scope.get('dynamic', set())
        if key == 'has_country_flag':
            return self.token(node) in self.scope['flags']
        if key == 'is_special_project_completed':
            return self.token(node) in self.scope['projects']
        if key == 'has_tech':
            return self.token(node) in self.scope['techs']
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
            elif key == 'remove_dynamic_modifier':
                self.scope['dynamic'].discard(self.token(items[0]))
            elif key == 'set_technology':
                self.scope['techs'].add(items[0].key)
            elif key == 'add_equipment_to_stockpile':
                fields = {n.key: self.token(n) for n in items}
                name = 'num_equipment@' + fields['type'].removesuffix('_0')
                amount = self.number(fields['amount'])
                assert amount == amount.to_integral_value(), ('only whole units', amount)
                self.scope[name] = Decimal(self.scope.get(name, 0)) + amount
                assert self.scope[name] >= 0, ('negative stockpile', name)
            elif key == 'clear_variable':
                self.scope.pop(self.token(node), None)
            elif key == 'complete_special_project':
                self.scope['projects'].add(self.token(items[0]))
            elif key == 'lok_toast_push':
                self.events.append('toast %d' % self.number('t_toast_type'))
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
                scopes = previous.get('states', []) if key == 'every_controlled_state' else [previous.get('controller', self.country)]
                limit = child(items, 'limit')
                for scope in scopes:
                    self.scope = scope
                    if limit is None or self.condition(limit.children):
                        self.execute([n for n in items if n.key != 'limit'])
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


KINDS = ['spy', 'gps', 'relay', 'interceptor', 'solar']
BUS, MODULE = 'num_equipment@satellite_bus_equipment', 'num_equipment@habitat_module_equipment'
LEVEL = 'non_damaged_building_level@space_center'


def industry(centers=2, resources=1000, stock=100000):
    """Country values for a space industry that lacks nothing unless told otherwise."""
    return {'states': [{LEVEL: Decimal(centers)}], BUS: Decimal(stock), MODULE: Decimal(stock),
            **{'resource@' + r: Decimal(resources) for r in ['aluminium', 'oil', 'energy']}}


def check_mechanics():
    for level, cost in enumerate([400, 700, 1100, 1600, 2200, 2900, 3700, 4600, 5600, 6700]):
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
        vm.country.update(industry(), lok_olc_w_interceptor=priority)
        vm.country['modifier@lok_solar_sat_max_tier'] = Decimal(10)
        vm.run('lok_olc_init_country')
        for kind in KINDS:
            vm.run('lok_olc_start_satellite_' + kind)
            assert 'lok_sat_active_' + kind in vm.country['flags'], kind
        vm.plan()
        assert 0 <= vm.country['lok_olc_used'] <= 100
        rates = [vm.country['lok_olc_rate_' + k] for k in KINDS + ['colony', 'upgrade', 'transport']]
        assert sum(rates) == vm.country['lok_olc_used']
        assert (vm.country['lok_sat_rate_interceptor'] == 0) == (priority == 0)
        if priority == 5:
            assert len(set(rates[:5])) == 1, rates
        if priority == 10:
            assert vm.country['lok_sat_rate_interceptor'] > vm.country['lok_sat_rate_spy']
    vm = NumericEffects()
    vm.run('lok_olc_init_country')
    vm.country.update(industry())
    vm.run('lok_olc_start_satellite_interceptor')
    vm.plan()
    assert vm.country['lok_sat_rate_interceptor'] == Decimal('61.538')
    vm.country['global.num_days'] = 7
    vm.run('lok_olc_accrue')
    assert vm.country['lok_sat_progress_interceptor'] == Decimal('61.538')
    vm.run('lok_olc_cancel_satellite_interceptor')
    vm.plan()
    assert vm.country[BUS] == 100000 - 62 and vm.country['lok_olc_bus_reserve'] == Decimal('.462')
    assert vm.country['lok_olc_used'] == vm.country['lok_olc_draw_aluminium'] == 0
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
    assert vm.events == ['toast 4']
    vm.country['lok_sat_level_interceptor'] = 10
    vm.run('lok_olc_start_satellite_interceptor')
    assert 'lok_sat_active_interceptor' not in vm.country['flags']
    # Protection follows the controller even when ROOT and the owner are attackers.
    for level in [0, 1, 5]:
        defender = NumericEffects()
        defender.run('lok_olc_init_country')
        defender.country['lok_sat_level_interceptor'] = level
        defender.plan()
        assert defender.country['lok_sat_interceptor_defense'] == 2 * level
        # Building state modifiers: 2 AA levels (+2 each) and 1 Anti-ICBM Network (+20).
        state = {'controller': defender.country, 'owner': vm.country,
                 'modifier@lok_state_superweapon_defense': 24}
        vm.country['modifier@lok_country_superweapon_defense'] = 99
        vm.country['lok_sat_interceptor_defense'] = 0
        vm.scope = state
        vm.run('lok_calculate_superweapon_defense')
        assert state['lok_superweapon_defense'] == 24 + 2 * level
        defender.country['modifier@lok_country_superweapon_defense'] = 3
        vm.run('lok_calculate_superweapon_defense')
        assert state['lok_superweapon_defense'] == 27 + 2 * level
        # The state factor (Autonomous Fortification Network) multiplies the whole state defense.
        state['modifier@lok_state_superweapon_defense_factor'] = Decimal('0.25')
        vm.run('lok_calculate_superweapon_defense')
        assert state['lok_superweapon_defense'] == (27 + 2 * level) * Decimal('1.25')
        state['modifier@lok_state_superweapon_defense_factor'] = 0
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
    # AI behaviour (tiers, satellite need, colonies) is checked by agent_tools/validate_olc_ai.py.


def fresh(**country):
    vm = NumericEffects()
    vm.run('lok_olc_init_country')  # first-time set-up, then the test values, then the refresh
    vm.country.update(industry(centers=0))
    vm.country.update({k: Decimal(v) if isinstance(v, (int, float, str)) else v for k, v in country.items()})
    vm.run('lok_olc_init_country')
    vm.run('lok_olc_load_constants')
    return vm


def check_solar_and_modifiers():
    curve = [200, 350, 550, 800, 1100, 1450, 1850, 2300, 2800, 3350]
    # Unlocks: no research = no tiers; techs add tiers; clamped to the 10-tier maximum.
    for bonus, unlocked in [(0, 0), (4, 4), (7, 7), (10, 10), (12, 10)]:
        vm = fresh(**{'modifier@lok_solar_sat_max_tier': bonus})
        assert vm.country['lok_sat_unlocked_solar'] == unlocked, bonus
        assert vm.country['lok_sat_unlocked_spy'] == 10
        vm.country['lok_sat_level_solar'] = Decimal(max(unlocked - 1, 0))
        vm.run('lok_olc_start_satellite_solar')
        assert ('lok_sat_active_solar' in vm.country['flags']) == (unlocked > 0), bonus
        vm.country['flags'].discard('lok_sat_active_solar')
        vm.country['lok_sat_level_solar'] = Decimal(unlocked)
        vm.run('lok_olc_start_satellite_solar')
        assert 'lok_sat_active_solar' not in vm.country['flags'], bonus
    # Costs: shared curve; type and all-constellation cost modifiers add up.
    for level, cost in enumerate(curve):
        for type_mod, all_mod, factor in [(0, 0, 1), ('-0.5', 0, '0.5'), ('-0.5', '-0.1', '0.4'), ('-2', 0, 0)]:
            vm = fresh(**{'modifier@lok_solar_sat_max_tier': 10, 'modifier@lok_solar_sat_cost_factor': type_mod,
                          'modifier@lok_sat_cost_factor': all_mod, 'lok_sat_level_solar': level})
            vm.run('lok_olc_start_satellite_solar')
            expected = max(1, (Decimal(cost) * Decimal(factor)).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
            assert vm.country['lok_sat_cost_solar'] == expected, (level, type_mod, all_mod)
    # A cost reduction during a tier applies at once and keeps the progress.
    vm = fresh(**{'modifier@lok_solar_sat_max_tier': 10})
    vm.run('lok_olc_start_satellite_solar')
    assert vm.country['lok_sat_cost_solar'] == 200
    vm.country['lok_sat_progress_solar'] = Decimal(150)
    vm.country['modifier@lok_solar_sat_cost_factor'] = Decimal('-0.5')
    vm.run('lok_olc_resolve')
    assert vm.country['lok_sat_level_solar'] == 1 and vm.events == ['toast 5']
    vm.plan()
    assert vm.country['lok_sat_cost_solar'] == 175  # tier 2 (350) at -50%
    # Effects: per tier = base x (1 + type efficiency + all-constellation efficiency).
    vm = fresh(**{'lok_sat_level_solar': 4, 'lok_sat_level_spy': 2,
                  'modifier@lok_solar_sat_efficiency': '0.2', 'modifier@lok_sat_efficiency': '0.1'})
    vm.plan()
    assert vm.country['lok_sat_solar_energy_per_tier'] == Decimal('-0.065')
    assert vm.country['lok_sat_solar_energy'] == Decimal('-0.26')
    assert vm.country['lok_sat_spy_intel_per_tier'] == Decimal('0.055')
    assert vm.country['lok_sat_spy_intel'] == Decimal('0.11')
    assert vm.country['lok_sat_eff_solar'] == Decimal('0.3')
    assert 'lok_space_exploitation' in vm.country['dynamic']
    assert vm.number('modifier@factory_energy_consumption') == Decimal('-0.26')
    vm = fresh(**{'lok_sat_level_interceptor': 10, 'modifier@lok_interceptor_sat_efficiency': '0.5'})
    vm.plan()
    assert vm.country['lok_sat_interceptor_defense'] == 30
    # Flat OLC is used first and draws no resources; flat and % production modifiers combine.
    vm = fresh(**{'modifier@lok_solar_sat_max_tier': 10, 'modifier@lok_olc_flat': 50})
    vm.run('lok_olc_start_satellite_solar')
    vm.plan()
    assert vm.country['lok_olc_theoretical'] == 50
    assert vm.country['lok_olc_used'] == Decimal('30.769')
    assert all(vm.country['lok_olc_draw_' + r] == 0 for r in RESOURCES)
    vm = fresh(**{'modifier@lok_solar_sat_max_tier': 10, 'modifier@lok_olc_flat': 20,
                  'states': [{LEVEL: Decimal(2)}, {LEVEL: Decimal(0)}, {LEVEL: Decimal(1)}],
                  'modifier@lok_olc_center_output': 10, 'modifier@lok_olc_center_output_factor': '0.5'})
    vm.run('lok_olc_start_satellite_solar')
    vm.plan()
    assert vm.country['lok_olc_centers'] == 3
    assert vm.country['lok_olc_center_output_total'] == 90
    assert vm.country['lok_olc_theoretical'] == 290
    assert vm.country['lok_olc_draw_aluminium'] == 2  # (30.769 - 20) / 270 x 30, rounded up
    # Orbital troop transport cost.
    for count, modifier, cost in [(10, 0, 50), (10, '-0.3', 35), (1, '-0.99', 1), (0, 0, 0)]:
        vm = fresh(**{'modifier@lok_ott_cost_factor': modifier})
        vm.temp['t_ott_count'] = Decimal(count)
        vm.run('lok_ott_compute_cost')
        assert vm.country['lok_ott_cost'] == cost, (count, modifier)


RESOURCES = ['aluminium', 'oil', 'energy']


def launching(priorities=None, **values):
    """Every satellite type in progress at tier 10 cost (demand 515 or more per type)."""
    vm = fresh(**{'modifier@lok_solar_sat_max_tier': 10, **{'lok_sat_level_' + k: 9 for k in KINDS}, **values})
    for kind in KINDS:
        vm.run('lok_olc_start_satellite_' + kind)
        vm.country['lok_olc_w_' + kind] = Decimal((priorities or {}).get(kind, 5))
    vm.plan()
    return vm


def check_centers():
    draw = lambda vm: [vm.country['lok_olc_draw_' + r] for r in RESOURCES]
    # Full use: 50 OLC and 10 of each resource per center, shown by the national spirit.
    vm = launching(**industry(centers=2))
    assert vm.country['lok_olc_used'] == 100 and draw(vm) == [20, 20, 20]
    assert vm.country['lok_olc_limit'] == 1
    assert vm.number('modifier@country_resource_cost_oil') == 20
    # No program at work: nothing is used and the spirit is gone.
    vm = fresh(**industry(centers=2))
    vm.plan()
    assert vm.country['lok_olc_used'] == 0 and draw(vm) == [0, 0, 0] and vm.country['lok_olc_limit'] == 7
    assert 'lok_space_exploitation' not in vm.country['dynamic']
    # The spirit is attached for resource use alone, without any completed tier.
    vm = fresh(**industry(centers=1))
    vm.run('lok_olc_start_satellite_spy')
    vm.plan()
    assert 'lok_space_exploitation' in vm.country['dynamic'] and draw(vm) == [7, 7, 7]  # 30.769 / 50 x 10
    # No centers: no OLC, centers are the limit.
    vm = launching(**industry(centers=0))
    assert vm.country['lok_olc_theoretical'] == 0 and vm.country['lok_olc_limit'] == 1
    # Reusable Rocketry halves aluminium and oil only; Atomic Rocketry and the Aurelian focus add output.
    vm = fresh(**industry(centers=2))
    vm.country['projects'] |= {'sp:sp_lok_reusable_rocketry', 'sp:sp_lok_atomic_rocketry'}
    vm.country['flags'].add('lok_olc_aur_mil_bonus')
    vm.run('lok_olc_init_country')
    for kind in KINDS[:4]:
        vm.country['lok_sat_level_' + kind] = Decimal(9)
        vm.run('lok_olc_start_satellite_' + kind)
    vm.plan()
    assert vm.country['lok_olc_center_output_total'] == Decimal('72.5') and vm.country['lok_olc_used'] == 145
    assert draw(vm) == [10, 10, 20]
    # Flat and % usage modifiers, never below zero.
    vm = launching(**industry(centers=2), **{'modifier@lok_olc_center_energy': 5, 'modifier@lok_olc_center_energy_factor': '-0.2',
                                             'modifier@lok_olc_center_aluminium': -50})
    assert draw(vm) == [0, 20, 24]
    # Shortages: the average share of the three resources scales the output; the lowest is the limit.
    for number, name in enumerate(RESOURCES, 2):
        for supply, used in [(0, 66.667), (-30, 66.667), (5, 75), (15, 91.667)]:
            vm = launching(**dict(industry(centers=2), **{'resource@' + name: supply}))
            held = max(supply, 0)
            wanted = [held if r == name else 20 for r in RESOURCES]
            right = lambda: abs(float(vm.country['lok_olc_used']) - used) < .1 and draw(vm) == wanted
            assert right() and vm.country['lok_olc_limit'] == number, (name, supply, vm.country['lok_olc_used'], draw(vm))
            assert abs(vm.country['lok_olc_met_' + name] - Decimal(held) / 20) < Decimal('.001')
            # A week later the surplus is 0 because we use it: the output must not swing.
            for week in range(1, 4):
                for r in RESOURCES:
                    vm.country['resource@' + r] = (supply if r == name else 1000) - vm.country['lok_olc_draw_' + r]
                vm.country['global.num_days'] = Decimal(7 * week)
                vm.plan()
                assert right(), (week, name, supply)
            # Pausing and resuming on one day must not lose OLC although the surplus is not updated yet.
            for kind in KINDS:
                vm.run('lok_olc_cancel_satellite_' + kind)
            vm.plan()
            assert draw(vm) == [0, 0, 0]
            for kind in KINDS:
                vm.run('lok_olc_start_satellite_' + kind)
            vm.plan()
            assert right()
    # Only a lack of all three stops the centers. Two partial shortages add up.
    vm = launching(**industry(centers=2, resources=0))
    assert vm.country['lok_olc_used'] == 0 and draw(vm) == [0, 0, 0]
    vm = launching(**dict(industry(centers=2), **{'resource@aluminium': 10, 'resource@oil': 5}))
    assert abs(vm.country['lok_olc_used'] - Decimal('58.333')) < Decimal('.1') and draw(vm) == [10, 5, 20]
    # A resource that is not used counts as met.
    vm = launching(**dict(industry(centers=2, resources=0), **{'modifier@lok_olc_center_oil': -50}))
    assert abs(vm.country['lok_olc_used'] - Decimal('33.333')) < Decimal('.1')


def check_equipment():
    # A small stock caps the constellations, shared by priority; OLC goes unused.
    vm = launching(**dict(industry(centers=2), **{BUS: 30}))
    rates = [vm.country['lok_olc_rate_' + k] for k in KINDS]
    assert rates == [6] * 5 and vm.country['lok_olc_limit'] == 5 and 'lok_olc_short_buses' in vm.country['flags']
    vm = launching({'spy': 10, 'gps': 5, 'relay': 0, 'interceptor': 0, 'solar': 0}, **dict(industry(centers=2), **{BUS: 30}))
    assert [round(vm.country['lok_olc_rate_' + k]) for k in KINDS] == [20, 10, 0, 0, 0]
    # OLC scarcer than the stock: the centers are the limit, not the buses.
    vm = launching(**dict(industry(centers=1), **{BUS: 60}))
    assert vm.country['lok_olc_used'] == 50 and vm.country['lok_olc_limit'] == 1
    assert 'lok_olc_short_buses' not in vm.country['flags']
    # Every unit of progress costs one bus, whatever the length of the updates; stock never goes negative.
    for days in [[7] * 6, [1] * 42, [3, 4] * 6, [2, 5, 1, 6] * 3]:
        vm = launching(**dict(industry(centers=2), **{BUS: 137}))
        day = 0
        for step in days:
            day += step
            vm.temp = {}
            vm.country['global.num_days'] = Decimal(day)
            if day % 7 == 0:
                vm.country['lok_olc_week_day'] = Decimal(day)
                vm.country[BUS] += 20
            vm.run('lok_olc_load_constants')
            vm.run('lok_olc_accrue')
            vm.country['lok_olc_last_day'] = Decimal(day)
            vm.plan()
        gained = sum(vm.country['lok_sat_progress_' + k] for k in KINDS)
        spent = 137 + 20 * 6 - vm.country[BUS] - vm.country['lok_olc_bus_reserve']
        assert abs(gained - spent) < 1, (days[:4], gained, spent)
        assert gained > 225, (days[:4], gained)  # Nearly all of it is used; only the last delivery waits.
        assert 0 <= vm.country['lok_olc_bus_reserve'] < 1
    # Start of the game: a center, and the equipment (twice as much for Roqualia).
    for tag, amount in [('GAL', 250), ('ROQ', 500)]:
        vm = NumericEffects()
        vm.country['tag'] = tag
        vm.run('lok_olc_init_country')
        assert 'lok_space_center_tech' in vm.country['techs']
        vm.effects = dict(vm.effects)
        grant = vm.effects['lok_olc_grant_start_industry'].children
        assert child(grant, 'capital_scope') is not None
        vm.execute([n for n in grant if n.key != 'capital_scope'])
        assert vm.country[BUS] == vm.country[MODULE] == amount


def check_definitions():
    source, nodes = document('common/buildings/lok_buildings.txt')
    center = child(child(nodes, 'buildings').children, 'space_center').children
    assert scalar(source, center, 'base_cost') == '25000' and scalar(source, center, 'icon_frame') == '38'
    source, nodes = document('common/units/equipment/lok_space_equipment.txt')
    equipment = child(nodes, 'equipments').children
    for name, cost in [('satellite_bus', '4'), ('habitat_module', '6')]:
        assert child(equipment, name + '_equipment') is not None
        assert scalar(source, child(equipment, name + '_equipment_0').children, 'build_cost_ic') == cost
        with Image.open(ROOT / f'gfx/interface/olc/equipment/{name}_equipment.png') as image:
            assert image.size == (146, 60)
    source, nodes = document('common/technologies/LOK_special_projects_tech.txt')
    tech = child(child(nodes, 'technologies').children, 'lok_space_center_tech')
    text = source[tech.start:tech.end]
    assert all(k in text for k in ['space_center', 'satellite_bus_equipment_0', 'habitat_module_equipment_0'])
    # Nothing of the factory sliders is left in files the game reads.
    old = re.compile(r'lok_olc_(per_(civ|mil)|from_(civs|mils)_factor|factor|factory_draw|(civ|mil)_(share|alloc|pool|minus|plus|bar|frame|text|label)|(civs|mils)_in_use|share_bar)\b')
    for folder in ['common', 'interface', 'events', 'localisation', 'history']:
        for path in (ROOT / folder).rglob('*'):
            if path.suffix in {'.txt', '.yml', '.gui', '.gfx'}:
                found = old.search(path.read_text(encoding='utf-8-sig', errors='replace'))
                assert not found, (path.name, found.group())


def check_startup():
    # Orbital Rocketry is granted in country history (no popup), never by an on-action effect.
    source, nodes = document('common/on_actions/LOK_on_actions.txt')
    all_grants = [n for _, n in walk(nodes) if n.key == 'complete_special_project' and
                  scalar(source, n.children, 'project') == 'sp:sp_lok_orbital_rocketry']
    assert not all_grants, 'Orbital Rocketry must be granted in history, not on startup'
    inits = [n for _, n in walk(nodes) if n.key == 'every_country' and n.children
             and any(x.key == 'lok_olc_init_country' for x in n.children)]
    assert len(inits) == 1, 'One starting OLC initialisation'
    limit = source[child(inits[0].children, 'limit').start:child(inits[0].children, 'limit').end]
    assert 'is_special_project_completed = sp:sp_lok_orbital_rocketry' in limit
    excluded = {'PLR', 'HAR', 'KAR', 'MUN', 'XEN'}
    history = ROOT / 'history' / 'countries'
    tags = set()
    for path in history.glob('*.txt'):
        tag = path.name[:3]
        tags.add(tag)
        hsource, hnodes = document(str(path.relative_to(ROOT)))
        granted = any(n.key == 'complete_special_project' and
                      scalar(hsource, n.children, 'project') == 'sp:sp_lok_orbital_rocketry'
                      for n in hnodes)
        assert granted == (tag not in excluded), path.name
        assert not any(n.key == 'complete_special_project' and
                       scalar(hsource, n.children, 'project') == 'sp:sp_lok_sustained_offworld_habitation'
                       for n in hnodes) or tag in {'ROQ', 'GAL', 'KTN'}, path.name
    assert excluded <= tags


def check_assets():
    source, nodes = document('interface/LOK_ui_olc.gui')
    names = Counter(scalar(source, n.children, 'name') for _, n in walk(nodes) if n.children)
    for kind in ['interceptor', 'solar']:
        for prefix in ['lok_olc_sat_%s_group', 'lok_olc_legend_%s_group', 'lok_olc_pie_%s']:
            assert names[prefix % kind] == 1, prefix % kind
    for kind in KINDS:
        assert names['lok_olc_sat_%s_text_locked' % kind] == 1, kind
    assert not {name: count for name, count in names.items() if name and count > 1}, 'Duplicate GUI names'
    gui_source, gui_nodes = document('common/scripted_guis/lok_olc_guis.txt')
    panel = child(child(gui_nodes, 'scripted_gui').children, 'lok_olc_panel')
    for section in ['properties', 'effects', 'triggers']:
        keys = [n.key for n in child(panel.children, section).children]
        assert len(keys) == len(set(keys)), ('Duplicate scripted GUI binding', section)
    for name in ['interceptor', 'solar', 'colony']:
        with Image.open(ROOT / f'gfx/interface/olc/lok_olc_pie_{name}.png') as image:
            assert image.size == (128 * 51, 128)
    with Image.open(ROOT / 'gfx/interface/olc/lok_olc_pie_swatches.png') as image:
        assert image.size == (16 * 9, 16)
        assert image.getpixel((16 * 3 + 8, 8))[:3] == (226, 64, 52)
        assert image.getpixel((16 * 4 + 8, 8))[:3] == (160, 90, 210)
        assert image.getpixel((16 * 8 + 8, 8))[:3] == (195, 176, 145)
    path = ROOT / 'localisation/english/global/LOK_olc_l_english.yml'
    raw = path.read_bytes()
    assert raw.startswith(b'\xef\xbb\xbfl_english:')
    keys = re.findall(r'^\s*([^\s:#]+):\d*\s*"', raw.decode('utf-8-sig'), re.M)
    assert len(keys) == len(set(keys)), 'Duplicate OLC localisation keys'
    assert all(k in keys for k in ['lok_country_superweapon_defense', 'lok_olc_sat_interceptor_tt', 'lok_interceptor_satellites',
                                   'lok_olc_sat_solar_tt', 'lok_olc_legend_solar', 'lok_solar_satellites'])
    # Every custom OLC modifier has a name and a description, and is synchronised for modifier@.
    mod_source, mod_nodes = document('common/modifier_definitions/lok_olc_modifier_definitions.txt')
    tokens = set((ROOT / 'common/synchronized_dynamic_tokens/synchronized_dynamic_tokens.txt').read_text(encoding='utf-8-sig').split())
    for node in mod_nodes:
        assert node.key in keys and node.key + '_desc' in keys, node.key
        assert node.key in tokens, node.key
    # Check the cached defence refresh remains on the existing state-control hook.
    source, nodes = document('common/on_actions/LOK_on_actions.txt')
    hook = next(n for _, n in walk(nodes) if n.key == 'on_state_control_changed')
    state_scope = next(n for _, n in walk(hook.children) if n.key == 'FROM.FROM')
    assert any(n.key == 'lok_calculate_superweapon_defense' for n in state_scope.children)


def main():
    check_mechanics()
    check_solar_and_modifiers()
    check_centers()
    check_equipment()
    check_definitions()
    check_startup()
    check_assets()
    print('PASS: constellation costs (10 tiers), allocation, pause/resume, completion, cap, tech unlocks, cost and\n'
          'efficiency stacking, solar effect, Space Centers, resource use and shortages, equipment, flat OLC, transport\n'
          'cost, controller defence, starting grants and assets.')
    print('Numeric/static regression checks only; not engine validation.')


if __name__ == '__main__':
    main()
