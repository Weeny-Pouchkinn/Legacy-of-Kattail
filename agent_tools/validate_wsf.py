"""Static regression check for the scheduled West Flusion split. Run without arguments."""
from collections import Counter
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / 'legacy_of_kattail_painter/painter_data'))
from model import child, parse, scalar
sys.path.insert(0, str(ROOT / 'agent_tools'))
from west_flusion_flags import REGIONS

SOLAKEAN = {'ORE', 'BLA', 'DHA'}  # the other claimants are Katzen with their own divisions
IDEOLOGIES = {'communism': 'Communes', 'socialism': 'Communes', 'social_democratic': 'Republic', 'social_liberal': 'Republic',
              'democratic': 'Republic', 'social_conservative': 'Republic', 'authoritarian_democratic': 'State',
              'neutrality': 'State', 'gestalt': 'State', 'fascism': 'League'}


def source(path):
    return (ROOT / path).read_text(encoding='utf-8-sig')


def main():
    events = source('events/WSF_events.txt')
    effects = source('common/scripted_effects/WSF_effects.txt')
    decisions = source('common/decisions/WSF_decisions.txt')
    actions = source('common/on_actions/LOK_on_actions.txt')
    loc = source('localisation/english/countries/WSF_l_english.yml')
    loc += source('localisation/english/national_attributes/LOK_countries_l_english.yml')
    loc += source('localisation/english/national_attributes/LOK_parties_l_english.yml')
    blocks = {}
    news = set()
    for node in parse(events):
        if node.key not in ('news_event', 'country_event'):
            continue
        key = scalar(events, node.children, 'id')
        assert key not in blocks, key
        blocks[key] = events[node.start:node.end]
        if scalar(events, node.children, 'hidden') != 'yes':
            number = int(key.split('.')[1])
            picture = ('GFX_report_event_generic_handshake' if 40 <= number <= 42
                       else 'GFX_news_event_diplomacy' if number == 110
                       else 'GFX_news_event_victory' if number >= 101 else 'GFX_news_event_burning_city')
            assert scalar(events, node.children, 'picture') == picture, key
        if node.key == 'news_event':
            assert scalar(events, node.children, 'major') == 'yes', key
            news.add(key)
    for key in re.findall(r'\bid = (LOK_WSF\.\d+)', events + effects + decisions):
        assert key in blocks, key
    for key in re.findall(r'(?:title|desc|name) = (LOK_WSF\.\d+\.\w+)', events):
        assert loc.count(' ' + key + ':0 ') == 1, key
    assert news == {f'LOK_WSF.{i}' for i in [11, 13, 14, 16, 21, *range(101, 109), 110]}
    assert 'every_owned_state = { set_state_flag = WSF_starting_state }' in actions
    assert 'has_state_flag = WSF_starting_state' in effects
    assert 'add_core_of = PREV' in effects.split('WSF_set_up_claimant = {')[1].split('\n}')[0]
    for text in (events, effects, decisions):
        assert 'create_dynamic_country' not in text and 'WSF_claimant_id' not in text
    owners, vp, pro, provinces = {}, {}, set(), {}
    regions = {tag: set() for tag in REGIONS}
    land = {int(row.split(';')[0]) for row in source('map/definition.csv').splitlines() if ';land;' in row}
    for path in (ROOT / 'history/states').glob('*.txt'):
        text = re.sub(r'#.*', '', path.read_text(encoding='utf-8-sig'))
        for tag in set(re.findall(r'\badd_core_of\s*=\s*(\w+)', text)) & set(regions):
            regions[tag].add(int(re.search(r'\bid\s*=\s*(\d+)', text)[1]))
        if not re.search(r'\bowner\s*=\s*WSF\b', text):
            continue
        sid = int(re.search(r'\bid\s*=\s*(\d+)', text)[1])
        owners[sid] = 'WSF'
        for pid in re.findall(r'\d+', re.search(r'provinces\s*=\s*\{([^}]*)', text)[1]):
            provinces[int(pid)] = sid
        assert re.search(r'\badd_core_of\s*=\s*WSF\b', text), path
        if re.search(r'\badd_core_of\s*=\s*PRO\b', text):
            pro.add(sid)
        vp[sid] = max(map(int, re.findall(r'victory_points\s*=\s*\{\s*\d+\s+(\d+)', text)), default=0)
    assert len(owners) == 73 and owners[1903] == 'WSF' and pro == {913, 914, 912, 164}
    assert regions == {tag: set(states) for tag, (_, states) in REGIONS.items()}
    assert sum(map(len, regions.values())) == len(set().union(*regions.values())) and set().union(*regions.values()) <= set(owners)
    schedule = re.findall(r'country_event = \{ id = (LOK_WSF\.\d+) days = (\d+) \}', blocks['LOK_WSF.1'])
    assert [int(d) for _, d in schedule] == [1, 2, 3, 4, 5, 6, 13, 14, 15, 16, 17]
    enlist = blocks['LOK_WSF.17']
    assert 'set_global_flag = WSF_war_ready' in blocks['LOK_WSF.12'] and 'WSF_enter_war = yes' in enlist
    assert 'set_country_flag = WSF_claimant' in blocks['LOK_WSF.1']
    assert 'WSF_install_zimmewrman = yes' in enlist and 'name = FKN_Zimmewrman' in effects and 'retire_character = FKN_Zimmewrman' in effects
    for path in (ROOT / 'history/countries').glob('*.txt'):
        text = re.sub(r'#.*', '', path.read_text(encoding='utf-8-sig'))
        assert 'FKN_Zimmewrman' not in text, path
    tags = source('common/country_tags/00_countries.txt')
    for tag, (title, _) in REGIONS.items():
        assert re.search(rf'(?m)^{tag} = ', tags), tag
        for ideology, form in IDEOLOGIES.items():
            assert f' {tag}_{ideology}:0 "{form} of {title}"' in loc and f' {tag}_{ideology}_party:0 ' in loc, (tag, ideology)
        names = [tag, *(tag + '_' + i for i in IDEOLOGIES), *([tag + '_CIVIL_WAR', tag + '_UNITED'] if tag != 'NVO' else [])]
        for name in names:
            for size in ('', 'medium/', 'small/'):
                assert (ROOT / f'gfx/flags/{size}{name}.tga').is_file(), (size, name)
    assert '$PARTY$' not in effects and 'WSF_set_up_claimant = {' not in events
    for tag in ('NWG', 'PRO', 'KOT'):
        attack = decisions.split('is_in_faction_with = ' + tag)[1].split('declare_war_on')[0]
        assert 'has_country_flag = WSF_aligned' in attack and 'has_war = no' in attack, tag
    align = effects.split('WSF_align = {')[1].split('WSF_raise_guard = {')[0]
    assert set(re.findall(r'\btag = (\w+)', align)) == {'WSF', 'DHA', 'BLA', 'CHE', 'NDR'}
    assert effects.count('WSF_withdraw_aid = yes') == 2 and events.count('WSF_rally_aid = yes') == 2
    assert 'idea = WSF_civil_war_recovery' in effects.split('WSF_reunite = {')[1]
    pairs = set()
    caps = {'WSF': 908}
    claimants = ['WSF']
    remaining = 1.0
    katzen = 0
    for key, day in schedule:
        block = blocks[key]
        if day == '13':
            assert 'LOK_WSF.21' in block
            continue
        if 'WSF_set_up_claimant = yes' in block:
            tag = re.search(r'set_cosmetic_tag = (\w{3})_CIVIL_WAR\b', block)[1]
            assert 'country_event = { id = LOK_WSF.17 hours = 1 }' in block
            assert set(re.findall(r'transfer_state_to = (\w+)', block)) == {tag}
            assert set(map(int, re.findall(r'(\d+) = \{ transfer_state_to', block))) == regions[tag]
            party = re.search(r'ruling_party = (\w+)', block)[1]
            pie = re.search(r'set_popularities\s*=\s*\{([^}]+)', block)[1]
            shares = {k: int(v) for k, v in re.findall(r'(\w+)\s*=\s*(\d+)', pie)}
            assert sum(shares.values()) == 100 and 65 <= shares[party] <= 75 and len(shares) >= 3, tag
            expected_party = {'DHA': 'fascism', 'BLA': 'authoritarian_democratic', 'ORE': 'democratic', 'CHE': 'neutrality',
                              'USR': 'social_liberal', 'FKN': 'social_conservative', 'NDR': 'communism'}
            assert party == expected_party[tag]
            if tag == 'CHE':
                assert 'set_country_leader_ideology = despotism' in block
            pairs.update((previous, tag) for previous in claimants)
            claimants.append(tag)
            caps[tag] = int(re.findall(r'set_capital = \{ state = (\d+)', block)[-1])
            if tag in SOLAKEAN:
                share = remaining * float(re.search(r'size = ([\d.]+)', block)[1])
                assert abs(share - 0.3) < 0.001
                remaining -= share
            else:
                assert 'WSF_raise_katzen = yes' in block
                assert re.search(r'tag = ' + tag + r'\s*\}\s*load_oob = "' + tag + '_civil_war"', enlist)
                oob = source('history/units/' + tag + '_civil_war.txt')
                units = child(parse(oob), 'units').children
                locations = [int(scalar(oob, unit.children, 'location')) for unit in units]
                assert set(locations) <= land
                types = Counter(scalar(oob, u.children, 'division_template').strip('"') for u in units)
                assert set(types) == {'Katzoshie Infantry', 'Katzoshie Motorized'}
                assert abs(types['Katzoshie Motorized'] - len(units) / 4) <= 0.5
                katzen += len(units)
        else:
            tag = re.search(r'transfer_state_to = (NWG|PRO|KOT)', block)[1]
            assert 'WSF_raise_guard = yes' in block and 'LOK_WSF.17' not in block and 'WSF_claimant' not in block
            caps[tag] = int(re.search(r'set_capital = \{ state = (\d+)', block)[1])
        transfers = list(map(int, re.findall(r'(\d+) = \{ [^{}\n]*transfer_state_to', block)))
        assert len(transfers) == len(set(transfers)) and transfers, key
        if tag in claimants and tag not in SOLAKEAN:
            expected = Counter({sid: 2 for sid in transfers})
            expected[caps[tag]] += 6
            assert Counter(provinces[v] for v in locations) == expected, tag
        for sid in transfers:
            assert owners[sid] == 'WSF', sid  # the regions never take land from each other
            owners[sid] = tag
        for country, capital in caps.items():
            assert owners[capital] == country, (key, country, capital)
            assert vp[capital] == max(vp[i] for i in owners if owners[i] == country), (key, country)
    assert abs(remaining - 0.1) < 0.001
    assert len(set(claimants)) == 8 and len(pairs) == 28
    assert [list(owners.values()).count(t) for t in claimants] == [12, 7, 7, 7, 5, 3, 6, 5]
    assert {i for i in owners if owners[i] == 'PRO'} == pro | {1907}
    assert {i for i in owners if owners[i] == 'NWG'} == {112, 489, *range(921, 927)}
    assert {i for i in owners if owners[i] == 'KOT'} == {230, 235, *range(1115, 1121)}
    war = child(parse(effects), 'WSF_enter_war')
    loop = child(war.children, 'every_other_country')
    assert 'has_country_flag = WSF_claimant' in effects[loop.start:loop.end]
    assert 'declare_war_on = { target = ROOT type = annex_everything }' in effects[loop.start:loop.end]
    assert 'add_civil_war_target = ROOT' in effects[loop.start:loop.end]
    assert 'set_country_flag = WSF_claimant' in effects[:war.start]
    weekly = actions.split('on_weekly = {', 1)[1].split('# Coalition weekly updates', 1)[0]
    assert 'has_global_flag = WSF_war_ready' in weekly and 'WSF_reunite = yes' in weekly
    assert 'NOT = { any_other_country = { WSF_active_claimant = yes } }' in weekly
    assert 'clr_global_flag = WSF_war_ready' in effects
    assert 'KJG' not in events + loc + source('common/country_tags/00_countries.txt')
    assert 'KOT_Max_Katzburg' in blocks['LOK_WSF.15']
    assert 'add_to_array = { array = global.WSF_claimants value = THIS }' in blocks['LOK_WSF.1']
    assert 'add_to_array = { array = global.WSF_claimants value = THIS }' in effects[:war.start]
    cleanup = effects.split('every_possible_country = {')[1].split('set_capital = { state = 908')[0]
    assert 'NOT = { tag = ROOT }' in cleanup and 'WSF_has_civil_war_identity = yes' in cleanup and 'WSF_return_to_region = yes' in cleanup
    beaten = effects.split('WSF_return_to_region = {')[1].split('\n}')[0]
    assert 'drop_cosmetic_tag = yes' in beaten and 'PREV.original_cores_array' in beaten and 'clr_country_flag = WSF_claimant' in beaten
    for hook in ('on_annex = {', 'on_peaceconference_ended = {'):
        assert 'FROM = { WSF_return_to_region = yes }' in actions.split('\t' + hook, 1)[1].split('\n\t}', 1)[0], hook
    assert 'has_country_flag = WSF_claimant' in source('common/scripted_triggers/lok_peace_triggers.txt').split('lok_can_be_fate_target = {')[1].split('\n}')[0]
    assert 'WSF_raise_standard_army = yes' in actions
    for template, kind in [('Standard Infantry', 'infantry'), ('Standard Motorized', 'motorized'),
                           ('Katzoshie Infantry', 'infantry'), ('Katzoshie Motorized', 'motorized')]:
        regiments = effects.split('name = "' + template + '"')[1].split('support =')[0]
        assert set(re.findall(r'(\w+) = \{ x =', regiments)) == {kind}
    for i, tag in enumerate(claimants[1:], 102):
        unified = tag + '_UNITED'
        branch = effects.split('WSF_reunite = {')[1].split('limit = { tag = ' + tag + ' }')[1].split('news_event = ')[0]
        assert 'set_cosmetic_tag = ' + unified in branch
        assert 'set_cosmetic_tag = ' + unified + '\n\t\tnews_event = { id = LOK_WSF.' + str(i) in effects
        assert unified + ':0 "' in loc and unified + '_DEF:0 "' in loc
    models = source('gfx/entities/zz_WSF_units.asset')
    voices = source('sound/zz_WSF_voices.asset') + '\n' + source('sound/z_lok_unit_voices.asset')
    parse(models)
    for tag in claimants + [t + s for t in claimants[1:] for s in ('_CIVIL_WAR', '_UNITED')]:
        solakean = tag[:3] in {'WSF', *SOLAKEAN}
        donor = 'roqualian_infantry_entity' if solakean else 'katzen_infantry_1_entity'
        assert f'clone = "{donor}" name = "{tag}_infantry_1_entity"' in models
        samples = 'pol_' if solakean else 'de_'
        contexts = ['idle', 'neutral_combat', 'positive_combat', 'retreat']
        if not solakean:
            contexts.append('move_out')
        for context in contexts:
            key = f'name = "{tag}_infantry_{context}"'
            assert voices.count(key) == 1 and 'sound = ' + samples in voices.split(key)[1].split('}')[0], key
    assert 'set_capital = { state = 908' in effects and 'id = LOK_WSF.101' in effects
    assert 'set_country_flag = WSF_reunified' in effects
    assert decisions.count('WSF_contends_for_power = yes') == 5
    assert decisions.count('has_country_flag = WSF_reunified') == 2
    assert re.findall(r'cost = (\d+)', decisions) == ['50', '50', '50', '100']
    assert 'FROM = { set_autonomy = { target = ROOT' in blocks['LOK_WSF.30']
    assert 'FROM = { declare_war_on = { target = ROOT' in blocks['LOK_WSF.30']
    print(f'WSF OK: 73 states, 8 regions, 10 breakaways, VP capitals, transfers, 28 war pairs, {katzen} Katzen divisions, 14 news events, 5 decisions.')


if __name__ == '__main__':
    main()
