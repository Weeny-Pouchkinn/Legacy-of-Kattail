# Potential bare English localisation (2026-12-03)

Audit only: no gameplay or localisation was changed. The strongest immediate
repair targets are TAI's missing focus/tooltip text, Droogian journal labels,
called AUR/CKG/journal events, PAW/FRA focus names, and shared UI tooltips.

**482 distinct keys across 502 source references** have no English definition in
the mod, installed vanilla or the repository's vanilla-localisation reference.
These are source candidates, not 482 confirmed on-screen failures. Some objects
are dormant, hidden by other rules, superseded or selected only dynamically.
The complete inventory is [candidates.csv](candidates.csv); filter `status` to
`missing_candidate` for this shortlist. Other statuses retain excluded/review
material instead of silently treating it as broken text.

## Scope and evidence

- Scanned 4,221 `.txt`/`.gui` source files under `common`, `events`, `history`,
  `interface` and `map/strategicregions`; all parsed with the repository parser.
- Indexed 52,183 distinct mod English keys from 106 localisation files, plus
  131,811 installed-vanilla and 129,087 repository-reference English keys.
- Checked 21,643 reference records, including implicit focus/decision/idea/unit/
  technology/trait/modifier labels, explicit tooltips, events, scripted
  localisation, GUI text, ideology and selected database text, and `$...$` aliases.
- Saved 8,594 non-resolved/review/fallback records in the CSV. Counts refer to
  reference records unless explicitly labelled as unique keys. A key may occur
  in more than one status; do not sum distinct-key counts across statuses.
- [evidence.json](evidence.json) contains counts, source hashes, localisation
  format issues, duplicate statistics, declared scripted functions and baseline.
  CSV paths are relative to the mod root; line numbers are one-based.
- Actual checkout: `new-muno-xenon`, with pre-existing edits. The instructions'
  named branch was not checked out. Installed launcher: **1.20.1.0**; descriptor
  declares **supported 1.17.*** and **version 1.15.***. Neither was modified.
  See [descriptor.mod](../../../descriptor.mod) and the installed
  `launcher-settings.json:4-5`. Vanilla availability on 1.17 is not established.

## Findings and proposed repair order

Priority reflects exposure evidence, rather than the size of the generated list.
Every absence below is verified against the three English key indexes. Actual
rendering and campaign reachability still require an engine check.

