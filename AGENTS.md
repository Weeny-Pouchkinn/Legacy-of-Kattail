# AGENTS.md — Legacy of Kattail

Total-conversion HOI4 mod: custom map (planet Flusion plus space/moon states),
custom cultures, species, productivity and coring systems, many `replace_path`s.
These rules apply to every agent: Claude Code loads this file through
`CLAUDE.md`; ChatGPT/Codex reads it directly. `.agents/rules/hoi4-modding-guide.md`
(the user's own coding and localisation rules) applies too. Not every agent
loads it automatically, so read it before writing script or loc. When the
user's current request conflicts with either file, the request wins.

## How the user works

- **The user tests in game.** Do not launch HOI4 or drive the desktop. Never say
  something was "tested in game"; say what static checks ran.
- No AI-generated art. For new icons reuse existing sprites (vanilla generic ones
  are fine) and say which.
- Keep code simple. Reuse one targeted decision with `targets = { ... }` or
  `target_array` rather than one decision per state; reuse existing scripted
  effects rather than writing parallel ones.
- Tooltips follow vanilla/mod style. Effects are shown in tooltips, never in
  focus/decision/event descriptions.
- Only write flavour loc when the user asks for it; otherwise leave descriptions
  empty (`""`). Every AI-written loc line ends with
  `#AI-Generated Placeholder, change later!`.
- The user often answers plans in one batch. For big content, propose a plan
  with open questions first; once answered, implement without re-asking.
- No subagents unless the user asks.

## Sharing the repo with other agents

Claude Code and ChatGPT/Codex both work in this repo, sometimes one right
after the other.

- Start with `git status` and the top entry of `CURRENT_STATUS.md`.
  Uncommitted changes may be another agent's unfinished work: do not revert,
  reformat, "clean up" or commit changes you did not make. If they collide with
  your task, ask the user.
- Stage and commit only your own changes, and only when the user asks.
- Hand off through the repo, not private memory. Each agent's own memory is
  invisible to the others. After substantial work, add the CURRENT_STATUS
  entry (see Project memory) and name the agent in its heading.
- Shared rules live only here and in the guide. Agent-specific files
  (`CLAUDE.md`) hold tool tips only. When the user changes a rule, update this
  file.

## Project facts

- `descriptor.mod`: name "Legacy of Kattail DEV", `supported_version="1.17.*"`
  (also a stale `version="1.15.*"`; leave both alone). Never touch
  `replace_path` entries without being asked. `common/ideas`, `common/decisions`
  and `common/decisions/categories` are replaced: vanilla ideas/decisions do not
  exist unless the mod defines them. `interface/` and `gfx/interface` are not
  replaced, so vanilla sprites work.
- Save compatibility does not matter (development branch).
- Game logs: `../../logs/error.log` (the user's HOI4 documents folder).
  `errors.txt` and `loc_analysis_results.txt` are old snapshots, not current
  truth.
- Vanilla engine docs: `C:/Program Files (x86)/Steam/steamapps/common/Hearts of
  Iron IV/documentation/` (`effects_documentation.md`,
  `triggers_documentation.md`, `modifiers_documentation.md`; grep the `## name`
  heading). Vanilla game files: `modding_documentation/vanilla_folders/` or the
  install. Wiki pages: `modding_documentation/wiki_doc/`. Province neighbours:
  `modding_documentation/province_adjacencies.csv` (first column = province).
  The guide's `~/projects/...` paths and `chaosx_dynamic_effects` do not exist here.

## Core mod systems (use these, do not reinvent)

- **Government groups** (`common/scripted_triggers/lok_scripted_triggers.txt`):
  `has_democratic_gov_group` = social_democratic/social_liberal/democratic/
  social_conservative; `has_neutrality_gov_group` = authoritarian_democratic/
  neutrality; `has_communist_gov_group` = communism/socialism;
  `has_fascist_gov_group` = fascism. Authoritarian democracy is *not* democratic.
- **Cultures**: state array `state_cultures` (max 2 entries). Effects in
  `LOK_culture_effects.txt`: `add_state_culture`, `set_state_culture`,
  `remove_state_culture`, `remove_all_state_cultures`, all reading temp
  `culture_temp`. Names: `culture_<N>_name` in
  `localisation/english/lok_culture_l_english.yml`. Culture-group triggers in
  `LOK_culture_triggers.txt`. Known IDs: 2 Sudherzlander, 20 Chalsacian,
  48 Estalai, 49 Divchykishian, 63 Vixenoid, 102 Katzenurkisch.
- **Species**: state variables `species` (majority) and `minority`; set with
  `change_state_majority_species` / `change_state_minority_species` and temp
  `species_temp`. Names: `var_species_<N>` in `species_l_english.yml`
  (1 Katzen, 12 Loxian, 14 Solakatzen).
- **Population = state manpower.** `add_manpower` in state scope moves
  population; read it with `state_population_k`. Productivity follows population
  change, so moving people changes output.
- **Productivity** ("prod" in user plans): `increase_state_productivity` with
  temp `state_prod_change` (e.g. 0.10 = +10%), feeding the
  `lok_state_productivity_modifier` state dynamic modifier.
- **Coring**: a country's `potential_cores_array` plus a state flag
  `compliance_<XX>_@ROOT` (XX = 0..100 in steps of 10). The weekly loop in
  `common/on_actions/LOK_on_actions.txt` adds the core when compliance reaches
  the threshold; per-tag "now cored" hooks sit right after it. Tooltip keys:
  `state_core_threshold_set_<XX>`. Pattern: `custom_effect_tooltip` + hidden
  flag and `add_to_array` (see `KUS_add_state_to_coring_array`).
- **Substates**: state variable `substate_id`; `set_substate` (temp
  `substate_id_temp`) / `clear_substate`. `LOK_substate_colors_on_startup.txt`
  sets substates on control change for PRL, KUS and PLR.
- **State renames**: `rename_state_<suffix>` (KTZ, ROQ, KUS, BASILISK) in
  `LOK_rename_state_effects.txt` are generated by the painter from
  `localisation/english/localized_state_names/` and
  `legacy_of_kattail_painter/state_name_lists.json`. Never hand-edit that file.
- **Dynamic modifiers driven by focuses**: every value is a variable; focuses
  `add_to_variable`; tooltip "Modify §Y$NAME$§! by:\n...". See
  `modding_documentation/how_to_add_a_dynamic_modifier.md`; valid modifier
  names in `modifiers_list.txt`.
- **Script constants** live in `common/script_constants/` (per subsystem).
- Equipment archetypes include `infantry_equipment`; economy laws use vanilla
  IDs (`tot_economic_mobilisation`...) defined in `common/ideas/_economic.txt`.

## Generated or tool-owned content (do not hand-edit)

- `common/scripted_effects/LOK_rename_state_effects.txt` (painter).
- `# LOK PAINTER DEMOGRAPHICS BEGIN/END` blocks in `history/states/*.txt`
  (painter).
- `lok_khc_registry_generated.txt` (`tools/generate_khc_registry.py`),
  `lok_olc_effects.txt` / `lok_olc_guis.txt` (generators in
  `modding_documentation/agent_memory/plans/olc-space-logistics/`).
- The painter (`legacy_of_kattail_painter/`, see its README) owns characters,
  flags, focus icons, state setup and names. Change those through it or its
  input files.

## Finding things cheaply

- Grep before reading. Never read these whole: `LOK_rename_state_effects.txt`
  (48k lines), `interface/lok_national_focus_icons.gfx` (40k), big focus trees
  (`common/national_focus/KUS.txt` ~8k), `LOK_on_actions.txt` (~7k).
- State facts (owner, cores, cultures, species, category, manpower, VPs) are in
  `history/states/<id>-*.txt`; names in `localisation/english/state_names_l_english.yml`
  and `victory_points_l_english.yml`; country names in `countries_l_english.yml`.
  Strategic regions: `map/strategicregions/<id>-<name>.txt`.
- Country content is tag-prefixed: `common/national_focus/<TAG>.txt`,
  `common/decisions/<TAG>_*.txt`, `events/<TAG>_*.txt`,
  `localisation/english/<TAG>_l_english.yml`, `common/scripted_effects/<TAG>_*`.
  Decision categories are all in `common/decisions/categories/lok_general_decision_categories.txt`.
- Focus positions are relative (`relative_position_id`); compute absolute x/y
  from the chain before placing new focuses, and keep trees tight without overlap.

## Writing script

- Tabs; CRLF line endings; UTF-8 (no BOM) for script. Preserve each file's
  existing encoding and line endings when editing.
- Editing from a script: use Python with `newline=''` (plus
  `encoding='utf-8-sig'` for loc) and write back the same way. Never write mod
  files with PowerShell `Set-Content`, `Out-File` or `>`; they change the
  encoding.
- Search the repository for every new ID (focus, decision, event namespace+number,
  flag, variable, scripted effect/trigger, loc key, sprite) before using it.
  Duplicate focus IDs are never acceptable, in any tree.
- Trace ROOT/FROM/PREV/THIS for every effect. Temp variables have no scope
  (`ROOT.temp_var` does nothing). No `<=`/`>=`. No unary minus on variables.
- No new world-wide iteration or daily/weekly/monthly pulse without asking.
  Hook into existing loops (like the coring loop) instead.
- Events: `add_namespace`, `is_triggered_only = yes`, `immediate` content inside
  `hidden_effect`, bookkeeping hidden, verify pictures exist.
- Decisions with extra costs: `custom_cost_trigger` + `custom_cost_text`
  (`KEY`, `KEY_blocked`, `KEY_tooltip`, icon-first, no filler words:
  `£pol_power §Y50§! £infantry_equipment_text_icon §Y5000§!`), costs taken in a
  hidden `complete_effect`.
- Requirements shown to players must name exact states or a named region; hide
  long trigger blocks behind `custom_trigger_tooltip`.

## Localisation

- UTF-8 **with BOM**, first line `l_english:` untouched, `:0` markers, CRLF.
- `custom_effect_tooltip` loc must **end** with `\n` and never start with one
  (proven in game 2026-12-05). Check: `python tools/fix_custom_tooltip_newlines.py --check`
  (`--write` fixes).
- Colours: §G good, §R bad, §Y names/values, §H highlighted.
- Never overwrite human-written loc. Player text describes the world, not the
  implementation.

## Validation (static only)

Run what fits the change and report exactly what ran:

- Always: `git diff --check`, `git diff --stat`, review the diff for unrelated edits.
- Kusnurk: `python tools/validate_kusnurk.py`. Other subsystems have their own
  `tools/validate_*.py` (ckg, land_ai, interceptor_constellation,
  playtest_repairs, startup, moon_map). Map changes: `python tools/validate_map.py`
  (failures block unless proven pre-existing).
- Tooltips: `python tools/fix_custom_tooltip_newlines.py --check`.
- Loc: check BOM, duplicate keys and that every referenced key exists.
  `loc_analyzer.py` rewrites the tracked `loc_analysis_results.txt`; restore it
  afterwards, and expect false positives for event IDs inside focus rewards.
- Modified Python: `python -m py_compile <file>`. Read a tool's source or
  `--help` before guessing its flags; most repair tools are dry-run by default.

## Project memory

- `modding_documentation/agent_memory/CURRENT_STATUS.md` is newest-first. Read
  only the top few sections, or grep for the subsystem. Do not read it whole.
- `DECISIONS.md`: grep for the subsystem; never read it whole.
- Active plans: `modding_documentation/agent_memory/plans/<task>.md`.
- After substantial work, add a short entry at the top of CURRENT_STATUS (what
  changed, validation actually run, next step) and record real design decisions
  in DECISIONS. Facts and decisions only, no transcripts.

## Finish

End with: what changed, files, important IDs, validation actually run,
uncertainties, and genuine follow-ups only.
