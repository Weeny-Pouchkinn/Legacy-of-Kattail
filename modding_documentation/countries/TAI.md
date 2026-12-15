# TAI: Tailsbaden

## Notes (hand-written)

Elliaw Brawnner starts in Tailsbaden (84) under authoritarian democracy.
Her character token remains `TAI_Eliaw_Brawnner`. The nobles and the military
cliques are competing for control of the countryside.

- The State of Tailsbaden fires `TAI_opening.1` (WS, stability or PP only).
  Hear both delegations in either order. The Captain Steers Her Nation waits
  for both replies. In monarchist / militarist order (`TAI_opening.2` / `.3`),
  A/B opens A Return to the Old, B/A opens A Strongman and B/B opens Stay the
  Course. The latter two currently end there.
- Captain confirmation events .5/.6/.7 correspond to monarchists, militarists
  and neither. .5 marks the eight clique states and starts resistance. After
  A Return to the Old, a 30-day operation leads to .8 (clear) or .9 (back
  down and retry, or revolt). The lock lasts through the response.
- Take Down Militarists is parallel to Filtering the Heirs and required for
  the tree-changing coronation. A prior revolt bypasses it. Otherwise it
  resolves remaining cliques by war or awards 150 PP for peaceful success.
- A/A fires `TAI_opening.4` on Captain completion. Its sole response starts a
  three-way civil war. Elliaw keeps 84. Mewry (`TAI_Maximilian_von_Pawlissier`)
  takes 78, 1452, 1453, 69 and 536 for the Monarchist Front. The Purrgundian
  State takes all other owned states. Neither rebel inherits the hearings.
- A Return to the Old leads to `TAI_local_heir` (Purrgundian house) or
  `TAI_the_legitimate_heir` (Mewtail VI, great-grandson of Mewtail III).
  `CKG_pretree.2` sets `doing_cat_kingdom_path_mewtail` / `_local`. Titles,
  guard and monarchists lead to crowning Mewtail or a new dynasty.
- All civil-war unit transfers keep every commander in the sending country.
  Only Mewry explicitly changes nationality in the three-way split. Each
  splinter recruits three new generals. The two-way revolt leaves Mewry in TAI.
- Cat Kingdom tree (`CAT_KINGDOM_TREE`, TAI with `forming_cat_kingdom`), noble
  houses rework (2026-12-06, `plans/ckg-noble-houses-rework.md`):
  - y0-4: six Königplans (Schlussfaschism x2, Ost x7, Westen x12, Sud x17,
    Feline x22, Ezikanien x27): root (7 days) -> A -> B/C side by side -> D
    (either B or C). Reuses the old conquest focuses; their coring-threshold
    and direct-core effects were removed.
  - Eight house slots at x2/8/14/20, y6/13. Branches move by offset on acceptance.
    Pawlissier (101) and Chameownix (103) start with five states each. State 84 starts as permanent
    Crownland for the Borehole focus. Reserve 1460 for Purrssen.
  - Debug arrivals: event CKG_nobles.<house ID> (101-117 except Crown 113).
    Purrssen (106) and Knights (112, internal Meorner) arrive 30 days after
    qualifying FRA/NKB or Lionita acquisitions. Dismissed houses cost 150 PP
    to summon. Manage a house by decision before granting land via State Actions.
  - Clatz (111) uses starting KVK cores, with arrival after KVK annexation
    or acquisition of 29 with KVK gone. The marriage follow-up retains Mewtail.
    All houses auto-upgrade at 10/20/30 states for -5/-10/-15% PP gain.
  - CKG_politics_cat includes paid mission refusals. Monthly draw after coronation,
    one per house, three concurrent maximum, 180 days off after resolution.
    Pawlissier .101-.103 counts five new farms in 180 days. Chameownix .201-.203
    needs +30 national fissile production in 270 days (CKG_missions namespace).
  - 23 economy focuses parked in `CKG_parked_focuses.txt` (never loaded), to be
    moved into house trees. PM decisions for Elliaw Brawnner and Loris require parked focuses.
- Crown Authority starts at 1. Each point gives +5% PP and one permanent
  Herzlands Crownland slot. State Action 113 cores immediately. The opening
  focus offers the constitution. CKG_event.1.b and .4.c each add one point.
- Coring via noble grants uses the coring array
  at 60%, 40% if the house claims the state (`CKG_init_house_claims`).
- Systems: `CKG_nobles_effects.txt` (+ `.md`). Parliament trigger neutered,
  agendas/opinions/revocation disconnected; deleted in the cleanup phase. PMs and
  absolute/constitutional monarchy unchanged.

<!-- GENERATED BEGIN: tools/country_overview.py, do not edit by hand -->

## Generated overview

- `CAT_KINGDOM_TREE` in `CAT_KINGDOM.txt` has selector tags TAI.
  - Loaded at `common/national_focus/TAI.txt:461`
- `generic_focus` in `generic.txt` has no literal selector tag.
  - Loaded at `events/TAI_opening_events.txt:159` inside create_dynamic_country
  - Loaded at `common/scripted_effects/TAI_resistance.txt:90`
- `TAI_TREE` in `TAI.txt` has selector tags TAI. Includes 17 TAI_ focuses.

Focus trees: `CAT_KINGDOM_TREE`, `TAI_TREE`, 252 focuses. Coordinates are absolute (relative chains resolved).

### Branches (root focus, size, x range, y range, gate shared by most of it)

