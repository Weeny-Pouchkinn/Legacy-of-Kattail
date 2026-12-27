"""Static check of the Roqualian wars, the Steel Steppes Union and the release rules.

Usage: python agent_tools/validate_solakea.py
"""
import re
from validate_oshia import ROOT, block, source

FREISTAAT = {'236', '254', '255', '730'}


def starting_owners():
    owners = {}
    for path in (ROOT / 'history/states').glob('*.txt'):
        text = re.sub(r'#.*', '', path.read_text(encoding='utf-8-sig', errors='replace'))
        if match := re.search(r'\bowner\s*=\s*(\w{3})\b', text):
            owners[re.search(r'\bid\s*=\s*(\d+)', text)[1]] = match[1]
    return owners


def main():
    triggers = source('common/scripted_triggers/ROQ_triggers.txt')
    effects = source('common/scripted_effects/ROQ_scripted_effects.txt')
    assert set(re.findall(r'state = (\d+)', block(triggers, 'ROQ_freistaat_state'))) == FREISTAAT
    assert set(re.findall(r'(\d+) = \{ ROQ_controls_state', block(triggers, 'ROQ_holds_freistaat'))) == FREISTAAT
    owners, seen = set(starting_owners().values()), set()
    for name in ('natural_border', 'southeast_solakea', 'plaveta'):
        tags = set(re.findall(r'tag = (\w+)', block(triggers, f'ROQ_is_{name}_target')))
        assert tags <= owners, (name, 'not on the map', tags - owners)
        assert not tags & seen, (name, 'in two campaigns', tags & seen)
        seen |= tags
        body = block(effects, f'ROQ_launch_{name}_campaign')
        assert body.index('lok_zeto_shelter = yes') < body.index('declare_war_on'), 'ZETO must be joined before the war'
    tags = set(re.findall(r'tag = (\w+)', block(triggers, 'ROQ_is_natural_border_target')))
    states = set(re.findall(r'(\d+) = \{\s*add_to_array = \{ global\.roq_natural_border_states_array', source('common/on_actions/LOK_on_actions.txt')))
    # 846 and 261 belong to VIX, a target of the second campaign
    strays = {i: starting_owners().get(i) for i in states if starting_owners().get(i) not in tags and int(i) not in {846, 261}}
    asked = {818, 264, 228, 1431, 1432, 846, 261}
    assert asked <= {int(i) for i in states}, ('missing natural border states', asked - {int(i) for i in states})
    assert states and not strays, ('natural border states held by other nations', strays)
    decisions = source('common/decisions/ROQ_decisions.txt')
    for name in ('ROQ_invade_southeast_solakea', 'ROQ_invade_plaveta'):
        assert 'ROQ_natural_borders_come_first = yes' in block(decisions, name), (name, 'can come before the natural borders')
    actions = source('common/on_actions/LOK_on_actions.txt')
    assert 'ROQ_advance_delaparte = yes' in block(actions, 'on_weekly_ROQ')
    assert 'MCF_dissolve_ssu = yes' in block(actions, 'on_weekly_ZZZ')
    journal = source('common/decisions/lok_journal_entries.txt')
    assert 'MCF_found_ssu = yes' in journal and 'won_against_reclamation' not in journal
    assert 'faction_template_ssu' in source('common/factions/templates/lok_ssu.txt')
    # Releases: one nation per owner, and a merge that really compares nations
    release = source('common/scripted_effects/LOK_release_effects.txt')
    create = block(release, 'lok_create_blank_occupation_puppet')
    assert 'lok_release_own_cores' in block(release, 'lok_release_real_occupation_puppet'), 'the engine release strips our cores'
    assert create.index('lok_add_to_existing_release = yes') < create.index('lok_release_real_occupation_puppet = yes')
    assert block(release, 'lok_check_dynamic_puppet_reunifications').count('lok_save_merge_source_tag = yes') == 3
    fate = source('common/decisions/lok_general_decisions.txt')
    assert re.search(r'set_country_flag = decided_fate_of_@FROM\s', fate), 'the fate of a nation is settled once, without a time limit'
    assert 'target_array = lok_fate_candidates' in fate and 'target_array = lok_return_candidates' in fate
    assert 'lok_update_release_candidates = yes' in source('common/on_actions/LOK_on_actions.txt')
    # The AI releases the smallest nation first. An invalid pick would block every other release
    pick = block(release, 'lok_pick_smallest_fate_candidate')
    for trigger in ('lok_can_be_fate_target = yes', 'lok_fate_is_undecided = yes'):
        assert trigger in pick and trigger in block(fate, 'decide_fate_of_nation'), (trigger, 'not shared')
    assert 'var:lok_smallest_fate_candidate = { tag = FROM }' in block(fate, 'decide_fate_of_nation')
    assert 'lok_pick_smallest_fate_candidate = yes' in block(release, 'lok_update_release_candidates')
    assert source('events/LOK_events.txt').count('lok_pick_smallest_fate_candidate = yes') == 2, 'pick again after each answer'
    # any_country_with_original_tag and its relatives do nothing without original_tag_to_check
    for folder in ('common', 'events'):
        for path in (ROOT / folder).rglob('*.txt'):
            text = re.sub(r'#.*', '', path.read_text(encoding='utf-8-sig', errors='replace'))
            for match in re.finditer(r'\w+_country_with_original_tag = \{', text):
                assert text[match.end():].split()[0] == 'original_tag_to_check', (path.name, match[0])
    print('Solakea OK:', len(seen), 'campaign targets')


if __name__ == '__main__':
    main()
