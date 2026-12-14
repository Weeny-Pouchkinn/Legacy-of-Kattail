# AGENTS.md — Legacy of Kattail

Total-conversion HOI4 mod: custom map (planet Flusion plus space/moon states),
custom cultures, species, productivity and coring systems, many `replace_path`s.
These rules apply to every agent (Claude Code via `CLAUDE.md`, ChatGPT/Codex
directly), as does `.agents/rules/hoi4-modding-guide.md`, the user's own rules:
read it before writing script or loc if your agent does not load it. The
user's current request wins over both files.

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
- The user often answers plans in one batch. For big content, propose a plan
  with open questions first; once answered, implement without re-asking.
- Shorthand in plans: prod = state productivity, pop = state population
  (manpower), PP = political power, WS = war support, authdem =
  authoritarian_democratic, coring array = `potential_cores_array`.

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

- `descriptor.mod` (HOI4 1.17): never touch its versions or `replace_path`
  entries unless asked. `common/ideas`, `common/decisions`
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
  population (and so productivity); read it with `state_population_k`.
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
  `substate_id_temp`) / `clear_substate`. `LOK_substate_colors_on_startup.txt`
  sets substates on control change for PRL, KUS and PLR.
- **State renames**: `rename_state_<suffix>` (KTZ, ROQ, KUS, BASILISK),
  painter-generated (see below).
- **Dynamic modifiers driven by focuses**: every value is a variable; focuses
  `add_to_variable`; tooltip "Modify §Y$NAME$§! by:\n...". See
  `modding_documentation/how_to_add_a_dynamic_modifier.md`; valid modifier
  names in `modifiers_list.txt`.
- **Script constants** live in `common/script_constants/` (per subsystem).
- Economy laws use vanilla IDs (`tot_economic_mobilisation`...) defined in
  `common/ideas/_economic.txt`.

## Generated or tool-owned content (do not hand-edit)

- `common/scripted_effects/LOK_rename_state_effects.txt` (painter, from
  `localisation/english/localized_state_names/` and
  `legacy_of_kattail_painter/painter_data/state_name_lists.json`).
- `# LOK PAINTER DEMOGRAPHICS BEGIN/END` blocks in `history/states/*.txt`
  (painter).
- `lok_khc_registry_generated.txt` (`tools/generate_khc_registry.py`). The OLC files
  (`lok_olc_effects.txt`, `lok_olc_guis.txt`, `lok_olc.gui`) are hand-maintained now: edit in
  place, never rerun the old generators in `plans/olc-space-logistics/`.
- The painter owns characters, flags, focus icons, state setup and names.
  Change those through it or its input files.

## Legacy of Kattail Painter (the map/data editor)

`legacy_of_kattail_painter/` is the mod's own Python/Tk editor, officially
named "Legacy of Kattail Painter". Layout:
- `Legacy of Kattail Painter.lnk` is the launcher.
- `agent_documentation/` is for agents.
- `painter_data/` holds the code, tests, assets, user manual (`README.md`),
  change journal (`MODLOG.md`) and save backups.

**When asked to work on the painter, read
`legacy_of_kattail_painter/agent_documentation/README.md` first.** It covers
the rules, architecture, module map, recipes, testing and pitfalls. Tools in
`tools/` import painter modules from `legacy_of_kattail_painter/painter_data`.

## Finding things cheaply

- **Working on a country: read `modding_documentation/countries/<TAG>.md`
  first.** It has path routing, branches with absolute coordinates, gating
  flags and where they are set, and the country's files. After changing that
  country's focuses, flags or files, run
  `python tools/country_overview.py <TAG> --write`, and add lasting path facts
  to its Notes section. Tags: `common/country_tags/`.
- Lookup tools (read-only, no ripgrep needed): `python tools/focus_info.py <ID>`
  (or `--find text`) instead of opening a tree; `python tools/id_check.py <id>...`
  for whether IDs are free; `python tools/focus_layout.py <TAG>` with `--grid`,
  `--free-near`, `--place X,Y --relative-to ID` or `--overlaps` for placement.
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

## Focus trees

- Positions are relative (`relative_position_id`); work from absolute x/y (the
  country overview has them) and keep trees tight without overlap.
- `cost` 1 = 7 days (35 days = 5). Every focus has `ai_will_do`.
- Gate path focuses on the path's country flag, not a gov group, plus
  `has_civil_war = no` where relevant; faction focuses use `cancel_if_invalid`.
- `complete_national_focus` ignores `mutually_exclusive`: block the other side
  with flags. `unlock_national_focus` completes a focus without its effects.
- `create_dynamic_country` countries do not match a `tag =` tree trigger: give
  them `load_focus_tree = { tree = X copy_completed_from = ROOT }`.

