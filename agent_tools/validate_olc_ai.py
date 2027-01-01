"""Read-only regression checks for the space-programme AI (lok_olc_ai); run from any directory.

Executes the actual effects in common/scripted_effects/lok_olc_effects.txt with the triggers in
common/scripted_triggers/lok_olc_triggers.txt and the constants in
common/script_constants/lok_olc_constants.txt, on small mocked countries and Muno/Xenon states.
Also checks the AI weights in common/special_projects/projects/lok_projects.txt.
Plan: agent_configuration/memory/plans/ai-space-program.md.
Numeric/static checks only; not engine validation.
"""
from __future__ import annotations

from decimal import Decimal

from validate_interceptor_constellation import BUS, LEVEL, MODULE, NumericEffects, child, document, industry

OFFWORLD = 'sp:sp_lok_sustained_offworld_habitation'


def field(nodes, key):
    """A scalar field (model.child only finds blocks)."""
    return next(n for n in nodes if n.key == key)


def tag_of(scope):
    return scope['tag'] if isinstance(scope, dict) else scope


class AIEffects(NumericEffects):
    """Adds the state, array and scope support the AI needs. '@ROOT' names stay literal:
    each test has one acting country."""

    def __init__(self, **country):
        super().__init__()
        self.globals = {'global.space_states_array': []}
        self.stack = []
        defaults = dict(is_ai='yes', balance={}, enemies=[], neighbor_countries=[], core_states=[])
        defaults.update(country)
        self.country.update(defaults)
        self.run('lok_olc_init_country')
        self.started_colonies, self.started_upgrades = [], []

    def scoped(self, scope, nodes, fn):
        self.stack.append(self.scope)
        self.scope = scope
        try:
            return fn(nodes)
        finally:
            self.scope = self.stack.pop()

    def ref(self, token):
        if token == 'ROOT':
            return self.country
        if token == 'PREV':
            return self.stack[-1]
        if token == 'THIS':
            return self.scope
        return token

    def array(self, name):
        if name.startswith('global.'):
            return self.globals.setdefault(name, [])
        return self.scope.setdefault(name, [])

    def number(self, token):
        if token.startswith('@'):
            return Decimal(self.token(self.triggers[token]))
        if token.endswith('^num') and token.startswith('global.'):
            return Decimal(len(self.globals.get(token[:-4], [])))
        return super().number(token)

    def test(self, node):
        key, items = node.key, node.children
        if key == 'ROOT':
            return self.scoped(self.country, items, self.condition)
        if key.startswith('var:'):
            target = self.scope.get(key[4:])
            return target is not None and self.scoped(target, items, self.condition)
        if key == 'exists':
            return self.token(node) == 'yes'
        if key == 'tag':
            return tag_of(self.scope) == tag_of(self.ref(self.token(node)))
        if key in {'is_owned_by', 'is_controlled_by'}:
            side = 'owner' if key == 'is_owned_by' else 'controller'
            return tag_of(self.scope[side]) == tag_of(self.ref(self.token(node)))
        if key == 'has_state_flag':
            return self.token(node) in self.scope['flags']
        if key in {'is_space_state', 'impassable', 'has_intelligence_agency'}:
            return self.scope.get(key, 'no') == self.token(node)
        if key == 'surrender_progress':
            return Decimal(self.scope.get(key, 0)) > self.number(self.token(node))
        if key in {'is_in_faction_with', 'is_subject_of', 'has_war_together_with'}:
            return tag_of(self.ref(self.token(node))) in self.scope.get(key, set())
        if key == 'has_resources_in_country':
            fields = {n.key: n for n in items}
            assert fields['amount'].op == '<' and self.token(fields['amount']) == '0'
            return self.scope['balance'].get(self.token(fields['resource']), 0) < 0
        lists = {'any_enemy_country': 'enemies', 'any_neighbor_country': 'neighbor_countries',
                 'any_core_state': 'core_states', 'any_neighbor_state': 'neighbors'}
        if key in lists:
            return any(self.scoped(s, items, self.condition) for s in self.scope.get(lists[key], []))
        if key == 'any_of_scopes':
            body = [n for n in items if n.key != 'array']
            return any(self.scoped(s, body, self.condition)
                       for s in list(self.array(self.token(field(items, 'array')))))
        return super().test(node)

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
            if key == 'lok_olc_start_colony':
                before = len(self.country['lok_colony_targets']) if 'lok_colony_targets' in self.country else 0
                self.run(key)
                if len(self.country.get('lok_colony_targets', [])) > before:
                    self.started_colonies.append(self.scope['name'])
            elif key == 'lok_olc_start_upgrade':
                self.run(key)
                if 'lok_colony_upgrading' in self.scope['flags']:
                    self.started_upgrades.append(self.scope['name'])
            elif key == 'ROOT':
                self.scoped(self.country, items, self.execute)
            elif key == 'while_loop_effect':
                limit = child(items, 'limit').children
                body = [n for n in items if n.key != 'limit']
                for _ in range(100):
                    if not self.condition(limit):
                        break
                    self.execute(body)
                else:
                    raise AssertionError('while_loop_effect did not stop')
            elif key == 'for_each_scope_loop':
                body = [n for n in items if n.key not in {'array', 'break'}]
                for scope in list(self.array(self.token(field(items, 'array')))):
                    self.scoped(scope, body, self.execute)
            elif key == 'every_neighbor_state':
                limit = child(items, 'limit')
                body = [n for n in items if n.key != 'limit']
                for scope in self.scope.get('neighbors', []):
                    if limit is None or self.scoped(scope, limit.children, self.condition):
                        self.scoped(scope, body, self.execute)
            elif key in {'add_to_array', 'remove_from_array'}:
                fields = {n.key: self.token(n) for n in items}
                values, value = self.array(fields['array']), self.ref(fields['value'])
                if key == 'add_to_array':
                    values.append(value)
                else:  # by identity: mocked scopes reference each other
                    values[:] = [v for v in values if v is not value]
            elif key == 'clear_array':
                self.array(self.token(node)).clear()
            elif key in {'set_state_flag', 'clr_state_flag'}:
                getattr(self.scope['flags'], 'add' if key.startswith('set') else 'discard')(self.token(node))
            elif key == 'clear_variable':
                self.scope.pop(self.token(node), None)
            else:
                super().execute([node])

    def tick_ai(self, day=0):
        """The AI part of lok_olc_tick: a fresh temporary context, constants, then the AI."""
        self.temp = {}
        self.country['global.num_days'] = Decimal(day)
        self.scope = self.country
        self.run('lok_olc_load_constants')
        self.run('lok_olc_ai')


