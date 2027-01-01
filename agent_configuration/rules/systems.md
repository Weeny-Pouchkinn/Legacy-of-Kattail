## Project facts

- `descriptor.mod` (HOI4 1.17): never touch its versions or `replace_path`
  entries unless asked. `common/ideas`, `common/decisions`
  and `common/decisions/categories` are replaced: vanilla ideas/decisions do not
  exist unless the mod defines them. `interface/` and `gfx/interface` are not
  replaced, so vanilla sprites work.
- `replace_path` does not reach subfolders. `common/ai_navy` is replaced, but the base game's
  `common/ai_navy/taskforce/ENG_*.txt` still load. Override such files with empty ones of the same name.
  When removing a unit type, also check the base game files that still load: an AI navy template with an
  unknown ship type crashes the game (validate_naval_designer.py checks this).
- Crash without a script error: compare `exception.txt` offsets with older folders in `../../crashes` first.
  The same offsets before your change mean the cause is older. The class names on the stack in
  `minidump.dmp` show the subsystem.
  `python agent_tools/crash_dump.py [FOLDER]` lists them with the countries involved.
- A country from `create_dynamic_country` has no initialised AI in the hour it appears. A neighbour's AI that
  updates its fronts in that same hour reads it and crashes the game (WSF, 2026-12-27). AI update hours vary per
  run, so the crash is occasional and a clean run proves nothing.
- Save compatibility does not matter (development branch).
- Game logs: `../../logs/error.log` (the user's HOI4 documents folder).
  `errors.txt` and `loc_analysis_results.txt` are old snapshots, not current
  truth.
- Vanilla engine docs: `C:/Program Files (x86)/Steam/steamapps/common/Hearts of
  Iron IV/documentation/` (`effects_documentation.md`,
  `triggers_documentation.md`, `modifiers_documentation.md`; grep the `## name`
  heading). Vanilla game files: `agent_configuration/references/vanilla_folders/` or the
  install. Wiki pages: `agent_configuration/references/wiki_doc/`. Province neighbours:
  `agent_configuration/province_adjacencies.csv` (first column = province).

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
  `localisation/english/global/LOK_culture_l_english.yml`. Culture-group triggers in
  `LOK_culture_triggers.txt`. Known IDs: 2 Sudherzlander, 20 Chalsacian,
  48 Estalai, 49 Divchykishian, 63 Vixenoid, 102 Katzenurkisch.
- **Species**: state variables `species` (majority) and `minority`; set with
  `change_state_majority_species` / `change_state_minority_species` and temp
  `species_temp`. Names: `var_species_<N>` in `species_l_english.yml`
  (1 Katzen, 12 Loxian, 14 Solakatzen).
- **Population = state manpower.** `add_manpower` in state scope moves
  population (and so productivity); read it with `state_population_k`.
- **Factions**: only script creates them. The ideologies forbid it, every template has
  `visible = { always = no }`, and nothing may set `can_create_factions = yes`.
- **Productivity**: `increase_state_productivity` with
  temp `state_prod_change` (e.g. 0.10 = +10%), feeding the
  `lok_state_productivity_modifier` state dynamic modifier.
- **Coring**: a country's `potential_cores_array` plus a state flag
  `compliance_<XX>_@ROOT` (XX = 0..100 in steps of 10). The weekly loop in
  `common/on_actions/LOK_on_actions.txt` adds the core when compliance reaches
  the threshold; per-tag "now cored" hooks sit right after it. Tooltip keys:
  `state_core_threshold_set_<XX>`. Pattern: `custom_effect_tooltip` + hidden
  flag and `add_to_array` (see `KUS_add_state_to_coring_array`).
- **Substates**: state variable `substate_id`; `set_substate` (temp
  `substate_id_temp`) / `clear_substate`. Use Painter Substates for definitions,
  painted overrides and expansion rules. Keep journal grants in sync with
  core-based rules by ID and test both routes. Resolve control rules after
  ownership cleanup, then apply acquisition overrides. See the Painter manual.
- **State renames**: `rename_state_<suffix>` (KTZ, ROQ, KUS, BASILISK),
  painter-generated (see below).
- **Dynamic modifiers driven by focuses**: every value is a variable; focuses
  `add_to_variable`; tooltip "Modify §Y$NAME$§! by:\n...". See
  `agent_configuration/how_to_add_a_dynamic_modifier.md`; valid modifier
  names in `modifiers_list.txt`.
- **Bonuses that follow a unit** (`LOK_unit_presence_effects.txt`): add building
  levels once with `instant_build = yes`, store the number added on the state and
  remove exactly that number. Never remove and re-add them every day: without
  `instant_build` the levels are only queued, while the removal is immediate.
- **Corner popups**: the vanilla lower-right notifications (`interface/notifications/`) are filled by the
  engine only. No effect creates one (1.17 effects documentation). Use our replica, `lok_toast_push`
  (`common/scripted_effects/lok_toast_effects.md`), for minor news that needs no choice.
- **Script constants** live in `common/script_constants/` (per subsystem).
- Economy laws use vanilla IDs (`tot_economic_mobilisation`...) defined in
  `common/ideas/_economic.txt`.

## Diagnosing engine reports

- Match timestamps and game versions across the supplied log, current logs and
  the matching crashes folder. Identify the source actually inspected if the
  attachment is unavailable. Check the earliest parser error before chasing
  subsequent invalid tokens or treating the final stack frame as the cause.
- Group repeated errors by file and failing construct. Compare paths with this
  checkout, enabled mods and installed vanilla files before attributing errors.
  Keep unrelated third-party changes out of the patch. Report remaining errors
  separately and distinguish static validation from an in-game retest.
- Verify syntax in the installed version or a known working local example.
  Balanced braces and passing source checks do not prove that the engine accepts
  a scope, evaluates an eligibility condition or renders a tooltip correctly.

- Check enabled equipment definitions and their actual technology unlocks before choosing between fixed models and designer variants. For individually progressed builds, create one line per unit and verify progress after a game tick.

## Private sector and roster changes

For planned or market economy alternatives use economy_laws and lok_ps_share_base. Check both weekly selection and compatibility gates. Leave mobilization alone. When expanding numeric rosters, check array capacity, unused IDs, debug and appointment gates, map colors and sprite frame counts together.

## Lunar map changes

- Use playable disk pixels alone for paired longitude endpoints. A rectangular crop can include impassable rim arcs at both ends and silently route movement through them. Run both python agent_tools/validate_map.py and python agent_tools/validate_moon_map.py after geometry changes. The latter checks wrap endpoints, rims, MON and colonies.
- When a boundary changes, recompute coastal flags on both sides and supply all provinces of every affected state to Painter model placement, including unchanged members.
- Around a fixed circular enclave, redistribute neighbouring cells with seeds outside the circle. Radial compression can create thin crescents even when connectivity passes. Inspect the borders and check affected strategic regions for disconnected pieces.

## Unlocks and resource use from script

- To unlock a building or equipment for countries that get a special project in history, give a hidden
  technology (`allow = { always = no }`, see lok_space_center_tech) from the effect that sets the system up.
  Project output has no building unlock.
- `country_resource_cost_<resource>` is documented for the base game's resources only. Check any other
  resource, energy included, in game. `resource@X` is the surplus after our own use: add that use back
  before asking how much is available, and do not expect it to change within the same day.
