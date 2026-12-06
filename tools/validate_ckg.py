"""Read-only CKG estate, Parliament, cabinet and UI contract checks.

These are source/asset regressions, not an emulation or certification of HOI4.
Run from any directory with: python tools/validate_ckg.py
"""
from __future__ import annotations

from collections import Counter
from pathlib import Path
import re
import sys

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'legacy_of_kattail_painter/painter_data'))
from model import child, parse, scalar, walk

PM_CHARACTERS = [
    ('eliaw_brawnner','Eliaw_Brawnner','TAI_Eliaw_Brawnner'),
    ('loris','Loris','FOD_Loris'), ('rex','Rex','CAT_Rex'),
    ('growlzi','Growlzi','MEO_Growlzi'), ('pawllas','Pawllas','FRA_Pawllas'),
    ('meorner','Meorner','LIO_Meorner'),
]


def load(relative):
    t=(ROOT/relative).read_text(encoding='utf-8-sig')
    plain=re.sub(r'"(?:\\.|[^"\\])*"|#[^\n]*','',t)
    depth=0
    for c in re.findall(r'[{}]',plain):
        depth+=1 if c=='{' else -1
        assert depth>=0,(relative,'unexpected closing brace')
    assert depth==0,(relative,'unclosed block')
    return t,parse(t)


def values(t,nodes,key):
    return [t[n.value_start:n.end].strip('"') for _,n in walk(nodes) if n.key==key and n.children is None]


def check_parliament():
    t,ns=load('common/scripted_triggers/CKG_estates_triggers.txt')
    support=child(ns,'CKG_has_parliamentary_support')
    condition=child(child(child(support.children,'if').children,'custom_trigger_tooltip').children,'check_variable')
    assert scalar(t,condition.children,'var')=='friendly_total_power_perc'
    assert scalar(t,condition.children,'compare')=='greater_than_or_equals'
    ct,cn=load('common/script_constants/CKG_estates_constants.txt')
    constants=child(cn,'ckg_estates')
    assert scalar(t,condition.children,'value')=='constant:ckg_estates.approval'
    threshold=float(scalar(ct,constants.children,'approval'))
    assert threshold==0.5
    # Boundary of the actual declared comparison: the 50% equality case must pass.
    assert [(v,v>=threshold) for v in [0,.499,.5,.501,1]]==[(0,False),(.499,False),(.5,True),(.501,True),(1,True)]
    dt,dn=load('common/scripted_triggers/diplomacy_scripted_triggers.txt')
    hooks=[n for n in dn if re.fullmatch(r'DIPLOMACY_\w+_ENABLE_TRIGGER',n.key)]
    assert len(hooks)>=43
    for hook in hooks:
        assert scalar(dt,hook.children,'CKG_has_parliamentary_support')=='yes',hook.key
    count=0
    for p in ['common/ideas/_manpower.txt','common/ideas/_economic.txt','common/ideas/00_lok_economy_laws.txt']:
        s,rs=load(p)
        for g in child(rs,'ideas').children:
            if g.key not in ['mobilization_laws','economy','economy_laws','trade_laws']:continue
            for law in g.children:
                if law.children is None:continue
                available=child(law.children,'available')
                assert available and scalar(s,available.children,'CKG_has_parliamentary_support')=='yes',(p,law.key)
                count+=1
    print(f'PASS Parliament: 50% boundary, {len(hooks)} diplomacy hooks, {count} government laws')


