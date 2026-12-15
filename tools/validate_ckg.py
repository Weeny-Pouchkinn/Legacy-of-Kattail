"""Read-only contract checks for the Cat Kingdom noble houses rework (2026-12-06).

Source regressions only, not an emulation of HOI4.
Run from any directory with: python tools/validate_ckg.py
Plan: modding_documentation/agent_memory/plans/ckg-noble-houses-rework.md
"""
from __future__ import annotations

from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'legacy_of_kattail_painter/painter_data'))
from model import child, parse, scalar, walk  # noqa: E402,F401  (re-exported for older tests)

TREE = 'common/national_focus/CAT_KINGDOM.txt'
PARKED = 'common/national_focus/CKG_parked_focuses.txt'
EFFECTS = 'common/scripted_effects/CKG_nobles_effects.txt'
HOUSES_WITH_TREES = {101: 'Pawlissier', 102: 'Catburg', 103: 'Chameownix', 104: 'Kibbles', 105: 'Kattensbach',
                     106: 'Purrsen', 107: 'Bayarn', 108: 'Ludenclaw', 109: 'Goridolf', 110: 'Highclaw',
                     111: 'Clatz', 112: 'Meorner', 114: 'Beumien', 115: 'Glong', 116: 'Krallenzollern',
                     117: 'Verratel'}
ALL_HOUSES = [101, 102, 103, 104, 105, 106, 107, 108, 109, 110, 111, 112, 114, 115, 116, 117]
# 0 root, 1/2 Bolster/Elevate (10/20 states), 3 Ascendant (30 states), the rest house content.
SUFFIXES = ['0', '1', '2', '3', '11', '12', '21', '22', '23', '24', '31', '32']
HEART = 'CKG_at_the_heart_of_the_herzlands'
SLOTS = 8
KONIGPLANS = {
    'CKG_konigplan_schlussfaschism': 'CKG_northern_purrgundy',
    'CKG_konigplan_ost': 'CKG_march_to_purrsia',
    'CKG_konigplan_westen': 'CKG_integrate_the_rattish',
    'CKG_konigplan_sud': 'CKG_down_south_in_capitalism_land',
    'CKG_konigplan_feline': 'CKG_royal_logistics_clique',
    'CKG_konigplan_ezikanien': 'CKG_our_lifeblood',
}
# D focuses need either of their B/C focuses (one OR prerequisite).
EITHER = {
    'CKG_crush_silly_mechanists': 4, 'CKG_our_loyal_fleet': 2, 'CKG_cross_high_sea': 2,
    'CKG_strike_at_himezulte': 2, 'CKG_restore_order_to_the_east': 2,
}


def load(relative):
    t = (ROOT / relative).read_text(encoding='utf-8-sig')
    plain = re.sub(r'"(?:\\.|[^"\\])*"|#[^\n]*', '', t)
    depth = 0
    for c in re.findall(r'[{}]', plain):
        depth += 1 if c == '{' else -1
        assert depth >= 0, (relative, 'unexpected closing brace')
    assert depth == 0, (relative, 'unclosed block')
    return t, parse(t)


def values(t, nodes, key):
    return [t[n.value_start:n.end].strip('"') for _, n in walk(nodes) if n.key == key and n.children is None]


def focus_blocks(text):
    """id -> focus body text (top-level focus blocks of one file)."""
    out = {}
    plain = re.sub(r'#[^\n]*', '', text)
    for m in re.finditer(r'\n\tfocus = \{', plain):
        d, j = 0, m.end() - 1
        while True:
            if plain[j] == '{':
                d += 1
            elif plain[j] == '}':
                d -= 1
                if d == 0:
                    break
            j += 1
        body = plain[m.start():j + 1]
        fid = re.search(r'\n\t\tid = (\S+)', body).group(1)
        assert fid not in out, ('duplicate focus', fid)
        out[fid] = body
    return out


def block(text, name):
    i = text.index('\n' + name + ' = {')
    d, j = 0, text.index('{', i)
    while True:
        if text[j] == '{':
            d += 1
        elif text[j] == '}':
            d -= 1
            if d == 0:
                return text[i:j + 1]
        j += 1


def check_constants():
    t, _ = load('common/script_constants/CKG_nobles_constants.txt')
    want = {'max_accepted': SLOTS, 'slot_array_size': SLOTS + 1,'max_states_per_house': 30, 'founding_states_per_house': 5,
            'tier_1': 10, 'tier_2': 20, 'tier_3': 30, 'grant_compliance': 60, 'claim_compliance': 40,
            'summon_pp_cost': 150, 'crown_id': 113, 'last_house_id': 117}
    for k, v in want.items():
        m = re.search(r'\n\t%s = ([\d.]+)' % k, t)
        assert m and float(m.group(1)) == v, ('constant', k)


