"""Generates the dynamic state-actions toolbar.

Outputs (run from the mod root):
  interface/LOK_ui_state_actions.gui                  buttons, one copy per possible slot
  common/scripted_triggers/lok_state_actions_triggers.txt   per-action visible/enabled triggers
  common/scripted_effects/lok_state_actions_effects.txt     per-action click effects
  the `lok_state_actions` block inside common/scripted_guis/lok_state_view_stuff.txt

The toolbar has no fixed slots: action i is drawn at slot j when it is available and exactly j
of the actions before it are available, so visible buttons stack in order without gaps.
To add an action, add a row to ACTIONS (order = display order) and rerun.

The conditions run every frame, so each action says when it can appear at all (WHEN). Actions that
can never appear together are left out of each other's count, and slots nobody can reach get no button.
"""
import re

SLOT_DY = 43
ACTIONS = [
    dict(id='recolonize', sprite='GFX_lok_state_actions_recolonize', frame='THIS.state_actions_recolonize_button_status',
         tooltip='lok_state_actions_recolonize_button_tooltip',
         visible='is_owned_by = AAA',
         enabled='''is_owned_by = AAA
	check_variable = { lok_radiation_level < 50 }
	any_neighbor_state = { is_controlled_by = ROOT }
	ROOT = { has_political_power > 74 }''',
         click='''if = {
		limit = { NOT = { check_variable = { state_actions_recolonize_button_status = 2 } } }
		ROOT = { add_political_power = -74 }
		set_variable = { state_actions_recolonize_button_status = 2 }
		set_variable = { state_actions_recolonize_weeks_left = 24 }
		state_event = { id = LOK_state_actions.1 days = 7 trigger_for = ROOT }
	}'''),
    dict(id='stimulus', sprite='GFX_lok_state_actions_stimulus', frame='THIS.state_actions_stimulus_button_status',
         tooltip='lok_state_actions_stimulus_button_tooltip',
         visible='is_owned_by = ROOT',
         enabled='''ROOT = { has_political_power > 49 }
	is_owned_by = ROOT''',
         click='''if = {
		limit = { NOT = { check_variable = { state_actions_stimulus_button_status = 2 } } }
		ROOT = { add_political_power = -50 }
		add_dynamic_modifier = { modifier = lok_state_actions_stimulus_modifier }
		set_variable = { state_actions_stimulus_button_status = 2 }
		state_event = { id = LOK_state_actions.2 days = 180 trigger_for = controller }
	}'''),
    dict(id='integration', sprite='GFX_lok_state_actions_integration', frame='THIS.state_actions_integration_button_status',
         tooltip='lok_state_actions_integration_button_tooltip',
         visible='''is_owned_by = ROOT
	NOT = { is_core_of = ROOT }''',
         enabled='''ROOT = { has_political_power > 49 }
	is_owned_by = ROOT
	NOT = { is_core_of = ROOT }''',
         click='''if = {
		limit = { NOT = { check_variable = { state_actions_integration_button_status = 2 } } }
		ROOT = { add_political_power = -50 }
		add_dynamic_modifier = { modifier = lok_state_actions_integration_modifier }
		set_variable = { state_actions_integration_button_status = 2 }
		state_event = { id = LOK_state_actions.4 days = 180 trigger_for = controller }
	}'''),
    dict(id='reconstruction', sprite='GFX_lok_state_actions_reconstruction',
         frame='THIS.state_actions_reconstruction_button_status',
         tooltip='lok_state_actions_reconstruction_button_tooltip',
         visible='is_owned_by = ROOT',
         enabled='''ROOT = { has_political_power > 49 }
	is_owned_by = ROOT
	check_variable = { lok_state_productivity_value < lok_state_productivity_value_base }''',
         click='''if = {
		limit = { NOT = { check_variable = { state_actions_reconstruction_button_status = 2 } } }
		ROOT = { add_political_power = -50 }
		add_dynamic_modifier = { modifier = lok_state_actions_reconstruction_modifier }
		lok_calculate_state_productivity_regen_rate = yes
		set_variable = { state_actions_reconstruction_button_status = 2 }
		state_event = { id = LOK_state_actions.5 days = 180 trigger_for = controller }
	}'''),
    dict(id='colonize', sprite='GFX_lok_state_actions_colonize', frame='THIS.lok_colony_status_@ROOT',
         tooltip='lok_state_actions_colonize_button_tooltip',
         visible='''lok_is_free_space_state = yes
	ROOT = {
		lok_has_olc_program = yes
		lok_has_offworld_settlement = yes
		has_country_flag = lok_olc_initialized
	}''',
         enabled='''OR = {
		lok_can_root_start_colony = yes
		lok_is_colonized_by_root = yes
	}''',
         click='''if = {
		limit = { NOT = { lok_is_colonized_by_root = yes } }
		lok_olc_start_colony = yes
		ROOT = { lok_olc_tick = yes }
	}''',
         right_click='''if = {
		limit = { lok_is_colonized_by_root = yes }
		lok_olc_abandon_colony = yes
		ROOT = { lok_olc_tick = yes }
	}'''),
    dict(id='upgrade_colony', sprite='GFX_lok_state_actions_upgrade_colony', frame='THIS.lok_colony_upgrade_status',
         tooltip='lok_state_actions_upgrade_colony_button_tooltip',
         visible='''is_owned_by = ROOT
	lok_is_space_colony = yes
	ROOT = {
		lok_has_olc_program = yes
		has_country_flag = lok_olc_initialized
	}''',
         enabled='''OR = {
		lok_can_root_upgrade_colony = yes
		has_state_flag = lok_colony_upgrading
	}''',
         click='''if = {
		limit = { NOT = { has_state_flag = lok_colony_upgrading } }
		lok_olc_start_upgrade = yes
		ROOT = { lok_olc_tick = yes }
	}''',
         right_click='''if = {
		limit = { has_state_flag = lok_colony_upgrading }
		lok_olc_stop_upgrade = yes
		ROOT = { lok_olc_tick = yes }
	}'''),
    # Orbitally Transport Troops: logic in common/scripted_effects/lok_ott_effects.txt and
    # common/scripted_triggers/lok_ott_triggers.txt (select source, pick destination, cancel).
    dict(id='orbital_transport', sprite='GFX_lok_state_actions_orbital_transport',
         frame='THIS.lok_ott_button_@ROOT',
         tooltip='lok_state_actions_orbital_transport_button_tooltip',
         visible='lok_ott_action_visible = yes',
         enabled='lok_ott_action_enabled = yes',
         click='lok_ott_action_click = yes'),
    dict(id='estate', sprite='GFX_lok_state_actions_integration', frame='1',
         tooltip='CKG_state_estate_action_tt',
         visible='CKG_estate_action_visible = yes',
         enabled='CKG_estate_action_enabled = yes',
         click='CKG_state_estate_click = yes'),
]

