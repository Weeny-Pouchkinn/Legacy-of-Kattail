# TAI / CKG estates implementation — 2026-12-01

## Superseded implementation snapshot

This report records the initial implementation. The user subsequently rejected the
focus inlay, changed founding land to an equal split of TAI's starting territory
(except Tailsbaden), added a 50 PP revocation cost and reported the counter collision.
Current outcome, exact follow-up files and validation: [ckg-counting-fix.md](ckg-counting-fix.md).
The deleted inlay files listed below are historical, not current deliverables.

## Initial outcome (historical)

Source changes implemented; revised runtime behaviour awaits a fresh TAI campaign.
The user's 2026-12-01 error log exposed failed runtime advisor recruitment and an
oversized focus texture. Those source causes are corrected. Static passes do not
prove the UI now renders: no post-fix game/CWTools run has been performed.

## Milestones

- [x] Inspect branch, prior edits, local/native engine documentation and coupled content.
- [x] Implement Parliament permissions, estate establishment, settlement choices and State Actions.
- [x] Implement cabinet PMs and election mission.
- [x] Diagnose user log/screenshots and correct source causes.
- [x] Implement current scaling, regional grants, tyranny, last-state protection and concise drift tooltips.
- [x] Rename Maximilian's character/advisor/name IDs and create Benoibot.
- [x] Split inlay into engine-sized tiles; generate and inspect diagram preview.
- [x] Validate source/assets/references and update durable memory.
- [ ] Exercise the revised cabinet, estates and tiled focus inlay in a fresh game.

## Final design and behaviour

- Exactly 50% parliamentary support passes; below it, 43 diplomacy availability hooks,
  all 35 laws in the four existing government-law groups and outward-policy focuses
  are blocked. Existing other-country/game-rule conditions remain. Delayed scripted
  war replies give a war goal when Parliament does not approve the declaration.
- Pawlissier (101) and Chameownix (103) are unlocked at start without estates. Removed
  startup debug substates 78/538. Coronation needs four owned Crown states and grants
  each house two: Pawlissier 78/538; Chameownix 69/536 when owned, otherwise available
  Crown land. Mewtail (113) is Crown land, never a separate estate.
- Every subsequent establishment grants roughly one third of the owned, available
  Crown states in its associated region, rounded to the nearest state, minimum two.
  Core-state candidate lists are deduplicated. Small/lost regions fill the two-state
  minimum from other owned Crown land. Existing noble land is never automatically
  confiscated. Regional house focus hooks retain their requested mappings.
- Bayarn, Ludenclaw, Highclaw and Purrsen offer a demanding estate versus a less
  integrated ordinary autonomy_puppet, in CKG_estates.1–.4. Purrsen follows
  CKG_restore_purrsia. Release options transfer only owned regional Crown land,
  require relevant Crown territory and parliamentary approval, and cannot dismantle
  another house. Existing puppet configuration is retained where applicable.
- Let S be all states currently owned by the kingdom and N its established houses.
  Ordinary expected states = max(2, round(S/(N+1))). Bayarn/Ludenclaw/Highclaw multiply
  that unrounded share by 1.5; Purrsen multiplies it by 2 (+100%, explicitly requested).
  Example S=50, N=4: ordinary 10 states, demanding 15, Purrsen 20. Demanding houses
  start at 60% opinion; ordinary houses at 75%. Shortage loses 2/1 opinion points
  weekly respectively. A grant is separate from ongoing demands.
- One instant, free State Actions button grants Crown land to the selected house,
  or returns noble land to the Crown. A live owned-state count blocks revoking the
  final state. Any revocation costs ALL established houses 5 opinion percentage
  points, clamped to 0–100%; this replaces the earlier 10-point single-house penalty.
  A 30-day state flag blocks another transfer of that state only.
- Weekly opinion also includes generous holdings (+1), Crown/other-house dominance
  above 50% (-1) or above 75% (-2), or limited Crown power (+2) when no dominance
  penalty applies. A dominant house does not resent itself. Factory-weighted shares
  retain the existing model. State share governs land demands; factory share governs
  power and dominance. Pure refreshes never advance opinion.
