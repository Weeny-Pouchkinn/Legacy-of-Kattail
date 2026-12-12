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
- Cat Kingdom tree (`CAT_KINGDOM_TREE`, TAI with `forming_cat_kingdom`), noble
  houses rework (2026-12-06, `plans/ckg-noble-houses-rework.md`):
  - y0-4: six Königplans (Schlussfaschism x2, Ost x7, Westen x12, Sud x17,
    Feline x22, Ezikanien x27): root (7 days) -> A -> B/C side by side -> D
    (either B or C). Reuses the old conquest focuses; their coring-threshold
    and direct-core effects were removed.
  - y6-10 and y12-16: ten house slots (centres x2, 8, 14, 20, 26). Empty slot =
    `CKG_unrevealed_house_<n>`. House branches `CKG_<House>_<n>` sit at slot 1 and
    move by `offset` into the slot the house got on acceptance.
  - Pawlissier (101, full) and Chameownix (103) start accepted with 5 starting
    states each; Kattensbach, Bayarn, Ludenclaw have empty test trees, arrival
    events `CKG_nobles.105/.107/.108` (console; Bayarn and Ludenclaw also from
    `CKG_restore_bavawria` / `CKG_the_ludenclaws`).
  - 23 economy focuses parked in `CKG_parked_focuses.txt` (never loaded), to be
    moved into house trees. PM decisions for Eliaw Brawnner and Loris require parked focuses.
- Coring: only noble grants core (State Action, grant only). Grant = coring array
  at 60%, 40% if the house claims the state (`CKG_init_house_claims`).
- Systems: `CKG_nobles_effects.txt` (+ `.md`). Parliament trigger neutered,
  agendas/opinions/revocation disconnected; deleted in the cleanup phase. PMs and
  absolute/constitutional monarchy unchanged.

<!-- GENERATED BEGIN: tools/country_overview.py, do not edit by hand -->

## Generated overview

Focus trees: `CAT_KINGDOM_TREE`, `TAI_TREE`, 249 focuses. Coordinates are absolute (relative chains resolved).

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
| `TAI_state_of_tailsbaden` | 14 | 5..12 | 0..9 | - |
| `CKG_at_the_heart_of_the_herzlands` | 35 | 7..31 | 0..4 | - |

Standalone focuses (no prerequisite, nothing follows): 8, e.g. `CKG_unrevealed_house_1`, `CKG_unrevealed_house_5`, `CKG_unrevealed_house_2`, `CKG_unrevealed_house_6`, `CKG_unrevealed_house_3`, `CKG_unrevealed_house_7`

### Country flags gating focuses (count, x range, where set)

- `doing_cat_kingdom_path_local`: 1 focuses, x 5..5; set in events/CKG_events.txt:507 (CKG_pretree.2)
- `doing_cat_kingdom_path_mewtail`: 1 focuses, x 7..7; set in events/CKG_events.txt:501 (CKG_pretree.2)

### Files

- Focus trees: `common/national_focus/CAT_KINGDOM.txt`, `common/national_focus/TAI.txt`
- Decisions: `common/decisions/TAI_estates_decisions.txt`
- Scripted effects: `common/scripted_effects/TAI_estates_scripted_effects.txt`
- Ideas: `common/ideas/lok_TAI_ideas.txt`
- Localisation: `localisation/english/TAI_estates_l_english.yml`, `localisation/english/TAI_l_english.yml`
- History: `history/countries/TAI - Tailsbaden.txt`
- Validators: `tools/validate_ckg.py`

<!-- GENERATED END -->