# owner: who must own the state (ROOT, AAA, FREE = unclaimed space, None = anyone).
# space: True / False if the action needs or excludes space states. always: visible whenever the
# owner fits. guard: cheap trigger checked before the count, for actions whose own check is costly.
WHEN = {
    'recolonize': dict(owner='AAA', always=True),
    'stimulus': dict(owner='ROOT', always=True),
    'integration': dict(owner='ROOT'),
    'reconstruction': dict(owner='ROOT', always=True),
    'colonize': dict(owner='FREE', space=True),
    'upgrade_colony': dict(owner='ROOT', space=True),
    'orbital_transport': dict(owner=None, guard='ROOT = { lok_has_olc_program = yes }'),
    'estate': dict(owner='ROOT', space=False),
}

def slots(i):
    """Reachable slots of action i, the count that is certain, and the earlier actions to count."""
    me = WHEN[ACTIONS[i]['id']]
    earlier = [b['id'] for b in ACTIONS[:i]]
    def fits(b, owner):
        w = WHEN[b]
        return w['owner'] in (None, owner) and {me.get('space'), w.get('space')} != {True, False}
    if me['owner']:
        met = [b for b in earlier if fits(b, me['owner'])]
        base = sum(bool(WHEN[b].get('always')) for b in met)
        return range(base, len(met) + 1), base, [b for b in met if not WHEN[b].get('always')]
    reach = {0}
    for owner in ('ROOT', 'AAA', 'FREE'):
        met = [b for b in earlier if fits(b, owner)]
        reach |= set(range(sum(bool(WHEN[b].get('always')) for b in met), len(met) + 1))
    return sorted(reach), 0, earlier

def count_lines(need, names):
    """Exactly `need` of the named actions are visible."""
    if not names:
        return []
    each = ['lok_state_action_%s_visible = yes' % b for b in names]
    if len(names) == 1:
        return each if need else [each[0].replace('= yes', '= no')]
    out = []
    if need:
        out += ['count_triggers = {', '\tamount = %d' % need] + ['\t' + e for e in each] + ['}']
    if need < len(names):
        out += ['NOT = {', '\tcount_triggers = {', '\t\tamount = %d' % (need + 1)] + ['\t\t' + e for e in each] + ['\t}', '}']
    return out

def indent(block, n):
    return '\n'.join(('\t' * n + l) if l.strip() else l for l in block.split('\n'))

# ------------------------------------------------------------------ triggers
trig = ['# State actions toolbar: availability per action (generated by',
        '# agent_configuration/memory/plans/olc-space-logistics/gen_state_actions.py).',
        '# Scope: the selected state. ROOT: the player.', '']
for a in ACTIONS:
    trig += ['lok_state_action_%s_visible = {' % a['id'], '\t' + a['visible'], '}', '',
             'lok_state_action_%s_enabled = {' % a['id'], '\t' + a['enabled'], '}', '']

# ------------------------------------------------------------------ effects
eff = ['# State actions toolbar: click effects per action (generated by',
       '# agent_configuration/memory/plans/olc-space-logistics/gen_state_actions.py).',
       '# Scope: the selected state. ROOT: the player.', '']