def free_state(name, **resources):
    return {'name': name, 'flags': set(), 'is_space_state': 'yes', 'impassable': 'no',
            'owner': 'MUN', 'controller': 'MUN', 'neighbors': [], 'lok_colonizers': [],
            **{'resource@' + k: Decimal(v) for k, v in resources.items()}}


def colony_of(vm, name, level=1):
    state = free_state(name)
    state.update(owner=vm.country, controller=vm.country, space_colony_level=Decimal(level))
    vm.country.setdefault('lok_colonies', []).append(state)
    return state


def ai(pool=200, theoretical=100, offworld=True, **country):
    vm = AIEffects(num_of_civilian_factories_available_for_projects=Decimal(pool),
                   lok_olc_theoretical=Decimal(theoretical), **{**industry(), **country})
    if offworld:
        vm.country['projects'].add(OFFWORLD)
    return vm


def active(vm):
    return {f[len('lok_sat_active_'):] for f in vm.country['flags'] if f.startswith('lok_sat_active_')}


def check_tiers_and_war():
    weights = lambda vm: {vm.country['lok_olc_w_' + c] for c in
                          ['spy', 'gps', 'relay', 'interceptor', 'solar', 'colony', 'upgrade', 'transport']}
    for pool, tier in [(10, 0), (24, 0), (25, 1), (59, 1), (60, 2), (119, 2), (120, 3), (500, 3)]:
        vm = ai(pool=pool)
        vm.tick_ai()
        assert vm.country['lok_olc_ai_tier'] == tier, pool
        assert len(active(vm)) == {0: 0, 1: 1, 2: 1, 3: 2}[tier], pool
    # A small country that owns a colony keeps tier one.
    vm = ai(pool=5)
    colony_of(vm, 'own')
    vm.tick_ai()
    assert vm.country['lok_olc_ai_tier'] == 1
    # Stable war: satellites still start, no new colony.
    vm = ai(pool=200, has_war='yes')
    vm.globals['global.space_states_array'] = [free_state('a', fissiles=1)]
    vm.tick_ai()
    assert 0 not in weights(vm) and active(vm) and not vm.started_colonies
    # Losing war (surrender progress or an occupied core): nothing is spent or started.
    for losing in [{'surrender_progress': Decimal('0.2')}, {'occupied': True}]:
        vm = ai(pool=200, has_war='yes', surrender_progress=losing.get('surrender_progress', 0))
        if 'occupied' in losing:
            vm.country['core_states'] = [{'flags': set(), 'owner': vm.country, 'controller': 'ENE'}]
        vm.globals['global.space_states_array'] = [free_state('a', fissiles=1)]
        vm.tick_ai()
        assert weights(vm) == {0} and not active(vm) and not vm.started_colonies, losing
    vm = ai(pool=200, has_war='yes', surrender_progress=Decimal('0.05'))
    vm.tick_ai()
    assert 0 not in weights(vm)
    # No OLC yet: settings change, nothing starts.
    vm = ai(pool=200, theoretical=0)
    vm.tick_ai()
    assert vm.country['lok_olc_ai_tier'] == 3 and not active(vm)
    # Priorities set by the AI.
    assert vm.country['lok_olc_w_colony'] == 6 and vm.country['lok_olc_w_upgrade'] == 3
    assert vm.country['lok_olc_w_interceptor'] == 4 and vm.country['lok_olc_w_transport'] == 5