| root | focuses | x | y | gate |
|---|---|---|---|---|
| `CKG_Bayarn_0` | 12 | 0..4 | 6..11 | - |
| `CKG_Beumien_0` | 12 | 0..4 | 6..11 | - |
| `CKG_Catburg_0` | 12 | 0..4 | 6..11 | - |
| `CKG_Chameownix_0` | 12 | 0..4 | 6..11 | - |
| `CKG_Clatz_0` | 12 | 0..4 | 6..11 | - |
| `CKG_Glong_0` | 12 | 0..4 | 6..11 | - |
| `CKG_Goridolf_0` | 12 | 0..4 | 6..11 | - |
| `CKG_Highclaw_0` | 12 | 0..4 | 6..11 | - |
| `CKG_Kattensbach_0` | 12 | 0..4 | 6..11 | - |
| `CKG_Kibbles_0` | 12 | 0..4 | 6..11 | - |
| `CKG_Krallenzollern_0` | 12 | 0..4 | 6..11 | - |
| `CKG_Ludenclaw_0` | 12 | 0..4 | 6..11 | - |
| `CKG_Meorner_0` | 12 | 0..4 | 6..11 | - |
| `CKG_Pawlissier_0` | 12 | 0..4 | 6..11 | - |
| `CKG_Purrsen_0` | 12 | 0..4 | 6..11 | - |
| `CKG_Verratel_0` | 12 | 0..4 | 6..11 | - |
| `CKG_at_the_heart_of_the_herzlands` | 35 | 7..31 | 0..4 | - |
| `TAI_state_of_tailsbaden` | 17 | 8..14 | 0..9 | - |

Standalone focuses (no prerequisite, nothing follows): 8, e.g. `CKG_unrevealed_house_1`, `CKG_unrevealed_house_5`, `CKG_unrevealed_house_2`, `CKG_unrevealed_house_6`, `CKG_unrevealed_house_3`, `CKG_unrevealed_house_7`

### Country flags gating focuses (count, x range, where set)

- `TAI_pledged_monarchists`: 3 focuses, x 8..12; set in events/TAI_opening_events.txt:43 (TAI_opening.2)
- `TAI_declined_monarchists`: 3 focuses, x 12..14; set in events/TAI_opening_events.txt:57 (TAI_opening.2)
- `TAI_declined_militarists`: 3 focuses, x 10..12; set in events/TAI_opening_events.txt:94 (TAI_opening.3)
- `TAI_pledged_militarists`: 2 focuses, x 12..14; set in events/TAI_opening_events.txt:80 (TAI_opening.3)
- `TAI_crackdown_busy`: 1 focuses, x 8..8; set in common/decisions/TAI_resistance.txt:36
- `doing_cat_kingdom_path_local`: 1 focuses, x 9..9; set in events/CKG_events.txt:487 (CKG_pretree.2)
- `doing_cat_kingdom_path_mewtail`: 1 focuses, x 11..11; set in events/CKG_events.txt:481 (CKG_pretree.2)

### Files

- Content prefixes: `TAI_`, `CKG_`
- Focus trees: `common/national_focus/CAT_KINGDOM.txt`, `common/national_focus/TAI.txt`
- Events: `events/CKG_estates_events.txt`, `events/CKG_events.txt`, `events/CKG_missions.txt`, `events/CKG_nobles_events.txt`, `events/TAI_opening_events.txt`
- Decisions: `common/decisions/CKG_decisions.txt`, `common/decisions/CKG_missions.txt`, `common/decisions/TAI_estates_decisions.txt`, `common/decisions/TAI_resistance.txt`
- Scripted effects: `common/scripted_effects/CKG_agendas_effects.txt`, `common/scripted_effects/CKG_estates_effects.txt`, `common/scripted_effects/CKG_missions.md`, `common/scripted_effects/CKG_missions.txt`, `common/scripted_effects/CKG_nobles_effects.md`, `common/scripted_effects/CKG_nobles_effects.txt`, `common/scripted_effects/TAI_estates_scripted_effects.txt`, `common/scripted_effects/TAI_resistance.md`, `common/scripted_effects/TAI_resistance.txt`
- Scripted triggers: `common/scripted_triggers/CKG_estates_triggers.txt`, `common/scripted_triggers/CKG_missions.txt`, `common/scripted_triggers/CKG_nobles_triggers.txt`
- Dynamic modifiers: `common/dynamic_modifiers/CKG_dynamic_modifiers.txt`
- Ideas: `common/ideas/lok_CKG_ideas.txt`, `common/ideas/lok_CKG_nobles_ideas.txt`, `common/ideas/lok_TAI_ideas.txt`
- Localisation: `localisation/english/CKG_agendas_l_english.yml`, `localisation/english/CKG_estates_l_english.yml`, `localisation/english/CKG_l_english.yml`, `localisation/english/CKG_missions_l_english.yml`, `localisation/english/CKG_nobles_l_english.yml`, `localisation/english/TAI_estates_l_english.yml`, `localisation/english/TAI_l_english.yml`
- History: `history/countries/TAI - Tailsbaden.txt`
- Event namespaces: `CKG_estates` (4 events, CKG_estates_events.txt), `CKG_event` (10 events, CKG_events.txt), `CKG_demands` (28 events, CKG_events.txt), `CKG_pretree` (11 events, CKG_events.txt), `CKG_missions` (81 events, CKG_missions.txt), `CKG_nobles` (25 events, CKG_nobles_events.txt), `TAI_opening` (9 events, TAI_opening_events.txt)
- Decision categories (in lok_general_decision_categories.txt): `TAI_crackdown_cat`, `CKG_politics_cat`
- Validators: `tools/validate_ckg.py`

<!-- GENERATED END -->