for a in ACTIONS:
    eff += ['lok_state_action_%s_click = {' % a['id'], '\t' + a['click'], '}', '']
    if a.get('right_click'):
        eff += ['lok_state_action_%s_right_click = {' % a['id'], '\t' + a['right_click'], '}', '']

# ------------------------------------------------------------------ gui
gui = ['guiTypes = {',
       '\t# State actions toolbar (generated by agent_configuration/memory/plans/olc-space-logistics/',
       '\t# gen_state_actions.py). Each action has one copy per slot it can occupy; only the copy',
       '\t# for its current slot is visible, so available actions stack in order without gaps.',
       '\t# Move the whole toolbar with the window position; change SLOT_DY in the generator for spacing.',
       '\tcontainerWindowType = {',
       '\t\tname = "lok_state_actions_window"',
       '\t\tposition = { x = 463 y = 10 }',
       '\t\tclipping = no', '']
names = []
for i, a in enumerate(ACTIONS):
    for j in slots(i)[0]:
        n = 'lok_state_actions_%s_button_s%d' % (a['id'], j)
        names.append((a, j, n))
        gui += ['\t\tbuttonType = {',
                '\t\t\tname = "%s"' % n,
                '\t\t\tposition = { x = 0 y = %d }' % (SLOT_DY * j),
                '\t\t\tquadTextureSprite = "%s"' % a['sprite'],
                '\t\t\tOrientation = "CENTER"',
                '\t\t\tclicksound = click_close',
                '\t\t\tpdx_tooltip = "%s"' % a['tooltip'],
                '\t\t}', '']
gui += ['\t\t# Retired actions kept for reference:',
        '\t\t# clean_radiation (GFX_lok_state_actions_clean_radiation), bring_minority',
        '\t\t# (GFX_lok_state_actions_bring_minority), AUR_repression (GFX_lok_state_actions_AUR_repression).',
        '\t\t# To bring one back, add it to ACTIONS in the generator.',
        '\t}', '}', '']

# ------------------------------------------------------------------ scripted gui block
sg = ['\tlok_state_actions = {',
      '\t\t# Generated by agent_configuration/memory/plans/olc-space-logistics/gen_state_actions.py.',
      '\t\t# Action logic lives in common/scripted_triggers/lok_state_actions_triggers.txt and',
      '\t\t# common/scripted_effects/lok_state_actions_effects.txt.',
      '\t\tcontext_type = selected_state_context',
      '\t\twindow_name = "lok_state_actions_window"',
      '\t\tparent_window_token = selected_state_view', '',
      '\t\tai_enabled = { always = no }', '',
      '\t\teffects = {']
for a, j, n in names:
    sg += ['\t\t\t%s_click = { lok_state_action_%s_click = yes }' % (n, a['id'])]
    if a.get('right_click'):
        sg += ['\t\t\t%s_right_click = { lok_state_action_%s_right_click = yes }' % (n, a['id'])]
sg += ['\t\t}', '', '\t\tproperties = {']
for a, j, n in names:
    sg += ['\t\t\t%s = { frame = %s }' % (n, a['frame'])]
sg += ['\t\t}', '', '\t\ttriggers = {']
for i, a in enumerate(ACTIONS):
    reach, base, counted = slots(i)
    for j in reach:
        n = 'lok_state_actions_%s_button_s%d' % (a['id'], j)
        own = ['lok_state_action_%s_visible = yes' % a['id']]
        guard = WHEN[a['id']].get('guard')
        count = count_lines(j - base, counted)
        body = [guard] + count + own if guard else own + count
        sg += ['\t\t\t%s_visible = {' % n] + ['\t\t\t\t' + l for l in body] + ['\t\t\t}']
        sg += ['\t\t\t%s_click_enabled = { lok_state_action_%s_enabled = yes }' % (n, a['id'])]
sg += ['\t\t}', '\t}']

def write(path, lines):
    open(path, 'w', encoding='utf-8', newline='\r\n').write('\n'.join(lines) + ('\n' if lines[-1] != '' else ''))

write('common/scripted_triggers/lok_state_actions_triggers.txt', trig)
write('common/scripted_effects/lok_state_actions_effects.txt', eff)
write('interface/LOK_ui_state_actions.gui', gui)

# Replace the lok_state_actions block in lok_state_view_stuff.txt (brace matched).
p = 'common/scripted_guis/lok_state_view_stuff.txt'
raw = open(p, 'rb').read().decode('utf-8')
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')
m = re.search(r'^\tlok_state_actions = \{', t, re.M)
depth = 0; k = t.index('{', m.start())
while True:
    ch = t[k]
    if ch == '#':
        k = t.index('\n', k); continue
    if ch == '{': depth += 1
    elif ch == '}':
        depth -= 1
        if depth == 0: break
    k += 1
t = t[:m.start()] + '\n'.join(sg) + t[k + 1:]
if crlf:
    t = t.replace('\n', '\r\n')
open(p, 'wb').write(t.encode('utf-8'))
print('state actions:', len(ACTIONS), 'actions,', len(names), 'button copies')
