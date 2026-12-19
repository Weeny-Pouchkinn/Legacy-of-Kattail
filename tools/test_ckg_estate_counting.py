"""Replay the source tally prefix across repeated weekly estate refreshes.

This focused model covers only the arithmetic, variable lifetimes and scopes used
by the tally prefix and weekly iterator. It is not a HOI4 engine emulator. In
particular, temporary variables survive scripted calls within one weekly pulse.
Variable references are case-folded, as observed in the serialized save; iterator
bindings retain their given spelling to stress that boundary. Production iterators
must be lowercase. Native clear/resize semantics are modeled without treating a
same-size resize as a reset.
Run with: python -B tools/test_ckg_estate_counting.py
"""
from __future__ import annotations

import re
import unittest

from validate_ckg import ROOT, child, load, parse, scalar


class TallyReplay:
    def __init__(self):
        self.source, nodes = load('common/scripted_effects/CKG_nobles_effects.txt')
        self.effects = {n.key: n.children for n in nodes}
        self.temps = {}
        self.states = []
        self.country = {'ckg_delegations': [113, 101, 103], 'ckg_accepted_houses_array': [101, 103],
                        'ckg_crown_authority': 1}
        constants, _ = load('common/script_constants/CKG_nobles_constants.txt')
        for k, v in re.findall(r'([a-z_]+) = (-?[0-9.]+)', constants):
            self.country['constant:ckg_nobles.' + k] = float(v)
        for h in self.country['ckg_delegations']:
            self.country.setdefault('noble_house_expected_states_array', [0]*118)[h] = 5
            self.country.setdefault('noble_house_opinion_array', [0]*118)[h] = 1 if h == 113 else .75

    def address(self, token, scope):
        token = token.lower()
        target = self.country if token.startswith(('prev.', 'root.')) else scope
        name = token.split('.', 1)[-1] if token.startswith(('prev.', 'root.')) else token
        if '^' in name:
            name, index = name.split('^', 1)
            return target.setdefault(name, [0] * 118), int(self.value(index, scope))
        return target, name

    def value(self, token, scope):
        token = token.lower()
        if re.fullmatch(r'-?\d+(?:\.\d+)?', token):
            return float(token)
        if token in self.temps:
            return self.temps[token]
        target, key = self.address(token, scope)
        return target[key] if isinstance(target, list) else target.get(key, 0)

    def condition(self, source, nodes, scope):
        for n in nodes:
            if n.key == 'check_variable':
                c = n.children[0]
                a, b = self.value(c.key, scope), self.value(source[c.value_start:c.end], scope)
                assert c.op in ['=', '<', '>'], c.op
                if not {'=': a == b, '<': a < b, '>': a > b}[c.op]:
                    return False
            elif n.key == 'OR':
                if not any(self.condition(source, [item], scope) for item in n.children):
                    return False
            elif n.key == 'NOT':
                if self.condition(source, n.children, scope):
                    return False
            elif n.key in ('has_state_flag','has_country_flag'):
                if not scope.get(source[n.value_start:n.end]):
                    return False
            elif n.key == 'has_idea':
                if source[n.value_start:n.end] not in self.country.get('ideas', set()):
                    return False
            elif n.key == 'has_dynamic_modifier':
                return False
            elif n.key == 'is_in_array':
                array = scalar(source, n.children, 'array')
                target, key = self.address(array, scope)
                if self.value(scalar(source, n.children, 'value'), scope) not in target[key]:
                    return False
            else:
                raise AssertionError(('unsupported tally condition', n.key))
        return True

    def run(self, source, nodes, scope):
        branch = False
        for n in nodes:
            key = n.key
            if key in ('subtract_from_variable', 'subtract_from_temp_variable', 'multiply_temp_variable',
                       'divide_variable', 'divide_temp_variable', 'add_to_temp_variable'):
                c = n.children[0]
                value = self.value(source[c.value_start:c.end], scope)
                dst, idx = (self.temps, c.key) if 'temp' in key else self.address(c.key, scope)
                op = key.split('_')[0]
                dst[idx] = {'subtract': lambda a: a-value, 'add': lambda a: a+value,
                            'multiply': lambda a: a*value, 'divide': lambda a: a/value}[op](dst[idx])
            elif key in ('round_variable', 'round_temp_variable'):
                name = source[n.value_start:n.end]
                dst, idx = (self.temps, name) if 'temp' in key else self.address(name, scope)
                dst[idx] = int(dst[idx]+.5)
            elif key in ['set_variable', 'add_to_variable', 'multiply_variable', 'set_temp_variable']:
                c = n.children[0]
                amount = self.value(source[c.value_start:c.end], scope)
                if key == 'set_temp_variable':
                    self.temps[c.key.lower()] = amount
                else:
                    target, name = self.address(c.key, scope)
                    old = target[name] if isinstance(target, list) else target.get(name, 0)
                    target[name] = amount if key == 'set_variable' else old + amount if key == 'add_to_variable' else old * amount
            elif key == 'clear_array':
                target, name = self.address(source[n.value_start:n.end], scope)
                target[name] = []
            elif key == 'resize_array':
                target, name = self.address(scalar(source, n.children, 'array'), scope)
                size = int(self.value(scalar(source, n.children, 'size'), scope))
                value = self.value(scalar(source, n.children, 'value') or '0', scope)
                old = target.get(name, [])
                target[name] = old[:size] + [value] * max(0, size - len(old))
            elif key == 'if':
                branch = self.condition(source, child(n.children, 'limit').children, scope)
                if branch:
                    self.run(source, [c for c in n.children if c.key != 'limit'], scope)
            elif key == 'else':
                if not branch:
                    self.run(source, n.children, scope)
            elif key == 'for_loop_effect':
                start, end = [int(scalar(source, n.children, k)) for k in ['start', 'end']]
                assert 0 < end - start < 20
                variable = scalar(source, n.children, 'value')
                stop = scalar(source, n.children, 'break') or 'break'
                for i in range(start, end):
                    if self.temps.get(stop, 0):
                        break
                    self.temps[variable] = i
                    self.run(source, [c for c in n.children if c.key not in ['start', 'end', 'value', 'break']], scope)
            elif key == 'while_loop_effect':
                iterations = 0
                stop = scalar(source, n.children, 'break') or 'break'
                while not self.temps.get(stop, 0) and self.condition(source, child(n.children, 'limit').children, scope):
                    assert iterations < 32, 'counter loop did not terminate'
                    self.run(source, [c for c in n.children if c.key not in ['limit', 'break']], scope)
                    iterations += 1
            elif key == 'every_owned_state':
                for state in self.states:
                    if self.condition(source, child(n.children, 'limit').children, state):
                        self.run(source, [x for x in n.children if x.key != 'limit'], state)
            elif key == 'for_each_loop':
                array = scalar(source, n.children, 'array').lower()
                variable = scalar(source, n.children, 'value')
                stop = scalar(source, n.children, 'break') or 'break'
                for item in self.country[array]:
                    if self.temps.get(stop, 0):
                        break
                    self.temps[variable] = item
                    self.run(source, [c for c in n.children if c.key not in ['array', 'value', 'break']], scope)
            elif key in ('clamp_variable', 'clamp_temp_variable'):
                var = scalar(source, n.children, 'var')
                target, name = (self.temps, var) if key == 'clamp_temp_variable' else self.address(var, scope)
                low, high = [float(scalar(source, n.children, k) or 'inf') for k in ['min', 'max']]
                target[name] = min(high, max(low, target[name]))
            elif key == 'else_if':
                branch = False
            elif key in ('set_country_flag', 'clr_country_flag'):
                scope[source[n.value_start:n.end]] = key == 'set_country_flag'
            elif key == 'mark_focus_tree_layout_dirty':
                scope['layout_updates'] = scope.get('layout_updates', 0) + 1
            elif key in ('add_ideas', 'remove_ideas'):
                ideas = self.country.setdefault('ideas', set())
                (ideas.add if key == 'add_ideas' else ideas.remove)(source[n.value_start:n.end])
            elif key in self.effects:
                self.run(source, self.effects[key], scope)
            elif key not in ('add_dynamic_modifier', 'remove_dynamic_modifier', 'force_update_dynamic_modifier', 'else_if'):
                raise AssertionError(key)

    def refresh(self, weekly=False):
        self.run(self.source, self.effects['CKG_weekly_estates' if weekly else 'CKG_refresh_houses'], self.country)
        return self.country