def first_satellite(**setup):
    vm = ai(pool=30, offworld=False)
    levels = setup.pop('levels', {})
    vm.country.update(setup)
    vm.run('lok_olc_init_country')
    vm.country.update({'lok_sat_level_' + k: Decimal(v) for k, v in levels.items()})
    vm.tick_ai()
    picked = active(vm)
    assert len(picked) == 1, picked
    return picked.pop()


def check_satellites():
    nuclear = {'tag': 'NUK', 'lok_total_nuke_stockpile': Decimal(3)}
    assert first_satellite() == 'spy'                                   # all medium: first type
    assert first_satellite(has_war='yes') == 'gps'
    assert first_satellite(enemies=[nuclear], has_war='yes') == 'gps'   # gps comes first on ties
    assert first_satellite(neighbor_countries=[nuclear]) == 'interceptor'
    assert first_satellite(neighbor_countries=[dict(nuclear, lok_total_nuke_stockpile=0)]) == 'spy'
    assert first_satellite(has_intelligence_agency='yes') == 'spy'
    # Solar needs research; with it, an energy deficit makes it the most needed type.
    assert first_satellite(**{'modifier@lok_solar_sat_max_tier': Decimal(10)}) == 'spy'
    assert first_satellite(**{'modifier@lok_solar_sat_max_tier': Decimal(10),
                              'balance': {'energy': -5}}) == 'solar'
    # Completed tiers lower a type's score: 6 spy tiers (5 - 3) lose to gps (5).
    assert first_satellite(levels={'spy': 6}) == 'gps'
    # Every type maxed: nothing to start, no endless loop.
    vm = ai(pool=200)
    vm.country.update({'lok_sat_level_' + k: Decimal(10) for k in ['spy', 'gps', 'relay', 'interceptor', 'solar']})
    vm.tick_ai()
    assert not active(vm)
    # A tier already in progress counts against the limit.
    vm = ai(pool=30)
    vm.country['flags'].add('lok_sat_active_relay')
    vm.tick_ai()
    assert active(vm) == {'relay'}