- Land needs, drift and its component reasons are cached by the same calculation
  consumed by the existing TAI weekly pulse. Tooltips show the actual next weekly
  change, including 0/100% limits. Recalculation uses the existing owned-state scan,
  with no new worldwide recurring pulse. Transfers and establishments refresh
  immediately; other territory/industry changes refresh on the existing weekly pulse.
- The roster now says “Managing House [name]” at the top. SELECTED was removed.
  House/name/stats/portrait hovers expose concise opinion/drift reasons and current
  versus expected land. Internal grant selection, arrays and seat math are hidden
  from effect tooltips; explicit summaries describe the visible consequences.
- PMs are six cabinet-only character/advisor tokens in the existing head_of_gov
  slot (current label: Head of Government). Their exact old spirit bonuses are
  preserved as traits. All six proxies are recruited in TAI history, not at runtime.
  Appointments activate the advisor and maintain CKG_pm_* flags; decisions and
  scripted localisation use those flags, avoiding invalid has_idea queries. Clearing
  checks the actual hired character role before deactivating. No manual hiring/firing.
  Elections use CKG_parliamentary_election, a visible recurring 365-day mission.
- Per explicit user correction, TAI_Maximilian_Schwarz was renamed to
  TAI_Maximilian_von_Pawlissier (character, advisor token, name key and history
  reference). His existing image/sprite asset names remain stable. He heads house
  101. Added male Macaquian house head TAI_Benoibot_von_Goridolf for house 109,
  using the registered GFX_leader_unknown silhouette until supplied artwork.
  Klaus Chameownix remains mapped to his existing portrait: the source artwork
  itself is a generic cat placeholder. No replacement Klaus artwork was supplied.
- The native focus inlay outlines the exact 279 starting-owner unification states /
  3094 provinces, with 50 territorial/completion routes and all 67 substantive foci.
  Routes can go upward. No completion prerequisites were added, per the user's
  explicit answer. The empty CKG_background dummy was removed, its old art retained.
  The full 2600×2100 diagram is now nine DXT5 RGBA tiles, each axis at most 1024,
  retaining positions/resolution while avoiding the logged MAX_TEXTURE_SIZE failure.
  Map inputs are read-only; generator dry run is the default.
- Two additional local log causes were corrected: the startup global-death-display
  helper now runs in TAI country scope, and lok_country_superweapon_defense is in
  synchronized_dynamic_tokens. No map, unit deployment or external Toolpack source
  was modified. Corrected the existing CKG demand text's invalid King Mewtail token.

## Important identifiers

- Namespace/events: CKG_estates.1, .2, .3, .4.
- Cabinet tokens: CKG_Eliaw_Brawnner_PM, CKG_Loris_PM, CKG_Rex_PM,
  CKG_Growlzi_PM, CKG_Pawllas_PM, CKG_Meorner_PM and corresponding *_trait IDs.
- PM flags: CKG_pm_eliaw_brawnner, CKG_pm_loris, CKG_pm_rex,
  CKG_pm_growlzi, CKG_pm_pawllas, CKG_pm_meorner.
- Permission/action: CKG_has_parliamentary_support, CKG_estate_action_visible,
  CKG_estate_action_enabled, CKG_state_estate_click, CKG_estate_transfer_cooldown.
- House collections: CKG_established_noble_house_array, CKG_demanding_houses_array,
  TAI_unlocked_noble_house_array; existing 101–112 IDs retained.
- Scaling/drift: CKG_update_estate_demands_and_drift, CKG_kingdom_states,
  CKG_ordinary_estate_share, CKG_estate_{share,drift,land_drift,balance_drift,
  limit_drift,dominance}_array; tuning in constant:ckg_estates.*.
- UI: CKGGetSelectedEstate, CKGGetEstateLandDrift, CKGGetEstateBalanceDrift,
  CKGGetEstateLimitDrift, CKGGetDominantEstateName, CKGGetEstateLastState.