| ID / priority | Finding and precise source | Proposed repair / acceptance check |
|---|---|---|
| L01 / first | TAI focus title `TAI_a_new_monarchy` is missing although its description exists. Its reward references missing `TAI_a_new_monarchy_effect`; the alternative heir focus references missing `TAI_the_legitimate_heir_trigger`. Sources: [TAI.txt:221](../../../common/national_focus/TAI.txt#L221), [:250](../../../common/national_focus/TAI.txt#L250), [:142](../../../common/national_focus/TAI.txt#L142), [TAI_l_english.yml:63](../../../localisation/english/TAI_l_english.yml#L63). | Add an approved title and accurate mechanical tooltips after tracing the existing rewards/condition. Inspect both heir paths and hover the reward and requirement. Do not invent dynastic narrative. |
| L02 / first | Missing decision names `DRO_seize_our_lands_in_north_oshia`, `DRO_seize_all_our_lands_in_north_oshia`, `ROQ_reorganize_the_east`; both DRO decisions also reference missing `_tooltip` keys. Sources: [journal:2053](../../../common/decisions/lok_journal_entries.txt#L2053), [:2072](../../../common/decisions/lok_journal_entries.txt#L2072), [:2107](../../../common/decisions/lok_journal_entries.txt#L2107), [:2126](../../../common/decisions/lok_journal_entries.txt#L2126), [:3189](../../../common/decisions/lok_journal_entries.txt#L3189). | Add names and requirement text matching the actual state/ownership conditions. Check the visible journal cards and disabled-state hovers. These are database decisions; no separate call reference is required for their cards to appear. |
| L03 / first | Called events lack complete text: `AUR_event.41.{t,d,a}` and `CKG_event.5.{t,d,a}`. Sources: [AUR event:1178](../../../events/AUR_events.txt#L1178), caller [AUR decisions:195](../../../common/decisions/AUR_decisions.txt#L195); [CKG event:206](../../../events/CKG_events.txt#L206), caller [general decisions:37](../../../common/decisions/lok_general_decisions.txt#L37). | Supply approved titles/options, and approved descriptions or valid empty descriptions. Exercise each calling decision; verify both popup and event history. |
| L04 / first | Journal events contain **42 missing text references**. `LOK_DRO.1` alone lacks its title, description and both choices; it is called at [journal events:136](../../../events/LOK_journal_events.txt#L136), defined at [:329](../../../events/LOK_journal_events.txt#L329). Other DRO events are also called from [decisions:2100](../../../common/decisions/lok_journal_entries.txt#L2100) and [:2204](../../../common/decisions/lok_journal_entries.txt#L2204). | Repair this chain as one batch so later popups are not left bare. Inventory all keys from this file in the CSV, preserving intentionally shared option keys. Do not fill missing lore automatically. |
| L05 / first | **PAW: 79 missing focus titles and 19 idea names. FRA: 25 focus titles and four idea names.** Examples: [PAW.txt:359](../../../common/national_focus/PAW.txt#L359), [PAW ideas:3](../../../common/ideas/lok_PAW_ideas.txt#L3), [FRA.txt:1644](../../../common/national_focus/FRA.txt#L1644), [FRA ideas:39](../../../common/ideas/lok_FRA_ideas.txt#L39). Both trees have explicit matching-country selection modifiers at [PAW:4](../../../common/national_focus/PAW.txt#L4) and [FRA:4](../../../common/national_focus/FRA.txt#L4). | Prioritise names exposed in initial country selection/tree/spirit screens, then reward-granted spirits. Reuse any existing approved names rather than mechanically turning identifiers into production prose. |
| L06 / first | **113 event text references** are absent overall: 30 titles, 31 descriptions and 52 options (111 unique keys; two option references reuse a key). FRA accounts for 46 references, journal for 42, CKG for six; NAV/PTQ/SOB four each; AUR/CRE three each; ROQ one. Examples: [FRA events:167](../../../events/FRA_events.txt#L167), [CRE events:5](../../../events/CRE_events.txt#L5). | Separate directly called/triggered events from dormant stubs before writing narrative. L03/L04 are subsets of this total, not additional failures. `CKG_pretree.6` has missing text but no external direct caller was found; do not equate it with called `CKG_event.5`. |
| L07 / first | Missing custom UI hovers `after_kaiser_arrival_tooltip` and `sh_fighter_equipment_desc`: [topbar.gui:679](../../../interface/topbar.gui#L679), [countrytechtreeview.gui:2911](../../../interface/countrytechtreeview.gui#L2911). Four more missing pdx-tooltip tokens are retained for review: `CANCEL` and the three `FE_*_TOOLTIP` country-list tokens. | Repair the two custom hovers after tracing what their controls represent. Compare the other four with engine-populated vanilla UI before treating them as missing authored text. |
| L08 / next | Eight missing research-bonus labels occur at 11 rewards: `AUR_artillery_research_bonus`, `AUR_engineering_support_bonus`, `AUR_tank_research_bonus`, `KUS_electronic_bonus`, `landing_bonus`, `military_police_bonus`, `naval_bonus`, `paratroopers_bonus`. Sources include [AUR:4178](../../../common/national_focus/AUR.txt#L4178), [:4220](../../../common/national_focus/AUR.txt#L4220), [:4279](../../../common/national_focus/AUR.txt#L4279), [KUS:4031](../../../common/national_focus/KUS.txt#L4031). | Give bonuses concise labels consistent with their actual research categories. Check focus reward hover and the applied research bonus. |
| L09 / next | Missing applied estate-modifier name `noble_house_substate_modifier`: [definition:376](../../../common/dynamic_modifiers/LOK_dynamic_modifiers.txt#L376), [grant:225](../../../common/scripted_effects/CKG_estates_effects.txt#L225). Four custom modifier labels are absent: `lok_country_weekly_productivity_regen`, `lok_state_weekly_productivity_regen`, `lok_ps_growth_no`, `lok_infra_growth_no`, at [definitions:79](../../../common/modifier_definitions/lok_modifier_definitions.txt#L79), [:86](../../../common/modifier_definitions/lok_modifier_definitions.txt#L86), [:323](../../../common/modifier_definitions/lok_modifier_definitions.txt#L323), [:338](../../../common/modifier_definitions/lok_modifier_definitions.txt#L338). | Check actual state/spirit modifier breakdowns, then add truthful display labels where these modifiers are intended to be visible. Internal control modifiers may need presentation suppression rather than explanatory prose. |
| L10 / next, availability-dependent | Nine equipment/archetype names and three unit names are missing. Custom examples: `lok_heavy_icbm_equipment`, `_0`, `ship_hull_ballistic_submarine`, `paluush_armor_equipment`, `paluush_armor_0`, `space_motorized_equipment`, `_0`, `space_infantry`, `bus`. Sources: [nukes:3](../../../common/units/equipment/nukes.txt#L3), [submarine hull:215](../../../common/units/equipment/ship_hull_submarine.txt#L215), [space infantry:7](../../../common/units/astronauts.txt#L7), [bus:2](../../../common/units/bus.txt#L2). | Verify generic and country-specific equipment-name fallback, project unlocks, production lists, stockpiles and division designer. The remaining hull/unit tokens are legacy vanilla-style entries and require version/DLC/availability review. |
| L11 / reachability review | **111 technology names, seven trait names, 51 idea names, four dynamic-modifier names and three opinion-modifier names** are absent. These totals include L05/L09. Examples of lower-confidence cases: old air/naval techs; `ROQ_reclamation_support`; `KUS_alliance_opinion`, `KUS_roapokian_alliance_opinion`, `KUS_declined_union`. See [ROQ modifier:5](../../../common/dynamic_modifiers/ROQ_reclamation_dynamic_modifiers.txt#L5), [opinion modifiers:21](../../../common/opinion_modifiers/LOK_opinion_modifiers.txt#L21). | Trace selection, unlock and application before creating text. The three KUS opinion names and ROQ modifier had definition-only exact matches in active source searches. Several old food/IPF spirits are also definition-only. Dynamic/meta use remains possible; do not delete them on that evidence. |
| L12 / deferred tree content | Of the 140 missing focus titles, **MEW has 19**, **ELO has 15**, and `TAK_BIRD` has one `new_focus`. MEW's tree has `country = { factor = 0 }` and no direct external `MEW_TREE` reference was found: [MEW:1](../../../common/national_focus/MEW.txt#L1). ELO's branch is gated by `ELO_hope_blazes` at [ELO:302](../../../common/national_focus/ELO.txt#L302); the only setter found is [debug decision:576](../../../common/decisions/lok_debug_decisions.txt#L576). | Keep these in the backlog; do not present them as established normal-campaign exposures. No debug gate or tree-assignment change is part of this audit. |
| L13 / next | Four localisation format warnings: an unclosed quote on `fascists_in_government` at [diplomacy replacement:3](../../../localisation/english/replace/lok_diplomacy_l_english.yml#L3); text `- Liberale` outside the quoted PAW party-long value at [parties:222](../../../localisation/english/parties_l_english.yml#L222); empty `WUW_ideas_l_english.yml` has neither BOM nor header. | Repair the two authored lines without changing their intended wording. The WUW file is empty and supplies no keys, so its two format warnings are not evidence of visible missing text. No broader parser fallout was asserted. |

## Additional substitutions and scripted text

- **Malformed scope interpolation:** `CKG_pretree.3.d` contains `[FROM]`, while
  the same paragraph uses `[From.GetName]`. Source:
  [CKG_l_english.yml:143](../../../localisation/english/CKG_l_english.yml#L143).
  The event is called by [CKG_decisions.txt:117](../../../common/decisions/CKG_decisions.txt#L117).
  Inspect the sender's displayed name; use an explicit name getter after scope
  confirmation. This is separate from the 482 absent-key candidates.
- **Removed vanilla scripted-function dependency:** five faction strings call
  `[ROOT.GetCountryContinent]` at
  [factions_l_english.yml:375](../../../localisation/english/factions_l_english.yml#L375).
  The function is absent from the mod's `defined_text` names but exists in
  installed vanilla `common/scripted_localisation/00_scripted_localisation.txt:2066`.
  The mod replaces that directory. This is a credible unresolved-function risk;
  inspect whether these faction-goal labels are reachable and use a
  setting-appropriate function rather than blindly importing vanilla geography.
- **Two unresolved static aliases:** `$TAI_militarist_name$` at
  [TAI_l_english.yml:53](../../../localisation/english/TAI_l_english.yml#L53)
  differs from the existing `$TAI_militarists_name$` used in the same string;
  `$BLASTERIAN_CANAL$` is absent at
  [lok_misc_l_english.yml:299](../../../localisation/english/lok_misc_l_english.yml#L299),
  beside `BLASTERIAN_CANAL_NOT`. No active direct reference to the containing
  TAI tooltip or canal string was found. Correct aliases only after confirming
  the intended existing key; do not invent a new duplicate name.
- `[GetDateStringNoHourLong]` in
  [LOK_decisions_l_english.yml:226](../../../localisation/english/LOK_decisions_l_english.yml#L226)
  needs runtime/scope review. The name is mentioned in installed
  `documentation/dynamic_variables_documentation.md:985` as a date-formatting
  facility, so absence from the generic object/function index does **not** prove
  it invalid. This audit does not prescribe a speculative replacement.

## Exclusions that matter

| Status | References / unique keys | Interpretation |
|---|---:|---|
| `generated_branch_review` | 3,079 / 2,453 | Species/minority/strategic-resource/wonder lookup branches, not 2,453 demonstrated active failures. No missing key had a direct token reference outside scripted localisation, and a targeted scan of literal `set_variable` assignments in history/effects/events/on-actions found no assignment selecting a missing generated label. Indirect variable/array/meta selection was not proven safe. |
| `gui_template_review` | 202 / 77 | Includes `Maus`, `REPLYTEXT`, `STATE_NAME_TEST`, nudge labels and other template text the engine may replace. These require control-specific runtime inspection. No bulk localisation additions. |
| `scripted_data_review` | 27 / 25 | Sprite IDs and `_dead` suffixes deliberately returned by scripted localisation. They are data, not automatically player-facing missing labels. |
| `literal_review` | 10 / 10 | Plain words returned directly by scripted localisation. The absence of a separate key is not enough to call these bare localisation. |
| `debug_review` | 52 / 52 | Debug files, debug identifiers and test categories. Not all normal-campaign exposures. ELO's debug-gated branch is discussed separately in L12. |
| `hidden_reference` | 4 / 4 | Hidden events/idea bookkeeping; retained for tooltip-context review rather than counted as visible failures. |
| `optional_description` | 390 / 390 | Missing implicit descriptions, including decision descriptions that can legitimately be omitted. Not equivalent to missing visible names. |
| `substitution_review` | 533 / 155 | Mostly engine-supplied `$COUNTRY$`, `$COST$`, `$NUM$` parameters. Missing static aliases are discussed above; do not define every parameter as a localisation key. |
| `identity_value_review` | 1 / 1 | `CKG_southern_purrgundy` literally equals its own key, but its focus and references are commented out ([focus:724](../../../common/national_focus/CAT_KINGDOM.txt#L724), [loc:302](../../../localisation/english/CKG_l_english.yml#L302)). No active exposure established. |
| `vanilla_fallback` | 3,794 / 3,210 | Present in installed vanilla. File presence is not proof of correct load order or availability on supported 1.17. No reference-only fallback rows remained in this run. |

The 3,079 generated records break down as: strategic-resource names 375,
strategic-resource descriptions 376, minority descriptions 372, wonder names
352, wonder descriptions 352, and 313 each for `GetSpecies`, `GetMinority`,
`GetSpeciesTemp` and `GetSpeciesDesc`.

All 5,014 multiply defined mod keys have at least one entry under `replace/`;
none repeats within the same file. These are not automatically duplicate defects,
and the audit did not attempt a speculative deduplication.

## Implementation plan

1. Repair the two malformed authored localisation lines, preserving their text,
   BOM and existing line endings. Establish a clean loading baseline.
2. Fix L01, L02, L07 and L08 plus the applied estate label in L09. These are small
   mechanical/UI batches with directly inspectable source semantics. Reuse
   existing approved text when an actual matching key exists; otherwise obtain
   approved visible names. Do not rename script IDs to avoid writing a key.
3. Repair called AUR/CKG/journal event text, then PAW/FRA names and initial spirits.
   Descriptions without approved narrative can be valid empty strings. Visible
   names/options require meaningful approved text; blanket empty strings would
   merely hide the problem. Any explicitly requested AI placeholder text must
   carry `#AI-Generated Placeholder, change later!`.
4. Verify equipment/technology/trait availability and engine GUI substitution;
   repair only exposed items. Investigate the `[FROM]` and faction-function risks
   as separate, scope-aware changes. Defer debug/unassigned/generated branches
   unless a live route is established. Do not delete apparently unused sources.
5. Re-run the audit and existing relevant validators after each batch, check
   localisation BOM/header/duplicates, then play the exact paths and inspect
   tooltips/popups plus a fresh error log. A lower candidate count alone is not
   acceptance of correct presentation.

## Validation and limits

Executed scan:

```powershell
python -B tools/audit_bare_localisation.py --game 'C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV' --output-dir modding_documentation/agent_memory/bare_localisation_audit_20261203
```

Outcome: 4,221 parsed files; zero parser exceptions; the counts above and full
inventory were produced. This parser is permissive and does not establish HOI4
engine syntax, scopes or rendering correctness.

The existing `loc_analyzer.py` extraction functions were also invoked read-only
(`load_all_defined_keys`, `extract_keys_from_events`, `extract_focus_keys`,
`parse_decisions`, `parse_ideas`, `parse_characters`, `parse_opinion_modifiers`,
`parse_ideologies`). They yielded 52,184 definitions, 6,925 expected keys and
2,292 keys absent from the mod-only index before semantic/vanilla filtering.
Its normal `main()` was not run because it overwrites the diagnostic snapshot.
Its extra definition is the malformed PAW line accepted by its looser regex.

Also ran `python -m py_compile tools/audit_bare_localisation.py` and
`python -B tools/audit_bare_localisation.py --help`: both passed. The generated
compile cache was removed. CSV totals/unique counts, every source path and line
range, report link targets, and all input hashes passed independent checks.
Concurrent High Command edits caused the initial hash check to fail for its GUI
and generated localisation; rerunning the audit refreshed the evidence without
changing these findings.

`git diff --check`, `git diff --stat` and `git diff` were run (with
`-c core.fsmonitor=false` because the repository fsmonitor socket errors in this
environment). The whole-worktree whitespace check flags an unrelated trailing
space in `tools/templates/lok_khc.gui.in:133`. It was not altered. Task-owned
text whitespace checks passed; untracked audit additions were separately reviewed
because ordinary `git diff` does not include them. Additional exact checks are in
the plan and current-status entry. No game or CWTools check was run. No map data
was modified.

This is not a proof of exhaustive localisation coverage. Automatic country-name
fallback permutations, generated/meta identifiers, arbitrary custom-modifier
formatting, DLC archives/activation, engine-bound GUI text and every dynamic
scope/array result remain outside the static proof. English only was audited.
The installed game differs from the declared target, and the repository vanilla
snapshot has no verified version provenance here. Existing source edits were
preserved; rerun before implementing against a later checkout.

## Files and identifiers

Added:

- `tools/audit_bare_localisation.py`
- `modding_documentation/agent_memory/bare_localisation_audit_20261203/README.md`
- `modding_documentation/agent_memory/bare_localisation_audit_20261203/candidates.csv`
- `modding_documentation/agent_memory/bare_localisation_audit_20261203/evidence.json`
- `modding_documentation/agent_memory/plans/bare-localisation-audit.md`

Updated:

- `modding_documentation/agent_memory/CURRENT_STATUS.md`
- `modding_documentation/agent_memory/DECISIONS.md`

No gameplay IDs, localisation keys, flags, variables or sprites were changed.