def check_colonies():
    # Without colonies: the best resource state on Muno/Xenon; shortages count double.
    vm = ai(pool=30)
    a, b = free_state('a', fissiles=2), free_state('b', oil=1)
    vm.globals['global.space_states_array'] = [a, b]
    vm.tick_ai()
    assert vm.started_colonies == ['a']            # 1 + 2 x 4 = 9 beats 1 + 1 x 2 = 3
    assert 'lok_colonizing_@ROOT' in a['flags'] and vm.country['lok_colony_targets'] == [a]
    vm = ai(pool=30, balance={'oil': -1})
    b = free_state('b', oil=3)
    vm.globals['global.space_states_array'] = [free_state('a', fissiles=2), b]
    vm.tick_ai()
    assert vm.started_colonies == ['b']            # 1 + 3 x 2 x 2 = 13 beats 9
    # Neighbours of own colonies first, even when a distant state has more resources.
    vm = ai(pool=30)
    own = colony_of(vm, 'own')
    near = free_state('near')
    own['neighbors'] = [near]
    near['neighbors'] = [own]
    vm.globals['global.space_states_array'] = [free_state('rich', fissiles=5), near]
    vm.tick_ai()
    assert vm.started_colonies == ['near']
    # Contested states: skipped when the leader would finish first, taken when we would win.
    for best_eta, expected in [(5, []), (500, ['a'])]:
        vm = ai(pool=30)
        a = free_state('a', fissiles=1)
        rival = {'tag': 'RIV', 'flags': set()}
        a.update(lok_colony_leader=rival, lok_colony_best_eta=Decimal(best_eta), lok_colonizers=[rival])
        vm.globals['global.space_states_array'] = [a]
        vm.tick_ai()
        assert vm.started_colonies == expected, best_eta
        assert ('lok_olc_ai_no_colony_target' in vm.country['flags']) == (not expected)
    # Never race a friend, however slow it is.
    for relation in ['is_in_faction_with', 'is_subject_of', 'has_war_together_with']:
        vm = ai(pool=30)
        friend = {'tag': 'FRI', 'flags': set(), relation: {vm.country['tag']}}
        a = free_state('a', fissiles=1)
        a.update(lok_colony_leader=friend, lok_colony_best_eta=Decimal(99999), lok_colonizers=[friend])
        vm.globals['global.space_states_array'] = [a]
        vm.tick_ai()
        assert not vm.started_colonies, relation
    # Tier three fills three colony slots in one search; the next search waits 28 days.
    vm = ai(pool=200)
    states = [free_state(n, oil=i) for i, n in enumerate('abcde')]
    vm.globals['global.space_states_array'] = states
    vm.tick_ai(day=0)
    assert vm.started_colonies == ['e', 'd', 'c']
    vm.country['lok_colony_targets'].clear()   # slots free again; the started states stay flagged
    vm.tick_ai(day=27)
    assert len(vm.started_colonies) == 3
    vm.tick_ai(day=28)
    assert len(vm.started_colonies) > 3
    # Without Offworld Settlement no colony is started.
    vm = ai(pool=200, offworld=False)
    vm.globals['global.space_states_array'] = [free_state('a', fissiles=1)]
    vm.tick_ai()
    assert not vm.started_colonies


