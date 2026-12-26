"""Static check of the Amphibian war outcomes. Run without arguments."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
AREAS = {'KKN_home_area': 46, 'KKN_sudkronk_area': 20, 'KKN_bundengrad_area': 23,
         'KKN_sudgrad_area': 26, 'KKN_slithervich_area': 11}


def source(path):
    return re.sub(r'#.*', '', (ROOT / path).read_text(encoding='utf-8-sig'))


def main():
    triggers = source('common/scripted_triggers/KKN_triggers.txt')
    kkn = source('common/scripted_effects/KKN_effects.txt')
    seen = {}
    for name, size in AREAS.items():
        body = triggers.split('\n' + name + ' = {')[1].split('\n}')[0]
        ids = [int(x) for x in re.findall(r'state = (\d+)', body)]
        assert len(ids) == len(set(ids)) == size, (name, len(ids))
        for sid in ids:
            assert sid not in seen, (sid, name, seen[sid])
            seen[sid] = name
    known = set()
    owners, cores = {}, {}
    for path in (ROOT / 'history/states').glob('*.txt'):
        text = re.sub(r'#.*', '', path.read_text(encoding='utf-8-sig'))
        sid = int(re.search(r'\bid\s*=\s*(\d+)', text)[1])
        known.add(sid)
        owner = re.search(r'\bowner\s*=\s*(\w+)', text)
        owners[sid] = owner and owner[1]
        cores[sid] = set(re.findall(r'add_core_of\s*=\s*(\w+)', text))
        assert not re.search(r'\bNKR\s*=\s*\{|owner\s*=\s*NKR|scope = NKR', text), path
    assert set(seen) <= known, set(seen) - known
    assert not [i for i in seen if owners[i] in ('DAW', 'BAZ', 'EUL')]
    for sid in (71, 93, 1036, 1514, 1515, 1534, 1535, 1536):
        assert owners[sid] == 'KKN' and 'KKN' in cores[sid] and seen[sid] == 'KKN_home_area', sid
    assert all('TEM' in cores[i] for i in owners if owners[i] == 'ENO')
    for name in ('sudkronk', 'bundengrad', 'sudgrad'):
        body = kkn.split('KKN_found_' + name + ' = {')[1].split('\n}')[0]
        capital = int(re.search(r'set_capital = \{ state = (\d+)', body)[1])
        assert seen[capital] == 'KKN_' + name + '_area', name
        assert body.count('KKN_' + name + '_area = yes') == 2, name
        assert 'set_cosmetic_tag = KKN_' + name.upper() in body, name
    hooks = source('common/on_actions/LOK_on_actions.txt').split('on_before_peace_conference_start = {')[1]
    for effect in ('FOD_win_amphibian_war', 'ACR_win_amphibian_war', 'FOD_absorb_rival',
                   'KKN_annex_foederation', 'KKN_absorb_southern_enotita'):
        assert hooks.count(effect + ' = yes') == 1, effect
    for path, tags in (('ACR', ('KKN', 'FOD', 'TEM')), ('KKN', ('FOD', 'TEM')), ('FOD', ('PREV',))):
        text = source(f'common/scripted_effects/{path}_effects.txt')
        for tag in tags:
            assert f'remove_core_of = {tag}' in text, (path, 'leaves cores of a beaten nation', tag)
    start = source('history/countries/ACR - Amphibious Confederal Republic.txt')
    assert not re.search(r'\b(NKR|DAW|BAZ|EUL)\b', start)
    # A colony copied from KKN inherits its cores, and removing them also hit KKN
    assert kkn.count('copy_tag = BPT') == 3 and all('remove_core_of' not in kkn.split(name + ' = {')[1].split('\n}')[0]
        for name in ('KKN_set_up_colony', 'KKN_found_sudkronk', 'KKN_found_bundengrad', 'KKN_found_sudgrad'))
    decisions = source('common/decisions/KKN_decisions.txt')
    for part in ('KKN_settle_question = yes', 'KKN_colonize_amphibia = yes', 'KKN_holds_foederation = yes'):
        assert part in decisions, part
    assert 'declare_war_on' not in source('common/scripted_effects/FOD_effects.txt'), 'KKN starts this war'
    fod = source('common/scripted_effects/FOD_effects.txt')
    assert fod.count('idea = FOD_amphibian_stabilization days = @FOD_STABILIZATION_DAYS') == 1
    assert decisions.count('FOD_is_stabilizing = yes') == 1
    print('Amphibia OK: 5 areas, 126 states, 3 Katzkolonies, 5 peace hooks, no NKR holdouts.')


if __name__ == '__main__':
    main()