class EstateTests(unittest.TestCase):
    def setUp(self):
        self.m = TallyReplay()
        self.m.states = [{'substate_id': h, 'CKG_allocated': True, 'state_population_k': 500,
                          'building_level@industrial_complex': 1, 'building_level@dockyard': 1,
                          'building_level@arms_factory': 1} for h in [101]*5+[103]*5+[113]]

    def test_minister_weight(self):
        c = self.m.country
        key = 'modifier@ckg_pawlissier_influence_factor'
        for bonus in (0, .1, .2, 0, -1.2):
            c[key] = bonus
            self.m.refresh()
            self.assertEqual(c['ckg_base_weight'][101], 17.5)
            self.assertAlmostEqual(c['ckg_weight'][101], 17.5 * max(0, 1 + bonus))
            self.assertEqual(c['ckg_weight'][103], 17.5)
            self.assertEqual(c['ckg_weight'][113], 3.5)
            self.assertEqual(len(c['ckg_seat_owner']), 300)

    def test_influence_majority(self):
        self.m.country['modifier@ckg_pawlissier_influence_factor'] = .3
        self.assertEqual(self.m.refresh()['ckg_overmighty_house_id'], 101)
        self.m.country['modifier@ckg_pawlissier_influence_factor'] = 0
        self.assertEqual(self.m.refresh()['ckg_overmighty_house_id'], 0)

    def test_surplus_grant(self):
        # Run the actual recipient branch before the holding changes.
        m = self.m
        branch = next(n for n in m.effects['CKG_transfer_estate'] if n.key == 'else')
        effects = child(branch.children, 'ROOT').children
        c = m.country
        for before, demand, expected in [(4,5,5), (5,5,6), (6,6,7), (9,10,10), (12,10,11)]:
            m.temps['substate_id_temp'] = 101
            c['noble_house_states_array'] = [0]*118
            c['noble_house_states_array'][101] = before
            c['noble_house_expected_states_array'][101] = demand
            c['noble_house_opinion_array'][101] = .5
            m.run(m.source, effects, c)
            self.assertEqual(c['noble_house_expected_states_array'][101], expected)
            self.assertEqual(c['noble_house_opinion_array'][101], .51)

    def test_petition_options(self):
        source, nodes = load('events/CKG_petitions.txt')
        events = [e for e in nodes if e.key == 'country_event']
        c = self.m.country
        c.update(ckg_petition_a=101, ckg_petition_b=103)
        for option, expected in zip([n for n in events[0].children if n.key == 'option'],
                                    [(.55,.4), (.4,.55), (.4,.4)]):
            for h in (101,103):
                c['noble_house_opinion_array'][h] = .5
            self.m.run(source, child(option.children, 'hidden_effect').children, c)
            self.assertEqual(tuple(c['noble_house_opinion_array'][h] for h in (101,103)), expected)
        accept = child(events[1].children, 'option')
        for h, increase in ((101,5), (106,10)):
            c.update(ckg_petition_a=h, ckg_petition_increase=increase)
            c['noble_house_expected_states_array'][h] = 12
            self.m.run(source, child(accept.children, 'hidden_effect').children, c)
            self.assertEqual(c['noble_house_expected_states_array'][h], 12+increase)

    def test_repeat(self):
        self.m.states.append({'building_level@arms_factory': 900})
        for i in range(10):
            c = self.m.refresh()
            self.assertEqual(c['ckg_total'], 38.5)
            self.assertEqual(c['noble_house_states_array'][101], 5)
            self.assertAlmostEqual(c['ckg_support'], 8.5/11)
            self.assertEqual(len(c['ckg_seat_owner']), 300)
            self.assertEqual(len(c['tai_estates_seat_frame']), 300)
            self.assertEqual(c['ckg_seats'][113], 27)

    def test_overreach(self):
        self.m.states[0]['substate_id'] = 113
        c = self.m.refresh()
        self.assertEqual(c['ckg_penalty'], -.1)
        self.assertEqual(c['ckg_weekly'][101], -.02)
        self.assertEqual(c['ckg_weekly'][103], -.01)
        self.assertEqual(c['noble_house_opinion_array'][101], .75)
        self.m.refresh(True)
        self.assertAlmostEqual(c['noble_house_opinion_array'][101], .73)
        self.assertAlmostEqual(c['noble_house_opinion_array'][103], .74)
        c['modifier@ckg_crownland_capacity'] = 1
        self.assertEqual(self.m.refresh()['ckg_excess'], 0)

    def test_majority(self):
        self.m.states = self.m.states[:10]
        for opinion in (.499, .5, .501):
            for h in (101, 103):
                self.m.country['noble_house_opinion_array'][h] = opinion
            c = self.m.refresh()
            self.assertEqual(c['ckg_support_weight'] > c['ckg_half_weight'], opinion > .5)
            self.assertEqual(c['ckg_overmighty_house_id'], 0)

    def test_overmighty(self):
        self.m.states[5]['substate_id'] = 101
        c = self.m.refresh()
        self.assertIn('CKG_overmighty_house', c['ideas'])
        self.assertEqual(c['ckg_overmighty_house_id'], 101)
        self.assertEqual(c['ckg_weekly'][101], 0)
        self.assertEqual(c['ckg_weekly'][103], -.02)
        self.m.refresh(True)
        self.assertAlmostEqual(c['noble_house_opinion_array'][103], .73)
        self.m.states[5]['substate_id'] = 103
        self.m.refresh()
        self.assertNotIn('CKG_overmighty_house', c['ideas'])
        self.assertEqual(c['ckg_weekly'][103], 0)
        self.m.states = self.m.states[-1:]
        self.assertEqual(self.m.refresh()['ckg_overmighty_house_id'], 0)

    def test_layout_only_on_map_change(self):
        c = self.m.refresh(True)
        self.assertEqual(c.get('layout_updates', 0), 0)
        c['CKG_map_changed'] = True
        self.m.refresh(True)
        self.assertEqual(c['layout_updates'], 1)
        self.assertFalse(c['CKG_map_changed'])
        self.m.refresh(True)
        self.assertEqual(c['layout_updates'], 1)

    def test_chamber(self):
        for opinion in (0, .01, .5, .57, .75, 1):
            self.m.country['noble_house_opinion_array'][101] = opinion
            c = self.m.refresh()
            owners, frames = c['ckg_seat_owner'], c['tai_estates_seat_frame']
            self.assertEqual(len(owners), 300)
            self.assertEqual(len(frames), 300)
            self.assertEqual(owners[:27], [113]*27)
            self.assertEqual([i > 17 for i in frames], sorted(i > 17 for i in frames))
            for h, frame in zip(owners, frames):
                self.assertEqual((frame-1) % 17 + 101, h)
            for h in (101, 103, 113):
                self.assertEqual(owners.count(h), c['ckg_seats'][h])

    def test_weights(self):
        self.m.states = self.m.states[4:6]
        self.m.country['noble_house_opinion_array'][101] = .57
        self.assertAlmostEqual(self.m.refresh()['ckg_votes'][101], .285)
        for approval in (0, .50, 2/3, 1):
            for h in (101, 103):
                self.m.country['noble_house_opinion_array'][h] = approval
            self.assertAlmostEqual(self.m.refresh()['ckg_base_pp'], 3*approval)
        self.m.states = []
        self.assertEqual(self.m.refresh()['ckg_seat_owner'], [])
        self.assertEqual(self.m.country['ckg_support'], 0)


if __name__ == '__main__':
    unittest.main()