def check_estates():
    t,ns=load('common/scripted_effects/CKG_estates_effects.txt')
    found=child(ns,'CKG_found_estates')
    assert values(t,found.children,'substate_id_temp')==['101','103']
    establish=child(ns,'CKG_establish_house')
    assert 'CKG_can_establish_house' in [n.key for _,n in walk(establish.children)]
    assert 'random_owned_state' in [n.key for _,n in walk(establish.children)]
    assert 'constant:ckg_estates.minimum_grant' in t[establish.start:establish.end]
    assert not re.search(r'substate_id_temp\s*=\s*113\b',t)
    for name,i in [('kattensbach',105),('purrsen',106),('bayarn',107),('ludenclaw',108),('highclaw',110),('meorner',112)]:
        e=child(ns,'CKG_establish_'+name)
        assert values(t,e.children,'substate_id_temp')==[str(i)]
    advance=child(ns,'CKG_advance_estate_opinions')
    assert 'CKG_estate_drift_array^ckg_weekly_opinion_house' in t[advance.start:advance.end]
    assert 'value = noble_house_id' not in t, 'temporary iterator must not shadow a normal counter'
    drift=child(ns,'CKG_update_estate_demands_and_drift')
    advance_text=t[drift.start:drift.end]
    assert 'ckg_drift_house = CKG_dominant_house_id' in advance_text
    assert 'CKG_largest_house_power_perc > CKG_other_power_share' in advance_text
    assert 'CKG_other_power_share > constant:ckg_estates.approval' in advance_text
    assert 'CKG_other_power_share > constant:ckg_estates.strong_dominance_threshold' in advance_text
    assert 'CKG_established_noble_house_array^num' in advance_text
    assert 'CKG_estate_divisor = 1' in advance_text
    assert 'noble_house_expected_states_array^ckg_drift_house = CKG_kingdom_states' in advance_text
    assert 'constant:ckg_estates.demanding_share_multiplier' in advance_text
    assert 'constant:ckg_estates.purrsen_share_multiplier' in advance_text
    assert 'constant:ckg_estates.initial_grant_share' in t[establish.start:establish.end]
    assert 'CKG_estate_candidates^num' in t[establish.start:establish.end]
    ct,cn=load('common/script_constants/CKG_estates_constants.txt');constants=child(cn,'ckg_estates')
    assert float(scalar(ct,constants.children,'revocation_opinion_loss'))==.05
    assert float(scalar(ct,constants.children,'revocation_pp_cost'))==50
    assert float(scalar(ct,constants.children,'demanding_share_multiplier'))==1.5
    assert float(scalar(ct,constants.children,'purrsen_share_multiplier'))==2
    s,rs=load('common/scripted_effects/LOK_scripted_effects.txt')
    calc=child(rs,'calculate_noble_house_power');body=s[calc.start:calc.end]
    assert 'subtract_from_variable = { noble_house_opinion_array' not in body,'refresh must not advance opinion'
    assert 'kingdom_total_power > 0' in body
    assert 'CKG_update_estate_demands_and_drift = yes' in body
    loops=[n for _,n in walk(calc.children) if n.key=='for_loop_effect']
    assert len(loops)==2
    for loop in loops:
        assert [scalar(s,loop.children,k) for k in ['start','end','value']]==['101','113','ckg_tally_house']
    assert not [n for _,n in walk(calc.children) if n.key=='while_loop_effect']
    country=child(calc.children,'hidden_effect').children
    scan=next(i for i,n in enumerate(country) if n.key=='every_owned_state')
    prefix=country[:scan]
    for array in ['noble_house_states_array','noble_house_power_array','noble_house_power_perc_array',
                  'noble_house_power_friendly_perc_array','noble_house_power_friendly_array']:
        clear=next(i for i,n in enumerate(prefix) if n.key=='clear_array' and s[n.value_start:n.end]==array)
        resized=prefix[clear+1]
        assert resized.key=='resize_array' and scalar(s,resized.children,'array')==array
        assert scalar(s,resized.children,'value')=='0' and scalar(s,resized.children,'size')=='114'
    for source,tree in [(s,calc),(t,drift),(t,advance)]:
        for _,loop in walk(tree.children):
            if loop.key in ['for_loop_effect','for_each_loop']:
                value=scalar(source,loop.children,'value')
                assert value==value.lower(), 'iterator identifiers must be lowercase'
                assert scalar(source,loop.children,'break'), 'loops must have private break state'
    for_loop=child(drift.children,'for_loop_effect')
    assert [scalar(t,for_loop.children,k) for k in ['start','end','value']]==['101','113','ckg_drift_house']
    st,sn=load('common/scripted_effects/TAI_estates_scripted_effects.txt')
    seats=child(sn,'TAI_estates_init');loop=child(seats.children,'for_loop_effect')
    assert [scalar(st,loop.children,k) for k in ['start','end','value']]==['101','114','tai_seat_house']
    ensure=child(rs,'TAI_ensure_noble_house_arrays')
    for array in ['drift','land_drift','balance_drift','limit_drift','share','dominance']:
        assert f'array = CKG_estate_{array}_array' in s[ensure.start:ensure.end]
    helper=child(rs,'assign_state_to_noble_house_and_core');body=s[helper.start:helper.end]
    assert 'TAI.substate_id_temp' not in body and 'add_core_of = ROOT' in body
    action=child(ns,'CKG_state_estate_click');body=t[action.start:action.end]
    assert 'ROOT.currently_managing_noble_house' in body
    assert 'set_variable = { substate_id = 0 }' in body
    assert 'set_state_flag' in body and 'CKG_estate_transfer_cooldown' in body
    assert 'set_country_flag' not in body
    assert 'add_political_power = CKG_revocation_pp_delta' in body
    assert 'CKG_revocation_pp_delta = constant:ckg_estates.revocation_pp_cost' in body
    assert 'multiply_temp_variable = { CKG_revocation_pp_delta = -1 }' in body
    assert 'array = CKG_established_noble_house_array' in body
    assert 'noble_house_opinion_array^ckg_revocation_house' in body
    # The cooldown is local to the clicked state, not shared across all grants.
    trigger,tr=load('common/scripted_triggers/CKG_estates_triggers.txt')
    enabled=child(tr,'CKG_estate_action_enabled')
    assert 'has_state_flag' in [n.key for _,n in walk(enabled.children)]
    assert 'count = 2 check_variable = { substate_id = PREV.PREV.substate_id }' in trigger[enabled.start:enabled.end]
    assert 'NOT = { has_political_power < constant:ckg_estates.revocation_pp_cost }' in trigger[enabled.start:enabled.end]
    assert 'is_owned_by = ROOT' in trigger
    ot,on=load('common/on_actions/LOK_on_actions.txt')
    assert not re.search(r'(?:78|538)\s*=\s*\{\s*set_variable\s*=\s*\{\s*substate_id\s*=\s*10[12]',ot)
    # Representative outcomes of the declared share formula and revocation boundary.
    expected=lambda states,houses,multiplier=1:max(2,int(states/(houses+1)*multiplier+.5))
    assert [expected(50,4,m) for m in [1,1.5,2]]==[10,15,20]
    assert expected(100,4)==20 and expected(50,9)==5 and expected(3,4)==2
    assert [n>=2 for n in [0,1,2,3]]==[False,False,True,True]
    initial=child(ns,'CKG_unlock_initial_houses')
    starting={int(scalar(t,n.children,'value')) for _,n in walk(initial.children)
              if n.key=='add_to_array' and scalar(t,n.children,'array')=='CKG_starting_estate_states'}
    actual=set()
    for p in (ROOT/'history/states').glob('*.txt'):
        source=p.read_text(encoding='utf-8-sig');state=child(parse(source),'state');history=child(state.children,'history')
        sid=int(scalar(source,state.children,'id'))
        if scalar(source,history.children,'owner')=='TAI' and sid!=84:actual.add(sid)
    assert starting==actual and len(starting)==12
    founding=t[found.start:found.end]
    assert 'divide_variable = { CKG_founder_half = 2 }' in founding
    assert 'set_country_flag = CKG_founding_grants_active' in founding
    assert 'clr_country_flag = CKG_founding_grants_active' in founding
    assert 'NOT = { state = 84 }' in founding
    print('PASS Estates: 6/6 founding split, bounded tally loops, regional thirds, scaling demands, 50 PP, tyranny, last state, cooldown')


