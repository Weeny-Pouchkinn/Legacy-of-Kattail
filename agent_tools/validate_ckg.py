"""Source contracts for the Estates General and the Herzlands inlay."""
import csv
import struct
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'legacy_of_kattail_painter/painter_data'))
from model import child, parse, scalar, walk  # noqa: E402,F401  (re-exported for older tests)

TREE = 'common/national_focus/CAT_KINGDOM.txt'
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



def check_estate_ui():
    from PIL import Image, ImageDraw
    gfx = (ROOT / 'interface/LOK_ckg_herzlands.gfx').read_text(encoding='utf8')
    gui = (ROOT / 'interface/LOK_ckg_herzlands.gui').read_text(encoding='utf8')
    assert 'alwaystransparent' not in gui.split('iconType = {', 1)[0]
    assert gui.count('alwaystransparent = yes') == 6
    tiles = ROOT / 'gfx/interface/focus_inlay_windows'
    with Image.open(tiles / 'ckg_herzlands.dds') as master:
        assert 'ckg_herzlands.dds' not in gfx
        expected = master.convert('RGBA')
        draw = ImageDraw.Draw(expected)
        with (ROOT / 'agent_configuration/memory/plans/ckg-herzlands-grid.csv').open(encoding='utf-8-sig') as file:
            points = [(int(row['pixel_x']), int(row['pixel_y'])) for row in csv.DictReader(file)]
        for x,y in points+[(26*96,3*130)]:
            for box, radius in [((x-52,y-51,x+52,y+43),15), ((x-87,y+23,x+87,y+75),10)]:
                draw.rounded_rectangle(box, radius, fill=(0,0,0,0))
        for i in range(6):
            name = f'ckg_herzlands_{i}'
            x, y = i % 3 * 1008, i // 3 * 1010
            assert f'GFX_{name}"' in gfx and f'{name}.dds' in gfx
            component = gui.split(f'GFX_{name}"')[1].split('iconType')[0]
            assert f'position = {{ x = {x} y = {y} }}' in component
            with Image.open(tiles / (name + '.dds')) as tile:
                assert tile.size == (1008, 1010)
                assert tile.tobytes() == expected.crop((x, y, x + 1008, y + 1010)).tobytes()
    loc = (ROOT / 'localisation/english/countries/CKG_l_english.yml').read_text(encoding='utf-8-sig')
    script = (ROOT / 'common/scripted_localisation/CKG_nobles_scripted_loc.txt').read_text(encoding='utf-8-sig')
    icons = (ROOT / 'interface/LOK_tai_estates.gfx').read_text(encoding='utf-8-sig')
    for kind in ('opinion', 'approval', 'power'):
        token = f'house_{kind}_texticon'
        sprite = icons.split(f'GFX_{token}"')[1].split('}')[0]
        assert 'legacy_lazy_load = no' in sprite and token + '.dds' in sprite
        assert (ROOT / 'gfx/interface/texticons' / (token + '.dds')).is_file()
    assert 'CKG_chamber_rating:0 "' in loc and '[?CKG_support|%1]' in loc.split('CKG_chamber_rating:0 "')[1].split('"')[0]
    chamber = (ROOT / 'interface/LOK_tai_estates.gui').read_text(encoding='utf-8-sig')
    assert 'text = "CKG_chamber_majority"' in chamber
    assert 'CKG_chamber_majority:0 "[CKGOvermightyAlert]"' in loc
    assert 'localization_key = CKG_no_house_majority' in script

    def normalized(prefix, i):
        value = loc.split(f'{prefix}{i}:0 "')[1].split('"')[0]
        return re.sub(r'\u00a7.\$CKG_\w+_0\$', 'HOUSE', value).replace(str(i), 'ID')

    for h in sorted(set(range(101, 133)) - {104,115}):
        decision = 'crownland' if h == 113 else str(h)
        key = f'CKG_delegate_{h}'
        assert f'CKG_manage_{decision}_desc:0 "${key}$"' in loc
        assert f'CKG_seat_owner^seat_idx = {h} }} }} localization_key = {key} }}' in script
        detail = loc.split(key + ':0 "')[1].split('"')[0]
        for field in ('CKG_people', 'CKG_industry', 'CKG_weight', 'CKG_influence', 'CKG_votes'):
            assert f'{field}^{h}|' in detail
        if h != 113:
            for prefix in ('CKG_manage_', 'CKG_delegate_'):
                assert normalized(prefix, h) == normalized(prefix, 101), (prefix, h)
            assert f'[CKGWeekly{h}]' in detail and f'[CKGOvershadowed{h}]' in detail