def check_tree():
    t, _ = load(TREE)
    p, _ = load(PARKED)
    tree, parked = focus_blocks(t), focus_blocks(p)
    assert not set(tree) & set(parked), 'focus in both trees'
    assert len(parked) == 38, len(parked)
    assert re.search(r'id = CKG_PARKED_TREE\s*country = \{\s*factor = 0\s*\}', p), 'parked tree must never load'
    for fid, body in tree.items():
        for bad in ('CKG_has_parliamentary_support', 'state_core_threshold', 'reduce_compliance_coring',
                    'CKG_establish_', 'CKG_estates.', 'CKG_can_establish_house', 'add_core_of = ROOT'):
            assert bad not in body, (fid, bad)
        assert 'ai_will_do' in body, (fid, 'ai_will_do')
    assert HEART in tree and 'relative_position_id' not in tree[HEART], 'the Heart is the absolute anchor'
    for root, a in KONIGPLANS.items():
        assert root in tree and 'cost = 1' in tree[root], root
        assert 'relative_position_id = %s' % HEART in tree[root], (root, 'placed relative to the Heart')
        assert 'prerequisite = { focus = %s }' % HEART in tree[root], (root, 'needs the Heart')
        assert 'prerequisite = { focus = %s }' % root in tree[a], (a, root)
    for fid, body in tree.items():
        if fid != HEART and not fid.startswith(('CKG_unrevealed_house_',)) and not re.match(
                r'CKG_(%s)_0$' % '|'.join(HOUSES_WITH_TREES.values()), fid):
            assert 'relative_position_id' in body, (fid, 'Königplan/house focus must be relative')
    for fid, n in EITHER.items():
        pre = re.findall(r'prerequisite = \{([^}]*)\}', tree[fid])
        assert len(pre) == 1 and pre[0].count('focus =') == n, (fid, 'needs either B or C')
    assert re.search(r'mutually_exclusive = \{\s*focus = CKG_an_alliance_with_the_zuspri\s*\}', tree['CKG_the_zuspri_march'])
    for k in range(1, SLOTS + 1):
        body = tree['CKG_unrevealed_house_%d' % k]
        assert 'CKG_slot_house_array^%d = 0' % k in body and 'always = no' in body, k
    assert 'CKG_unrevealed_house_%d' % (SLOTS + 1) not in tree
    eff, _ = load(EFFECTS)
    tiers = block(eff, 'CKG_complete_house_focuses')
    for hid, name in HOUSES_WITH_TREES.items():
        for s in SUFFIXES:
            assert 'CKG_%s_%s' % (name, s) in tree, ('missing house focus', name, s)
        rootb = tree['CKG_%s_0' % name]
        assert 'value = %d' % hid in rootb and rootb.count('offset = {') == SLOTS - 1, (name, 'slot offsets')
        assert 'CKG_%s_4' % name not in tree, (name, 'Ascendant is _3 now')
        for s in SUFFIXES[1:]:
            assert 'relative_position_id = CKG_%s_0' % name in tree['CKG_%s_%s' % (name, s)], (name, s)
        asc = tree['CKG_%s_3' % name]
        assert 'prerequisite = { focus = CKG_%s_2 }' % name in asc, name
        ideas = load('common/ideas/lok_CKG_nobles_ideas.txt')[0]
        previous = None
        for level, penalty in enumerate(('-0.05', '-0.10', '-0.15'), 1):
            idea = 'CKG_%s_tier_%d' % (name, level)
            if hid == 101:
                idea = 'CKG_pawlissier_' + ('tier_%d' % level if level < 3 else 'ascendant')
            spirit = block(ideas, '\t\t' + idea)
            assert re.findall(r'political_power_factor = ([-.0-9]+)', spirit) == [penalty], idea
            assert 'political_power_gain =' not in spirit, idea
            reward = tree['CKG_%s_%d' % (name, level)]
            assert idea in reward, idea
            if previous:
                assert 'remove_idea = ' + previous in reward, idea
            previous = idea
        for s, n in (('1', 1), ('2', 2), ('3', 3)):
            assert 'tooltip = CKG_house_tier_%d_tt' % n in tree['CKG_%s_%s' % (name, s)], (name, s, 'state requirement')
        # Roots and all three state milestones complete automatically.
        assert 'complete_national_focus = CKG_%s_0' % name in tiers, (name, 'root auto')
        for s in ('1', '2', '3'):
            assert 'complete_national_focus = CKG_%s_%s' % (name, s) in tiers, (name, 'auto', s)