## Writing script

- Tabs; CRLF line endings; UTF-8 (no BOM) for script. Preserve each file's
  existing encoding and line endings when editing.
- Editing from a script: use Python with `newline=''` (plus
  `encoding='utf-8-sig'` for loc) and write back the same way. Never write mod
  files with PowerShell `Set-Content`, `Out-File` or `>`; they change the
  encoding.
- Check every new ID (focus, decision, event namespace+number, flag, variable,
  scripted effect/trigger, loc key, sprite) with `tools/id_check.py` before
  using it. Duplicate focus IDs are never acceptable, in any tree.
- Trace ROOT/FROM/PREV/THIS for every effect.
- For splinter governments, keep shared setup in a parameterless effect and
  write literal ideology, popularity, cosmetic tag and capital values in each
  event (see `events/WSF_events.txt`). HOI4 treated `ruling_party = $PARTY$` and
  `set_popularities = { $PARTY$ = 100 }` as an undefined ideology, parsed the
  `PARTY`/`COSMETIC`/`CAPITAL` arguments as invalid effects and skipped events
  `LOK_WSF.6`, `.8` and `.10` despite balanced braces (2026-12-14 game log).
- Less-known effects that exist: state decisions take `targets = { ... }`;
  `build_railway` takes `start_province`, `target_province`,
  `build_only_on_allied`; `set_compliance`, `set_resistance`.
- Hook periodic logic into existing loops (like the coring loop).
- Events: `add_namespace`, `is_triggered_only = yes`, bookkeeping hidden,
  verify pictures exist.
- Decisions with extra costs: `custom_cost_trigger` + `custom_cost_text`
  (`KEY`, `KEY_blocked`, `KEY_tooltip`, icon-first, no filler words:
  `£pol_power §Y50§! £infantry_equipment_text_icon §Y5000§!`), costs taken in a
  hidden `complete_effect`.

## Localisation

- UTF-8 **with BOM**, first line `l_english:` untouched, `:0` markers, CRLF.
- Always use three ASCII periods (`...`) for an ellipsis. Never use U+2026,
  which renders as `?` in game. Convert it even in pasted or user-supplied text.
- `custom_effect_tooltip` loc must **end** with `\n` and never start with one
  (proven in game 2026-12-05). Check: `python tools/fix_custom_tooltip_newlines.py --check`
  (`--write` fixes).
- Colours: §G good, §R bad, §Y names/values, §H highlighted.
- Text icons: `£pol_power`, `£command_power`, `£army_experience`,
  `£navy_experience`, `£infantry_equipment_text_icon`, `£manpower_texticon`.
- Name modifiers through existing keys: vanilla
  `localisation/english/modifiers_l_english.yml` (install) or the mod's
  `localisation/english/replace/lok_modifiers_l_english.yml`. Grep the exact
  case: `$MODIFIER_STABILITY_WEEKLY$` but `$economy_cost_factor$`.
- Never overwrite human-written loc.

## Validation (static only)

Report exactly what ran.

- Always: `python tools/check.py` (all files changed vs HEAD; pass `FILE ...`
  to limit it to yours). It runs `git diff --check`, brace balance, `<=`/`>=`,
  encoding and line-ending changes, loc BOM and duplicate keys, missing loc keys
  for focuses/decisions/events/tooltips, the tooltip newline rule, Python
  compile, and the validators matching the changed files or country (map
  changes: `validate_map.py`). It prints only new problems; problems already in
  HEAD count as pre-existing. Then review `git diff --stat` for unrelated edits.
- Validator failures are not compared with HEAD: map failures block unless
  proven pre-existing.
- `loc_analyzer.py` rewrites the tracked `loc_analysis_results.txt`; restore it
  afterwards, and expect false positives for event IDs inside focus rewards.
- Read a tool's source or `--help` before guessing its flags; most repair tools
  are dry-run by default.

## Project memory

- `modding_documentation/agent_memory/CURRENT_STATUS.md` is newest-first. Read
  only the top few sections, or grep for the subsystem. Do not read it whole.
  Entries before 2026-12-01 are in `CURRENT_STATUS_ARCHIVE.md` (grep only).
- `DECISIONS.md`: grep for the subsystem; never read it whole.
- Active plans: `modding_documentation/agent_memory/plans/<task>.md`.
- After substantial work, add a short entry at the top of CURRENT_STATUS (what
  changed, validation actually run, next step) and record real design decisions
  in DECISIONS. Facts and decisions only, no transcripts.
- Keep this file under about 1,500 words. New facts go in a subsystem doc or a
  country file, with at most a one-line pointer here.

## Finish

End with: what changed, files, important IDs, validation actually run,
uncertainties, and genuine follow-ups only.