- Inlay: CKG_focus_background / CKG_focus_background_window;
  GFX_CKG_focus_herzlands plus eight row/column suffix sprites.
- Renamed character: TAI_Maximilian_von_Pawlissier; new character:
  TAI_Benoibot_von_Goridolf. Removed SELECTED localisation/UI binding.

## Validation actually performed

- `python agent_tools/validate_ckg.py`: passes Parliament boundary/43 hooks/35 laws,
  regional-third grants, N+1 scaling and 1.5×/2× demand contracts, shared tyranny,
  live last-state guard, drift cache/array initialization, local cooldown, four
  settlement choices, six history-registered cabinet proxies, election mission,
  BOM/localisation/renamed heads, 67 icons, 279 states/50 routes and nine texture tiles.
- `python -m py_compile agent_tools/validate_ckg.py agent_tools/generate_ckg_focus_background.py agent_configuration/memory/plans/olc-space-logistics/gen_state_actions.py`: passes.
- `python agent_tools/validate_map.py`: passes: 21515 provinces, 20926 state-assigned
  provinces, 413 strategic regions, no X crossings. Map sources unchanged.
- `python agent_tools/generate_ckg_focus_background.py --write --preview work/tai-ckg-estates/focus_preview.png`:
  generated dedicated art/definitions; diagram visually inspected, not an engine screenshot.
- State Actions generator previously run: eight action types / 36 possible-slot
  copies, preserving the original seven actions. Generated binding/effect reviewed.
- `loc_analyzer.py`'s `load_all_defined_keys` and `parse_yml_file` used read-only;
  relevant token references and BOM/header checked. No diagnostic output overwritten.
- Duplicate new CKG effect/trigger/character/scripted-loc IDs checked across their
  databases. Changed source blocks checked with the repository parser. Searched
  for stale PM idea checks, runtime recruitment, SELECTED bindings, old demand
  constants and renamed character references. Old portrait asset IDs intentionally remain.
- `git -c core.fsmonitor=false diff --check`, `git -c core.fsmonitor=false diff --stat`
  and task diffs reviewed, including a task-only diff against pre-edit snapshots.
  Unrelated existing work, including KUS changes, retained. Only existing newline notices.

## Log evidence, unresolved issues and next action

Read `Documents/Paradox Interactive/Hearts of Iron IV/logs/error.log`, snapshot
mtime 2026-12-01 18:04:06 (host log time, not a new verification run). It reported
runtime recruit_character warnings, invalid CKG PM has_idea references, missing
advisor tokens and the oversized CKG texture. The corrections above address their
source causes; a fresh log after relaunch is needed to establish runtime success.

Remaining log findings include external Workshop descriptor/Toolpack errors;
Loxian model texture lookup failures; large province bounding boxes for 21455 and
21477–21481; KRO's unowned capital 1044 (currently owned by KKN); several foreign
starting unit deployments. These need separate model/map/history investigation,
not invented ownership/capital changes. The map validator does not test the engine's
province bounding-box limits, so its pass does not resolve those warnings.
Pre-existing missing CKG_event.5 / dormant CKG_pretree.6 localisation and dormant
non-TAI entry branches remain outside this implementation. The declared 1.17.*
supported_version and existing 1.15.* descriptor version were left unchanged.

Next: restart with a fresh TAI game (new history-registered advisors are required),
form the kingdom, inspect PM slot/bonuses, hover each estate, establish a regional
house, try revoking its final state, check all-house -5 and individual 30-day flags,
verify Parliament below/at 50%, observe election recurrence, exercise all four
settlement choices, and inspect inlay scroll/zoom/offsets and a fresh error log.
No assistant-run game/CWTools validation was performed.

## References used

- `agent_configuration/rules/hoi4-modding-guide.md`, `agent_configuration/copilot_instructions.md`.
- Local wiki scope/variable/scripted-GUI/localisation references under
  `agent_configuration/references/wiki_doc/`, including Scopes: any_owned_state count.
