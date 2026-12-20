"""Generates common/scripted_guis/lok_olc_guis.txt. Usage: python gen_guis.py <out>"""
import sys
CATS = ['spy', 'gps', 'relay', 'colony', 'upgrade']
SATS = ['spy', 'gps', 'relay']
o = []
w = o.append

w('''# Orbital Logistics Capacity (OLC) GUIs. Layout: interface/lok_olc.gui
# Logic: common/scripted_effects/lok_olc_effects.txt. The AI never uses these GUIs; it plans in
# lok_olc_ai during its weekly update.
scripted_gui = {
	# Bottom-right button that opens and closes the panel.
	lok_olc_toggle = {
		context_type = player_context
		window_name = "lok_olc_toggle_window"
		dirty = lok_olc_gui_dirty

		visible = {
			lok_has_olc_program = yes
		}

		ai_enabled = { always = no }

		effects = {
			lok_olc_toggle_button_click = {
				if = {
					limit = { has_country_flag = lok_olc_panel_open }
					clr_country_flag = lok_olc_panel_open
				}
				else = {
					set_country_flag = lok_olc_panel_open
					lok_olc_tick = yes
				}
			}
		}
	}

	lok_olc_panel = {
		context_type = player_context
		window_name = "lok_olc_panel_window"
		dirty = lok_olc_gui_dirty

		visible = {
			has_country_flag = lok_olc_panel_open
			has_country_flag = lok_olc_initialized
			lok_has_olc_program = yes
		}

		ai_enabled = { always = no }

		dynamic_lists = {
			lok_olc_colony_list = {
				array = lok_colony_targets
				change_scope = yes
				entry_container = "lok_olc_colony_entry"
			}
			lok_olc_upgrade_list = {
				array = lok_colony_upgrades
				change_scope = yes
				entry_container = "lok_olc_upgrade_entry"
			}
		}

		properties = {
			lok_olc_civ_bar = { frame = lok_olc_civ_frame }
			lok_olc_mil_bar = { frame = lok_olc_mil_frame }
''')
for s in SATS:
    w('\t\t\tlok_olc_sat_%s_bar = { frame = lok_sat_frame_%s }\n' % (s, s))
for c in CATS:
    w('\t\t\tlok_olc_pie_%s = { frame = lok_olc_pie_frame_%s }\n' % (c, c))
