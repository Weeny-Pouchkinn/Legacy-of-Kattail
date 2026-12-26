"""Static check of ZETO, the Bondsmandaats and the Arikhanate. Run without arguments."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
MEMBERS = {'SMP', 'MUL', 'LTR', 'PRC', 'KAP', 'NFS'}


def source(path):
    return re.sub(r'#.*', '', (ROOT / path).read_text(encoding='utf-8-sig'))


def main():
    history = source('history/countries/KTN - Katteneiland.txt')
    assert set(re.findall(r'add_to_faction = (\w+)', history)) == MEMBERS
    assert set(re.findall(r'\btag = (\w+)', source('common/scripted_triggers/KTN_triggers.txt'))) == MEMBERS
    invite = source('common/decisions/NFS_decisions.txt')
    assert set(re.search(r'targets = \{ ([^}]*) \}', invite)[1].split()) == {'EUL', 'UST', 'PAN'}
    release = source('common/scripted_effects/LOK_release_effects.txt')
    assert 'lok_become_bondsmandaat = yes' in release and 'autonomy_bondsmandaat' in release
    autonomy = source('common/autonomous_states/lok_bondsmandaat.txt')
    assert 'cic_to_overlord' not in autonomy and 'mic_to_overlord' not in autonomy, 'a Bondsmandaat gives no industry'
    names = source('localisation/english/national_attributes/LOK_countries_l_english.yml')
    for suffix in ('', '_ADJ', '_DEF'):
        assert f' COUNTRY_autonomy_bondsmandaat{suffix}:' in names
    assert 'GFX_autonomy_bondsmandaat_icon' in source('interface/LOK_miscellaneous_icons.gfx')
    assert re.search(r'^BDR = \{', source('common/countries/cosmetic.txt'), re.M)
    # The lock while a release choice is open must expire
    decisions = source('common/decisions/lok_general_decisions.txt')
    assert int(re.search(r'@LOK_FATE_CHOICE_DAYS = (\d+)', decisions)[1]) > 13
    assert 'flag = deciding_nation_fate value = 1 days = @LOK_FATE_CHOICE_DAYS' in decisions
    # Released nations must not run their old content again
    for tag in ('FRU', 'SAR', 'WSF', 'KKN', 'KRO', 'KTN', 'NFS', 'ROQ'):
        journal = re.search(r'^lok_journal_entries_cat = \{\n(.*?)^\}', source(f'common/decisions/{tag}_decisions.txt'), re.S | re.M)[1]
        for name, body in re.findall(r'^\t(\w+) = \{\n(.*?)^\t\}', journal, re.S | re.M):
            assert re.search(r'^\t\tvisible = \{\s+NOT = \{ has_country_flag = nation_content_ended \}', body, re.M), name
    print('Arivoejo OK:', len(MEMBERS), 'members of ZETO at start')


if __name__ == '__main__':
    main()
