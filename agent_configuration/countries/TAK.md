# TAK: Takicardie

## Notes (hand-written)

**Story** (drafted by Claude from focus/event text 2026-12-06; correct freely).
Isolated, comedic Roqualian monarchy in Solakea under the Roi, Charles
V+III=VIII+VIII=XVI; the capital (349) is one towering city named after him.
Gimmick: paintings come alive if hand-painted with a Roqualium-handled brush, so
Roqualium is everything. Motive: having heard of Kaiser Kattail, the Roi wants
greatness: topple the Roqualian hegemony, take its Roqualium, and get revenge
on the Mockingbird.

- Start: `TAK_PRETREE` (`TAK_all_is_well`) and the chain "The King and the
  Mockingbird" (`TAK_event.1`-`.13`). `TAK_event.4`: painted Roi vs real Roi.
  Real Roi wins: `TAK_event.12` sets `TAK_charles_path` and loads
  `TAK_CHARLES_TREE`. Roi falls: wedding, robot fight, city destroyed ("Ruins of
  Charles"), `TAK_event.10` loads `TAK_BIRD_TREE` (placeholder: one
  `new_focus`).
- Charles tree: Outer Takicardie (Petites Charles, surveillance, Super-Charles,
  Automaton, nukes to fusion); paintings (painted soldiers XOR painted
  firepower, air, Roqualium scrounging); opening up (Charleslings); expansion
  (Alkroa, Corelie, Quepler, Solaria; Charlesling XOR native governors); La
  Lutte Finale against Roqualia; Many-Charles XOR One King, One Charles; later
  Chalsace and Rustalie.

- TAK_lay_down_the_charles requires heavy_battleship and queues the Charles variant with Titan Engine I.

<!-- GENERATED BEGIN: agent_tools/country_overview.py, do not edit by hand -->

## Generated overview

- `TAK_CHARLES_TREE` in `TAK.txt` has no literal selector tag. Includes 83 TAK_ focuses.
  - Loaded at `events/TAK_events.txt:239`
  - Loaded at `common/decisions/lok_debug_decisions.txt:79`
- `TAK_PRETREE` in `TAK.txt` has selector tags TAK. Includes 1 TAK_ focuses.
- `TAK_BIRD_TREE` in `TAK_BIRD.txt` has no literal selector tag.
  - Loaded at `events/TAK_events.txt:207`

Focus trees: `TAK_BIRD_TREE`, `TAK_CHARLES_TREE`, `TAK_PRETREE`, 85 focuses. Coordinates are absolute (relative chains resolved).

### Branches (root focus, size, x range, y range, gate shared by most of it)

| root | focuses | x | y | gate |
|---|---|---|---|---|
| `TAK_address_the_people` | 83 | 1..21 | 1..16 | - |

Standalone focuses (no prerequisite, nothing follows): 2, e.g. `TAK_all_is_well`, `new_focus`

### Files

- Focus trees: `common/national_focus/TAK.txt`, `common/national_focus/TAK_BIRD.txt`
- Events: `events/TAK_events.txt`
- Decisions: `common/decisions/TAK_decisions.txt`
- Scripted effects: `common/scripted_effects/TAK_scripted_effects.txt`
- Dynamic modifiers: `common/dynamic_modifiers/TAK_dynamic_modifiers.txt`
- Ideas: `common/ideas/lok_TAK_ideas.txt`
- Characters: `common/characters/TAK.txt`
- Localisation: `localisation/english/countries/TAK_l_english.yml`
- History: `history/countries/TAK - Takicardie.txt`
- Event namespaces: `TAK_event` (46 events, TAK_events.txt)
- Decision categories (in lok_general_decision_categories.txt): `TAK_painting_cat`, `TAK_automata_cat`
- Validators: `agent_tools/validate_naval_designer.py`

<!-- GENERATED END -->
