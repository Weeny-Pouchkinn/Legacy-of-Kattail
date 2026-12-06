# TAI: Tailsbaden

## Notes (hand-written)

**Story** (drafted by Claude from focus/event text 2026-12-06; correct freely).
Tailsbaden (capital 84) is a stable state in the Katzen Mountains of the central
Herzlands under Eliaw Brawnner, a buffer between the extremist north and the
capitalist south. Motive: escape stagnation. The authored route decides Kaiser
militarism ruined the Katzens and restores the pre-Kaiser Cat Kingdom.

- TAI tree: Stay the Course (democratic welfare state; nothing follows it yet)
  XOR A Return to the Old, then the heir: `TAI_local_heir` (Purrgundian house)
  XOR `TAI_the_legitimate_heir` (Mewtail, grandson of Mewtail III). Event
  `CKG_pretree.2` sets `doing_cat_kingdom_path_mewtail` / `_local`. Titles,
  guard and monarchists lead to crowning Mewtail or a new dynasty.
- Cat Kingdom tree (`CAT_KINGDOM_TREE`, TAI with `forming_cat_kingdom`):
  focuses have no prerequisites and open by geography. Each conquest returns
  land to an ancestral noble house (Kattensbach, Chameownix, Catburg, Highclaw,
  Ludenclaw; vassal Bayarn and Purrsia). Targets: Hypurrborea, the Kaiserist
  north, the Herald, Elowia, the south, the Zuspri, Frankfurr; goal the Katown
  Pyramid.
- Systems (`CKG_` files): absolute or constitutional monarchy, Estates General
  (300 seats, 13 houses with agendas), PM appointments, unification decision.
  Plans: `tai-ckg-estates-implementation.md`, `ckg-house-agendas.md`.

<!-- GENERATED BEGIN: tools/country_overview.py, do not edit by hand -->

## Generated overview

Focus trees: `CAT_KINGDOM_TREE`, `TAI_TREE`, 81 focuses. Coordinates are absolute (relative chains resolved).

### Branches (root focus, size, x range, y range, gate shared by most of it)

| root | focuses | x | y | gate |
|---|---|---|---|---|
| `TAI_state_of_tailsbaden` | 14 | 5..12 | 0..9 | - |

Standalone focuses (no prerequisite, nothing follows): 67, e.g. `CKG_cross_high_sea`, `CKG_crush_the_mad_herald`, `CKG_destroy_the_katzenvolk`, `CKG_eastern_purrgundy`, `CKG_gateway_to_solakea`, `CKG_healing_the_scars_of_kaiserism`

### Country flags gating focuses (count, x range, where set)

- `doing_cat_kingdom_path_local`: 1 focuses, x 5..5; set in events/CKG_events.txt:509 (CKG_pretree.2)
- `doing_cat_kingdom_path_mewtail`: 1 focuses, x 7..7; set in events/CKG_events.txt:503 (CKG_pretree.2)

### Files

- Content prefixes: `TAI_`, `CKG_`
- Focus trees: `common/national_focus/CAT_KINGDOM.txt`, `common/national_focus/TAI.txt`
- Events: `events/CKG_estates_events.txt`, `events/CKG_events.txt`
- Decisions: `common/decisions/CKG_decisions.txt`, `common/decisions/TAI_estates_decisions.txt`
- Scripted effects: `common/scripted_effects/CKG_agendas_effects.txt`, `common/scripted_effects/CKG_estates_effects.txt`, `common/scripted_effects/TAI_estates_scripted_effects.txt`
- Scripted triggers: `common/scripted_triggers/CKG_estates_triggers.txt`
- Ideas: `common/ideas/lok_CKG_ideas.txt`, `common/ideas/lok_TAI_ideas.txt`
- Localisation: `localisation/english/CKG_agendas_l_english.yml`, `localisation/english/CKG_estates_l_english.yml`, `localisation/english/CKG_l_english.yml`, `localisation/english/TAI_estates_l_english.yml`, `localisation/english/TAI_l_english.yml`
- History: `history/countries/TAI - Tailsbaden.txt`
- Event namespaces: `CKG_estates` (4 events, CKG_estates_events.txt), `CKG_event` (10 events, CKG_events.txt), `CKG_demands` (28 events, CKG_events.txt), `CKG_pretree` (11 events, CKG_events.txt)
- Decision categories (in lok_general_decision_categories.txt): `CKG_politics_cat`
- Validators: `tools/validate_ckg.py`

<!-- GENERATED END -->
