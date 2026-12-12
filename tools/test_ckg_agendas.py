"""Source-driven agenda scenarios and hook/region regressions, not engine tests."""
from __future__ import annotations

import unittest

from test_ckg_estate_counting import TallyReplay
from validate_ckg import ROOT, child, load, parse, scalar, walk


class AgendaReplay(TallyReplay):
    def __init__(self):
        self.agenda_source, nodes = load('common/scripted_effects/CKG_agendas_effects.txt')
        self.effects = {n.key: n for n in nodes}
        source, nodes = load('common/script_constants/CKG_agendas_constants.txt')
        self.constants = {n.key: float(source[n.value_start:n.end]) for n in child(nodes, 'ckg_agendas').children if n.children is None}
        self.country = {
            'ckg_established_noble_house_array': [101, 102, 103, 104, 105, 106, 108],
            'noble_house_opinion_array': [.75] * 114,
            'crown_land_power_perc': .3,
        }
        self.temps = {}
        self.flags = set()
        self.states = []
        self.law = 'free_trade'
        self.refreshes = 0
        self.call('CKG_initialize_agenda_regions')
        ids = set().union(*(set(self.country[f'ckg_{name}_agenda_states']) for name in ['catburg', 'chameownix', 'kattensbach']))
        self.states = [{'id': i, 'owner': 2, 'controller': 2, 'substate_id': 0, 'flags': set(), 'building_level@hydroponics_farm': 0} for i in ids]

    def state(self, sid, house=0, owner=1, farms=0):
        found = next((s for s in self.states if s['id'] == sid), None)
        if found is None:
            found = {'id': sid, 'flags': set()}
            self.states.append(found)
        found.update(owner=owner, controller=owner, substate_id=house)
        found['building_level@hydroponics_farm'] = farms
        return found

    def call(self, key, scope=None):
        self.run(self.agenda_source, self.effects[key].children, self.country if scope is None else scope)

    def value(self, token, scope):
        if token.startswith('constant:ckg_agendas.'):
            return self.constants[token.split('.')[-1]]
        if token == 'THIS':
            return scope['id']
        return super().value(token, scope)

    def condition(self, source, nodes, scope):
        for n in nodes:
            literal = source[n.value_start:n.end]
            if n.key == 'NOT':
                result = not self.condition(source, n.children, scope)
            elif n.key == 'OR':
                result = any(self.condition(source, [c], scope) for c in n.children)
            elif n.key == 'ROOT':
                result = self.condition(source, n.children, self.country)
            elif n.key == 'has_idea':
                result = self.law == literal
            elif n.key == 'has_country_flag':
                result = literal in self.flags
            elif n.key == 'has_state_flag':
                result = literal in scope['flags']
            elif n.key == 'is_owned_by':
                assert literal in ['ROOT', 'PREV']
                result = scope['owner'] == 1
            elif n.key == 'any_of_scopes':
                ids = self.country[scalar(source, n.children, 'array').lower()]
                result = any(self.condition(source, [c for c in n.children if c.key != 'array'], s) for s in self.states if s['id'] in ids)
            else:
                result = super().condition(source, [n], scope)
            if not result:
                return False
        return True

    def run(self, source, nodes, scope):
        matched = False
        for n in nodes:
            if n.key in ['if', 'else_if']:
                if n.key == 'if':
                    matched = False
                if not matched and self.condition(source, child(n.children, 'limit').children, scope):
                    matched = True
                    self.run(source, [c for c in n.children if c.key != 'limit'], scope)
            elif n.key == 'else':
                if not matched:
                    self.run(source, n.children, scope)
            elif n.key == 'ROOT':
                self.run(source, n.children, self.country)
            elif n.key == 'hidden_effect':
                self.run(source, n.children, scope)
            elif n.key == 'set_country_flag':
                self.flags.add(source[n.value_start:n.end])
            elif n.key == 'set_state_flag':
                scope['flags'].add(source[n.value_start:n.end])
            elif n.key == 'add_to_array':
                target, name = self.address(scalar(source, n.children, 'array'), scope)
                target.setdefault(name, []).append(self.value(scalar(source, n.children, 'value'), scope))
            elif n.key == 'subtract_from_temp_variable':
                c = n.children[0]
                self.temps[c.key.lower()] -= self.value(source[c.value_start:c.end], scope)
            elif n.key == 'multiply_temp_variable':
                c = n.children[0]
                self.temps[c.key.lower()] *= self.value(source[c.value_start:c.end], scope)
            elif n.key == 'every_owned_state':
                for state in self.states:
                    if state['owner'] == 1:
                        self.run(source, n.children, state)
            elif n.key == 'calculate_noble_house_power':
                self.refreshes += 1  # Separately covered by the counting regressions.
            elif n.key == 'custom_effect_tooltip':
                pass
            elif n.key in self.effects:
                self.call(n.key, scope)
            else:
                super().run(source, [n], scope)