def check_commissions(focuses, kingdom, decisions, houses):
    labels = (ROOT / 'localisation/english/countries/CKG_l_english.yml').read_text(encoding='utf-8-sig')
    definitions = {}
    for family in ['air','navy','zuspri']:
        fx,_ = load('common/scripted_effects/CKG_'+family+'.txt')
        gates,_ = load('common/scripted_triggers/CKG_'+family+'.txt')
        events,nodes = load('events/CKG_'+family+'.txt')
        definitions[family] = (fx,gates)
        assert not re.search(r'\$\w+\$',fx+events+gates)
        for key in re.findall(r'^\s*(?:title|desc|name|custom_effect_tooltip) = (CKG_[\w.]+)$',events,re.M):
            assert f' {key}:0 "' in labels or key=='CKG_army_due_tt',key
        branch = 'foreign' if family=='zuspri' else family
        event_nodes = [n for n in nodes if n.key == 'country_event']
        assert len(event_nodes) == (1 if family=='zuspri' else 4)
        for n in event_nodes:
            options = [opt for opt in n.children if opt.key == 'option']
            assert len(options)==3
            for i,opt in enumerate(options,1):
                text = events[opt.start:opt.end]
                assert f'effect_tooltip = {{ CKG_{branch}_offer_{i} = yes }}' in text
                assert f'CKG_{branch}_choice = {i}' in text and 'trigger =' in text
        for i in range(1,4):
            part = block(fx,'CKG_'+branch+'_offer_'+str(i))
            assert set(map(int,re.findall(r'_(?:gain|loss)_(\d+)_tt',part)))==houses
        if family=='zuspri':
            continue
        p = 'CKG_'+family
        stages = [p+'_reborn']+[p+'_order_'+str(j) for j in range(1,5)]
        for j,key in enumerate(stages):
            body = focuses[key]
            assert 'x = '+('2' if family=='air' else '4')+'\n\t\ty = 7' in body
            assert 'cost = 10' in body and 'cancelable = no' in body and 'cancel_if_invalid = no' in body
            assert 'CKG_has_parliamentary_support = yes' in body
            assert p+('_open_order' if j else '_open_doctrine') in body.split('select_effect = {')[1].split('completion_reward = {')[0]
            assert f'{p}_round = {j}' in body and p+'_finish = yes' in body
            if j:
                assert 'has_completed_focus = '+stages[j-1] in body
                assert f' {p}_research_{j}:0' in labels
        assert fx.count('add_to_variable = { '+p+'_uses^')==3
        assert 'airframe' not in fx and 'has_dlc' not in fx
        assert 'CKG_'+family+'_snapshot' not in gates
    naval = definitions['navy'][0]
    for line in re.findall(r'add_equipment_production = \{(.*?)\n\s*\}\n\s*\}',naval,re.S):
        assert 'amount = 1' in line and 'progress = 0.75' in line and 'requested_factories = 1' in line
    fx,gates = definitions['zuspri']
    assert 'CKG_zuspri_alliance' not in decisions
    assert 'CKG_frontier_settled = yes' in focuses['CKG_integrate_IMF']
    assert 'CKG_owns_frontier = yes' in focuses['CKG_zuspri_question']
    assert 'x = 26\n\t\ty = 3' in focuses['CKG_zuspri_question']
    assert 'NOT = { has_country_flag = CKG_zuspri_pending }' in gates
    assert 'puppet_wargoal_focus' in fx and 'add_claim' not in fx
    assert 'limit_to_border_country = ZUS' in fx and fx.count('level = 4')==2
    assert 'transfer_state_to' not in fx and 'create_faction' not in fx
    offer = kingdom.split('id = CKG_demands.11\n')[1].split('id = CKG_demands.12\n')[0]
    yes,no = offer.split('name = CKG_zuspri_no')
    assert 'CKG_pact_possible = yes' in yes and 'has_country_flag = CKG_zuspri_pending' in yes
    assert yes.index('add_to_faction = ZUS') < yes.index('is_in_faction_with = ZUS') < yes.index('transfer_state_to = ZUS')
    assert 'array = CKG_region_IMF' in yes and 'add_core_of = ZUS' in yes and 'PTQ' not in offer
    assert 'transfer_state_to' not in no and 'create_faction' not in no
    assert 'CKG_zuspri_notify = yes' in no and 'clr_country_flag = CKG_zuspri_pending' in fx


