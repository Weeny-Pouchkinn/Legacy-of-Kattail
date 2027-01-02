## Writing script

- Never use parameterized scripted effect or scripted trigger calls anywhere in this mod. Use parameterless calls with `= yes` and explicit variables, or inline the native effects. Never pass named argument blocks or use `$PARAM$` substitution in scripts.
- Tabs; CRLF line endings; UTF-8 (no BOM) for script. Preserve each file's
  existing encoding and line endings when editing.
- Never use `sed -i` on mod files in Git Bash: it turns the whole file from CRLF to LF.
- Editing from a script: use Python with `newline=''` (plus
  `encoding='utf-8-sig'` for loc) and write back the same way. Never write mod
  files with PowerShell `Set-Content`, `Out-File` or `>`; they change the
  encoding.
- Check every new ID (focus, decision, event namespace+number, flag, variable,
  scripted effect/trigger, loc key, sprite) with `agent_tools/id_check.py` before
  using it. Duplicate focus IDs are never acceptable, in any tree.
- Trace ROOT/FROM/PREV/THIS for every effect.
- An event that reschedules itself from its `immediate` with `hours = 1` fires again within the same hour
  (72 runs in one hour in game.log, 2027-01-01). Avoid hourly loops: use as few, widely
  spaced events as the feature allows (user preference).
- Loops use `while_loop_effect`, not `while`. Capitals use `set_capital = { state = ID }`,
  not a bare ID. The engine rejects both short forms (2026-12-24 error.log).
  `check.py` flags them.
- Run `set_nationality = { target_country = X character = Y }` in the country that owns the
  character, not the recipient. Called from a new dynamic country it logged "Invalid
  character" (2026-12-24). If the character already has a country_leader role, follow with
  `promote_character` in the recipient instead of adding a second role.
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
  verify pictures exist. GFX_report_event_generic_diplomacy is used by several
  events but defined neither here nor in vanilla. Use GFX_report_event_generic_handshake.
- Decisions with extra costs: `custom_cost_trigger` + `custom_cost_text`
  (`KEY`, `KEY_blocked`, `KEY_tooltip`, icon-first, no filler words:
  `£pol_power §Y50§! £infantry_equipment_text_icon §Y5000§!`), costs taken in a
  hidden `complete_effect`.

For equipment gated by both research and a special project, check both completion orders and country history grants. Keep the unlock independent of optional template rewards. The fixed armor regression check in agent_tools/validate_fixed_armor.py covers this pattern and checks the corresponding technology sprites, equipment pools and national defaults.

## Scope, selection and persistent state
- A bare on_startup effect has no scope (validate_startup.py checks it). Enter a concrete state or country
  before calling a scripted effect. For a single global pass use one stable
  scope and explicit targets inside the effect, avoiding a call per state.

- Check the scope of each callback independently. In advisor on_add and on_remove,
  explicitly enter the intended country before checking its flags, changing national
  arrays or firing country events. The 2026-12-18 log rejected has_country_flag and
  country_event at the callback root. A fixed tag only suits a fixed beneficiary.
  Test appointment, replacement, dismissal, death and scripted loss separately.
- In random_list, never put trigger directly inside a weighted entry. The game
  parsed it as an effect and ignored eligibility (2026-12-18 log). Give excluded
  entries zero weight with modifier = { factor = 0 NOT = { <eligibility> } }.
  See vanilla BUL_scripted_effects.txt, BUL_tsars_destination.
- Filter both the event type and its targets. Handle an empty pool explicitly.
  Reset the selection before drawing, remove a first pick before drawing a distinct
  second one and recheck membership before committing flags, cooldowns or rewards.
  Test zero, one and several candidates, including an excluded candidate.
- For recurring missions, keep the restart independent of whether an event fired.
  Share the dispatcher with any debug action. Keep debug controls in the debug
  category. Persist selected IDs across event choices and protect unresolved
  choices against another dispatch. Test quiet cycles and cooldown boundaries.
- For conditional transfers, check the old holding count before mutation. Keep
  setup grants separate from paid or opinion-changing actions. Recompute derived
  values after the batch. Test below, at and above each threshold, including loss.
- Check has_event_target before clearing optional saved targets. Exercise branches
  that never create them. Search debug events and decisions for stale callers
  whenever removing or renaming an effect.
- Register custom modifier tokens read via modifier@ exactly once in
  common/synchronized_dynamic_tokens/synchronized_dynamic_tokens.txt. Check the
  startup log for dynamic token warnings. Apply modifiers before normalization
  and rounding. Use unrounded values for thresholds and rounded values for display.
- Register every mod building, unit and equipment type that variables read by token in that file too
  (2027-01-02 error.log). The allowed block of a decision rejects is_debug and has_country_flag, also inside a
  scripted trigger such as is_herzlands_warlord: put them in visible.