def check_abandon_and_upgrades():
    vm = ai(pool=30)
    a = free_state('a', fissiles=1)
    vm.globals['global.space_states_array'] = [a]
    vm.tick_ai()
    assert vm.country['lok_colony_targets'] == [a]
    rival = {'tag': 'RIV', 'flags': set()}
    a.update(lok_colony_leader=rival, lok_colony_best_eta=Decimal(10), lok_colonizers=[vm.country, rival])
    a['lok_colony_eta_@ROOT'] = Decimal(20)
    vm.globals['global.space_states_array'] = []
    for week in range(1, 4):
        vm.tick_ai(day=week * 7)
        assert vm.country['lok_colony_targets'] == [a], week
    a['lok_colony_best_eta'] = Decimal(16)                          # 16 >= 0.75 x 20: reset
    vm.tick_ai(day=28)
    assert 'lok_olc_ai_behind_@ROOT' not in a
    a['lok_colony_best_eta'] = Decimal(10)
    for week in range(5, 9):
        vm.tick_ai(day=week * 7)
    assert vm.country['lok_colony_targets'] == [] and 'lok_colonizing_@ROOT' not in a
    assert 'lok_olc_ai_behind_@ROOT' not in a
    # Leading our own race never abandons.
    vm = ai(pool=30)
    a = free_state('a', fissiles=1)
    vm.globals['global.space_states_array'] = [a]
    vm.tick_ai()
    a.update(lok_colony_leader=vm.country, lok_colony_best_eta=Decimal(1))
    a['lok_colony_eta_@ROOT'] = Decimal(20)
    for week in range(1, 10):
        vm.tick_ai(day=week * 7)
    assert vm.country['lok_colony_targets'] == [a]
    # Upgrades: when nothing is worth colonising, the lowest-level colony first.
    vm = ai(pool=200)
    high, low, mid = colony_of(vm, 'high', 5), colony_of(vm, 'low', 2), colony_of(vm, 'mid', 3)
    vm.tick_ai()
    assert vm.started_upgrades == ['low', 'mid']                   # tier three: two upgrades
    assert 'lok_olc_ai_no_colony_target' in vm.country['flags']
    # While a colony search is still due, upgrades wait.
    vm = ai(pool=200)
    colony_of(vm, 'own', 2)
    vm.country['lok_olc_ai_next_colony_day'] = Decimal(100)
    vm.tick_ai(day=10)
    assert not vm.started_upgrades
    # A full colony slot allows upgrades.
    vm = ai(pool=30)
    colony_of(vm, 'own', 2)
    vm.globals['global.space_states_array'] = [free_state('a', fissiles=1)]
    vm.tick_ai()
    assert vm.started_colonies == ['a'] and vm.started_upgrades == ['own']   # slot now full
    vm = ai(pool=60)
    colony_of(vm, 'own', 2)
    vm.globals['global.space_states_array'] = [free_state('a', fissiles=1), free_state('b', oil=1)]
    vm.tick_ai()
    assert vm.started_colonies == ['a', 'b'] and vm.started_upgrades == ['own']
    vm = ai(pool=60)
    colony_of(vm, 'own', 2)
    vm.globals['global.space_states_array'] = [free_state('a', fissiles=1)]
    vm.country['projects'].add(OFFWORLD)
    vm.tick_ai()
    # One target of two slots filled and none left: the empty search allows upgrades.
    assert vm.started_colonies == ['a'] and vm.started_upgrades == ['own']


