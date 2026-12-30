# FRA: Frankfurr

## Notes (hand-written)

Fixed-wing jets use Flanker v7 from install_aircraft.py.

SHELVED since 27 December 2026: FRA uses the generic focus tree. Its tree, starting strike spirit, decision categories and events wait behind lok_fra_content_is_enabled (common/scripted_triggers/lok_FRA_triggers.txt). Set it to always = yes to bring them back.

FRA receives PURRSIA through TAI. Its names sort under P in national_attributes/LOK_countries_l_english.yml.

<!-- GENERATED BEGIN: agent_tools/country_overview.py, do not edit by hand -->

## Generated overview

- `FRA_TREE` in `FRA.txt` has selector tags FRA. Includes 83 FRA_ focuses.

Focus trees: `FRA_TREE`, 83 focuses. Coordinates are absolute (relative chains resolved).

### Branches (root focus, size, x range, y range, gate shared by most of it)

| root | focuses | x | y | gate |
|---|---|---|---|---|
| `FRA_sitrep` | 26 | 1..15 | 0..8 | - |
| `FRA_pe_regime_explodes` | 11 | 4..13 | 9..15 | - |
| `FRA_elwin_question` | 19 | 20..36 | 3..8 | - |
| `FRA_pe_regime_continues` | 3 | 20..28 | 9..10 | - |
| `FRA_army_start` | 3 | 23..25 | 0..1 | - |
| `FRA_left_amewdeo` | 18 | 41..47 | 1..11 | - |
| `FRA_left_dameow` | 16 | 43..47 | 1..11 | - |

### Files

- Focus trees: `common/national_focus/FRA.txt`
- Events: `events/FRA_events.txt`
- Decisions: `common/decisions/FRA_decisions.txt`
- Scripted effects: `common/scripted_effects/FRA_scripted_effects.txt`
- Ideas: `common/ideas/lok_FRA_ideas.txt`
- Characters: `common/characters/FRA.txt`
- Localisation: `localisation/english/countries/FRA_l_english.yml`
- History: `history/countries/FRA - Frankfurr.txt`
- Event namespaces: `FRA_report` (6 events, FRA_events.txt), `FRA_industry` (1 events, FRA_events.txt), `FRA_diet` (1 events, FRA_events.txt), `FRA_military` (1 events, FRA_events.txt), `FRA_radicals` (1 events, FRA_events.txt), `FRA_collapse_all` (1 events, FRA_events.txt), `FRA_collapse_leftist` (4 events, FRA_events.txt), `FRA_ultraleft` (1 events, FRA_events.txt), `FRA_north_consolidation` (3 events, FRA_events.txt)
- Decision categories (in lok_general_decision_categories.txt): `FRA_remnant_alliance`, `FRA_three_civil_war`
- Validators: `agent_tools/validate_herzlands.py`

<!-- GENERATED END -->
