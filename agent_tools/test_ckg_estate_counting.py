"""Replay the source tally prefix across repeated weekly estate refreshes.

This focused model covers only the arithmetic, variable lifetimes and scopes used
by the tally prefix and weekly iterator. It is not a HOI4 engine emulator. In
particular, temporary variables survive scripted calls within one weekly pulse.
Variable references are case-folded, as observed in the serialized save; iterator
bindings retain their given spelling to stress that boundary. Production iterators
must be lowercase. Native clear/resize semantics are modeled without treating a
same-size resize as a reset.
Run with: python -B agent_tools/test_ckg_estate_counting.py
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
            self.country.setdefault('noble_house_expected_states_array', [0]*133)[h] = 5
            self.country.setdefault('noble_house_opinion_array', [0]*133)[h] = 1 if h == 113 else .75

    def address(self, token, scope):
        token = token.lower()
        target = self.country if token.startswith(('prev.', 'root.')) else scope
        name = token.split('.', 1)[-1] if token.startswith(('prev.', 'root.')) else token
        if '^' in name:
            name, index = name.split('^', 1)
            return target.setdefault(name, [0] * 133), int(self.value(index, scope))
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

    def test_estate_efficiency_tracks_opinion(self):
        for opinion in (0, .125, .5, .675, 1):
            self.m.country['noble_house_opinion_array'][101] = opinion
            self.m.refresh()
            for state in self.m.states[:5]:
                self.assertAlmostEqual(state['ckg_estate_penalty'], opinion - 1)
            self.assertNotIn('ckg_estate_penalty', self.m.states[-1])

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
            m.temps['ckg_grant_change'] = .01
            c['noble_house_states_array'] = [0]*133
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
            self.assertEqual([i > 32 for i in frames], sorted(i > 32 for i in frames))
            for h, frame in zip(owners, frames):
                self.assertEqual((frame-1) % 32 + 101, h)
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


class ArmyReplay(TallyReplay):
    """Run the actual army script branches, recording native rewards without an engine."""
    def __init__(self):
        super().__init__()
        self.source, nodes = load('common/scripted_effects/CKG_army.txt')
        self.effects = {n.key: n.children for n in nodes}
        self.tech = self.designer = False
        self.rewards = []
        self.call('CKG_define_stances')

    def call(self, key):
        self.run(self.source, self.effects[key], self.country)

    def condition(self, source, nodes, scope):
        for n in nodes:
            if n.key == 'has_tech':
                return self.tech
            if n.key == 'has_dlc':
                return self.designer
        return super().condition(source,nodes,scope)

    def run(self, source, nodes, scope):
        matched = False
        for n in nodes:
            if n.key in ('if','else_if','else'):
                if n.key == 'if':
                    matched = False
                if not matched and (n.key == 'else' or self.condition(source,child(n.children,'limit').children,scope)):
                    matched = True
                    self.run(source,[x for x in n.children if x.key != 'limit'],scope)
            elif n.key == 'add_to_array':
                dst,idx = self.address(scalar(source,n.children,'array'),scope)
                dst[idx].append(self.value(scalar(source,n.children,'value'),scope))
            elif n.key == 'modulo_temp_variable':
                var = scalar(source,n.children,'var')
                self.temps[var] %= self.value(scalar(source,n.children,'value'),scope)
            elif n.key == 'country_event':
                self.event = scalar(source,n.children,'id')
            elif n.key in ('custom_effect_tooltip','CKG_refresh_houses'):
                continue
            elif n.key == 'hidden_effect':
                self.run(source,n.children,scope)
            elif n.key == 'add_equipment_production':
                eq = child(n.children,'equipment')
                self.rewards.append((scalar(source,eq.children,'type'),float(scalar(source,n.children,'progress')),
                                     int(scalar(source,n.children,'amount')),int(scalar(source,n.children,'requested_factories'))))
            elif n.key in ('army_experience','air_experience','navy_experience'):
                self.rewards.append(('xp', self.value(source[n.value_start:n.end],scope)))
            elif n.key == 'add_equipment_to_stockpile':
                amount = scalar(source,n.children,'amount').removeprefix('var:')
                self.rewards.append((scalar(source,n.children,'type'), self.value(amount,scope)))
            elif n.key == 'meta_effect':
                text = source[n.start:n.end]
                count = re.search(r'COUNT = "\[\?([^|]+)',text)[1]
                self.rewards.append((re.search(r'category = (\w+)',text)[1], self.value(count,scope)))
            else:
                super().run(source,[n],scope)


class ArmyTests(unittest.TestCase):
    def setUp(self):
        self.m = ArmyReplay()
        self.c = self.m.country
        self.members = [self.c['ckg_stance_army'].index(j) for j in (1,2,3,4)]
        self.c['ckg_accepted_houses_array'] = self.members.copy()
        self.c['ckg_weight'] = [0]*133
        self.c['ckg_weight'][113] = 900
        for h in self.c['ckg_accepted_houses_array']:
            self.c['ckg_weight'][h] = 300
            self.c['noble_house_opinion_array'][h] = .5

    def test_doctrine_and_membership(self):
        c,m = self.c,self.m
        c['ckg_army_round'] = 0
        c['ckg_weight'][self.members[0]] = 532
        c['ckg_weight'][self.members[1]] = 8.1
        m.call('CKG_army_open_doctrine')
        self.assertEqual(m.event,'CKG_army.1')
        self.assertEqual(c['ckg_army_qty'][1:], [53,0,30,30])
        self.assertEqual(m.rewards,[])
        c['ckg_army_choice'] = 1
        c['ckg_accepted_houses_array'].append(112)
        c['ckg_weight'][self.members[0]] = 10
        m.call('CKG_army_selected_offer')
        m.call('CKG_army_finish')
        self.assertEqual(m.rewards,[('xp',53)])
        self.assertEqual(c['ckg_army_doctrine'],1)
        self.assertEqual(c['noble_house_opinion_array'][self.members[0]],.55)
        self.assertEqual(c['noble_house_opinion_array'][self.members[3]],.45)
        self.assertEqual(c['noble_house_opinion_array'][112],0)
        self.assertEqual(c['ckg_army_roster'],[])

    def test_exact_thresholds(self):
        c,m = self.c,self.m
        for weight,xp,uses in [(9.999,0,0), (10,1,0), (149.999,14,0), (150,15,1),
                               (299.999,29,1), (300,30,2), (1500,150,10)]:
            c['ckg_weight'][self.members[0]] = weight
            m.call('CKG_army_open_doctrine')
            self.assertEqual(c['ckg_army_qty'][1],xp)
            c['ckg_army_doctrine'] = 1
            m.call('CKG_army_open_order')
            self.assertEqual(c['ckg_army_uses'][1],1+uses)
        for weight,n in [(33.333,0), (33.334,1), (100,3), (500,15)]:
            c['ckg_weight'][self.members[2]] = weight
            c['ckg_army_doctrine'] = 3
            m.call('CKG_army_open_order')
            self.assertEqual(c['ckg_army_qty'][3],n)

    def test_all_orders(self):
        expected = [
            [('light_tank',1200,'cat_light_armor'), ('heavy_tank',360,'cat_heavy_armor'),
             ('medium_tank',720,'cat_medium_armor'), ('mechanized',900,'cat_mechanized_equipment')],
            [('motorized',4500,'motorized_equipment'), ('support',3000,'support_tech'),
             ('artillery',1800,'artillery'), ('infantry',30000,'infantry_weapons')],
            [('motorized_rocket',600,'rocketry'), ('artillery',1800,'artillery'),
             ('railway_gun',9,'train_tech'), ('anti_tank',6000,'cat_anti_tank')],
            [('motorized',9000,'motorized_equipment'), ('support',3000,'support_tech'),
             ('artillery',3600,'artillery'), ('infantry',30000,'infantry_weapons')]]
        c,m = self.c,self.m
        for doctrine,packages in enumerate(expected,1):
            c.update(ckg_army_round=1, ckg_army_doctrine=doctrine)
            m.call('CKG_army_open_order')
            self.assertEqual(m.event, 'CKG_army.'+str(doctrine+1))
            for i,(equipment,amount,category) in enumerate(packages,1):
                m.rewards.clear()
                c['ckg_army_choice'] = i
                m.call('CKG_army_selected_offer')
                self.assertEqual(len(m.rewards),2)
                self.assertTrue(m.rewards[0][0].startswith(equipment+'_equipment_'))
                self.assertEqual(m.rewards[0][1],amount)
                self.assertEqual(m.rewards[1],(category,3))

    def test_snapshot_and_rounds(self):
        c,m = self.c,self.m
        c['ckg_army_doctrine'] = 1
        m.designer = True
        for rnd in range(1,5):
            c['ckg_army_round'] = rnd
            m.tech = rnd > 1
            for h,power in zip(c['ckg_accepted_houses_array'],[186,92,315,0]):
                c['ckg_weight'][h] = power
            m.call('CKG_army_open_order')
            self.assertEqual(c['ckg_army_qty'][1:],[744,110,756,0])
            self.assertEqual(c['ckg_army_uses'][1:],[2,1,3,1])
            c['ckg_army_choice'] = 3
            c['ckg_weight'][self.members[2]] = 0
            m.tech = not m.tech
            m.rewards.clear()
            m.call('CKG_army_selected_offer')
            self.assertEqual(m.rewards,[('medium_tank_chassis_'+('0' if rnd==1 else '4'),756),('cat_medium_armor',3)])
            m.call('CKG_army_finish')
            self.assertEqual(c['ckg_army_doctrine'],1)
            self.assertEqual(c['ckg_army_choice'],0)
        self.assertAlmostEqual(c['noble_house_opinion_array'][self.members[2]],.7)


class CommissionTests(unittest.TestCase):
    def branch(self, axis, weight=300):
        m = ArmyReplay()
        m.source, nodes = load('common/scripted_effects/CKG_'+('zuspri' if axis == 'foreign' else axis)+'.txt')
        m.effects = {n.key:n.children for n in nodes}
        c = m.country
        prefs = c['ckg_stance_'+axis]
        members = [prefs.index(i) for i in (1,2,3)]
        c['ckg_accepted_houses_array'] = members
        c['ckg_weight'] = [0]*133
        c['ckg_weight'][113] = 900
        for h in members:
            c['ckg_weight'][h] = weight
            c['noble_house_opinion_array'][h] = .5
        return m

    def test_service_doctrine(self):
        for axis in ['air','navy']:
            m = self.branch(axis,532)
            c = m.country
            p = 'CKG_'+axis+'_'
            m.call(p+'open_doctrine')
            self.assertEqual(m.event,'CKG_'+axis+'.1')
            self.assertEqual(m.rewards,[])
            c[p.lower()+'choice'] = 2
            m.call(p+'selected_offer')
            m.call(p+'finish')
            self.assertEqual(m.rewards,[('xp',53)])
            self.assertEqual(c[p.lower()+'doctrine'],2)
            self.assertEqual([c['noble_house_opinion_array'][h] for h in c['ckg_accepted_houses_array']], [.45,.55,.45])

    def test_aircraft(self):
        cases = [
            [('CAS_equipment_1',480,'cas_bomber'),('attack_helicopter_equipment_0',300,'helicopter'),('tac_bomber_equipment_0',240,'tactical_bomber')],
            [('transport_plane_equipment_1',180,'heavy_air'),('heavy_fighter_equipment_1',360,'cat_heavy_fighter'),('tac_bomber_equipment_0',240,'tactical_bomber')],
            [('tac_bomber_equipment_0',240,'tactical_bomber'),('heavy_fighter_equipment_1',360,'cat_heavy_fighter'),('strat_bomber_equipment_1',120,'cat_strategic_bomber')]]
        for j,row in enumerate(cases,1):
            m = self.branch('air')
            c = m.country
            c.update(ckg_air_round=1,ckg_air_doctrine=j)
            m.call('CKG_air_open_order')
            self.assertEqual(m.event,'CKG_air.'+str(j+1))
            m.tech = True
            c['ckg_weight'] = [0]*133
            for i,(model,n,cat) in enumerate(row,1):
                m.rewards.clear()
                c['ckg_air_choice'] = i
                m.call('CKG_air_selected_offer')
                expected = [(model,n)]
                if cat == 'helicopter':
                    expected.append(('transport_helicopter_equipment_1',600))
                self.assertEqual(m.rewards,expected+[(cat,3)])
        m = self.branch('air',149.999)
        m.tech = True
        m.country.update(ckg_air_round=4,ckg_air_doctrine=3)
        m.call('CKG_air_open_order')
        m.tech = False
        m.country['ckg_air_choice'] = 2
        m.call('CKG_air_selected_offer')
        self.assertEqual(m.rewards,[('jet_heavy_fighter_equipment_2',179),('cat_heavy_fighter',1)])

    def test_navy(self):
        cases = [
            [('battleship',2,'bb_tech'),('ballistic_submarine',3,'heavy_submarine_tech'),('heavy_cruiser',5,'ca_tech')],
            [('light_cruiser',5,'cl_tech'),('submarine',13,'ss_tech'),('destroyer',11,'dd_tech')],
            [('SH_battleship',2,'shbb_tech'),('nav_bomber_equipment',360,'naval_air'),('carrier',2,'cv_tech')]]
        for weight in [10,300]:
            for j,row in enumerate(cases,1):
                m = self.branch('navy',weight)
                c = m.country
                c.update(ckg_navy_round=3,ckg_navy_doctrine=j)
                m.call('CKG_navy_open_order')
                self.assertEqual(m.event,'CKG_navy.'+str(j+1))
                self.assertEqual(m.rewards,[])
                m.tech = True
                c['ckg_weight'] = [0]*133
                for i,(model,n,cat) in enumerate(row,1):
                    m.rewards.clear()
                    c['ckg_navy_choice'] = i
                    m.call('CKG_navy_selected_offer')
                    if cat == 'naval_air':
                        expected = [('nav_bomber_equipment_1',int(1.2*weight))]
                    else:
                        expected = [(model+'_1',.75,1,1)]*(1 if weight==10 else n)
                    self.assertEqual(m.rewards,expected+[(cat,1+weight//150)])

    def test_foreign_opinions(self):
        for choice in [1,2,3]:
            m = self.branch('foreign')
            m.call('CKG_zuspri_start')
            self.assertEqual(m.event,'CKG_zuspri.1')
            c = m.country
            members = list(c['ckg_accepted_houses_array'])
            c['ckg_foreign_choice'] = choice
            c['ckg_accepted_houses_array'] = []
            m.call('CKG_zuspri_finish')
            self.assertEqual([c['noble_house_opinion_array'][h] for h in members],[.6 if i==choice else .4 for i in (1,2,3)])


if __name__ == '__main__':
    unittest.main()