def check_industry():
    """Plan, equipment use and the AI's needs flags with real colonies and upgrades."""
    vm = ai(pool=200, states=[{LEVEL: Decimal(3)}], **{MODULE: Decimal(40), BUS: Decimal(5)})
    colony_of(vm, 'own', 2)
    vm.globals['global.space_states_array'] = [free_state(n, oil=1) for n in 'abc']
    vm.tick_ai()
    targets, upgrades = vm.country['lok_colony_targets'], vm.country['lok_colony_upgrades']
    assert len(targets) == 3 and len(upgrades) == 1
    vm.plan()
    c = vm.country
    assert c['lok_olc_limit'] == 5 and {'lok_olc_short_buses', 'lok_olc_short_modules'} <= c['flags']
    # Habitat Modules in stock are shared by priority (colonies 6, upgrades 3) and never exceeded.
    assert abs(c['lok_olc_rate_colony'] - Decimal(40) * 6 / 9) < 1 and c['lok_olc_module_rate'] <= 40
    assert abs(sum(s['lok_colony_rate_@ROOT'] for s in targets) - c['lok_olc_rate_colony']) < 1
    assert abs(upgrades[0]['lok_colony_upgrade_rate'] - c['lok_olc_rate_upgrade']) < 1
    assert {'lok_olc_ai_needs_buses', 'lok_olc_ai_needs_modules'} <= c['flags']
    c['global.num_days'] = Decimal(7)
    vm.run('lok_olc_accrue')
    gained = sum(s['lok_colony_progress_@ROOT'] for s in targets) + upgrades[0]['lok_colony_upgrade_progress']
    assert c[MODULE] >= 0 and abs(40 - c[MODULE] - c['lok_olc_module_reserve'] - gained) < 1
    c['lok_olc_last_day'] = Decimal(7)
    # Enough in stock: no more factories are asked for.
    c.update({MODULE: Decimal(50000), BUS: Decimal(50000)})
    vm.plan()
    assert not {'lok_olc_ai_needs_buses', 'lok_olc_ai_needs_modules'} & c['flags'] and c['lok_olc_limit'] == 1
    # A lost race returns half of the modules spent; abandoning returns none.
    lost, left = targets[0], targets[1]
    for state in [lost, left]:
        state['lok_colony_progress_@ROOT'] = Decimal(301)
        state['owner'] = state['controller'] = 'RIV'
    left['owner'] = left['controller'] = 'MUN'
    vm.temp = {}
    vm.run('lok_olc_load_constants')
    vm.scoped(lost, vm.effects['lok_olc_drop_colony_target'].children, vm.execute)
    assert c[MODULE] == 50151 and c['lok_olc_refund_modules'] == 151 and lost not in targets
    vm.scoped(left, vm.effects['lok_olc_abandon_colony'].children, vm.execute)
    assert c[MODULE] == 50151 and left not in targets
    # The AI strategies exist for each tier and read those flags.
    source, nodes = document('common/ai_strategy/lok_space_ai.txt')
    names = {n.key for n in nodes}
    for tier in ['one', 'two', 'three']:
        assert {f'lok_ai_space_centers_tier_{tier}', f'lok_ai_space_bus_tier_{tier}', f'lok_ai_space_module_tier_{tier}'} <= names
    assert source.count('lok_olc_ai_needs_buses') == source.count('lok_olc_ai_needs_modules') == 3


def check_project_weights():
    source, nodes = document('common/special_projects/projects/lok_projects.txt')
    for key in ['sp_lok_orbital_rocketry', 'sp_lok_reusable_rocketry',
                'sp_lok_sustained_offworld_habitation', 'sp_lok_atomic_rocketry']:
        project = child(nodes, key)
        weights = child(project.children, 'ai_will_do')
        assert weights is not None, key
        text = source[weights.start:weights.end]
        assert 'factor = 0' in text, key
        expected = 'lok_olc_ai_reaches_space_tier_one' if key == 'sp_lok_orbital_rocketry' else 'lok_olc_ai_tier'
        assert expected in text, key
    _, triggers = document('common/scripted_triggers/lok_olc_triggers.txt')
    assert child(triggers, 'lok_olc_ai_reaches_space_tier_one') is not None


def main():
    check_tiers_and_war()
    check_satellites()
    check_colonies()
    check_abandon_and_upgrades()
    check_industry()
    check_project_weights()
    print('PASS: AI space tiers, war rules, equipment needs, modules shared, spent and refunded, satellite need scores, colony scoring '
          '(resources, shortages, adjacency, contests, friends, throttle), abandon rule, upgrades, '
          'project AI weights.')
    print('Numeric/static regression checks only; not engine validation.')


if __name__ == '__main__':
    main()