def check_nobles():
    eff, _ = load(EFFECTS)
    setup = block(eff, 'CKG_nobles_setup')
    assert 'CKG_clear_kingdom_coring = yes' in setup and 'CKG_found_house_lands = yes' in setup
    assert 'clear_array = potential_cores_array' in block(eff, 'CKG_clear_kingdom_coring')
    grant = block(eff, 'CKG_grant_state_to_house')
    assert 'CKG_set_noble_coring_threshold = yes' in grant
    thr = block(eff, 'CKG_set_noble_coring_threshold')
    assert 'claim_compliance' in thr and 'grant_compliance' in thr and 'KUS_add_state_to_coring_array' in thr
    old, _ = load('common/scripted_effects/CKG_estates_effects.txt')
    click = block(old, 'CKG_state_estate_click')
    assert 'CKG_grant_state_to_house = yes' in click
    assert 'add_political_power' not in click and 'substate_id = 0' not in click, 'no revocation'
    tai, _ = load('common/national_focus/TAI.txt')
    i, j = tai.index('CKG_nobles_setup = yes'), tai.index('load_focus_tree = CAT_KINGDOM_TREE')
    assert i < j < tai.index('CKG_refresh_houses = yes'), 'setup before tree load, refresh after'
    assert 'CKG_found_estates = yes' not in tai
    on, _ = load('common/on_actions/LOK_on_actions.txt')
    assert 'CKG_advance_estate_opinions = yes' not in on and 'CKG_on_noble_state_lost = yes' in on
    trig, _ = load('common/scripted_triggers/CKG_estates_triggers.txt')
    assert 'hidden_trigger = { always = yes }' in block(trig, 'CKG_has_parliamentary_support')
    ideas, _ = load('common/ideas/lok_CKG_nobles_ideas.txt')
    for h in ALL_HOUSES:
        assert 'CKG_house_%d_elated = {' % h in ideas and 'CKG_house_%d_outraged = {' % h in ideas, h
    ev, _ = load('events/CKG_nobles_events.txt')
    for h in [1, 2] + ALL_HOUSES:
        assert 'id = CKG_nobles.%d' % h in ev, h
    om = block(eff, 'CKG_check_overmighty')
    assert 'CKG_set_house_mood' not in om, 'overmighty no longer outrages houses'
    assert 'id = CKG_nobles.1 }' in om and 'id = CKG_nobles.2 }' in om
    om_idea = ideas[ideas.index('CKG_overmighty_house = {'):]
    om_idea = om_idea[:om_idea.index('\n\t\t}')]
    for m in ('stability_weekly = -0.001', 'war_support_weekly = -0.001', 'stability_factor = -0.25',
              'industrial_capacity_factory = -0.25', 'industrial_capacity_dockyard = -0.25',
              'production_speed_buildings_factor = -0.25', 'compliance_growth = -0.20', 'resistance_growth = 0.20'):
        assert m in om_idea, ('overmighty modifier', m)
    for hid, name in HOUSES_WITH_TREES.items():
        unl = block(eff, 'CKG_unlock_house_%s' % name.lower())
        assert 'substate_id_temp = %d' % hid in unl and 'CKG_can_accept_house = yes' in unl, name
    assert 'previous_owner = owner' in grant
    action = block(trig, 'CKG_estate_action_enabled')
    assert all(x in action for x in ('CKG_state_unassigned = yes', 'global.herzlands_states_array',
                                     'CKG_crown_slots_used < CKG_crown_authority'))
    assert 'CKG_designate_crownland = yes' in click
    setup = block(eff, 'CKG_nobles_setup')
    assert '84 = { CKG_designate_crownland = yes }' in setup and 'CKG_increase_crown_authority = yes' in setup
    assert 'add_core_of = ROOT' in block(eff, 'CKG_designate_crownland')
    assert 'CKG_crown_pp = 0.05' in block(eff, 'CKG_increase_crown_authority')
    assert 'CKG_crown_slots_used =' not in block(eff, 'CKG_refresh_houses')
    assert 'CKG_offer_constitution = yes' in focus_blocks(load(TREE)[0])[HEART]
    mods = load('common/dynamic_modifiers/CKG_dynamic_modifiers.txt')[0]
    assert 'political_power_factor = CKG_crown_pp' in block(mods, 'CKG_crown_power')
    assert all(x + ' = 0.25' in block(mods, 'CKG_crownland') for x in ('local_factories', 'local_manpower'))
    assert 'clr_state_flag = CKG_permanent_crownland' not in eff
    assert 'NOT = { has_state_flag = CKG_permanent_crownland }' in block(
        load('common/scripted_triggers/CKG_nobles_triggers.txt')[0], 'CKG_state_unassigned')
    assert 'CKG_permanent_crownland' in focus_blocks(load(TREE)[0])['CKG_Chameownix_31']
    for option in ('1.b', '4.c'):
        assert 'name = CKG_event.' + option + '\n\t\tCKG_increase_crown_authority = yes' in load('events/CKG_events.txt')[0]
    assert 'CKG_grant_makes_overmighty' in block(eff, 'CKG_refresh_houses')
    decisions, _ = load('common/decisions/TAI_estates_decisions.txt')
    categories, _ = load('common/decisions/categories/lok_general_decision_categories.txt')
    category = block(categories, 'CKG_politics_cat')
    assert 'scripted_gui =' not in category and 'CAT_KINGDOM_TREE' in category
    missions, _ = load('common/decisions/CKG_missions.txt')
    assert decisions.startswith('CKG_politics_cat = {') and missions.startswith('CKG_politics_cat = {')
    dispatch, _ = load('common/scripted_effects/CKG_missions.txt')
    gates, _ = load('common/scripted_triggers/CKG_missions.txt')
    assert 'max_active_missions' in block(gates, 'CKG_mission_room')
    draw = block(dispatch, 'CKG_dispatch_mission')
    assert 'CKG_mission_room = yes' in draw
    assert 'trigger =' not in draw and 'recruit_character =' not in dispatch
    assert 'random_list =' not in draw
    candidates = re.findall(r'CKG_mission_eligible_(\d+) = yes \} add_to_temp_array = \{ array = CKG_draw_houses value = (\d+)', draw)
    assert sorted((int(h), int(v)) for h, v in candidates) == [(h, h) for h in ALL_HOUSES]
    assert [int(v) for h, v in candidates if h in ('101', '103') and h != '101'] == [103]
    assert draw.count('set_temp_variable = { CKG_draw_index = 0 }') == 2
    assert draw.count('check_variable = { CKG_draw_count > 1 }') == 2
    pools = re.findall(r'CKG_draw_house = (\d+) \} \}\n(.*?)^\t\t\t\}', draw, re.M | re.S)
    assert len(pools) == 16
    for h, pool in pools:
        requests = re.findall(r'CKG_eligible_(\w+) = yes \} add_to_temp_array = \{ array = CKG_draw_requests value = (\d+)', pool)
        assert requests and ('land_' + h) in dict(requests)
        assert set(dict(requests)) == set(re.findall(r'CKG_eligible_(\w+) = yes', block(gates, 'CKG_mission_eligible_' + h)))
        for key, eid in requests:
            assert 'CKG_draw_request = %s } } CKG_issue_%s = yes' % (eid, key) in draw
            issue = block(dispatch, 'CKG_issue_' + key)
            assert 'CKG_can_issue_%s = yes' % h in issue
            assert 'id = CKG_missions.%s }' % eid in issue
            if h == '103':
                assert 'country_event = { id = CKG_missions.%s }' % eid in issue
    assert 'recruit_character = TAI_Klaus_Chameownix' in load('history/countries/TAI - Tailsbaden.txt')[0]
    for h, mission in [(101, 'CKG_modernize_royal_agriculture'), (103, 'CKG_secure_fissiles')]:
        body = block(missions, '\t' + mission)
        assert 'selectable_mission = no' in body and 'fire_only_once = no' in body
        assert body.count('CKG_resolve_%d = yes' % h) == 2
        assert 'activate_mission = ' + mission in load('events/CKG_missions.txt')[0]
        gate = block(gates, 'CKG_can_issue_%d' % h)
        assert 'CKG_active_mission_houses' in gate and 'CKG_mission_cooldown_%d' % h in gate
    popups = load('events/CKG_missions.txt')[0]
    debug = block(missions, 'debug_decisions')
    assert 'activate_mission =' not in debug + dispatch
    assert 'has_manpower' not in popups and 'has_political_power' not in popups
    offers = re.findall(r'^(?:unit_leader|country)_event = \{(.*?)^\}', popups, re.M | re.S)
    offered = {}
    for offer in offers:
        if 'activate_mission =' in offer:
            options = offer.split('\n\toption = {')[1:]
            assert len(options) == 3 and 'activate_mission =' in options[0]
            assert 'CKG_refuse_diplomatically = yes' in options[1]
            assert 'CKG_refuse_forcefully = yes' in options[2]
            offered[re.search(r'id = (CKG_missions\.\d+)', offer).group(1)] = offer
    assert len(offered) == 27  # 24 demands and three Alice fallbacks
    assert re.findall(r'^\t(\w+) = \{', debug, re.M) == ['CKG_debug_dispatch']
    assert 'CKG_dispatch_mission = yes' in debug and 'is_debug = yes' in debug
    assert 'CKG_debug_offer_mode' not in debug + dispatch
    issues = set(re.findall(r'(CKG_issue_\w+) = yes', draw))
    assert len(issues) == 24
    for button in issues:
        issue = block(dispatch, button)
        ids = re.findall(r'id = (CKG_missions\.\d+)', issue)
        assert ids and all(event in offered for event in ids), button
        for house, portrait in [(106, 'FRA_Frederick_Pawlliam'), (111, 'KVK_Alice_Clatz'), (112, 'LIO_Meorner')]:
            if 'CKG_can_issue_%d = yes' % house in issue:
                assert 'large = GFX_portrait_' + portrait in issue, button
    close = block(dispatch, 'CKG_close_request')
    for h in ALL_HOUSES:
        assert 'flag = CKG_mission_cooldown_%d days = 180' % h in close
        assert 'NOT = { has_country_flag = CKG_mission_cooldown_%d }' % h in block(gates, 'CKG_can_issue_%d' % h)
    for key in re.findall(r'^(CKG_issue_\w+) =', dispatch, re.M):
        issue = block(dispatch, key)
        house = re.search(r'CKG_active_mission_houses value = (\d+)', issue).group(1)
        assert 'CKG_can_issue_%s = yes' % house in issue
    assert 'CKG_refresh_houses = yes' in block(eff, 'CKG_toggle_estate')
    for h in ALL_HOUSES:
        manage = block(decisions, '\tCKG_manage_%d' % h)
        summon = block(decisions, '\tCKG_summon_%d' % h)
        assert 'CKG_toggle_estate = yes' in manage and 'cost = 0' in manage
        assert 'CKG_dismissed_houses_array' in summon and 'max_accepted' in summon
        assert 'cost = constant:ckg_nobles.summon_pp_cost' in summon and 'CKG_accept_house = yes' in summon
        for action in (manage, summon):
            assert 'CKG_claiming_houses value = %d' % h in action
            assert 'substate_id_temp = %d' % h in action
        arrival = ev.split('id = CKG_nobles.%d\n' % h, 1)[1].split('\n}', 1)[0]
        assert 'CKG_arrival_open = yes' in arrival
        assert 'TAI_unlocked_noble_house_array value = %d' % h in arrival
    assert 'CKG_arrival_open = {' not in ev and 'CKG_requires_estate = {' not in load(TREE)[0]
    assert 'is_in_array = { array = CKG_dismissed_houses_array' in block(eff, 'CKG_accept_house_silent')
    tree = focus_blocks(load(TREE)[0])
    for h in (103, 106, 111, 112):
        for suffix in SUFFIXES[1:]:
            fid = 'CKG_%s_%s' % (HOUSES_WITH_TREES[h], suffix)
            assert 'completion_reward = {' in tree[fid], fid
    assert 'add_political_power = -250' in tree['CKG_Purrsen_32'] and 'available =' not in tree['CKG_Purrsen_32']
    assert 'CKG_np_war_support_weekly = 0.001' in tree['CKG_Meorner_21']
    starting = re.findall(r'CKG_starting_estate_states value = (\d+)', block(eff, 'CKG_found_house_lands'))
    assert set(starting[5:10]) == {'78', '1452', '538', '1454', '1455'}
    tags = (ROOT / 'common/technology_tags/00_technology.txt').read_text(encoding='utf-8')
    assert '\tcat_food' in tags
    ind = (ROOT / 'common/technologies/industry.txt').read_text(encoding='utf-8')
    assert ind.count('\t\t\tcat_food') == 23


def main():
    check_constants()
    check_tree()
    check_nobles()
    print('validate_ckg.py: PASS (noble houses contracts)')


if __name__ == '__main__':
    main()