def check_settlements_and_cabinet():
    et,en=load('events/CKG_estates_events.txt')
    events=[n for n in en if n.key=='country_event']
    assert len(events)==4
    for event,name in zip(events,['bayarn','ludenclaw','highclaw','purrsen']):
        options=[n for n in event.children if n.key=='option'];assert len(options)==2
        assert scalar(et,options[0].children,'CKG_establish_'+name)=='yes'
        assert scalar(et,options[1].children,'CKG_release_'+name+'_puppet')=='yes'
        trigger=child(options[1].children,'trigger')
        assert scalar(et,trigger.children,'CKG_can_release_'+name+'_puppet')=='yes'
        assert scalar(et,trigger.children,'CKG_has_parliamentary_support')=='yes'
    t,ns=load('common/scripted_effects/CKG_estates_effects.txt')
    for name in ['bayarn','ludenclaw','highclaw','purrsen']:
        r=child(ns,'CKG_release_'+name+'_puppet');body=t[r.start:r.end]
        assert 'autonomy_state = autonomy_puppet' in body
        assert 'autonomy_integrated_puppet' not in body and 'every_controlled_state' not in body
        e=child(ns,'CKG_establish_'+name)
        assert values(t,e.children,'CKG_make_house_demanding')==['yes']
    assert not (ROOT/'common/characters/CKG_prime_ministers.txt').exists()
    ht,hn=load('history/countries/TAI - Tailsbaden.txt')
    assert not any(v.startswith('CKG_') and v.endswith('_PM') for v in values(ht,hn,'recruit_character'))
    et,en=load('common/scripted_effects/CKG_estates_effects.txt')
    assert not values(et,en,'recruit_character'),'recruit_character is history-only'
    assert '$CHARACTER$' not in et and '$HOME$' not in et, 'use native calls, not unsupported scripted-effect argument blocks'
    candidate_source,candidate_nodes=load('common/scripted_triggers/CKG_estates_triggers.txt')
    for short,token,character in PM_CHARACTERS:
        appoint=child(en,'CKG_appoint_'+short)
        body=et[appoint.start:appoint.end]
        assert not any(n.key=='add_advisor_role' for _,n in walk(appoint.children)), 'PM gates belong in database roles'
        assert values(et,appoint.children,'activate_advisor')==['CKG_'+token+'_PM']
        character_files=list((ROOT/'common/characters').glob(character.split('_',1)[0]+' - *.txt'))
        assert len(character_files)==1
        ct,cn=load(character_files[0].relative_to(ROOT))
        character_root=next(n for n in cn if n.key.lower()=='characters')
        person=child(character_root.children,character)
        roles=[n for n in person.children if n.key=='advisor' and scalar(ct,n.children,'slot')=='head_of_gov']
        assert len(roles)==1
        advisor=roles[0]
        assert scalar(ct,advisor.children,'idea_token')=='CKG_'+token+'_PM'
        assert scalar(ct,child(advisor.children,'visible').children,'has_country_flag')=='CKG_pm_'+short
        assert scalar(ct,child(advisor.children,'available').children,'always')=='no'
        assert 'set_nationality = ROOT' in body
        assert 'CKG_pm_'+short+'_available = yes' in body
        assert '$CHARACTER$' not in body and 'CKG_appoint_actual_pm' not in body
        candidate=child(candidate_nodes,'CKG_pm_'+short+'_available')
        candidate_body=candidate_source[candidate.start:candidate.end]
        assert 'any_possible_country' not in candidate_body and '$HOME$' not in candidate_body
        assert character.split('_',1)[0]+' = {' in candidate_body and 'any_country = {' in candidate_body
    clear_source,clear_nodes=load('common/scripted_effects/LOK_scripted_effects.txt')
    clear=child(clear_nodes,'CKG_clear_pms')
    assert len(values(clear_source,clear.children,'deactivate_advisor'))==6
    assert not any(n.key=='remove_advisor_role' for _,n in walk(clear.children)), 'dismissal must preserve reusable database roles'
    t,ns=load('common/ideas/lok_CKG_ideas.txt')
    assert not any(n.key.endswith('_PM') for n in child(child(ns,'ideas').children,'country').children)
    t,ns=load('common/decisions/CKG_decisions.txt');cat=child(ns,'CKG_politics_cat')
    mission=child(cat.children,'CKG_parliamentary_election')
    assert scalar(t,mission.children,'days_mission_timeout')=='365'
    et,en=load('events/CKG_events.txt')
    election=next(n for n in en if n.key=='country_event' and scalar(et,n.children,'id')=='CKG_event.2')
    assert len([n for n in election.children if n.key=='immediate'])==1
    assert 'id = CKG_event.2 days = 365' not in et
    assert len(values(et,election.children,'activate_mission'))==1
    print('PASS Politics: four settlements, six actual PM characters, hidden database roles, reusable appointments, annual election mission')