class HouseAgendaTests(unittest.TestCase):
    def test_kibbles_trade_laws_and_pure_refresh(self):
        model = AgendaReplay()
        for law, expected in [('free_trade', .02), ('export_focus', .01), ('limited_exports', -.01), ('closed_economy', -.02)]:
            model.law = law
            for _ in range(3):
                model.call('CKG_calculate_weekly_agendas')
                self.assertEqual(model.country['ckg_estate_agenda_drift_array'][104], expected)
            self.assertEqual(model.country['noble_house_opinion_array'][104], .75)

    def test_purrsen_factory_power_threshold_boundaries(self):
        model = AgendaReplay()
        for share, expected in [(0, .01), (.199, .01), (.2, 0), (.3, 0), (.4, 0), (.401, -.01), (1, -.01)]:
            model.country['crown_land_power_perc'] = share
            model.call('CKG_calculate_weekly_agendas')
            self.assertEqual(model.country['ckg_estate_agenda_drift_array'][106], expected)

    def test_kattensbach_allows_crown_but_no_other_owned_estate(self):
        model = AgendaReplay()
        sid = model.country['ckg_kattensbach_agenda_states'][0]
        state = model.state(sid)
        for house, owner, expected in [(0, 1, .02), (105, 1, .02), (106, 1, 0), (106, 2, .02)]:
            state.update(substate_id=house, owner=owner)
            model.call('CKG_calculate_weekly_agendas')
            self.assertEqual(model.country['ckg_estate_agenda_drift_array'][105], expected)

    def test_catburg_grant_bursts_exclude_crown_and_other_regions(self):
        model = AgendaReplay()
        inside = model.country['ckg_catburg_agenda_states'][0]
        outside = next(i for i in model.country['ckg_chameownix_agenda_states'] if i not in model.country['ckg_catburg_agenda_states'])
        for sid, house, expected in [(inside, 102, .80), (inside, 103, .73), (inside, 0, .75), (outside, 102, .75)]:
            model.country['noble_house_opinion_array'][102] = .75
            model.call('CKG_on_agenda_estate_grant', model.state(sid, house))
            self.assertAlmostEqual(model.country['noble_house_opinion_array'][102], expected)

    def test_chameownix_burst_only_for_its_regional_grants(self):
        model = AgendaReplay()
        inside = model.country['ckg_chameownix_agenda_states'][0]
        outside = next(i for i in model.country['ckg_catburg_agenda_states'] if i not in model.country['ckg_chameownix_agenda_states'])
        for sid, house, expected in [(inside, 103, .76), (inside, 102, .75), (outside, 103, .75)]:
            model.country['noble_house_opinion_array'][103] = .75
            model.call('CKG_on_agenda_estate_grant', model.state(sid, house))
            self.assertAlmostEqual(model.country['noble_house_opinion_array'][103], expected)

    def test_pawlissier_monthly_new_farms_not_occupied_or_acquired(self):
        model = AgendaReplay()
        state = model.state(84, farms=2)
        model.call('CKG_snapshot_farm_agenda_state', state)
        state['building_level@hydroponics_farm'] = 4
        foreign = model.state(85, owner=2, farms=80)
        foreign['controller'] = 1  # Occupied foreign land must not count.
        model.call('CKG_monthly_agenda_farms')
        self.assertAlmostEqual(model.country['noble_house_opinion_array'][101], .77)
        model.call('CKG_monthly_agenda_farms')
        self.assertAlmostEqual(model.country['noble_house_opinion_array'][101], .77)
        # Annex existing farms: first owned sample only establishes a baseline.
        foreign['owner'] = 1
        model.call('CKG_monthly_agenda_farms')
        self.assertAlmostEqual(model.country['noble_house_opinion_array'][101], .77)
        foreign['building_level@hydroponics_farm'] = 81
        model.call('CKG_monthly_agenda_farms')
        self.assertAlmostEqual(model.country['noble_house_opinion_array'][101], .78)

    def test_ludenclaw_research_burst_does_not_repeat_on_refresh(self):
        model = AgendaReplay()
        model.call('CKG_agenda_resource_researched')
        self.assertAlmostEqual(model.country['noble_house_opinion_array'][108], .80)
        for _ in range(5):
            model.call('CKG_calculate_weekly_agendas')
        self.assertAlmostEqual(model.country['noble_house_opinion_array'][108], .80)
        model.call('CKG_agenda_resource_researched')
        self.assertAlmostEqual(model.country['noble_house_opinion_array'][108], .85)

    def test_region_arrays_match_actual_map_and_research_hooks(self):
        source, nodes = load('common/scripted_effects/CKG_agendas_effects.txt')
        setup = child(nodes, 'CKG_initialize_agenda_regions')
        arrays = {}
        for _, n in walk(setup.children):
            if n.key == 'add_to_array':
                arrays.setdefault(scalar(source, n.children, 'array'), set()).add(int(scalar(source, n.children, 'value')))
        regions = {}
        for p in (ROOT / 'map/strategicregions').glob('*.txt'):
            text = p.read_text(encoding='utf-8-sig'); region = child(parse(text), 'strategic_region')
            regions[int(scalar(text, region.children, 'id'))] = {int(n.key) for n in child(region.children, 'provinces').children}
        for house, ids in [('catburg', [33, 130]), ('chameownix', [9, 13, 14, 15, 25]), ('kattensbach', [3, 4, 5, 9, 10])]:
            provinces = set().union(*(regions[i] for i in ids)); expected = set()
            for p in (ROOT / 'history/states').glob('*.txt'):
                text = p.read_text(encoding='utf-8-sig'); state = child(parse(text), 'state')
                if provinces & {int(n.key) for n in child(state.children, 'provinces').children}:
                    expected.add(int(scalar(text, state.children, 'id')))
            self.assertEqual(arrays['ckg_' + house + '_agenda_states'], expected)
        source, nodes = load('common/technologies/industry.txt')
        hooks = [n for n in child(nodes, 'technologies').children if n.children and child(n.children, 'on_research_complete') and 'CKG_agenda_resource_researched' in source[n.start:n.end]]
        self.assertEqual({n.key for n in hooks}, {f'excavation{i}' for i in range(1, 10)})

    @unittest.skip('Agendas disconnected by the noble houses rework (2026-12-06); delete in cleanup')
    def test_live_hooks_and_mapmode_refresh_are_connected(self):
        source, nodes = load('common/scripted_effects/LOK_scripted_effects.txt')
        calculation = child(nodes, 'calculate_noble_house_power')
        body = source[calculation.start:calculation.end]
        self.assertLess(body.index('CKG_calculate_weekly_agendas = yes'), body.index('CKG_update_estate_demands_and_drift = yes'))
        grant = child(nodes, 'assign_state_to_noble_house_and_core')
        self.assertEqual(source[grant.start:grant.end].count('CKG_on_agenda_estate_grant = yes'), 1)
        source, nodes = load('common/scripted_effects/CKG_estates_effects.txt')
        for key in ['CKG_state_estate_click', 'CKG_establish_house']:
            effect = child(nodes, key)
            self.assertIn('force_update_map_mode = { mapmode = LOK_substates_map_mode }', source[effect.start:effect.end])
        action = child(nodes, 'CKG_state_estate_click')
        self.assertEqual(source[action.start:action.end].count('CKG_on_agenda_estate_grant = yes'), 1)
        drift = child(nodes, 'CKG_update_estate_demands_and_drift')
        self.assertIn('CKG_estate_drift_array^ckg_drift_house = ckg_estate_agenda_drift_array^ckg_drift_house', source[drift.start:drift.end])
        monthly, nodes = load('common/on_actions/CKG_agendas_on_actions.txt')
        self.assertIsNotNone(child(child(nodes, 'on_actions').children, 'on_monthly_TAI'))
        self.assertIn('CKG_monthly_agenda_farms = yes', monthly)
        source, nodes = load('interface/TAI_estates.gui')
        icons = [n for _, n in walk(nodes) if n.children and scalar(source, n.children, 'name') == 'noble_house_agenda']
        self.assertEqual(len(icons), 1)
        self.assertEqual(scalar(source, icons[0].children, 'spriteType'), 'GFX_decision_book')
        self.assertEqual(scalar(source, icons[0].children, 'pdx_tooltip'), 'CKG_house_agenda_tt')


if __name__ == '__main__':
    unittest.main()
