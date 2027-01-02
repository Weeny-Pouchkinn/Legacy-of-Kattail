"""High Command registry and native-script regressions; not an engine emulator.

Runs the actual generated/core effect and trigger subset with explicit scopes.
Unsupported commands fail closed. Scrolling/rendering still require HOI4.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
from generate_khc_registry import ROOT, load_registry, outputs
from model import child, parse, scalar, walk


def leaf(nodes, key):
    return next(n for n in nodes if n.key == key and n.children is None)


@dataclass(eq=False)
class Scope:
    name: str
    owner: Scope | None = None
    variables: dict = field(default_factory=dict)
    flags: set = field(default_factory=set)


class NativeSubset:
    def __init__(self, members):
        self.members = members
        self.sources, self.effects, self.triggers = {}, {}, {}
        self.targets, self.arrays, self.globals, self.flags, self.temp = {}, {}, {}, set(), {}
        self.countries = {tag: Scope(tag) for tag in {m['country'] for m in members} | {'ZZZ', 'SIL'}}
        self.characters = {m['character']: Scope(m['character'], self.countries[m['country']]) for m in members}
        self.effects.update(self.load((ROOT / 'common/scripted_effects/lok_khc_effects.txt').read_text()))
        self.triggers.update(self.load((ROOT / 'common/scripted_triggers/lok_khc_triggers.txt').read_text()))
        national_triggers = self.load((ROOT / 'common/scripted_triggers/lok_scripted_triggers.txt').read_text())
        for name in ('is_herzlands_warlord', 'is_releasable_herzlands_warlord'):
            self.triggers[name] = national_triggers[name]
        generated = outputs(members)
        self.effects.update(self.load(generated['common/scripted_effects/lok_khc_registry_generated.txt'].decode()))
        self.triggers.update(self.load(generated['common/scripted_triggers/lok_khc_registry_generated.txt'].decode()))

    def load(self, source):
        nodes = parse(source)
        for _, node in walk(nodes):
            self.sources[id(node)] = source
        return {n.key: n for n in nodes}

    def token(self, node, params):
        return self.expand(self.sources[id(node)][node.value_start:node.end].strip('"'), params)

    @staticmethod
    def expand(token, params):
        for key, value in params.items():
            token = token.replace('$' + key + '$', str(value))
        return token

    def value(self, token, scope):
        if token == 'THIS':
            return scope
        if token.endswith('^num'):
            return len(self.arrays.get(token[:-4], []))
        if token.startswith('global.'):
            return self.globals.get(token, 0)
        try:
            return int(token)
        except ValueError:
            return self.temp.get(token, scope.variables.get(token, 0))

    def condition(self, nodes, scope, params):
        return all(self.test(n, scope, params) for n in nodes)

    def test(self, node, scope, params):
        key, items = self.expand(node.key, params), node.children
        token = self.token(node, params) if items is None else None
        if key == 'NOT':
            return not self.condition(items, scope, params)
        if key == 'OR':
            return any(self.test(n, scope, params) for n in items)
        if key == 'AND':
            return self.condition(items, scope, params)
        if key == 'always':
            return token == 'yes'
        if key in self.triggers:
            result = self.condition(self.triggers[key].children, scope, params)
            return result if token == 'yes' else not result
        if key == 'has_event_target':
            return token in self.targets
        if key == 'has_global_flag':
            return token in self.flags
        if key in ('has_character_flag', 'has_country_flag'):
            return token in scope.flags
        if key == 'has_variable':
            return token in scope.variables
        if key == 'any_character':
            return any(self.condition(items, character, params)
                       for character in self.characters.values() if character.owner is scope)
        if key == 'country_exists':
            raise AssertionError('country_exists = OWNER does not resolve in character scope; use owner = { exists = yes }')
        if key == 'exists':
            return token == 'yes'
        if key == 'is_in_array':
            return self.value(self.token(leaf(items, 'value'), params), scope) in self.arrays.get(self.token(leaf(items, 'array'), params), [])
        if key == 'check_variable':
            assert len(items) == 1
            comparison = items[0]
            assert comparison.op == '='
            return self.value(self.expand(comparison.key, params), scope) == self.value(self.token(comparison, params), scope)
        if key == 'owner':
            # An unresolvable owner scope makes the trigger false in game.
            return scope.owner is not None and self.condition(items, scope.owner, params)
        if key.startswith('event_target:'):
            target = self.targets.get(key.split(':', 1)[1])
            return target is not None and self.condition(items, target, params)
        if key == 'tag':
            return scope is self.targets.get(token.split(':', 1)[1]) if token.startswith('event_target:') else scope.name == token
        raise AssertionError(f'Unsupported trigger: {key}')

    def run(self, effect, scope, params=None):
        assert scope is not None, f'Scripted effect {effect} requires a concrete scope'
        self.execute(self.effects[effect].children, scope, params or {})

    def execute(self, nodes, scope, params):
        previous = None
        for node in nodes:
            key, items = self.expand(node.key, params), node.children
            token = self.token(node, params) if items is None else None
            if key == 'if':
                previous = self.condition(child(items, 'limit').children, scope, params)
                if previous:
                    self.execute([n for n in items if n.key != 'limit'], scope, params)
            elif key == 'else':
                assert previous is not None
                if not previous:
                    self.execute(items, scope, params)
            elif key == 'lok_wonder_close_panel':  # Another panel, in lok_wonder_effects.txt
                assert token == 'yes'
                scope.flags.discard('lok_wonder_panel_open')
            elif key in self.effects:
                assert items is None and token == 'yes', f'Engine rejects scripted-effect arguments: {key}'
                self.run(key, scope, params)
            elif key in self.countries or key in self.characters:
                self.execute(items, self.countries.get(key) or self.characters[key], params)
            elif key.startswith('event_target:'):
                self.execute(items, self.targets[key.split(':', 1)[1]], params)
            elif key == 'owner':
                assert scope.owner is not None
                self.execute(items, scope.owner, params)
            elif key in ('save_event_target_as', 'save_global_event_target_as'):
                self.targets[token] = scope
            elif key in ('set_character_flag', 'set_country_flag', 'clr_country_flag'):
                if key.startswith('clr'):
                    scope.flags.discard(token)
                else:
                    scope.flags.add(token)
            elif key == 'set_global_flag':
                self.flags.add(token)
            elif key in ('set_variable', 'add_to_variable'):
                assert len(items) == 1
                entry = items[0]
                name = self.expand(entry.key, params)
                data = self.globals if name.startswith('global.') else scope.variables
                value = self.value(self.token(entry, params), scope)
                data[name] = value if key == 'set_variable' else data.get(name, 0) + value
            elif key in ('add_to_array', 'remove_from_array'):
                name = self.token(leaf(items, 'array'), params)
                value = self.value(self.token(leaf(items, 'value'), params), scope)
                array = self.arrays.setdefault(name, [])
                if key == 'add_to_array':
                    array.append(value)
                else:
                    assert value in array, f'Invalid index to remove: {name}'
                    array.remove(value)
            elif key == 'for_each_scope_loop':
                array = self.arrays.get(self.token(leaf(items, 'array'), params), [])
                for entry in list(array):
                    self.execute([n for n in items if n.key != 'array'], entry, params)
            elif key == 'meta_effect':
                text_node = child(items, 'text')
                text = self.sources[id(text_node)][text_node.value_start:text_node.end][1:-1]
                for argument in (n for n in items if n.key != 'text'):
                    value = self.token(argument, params)
                    value = re.sub(r'\[\?([^|]+)\|0\]', lambda m: str(self.value(m[1], scope)), value)
                    text = text.replace('[' + argument.key + ']', value)
                # Native effect blocks allow repeated keys (e.g. two if blocks).
                # A definition dictionary would discard all but the last one.
                expanded = parse(text)
                for _, entry in walk(expanded):
                    self.sources[id(entry)] = text
                self.execute(expanded, scope, params)
            else:
                raise AssertionError(f'Unsupported effect: {key}')

    def predicate(self, name, number, viewer='AUR'):
        self.temp['lok_khc_member_id'] = number
        return self.condition(self.triggers[name].children, self.countries[viewer], {})


class HighCommandTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.members = load_registry(ROOT / 'agent_tools/data/katzen_high_command_members.json')

    def new_game(self, members=None):
        game = NativeSubset(members if members is not None else self.members)
        game.run('lok_khc_register_initial_members', game.countries['ZZZ'])
        return game

    def test_engine_contract_rejects_parameter_blocks_and_null_scope(self):
        game = self.new_game()
        with self.assertRaisesRegex(AssertionError, 'requires a concrete scope'):
            game.run('lok_khc_register_initial_members', None)
        for source in ['lok_khc_register_member = { ID = 1 }', 'lok_khc_remember_member = { ID = 1 }']:
            with self.assertRaisesRegex(AssertionError, 'rejects scripted-effect arguments'):
                game.execute(list(game.load(source).values()), game.characters['AUR_Pawtton'], {})

    def test_runtime_custom_effect_calls_are_native_scalar_calls(self):
        game = self.new_game()
        for effect in game.effects.values():
            for _, node in walk(effect.children):
                if node.key in game.effects:
                    self.assertIsNone(node.children, node.key)
                    self.assertEqual('yes', game.token(node, {}), node.key)
        source = (ROOT / 'common/scripted_effects/lok_khc_effects.txt').read_text()
        self.assertNotIn('$ID$', source)

    def test_startup_call_has_explicit_country_scope(self):
        source = (ROOT / 'common/on_actions/LOK_on_actions.txt').read_text(encoding='utf-8-sig')
        startup = child(child(parse(source), 'on_actions').children, 'on_startup')
        effects = child(startup.children, 'effect')
        calls = [node for _, node in walk(effects.children) if node.key == 'lok_khc_register_initial_members']
        self.assertEqual(1, len(calls))
        self.assertFalse(any(node.key == 'lok_khc_register_initial_members' for node in effects.children))
        self.assertTrue(any(node.key == 'ZZZ' and node.children and calls[0] in node.children for node in effects.children))

    def test_closing_without_subscription_is_safe(self):
        game = self.new_game()
        game.run('lok_khc_close_panel', game.countries['AUR'])
        game.run('lok_khc_close_panel', game.countries['AUR'])
        self.assertEqual([], game.arrays.get('global.lok_khc_viewers', []))

    def test_registration_is_idempotent_and_legacy_counts_are_dynamic(self):
        game = self.new_game()
        initial = list(game.arrays['global.lok_khc_members'])
        game.run('lok_khc_register_initial_members', game.countries['AUR'])
        self.assertEqual(initial, game.arrays['global.lok_khc_members'])
        self.assertEqual(len(self.members), game.globals['global.katzen_high_command_member_count_total'])
        self.assertEqual(2, game.countries['AUR'].variables['katzen_high_command_member_count'])

    def test_dead_dossier_survives_loss_of_live_target(self):
        game = self.new_game()
        character = game.characters['FRA_Hell']
        character.flags.add('leader_is_dead')
        game.run('lok_khc_record_current_member', character)
        del game.targets['FRA_Hell']
        game.run('lok_khc_notify', game.countries['NAV'])
        game.run('lok_khc_recount', game.countries['AUR'])
        self.assertEqual('FRA', game.targets['lok_khc_location_6'].name)
        self.assertTrue(game.predicate('lok_khc_entry_is_dead', 6))
        self.assertFalse(game.predicate('lok_khc_entry_is_missing', 6))
        self.assertEqual(len(self.members), game.countries['AUR'].variables['lok_khc_total'])
        self.assertEqual(len(self.members) - 1, game.countries['AUR'].variables['lok_khc_surviving'])

    def test_missing_owner_and_missing_target(self):
        game = self.new_game()
        loris = game.characters['FOD_Loris']
        loris.owner = game.countries['ZZZ']
        game.run('lok_khc_notify', game.countries['NAV'])
        self.assertTrue(game.predicate('lok_khc_entry_is_missing', 11))
        self.assertEqual('FOD', game.targets['lok_khc_location_11'].name)
        del game.targets['FOD_Loris']
        self.assertTrue(game.predicate('lok_khc_entry_is_missing', 11))
        game.characters['AUR_Pawtton'].owner = None
        game.run('lok_khc_notify', game.countries['AUR'])
        self.assertEqual('AUR', game.targets['lok_khc_location_1'].name)
        self.assertTrue(game.predicate('lok_khc_entry_is_missing', 1))

    def test_live_statuses_and_death_precedence(self):
        game = self.new_game()
        itch = game.characters['CLE_Itch']
        itch.flags.add('leader_is_jailed')
        self.assertTrue(game.predicate('lok_khc_entry_is_jailed', 5))
        itch.owner = game.countries['ZZZ']
        self.assertFalse(game.predicate('lok_khc_entry_is_jailed', 5))
        self.assertTrue(game.predicate('lok_khc_entry_is_missing', 5))
        itch.flags.add('leader_is_dead')
        game.run('lok_khc_record_current_member', itch)
        self.assertTrue(game.predicate('lok_khc_entry_is_dead', 5))
        self.assertFalse(game.predicate('lok_khc_entry_is_missing', 5))
        pawtton = game.characters['AUR_Pawtton']
        pawtton.flags.add('katzen_high_command_member_not_dealt_with')
        self.assertTrue(game.predicate('lok_khc_entry_is_pending', 1))
        pawtton.flags.clear()
        pawtton.flags.add('leader_is_retired')
        self.assertTrue(game.predicate('lok_khc_entry_is_retired', 1))

    def test_foreign_transfer_updates_open_viewer_without_root_confusion(self):
        game = self.new_game()
        aur = game.countries['AUR']
        aur.flags.add('katzen_high_command_decision_active')
        game.run('lok_khc_open_panel', aur)
        self.assertEqual(2, aur.variables['lok_khc_here'])
        game.characters['AUR_Pawtton'].owner = game.countries['NAV']
        game.run('lok_khc_notify', game.countries['NAV'])
        self.assertEqual(1, aur.variables['lok_khc_here'])
        self.assertEqual('NAV', game.targets['lok_khc_location_1'].name)
        self.assertNotIn('lok_olc_panel_open', aur.flags)
        game.run('lok_khc_close_panel', aur)
        self.assertEqual([], game.arrays['global.lok_khc_viewers'])

    def test_every_country_can_open_the_panel(self):
        game = self.new_game()
        outsider = game.countries['ROQ'] = Scope('ROQ')
        outsider.flags.update(('lok_wonder_panel_open', 'lok_olc_panel_open'))
        self.assertFalse(game.condition(game.triggers['lok_khc_is_eligible'].children, outsider, {}))
        game.run('lok_khc_open_panel', outsider)
        self.assertEqual({'lok_khc_panel_open'}, outsider.flags)
        self.assertEqual(len(self.members), outsider.variables['lok_khc_total'])
        self.assertEqual(0, outsider.variables['lok_khc_here'])
        game.characters['AUR_Pawtton'].flags.add('leader_is_dead')
        game.run('lok_khc_notify', game.countries['AUR'])
        self.assertEqual(len(self.members) - 1, outsider.variables['lok_khc_surviving'])
        gui = (ROOT / 'common/scripted_guis/lok_khc_guis.txt').read_text()
        self.assertNotIn('lok_khc_is_displayed', gui)
        self.assertNotIn('lok_khc_is_eligible', gui)

    def test_eligibility_and_duplicate_subscriptions(self):
        game = self.new_game()
        aur = game.countries['AUR']
        game.run('lok_khc_open_panel', aur)
        game.run('lok_khc_open_panel', aur)
        self.assertEqual([aur], game.arrays['global.lok_khc_viewers'])
        aur.flags.add('nation_content_ended')
        self.assertTrue(game.condition(game.triggers['lok_khc_is_eligible'].children, aur, {}))

    def test_visibility_uses_current_member_or_herzlands_membership(self):
        game = self.new_game()
        country = game.countries['NEK'] = Scope('NEK')
        eligible = lambda target: game.condition(game.triggers['lok_khc_is_eligible'].children, target, {})
        country.flags.add('katzen_high_command_decision_active')
        country.variables['katzen_high_command_member_count'] = 99
        self.assertFalse(eligible(country), 'Obsolete flags/counters must not grant visibility')
        member = game.characters['AUR_Pawtton']
        member.owner = country
        self.assertTrue(eligible(country), 'A foreign holder qualifies immediately after transfer')
        country.flags.add('nation_content_ended')
        self.assertTrue(eligible(country), 'The requested OR rule also applies after content ends')
        member.flags.add('leader_is_jailed')
        self.assertTrue(eligible(country))
        member.flags.add('leader_is_dead')
        self.assertFalse(eligible(country), 'A dead dossier alone is not a present member')
        member.flags.discard('leader_is_dead')
        member.flags.add('leader_is_retired')
        self.assertTrue(eligible(country))
        member.owner = game.countries['AUR']
        self.assertFalse(eligible(country), 'Losing the last member removes foreign eligibility')
        for tag in ('SIL', 'KKH', 'AKR'):
            with self.subTest(herzlands_tag=tag):
                herzlands = Scope(tag)
                herzlands.flags.add('nation_content_ended')
                self.assertTrue(eligible(herzlands), 'Herzlands nations need neither a member nor the old flag')

    def test_zero_and_large_registries_and_late_registration(self):
        for count in (0, 1, 11, 12, 13, 30):
            fixtures = [self.members[0] | {'id': i + 1, 'character': f'test_khc_member_{i + 1}'} for i in range(count)]
            game = self.new_game(fixtures)
            game.run('lok_khc_recount', game.countries['AUR'] if count else game.countries['SIL'])
            viewer = game.countries['AUR'] if count else game.countries['SIL']
            self.assertEqual(count, viewer.variables['lok_khc_total'])
            self.assertEqual(count, viewer.variables['lok_khc_here'])
        fixture = self.members[0] | {'initial': False}
        game = self.new_game([fixture])
        self.assertEqual([], game.arrays.get('global.lok_khc_members', []))
        game.run('lok_khc_register_1', game.countries['AUR'])
        self.assertEqual([1], game.arrays['global.lok_khc_members'])

    def test_registry_rejects_invalid_inputs_before_writing(self):
        original = json.loads((ROOT / 'agent_tools/data/katzen_high_command_members.json').read_text())
        for invalid in ([original[0], original[0]], [original[0] | {'id': 0}], [original[0] | {'character': 'does_not_exist'}], [original[0] | {'portrait': 'does_not_exist'}]):
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / 'members.json'
                path.write_text(json.dumps(invalid))
                with self.assertRaises(ValueError):
                    load_registry(path)

    def test_generated_bytes_and_original_portrait_reuse(self):
        generated = outputs(self.members)
        for name, data in generated.items():
            self.assertEqual(data, (ROOT / name).read_bytes(), name)
        self.assertFalse(any(name.endswith(('.png', '.gfx')) for name in generated))
        portrait_loc = generated['common/scripted_localisation/lok_khc_registry_generated.txt'].decode()
        nodes = parse(portrait_loc)
        portrait = next(n for n in nodes if n.children and scalar(portrait_loc, n.children, 'name') == 'GetKHCMemberPortrait')
        choices = [scalar(portrait_loc, n.children, 'localization_key') for n in portrait.children if n.key == 'text']
        self.assertEqual([m['portrait'] for m in self.members] + ['GFX_portrait_MISC_Placeholder'], choices)
        for member in self.members:
            self.assertTrue((ROOT / member['texture']).is_file())
        gui = (ROOT / 'interface/LOK_ui_khc.gui').read_text()
        overlay = next(n for _, n in walk(parse(gui)) if n.children and scalar(gui, n.children, 'name') == 'lok_khc_dead_overlay')
        self.assertEqual('GFX_red_cross_small', scalar(gui, overlay.children, 'spriteType'))
        self.assertEqual('yes', scalar(gui, overlay.children, 'alwaystransparent'))
        self.assertFalse((ROOT / 'interface/lok_khc_portraits_generated.gfx').exists())
        self.assertFalse(any((ROOT / 'gfx/interface/khc/portraits').glob('dead_*.png')))

    def test_native_layout_is_one_uncapped_grouped_entry(self):
        path = ROOT / 'interface/LOK_ui_khc.gui'
        source = path.read_text()
        nodes = list(walk(parse(source)))
        entries = [n for _, n in nodes if n.children and scalar(source, n.children, 'name') == 'lok_khc_member_entry']
        self.assertEqual(1, len(entries))
        self.assertNotIn('legend', source.lower())
        self.assertNotIn('max_slots_vertical', source)
        self.assertIn('clipping = yes', source)
        generated = outputs(self.members)
        for name, data in generated.items():
            if name.endswith('.yml'):
                self.assertTrue(data.startswith(b'\xef\xbb\xbfl_english:\r\n'))
            elif name.endswith(('.txt', '.gfx', '.gui')):
                self.assertTrue(parse(data.decode('utf-8-sig')), name)

    def test_grid_extent_follows_registry_rows(self):
        template = (ROOT / 'agent_tools/templates/LOK_ui_khc.gui.in').read_text(encoding='utf-8-sig')
        nodes = list(walk(parse(template)))
        grid = next(n for _, n in nodes if n.children and scalar(template, n.children, 'name') == 'lok_khc_member_list')
        viewport = next(n for _, n in nodes if n.children and scalar(template, n.children, 'name') == 'lok_khc_roster_viewport')
        columns = int(scalar(template, grid.children, 'max_slots_horizontal'))
        row_step = int(scalar(template, child(grid.children, 'slotsize').children, 'height'))
        viewport_height = int(scalar(template, child(viewport.children, 'size').children, 'height'))
        card_height = 140
        for count in (0, 1, 11, 12, 13, 30):
            fixtures = [self.members[0] | {'id': i + 1, 'character': f'test_khc_member_{i + 1}'} for i in range(count)]
            source = outputs(fixtures)['interface/LOK_ui_khc.gui'].decode()
            generated = next(n for _, n in walk(parse(source)) if n.children and scalar(source, n.children, 'name') == 'lok_khc_member_list')
            height = int(scalar(source, child(generated.children, 'size').children, 'height'))
            rows = max(1, (count + columns - 1) // columns)
            self.assertEqual((rows - 1) * row_step + max(row_step, card_height), height)
        if 'verticalScrollbar' not in template:
            # Without a scrollbar the real roster must fit the viewport; add one back past that.
            source = outputs(self.members)['interface/LOK_ui_khc.gui'].decode()
            generated = next(n for _, n in walk(parse(source)) if n.children and scalar(source, n.children, 'name') == 'lok_khc_member_list')
            height = int(scalar(source, child(generated.children, 'size').children, 'height'))
            self.assertLessEqual(height, viewport_height, 'roster overflows the scrollbar-less viewport')


if __name__ == '__main__':
    unittest.main(verbosity=2)
