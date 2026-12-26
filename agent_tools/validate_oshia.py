"""Static check of the contest over eastern Oshia. Run without arguments."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
GAME = Path('C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV')
# Fields of decisions, events and effect blocks, not triggers or effects themselves
FIELDS = {'fire_only_once', 'is_triggered_only', 'hidden', 'major', 'active', 'elections_allowed', 'transfer_troops',
          'fixed_random_seed', 'end_wars', 'visible_when_empty', 'is_locked', 'instant_build', 'targets_dynamic',
          'target_non_existing', 'ruling_only', 'allow_spawning_on_enemy_provs', 'random_select_amount', 'break',
          'keep_completed', 'log', 'remember_old_capital', 'can_join_factions', 'can_create_factions', 'state_target'}
FIVE = {'FOF', 'FOR', 'VPL', 'ANT', 'VAR'}


def source(path):
    return re.sub(r'#.*', '', (ROOT / path).read_text(encoding='utf-8-sig'))


def block(text, name):
    return re.search(r'^(\t*)' + name + r' = \{[ \t]*\n.*?^\1\}', text, re.S | re.M)[0]


def check_names():
    """Every `name = yes/no` in the world war files must be a native or scripted name."""
    known = set()
    for doc in ('effects', 'triggers'):
        path = GAME / f'documentation/{doc}_documentation.md'
        if not path.exists():
            print('Skipped the name check, no game documentation at', GAME)
            return
        known |= set(re.findall(r'^## (\w+)', path.read_text(encoding='utf-8', errors='replace'), re.M))
    for folder in ('scripted_effects', 'scripted_triggers'):
        for path in (ROOT / 'common' / folder).glob('*.txt'):
            known |= set(re.findall(r'^(\w+)\s*=\s*\{', path.read_text(encoding='utf-8-sig'), re.M))
    known |= FIELDS
    paths = [p for tag in ('FRU', 'SAR', 'WSF', 'FOD', 'KKN', 'KRO', 'ACR', 'KTN', 'NFS', 'ROQ', 'MCF', 'DOM', 'BSS')
             for p in (f'common/decisions/{tag}_decisions.txt', f'common/scripted_effects/{tag}_effects.txt',
                       f'common/scripted_triggers/{tag}_triggers.txt', f'events/{tag}_events.txt')
             if (ROOT / p).exists()]
    paths += ['common/scripted_effects/lok_zeto.txt', 'common/scripted_triggers/lok_zeto.txt', 'events/lok_zeto_events.txt',
              'common/scripted_effects/ROQ_scripted_effects.txt', 'common/scripted_effects/LOK_release_effects.txt',
              'common/decisions/lok_zeto_decisions.txt', 'common/decisions/PLR_journal_entries.txt']
    for path in paths + ['common/decisions/lok_general_decisions.txt']:
        text = source(path)
        missing = set(re.findall(r'@([A-Z]\w+)', text)) - set(re.findall(r'^@(\w+)\s*=', text, re.M)) - {'FROM', 'ROOT', 'PREV', 'THIS'}
        assert not missing, (path, 'undefined constants', missing)
    unknown = {(p, w) for p in paths for w in re.findall(r'\b(\w+) = (?:yes|no)\b', source(p)) if w not in known}
    assert not unknown, unknown


def main():
    triggers = source('common/scripted_triggers/FRU_triggers.txt')
    effects = source('common/scripted_effects/FRU_effects.txt')
    saru = source('common/scripted_effects/SAR_effects.txt')
    assert set(re.findall(r'tag = (\w+)', block(triggers, 'FRU_is_sway_target'))) == FIVE
    for text, name, call in ((triggers, 'FRU_all_nations_swayed', 'FRU_is_unswayed'),
                             (effects, 'FRU_win_oshian_war', 'FRU_punish_front_member'),
                             (saru, 'SAR_win_oshian_war', 'SAR_take_over_puppet'),
                             (saru, 'SAR_proclaim_holy_oshian_empire', 'SAR_absorb_nation')):
        found = set(re.findall(r'(\w{3}) = \{ ' + call + ' = yes', block(text, name)))
        assert found - {'FRU'} == FIVE, (name, found)
    odds = [int(x) for x in re.findall(r'^\t+(\d+) = \{', block(effects, 'FRU_finish_sway'), re.M)]
    assert odds == [66, 34, 50, 50], odds
    lock = int(re.search(r'@FRU_SWAY_LOCK_DAYS = (\d+)', effects)[1])
    for tag in ('FRU', 'SAR'):
        text = source(f'common/decisions/{tag}_decisions.txt')
        sway = block(text, f'{tag}_sway_nation')
        assert set(re.search(r'targets = \{ ([^}]*) \}', sway)[1].split()) == FIVE
        assert lock > int(re.search(r'@SWAY_DAYS = (\d+)', text)[1]), 'locks expire too early'
        for part in ('FRU_may_sway = yes', 'has_global_flag = FRU_first_empire',
                     'FRU_begin_sway = yes', 'FRU_finish_sway = yes', 'FRU_release_sway = yes'):
            assert part in sway, (tag, part)
    minority = set()
    for path in (ROOT / 'history/states').glob('*.txt'):
        text = re.sub(r'#.*', '', path.read_text(encoding='utf-8-sig'))
        if re.search(r'owner\s*=\s*FRU', text) and re.search(r'minority\s*=\s*9\b', text):
            minority.add(int(re.search(r'\bid\s*=\s*(\d+)', text)[1]))
    loc = (ROOT / 'localisation/english/countries/FRU_l_english.yml').read_text(encoding='utf-8-sig')
    line = next(x for x in loc.splitlines() if x.startswith(' FRU_expel_macaquians_tt:'))
    assert minority == {int(x) for x in re.findall(r'\[(\d+)\.GetName\]', line)}, minority
    check_names()
    hooks = source('common/on_actions/LOK_on_actions.txt')
    assert hooks.count('FRU_win_oshian_war = yes') == hooks.count('SAR_win_oshian_war = yes') == 1
    print('Oshia OK:', len(FIVE), 'nations,', len(minority), 'Macaquian states')


if __name__ == '__main__':
    main()