def main():
    check_estate_ui()
    plan = ROOT / 'agent_configuration/memory/plans'
    with (plan / 'ckg-herzlands-grid.csv').open(encoding='utf-8-sig') as f:
        rows = list(csv.DictReader(f))
    tree, _ = load(TREE)
    focuses = focus_blocks(tree)
    refresh = 'country_event = { id = CKG_event.9 hours = 1 }'
    kingdom_events, _ = load('events/CKG_events.txt')
    assert kingdom_events.count('id = CKG_event.9\n') == 1
    event = kingdom_events.split('id = CKG_event.9\n')[1].split('\n}')[0]
    assert 'hidden = yes' in event and 'mark_focus_tree_layout_dirty = yes' in event
    effects, _ = load('common/scripted_effects/CKG_nobles_effects.txt')
    constants, _ = load('common/script_constants/CKG_nobles_constants.txt')
    assert re.search(r'(?m)^\s*initial_approval = 0\.65\s*$', constants)
    assert re.search(r'(?m)^\s*founder_approval = 0\.5\s*$', constants)
    assert 'noble_house_opinion_array^substate_id_temp = constant:ckg_nobles.initial_approval' in effects
    assert re.findall(r'noble_house_opinion_array\^(\d+) = constant:ckg_nobles.founder_approval', effects) == ['101','103']
    for number, mode in [(901,'integration'), (902,'conquest'), (903,'industry')]:
        toggle = kingdom_events.split(f'id = CKG_event.{number}\n')[1].split('\n}')[0]
        assert f'set_country_flag = CKG_debug_{mode}' in toggle
        for layer in ('integration', 'conquest', 'industry'):
            assert f'clr_country_flag = CKG_debug_{layer}' in toggle
        assert 'mark_focus_tree_layout_dirty = yes' in toggle and 'load_focus_tree' not in toggle
        assert tree.count(f'has_country_flag = CKG_debug_{mode}') == 78
    founding = effects.split('CKG_found_house_lands = {')[1].split('CKG_init_house_claims = {')[0]
    for house, expected in [(101, {'535','536','1453'}), (103, {'78','1452','1454'})]:
        grants = founding.split(f'substate_id_temp = {house} }}')[1].split('set_temp_variable')[0]
        assert set(re.findall(r'(\d+) = \{ if = ', grants)) == expected
        claims = effects.split(f'ckg_claim_house = {house} }}')[1].split('ckg_claim_house =')[0]
        local = set(re.findall(r'(\d+) = \{ CKG_add_house_claim', claims))
        assert local.intersection(re.findall(r'(\d+) = \{ add_to_array = \{ array = ROOT.CKG_region_TAI ', effects)) == expected
    events, _ = load('events/CKG_nobles_events.txt')
    decisions, _ = load('common/decisions/TAI_estates_decisions.txt')
    coords, _ = load('common/scripted_effects/TAI_estates_scripted_effects.txt')
    for axis in 'xy':
        assert coords.count(f'add_to_array = {{ TAI_estates_seat_{axis} = ') == 300
    for file, size in [('focus_inlay_windows/ckg_herzlands', (2020, 3024)), ('TAI_estates/CKG_delegations', (18, 1152))]:
        with (ROOT / f'gfx/interface/{file}.dds').open('rb') as f:
            assert f.read(4) == b'DDS '
            f.seek(12)
            assert struct.unpack('<II', f.read(8)) == size
    assert len(rows) == 27 and len(focuses) == 95
    assert 'prerequisite =' not in tree and 'relative_position_id =' not in tree
    assert 'inlay_window = { id = ckg_herzlands position = { x = 135 y = 68 }' in tree
    assert effects.count('add_ideas = CKG_estates_baseline') == 1
    assert 'set_stability = 0.50' in effects
    baseline = (ROOT / 'common/ideas/lok_CKG_nobles_ideas.txt').read_text(encoding='utf-8-sig').split('country = {')[0]
    assert 'hidden_ideas' in baseline and 'political_power_gain = -2' in baseline and 'stability_factor = -0.50' in baseline
    visible = (ROOT / 'common/dynamic_modifiers/CKG_dynamic_modifiers.txt').read_text(encoding='utf-8-sig')
    assert 'political_power_gain = CKG_base_pp' in visible and 'stability_factor = CKG_support' in visible
    assert 'CKG_unlock_initial_houses' not in (ROOT / 'history/countries/TAI - Tailsbaden.txt').read_text(encoding='utf-8-sig')
    assert 'CKG_integration.20' in focuses['CKG_integrate_KTW']
    assert 'CKG_integration.18' in focuses['CKG_integrate_WSIL']
    from ckg_inlay import geography
    _, borders, links = geography(rows)
    assert not {'SOB', 'WAC', 'ZUS', 'NMI'}.intersection(borders)
    assert borders['MEC'] == {283, 577, 90, 584, 1447}
    assert {('ELO', 'TAI'), ('AUR', 'PRL'), ('AUR', 'ELO'), ('AUR', 'OST')} <= links
    assert 'clr_country_flag = herzlands_warlord_independentist' in effects
    assert 'set_country_flag = herzlands_warlord_uniter' in effects
    cleanup = block(effects, 'CKG_clear_kingdom_coring')
    for token in ('array = global.herzlands_states_array', 'add_claim_by = ROOT',
                  'remove_from_array = { array = potential_cores_array'):
        assert token in cleanup
    assert 'clear_array = potential_cores_array' not in cleanup
    seen, grid = set(), set()
    for row in rows:
        tag = row['tag']
        ids = row['provisional_state_ids'].split()
        assert ids and not seen.intersection(ids), tag
        seen.update(ids)
        if tag == 'KTW':
            assert set(map(int, ids)) == {27, 29, 30, 34, 36, 39, 42, 44, 45, 50, 509}
        assert set(row['dashed_neighbors'].split()) == {v if u == tag else u for u,v in links if tag in (u,v)}
        if tag == 'POT':
            assert set(ids) == {'15', '600', '1465'}
        arr = 'CKG_region_' + tag
        actual = re.findall(r'(\d+) = \{ add_to_array = \{ array = ROOT\.' + arr + r' \}', effects)
        assert actual == ids, tag
        xy = (int(row['grid_x']), int(row['grid_y']))
        assert xy not in grid
        grid.add(xy)
        assert (xy[0]*96, xy[1]*130) == (int(row['pixel_x']), int(row['pixel_y']))
        stages = [(k, v) for k, v in focuses.items() if f'array = {arr} ' in v]
        assert [int(re.search(r'cost = (\d+)', b)[1]) for _, b in stages] == ([10] if tag == 'TAI' else [5, 10, 10]), tag
        for i, (key, body) in enumerate(stages):
            assert f'x = {xy[0]}\n\t\ty = {xy[1]}\n' in body
            assert 'CKG_has_parliamentary_support = yes' in body
            assert 'focus_progress = { focus = ' + key + ' progress > 0 }' in body
            if i < len(stages)-1:
                assert refresh in body.split('completion_reward = {')[1]
            if i:
                assert 'has_completed_focus = ' + stages[i-1][0] in body
            if i < len(stages)-1:
                assert 'NOT = { has_completed_focus = ' + key + ' }' in body
            if i == 0 and tag != 'TAI':
                gate = body.split('bypass = {')[1].split('completion_reward = {')[0]
                owned = 'all_of_scopes = { array = ' + arr + ' is_owned_by = ROOT }'
                assert owned in gate
                if tag in ('WSIL', 'ESIL', 'KTW'):
                    assert 'country_exists' not in gate
                else:
                    assert gate.split() == ('OR = { NOT = { country_exists = ' + tag + ' } ' + owned + ' } }').split()
                assert 'bypass_effect' not in body and body.count(refresh) == 1
                assert 'has_completed_focus = ' + key in stages[1][1].split('available = {')[0]
                available = body.split('available = {')[1].split('bypass = {')[0]
                assert {int(x) for x in re.findall(r'controls_state = (\d+)', available)} == borders[tag], tag
                assert 'is_coastal' not in available and 'is_owned_by' not in available
            else:
                assert 'is_owned_by = ROOT is_controlled_by = ROOT' in body
        assert 'has_state_flag = CKG_allocated' in stages[-1][1]
        reward = stages[-1][1].split('completion_reward = {', 1)[1]
        visible = reward.split('hidden_effect = {', 1)[0]
        assert re.findall(r'(\d+) = \{ CKG_invest_state = yes \}', visible) == ids, tag
        assert reward.count('CKG_invest_state = yes') == len(ids), tag
        assert 'custom_effect_tooltip' not in visible, tag
    assert len(seen) == 282
    claim_sets = {}
    for chunk in block(effects, 'CKG_init_house_claims').split('ckg_claim_house = ')[1:]:
        house = chunk.split()[0]
        ids = re.findall(r'(\d+) = \{ CKG_add_house_claim = yes', chunk)
        assert len(ids) == len(set(ids)) and set(ids) <= seen, house
        claim_sets[house] = set(ids)
    coverage = {i: sum(i in claims for claims in claim_sets.values()) for i in seen}
    assert sorted(coverage.values()) == [0]*94 + [1]*94 + [2]*94
    assert all(any(coverage[i] == 1 for i in claims) for claims in claim_sets.values())
    assert claim_sets['101'] & claim_sets['103'] == {'539'} and not coverage['84']
    houses = set(range(101, 133)) - {104,113,115}
    loc = (ROOT / 'localisation/english/countries/CKG_l_english.yml').read_text(encoding='utf-8-sig')
    petitions, petition_nodes = load('common/scripted_effects/CKG_petitions.txt')
    audience, event_nodes = load('events/CKG_petitions.txt')
    audience_nodes = [n for n in event_nodes if n.key == 'country_event']
    assert [len([c for c in n.children if c.key == 'option']) for n in audience_nodes] == [4,2,1,0,0,0]
    assert 'is_character_slot = army_chief' in audience and 'leader_is_dead' in audience
    # Parameter blocks in these character callbacks caused a startup parser crash.
    characters, nodes = load('common/characters/TAI.txt')
    mewry = child(nodes[0].children, 'TAI_Maximilian_von_Pawlissier')
    advisor = child(mewry.children, 'advisor')
    for key, event in [('on_add', 'CKG_petition.5'), ('on_remove', 'CKG_petition.6')]:
        hook = child(advisor.children, key)
        assert [node.key for node in hook.children] == ['TAI']
        assert child(hook.children[0].children, 'if')
        assert event in values(characters, hook.children, 'id')
    assert 'CKG_skip_dismissal' in characters and 'character_is_not_available = no' in audience
    assert 'noble_house_opinion_array^101' in characters
    assert audience.count('CKG_finish_petition = yes') == 7
    assert 'has_political_power' not in audience
    assert 'days_mission_timeout = 30' in decisions and 'CKG_petition.4 hours = 1' in decisions
    assert 'activate_mission = CKG_petitions' in effects and 'activate_mission = CKG_petitions' in audience
    assert decisions.index('debug_decisions = {') < decisions.index('CKG_debug_petition = {')
    assert 'trigger =' not in petitions
    choices = child(child(petition_nodes, 'CKG_select_petitioner').children, 'random_list')
    blocked = {}
    for branch in choices.children:
        modifier = child(branch.children, 'modifier').children
        assert scalar(petitions, modifier, 'factor') == '0'
        gate = child(child(modifier, 'NOT').children, 'is_in_array').children
        assert scalar(petitions, gate, 'array') == 'CKG_candidates'
        target = int(scalar(petitions, child(branch.children,'set_temp_variable').children, 'CKG_pick'))
        blocked[target] = int(scalar(petitions, gate, 'value'))
    for pool in [{101,103}, {112}, {106,112}, houses, set()]:
        assert {k for k,v in blocked.items() if v in pool} == pool
    assert petitions.count('array = CKG_accepted_houses_array value = CKG_petition_a') == 3
    assert 'array = CKG_accepted_houses_array value = CKG_petition_b' in petitions
    assert petitions.count('modifier = { factor = 0') == 3 + len(houses)
    names = (ROOT / 'common/scripted_localisation/CKG_nobles_scripted_loc.txt').read_text(encoding='utf-8-sig')
    for target in 'AB':
        section = names.split('name = CKGPetitioner'+target)[1].split('\n}')[0]
        assert 'CKG_reward_' not in section
        assert len(re.findall(r'localization_key = CKG_\w+_0 ', section)) == len(houses)
    tokens = (ROOT / 'common/synchronized_dynamic_tokens/synchronized_dynamic_tokens.txt').read_text(encoding='utf-8-sig').splitlines()
    for token in set(re.findall(r'modifier@(CKG_\w+)', effects)):
        assert tokens.count(token) == 1, token
    assert petitions.count('flag = CKG_feud_wait days = 90') == 1
    assert sorted(map(int, re.findall(r'flag = CKG_land_wait_(\d+) days = 365', petitions))) == sorted(houses)
    assert petitions.count('CKG_select_petitioner = yes') == 4
    for script in (petitions, audience, effects, characters, decisions):
        assert not re.search(r'\$\w+\$', script), 'Unexpected scripted parameters'
    assert 'noble_house_opinion_array^ckg_h > 0.75' in petitions
    assert 'remove_from_array = { array = CKG_candidates value = CKG_petition_a }' in petitions
    assert 'NOT = { is_in_array = { array = CKG_petition_rewarded value = ckg_h } }' in petitions
    assert 'add_to_array = { array = CKG_petition_rewarded value = CKG_petition_a }' in petitions
    assert set(map(int,re.findall(r'has_country_flag = CKG_land_wait_(\d+)', petitions))) == houses
    assert len(choices.children) == len(houses) and set(blocked) == houses
    modifiers, _ = load('common/modifier_definitions/CKG_influence.txt')
    ministers, _ = load('common/country_leader/CKG_ministers.txt')
    generals, _ = load('common/unit_leader/CKG_affiliations.txt')
    sprites, _ = load('interface/LOK_trait_icons.gfx')
    for h in houses:
        name = re.search(fr'CKG_influence_bonus\^{h} = modifier@CKG_(\w+)_influence_factor',effects)[1]
        assert f'CKG_{name}_influence_factor = ' in modifiers
        assert f'CKG_minister_{name} = {{ CKG_{name}_influence_factor = 0.10 }}' in ministers
        assert f'CKG_general_{name} = ' in generals and f'GFX_trait_CKG_general_{name}"' in sprites
        assert f'CKG_influence_bonus^{h}|' in loc
    assert 'CKG_influence_bonus^113 =' not in effects
    army, _ = load('common/scripted_effects/CKG_army.txt')
    gates, _ = load('common/scripted_triggers/CKG_army.txt')
    choices, nodes = load('events/CKG_army.txt')
    labels = (ROOT / 'localisation/english/countries/CKG_l_english.yml').read_text(encoding='utf-8-sig')
    assert effects.count('CKG_define_stances = yes') == 1
    assert 'CKG_army_snapshot' not in effects
    assert 'set_grand_doctrine' not in army and 'add_doctrine_cost_reduction' not in army
    assert 'CKG_army_power' not in gates and 'CKG_army_snapshot' not in gates
    assert not re.search(r'\$\w+\$', army + choices + gates)
    for axis in ['foreign', 'army', 'navy', 'air', 'space']:
        prefs = re.findall(fr'CKG_stance_{axis}\^(\d+) = (\d+)', army)
        assert sorted(int(h) for h,k in prefs) == sorted(houses)
        assert {int(k) for h,k in prefs} == set(range(1,5 if axis == 'army' else 4))
        if axis == 'army':
            for h,k in prefs:
                assert f'CKG_weight^{h}' in gates.split('ckg_gate_'+k+' = 0')[1].split('OR = {')[0]
                assert f'$CKG_entrust_preview_{h}$\\n$CKG_stance_list_{h}$' in loc
                assert f'CKG_stances_{h}:0 "$CKG_stance_list_{h}$\\n"' in loc
                assert f'custom_effect_tooltip = CKG_stances_{h}' in events and f'custom_effect_tooltip = CKG_stances_{h}' in decisions
                for pos in range(1,5):
                    offer = block(army, 'CKG_army_offer_'+str(pos))
                    reaction = 'gain' if int(k) == pos else 'loss'
                    assert f'CKG_army_{reaction}_{h}_tt' in offer
    stages = ['CKG_military_reborn'] + ['CKG_procurement_'+str(n) for n in range(1,5)]
    assert min(x for x,y in grid) > 4
    check_commissions(focuses, kingdom_events, decisions, houses)
    for index,key in enumerate(stages):
        focus = focuses[key]
        for token in ('x = 0\n\t\ty = 7', 'cost = 10','cancelable = no','cancel_if_invalid = no',
                      'CKG_has_parliamentary_support = yes','CKG_army_selected_offer = yes','CKG_army_finish = yes'):
            assert token in focus, (key,token)
        select = focus.split('select_effect = {')[1].split('completion_reward = {')[0]
        assert f'CKG_army_round = {index}' in select
        assert ('CKG_army_open_order' if index else 'CKG_army_open_doctrine') in select
        if index:
            assert f'has_completed_focus = {stages[index-1]}' in focus
        assert f'country_event = {{ id = CKG_army.{index+1} }}' in army
        assert f' {key}:0 "' in labels
    assert len([n for n in nodes if n.key == 'country_event']) == 5
    for n in nodes:
        if n.key != 'country_event':
            continue
        options = [opt for opt in n.children if opt.key == 'option']
        assert len(options) == 4
        for i,opt in enumerate(options,1):
            text = choices[opt.start:opt.end]
            assert f'effect_tooltip = {{ CKG_army_offer_{i} = yes }}' in text
            assert f'CKG_army_choice = {i}' in text and 'trigger =' in text
            assert 'CKG_army_finish' not in text and 'add_equipment_to_stockpile' not in text
    for name in re.findall(r'^\s*(?:title|desc|name|custom_effect_tooltip) = (CKG_\w+[\w.]*)$', choices, re.M):
        assert f' {name}:0 "' in labels, name
    integration, regional = load('events/CKG_integration.txt')
    offered = re.findall(r'country_event = \{ id = CKG_integration\.(\d+)', tree)
    assert sorted(map(int,offered)) == list(range(1,26))
    assert 'country_event = { id = CKG_nobles.' not in tree
    assert len([e for e in regional if e.key=='country_event']) == 25
    recruits = re.findall(r'substate_id_temp = (\d+) \}', integration)
    assert set(map(int,recruits)) == houses - {101,103} | {113}
    assert integration.count('CKG_accept_house_silent = yes') == 30
    assert integration.count('CKG_integration_distribute_gain = yes') == 16
    assert 'add_core_of = ROOT' in block(effects, 'CKG_core_estate')
    assert 'CKG_core_estate = yes' in block(effects,'CKG_grant_state_to_house')
    assert 'state_resources_food_factor' not in block(load('common/dynamic_modifiers/CKG_dynamic_modifiers.txt')[0],'CKG_noble_estate')
    for option in integration.split('option = {')[1:]:
        if 'CKG_accept_house_silent = yes' not in option:
            continue
        tag, house = re.search(r'CKG_package_(\w+)_(\d+)', option).groups()
        assert f'NOT = {{ is_in_array = {{ array = CKG_accepted_houses_array value = {house} }} }}' in option
        assert f'substate_id_temp = {house} ' in option
        grants = re.findall(r'(\d+) = \{ if = \{ limit = \{ is_owned_by = ROOT CKG_state_unassigned', option)
        assert len(set(grants)) == len(grants) == {'118': 4, '106': 5}.get(house, 3), (tag, grants)
        assert set(grants) <= claim_sets[house], (tag, house)
        assert f'CKG_entrust_preview_{house}' in labels
    economy = block(load('common/ideas/00_lok_economy_laws.txt')[0].replace('\t', ''), 'economy_laws')
    law = block(economy, 'CKG_herzlandish_feudalism')
    assert 'lok_ps_share_base = 0.40' in law and 'non_core_manpower = -1' in law
    assert 'local_factories = -1' in block(load('common/dynamic_modifiers/CKG_dynamic_modifiers.txt')[0], 'CKG_feudal_noncore')
    assert 'CKG_herzlandish_feudalism' in effects
    for axis in ['army','navy','air','space','foreign']:
        counts = [int(x) for x in re.findall(fr'CKG_stance_{axis}\^\d+ = (\d+)',army)]
        assert len(counts) == 29 and max(counts.count(x) for x in set(counts))-min(counts.count(x) for x in set(counts)) <= 1
    for h in houses:
        assert events.count(f'id = CKG_nobles.{h}\n') == 1
        for action in ['manage', 'summon']:
            assert decisions.count(f'CKG_{action}_{h} = ') == 1
    assert 'max_accepted' not in decisions
    assert 'CKG_dispatch_mission' not in (ROOT / 'common/on_actions/LOK_on_actions.txt').read_text(encoding='utf-8-sig')
    assert 'CKG_receive_house_head = yes' in effects and effects.count('id = CKG_event.3 ') == 1
    assert 'set_state_flag = { flag = CKG_recent_transfer days = 30 }' in effects
    assert 'CKG_entrusted' in block(effects, 'CKG_transfer_estate')
    assert 'add_political_power = -50' in effects
    print('Estates General: 27 regions, 282 unique states, 95 focuses, 29 houses, 300 seats verified.')


if __name__ == '__main__':
    main()