w('''			# Dynamic list entries: scope is the state, ROOT is the player.
			lok_olc_colony_entry_bar = { frame = lok_colony_frame_@ROOT }
			lok_olc_upgrade_entry_bar = { frame = lok_colony_upgrade_frame }
		}

		effects = {
			lok_olc_close_button_click = {
				clr_country_flag = lok_olc_panel_open
			}
''')
for k in ['civ', 'mil']:
    for btn, d in [('minus', '-1'), ('plus', '1')]:
        for suffix, large in [('click', '0'), ('shift_click', '1')]:
            w('''			lok_olc_%(k)s_%(btn)s_%(suffix)s = {
				set_temp_variable = { t_dir = %(d)s }
				set_temp_variable = { t_large = %(large)s }
				lok_olc_gui_%(k)s_share_change = yes
			}
''' % dict(k=k, btn=btn, suffix=suffix, d=d, large=large))
for c in CATS:
    w('''			lok_olc_w_%(c)s_minus_click = {
				set_temp_variable = { t_dir = -1 }
				lok_olc_gui_weight_change_%(c)s = yes
			}
			lok_olc_w_%(c)s_minus_shift_click = {
				set_temp_variable = { t_dir = lok_olc_weight_max }
				multiply_temp_variable = { t_dir = -1 }
				lok_olc_gui_weight_change_%(c)s = yes
			}
			lok_olc_w_%(c)s_plus_click = {
				set_temp_variable = { t_dir = 1 }
				lok_olc_gui_weight_change_%(c)s = yes
			}
			lok_olc_w_%(c)s_plus_shift_click = {
				set_temp_variable = { t_dir = lok_olc_weight_max }
				lok_olc_gui_weight_change_%(c)s = yes
			}
''' % dict(c=c))
for s in SATS:
    w('''			lok_olc_sat_%(s)s_start_click = {
				lok_olc_start_satellite_%(s)s = yes
				lok_olc_tick = yes
			}
			lok_olc_sat_%(s)s_cancel_click = {
				lok_olc_cancel_satellite_%(s)s = yes
				lok_olc_tick = yes
			}
''' % dict(s=s))
w('''			# Dynamic list entries: scope is the state, ROOT is the player.
			lok_olc_colony_entry_abandon_click = {
				lok_olc_abandon_colony = yes
				ROOT = { lok_olc_tick = yes }
			}
			lok_olc_upgrade_entry_stop_click = {
				if = {
					limit = { has_state_flag = lok_colony_upgrading }
					lok_olc_stop_upgrade = yes
				}
				ROOT = { lok_olc_tick = yes }
			}
		}

		triggers = {
			lok_olc_reason_full_visible = {
				NOT = { has_country_flag = lok_olc_limited_projects }
			}
			lok_olc_reason_projects_visible = {
				has_country_flag = lok_olc_limited_projects
			}
			lok_olc_colonizing_empty_visible = {
				check_variable = { lok_colony_targets^num = 0 }
			}
			lok_olc_upgrading_empty_visible = {
				check_variable = { lok_colony_upgrades^num = 0 }
			}
''')
for s in SATS:
    w('''			lok_olc_sat_%(s)s_start_visible = {
				NOT = { has_country_flag = lok_sat_active_%(s)s }
			}
			lok_olc_sat_%(s)s_start_click_enabled = {
				lok_can_start_%(s)s_satellite = yes
			}
			lok_olc_sat_%(s)s_cancel_visible = {
				has_country_flag = lok_sat_active_%(s)s
			}
			lok_olc_sat_%(s)s_bar_visible = {
				OR = {
					has_country_flag = lok_sat_active_%(s)s
					check_variable = { lok_sat_progress_%(s)s > 0 }
				}
			}
			lok_olc_sat_%(s)s_text_next_visible = {
				NOT = { has_country_flag = lok_sat_active_%(s)s }
				check_variable = { lok_sat_level_%(s)s < lok_olc_satellite_max_level }
				NOT = { check_variable = { lok_sat_progress_%(s)s > 0 } }
			}
			lok_olc_sat_%(s)s_text_paused_visible = {
				NOT = { has_country_flag = lok_sat_active_%(s)s }
				check_variable = { lok_sat_progress_%(s)s > 0 }
			}
			lok_olc_sat_%(s)s_text_max_visible = {
				NOT = { has_country_flag = lok_sat_active_%(s)s }
				NOT = { check_variable = { lok_sat_level_%(s)s < lok_olc_satellite_max_level } }
			}
			lok_olc_sat_%(s)s_text_active_visible = {
				has_country_flag = lok_sat_active_%(s)s
				check_variable = { lok_sat_rate_%(s)s > 0 }
			}
			lok_olc_sat_%(s)s_text_waiting_visible = {
				has_country_flag = lok_sat_active_%(s)s
				NOT = { check_variable = { lok_sat_rate_%(s)s > 0 } }
			}
''' % dict(s=s))
w('''			# Dynamic list entries: scope is the state, ROOT is the player.
			lok_olc_colony_entry_text_active_visible = {
				check_variable = { lok_colony_rate_@ROOT > 0 }
			}
			lok_olc_colony_entry_text_waiting_visible = {
				NOT = { check_variable = { lok_colony_rate_@ROOT > 0 } }
			}
			lok_olc_upgrade_entry_text_active_visible = {
				check_variable = { lok_colony_upgrade_rate > 0 }
			}
			lok_olc_upgrade_entry_text_waiting_visible = {
				NOT = { check_variable = { lok_colony_upgrade_rate > 0 } }
			}
''')
w('''		}
	}
}
''')
open(sys.argv[1], 'w', encoding='utf-8', newline='\n').write(''.join(o))
