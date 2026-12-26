"""Static check of the Roqualian wars, the Steel Steppes Union and the release rules.

Usage: python agent_tools/validate_solakea.py
"""
import re
from validate_oshia import ROOT, block, source

FREISTAAT = {'236', '254', '255', '730'}


def owned_tags():
    return {m[1] for p in (ROOT / 'history/states').glob('*.txt')
            if (m := re.search(r'\bowner\s*=\s*(\w{3})\b', re.sub(r'#.*', '', p.read_text(encoding='utf-8-sig', errors='replace'))))}


def main():
    triggers = source('common/scripted_triggers/ROQ_triggers.txt')
    effects = source('common/scripted_effects/ROQ_scripted_effects.txt')
    assert set(re.findall(r'state = (\d+)', block(triggers, 'ROQ_freistaat_state'))) == FREISTAAT
    assert set(re.findall(r'(\d+) = \{ ROQ_controls_state', block(triggers, 'ROQ_holds_freistaat'))) == FREISTAAT
    owners, seen = owned_tags(), set()
    for name in ('natural_border', 'southeast_solakea', 'plaveta'):
        tags = set(re.findall(r'tag = (\w+)', block(triggers, f'ROQ_is_{name}_target')))
        assert tags <= owners, (name, 'not on the map', tags - owners)
        assert not tags & seen, (name, 'in two campaigns', tags & seen)
        seen |= tags
        body = block(effects, f'ROQ_launch_{name}_campaign')
        assert body.index('lok_zeto_shelter = yes') < body.index('declare_war_on'), 'ZETO must be joined before the war'
    actions = source('common/on_actions/LOK_on_actions.txt')
    assert 'ROQ_advance_delaparte = yes' in block(actions, 'on_weekly_ROQ')
    assert 'MCF_dissolve_ssu = yes' in block(actions, 'on_weekly_ZZZ')
    journal = source('common/decisions/lok_journal_entries.txt')
    assert 'MCF_found_ssu = yes' in journal and 'won_against_reclamation' not in journal
    assert 'faction_template_ssu' in source('common/factions/templates/lok_ssu.txt')
    # Releases: one nation per owner, and a merge that really compares nations
    release = source('common/scripted_effects/LOK_release_effects.txt')
    create = block(release, 'lok_create_blank_occupation_puppet')
    assert create.index('lok_add_to_existing_release = yes') < create.index('lok_release_real_occupation_puppet = yes')
    assert block(release, 'lok_check_dynamic_puppet_reunifications').count('lok_save_merge_source_tag = yes') == 3
    # any_country_with_original_tag and its relatives do nothing without original_tag_to_check
    for folder in ('common', 'events'):
        for path in (ROOT / folder).rglob('*.txt'):
            text = re.sub(r'#.*', '', path.read_text(encoding='utf-8-sig', errors='replace'))
            for match in re.finditer(r'\w+_country_with_original_tag = \{', text):
                assert text[match.end():].split()[0] == 'original_tag_to_check', (path.name, match[0])
    print('Solakea OK:', len(seen), 'campaign targets')


if __name__ == '__main__':
    main()