- Installed 1.17 engine `documentation/effects_documentation.md`:
  activate_advisor, deactivate_advisor, recruit_character, round_variable;
  `triggers_documentation.md`: is_hired_as_advisor.
- Installed `common/focus_inlay_windows/documentation.md` and
  `interface/nationalfocusview.gui`; repository KTZ native inlay example.
- Existing State Actions generator and TAI seat/estate scripts.

## Exact task files

- `common/characters/CKG_prime_ministers.txt`
- `common/characters/TAI - Tailsbaden.txt`
- `common/country_leader/CKG_prime_minister_traits.txt`
- `common/decisions/CKG_decisions.txt`
- `common/decisions/categories/lok_general_decision_categories.txt`
- `common/focus_inlay_windows/CKG_focus_background.txt`
- `common/ideas/00_lok_economy_laws.txt`
- `common/ideas/_economic.txt`
- `common/ideas/_manpower.txt`
- `common/ideas/lok_CKG_ideas.txt`
- `common/national_focus/CAT_KINGDOM.txt`
- `common/national_focus/TAI.txt`
- `common/on_actions/LOK_on_actions.txt`
- `common/script_constants/CKG_estates_constants.txt`
- `common/scripted_effects/CKG_estates_effects.txt`
- `common/scripted_effects/LOK_scripted_effects.txt`
- `common/scripted_effects/TAI_estates_scripted_effects.txt`
- `common/scripted_effects/lok_state_actions_effects.txt`
- `common/scripted_guis/TAI_estates_scripted_gui.txt`
- `common/scripted_guis/lok_state_view_stuff.txt`
- `common/scripted_localisation/CKG_estates_scripted_loc.txt`
- `common/scripted_localisation/LOK_scripted_localisation.txt`
- `common/scripted_localisation/TAI_scripted_localisation.txt`
- `common/scripted_triggers/CKG_estates_triggers.txt`
- `common/scripted_triggers/diplomacy_scripted_triggers.txt`
- `common/scripted_triggers/lok_state_actions_triggers.txt`
- `common/synchronized_dynamic_tokens/synchronized_dynamic_tokens.txt`
- `events/CKG_estates_events.txt`
- `events/CKG_events.txt`
- `gfx/interface/TAI_estates/CKG_focus_herzlands.dds`
- `gfx/interface/TAI_estates/CKG_focus_herzlands_0_1.dds`
- `gfx/interface/TAI_estates/CKG_focus_herzlands_0_2.dds`
- `gfx/interface/TAI_estates/CKG_focus_herzlands_1_0.dds`
- `gfx/interface/TAI_estates/CKG_focus_herzlands_1_1.dds`
- `gfx/interface/TAI_estates/CKG_focus_herzlands_1_2.dds`
- `gfx/interface/TAI_estates/CKG_focus_herzlands_2_0.dds`
- `gfx/interface/TAI_estates/CKG_focus_herzlands_2_1.dds`
- `gfx/interface/TAI_estates/CKG_focus_herzlands_2_2.dds`
- `history/countries/TAI - Tailsbaden.txt`
- `interface/CKG_focus_background.gfx`
- `interface/CKG_focus_background.gui`
- `interface/TAI_estates.gui`
- `interface/lok_state_actions.gui`
- `localisation/english/CKG_estates_l_english.yml`
- `localisation/english/CKG_l_english.yml`
- `localisation/english/TAI_estates_l_english.yml`
- `localisation/english/characters_l_english.yml`
- `agent_configuration/memory/CURRENT_STATUS.md`
- `agent_configuration/memory/DECISIONS.md`
- `agent_configuration/memory/plans/olc-space-logistics/gen_state_actions.py`
- `agent_configuration/memory/plans/tai-ckg-content-audit.md`
- `agent_configuration/memory/plans/tai-ckg-estates-implementation.md`
- `agent_tools/generate_ckg_focus_background.py`
- `agent_tools/validate_ckg.py`
