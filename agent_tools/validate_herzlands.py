"""Static checks for the Herzlands warlord types. Run: python agent_tools/validate_herzlands.py"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OWNER = 'lok_herzlands_effects.txt'
TYPES = 'uniter|regionalist'
RETIRED = re.compile(r'herzlands_warlord_(hegemon|independentist|stabilizer)')
WRITE = re.compile(rf'(set|clr|modify)_country_flag\s*=\s*(\{{\s*flag\s*=\s*)?herzlands_warlord_(?:{TYPES})\b')


def read(path):
    return path.read_text(encoding='utf-8-sig', errors='replace')


def code(text):
    return re.sub(r'#[^\r\n]*', '', text)


def block(text, name):
    start = re.search(rf'(?m)^[ \t]*{re.escape(name)}\s*=\s*\{{', text)
    assert start, f'{name} is missing'
    depth = 0
    for i in range(start.end() - 1, len(text)):
        depth += (text[i] == '{') - (text[i] == '}')
        if not depth:
            return text[start.start():i + 1]
    raise AssertionError(f'{name} is not closed')


def main():
    errors = []
    for folder in ('common', 'events', 'history', 'localisation/english'):
        for path in (ROOT / folder).rglob('*'):
            if path.suffix not in ('.txt', '.yml'):
                continue
            text = code(read(path))
            if RETIRED.search(text):
                errors.append(f'{path.relative_to(ROOT)}: retired warlord type {RETIRED.search(text)[0]}')
            if path.name != OWNER and WRITE.search(text):
                errors.append(f'{path.relative_to(ROOT)}: writes a type flag, use the effects in {OWNER}')

    cores, starting, provinces = {}, {}, {}
    for path in (ROOT / 'history/states').glob('*.txt'):
        text = code(read(path))
        state = int(re.search(r'\bid\s*=\s*(\d+)', text)[1])
        provinces[state] = set(re.search(r'\bprovinces\s*=\s*\{([^}]*)', text)[1].split())
        starting.setdefault((re.search(r'\bowner\s*=\s*(\w+)', text) or ('', ''))[1], set()).add(state)
        for tag in re.findall(r'\badd_core_of\s*=\s*(\w+)', text):
            cores.setdefault(tag, set()).add(state)

    effects = code(read(ROOT / 'common/scripted_effects' / OWNER))
    claims = block(effects, 'lok_grant_herzlands_regionalist_claims')
    lists = {}
    for part in re.split(r'limit\s*=\s*\{\s*tag\s*=\s*', claims)[1:]:
        lists[part[:3]] = [int(s) for s in re.findall(r'\bstate\s*=\s*(\d+)', part)]
    for tag, states in lists.items():
        if len(states) != len(set(states)):
            errors.append(f'{tag}: a claimed state is listed twice')
    # Lists the user defined through starting cores. A map edit can make them stale.
    for tag, sources in {'CLE': ('TAI', 'PAW'), 'STR': ('MEW',)}.items():
        wanted = set().union(*(cores[s] for s in sources))
        if set(lists.get(tag, ())) != wanted:
            errors.append(f'{tag}: claims differ from the starting cores of {" and ".join(sources)}: '
                          f'{sorted(set(lists.get(tag, ())) ^ wanted)}')

    # Everything Elwin starts with, for CLE, PAW and the nations that break away. BLM claims nothing
    former = {int(s) for s in re.findall(r'\bstate\s*=\s*(\d+)', block(effects, 'lok_claim_former_silbershirt_lands'))}
    if former != starting['SIL']:
        errors.append(f'lok_claim_former_silbershirt_lands differs from the starting land of SIL: {sorted(former ^ starting["SIL"])}')
    parts = re.split(r'(?m)^\t(?:else_)?if = \{', claims)[1:]
    sharing = {t for p in parts if 'lok_claim_former_silbershirt_lands = yes' in p for t in re.findall(r'\btag = (\w+)', p)}
    if sharing != {'CLE', 'PAW', 'KKH', 'KVK', 'KTV'} or 'tag = BLM' in claims:
        errors.append(f'the wrong countries claim the former lands of SIL: {sorted(sharing)}')
    # They get the claims when they break away, not only as Regionalists
    fall = block(code(read(ROOT / 'common/scripted_effects/LOK_scripted_effects.txt')), 'SIL_collapse_elwin')
    for tag in ('CLE', 'PAW', 'KKH', 'KVK', 'KTV', 'AKR', 'PMB'):
        if f'{tag} = {{ lok_break_away_from_elwin = yes }}' not in fall:
            errors.append(f'{tag} gets no claims when Elwin collapses')
    triggers = code(read(ROOT / 'common/scripted_triggers/lok_herzlands_triggers.txt'))
    # The AI leaves MEC for last. If MEC counted among the others, it and the players would wait for each other
    for name in ('lok_has_ai_herzlands_unification_target', 'lok_has_other_herzlands_unification_target'):
        if 'NOT = { tag = MEC }' not in block(triggers, name):
            errors.append(f'{name} counts MEC')
    if not all(f'NOT = {{ tag = {t} }}' in block(triggers, 'lok_can_annex_herzlands_puppets') for t in ('PRL', 'AUR')):
        errors.append('PRL or AUR annexes its puppets as a Uniter')
    waits = block(triggers, 'lok_waits_for_herzlands_content')
    own_wars = block(triggers, 'lok_has_own_herzlands_wars')
    if set(re.findall(r'\btag\s*=\s*(\w+)', own_wars)) != {'TAI'} or 'lok_is_exempt_from_herzlands_pressure = yes' not in own_wars:
        errors.append('only AUR and TAI have wars of their own instead of the generic unification wars')
    # A country that can proclaim itself a Uniter must not become a Regionalist first: without claims it
    # would realize its identity at once. Katown proclaims years before 105.
    national = code(read(ROOT / 'common/decisions/lok_herzlands_country_decisions.txt'))
    proclaims = set()
    for name in re.findall(r'(?m)^\t(\w+) = \{', national):
        body = block(national, name)
        if 'lok_become_herzlands_uniter = yes' in body:
            errors.append(f'{name} loops over every state in its tooltip, use lok_proclaim_herzlands_uniter')
        if 'lok_proclaim_herzlands_uniter = yes' in body:
            proclaims.add(re.search(r'allowed = \{ tag = (\w+) \}', body)[1])
            if 'lok_can_still_become_herzlands_uniter = yes' not in body or 'is_subject = no' not in body:
                errors.append(f'{name} can be taken by a country that may not become a Uniter')
            if 'has_war = no' not in body:
                errors.append(f'{name} can be taken during a war')
    # Purrlin proclaims in PRL_event.8, on both ways to unite the south
    league = code(read(ROOT / 'common/scripted_effects/PRL_effects.txt'))
    confederation = block(league, 'lok_PRL_found_confederation')
    if 'id = lok_herzlands.22' in confederation and 'lok_proclaim_herzlands_uniter = yes' in block(league, 'lok_PRL_start_growlzis_gambit'):
        proclaims.add('PRL')
    # Only Uniters may core the whole Herzlands. The confederation must be known as one when it proclaims
    if not 0 < confederation.find('set_country_flag = PRL_confederal_path') < confederation.find('id = lok_herzlands.22'):
        errors.append('PRL gets the right to core the Herzlands as a confederation')
    if 'lok_may_core_the_whole_herzlands = yes' not in block(effects, 'lok_become_herzlands_uniter'):
        errors.append('lok_become_herzlands_uniter opens the Herzlands to those who may not core them')
    aur_focuses = code(read(ROOT / 'common/national_focus/AUR.txt'))
    for focus in ('AUR_chew_slowly', 'AUR_i_need_it_all'):
        if not re.search(rf'id = {focus}\b(?:(?!\n\tfocus = ).)*?lok_proclaim_herzlands_uniter = yes', aur_focuses, re.S):
            errors.append(f'{focus} no longer makes Auralia a Uniter')
    # The coronation makes a Uniter that cores only through its noble houses
    crown = code(read(ROOT / 'common/national_focus/TAI.txt'))
    if not 0 < crown.find('set_country_flag = forming_cat_kingdom') < crown.find('id = lok_herzlands.22') \
            or 'NOT = { has_country_flag = forming_cat_kingdom }' not in block(triggers, 'lok_may_core_the_whole_herzlands'):
        errors.append('the coronation gives no Uniter, or one with coring rights')
    # The wars of Meownich against the east give it cores on the land of the target
    journal = code(read(ROOT / 'common/decisions/lok_journal_entries.txt'))
    for name in ('MEW_invade_struken', 'MEW_trigger_quarries_civil_war', 'MEW_attack_WPR', 'MEW_liberation_of_zuspri'):
        if 'every_owned_state = { add_core_of = MEW }' not in block(journal, name):
            errors.append(f'{name} gives no cores')
    # The leader of a Felinean State is kept whatever party rules, with an ideology of that party
    ideologies = code(read(next((ROOT / 'common/ideologies').glob('*.txt'))))
    kept = block(league, 'lok_PRL_keep_leader')
    for party in re.findall(r'(?m)^\t(\w+) = \{\s*types = \{', ideologies):
        part = re.search(rf'has_government = {party}\b.*?has_ideology = (\w+)', kept, re.S)
        if not part or not re.search(rf'\b{part[1]} = \{{', block(block(ideologies, party), 'types')):
            errors.append(f'lok_PRL_keep_leader has no ideology of {party}')
    if 'lok_releases_felinean_states = yes' not in block(code(read(ROOT / 'common/scripted_triggers/lok_peace_triggers.txt')), 'lok_is_releasable_conquest'):
        errors.append('confederal PRL claims the Herzlands and could release nothing there')
    # Felinean States release nations into the confederation
    release = code(read(ROOT / 'common/scripted_effects/LOK_release_effects.txt'))
    if 'lok_is_felinean_state = yes' not in block(code(read(ROOT / 'common/decisions/lok_general_decisions.txt')), 'decide_fate_of_nation') \
            or any('lok_is_felinean_state = yes' not in block(release, name) for name in ('lok_apply_release_style', 'lok_release_real_occupation_puppet')):
        errors.append('Felinean States cannot release nations')
    waiting = set(re.findall(r'\btag\s*=\s*(\w+)', waits))
    if waiting != proclaims - {'KTW'} or 'lok_has_own_herzlands_wars = yes' not in waits:
        errors.append(f'waiting for content {sorted(waiting)}, able to proclaim {sorted(proclaims)}')
    # The names of a united Herzlands need texts and count for the achievement
    names = read(ROOT / 'localisation/english/national_attributes/LOK_countries_l_english.yml')
    achievement = block(code(read(ROOT / 'common/achievements/LOK_achievements.txt')), 'lok_whole_once_more')
    united = re.findall(r'set_cosmetic_tag = (\w+)', block(effects, 'lok_take_united_herzlands_name'))
    for tag in united + re.findall(r'set_cosmetic_tag = (\w+)', block(effects, 'lok_take_regional_name') + national):
        if not re.search(rf'(?m)^ {tag}:', names):
            errors.append(f'{tag} has no name')
        if tag in united and f'has_cosmetic_tag = {tag}\n' not in achievement.replace('\r', ''):
            errors.append(f'{tag} does not count for lok_whole_once_more')
    # The march of HYP and its tooltip name the starting cores of its four targets
    wanted = set().union(*(cores[t] for t in ('BLM', 'KVK', 'KTV', 'KTW')))
    listed = {int(x) for x in re.findall(r'\bstate = (\d+)', block(effects, 'lok_declare_march_to_katown'))}
    named = {int(x) for x in re.findall(r'\$STATE_(\d+)\$', re.search(r'(?m)^ HYP_march_to_katown_tt:.*', read(ROOT / 'localisation/english/countries/HYP_l_english.yml'))[0])}
    if not wanted == listed == named:
        errors.append(f'march to Katown: cores {sorted(wanted)}, effect {sorted(listed)}, tooltip {sorted(named)}')
    # Doubled regrowth means a bonus as large as the base
    base = re.search(r'\bweekly_regen\s*=\s*([\d.]+)', code(read(ROOT / 'common/script_constants/lok_productivity_constants.txt')))[1]
    repair = block(code(read(ROOT / 'common/ideas/lok_KTW_ideas.txt')), 'KTW_repair_of_katown')
    if float(re.search(r'lok_country_weekly_productivity_regen = ([\d.]+)', repair)[1]) != float(base):
        errors.append('KTW_repair_of_katown no longer doubles the productivity regrowth')
    # Splinters are ordinary Regionalists: nothing here may ask for national content
    if 'nation_content_ended' in block(triggers, 'lok_is_seeking_herzlands_identity') + block(code(read(ROOT / 'common/decisions/categories/lok_general_decision_categories.txt')), 'herzlands_unification_cat'):
        errors.append('Regionalists without national content cannot realize their identity')
    # Frankfurr is shelved behind one trigger
    gated = {
        'common/national_focus/FRA.txt': 1, 'events/FRA_events.txt': 2,
        'common/decisions/categories/lok_general_decision_categories.txt': 2, 'history/countries/FRA - Frankfurr.txt': 1}
    for path, count in gated.items():
        if code(read(ROOT / path)).count('lok_fra_content_is_enabled = yes') != count:
            errors.append(f'{path}: the switch of the FRA content is not checked {count} times')
    for path in ('common/national_focus/PAW.txt', 'history/countries/PAW - Pawris.txt'):
        if code(read(ROOT / path)).count('lok_paw_content_is_enabled = yes') != 1:
            errors.append(f'{path}: the switch of the PAW content is not checked')
    for name in ('uniter', 'regionalist'):
        body = block(effects, f'lok_become_herzlands_{name}')
        if 'lok_stop_being_herzlands_uniter = yes' in body:
            body += block(effects, 'lok_stop_being_herzlands_uniter')
        other = 'regionalist' if name == 'uniter' else 'uniter'
        if f'clr_country_flag = herzlands_warlord_{other}' not in body:
            errors.append(f'lok_become_herzlands_{name} can leave two types on one country')

    # The preparation flag must run out with the decision, or a country is stuck or prepares two wars
    general = read(ROOT / 'common/decisions/lok_general_decisions.txt')
    for constant in ('WAR_PREPARATION_DAYS', 'UNIFICATION_WAR_PREPARATION_DAYS'):
        days = {re.search(rf'(?m)^@{constant}\s*=\s*(\d+)', t)[1]
                for t in (general, read(ROOT / 'common/scripted_effects' / OWNER))}
        if len(days) != 1:
            errors.append(f'@{constant} differs between the decisions and {OWNER}: {sorted(days)}')
    category = block(code(general), 'herzlands_unification_cat')
    for name, tokens in {
        'reunite_herzlands': ('has_country_flag = herzlands_warlord_uniter', 'has_war = no', 'id = lok_herzlands.8', 'lok_is_last_independent_herzlands_warlord = yes', 'capital_scope = { state = 509 }'),
        'herzlands_backstab_ally': ('NOT = { tag = AUR }', 'lok_can_prepare_herzlands_war = yes', 'leave_faction = yes', 'days_remove = @UNIFICATION_WAR_PREPARATION_DAYS', 'lok_has_herzlands_unification_war_target = yes'),
        'lok_herzlands_look_outwards': ('NOT = { has_idea = herzlands_post_strife_settlement }', 'lok_has_herzlands_alignment = yes', 'id = lok_herzlands.25'),
        'herzlands_realize_regional_identity': ('lok_is_seeking_herzlands_identity = yes', 'is_subject = no', 'has_war = no', 'lok_has_enough_herzlands_ambitions = yes', 'lok_realize_regional_identity = yes'),
        'herzlands_unification_war': ('lok_can_prepare_herzlands_war = yes', 'lok_can_reach_herzlands_war_target = yes', 'NOT = { is_in_faction_with = FROM }', 'days_remove = @UNIFICATION_WAR_PREPARATION_DAYS', 'lok_prepare_herzlands_unification_war = yes', 'lok_has_ai_herzlands_unification_target = yes', 'lok_demand_herzlands_submission = yes', 'lok_has_other_herzlands_unification_target = yes'),
        'herzlands_claim_war': ('lok_can_prepare_herzlands_war = yes', 'lok_can_reach_herzlands_war_target = yes', 'NOT = { is_in_faction_with = FROM }', 'lok_has_enough_herzlands_ambitions = yes', 'lok_show_herzlands_demand = yes'),
        'herzlands_break_alliance': ('lok_can_prepare_herzlands_war = yes', 'lok_can_reach_herzlands_war_target = yes', 'leave_faction = yes', 'lok_has_enough_herzlands_ambitions = yes', 'lok_has_herzlands_claim_war_target = yes', 'lok_show_herzlands_demand = yes'),
    }.items():
        body = block(category, name)
        errors += [f'{name} lost "{token}"' for token in tokens if token not in body]
    # Both victories settle the Herzlands. The tooltip names the length, the idea half the base regrowth
    for name in ('lok_mark_herzlands_reunified', 'lok_check_herzlandish_strife'):
        if 'lok_end_herzlandish_strife = yes' not in block(effects, name):
            errors.append(f'{name} does not settle the Herzlands')
    settlement = block(code(read(ROOT / 'common/ideas/lok_misc_ideas.txt')), 'herzlands_post_strife_settlement')
    if float(re.search(r'lok_country_weekly_productivity_regen = ([\d.]+)', settlement)[1]) * 2 != float(base):
        errors.append('herzlands_post_strife_settlement no longer adds half of the productivity regrowth')
    length = re.search(r'(?m)^@SETTLEMENT_DAYS\s*=\s*(\d+)', read(ROOT / 'common/scripted_effects' / OWNER))[1]
    if f'{length} days' not in re.search(r'(?m)^ lok_herzlands_settlement_tt:.*', read(ROOT / 'localisation/english/global/LOK_generic_l_english.yml'))[0]:
        errors.append('lok_herzlands_settlement_tt names another length than @SETTLEMENT_DAYS')
    # Factions are only created by script
    for path in [*(ROOT / 'common/national_focus').glob('*.txt'), *(ROOT / 'common/scripted_effects').glob('*.txt'), *(ROOT / 'events').glob('*.txt')]:
        if re.search(r'can_create_factions\s*=\s*yes', code(read(path))):
            errors.append(f'{path.name} lets a country create its own faction')
    for path in (ROOT / 'common/factions/templates').glob('*.txt'):
        for name in re.findall(r'(?m)^(faction_template_\w+) = \{', code(read(path))):
            if not re.search(r'\bvisible = \{\s*always = no\s*\}', block(code(read(path)), name)):
                errors.append(f'{name} can be created without script')
    # Every Uniter gets conquest targets except those with wars of their own
    if 'lok_has_own_herzlands_wars = no' not in block(effects, 'lok_find_herzlands_unification_targets'):
        errors.append('lok_find_herzlands_unification_targets no longer covers every Uniter without content')
    # Greater Katown is a strategic region on the map
    region = code(read(next((ROOT / 'map/strategicregions').glob('2-*.txt'))))
    inside = set(re.search(r'provinces\s*=\s*\{([^}]*)', region)[1].split())
    wanted = {s for s, p in provinces.items() if p & inside}
    held = block(code(read(ROOT / 'common/scripted_triggers/lok_PRL_triggers.txt')), 'lok_PRL_league_holds_greater_katown')
    taken = block(league, 'lok_PRL_relocate_to_katown')
    texts = read(ROOT / 'localisation/english/countries/PRL_l_english.yml')
    if not wanted == {int(s) for s in re.findall(r'(?m)^\s*(\d+) = \{', held)} == {int(s) for s in re.findall(r'(?m)^\s*(\d+) = \{', taken)} \
            == {int(s) for s in re.findall(r'\$STATE_(\d+)\$', re.search(r'(?m)^ PRL_league_holds_greater_katown_tt:.*', texts)[0])}:
        errors.append(f'PRL_relocate_to_katown does not cover Greater Katown: {sorted(wanted)}')
    # The border rule goes through subjects and faction members and must be fresh before a war is declared
    reach = block(effects, 'lok_find_herzlands_war_reach')
    errors += [f'lok_find_herzlands_war_reach lost {a}' for a in ('array = subjects', 'array = faction_members') if a not in reach]
    for name in ('lok_count_herzlands_ambitions', 'lok_find_herzlands_unification_targets'):
        if 'lok_find_herzlands_war_reach = yes' not in block(effects, name):
            errors.append(f'{name} no longer refreshes the war reach')
    # The three spirits are swapped, so a change to one must reach all
    ideas = code(read(ROOT / 'common/ideas/lok_misc_ideas.txt'))
    spirits = ['herzlands_warlord_idea', 'herzlands_warlord_regionalist_idea', 'herzlands_warlord_uniter_idea']
    if len({' '.join(block(ideas, s).split('{', 1)[1].split()) for s in spirits}) != 1:
        errors.append('the three Herzlands warlord spirits have different content')
    offensive = block(code(read(ROOT / 'common/dynamic_modifiers/LOK_dynamic_modifiers.txt')), 'lok_herzlands_warlord_war_support')
    errors += [f'lok_herzlands_warlord_war_support ignores {s}' for s in spirits if f'has_idea = {s}\n' not in offensive.replace('\r', '')]
    # The coasts from which MEC and NAV can be attacked are the starting coastal states of their neighbours
    with (ROOT / 'map/definition.csv').open(encoding='latin-1') as file:
        coastal = {r[0] for r in (line.split(';') for line in file) if len(r) > 5 and r[5].strip().lower() == 'true'}
    tooltips = read(ROOT / 'localisation/english/global/LOK_decisions_l_english.yml')
    for tag, owners in {'MEC': ('ELO', 'CLE', 'AUR'), 'NAV': ('FRA', 'PTQ')}.items():
        wanted = {s for o in owners for s in starting[o] if coastal & provinces[s]}
        listed = {int(s) for s in re.findall(r'controls_state = (\d+)', block(triggers, f'lok_controls_coast_facing_{tag}'))}
        named = {int(s) for s in re.findall(r'\$STATE_(\d+)\$', re.search(rf'(?m)^ lok_herzlands_reach_{tag}_tt:.*', tooltips)[0])}
        if not wanted == listed == named:
            errors.append(f'coast facing {tag}: map {sorted(wanted)}, trigger {sorted(listed)}, tooltip {sorted(named)}')
    # Capitals used by the collapse, for every warlord whose starting capital is its own core
    collapse = code(read(ROOT / 'common/scripted_effects/lok_herzlands_collapse_effects.txt'))
    listed = {tag: int(s) for s, tag in re.findall(r'(\d+) = \{ (\w{3}) = \{ set_variable = \{ lok_starting_capital', collapse)}
    shared = code(read(ROOT / 'common/scripted_triggers/lok_scripted_triggers.txt'))
    warlords = {t for n in ('is_herzlands_warlord', 'is_releasable_herzlands_warlord') for t in re.findall(r'\btag = (\w{3})\b', block(shared, n))}
    wanted = {}
    for path in (ROOT / 'history/countries').glob('*.txt'):
        if path.name[:3] in warlords:
            state = int(re.search(r'(?m)^\s*capital\s*=\s*(\d+)', code(read(path)))[1])
            if state in cores.get(path.name[:3], ()):
                wanted[path.name[:3]] = state
    if listed != wanted:
        errors.append(f'lok_set_herzlands_starting_capitals differs from history: {sorted(set(listed.items()) ^ set(wanted.items()))}')
    # What the user asked for: the trigger, cores and claims, the Regionalist spirit and no dynamic tags
    if 'start_civil_war' in collapse:
        errors.append('the collapse starts civil wars, which use up dynamic tags')
    for source, name, tokens in (
        (effects, 'lok_update_herzlands_pressure', ('has_war_support < 0', 'id = lok_herzlands.10')),
        (collapse, 'lok_start_herzlands_collapse', ('lok_return_land_outside_herzlands = yes', 'lok_give_rebels_more_states = yes', 'lok_make_splinter_regionalist = yes', 'lok_inform_about_herzlands_collapse = yes')),
        (collapse, 'lok_make_splinter_regionalist', ('lok_reset_herzlands_regionalist = yes',)),
        (collapse, 'lok_fell_herzlands_uniter', ('lok_end_all_wars = yes', 'lok_give_splinters_their_cores = yes',)),
        (collapse, 'lok_give_splinters_their_cores', ('add_core_of', 'add_claim_by', 'remove_core_of')),
        (collapse, 'lok_spawn_splinter_garrisons', ('Basic Garrison', 'Basic Motorized')),
    ):
        body = block(source, name)
        errors += [f'{name} lost "{token}"' for token in tokens if token not in body]
    # The Cat Kingdom falls apart into noble houses. A transfer clears substate_id, so they are remembered first
    houses = code(read(ROOT / 'common/scripted_effects/lok_noble_house_effects.txt'))
    start = block(collapse, 'lok_start_herzlands_collapse')
    order = [start.find(f'{name} = yes') for name in ('lok_remember_noble_estates', 'lok_end_wars_of_collapsing_uniter', 'lok_settle_occupied_states',
                                                      'lok_pick_breakaway_houses', 'lok_break_away_noble_houses', 'lok_make_splinter_regionalist')]
    if -1 in order or order != sorted(order):
        errors.append('the steps of the noble house collapse are missing or out of order')
    for name, tokens in (
        ('lok_create_noble_house', ('copy_tag = BPT', 'LIO = { exists = no }', 'PRL = { exists = no }', 'OST = { exists = no }')),
        ('lok_set_up_noble_house', ('set_country_flag = lok_noble_house_splinter', 'set_country_flag = unique_puppet_country', 'add_core_of', 'TAI_HOUSE_[HOUSE]')),
        ('lok_rule_as_neutral_house', ('ruling_party = neutrality',)),
        ('lok_generate_noble_house_head', ('name = TAI_house_head_[HOUSE]',)),
        ('lok_receive_mewry', ('set_nationality', 'CKG_skip_dismissal', 'ideology = absolutism')),
        ('lok_settle_new_noble_house', ('array = CKG_claiming_houses', 'lok_claim_herzlands_state = yes')),
    ):
        errors += [f'{name} lost "{token}"' for token in tokens if token not in block(houses, name)]
    if 'has_country_flag = lok_noble_house_splinter' not in block(shared, 'is_herzlands_warlord'):
        errors.append('noble houses are not Herzlands warlords')
    known = set(re.findall(r'CKG_overmighty_house_id = (\d+)', read(ROOT / 'common/scripted_localisation/CKG_nobles_scripted_loc.txt')))
    colours = set(re.findall(r'(?m)^TAI_HOUSE_(\d+) = ', read(ROOT / 'common/countries/cosmetic.txt')))
    names = set(re.findall(r'(?m)^ TAI_HOUSE_(\d+):', read(ROOT / 'localisation/english/national_attributes/LOK_countries_l_english.yml')))
    flags = {i for i in known if all((ROOT / 'gfx/flags' / size / f'TAI_HOUSE_{i}.tga').exists() for size in ('', 'medium', 'small'))}
    if not known == colours == names == flags:
        errors.append('noble houses without a colour, name or flag: run generate_house_flags.py')
    heads = set(re.findall(r'(?m)^ TAI_house_head_(\d+):', read(ROOT / 'localisation/english/national_attributes/LOK_characters_l_english.yml')))
    if heads != known:
        errors.append(f'noble houses without a named head: {sorted(heads ^ known)}')
    # Players may release what they conquer, AI Uniters keep the Herzlands, and nations without content release too
    release = block(code(read(ROOT / 'common/scripted_triggers/lok_peace_triggers.txt')), 'lok_is_releasable_conquest')
    if 'is_ai = no' not in release or 'is_ai = yes' not in release:
        errors.append('lok_is_releasable_conquest no longer treats players and AI warlords differently')
    if 'nation_content_ended' in block(code(read(ROOT / 'common/decisions/lok_general_decisions.txt')), 'decide_fate_of_nation'):
        errors.append('nations without content cannot release nations')
    # AUR falls through its own timers only, into the same collapse
    if 'set_country_flag = exempt_from_warlord_collapse_mechanics' not in code(read(next((ROOT / 'history/countries').glob('AUR*')))):
        errors.append('AUR is not exempt from the war support collapse')
    aur = code(read(ROOT / 'events/AUR_events.txt'))
    for number in (40, 41):
        body = re.search(rf'(?ms)^\tid = AUR_event\.{number}\s*$.*?^\}}', aur)[0]
        if 'id = lok_herzlands.10' not in body or 'start_civil_war' in body:
            errors.append(f'AUR_event.{number} does not use the shared collapse')
    # Elwin can only disappear if every state it starts with goes to somebody
    split = block(read(ROOT / 'events/lok_debug_events.txt').split('id = lok_debug.22')[1], 'immediate')
    heirs = set(re.findall(r'is_core_of = (\w+)', split))
    given = {int(s) for s in re.findall(r'\bstate = (\d+)', split)}.union(*(cores[t] for t in heirs))
    left = {s for s in starting.get('SIL', ()) if s not in given}
    if left:
        errors.append(f'lok_debug.22 leaves states to SIL: {sorted(left)}')
    if 'lok_mark_herzlands_reunified = yes' not in block(read(ROOT / 'events/LOK_events.txt').split('id = lok_herzlands.8')[1], 'immediate'):
        errors.append('lok_herzlands.8 no longer marks the Herzlands as reunified')
    actions = code(read(ROOT / 'common/on_actions/LOK_on_actions.txt'))
    for hook, call in (('on_daily_ZZZ', 'lok_update_herzlands_pressure_of_all'), ('on_weekly_ZZZ', 'lok_update_herzlands_blockers'),
                       ('on_weekly_ZZZ', 'lok_check_herzlandish_strife'),
                       ('on_state_control_changed', 'lok_herzlands_state_changed_hands'), ('on_peaceconference_ended', 'lok_herzlands_peace_signed')):
        if f'{call} = yes' not in block(actions, hook):
            errors.append(f'{hook} no longer calls {call}')
    startup = block(actions, 'on_startup')
    errors += [f'{tag} no longer starts as a Regionalist' for tag in ('STR', 'PTQ')
               if f'{tag} = {{ country_event = {{ id = lok_herzlands.23 }} }}' not in startup or tag not in lists]
    if 'potential_cores_array' in startup:
        errors.append('on_startup gives coring rights again, they come with the warlord type')
    for name in ('herzlands_claim_war', 'herzlands_break_alliance'):
        if 'lok_ai_regionalists_still_wait = yes' not in block(category, name):
            errors.append(f'the AI can take {name} before 105')

    # A beaten or collapsing warlord keeps its starting cores only, unless it won in the Herzlands
    effects_text = code(read(ROOT / 'common/scripted_effects/lok_herzlands_effects.txt'))
    strip = block(effects_text, 'lok_lose_gained_cores')
    for part in ('is_herzlands_warlord = yes', 'original_cores_array^num > 0', 'NOT = { has_country_flag = lok_herzlands_reunified }',
                 'NOT = { has_country_flag = lok_herzlands_identity_realized }'):
        if part not in strip:
            errors.append(f'lok_lose_gained_cores lacks {part}')
    fall = block(code(read(ROOT / 'common/scripted_effects/lok_herzlands_collapse_effects.txt')), 'lok_start_herzlands_collapse')
    if not 0 < fall.find('clr_country_flag = lok_herzlands_reunified') < fall.find('lok_lose_gained_cores = yes') < fall.find('lok_settle_occupied_states = yes'):
        errors.append('a collapsing warlord keeps the cores it gained')
    for hook in ('on_peaceconference_ended', 'on_annex'):
        if 'FROM = { lok_lose_gained_cores = yes }' not in block(actions, hook):
            errors.append(f'{hook} leaves the loser its gained cores')
    # The Southern Feline League shares supervised states, after the branches of the confederation
    style = block(code(read(ROOT / 'common/scripted_effects/LOK_release_effects.txt')), 'lok_apply_release_style')
    if not 0 < style.find('lok_PRL_become_felinean_state = yes') < style.find('lok_PRL_become_league_mandate = yes'):
        errors.append('the league releases no supervised states, or the confederation does')
    if 'lok_is_bound_to_union_of_prev = yes' not in block(league, 'lok_PRL_list_league'):
        errors.append('nations released by the league can escape the union')
    if 'lok_PRL_retire_undemocratic_leader = yes' not in block(actions, 'on_ruling_party_change'):
        errors.append('a Felinean State can get an undemocratic leader back')
    if 'always = no' not in block(code(read(ROOT / 'common/scripted_triggers/00_scripted_triggers.txt')), 'is_available_to_collaboration_government'):
        errors.append('collaboration governments are back')
    if 'AUR_swallow_the_free_sun' in code(read(ROOT / 'common/ai_strategy_plans/AUR.txt')):
        errors.append('the AI plan of AUR ignores the conditions of AUR_swallow_the_free_sun')

    for error in errors:
        print('ERROR:', error)
    print('Herzlands warlords:', f'{len(errors)} errors' if errors else 'OK')
    return bool(errors)


if __name__ == '__main__':
    raise SystemExit(main())
