"""Generates common/scripted_effects/lok_olc_effects.txt. Usage: python gen_effects.py <out>"""
import sys
SATS = ['spy', 'gps', 'relay']
CATS = ['spy', 'gps', 'relay', 'colony', 'upgrade']
SAT_EVENT = {'spy': 3, 'gps': 4, 'relay': 5}
SAT_EFFECTS = {
    'spy': [('lok_sat_spy_intel', 'c_spy_intel'), ('lok_sat_spy_network', 'c_spy_network'),
            ('lok_sat_spy_operation', 'c_spy_operation')],
    'gps': [('lok_sat_gps_planning', 'c_gps_planning'), ('lok_sat_gps_speed', 'c_gps_speed')],
    'relay': [('lok_sat_relay_coordination', 'c_relay_coordination'),
              ('lok_sat_relay_initiative', 'c_relay_initiative')],
}
out = []
w = out.append

def each(template, items, key):
    for it in items:
        w(template.replace('%' + key + '%', it))

w('''# Orbital Logistics Capacity (OLC)
# Plan, values and decisions: modding_documentation/agent_memory/plans/olc-space-logistics.md
# Tuning: common/script_constants/lok_olc_constants.txt
# The three satellite types share identical logic, written out once per type.
#
# Calling convention: every country effect here expects the country in scope AND as ROOT,
# because per-country data on states uses ROOT-targeted names (lok_colony_progress_@ROOT).
# State effects expect the state in scope and the acting country as ROOT.
#
# Country variables
#   settings  : lok_olc_civ_share, lok_olc_mil_share (0..100), lok_olc_w_<category> (0..10)
#   readouts  : lok_olc_civ_pool, lok_olc_mil_pool, lok_olc_civ_alloc, lok_olc_mil_alloc,
#               lok_olc_theoretical, lok_olc_used,
#               lok_olc_rate_<category>, lok_olc_civs_in_use, lok_olc_mils_in_use,
#               lok_olc_mil_donation (negative), lok_olc_colony_cost_normal/_adjacent
#   satellites: lok_sat_level_<t>, lok_sat_progress_<t>, lok_sat_cost_<t>, lok_sat_rate_<t>,
#               lok_sat_eta_<t>, lok_sat_frame_<t>; flag lok_sat_active_<t>
#   arrays    : lok_colony_targets (states being colonised), lok_colony_upgrades (colonies
#               being upgraded), lok_colonies (owned colonies, rebuilt every update),
#               lok_olc_work_a / lok_olc_work_b (scratch, cleared before each use)
# State variables
#   space_colony_level
#   per colonising country: lok_colony_progress_@TAG, lok_colony_cost_@TAG,
#     lok_colony_demand_@TAG, lok_colony_rate_@TAG, lok_colony_eta_@TAG,
#     lok_colony_frame_@TAG, lok_colony_status_@TAG (2 while active); flag lok_colonizing_@TAG;
#     array lok_colonizers
#   race summary for the AI: lok_colony_best_eta, scope variable lok_colony_leader
#   upgrades: lok_colony_upgrade_progress, _cost, _demand, _rate, _eta, _frame, _status,
#     lok_colony_next_upgrade_cost; flag lok_colony_upgrading

# Loads tuning constants into temporary variables (c_*) for this effect chain.
lok_olc_load_constants = {
	set_temp_variable = { c_civ_rate = constant:lok_olc.civ_rate }
	set_temp_variable = { c_mil_rate = constant:lok_olc.mil_rate }
	set_temp_variable = { c_civ_add_back = constant:lok_olc.civ_pool_add_back }
	set_temp_variable = { c_mil_add_back = constant:lok_olc.mil_pool_add_back }
	set_temp_variable = { c_share_max = constant:lok_olc.share_max }
	set_temp_variable = { c_days_per_week = constant:lok_olc.days_per_week }
	set_temp_variable = { c_finish_window = constant:lok_olc.finish_window_days }
	set_temp_variable = { c_min_weeks_satellite = constant:lok_olc.min_weeks_satellite }
	set_temp_variable = { c_min_weeks_colony = constant:lok_olc.min_weeks_colony }
	set_temp_variable = { c_min_weeks_upgrade = constant:lok_olc.min_weeks_upgrade }
	set_temp_variable = { c_colony_cost = constant:lok_olc.colony_cost }
	set_temp_variable = { c_adjacent_discount = constant:lok_olc.adjacent_colony_discount }
	set_temp_variable = { c_upgrade_cost_base = constant:lok_olc.upgrade_cost_base }
	set_temp_variable = { c_upgrade_cost_step = constant:lok_olc.upgrade_cost_step }
	set_temp_variable = { c_colony_manpower = constant:lok_olc.colony_manpower }
	set_temp_variable = { c_upgrade_manpower = constant:lok_olc.upgrade_manpower }
	set_temp_variable = { c_colony_slots = constant:lok_olc.colony_slots }
	set_temp_variable = { c_upgrade_slots = constant:lok_olc.upgrade_slots }
	set_temp_variable = { c_sat_cost_base = constant:lok_olc.satellite_cost_base }
	set_temp_variable = { c_sat_cost_linear = constant:lok_olc.satellite_cost_linear }
	set_temp_variable = { c_sat_cost_quadratic = constant:lok_olc.satellite_cost_quadratic }
	set_temp_variable = { c_spy_intel = constant:lok_olc.spy_intel_per_level }
	set_temp_variable = { c_spy_network = constant:lok_olc.spy_network_per_level }
	set_temp_variable = { c_spy_operation = constant:lok_olc.spy_operation_per_level }
	set_temp_variable = { c_gps_planning = constant:lok_olc.gps_planning_per_level }
	set_temp_variable = { c_gps_speed = constant:lok_olc.gps_speed_per_level }
	set_temp_variable = { c_relay_coordination = constant:lok_olc.relay_coordination_per_level }
	set_temp_variable = { c_relay_initiative = constant:lok_olc.relay_initiative_per_level }
	set_temp_variable = { c_progress_frames = constant:lok_olc.progress_frames }
	set_temp_variable = { c_never = 999999 }
	set_temp_variable = { c_completion_tolerance = constant:lok_olc.completion_tolerance }
	set_temp_variable = { c_pie_frames = constant:lok_olc.pie_frames }
	set_temp_variable = { c_share_step = constant:lok_olc.share_step }
	set_temp_variable = { c_share_step_large = constant:lok_olc.share_step_large }
}

# COUNTRY. Idempotent set-up, safe to call repeatedly.
lok_olc_init_country = {
	if = {
		limit = { NOT = { has_country_flag = lok_olc_initialized } }
		set_country_flag = lok_olc_initialized
		set_variable = { lok_olc_civ_share = 0 }
		set_variable = { lok_olc_mil_share = 0 }
''')
each('\t\tset_variable = { lok_olc_w_%c% = constant:lok_olc.weight_default }\n', CATS, 'c')
each('\t\tset_variable = { lok_sat_level_%s% = 0 }\n', SATS, 's')
w('''		set_variable = { lok_olc_last_day = global.num_days }
		add_dynamic_modifier = { modifier = lok_olc_factory_draw }
		add_dynamic_modifier = { modifier = lok_spy_satellites }
		add_dynamic_modifier = { modifier = lok_gps_satellites }
		add_dynamic_modifier = { modifier = lok_relay_satellites }
	}
	# Limits mirrored into variables so triggers and the GUI can read them.
	set_variable = { lok_olc_max_parallel_colonies = constant:lok_olc.max_parallel_colonies }
	set_variable = { lok_olc_colony_max_level = constant:lok_olc.colony_max_level }
	set_variable = { lok_olc_satellite_max_level = constant:lok_olc.satellite_max_level }
	set_variable = { lok_olc_weight_max = constant:lok_olc.weight_max }
	set_variable = { lok_olc_share_max = constant:lok_olc.share_max }
	set_variable = { lok_olc_share_step = constant:lok_olc.share_step }
	set_variable = { lok_olc_share_step_large = constant:lok_olc.share_step_large }
	set_variable = { lok_olc_upgrade_slots = constant:lok_olc.upgrade_slots }
	set_variable = { lok_olc_upgrade_manpower = constant:lok_olc.upgrade_manpower }
	set_variable = { lok_olc_adjacent_discount = constant:lok_olc.adjacent_colony_discount }
	lok_olc_refresh_bonuses = yes
}

# COUNTRY. Recomputes project and focus bonuses from what has been completed (idempotent).
lok_olc_refresh_bonuses = {
	set_variable = { lok_olc_bonus_per_civ = 0 }
	set_variable = { lok_olc_bonus_per_mil = 0 }
	set_variable = { lok_olc_bonus_mils_factor = 0 }
	if = {
		limit = { is_special_project_completed = sp:sp_lok_reusable_rocketry }
		set_temp_variable = { t_bonus = constant:lok_olc.reusable_per_civ }
		add_to_variable = { lok_olc_bonus_per_civ = t_bonus }
		set_temp_variable = { t_bonus = constant:lok_olc.reusable_per_mil }
		add_to_variable = { lok_olc_bonus_per_mil = t_bonus }
	}
	if = {
		limit = { is_special_project_completed = sp:sp_lok_atomic_rocketry }
		set_temp_variable = { t_bonus = constant:lok_olc.atomic_per_civ }
		add_to_variable = { lok_olc_bonus_per_civ = t_bonus }
		set_temp_variable = { t_bonus = constant:lok_olc.atomic_per_mil }
		add_to_variable = { lok_olc_bonus_per_mil = t_bonus }
	}
	if = {
		limit = { has_country_flag = lok_olc_aur_mil_bonus }
		set_temp_variable = { t_bonus = constant:lok_olc.aur_mils_factor }
		add_to_variable = { lok_olc_bonus_mils_factor = t_bonus }
	}
	add_dynamic_modifier = { modifier = lok_olc_program_bonuses }
	force_update_dynamic_modifier = yes
}

# COUNTRY (ROOT = this country). The whole update; also run after every GUI change.
lok_olc_tick = {
	lok_olc_init_country = yes
	lok_olc_load_constants = yes
	lok_olc_accrue = yes
	lok_olc_resolve = yes
	if = {
		limit = { is_ai = yes }
		lok_olc_ai = yes
	}
	lok_olc_plan = yes
	lok_olc_apply = yes
	set_variable = { lok_olc_last_day = global.num_days }
	add_to_variable = { lok_olc_gui_dirty = 1 }
}

# COUNTRY. Credits each project with its stored rate for the days since the last update.
lok_olc_accrue = {
	set_temp_variable = { t_days = global.num_days }
	subtract_from_temp_variable = { t_days = lok_olc_last_day }
	if = {
		limit = { check_variable = { t_days > 0 } }
		set_temp_variable = { t_weeks = t_days }
		divide_temp_variable = { t_weeks = c_days_per_week }
''')
each('''		if = {
			limit = { has_country_flag = lok_sat_active_%s% }
			set_temp_variable = { t_gain = lok_sat_rate_%s% }
			multiply_temp_variable = { t_gain = t_weeks }
			add_to_variable = { lok_sat_progress_%s% = t_gain }
		}
''', SATS, 's')
w('''		for_each_scope_loop = {
			array = lok_colony_targets
			break = t_break_accrue_colony
			set_temp_variable = { t_gain = lok_colony_rate_@ROOT }
			multiply_temp_variable = { t_gain = t_weeks }
			add_to_variable = { lok_colony_progress_@ROOT = t_gain }
		}
		for_each_scope_loop = {
			array = lok_colony_upgrades
			break = t_break_accrue_upgrade
			set_temp_variable = { t_gain = lok_colony_upgrade_rate }
			multiply_temp_variable = { t_gain = t_weeks }
			add_to_variable = { lok_colony_upgrade_progress = t_gain }
		}
	}
}

# COUNTRY. Completes finished projects and drops ones that became impossible.
lok_olc_resolve = {
''')
each('''	if = {
		limit = { has_country_flag = lok_sat_active_%s% }
		set_temp_variable = { t_have = lok_sat_progress_%s% }
		add_to_temp_variable = { t_have = c_completion_tolerance }
		if = {
			limit = { check_variable = { var = t_have value = lok_sat_cost_%s% compare = greater_than_or_equals } }
			lok_olc_complete_satellite_%s% = yes
		}
	}
''', SATS, 's')
w('''
	# Colonies: work_a = finished, work_b = no longer possible.
	clear_array = lok_olc_work_a
	clear_array = lok_olc_work_b
	for_each_scope_loop = {
		array = lok_colony_targets
		break = t_break_resolve_colony
		if = {
			limit = { NOT = { lok_is_free_space_state = yes } }
			ROOT = { add_to_array = { array = lok_olc_work_b value = PREV } }
		}
		else = {
			set_temp_variable = { t_have = lok_colony_progress_@ROOT }
			add_to_temp_variable = { t_have = c_completion_tolerance }
			if = {
				limit = { check_variable = { var = t_have value = lok_colony_cost_@ROOT compare = greater_than_or_equals } }
				ROOT = { add_to_array = { array = lok_olc_work_a value = PREV } }
			}
		}
	}
	for_each_scope_loop = {
		array = lok_olc_work_a
		break = t_break_done_colony
		# Another country may have finished the same state earlier today.
		if = {
			limit = { lok_is_free_space_state = yes }
			lok_olc_complete_colony = yes
		}
		else = {
			lok_olc_drop_colony_target = yes
		}
	}
	for_each_scope_loop = {
		array = lok_olc_work_b
		break = t_break_drop_colony
		lok_olc_drop_colony_target = yes
	}

	# Upgrades: work_a = finished, work_b = no longer possible.
	clear_array = lok_olc_work_a
	clear_array = lok_olc_work_b
	for_each_scope_loop = {
		array = lok_colony_upgrades
		break = t_break_resolve_upgrade
		if = {
			limit = { NOT = { lok_is_root_upgradable_colony = yes } }
			ROOT = { add_to_array = { array = lok_olc_work_b value = PREV } }
		}
		else = {
			set_temp_variable = { t_have = lok_colony_upgrade_progress }
			add_to_temp_variable = { t_have = c_completion_tolerance }
			if = {
				limit = { check_variable = { var = t_have value = lok_colony_upgrade_cost compare = greater_than_or_equals } }
				ROOT = { add_to_array = { array = lok_olc_work_a value = PREV } }
			}
		}
	}
	for_each_scope_loop = {
		array = lok_olc_work_a
		break = t_break_done_upgrade
		lok_olc_complete_upgrade = yes
	}
	for_each_scope_loop = {
		array = lok_olc_work_b
		break = t_break_drop_upgrade
		lok_olc_stop_upgrade = yes
	}
	clear_array = lok_olc_work_a
	clear_array = lok_olc_work_b

	# Owned colonies, for the AI and the GUI, with the cost of their next upgrade.
	clear_array = lok_colonies
	every_owned_state = {
		limit = { lok_is_space_colony = yes }
		ROOT = { add_to_array = { array = lok_colonies value = PREV } }
		lok_olc_compute_upgrade_cost = yes
		set_variable = { lok_colony_next_upgrade_cost = t_cost }
	}
}

# STATE (ROOT = owner). Output t_cost: cost of this colony's next upgrade.
# Cost = (base + step * current level) * (1 + upgrade cost modifier).
lok_olc_compute_upgrade_cost = {
	ROOT = { set_temp_variable = { t_cost_factor = modifier@lok_colony_upgrade_cost_factor } }
	add_to_temp_variable = { t_cost_factor = 1 }
	clamp_temp_variable = { var = t_cost_factor min = 0 }
	set_temp_variable = { t_cost = space_colony_level }
	multiply_temp_variable = { t_cost = c_upgrade_cost_step }
	add_to_temp_variable = { t_cost = c_upgrade_cost_base }
	multiply_temp_variable = { t_cost = t_cost_factor }
	round_temp_variable = t_cost
	clamp_temp_variable = { var = t_cost min = 1 }
}

# STATE (ROOT = colonising country). Output t_cost: cost to colonise this state now.
# Cost = base * (1 + establishment cost modifier), minus the discount next to ROOT's colonies.
lok_olc_compute_colony_cost = {
	ROOT = { set_temp_variable = { t_cost_factor = modifier@lok_colony_establish_cost_factor } }
	add_to_temp_variable = { t_cost_factor = 1 }
	clamp_temp_variable = { var = t_cost_factor min = 0 }
	set_temp_variable = { t_cost = c_colony_cost }
	multiply_temp_variable = { t_cost = t_cost_factor }
	if = {
		limit = { lok_is_next_to_root_colony = yes }
		set_temp_variable = { t_discount = 1 }
		subtract_from_temp_variable = { t_discount = c_adjacent_discount }
		multiply_temp_variable = { t_cost = t_discount }
	}
	round_temp_variable = t_cost
	clamp_temp_variable = { var = t_cost min = 1 }
}

# COUNTRY. Output t_cost: cost of the next level of satellite type t_level (current level).
# Cost of level n = base + linear * (n - 1) + quadratic * (n - 1) * (n - 2).
lok_olc_compute_satellite_cost = {
	set_temp_variable = { t_level_minus = t_level }
	subtract_from_temp_variable = { t_level_minus = 1 }
	set_temp_variable = { t_cost = t_level }
	multiply_temp_variable = { t_cost = c_sat_cost_linear }
	set_temp_variable = { t_quad = t_level }
	multiply_temp_variable = { t_quad = t_level_minus }
	multiply_temp_variable = { t_quad = c_sat_cost_quadratic }
	add_to_temp_variable = { t_cost = t_quad }
	add_to_temp_variable = { t_cost = c_sat_cost_base }
}
''')
for s in SATS:
    w('''
# COUNTRY. Starts (or resumes) the next %(s)s satellite level. Progress from a paused level is kept.
lok_olc_start_satellite_%(s)s = {
	if = {
		limit = { lok_can_start_%(s)s_satellite = yes }
		lok_olc_load_constants = yes
		set_temp_variable = { t_level = lok_sat_level_%(s)s }
		lok_olc_compute_satellite_cost = yes
		set_variable = { lok_sat_cost_%(s)s = t_cost }
		set_variable = { lok_sat_rate_%(s)s = 0 }
		set_country_flag = lok_sat_active_%(s)s
	}
}

# COUNTRY. Pauses the %(s)s satellite level in progress; its progress is kept.
lok_olc_cancel_satellite_%(s)s = {
	clr_country_flag = lok_sat_active_%(s)s
	set_variable = { lok_sat_rate_%(s)s = 0 }
}

lok_olc_complete_satellite_%(s)s = {
	clr_country_flag = lok_sat_active_%(s)s
	add_to_variable = { lok_sat_level_%(s)s = 1 }
	set_variable = { lok_sat_progress_%(s)s = 0 }
	set_variable = { lok_sat_rate_%(s)s = 0 }
	if = {
		limit = { is_ai = no }
		country_event = { id = lok_olc.%(e)d }
	}
}
''' % {'s': s, 'e': SAT_EVENT[s]})
w('''
# STATE (ROOT = colonising country). Starts colonising this state; its cost is fixed now.
lok_olc_start_colony = {
	if = {
		limit = { lok_can_root_start_colony = yes }
		lok_olc_load_constants = yes
		lok_olc_compute_colony_cost = yes
		set_state_flag = lok_colonizing_@ROOT
		add_to_array = { array = lok_colonizers value = ROOT }
		ROOT = { add_to_array = { array = lok_colony_targets value = PREV } }
		set_variable = { lok_colony_cost_@ROOT = t_cost }
		set_variable = { lok_colony_progress_@ROOT = 0 }
		set_variable = { lok_colony_rate_@ROOT = 0 }
		set_variable = { lok_colony_frame_@ROOT = 1 }
		# State action button frame: 2 = in progress.
		set_variable = { lok_colony_status_@ROOT = 2 }
	}
}

# STATE (ROOT = colonising country). Abandons colonisation; progress is lost.
lok_olc_abandon_colony = {
	if = {
		limit = { lok_is_colonized_by_root = yes }
		lok_olc_clear_colony_target = yes
	}
}

# STATE (ROOT = colonising country). Removes ROOT's colonisation data from this state.
lok_olc_clear_colony_target = {
	clr_state_flag = lok_colonizing_@ROOT
	remove_from_array = { array = lok_colonizers value = ROOT }
	ROOT = { remove_from_array = { array = lok_colony_targets value = PREV } }
	clear_variable = lok_colony_progress_@ROOT
	clear_variable = lok_colony_cost_@ROOT
	clear_variable = lok_colony_demand_@ROOT
	clear_variable = lok_colony_rate_@ROOT
	clear_variable = lok_colony_eta_@ROOT
	clear_variable = lok_colony_frame_@ROOT
	clear_variable = lok_colony_status_@ROOT
	if = {
		limit = { has_variable = lok_colony_leader }
		if = {
			limit = { var:lok_colony_leader = { tag = ROOT } }
			clear_variable = lok_colony_leader
			clear_variable = lok_colony_best_eta
		}
	}
}

# STATE (ROOT = colonising country). The state can no longer be colonised by ROOT.
lok_olc_drop_colony_target = {
	lok_olc_clear_colony_target = yes
	if = {
		limit = {
			NOT = { is_owned_by = ROOT }
			ROOT = { is_ai = no }
		}
		save_event_target_as = lok_olc_event_state
		ROOT = { country_event = { id = lok_olc.2 } }
	}
}

# STATE (ROOT = colonising country). ROOT finished first and takes the state.
lok_olc_complete_colony = {
	lok_olc_clear_colony_target = yes
	# Other colonisers notice on their next update and drop the state.
	clear_array = lok_colonizers
	clear_variable = lok_colony_leader
	clear_variable = lok_colony_best_eta
	transfer_state_to = ROOT
	set_state_category = space
	colonize_space_state_culture_effect = yes
	add_core_of = ROOT
	add_manpower = c_colony_manpower
	meta_effect = {
		text = { add_extra_state_shared_building_slots = [SLOTS] }
		SLOTS = "[?c_colony_slots|0]"
	}
	add_building_construction = {
		type = infrastructure
		level = 1
		instant_build = yes
	}
	set_variable = { space_colony_level = 1 }
	if = {
		limit = { ROOT = { is_ai = no } }
		save_event_target_as = lok_olc_event_state
		ROOT = { country_event = { id = lok_olc.1 } }
	}
}

# STATE (ROOT = owner). Starts the next upgrade of this colony; its cost is fixed now.
lok_olc_start_upgrade = {
	if = {
		limit = { lok_can_root_upgrade_colony = yes }
		lok_olc_load_constants = yes
		lok_olc_compute_upgrade_cost = yes
		set_state_flag = lok_colony_upgrading
		ROOT = { add_to_array = { array = lok_colony_upgrades value = PREV } }
		set_variable = { lok_colony_upgrade_cost = t_cost }
		set_variable = { lok_colony_upgrade_progress = 0 }
		set_variable = { lok_colony_upgrade_rate = 0 }
		set_variable = { lok_colony_upgrade_frame = 1 }
		# State action button frame: 2 = in progress.
		set_variable = { lok_colony_upgrade_status = 2 }
	}
}

# STATE (ROOT = owner). Stops the upgrade in progress; its progress is lost.
lok_olc_stop_upgrade = {
	clr_state_flag = lok_colony_upgrading
	ROOT = { remove_from_array = { array = lok_colony_upgrades value = PREV } }
	clear_variable = lok_colony_upgrade_progress
	clear_variable = lok_colony_upgrade_cost
	clear_variable = lok_colony_upgrade_demand
	clear_variable = lok_colony_upgrade_rate
	clear_variable = lok_colony_upgrade_eta
	clear_variable = lok_colony_upgrade_frame
	clear_variable = lok_colony_upgrade_status
}

# STATE (ROOT = owner).
lok_olc_complete_upgrade = {
	lok_olc_stop_upgrade = yes
	add_to_variable = { space_colony_level = 1 }
	add_manpower = c_upgrade_manpower
	meta_effect = {
		text = { add_extra_state_shared_building_slots = [SLOTS] }
		SLOTS = "[?c_upgrade_slots|0]"
	}
}

# COUNTRY. Pools, theoretical OLC, demand, priority allocation and rates.
lok_olc_plan = {
	# Factory pools. Factories already drawn are added back so the share is of the real total.
	set_variable = { lok_olc_civ_pool = num_of_available_civilian_factories }
	set_temp_variable = { t_back = lok_olc_civs_in_use }
	multiply_temp_variable = { t_back = c_civ_add_back }
	add_to_variable = { lok_olc_civ_pool = t_back }
	clamp_variable = { var = lok_olc_civ_pool min = 0 }
	set_variable = { lok_olc_mil_pool = num_of_military_factories }
	set_temp_variable = { t_back = lok_olc_mils_in_use }
	multiply_temp_variable = { t_back = c_mil_add_back }
	add_to_variable = { lok_olc_mil_pool = t_back }
	clamp_variable = { var = lok_olc_mil_pool min = 0 }

	set_variable = { lok_olc_civ_alloc = lok_olc_civ_pool }
	multiply_variable = { lok_olc_civ_alloc = lok_olc_civ_share }
	divide_variable = { lok_olc_civ_alloc = c_share_max }
	round_variable = lok_olc_civ_alloc
	set_variable = { lok_olc_mil_alloc = lok_olc_mil_pool }
	multiply_variable = { lok_olc_mil_alloc = lok_olc_mil_share }
	divide_variable = { lok_olc_mil_alloc = c_share_max }
	round_variable = lok_olc_mil_alloc

	# OLC per allocated factory: (base + flat modifier) * (1 + % modifier).
	set_variable = { lok_olc_per_civ_total = c_civ_rate }
	add_to_variable = { lok_olc_per_civ_total = modifier@lok_olc_per_civ }
	set_temp_variable = { t_factor = modifier@lok_olc_from_civs_factor }
	add_to_temp_variable = { t_factor = 1 }
	clamp_temp_variable = { var = t_factor min = 0 }
	multiply_variable = { lok_olc_per_civ_total = t_factor }
	clamp_variable = { var = lok_olc_per_civ_total min = 0 }
	set_variable = { lok_olc_per_mil_total = c_mil_rate }
	add_to_variable = { lok_olc_per_mil_total = modifier@lok_olc_per_mil }
	set_temp_variable = { t_factor = modifier@lok_olc_from_mils_factor }
	add_to_temp_variable = { t_factor = 1 }
	clamp_temp_variable = { var = t_factor min = 0 }
	multiply_variable = { lok_olc_per_mil_total = t_factor }
	clamp_variable = { var = lok_olc_per_mil_total min = 0 }

	# Theoretical OLC: everything the sliders could produce.
	set_variable = { lok_olc_theoretical = lok_olc_civ_alloc }
	multiply_variable = { lok_olc_theoretical = lok_olc_per_civ_total }
	set_temp_variable = { t_mil_olc = lok_olc_mil_alloc }
	multiply_temp_variable = { t_mil_olc = lok_olc_per_mil_total }
	add_to_variable = { lok_olc_theoretical = t_mil_olc }

	set_temp_variable = { t_offer = lok_olc_theoretical }

	# Colony costs shown in the GUI (normal / next to one of our colonies).
	set_temp_variable = { t_factor = modifier@lok_colony_establish_cost_factor }
	add_to_temp_variable = { t_factor = 1 }
	clamp_temp_variable = { var = t_factor min = 0 }
	set_variable = { lok_olc_colony_cost_normal = c_colony_cost }
	multiply_variable = { lok_olc_colony_cost_normal = t_factor }
	set_temp_variable = { t_discount = 1 }
	subtract_from_temp_variable = { t_discount = c_adjacent_discount }
	set_variable = { lok_olc_colony_cost_adjacent = lok_olc_colony_cost_normal }
	multiply_variable = { lok_olc_colony_cost_adjacent = t_discount }
	round_variable = lok_olc_colony_cost_normal
	round_variable = lok_olc_colony_cost_adjacent
	clamp_variable = { var = lok_olc_colony_cost_normal min = 1 }
	clamp_variable = { var = lok_olc_colony_cost_adjacent min = 1 }

	# Demand per category (OLC/week). A project takes at most cost / minimum weeks, and
	# never more than it needs to finish within the finish window.
''')
each('''	set_temp_variable = { d_%s% = 0 }
	if = {
		limit = { has_country_flag = lok_sat_active_%s% }
		set_temp_variable = { t_left = lok_sat_cost_%s% }
		subtract_from_temp_variable = { t_left = lok_sat_progress_%s% }
		clamp_temp_variable = { var = t_left min = 0 }
		set_temp_variable = { t_cap = lok_sat_cost_%s% }
		divide_temp_variable = { t_cap = c_min_weeks_satellite }
		set_temp_variable = { d_%s% = t_left }
		multiply_temp_variable = { d_%s% = c_days_per_week }
		divide_temp_variable = { d_%s% = c_finish_window }
		clamp_temp_variable = { var = d_%s% max = t_cap }
	}
	else = {
		# Cost of the next level, shown before it is started.
		set_temp_variable = { t_level = lok_sat_level_%s% }
		lok_olc_compute_satellite_cost = yes
		set_variable = { lok_sat_cost_%s% = t_cost }
	}
''', SATS, 's')
w('''	set_temp_variable = { d_colony = 0 }
	for_each_scope_loop = {
		array = lok_colony_targets
		break = t_break_demand_colony
		set_temp_variable = { t_left = lok_colony_cost_@ROOT }
		subtract_from_temp_variable = { t_left = lok_colony_progress_@ROOT }
		clamp_temp_variable = { var = t_left min = 0 }
		set_temp_variable = { t_cap = lok_colony_cost_@ROOT }
		divide_temp_variable = { t_cap = c_min_weeks_colony }
		set_temp_variable = { t_need = t_left }
		multiply_temp_variable = { t_need = c_days_per_week }
		divide_temp_variable = { t_need = c_finish_window }
		clamp_temp_variable = { var = t_need max = t_cap }
		set_variable = { lok_colony_demand_@ROOT = t_need }
		add_to_temp_variable = { d_colony = t_need }
	}
	set_temp_variable = { d_upgrade = 0 }
	for_each_scope_loop = {
		array = lok_colony_upgrades
		break = t_break_demand_upgrade
		set_temp_variable = { t_left = lok_colony_upgrade_cost }
		subtract_from_temp_variable = { t_left = lok_colony_upgrade_progress }
		clamp_temp_variable = { var = t_left min = 0 }
		set_temp_variable = { t_cap = lok_colony_upgrade_cost }
		divide_temp_variable = { t_cap = c_min_weeks_upgrade }
		set_temp_variable = { t_need = t_left }
		multiply_temp_variable = { t_need = c_days_per_week }
		divide_temp_variable = { t_need = c_finish_window }
		clamp_temp_variable = { var = t_need max = t_cap }
		# Paused while an enemy controls the colony.
		if = {
			limit = { NOT = { is_controlled_by = ROOT } }
			set_temp_variable = { t_need = 0 }
		}
		set_variable = { lok_colony_upgrade_demand = t_need }
		add_to_temp_variable = { d_upgrade = t_need }
	}

	# Weighted water-filling: each category with demand gets pool * weight / total weight,
	# never more than it can use; what is left is shared again among the rest.
''')
each('\tset_temp_variable = { g_%c% = 0 }\n', CATS, 'c')
w('''	set_temp_variable = { t_pool_left = t_offer }
	for_loop_effect = {
		start = 0
		end = 5
		value = t_pass
		break = t_break_waterfill
		set_temp_variable = { t_weight_sum = 0 }
''')
each('''		if = {
			limit = {
				check_variable = { lok_olc_w_%c% > 0 }
				check_variable = { g_%c% < d_%c% }
			}
			add_to_temp_variable = { t_weight_sum = lok_olc_w_%c% }
		}
''', CATS, 'c')
w('''		if = {
			limit = {
				OR = {
					check_variable = { t_weight_sum < 0.001 }
					check_variable = { t_pool_left < 0.001 }
				}
			}
			set_temp_variable = { t_break_waterfill = 1 }
		}
		else = {
			set_temp_variable = { t_pass_pool = t_pool_left }
''')
each('''			if = {
				limit = {
					check_variable = { lok_olc_w_%c% > 0 }
					check_variable = { g_%c% < d_%c% }
				}
				set_temp_variable = { t_share = t_pass_pool }
				multiply_temp_variable = { t_share = lok_olc_w_%c% }
				divide_temp_variable = { t_share = t_weight_sum }
				set_temp_variable = { t_room = d_%c% }
				subtract_from_temp_variable = { t_room = g_%c% }
				clamp_temp_variable = { var = t_share max = t_room }
				add_to_temp_variable = { g_%c% = t_share }
				subtract_from_temp_variable = { t_pool_left = t_share }
			}
''', CATS, 'c')
w('''		}
	}

	# Category totals and the OLC actually used.
	set_variable = { lok_olc_used = 0 }
''')
each('\tset_variable = { lok_olc_rate_%c% = g_%c% }\n\tadd_to_variable = { lok_olc_used = g_%c% }\n', CATS, 'c')
w('''	# Usage below the theoretical OLC means projects cannot take more; the rest is not produced.
	clr_country_flag = lok_olc_limited_projects
	set_temp_variable = { t_short = lok_olc_theoretical }
	subtract_from_temp_variable = { t_short = lok_olc_used }
	if = {
		limit = { check_variable = { t_short > 0.01 } }
		set_country_flag = lok_olc_limited_projects
	}

	# Allocation shares (% of theoretical OLC) for the pie chart and legend.
	set_temp_variable = { t_pct_used = 0 }
	set_variable = { lok_olc_pct_spy = 0 }
	set_variable = { lok_olc_pct_gps = 0 }
	set_variable = { lok_olc_pct_relay = 0 }
	set_variable = { lok_olc_pct_colony = 0 }
	set_variable = { lok_olc_pct_upgrade = 0 }
	if = {
		limit = { check_variable = { lok_olc_theoretical > 0 } }
		set_variable = { lok_olc_pct_spy = g_spy }
		divide_variable = { lok_olc_pct_spy = lok_olc_theoretical }
		multiply_variable = { lok_olc_pct_spy = 100 }
		add_to_temp_variable = { t_pct_used = lok_olc_pct_spy }
		set_variable = { lok_olc_pct_gps = g_gps }
		divide_variable = { lok_olc_pct_gps = lok_olc_theoretical }
		multiply_variable = { lok_olc_pct_gps = 100 }
		add_to_temp_variable = { t_pct_used = lok_olc_pct_gps }
		set_variable = { lok_olc_pct_relay = g_relay }
		divide_variable = { lok_olc_pct_relay = lok_olc_theoretical }
		multiply_variable = { lok_olc_pct_relay = 100 }
		add_to_temp_variable = { t_pct_used = lok_olc_pct_relay }
		set_variable = { lok_olc_pct_colony = g_colony }
		divide_variable = { lok_olc_pct_colony = lok_olc_theoretical }
		multiply_variable = { lok_olc_pct_colony = 100 }
		add_to_temp_variable = { t_pct_used = lok_olc_pct_colony }
		set_variable = { lok_olc_pct_upgrade = g_upgrade }
		divide_variable = { lok_olc_pct_upgrade = lok_olc_theoretical }
		multiply_variable = { lok_olc_pct_upgrade = 100 }
		add_to_temp_variable = { t_pct_used = lok_olc_pct_upgrade }
	}
	clamp_temp_variable = { var = t_pct_used min = 0 max = 100 }
	set_variable = { lok_olc_pct_used = t_pct_used }
	# Unused OLC per week (shown in the legend).
	set_variable = { lok_olc_unused = lok_olc_theoretical }
	subtract_from_variable = { lok_olc_unused = lok_olc_used }
	clamp_variable = { var = lok_olc_unused min = 0 }
	set_variable = { lok_olc_pct_unused = 100 }
	subtract_from_variable = { lok_olc_pct_unused = t_pct_used }
	if = {
		limit = { check_variable = { lok_olc_theoretical = 0 } }
		set_variable = { lok_olc_pct_unused = 0 }
	}
	# Cumulative wedge frames, drawn from the top clockwise: spy, GPS, relay, colony, upgrade.
	set_temp_variable = { t_cum = 0 }
	add_to_temp_variable = { t_cum = lok_olc_pct_spy }
	set_variable = { lok_olc_pie_frame_spy = t_cum }
	multiply_variable = { lok_olc_pie_frame_spy = c_pie_frames }
	divide_variable = { lok_olc_pie_frame_spy = 100 }
	round_variable = lok_olc_pie_frame_spy
	clamp_variable = { var = lok_olc_pie_frame_spy min = 0 max = c_pie_frames }
	add_to_variable = { lok_olc_pie_frame_spy = 1 }
	add_to_temp_variable = { t_cum = lok_olc_pct_gps }
	set_variable = { lok_olc_pie_frame_gps = t_cum }
	multiply_variable = { lok_olc_pie_frame_gps = c_pie_frames }
	divide_variable = { lok_olc_pie_frame_gps = 100 }
	round_variable = lok_olc_pie_frame_gps
	clamp_variable = { var = lok_olc_pie_frame_gps min = 0 max = c_pie_frames }
	add_to_variable = { lok_olc_pie_frame_gps = 1 }
	add_to_temp_variable = { t_cum = lok_olc_pct_relay }
	set_variable = { lok_olc_pie_frame_relay = t_cum }
	multiply_variable = { lok_olc_pie_frame_relay = c_pie_frames }
	divide_variable = { lok_olc_pie_frame_relay = 100 }
	round_variable = lok_olc_pie_frame_relay
	clamp_variable = { var = lok_olc_pie_frame_relay min = 0 max = c_pie_frames }
	add_to_variable = { lok_olc_pie_frame_relay = 1 }
	add_to_temp_variable = { t_cum = lok_olc_pct_colony }
	set_variable = { lok_olc_pie_frame_colony = t_cum }
	multiply_variable = { lok_olc_pie_frame_colony = c_pie_frames }
	divide_variable = { lok_olc_pie_frame_colony = 100 }
	round_variable = lok_olc_pie_frame_colony
	clamp_variable = { var = lok_olc_pie_frame_colony min = 0 max = c_pie_frames }
	add_to_variable = { lok_olc_pie_frame_colony = 1 }
	add_to_temp_variable = { t_cum = lok_olc_pct_upgrade }
	set_variable = { lok_olc_pie_frame_upgrade = t_cum }
	multiply_variable = { lok_olc_pie_frame_upgrade = c_pie_frames }
	divide_variable = { lok_olc_pie_frame_upgrade = 100 }
	round_variable = lok_olc_pie_frame_upgrade
	clamp_variable = { var = lok_olc_pie_frame_upgrade min = 0 max = c_pie_frames }
	add_to_variable = { lok_olc_pie_frame_upgrade = 1 }

	# Project rates, ETAs (weeks) and progress-bar frames.
''')
each('''	set_variable = { lok_sat_rate_%s% = g_%s% }
	set_temp_variable = { t_progress = lok_sat_progress_%s% }
	set_temp_variable = { t_cost = lok_sat_cost_%s% }
	set_temp_variable = { t_rate = lok_sat_rate_%s% }
	lok_olc_eta_and_frame = yes
	set_variable = { lok_sat_eta_%s% = t_eta }
	set_variable = { lok_sat_frame_%s% = t_frame }
''', SATS, 's')
w('''	for_each_scope_loop = {
		array = lok_colony_targets
		break = t_break_rate_colony
		set_temp_variable = { t_rate = 0 }
		if = {
			limit = { check_variable = { d_colony > 0 } }
			set_temp_variable = { t_ratio_colony = g_colony }
			divide_temp_variable = { t_ratio_colony = d_colony }
			clamp_temp_variable = { var = t_ratio_colony min = 0 max = 1 }
			set_temp_variable = { t_rate = lok_colony_demand_@ROOT }
			multiply_temp_variable = { t_rate = t_ratio_colony }
		}
		set_variable = { lok_colony_rate_@ROOT = t_rate }
		set_temp_variable = { t_progress = lok_colony_progress_@ROOT }
		set_temp_variable = { t_cost = lok_colony_cost_@ROOT }
		lok_olc_eta_and_frame = yes
		set_variable = { lok_colony_eta_@ROOT = t_eta }
		set_variable = { lok_colony_frame_@ROOT = t_frame }
		# Race summary read by AI colonisers: the fastest ETA on this state and who has it.
		if = {
			limit = { NOT = { has_variable = lok_colony_leader } }
			set_variable = { lok_colony_best_eta = t_eta }
			set_variable = { lok_colony_leader = ROOT }
		}
		else_if = {
			limit = {
				OR = {
					var:lok_colony_leader = { tag = ROOT }
					check_variable = { lok_colony_best_eta > t_eta }
				}
			}
			set_variable = { lok_colony_best_eta = t_eta }
			set_variable = { lok_colony_leader = ROOT }
		}
	}
	for_each_scope_loop = {
		array = lok_colony_upgrades
		break = t_break_rate_upgrade
		set_temp_variable = { t_rate = 0 }
		if = {
			limit = { check_variable = { d_upgrade > 0 } }
			set_temp_variable = { t_ratio_upgrade = g_upgrade }
			divide_temp_variable = { t_ratio_upgrade = d_upgrade }
			clamp_temp_variable = { var = t_ratio_upgrade min = 0 max = 1 }
			set_temp_variable = { t_rate = lok_colony_upgrade_demand }
			multiply_temp_variable = { t_rate = t_ratio_upgrade }
		}
		set_variable = { lok_colony_upgrade_rate = t_rate }
		set_temp_variable = { t_progress = lok_colony_upgrade_progress }
		set_temp_variable = { t_cost = lok_colony_upgrade_cost }
		lok_olc_eta_and_frame = yes
		set_variable = { lok_colony_upgrade_eta = t_eta }
		set_variable = { lok_colony_upgrade_frame = t_frame }
	}

	# Factories drawn: the allocated factories scaled by the share of theoretical OLC used,
	# rounded up so OLC is never produced for free.
	set_temp_variable = { t_ratio = 0 }
	if = {
		limit = { check_variable = { lok_olc_theoretical > 0 } }
		set_temp_variable = { t_ratio = lok_olc_used }
		divide_temp_variable = { t_ratio = lok_olc_theoretical }
		clamp_temp_variable = { var = t_ratio min = 0 max = 1 }
	}
	set_variable = { lok_olc_civs_in_use = lok_olc_civ_alloc }
	multiply_variable = { lok_olc_civs_in_use = t_ratio }
	add_to_variable = { lok_olc_civs_in_use = 0.499 }
	round_variable = lok_olc_civs_in_use
	clamp_variable = { var = lok_olc_civs_in_use min = 0 max = lok_olc_civ_alloc }
	set_variable = { lok_olc_mils_in_use = lok_olc_mil_alloc }
	multiply_variable = { lok_olc_mils_in_use = t_ratio }
	add_to_variable = { lok_olc_mils_in_use = 0.499 }
	round_variable = lok_olc_mils_in_use
	clamp_variable = { var = lok_olc_mils_in_use min = 0 max = lok_olc_mil_alloc }
	set_variable = { lok_olc_mil_donation = lok_olc_mils_in_use }
	multiply_variable = { lok_olc_mil_donation = -1 }
}

# Inputs t_progress, t_cost, t_rate (OLC/week). Outputs t_eta (weeks, rounded up; c_never when nothing
# is allocated) and t_frame (1 .. c_progress_frames + 1).
lok_olc_eta_and_frame = {
	set_temp_variable = { t_eta = c_never }
	if = {
		limit = { check_variable = { t_rate > 0 } }
		set_temp_variable = { t_eta = t_cost }
		subtract_from_temp_variable = { t_eta = t_progress }
		clamp_temp_variable = { var = t_eta min = 0 }
		divide_temp_variable = { t_eta = t_rate }
		add_to_temp_variable = { t_eta = 0.499 }
		round_temp_variable = t_eta
	}
	set_temp_variable = { t_frame = 0 }
	if = {
		limit = { check_variable = { t_cost > 0 } }
		set_temp_variable = { t_frame = t_progress }
		divide_temp_variable = { t_frame = t_cost }
		clamp_temp_variable = { var = t_frame min = 0 max = 1 }
		multiply_temp_variable = { t_frame = c_progress_frames }
		round_temp_variable = t_frame
	}
	add_to_temp_variable = { t_frame = 1 }
}

# COUNTRY. Satellite modifier values: level * per-level value * (1 + efficiency).
lok_olc_apply = {
''')
for s in SATS:
    w('''	set_temp_variable = { t_eff = modifier@lok_%(s)s_sat_efficiency }
	add_to_temp_variable = { t_eff = 1 }
	clamp_temp_variable = { var = t_eff min = 0 }
	multiply_temp_variable = { t_eff = lok_sat_level_%(s)s }
''' % {'s': s})
    for var, const in SAT_EFFECTS[s]:
        w('\tset_variable = { %s = %s }\n\tmultiply_variable = { %s = t_eff }\n' % (var, const, var))
