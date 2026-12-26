"""Read-only regressions for the December Katzenursk playtest repairs.

Checks actual source scopes/order, reward eligibility, referenced assets and the
recorded map edit hashes. Does not emulate the game or claim engine validation.
"""
from __future__ import annotations

import json
from pathlib import Path
import re
import struct
import sys
import wave

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'legacy_of_kattail_painter/painter_data'))
from model import child, parse, scalar, walk


def load(name):
    text = (ROOT/name).read_bytes().decode('utf-8-sig')
    return text, parse(text)


def named(text, nodes, key, identifier):
    matches = [n for _, n in walk(nodes) if n.key == key and n.children
               and scalar(text, n.children, 'id') == identifier
               and (key != 'country_event' or any(c.key == 'option' for c in n.children))]
    assert len(matches) == 1, (key, identifier)
    return matches[0]


def main():
    text, nodes = load('common/national_focus/KUS.txt')
    focus = named(text, nodes, 'focus', 'KUS_ensure_we_can_strike_back')
    reward = child(focus.children, 'completion_reward')
    variant = child(reward.children, 'create_equipment_variant')
    assert scalar(text, variant.children, 'type') == 'ballistic_submarine_1'
    assert scalar(text, variant.children, 'allow_without_tech') == 'yes'
    variant_name = scalar(text, variant.children, 'name').strip('"')
    assert variant_name
    lines = [n for n in reward.children if n.key == 'add_equipment_production']
    assert len(lines) == 2 and variant.start < min(n.start for n in lines)
    for line in lines:
        equipment = child(line.children, 'equipment')
        assert scalar(text, equipment.children, 'type') == 'ballistic_submarine_1'
        # creator must be a literal tag: ROOT is rejected at load and crashed the tooltip.
        assert scalar(text, equipment.children, 'creator').strip('"') == 'KUS'
        assert scalar(text, equipment.children, 'version_name').strip('"') == variant_name
        assert float(scalar(text, line.children, 'progress')) == .5
        assert scalar(text, line.children, 'amount') == '1'
    for identifier in ['KUS_unification_of_solakean_felines', 'KUS_we_can_learn_from_them']:
        focus = named(text, nodes, 'focus', identifier)
        assert 'has_resistance = yes' in text[focus.start:focus.end]
    effects, en = load('common/scripted_effects/LOK_scripted_effects.txt')
    salvo = child(en, 'fire_thermonuclear_salvo')
    threat = [(path, n) for path, n in walk(salvo.children) if n.key == 'add_threat']
    assert len(threat) == 5
    assert all(path.rsplit('/', 2)[1].startswith('ROOT[') for path, _ in threat)
    assert [float(effects[n.value_start:n.end]) for _, n in threat] == [.05, .1, .15, .1, .1]
    retire = child(en, 'retire_all_characters')
    assert scalar(effects, child(retire.children, 'every_character').children, 'retire') == 'yes'
    assert not any(n.key in ['meta_effect', 'for_each_loop'] for _, n in walk(retire.children))
    print('PASS KUS prototypes, eligible compliance, all five nuclear threat scopes, single-pass native retirement')

    decisions, dn = load('common/decisions/lok_general_decisions.txt')
    assert 'set_variable = { lok_pending_release_country = FROM }' in decisions
    event_text, events = load('events/LOK_events.txt')
    event = named(event_text, events, 'country_event', 'lok_peace.1')
    options = [n for n in event.children if n.key == 'option']
    for option in options:
        assert any(n.key == 'clear_variable' and event_text[n.value_start:n.end].strip() == 'lok_pending_release_country'
                   for _, n in walk(option.children))
    release_effects, rn = load('common/scripted_effects/LOK_release_effects.txt')
    helper = child(rn, 'lok_release_dynamic_occupation_puppet')
    assert 'original_tag = var:lok_pending_release_country' in release_effects[helper.start:helper.end]
    for name in ['countries/KUS_l_english.yml', 'global/LOK_decisions_l_english.yml', 'countries/PRL_l_english.yml']:
        raw = (ROOT/'localisation/english'/name).read_bytes()
        assert raw.startswith(b'\xef\xbb\xbfl_english:')
        assert b'[country_pending_release.' not in raw
        assert b'[event_target:ussfleader.' not in raw
    print('PASS occupation persistence/cleanup and localisation encoding/scopes')

    for filename, key, identifier in [
        ('common/decisions/lok_journal_entries.txt', 'CLE_fight_PAW', None),
        ('common/decisions/lok_skeleton_decisions.txt', 'NEU_seize_the_north', None),
        ('events/ROQ_events.txt', 'country_event', 'ROQ_event.5'),
        ('events/ROQ_events.txt', 'country_event', 'ROQ_event.6'),
    ]:
        source, roots = load(filename)
        branch = named(source, roots, key, identifier) if identifier else next(n for _, n in walk(roots) if n.key == key)
        def guards(nodes, parent=None):
            for node in nodes:
                if node.key == 'declare_war_on':
                    assert parent and parent.key == 'if', filename
                    target = scalar(source, node.children, 'target')
                    limit = child(parent.children, 'limit')
                    assert scalar(source, limit.children, 'country_exists') == target
                    checks = source[limit.start:limit.end]
                    assert 'NOT = { has_war_with = '+target+' }' in checks
                    assert 'NOT = { is_in_faction_with = '+target+' }' in checks
                if node.children:
                    guards(node.children, node)
        guards(branch.children)
    journal, jn = load('common/decisions/lok_journal_entries.txt')
    assert 'MEW Quarry Partisans' not in journal
    assert 'division_template = \\"Meownichian Garrison\\"' in journal
    oob = (ROOT/'history/units/MEW_1936.txt').read_text(encoding='utf-8-sig')
    assert 'name = "Meownichian Garrison"' in oob
    for identifier in ['NEU_meo_blitz', 'PAW_seize_the_north']:
        branch = next(n for _, n in walk(jn) if n.key == identifier)
        paths = [path for path, n in walk(branch.children) if n.key == 'reduce_compliance_coring_threshold_by_10']
        assert paths and all('/every_owned_state[' in path for path in paths)
    print('PASS delayed war guards, real MEW template and state-scoped coring reductions')

    for filename in ['report_event_herald.dds', 'report_event_space_exploration.dds']:
        raw = (ROOT/'gfx/event_pictures'/filename).read_bytes()
        assert raw[:4] == b'DDS ' and struct.unpack_from('<I', raw, 28)[0] <= 1
        assert Image.open(ROOT/'gfx/event_pictures'/filename).size == (210, 176)
    mesh = (ROOT/'gfx/models/units/loxian/loxian_infantry.mesh').read_bytes()
    for stem in ['loxian_infantry_diffuse', 'loxian_grenade']:
        path = 'gfx/models/units/loxian/'+stem+'.dds'
        # The engine finds textures by name next to the mesh, as every other unit does, or by full path
        assert (stem+'.dds').encode()+b'\0' in mesh, path
        assert (ROOT/path).is_file(), path
        assert Image.open(ROOT/path).convert('RGBA').tobytes() == Image.open(ROOT/Path(path).with_suffix('.png')).convert('RGBA').tobytes()
    with wave.open(str(ROOT/'sound/LOK_roqualian_infantry_attack_sound.wav'), 'rb') as wav:
        assert wav.getframerate() == 44100 and wav.getnchannels() == 2
    icons = (ROOT/'interface/LOK_unit_icons.gfx').read_text(encoding='utf-8-sig')
    assert icons.count('name = "GFX_unit_ultra_heavy_armor_icon_small"') == 1
    assert (ROOT/'interface/core.gfx').read_text(encoding='utf-8-sig').count('name = "GFX_leader_rescue_raid_button"') == 1
    for filename in ['PAW.txt', 'UMR.txt']:
        source, roots = load('common/national_focus/'+filename)
        for _, n in walk(roots):
            if n.key.lower() == 'focus' and n.children:
                assert scalar(source, n.children, 'icon'), filename
    print('PASS texture paths/pixels, DDS mip metadata, 44.1 kHz audio and missing icons')

    metadata = json.loads((ROOT/'agent_configuration/memory/katzenursk_log_audit_20261203/map_repairs.json').read_text(encoding='utf-8'))
    # The recorded file hashes and the six province splits predate the later map rework, which
    # validate_map.py covers. The river repairs are still in the map.
    assert len(metadata['river_pixels']) == 38
    rivers = Image.open(ROOT/'map/rivers.bmp')
    for pixel in metadata['river_pixels']:
        assert rivers.getpixel((pixel['x'], pixel['y'])) == pixel['after'], pixel
    assert (ROOT/'history/countries/KRO - Kronk.txt').read_text(encoding='utf-8-sig').startswith('capital = 1045')
    print('PASS river repairs and owned capital choice')
    print('Playtest source/asset regressions passed; fresh engine testing remains necessary')


if __name__ == '__main__':
    main()
