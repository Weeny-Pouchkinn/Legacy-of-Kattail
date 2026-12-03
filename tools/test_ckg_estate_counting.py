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
        self.source, nodes = load('common/scripted_effects/LOK_scripted_effects.txt')
        calculation = child(child(nodes, 'calculate_noble_house_power').children, 'hidden_effect')
        stop = next(i for i, n in enumerate(calculation.children) if n.key == 'every_owned_state')
        self.prefix = calculation.children[:stop + 1]
        self.week_source, nodes = load('common/scripted_effects/CKG_estates_effects.txt')
        self.week = child(nodes, 'CKG_advance_estate_opinions').children
        self.country = {
            'tai_unlocked_noble_house_array': [101, 103],
            'ckg_established_noble_house_array': [101, 103],
            'noble_house_states_array': [999] * 114,  # Deliberately corrupt cache.
            'noble_house_expected_states_array': [2] * 114,
        }
        self.temps = {}
        self.states = []
        for p in (ROOT / 'history/states').glob('*.txt'):
            text = p.read_text(encoding='utf-8-sig')
            state = child(parse(text), 'state')
            history = child(state.children, 'history')
            owner = scalar(text, history.children, 'owner')
            if owner not in ['TAI', 'SIL']:
                continue
            buildings = child(history.children, 'buildings')
            item = {'id': int(scalar(text, state.children, 'id')), 'original_owner': owner, 'substate_id': 0}
            for name in ['arms_factory', 'industrial_complex', 'dockyard']:
                item['building_level@' + name] = float(scalar(text, buildings.children, name) or 0)
            self.states.append(item)
        starting = sorted((s for s in self.states if s['original_owner'] == 'TAI' and s['id'] != 84), key=lambda s: s['id'])
        assert len(starting) == 12
        for i, state in enumerate(starting):
            state['substate_id'] = 101 if i < 6 else 103

    def address(self, token, scope):
        token = token.lower()
        target = self.country if token.startswith(('prev.', 'root.')) else scope
        name = token.split('.', 1)[-1] if token.startswith(('prev.', 'root.')) else token
        if '^' in name:
            name, index = name.split('^', 1)
            return target.setdefault(name, [0] * 114), int(self.value(index, scope))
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
            if key in ['set_variable', 'add_to_variable', 'multiply_variable', 'set_temp_variable']:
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
                    self.run(source, n.children, state)
            elif key == 'for_each_loop':
                array = scalar(source, n.children, 'array').lower()
                variable = scalar(source, n.children, 'value')
                stop = scalar(source, n.children, 'break') or 'break'
                for item in self.country[array]:
                    if self.temps.get(stop, 0):
                        break
                    self.temps[variable] = item
                    self.run(source, [c for c in n.children if c.key not in ['array', 'value', 'break']], scope)
            elif key == 'clamp_variable':
                target, name = self.address(scalar(source, n.children, 'var'), scope)
                low, high = [float(scalar(source, n.children, k)) for k in ['min', 'max']]
                target[name] = min(high, max(low, target[name]))
            elif key == 'calculate_noble_house_power':
                self.run(self.source, self.prefix, self.country)
            elif key == 'TAI_ensure_noble_house_arrays':
                pass  # Dense arrays are already provided by this fixture.
            else:
                raise AssertionError(('unsupported tally effect', key))

    def weekly(self, inherited=None):
        self.temps = dict(inherited or {})
        self.run(self.week_source, self.week, self.country)

    def counts(self):
        return {i: self.country['noble_house_states_array'][i] for i in [101, 103, 105]}


class EstateCountingTests(unittest.TestCase):
    def test_annexation_and_kattensbach_refresh_is_idempotent(self):
        replay = TallyReplay()
        sil = sorted((s for s in replay.states if s['original_owner'] == 'SIL'), key=lambda s: s['id'])
        before = {s['id']: s['substate_id'] for s in replay.states}
        for _ in range(10):
            replay.weekly()
            self.assertEqual(replay.counts(), {101: 6, 103: 6, 105: 0})
            self.assertEqual(replay.country['ckg_kingdom_states'], len(replay.states))
        # A regional grant changes only the new house's Crown-state allocation.
        grant = max(2, int(len(sil) / 3 + .5))
        for state in sil[:grant]:
            state['substate_id'] = 105
        replay.country['tai_unlocked_noble_house_array'].append(105)
        replay.country['ckg_established_noble_house_array'].append(105)
        after = {s['id']: s['substate_id'] for s in replay.states}
        for _ in range(33):
            replay.weekly()
            self.assertEqual(replay.counts(), {101: 6, 103: 6, 105: grant})
            self.assertEqual(replay.country['crown_land_states'] + sum(replay.counts().values()), len(replay.states))
            self.assertEqual({s['id']: s['substate_id'] for s in replay.states}, after)
        self.assertEqual({s: h for s, h in before.items() if h}, {s: h for s, h in after.items() if h in [101, 103]})
        self.assertEqual(after[84], 0)

    def test_every_refresh_discards_corrupt_cache_in_inherited_context(self):
        replay = TallyReplay()
        replay.country['noble_house_opinion_array'] = [.75] * 114
        replay.country['ckg_estate_drift_array'] = [.01] * 114
        for i in range(10):
            replay.country['noble_house_states_array'] = [999 + i] * 114
            replay.country['noble_house_power_array'] = [999 + i] * 114
            replay.weekly({'break': 1, 'noble_house_id': 106})
            self.assertEqual(replay.counts(), {101: 6, 103: 6, 105: 0})
            self.assertEqual(sum(replay.country['noble_house_states_array']) + replay.country['crown_land_states'], len(replay.states))
            self.assertAlmostEqual(replay.country['noble_house_opinion_array'][101], .75 + (i + 1) * .01)

    def test_same_size_resize_preserves_old_values(self):
        replay = TallyReplay()
        source = 'resize_array = { array = noble_house_states_array value = 0 size = 114 }'
        replay.run(source, parse(source), replay.country)
        self.assertEqual(replay.country['noble_house_states_array'][101], 999)

    def test_tally_rejects_reintroduction_of_unbounded_counter(self):
        replay = TallyReplay()
        # A while-counter with an inherited temporary of the same name was the
        # logged failure. The persistent counter changes but the temporary value
        # read by the condition does not; the replay must catch the nontermination.
        replay.temps['noble_house_id'] = 105
        source = 'while_loop_effect = { limit = { check_variable = { noble_house_id < 113 } } add_to_variable = { noble_house_id = 1 } }'
        with self.assertRaisesRegex(AssertionError, 'counter loop did not terminate'):
            replay.run(source, parse(source), replay.country)


if __name__ == '__main__':
    unittest.main()
