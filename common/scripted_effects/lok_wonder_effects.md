# lok_wonder_effects.txt

Wonders, which include bridges and canals, have levels. Each country gives a share of its civilian factories, which pays
for projects in IC. All 24 Wonders and 19 crossings are in the table of `agent_tools/wonder_data.py`. The old system
(`wonder_modifiers_values`, `apply_wonder_effects`, `lok_wonder_modifier`) is shelved: its lines are still there, but it only
acts for the downed airships (`wonder` 24 and 25). `wonder` itself stays set, other scripts and the map mode read it.

## Calls (no parameters)

| Effect | Scope | Use |
|---|---|---|
| `lok_wonder_setup` | any, once at startup | registers the Wonders in `global.lok_wonder_states` |
| `lok_wonder_refresh` | country, does not use ROOT | effective levels and hidden spirits. Every country weekly, and both sides of a control change |
| `lok_wonder_tick` | country = ROOT | progress, refresh, factory plan, panel list. Weekly and after every click |
| `lok_wonder_start`, `_pause` | state, ROOT = owner | start or resume, and pause. Progress stays. Then run `lok_wonder_tick` in ROOT |
| `lok_wonder_join`, `_leave` | state, ROOT = contributor | join a partner's project, or stop |
| `lok_wonder_register` | state | set `lok_wonder` and `lok_wonder_level` first. Then `lok_wonder_level_changed` |
| `lok_wonder_gain_level`, `_gain_two_levels` | state | for focuses and decisions, with tooltip. Up to the highest level, nothing for a ruin |
| `lok_wonder_destroy` | state | level 0, can be rebuilt. `remove_wonder` calls it |
| `lok_wonder_remove` | state | gone for good or moving: before `remove_wonder` (Katlantropa Dam, Steelloft) |
| `lok_wonder_check_holder` | state | acts if the controller changed since the last call: ends the upgrade, updates the spirits of both sides and their partners, popups 13 to 16. From on_state_control_changed |
| `lok_wonder_check_holders` | any, weekly block | the same for every Wonder, for transfers that the on_action misses. Once a day at most |
| `lok_wonder_update_values` | state | input `t_shown` (level). Fills `lok_wonder_now` for the texts. Use `lok_wonder_show_holder_values` or `_show_our_values` (ROOT = player) |
| `lok_wonder_end_project` | state, does not use ROOT | ends the project for everybody, keeps the progress |
| `lok_wonder_change_share` | country = ROOT | input temp variable `t_change` in percentage points |
| `lok_wonder_change_weight` | state, ROOT = contributor | input `t_change` |

Example: `320 = { lok_wonder_gain_level = yes }`.

## Variables

- State: `lok_wonder` (id), `lok_wonder_level`, `_max`, `_effective` (for the holder), `lok_wonder_spirit_@TAG` (level that
  country gets). IC values are in thousands.
- Project, on the state: `lok_wonder_owner`, array `lok_wonder_contributors` (owner first), `_progress`, `_cost`, `_rate_total`
  (a week), flags `lok_wonder_paused` (owner) and `_blocked` (a shore is lost). For each contributor `lok_wonder_rate_@TAG`,
  `_weight_@TAG`, `_civs_@TAG`.
- Display only: `_eta` (weeks), `_frame`, `_shown` (level the texts show), `_holder`, `_group`, arrays `lok_wonder_slot_*` in contributor order.
- Bonuses, on the state: arrays `lok_wonder_steps` (per level) and `lok_wonder_now` (at the shown level). `lok_wonder_users`: who it helps, for the Benefactors flags. `lok_wonder_user_kinds` and `lok_wonder_slot_kinds`: what each is to the holder (1 puppet, 2 overlord, 3 faction member).
- Country: `lok_wonder_list` (panel rows), `lok_wonder_projects` (owned or supported),
  `lok_wonder_share`, `_pool`, `_assigned`, `_civs_in_use`, `_output` (IC a week), flags `lok_wonder_hide_*` and `lok_wonder_show_*` (filters).

## Rules

- Effective level: +1 in the capital of the controller, whoever owns it. Anywhere else -1 on a non-core and -1 if the controller
  does not own the state, never below 0. Crossings have one level and no such change.
- Wonders of our subjects (every autonomy type), our overlord and faction members give us the holder's effective level minus `partner_penalty`.
- The spirit is `lok_wonder_<id>_level_<level>` (common/ideas/lok_wonder_level_ideas.txt).
- At most three bonuses each (user decision). Spirits, texts and script data come from the same table, so edit it and run
  `python agent_tools/wonder_data.py --write`. Without `--write` it checks the files.
- The state view and the panel share one set of shown values. In multiplayer the last player's weekly update decides which.
- Each country credits its own part in its own tick. Only the owner finishes, because `LOK_finish_*` needs it as ROOT: a
  contributor that pays the last IC sends it event `lok_wonder.1`.
- The owner ignores the others' rates in its demand, they fill what is left. Together they can pass the limit for up to a week.
- `LOK_finish_*` and `LOK_reset_crossing` set a crossing's level, because decisions use them too.
- A crossing needs every required state held by its owner, a subject or an ally. Otherwise it waits. A guarantee is not enough.
  The decisions for crossings are for the AI only.
- Icon in the province view: building `landmark_lok_wonder_N` (`lok_wonder_place_landmark`, `lok_wonder_clear_landmark`) in the province from LANDMARKS in `agent_tools/wonder_data.py`. There from level 1, gone at level 0, moves with Steelloft. No map model on purpose: no `show_on_map`, entity or `map/buildings.txt` line.
- `lok_wonder_announce` (state, no ROOT): popups for the holder and its partners after any new level, focuses and AI decisions included.
- `lok_wonder_relations_changed` (country): updates the shared bonuses after faction and overlord changes, from lok_wonder_on_actions.txt.
- Clicking the icon moves the camera to the state (goto_state).
- LANDMARKS in wonder_data.py: province of each icon, crossings included. LOK_open_crossing and LOK_reset_crossing place and clear those of bridges and tunnels.
- Hovering the name shows var_wonder_desc.N (LOK_wonders_l_english.yml). 45 and the crossings have none yet.
- A bonus must fit on one line: `wonder_data.py` measures it with the game font and stops if it is too wide. Names are the game's own modifier names, CUSTOM has the rest. The step per level is in the tooltip.
- `global.lok_wonder_states` is the order of the panel: Wonders, then crossings, both alphabetical (`lok_wonder_order`). Checkboxes Monuments and Infrastructure hide one kind (`lok_wonder_hide_monuments`, `_infrastructure`).
- Hidden elements are evaluated too. A text that reads an array slot goes through scripted localisation that checks the array length, or error.log fills with "invalid scope".
- Panel rows have three lines. Every part of LOK_ui_wonders.gui is in a named group, so one position moves it. The button
  groups hold elements of which only one shows.

## Adding a Wonder

1. A row in `WONDERS` or `CROSSINGS` of agent_tools/wonder_data.py, and an icon in wonder_icons.py or crossing_icons.py.
2. Run `wonder_data.py --write` and `wonder_assets.py`. A bonus without a modifier (equipment cost, research of one field) goes in `CUSTOM`.
3. Wonder: its name is `var_wonder.<id>` in LOK_wonders_l_english.yml. Crossing: its `LOK_finish_*` must set `lok_wonder_level` to 1.