- error.log also collects live reloads while the game is open. After a reload, "Unexpected token" in common/ideas, a missing
  new sound effect and "not a province building type" for a new building are not script errors: those databases only fill at
  launch. Compare with the time of the launch and ask for a restart before changing working script.
  recruit_character logs an error outside history files: use create_country_leader.

- For delayed diplomatic offers, recheck eligibility at delivery and acceptance. Gate irreversible transfers on confirmed success and clear pending flags on refusal or invalidation.

## Scripted map modes

- A layer’s color block is a trigger (vanilla common/map_modes/documentation.md).
  Check its return condition separately from RGB, alpha and thickness. Resetting
  those values alone did not clear Species outlines when switching to Substates.
  An explicit alpha > 0 trigger also failed in that transition. Test switching
  between modes as well as opening each mode on its own.
- create_dynamic_country gives the new country the cores of the tag it copies. Never remove them again: the real tag lost its cores too (user test). Use copy_tag = BPT, the blank template, then add cores, inherit_technology and the species idea (KKN_set_up_colony). Characters its tag recruits in history are gone after the first such country, and recruit_character after game start does not work on it either (user test). Use create_country_leader in a later event, or better a real tag that recruits them in history (FKN).
- Journal decisions stay visible before they can be taken. Put progress flags, dates and wars in available, with a custom_trigger_tooltip for each flag. Keep visible for the wrong ideology path, targets that are gone and finished steps.
- When a script edits decision blocks, handle one-line visible = { ... } first. A lazy multi-line pattern runs past it and deletes the fields that follow. Compare the sub-blocks with git HEAD afterwards.
- Before exempting a country through a shared trigger, check every caller. lok_waits_for_herzlands_content also switched off the generic wars, so adding CLE to it would have left CLE without targets. Split the trigger by meaning.
- Unlock follow-up decisions by who holds the states (ownership, puppet, ally), not by flags set in peace or capitulation hooks. Console annexations and unplanned transfers skip those hooks.
- Never block a repeatable decision with a flag that only an event answer clears. An unanswered event then blocks it silently.
- After writing script, run agent_tools/validate_oshia.py or grep new trigger names in the game documentation. An invented trigger only shows in error.log.
- An @constant used without a definition in the same file fails silently. validate_oshia.py checks the world war files.
- Dynamic countries match original_tag of the nation they come from. Decisions meant only for the real nation need allowed = { tag = X }.
- Every nation on the map needs a list in common/names, without REPLACE_ME names. Run agent_tools/validate_names.py.
- any_country_with_original_tag and its relatives need original_tag_to_check, and silently match nothing without it. For a tag that is not fixed use any_country with original_tag = event_target:x (LOK_release_effects.txt). validate_solakea.py checks this.
- An event window stays open for days, so two nations can answer the same question. Recheck the state of the world in the option, not only in the decision that sent the event.
- State IDs in old lists or old commits may have moved or been split (324 went from the Khaganate to Pawtique). Check the owner and compare the provinces before reusing a list. For borders the user designed, look for an earlier list in git instead of deriving one from nations.
- In targeted decisions visible and available run every frame for every target. Put state and country searches in target_trigger or target_root_trigger (once a day) and keep flags in visible. If a week of delay is fine, fill an array in on_weekly and use it as target_array (lok_update_release_candidates). validate_performance.py checks this.
- highlight_states_trigger runs for each of the 1,911 states for every visible decision. Never search a global array or loop in it. Start with the check that rejects most states, such as is_core_of or is_owned_by.
- Hovering a decision evaluates its effects, hidden_effect included. Put loops over many states in a hidden event fired from it, and loop over an array with for_each_scope_loop instead of every_state with is_in_array.
- Strategic resources (stratres) are shelved, not removed. Search for SHELVED before touching them.
- A validator should test the repaired content, not file hashes, line distances or the file a sprite happens to be in. Those break on unrelated later work.
- Script written by a generator must be changed in the generator. Diff its output against the repo before rerunning it, later hand edits may be missing.

## Release and AI construction lessons

- `release` and `release_puppet` remove the releaser's own cores from all core states of the released
  nation, also from land it keeps. Use lok_release_real_occupation_puppet, which gives them back.
- A beaten nation that keeps its cores can be released by anyone who later holds the land. Remove its
  cores when its story is over.
- `building_target` never counts power plants or reactors as done and outranks railways, supply hubs and
  air bases. Prefer `build_building`, and always set `abort_when_not_enabled = yes`.
- A new unit type is unused by the AI until a target template in common/ai_templates contains it.
- Division templates: one battalion group per regiment column (guns get their own column), support companies fill rows from y = 0 without gaps or shared slots. Check with python agent_tools/audit_division_templates.py.

- To compare a country stored in a variable with a scope, use var:x = { tag = FROM } behind has_variable = x. Vanilla does this, and
  never writes check_variable = { x = FROM }.
- PREV.PREV does not reach the scope two levels up inside nested effect scopes (it gave a country instead of a state).
  Use save_event_target_as in the outer scope and event_target: in the inner one.