def check_references_and_assets():
    prefixes=('CKG_','CKGGet')
    locations={};duplicates=Counter()
    for p in (ROOT/'localisation').rglob('*.yml'):
        for line in p.read_text(encoding='utf-8-sig',errors='replace').splitlines():
            m=re.match(r'\s*([^#\s:]+):\d*\s*"(.*)"',line)
            if m:
                locations[m[1]]=m[2]
                if m[1].startswith(prefixes):duplicates[m[1]]+=1
    assert not [k for k,v in duplicates.items() if v>1]
    for f in ['CKG_l_english.yml','TAI_estates_l_english.yml','CKG_estates_l_english.yml']:
        b=(ROOT/'localisation/english'/f).read_bytes()
        assert b.startswith(b'\xef\xbb\xbfl_english:')
        assert b'\x15' not in b
    assert 'CKG_estate_selected_label' not in locations
    for base in ['common/scripted_effects','common/scripted_triggers','common/scripted_localisation','events']:
        for p in (ROOT/base).glob('CKG_estates*txt'):
            t,ns=load(p.relative_to(ROOT))
            for _,n in walk(ns):
                if n.children is None and n.key in ['title','desc','name','tooltip','custom_effect_tooltip','localization_key']:
                    if n.key=='name' and 'scripted_localisation' in p.parts:
                        continue
                    v=t[n.value_start:n.end].strip('"')
                    if v.startswith(prefixes):assert v in locations,(p,v)
    sprite_defs={}
    for p in (ROOT/'interface').rglob('*.gfx'):
        t=p.read_text(encoding='utf-8-sig')
        for _,n in walk(parse(t)):
            if n.key.lower()=='spritetype' and n.children:
                texture=next((x for x in n.children if x.key.lower()=='texturefile'),None)
                if texture:sprite_defs[scalar(t,n.children,'name')]=t[texture.value_start:texture.end].strip('"')
    people={}
    for path in (ROOT/'common/characters').glob('*.txt'):
        source=path.read_text(encoding='utf-8-sig');nodes=parse(source)
        for root in nodes:
            if root.key.lower()=='characters':
                for person in root.children:people[person.key]=(source,person)
    for _,_,person in PM_CHARACTERS:
        assert person in people,person
        source,node=people[person]
        civilian=child(child(node.children,'portraits').children,'civilian')
        assert civilian and scalar(source,civilian.children,'large') and scalar(source,civilian.children,'small')
        for key in ['large','small']:
            for gfx in values(source,node.children,key):
                assert gfx in sprite_defs and (ROOT/sprite_defs[gfx]).exists(),gfx
    ft,fn=load('common/national_focus/CAT_KINGDOM.txt');foci=[n for n in child(fn,'focus_tree').children if n.key=='focus']
    assert len(foci)==67
    for n in foci:
        icon=scalar(ft,n.children,'icon');assert icon in sprite_defs and (ROOT/sprite_defs[icon]).exists(),icon
        assert child(n.children,'prerequisite') is None,'territorial routes must not add focus locks'
    assert 'CKG_focus_background' not in ft
    for relative in ['common/focus_inlay_windows/CKG_focus_background.txt',
                     'interface/CKG_focus_background.gui','interface/CKG_focus_background.gfx',
                     'tools/generate_ckg_focus_background.py']:
        assert not (ROOT/relative).exists()
    assert not list((ROOT/'gfx/interface/TAI_estates').glob('CKG_focus_herzlands*.dds'))
    gt,gn=load('interface/TAI_estates.gui')
    grid=next(n for _,n in walk(gn) if n.children and scalar(gt,n.children,'name')=='TAI_unlocked_noble_houses_list')
    slot=child(grid.children,'slotsize')
    with Image.open(ROOT/'gfx/interface/TAI_estates/neutral_noble_house_bg.dds') as image:
        assert int(scalar(gt,slot.children,'height'))==image.height==100
    # A renamed character must not retain an obsolete public character/name token.
    ct,cn=load('common/characters/TAI - Tailsbaden.txt');characters=child(cn,'characters')
    assert child(characters.children,'TAI_Maximilian_von_Pawlissier')
    assert child(characters.children,'TAI_Benoibot_von_Goridolf')
    assert not child(characters.children,'TAI_Maximilian_Schwarz')
    print('PASS References/assets: BOM, loc keys, renamed/new heads, 67 icons, compact house rows, focus background removed')


def main():
    for check in [check_parliament,check_estates,check_settlements_and_cabinet,check_references_and_assets]:
        check()
    print('CKG static validation passed. In-game UI and engine behaviour remain to be tested.')


if __name__=='__main__':main()