w('''	force_update_dynamic_modifier = yes

	# Slider bar frames.
	set_variable = { lok_olc_civ_frame = lok_olc_civ_share }
	divide_variable = { lok_olc_civ_frame = c_share_step }
	round_variable = lok_olc_civ_frame
	add_to_variable = { lok_olc_civ_frame = 1 }
	set_variable = { lok_olc_mil_frame = lok_olc_mil_share }
	divide_variable = { lok_olc_mil_frame = c_share_step }
	round_variable = lok_olc_mil_frame
	add_to_variable = { lok_olc_mil_frame = 1 }
}

# COUNTRY (player GUI). Inputs t_dir (+1 / -1) and t_large (0 / 1). Moves the civilian share slider.
lok_olc_gui_civ_share_change = {
	lok_olc_load_constants = yes
	set_temp_variable = { t_delta = c_share_step }
	if = {
		limit = { check_variable = { t_large = 1 } }
		set_temp_variable = { t_delta = c_share_step_large }
	}
	multiply_temp_variable = { t_delta = t_dir }
	add_to_variable = { lok_olc_civ_share = t_delta }
	clamp_variable = { var = lok_olc_civ_share min = 0 max = lok_olc_share_max }
	lok_olc_tick = yes
}

# COUNTRY (player GUI). Inputs t_dir (+1 / -1) and t_large (0 / 1). Moves the military share slider.
lok_olc_gui_mil_share_change = {
	lok_olc_load_constants = yes
	set_temp_variable = { t_delta = c_share_step }
	if = {
		limit = { check_variable = { t_large = 1 } }
		set_temp_variable = { t_delta = c_share_step_large }
	}
	multiply_temp_variable = { t_delta = t_dir }
	add_to_variable = { lok_olc_mil_share = t_delta }
	clamp_variable = { var = lok_olc_mil_share min = 0 max = lok_olc_share_max }
	lok_olc_tick = yes
}

# COUNTRY (player GUI). Input t_dir: change of the spy priority weight (clamped to 0..max).
lok_olc_gui_weight_change_spy = {
	add_to_variable = { lok_olc_w_spy = t_dir }
	clamp_variable = { var = lok_olc_w_spy min = 0 max = lok_olc_weight_max }
	lok_olc_tick = yes
}

# COUNTRY (player GUI). Input t_dir: change of the gps priority weight (clamped to 0..max).
lok_olc_gui_weight_change_gps = {
	add_to_variable = { lok_olc_w_gps = t_dir }
	clamp_variable = { var = lok_olc_w_gps min = 0 max = lok_olc_weight_max }
	lok_olc_tick = yes
}

# COUNTRY (player GUI). Input t_dir: change of the relay priority weight (clamped to 0..max).
lok_olc_gui_weight_change_relay = {
	add_to_variable = { lok_olc_w_relay = t_dir }
	clamp_variable = { var = lok_olc_w_relay min = 0 max = lok_olc_weight_max }
	lok_olc_tick = yes
}

# COUNTRY (player GUI). Input t_dir: change of the colony priority weight (clamped to 0..max).
lok_olc_gui_weight_change_colony = {
	add_to_variable = { lok_olc_w_colony = t_dir }
	clamp_variable = { var = lok_olc_w_colony min = 0 max = lok_olc_weight_max }
	lok_olc_tick = yes
}

# COUNTRY (player GUI). Input t_dir: change of the upgrade priority weight (clamped to 0..max).
lok_olc_gui_weight_change_upgrade = {
	add_to_variable = { lok_olc_w_upgrade = t_dir }
	clamp_variable = { var = lok_olc_w_upgrade min = 0 max = lok_olc_weight_max }
	lok_olc_tick = yes
}

# COUNTRY (AI). Sliders and project choices; projects start before lok_olc_plan runs.
lok_olc_ai = {
	if = {
		limit = { has_war = yes }
		set_variable = { lok_olc_civ_share = constant:lok_olc.ai_civ_share_war }
	}
	else = {
		set_variable = { lok_olc_civ_share = constant:lok_olc.ai_civ_share_peace }
	}
	set_variable = { lok_olc_mil_share = constant:lok_olc.ai_mil_share }

	# Nothing to spend on without OLC.
	if = {
		limit = { check_variable = { lok_olc_theoretical > 0 } }
		# One satellite level at a time: relay, then GPS, then spy.
		if = {
			limit = {
				NOT = { has_country_flag = lok_sat_active_spy }
				NOT = { has_country_flag = lok_sat_active_gps }
				NOT = { has_country_flag = lok_sat_active_relay }
			}
			if = {
				limit = { lok_can_start_relay_satellite = yes }
				lok_olc_start_satellite_relay = yes
			}
			else_if = {
				limit = { lok_can_start_gps_satellite = yes }
				lok_olc_start_satellite_gps = yes
			}
			else_if = {
				limit = { lok_can_start_spy_satellite = yes }
				lok_olc_start_satellite_spy = yes
			}
		}
		# One colony at a time.
		if = {
			limit = {
				lok_has_offworld_settlement = yes
				check_variable = { lok_colony_targets^num = 0 }
			}
			lok_olc_ai_pick_colony = yes
		}
		# One upgrade at a time.
		if = {
			limit = { check_variable = { lok_colony_upgrades^num = 0 } }
			random_scope_in_array = {
				array = lok_colonies
				limit = { lok_can_root_upgrade_colony = yes }
				lok_olc_start_upgrade = yes
			}
		}
	}
}

# COUNTRY (AI). Prefers a free state next to its own colonies, then any free state. Avoids
# states others are colonising unless it would finish before every rival.
lok_olc_ai_pick_colony = {
	# Expected speed: the colony category's weighted share of the OLC on offer.
	set_temp_variable = { t_ai_rate = lok_olc_theoretical }
	set_temp_variable = { t_weight_all = 0 }
''')
each('\tadd_to_temp_variable = { t_weight_all = lok_olc_w_%c% }\n', CATS, 'c')
w('''	if = {
		limit = { check_variable = { t_weight_all > 0 } }
		multiply_temp_variable = { t_ai_rate = lok_olc_w_colony }
		divide_temp_variable = { t_ai_rate = t_weight_all }
	}
	set_temp_variable = { t_ai_picked = 0 }

	# 1. Free states next to our colonies: uncontested ones (work_a), contested ones we would win (work_b).
	clear_array = lok_olc_work_a
	clear_array = lok_olc_work_b
	for_each_scope_loop = {
		array = lok_colonies
		break = t_break_ai_colonies
		every_neighbor_state = {
			limit = { lok_can_root_start_colony = yes }
			if = {
				limit = { NOT = { has_variable = lok_colony_leader } }
				ROOT = { add_to_array = { array = lok_olc_work_a value = PREV } }
			}
			else = {
				lok_olc_compute_colony_cost = yes
				set_temp_variable = { t_ai_cost = t_cost }
				lok_olc_ai_would_win = yes
				if = {
					limit = { check_variable = { t_ai_wins = 1 } }
					ROOT = { add_to_array = { array = lok_olc_work_b value = PREV } }
				}
			}
		}
	}
	random_scope_in_array = {
		array = lok_olc_work_a
		lok_olc_start_colony = yes
		set_temp_variable = { t_ai_picked = 1 }
	}
	if = {
		limit = { check_variable = { t_ai_picked = 0 } }
		random_scope_in_array = {
			array = lok_olc_work_b
			lok_olc_start_colony = yes
			set_temp_variable = { t_ai_picked = 1 }
		}
	}
	clear_array = lok_olc_work_a
	clear_array = lok_olc_work_b

	# 2. Any uncontested free state.
	if = {
		limit = { check_variable = { t_ai_picked = 0 } }
		random_scope_in_array = {
			array = global.space_states_array
			limit = {
				lok_can_root_start_colony = yes
				NOT = { has_variable = lok_colony_leader }
			}
			lok_olc_start_colony = yes
			set_temp_variable = { t_ai_picked = 1 }
		}
	}

	# 3. One random contested free state, only if we would win it.
	if = {
		limit = { check_variable = { t_ai_picked = 0 } }
		random_scope_in_array = {
			array = global.space_states_array
			limit = { lok_can_root_start_colony = yes }
			lok_olc_compute_colony_cost = yes
			set_temp_variable = { t_ai_cost = t_cost }
			lok_olc_ai_would_win = yes
			if = {
				limit = { check_variable = { t_ai_wins = 1 } }
				lok_olc_start_colony = yes
			}
		}
	}
}

# STATE (ROOT = AI country). Inputs t_ai_cost, t_ai_rate. Output t_ai_wins = 1 when ROOT
# would finish before the fastest country already colonising this state.
lok_olc_ai_would_win = {
	set_temp_variable = { t_ai_wins = 0 }
	if = {
		limit = { check_variable = { t_ai_rate > 0 } }
		set_temp_variable = { t_ai_eta = t_ai_cost }
		divide_temp_variable = { t_ai_eta = t_ai_rate }
		set_temp_variable = { t_ai_best_rival = c_never }
		# A leader that no longer exists does not count.
		if = {
			limit = {
				has_variable = lok_colony_best_eta
				has_variable = lok_colony_leader
			}
			if = {
				limit = { var:lok_colony_leader = { exists = yes } }
				set_temp_variable = { t_ai_best_rival = lok_colony_best_eta }
			}
		}
		if = {
			limit = { check_variable = { t_ai_eta < t_ai_best_rival } }
			set_temp_variable = { t_ai_wins = 1 }
		}
	}
}
''')
open(sys.argv[1], 'w', newline='\n', encoding='utf-8').write(''.join(out))
