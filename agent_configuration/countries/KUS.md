# KUS: Kusnurk

## Notes (hand-written)

Project Boom and Strike Supernova retain their other artillery bonuses. The retired super-heavy tank artillery chassis has no replacement bonus.

**Story** (drafted by Claude from focus/event text 2026-12-06; correct freely).
Young Flusiobalkan confederation, capital Jarvalin (218): mostly Estalai
(Loxian), Katzen minorities, on the Solakatzen Channel between Solakea and
Felinea. Formed as an emergency compact of territories that revolted against
Katzen and Roqualian rule; its industry served the Imperium's market and died
with it. Motive: never again a master in Katown or Roqualia. Starts social
liberal under Jon Geemetra with every party at 10-15%, so which party grows
before Proclaim decides the path.

- Shared: economy (Get Off the Ground XOR Lay a Foundation), military
  (`KUS_kua_reborn`; navy Plans Colossus/Nymph/Harpie; nuclear end Operation
  Darkest Hour), cabinet and identity (`KUS_a_loyal_friend`).
- Free market: Solakatzen Enterprise Zone, markets pick the officials, lure
  Purrlin-Lionsburg capital south.
- Federal/confederal: liberate neighbours, Flusiobalkan union, ends in A Grand
  Confederation.
- Nationalist: Estalai Unitary State ("Directorate"): centralise on Jarvalin,
  Speak Estalai, unite the Loxians, the Vixenoid question.
- Katzenursk: one Katzen-Estalai state, bilingualism, split Nekaston, war on
  Roqualia (Kick Down the Giant).
- Technocrats are a separate coup branch, not a Proclaim outcome: Leaps,
  cybernetics and AI toward the Singularity; Roko/Basilisk.
- Rivals: Nekaston, Roqualia, Kaiserist Katzens (Auralia has a focus to seize
  Kusnurk).

**Path routing.** `KUS_proclaim_new_kusnurk` (absolute 4,10; needs
`has_democratic_gov_group`) reads party popularity in a hidden effect:

- democratic > 50% → `KUS_free_market.1` → `KUS_free_market_path` (left of
  Proclaim, x -4..1).
- social conservative > 50% and both `KUS_guarantee_katzen_language_rights` and
  `KUS_feline_tolerance_act` done → `KUS_katzenursk.1` (federal government vs
  Katzenursk breakaway; `KUS_katzenursk_path`, x 16..22).
- social conservative > 50% otherwise → `KUS_katzenursk.3`: option a sets
  `KUS_unitary_state_path` (the Nationalist path, x 4..14); option b starts a
  civil war, the original keeps `KUS_federal_path` and the breakaway gets
  `KUS_unitary_state_path` plus `load_focus_tree` in `LOK_on_actions.txt`.
- otherwise → `KUS_event.101` (`KUS_federal_path`) if social conservative beats
  democratic, else `KUS_event.102` (`KUS_confederal_path`).

**Layout.** After Proclaim, left to right: free market, federal/confederal,
Nationalist, Katzenursk. New Proclaim-era branches go relative to
`KUS_proclaim_new_kusnurk`.

**Nationalist path specifics.**
- Gate on the flag, not on gov group: `has_government = social_conservative`
  focuses also check `KUS_unitary_state_path`, because authoritarian democracy
  is in the neutrality group.
- The three Operation focuses and `KUS_appease_the_roqualian_titan` are shared
  with the federal path through their `available` blocks.
- Vixenoid choice: event `KUS_nationalist.20` sets `KUS_vixenoids_as_allies` or
  `KUS_vixenoids_must_be_conquered`.
- Decisions are reusable state-targeted ones with `targets = { ... }`, in
  category `KUS_nationalist_decisions`. Dynamic modifier
  `KUS_one_people_one_government`.
- Breakaway countries come from `create_dynamic_country`; they do not match a
  `tag = KUS` tree trigger, hence `load_focus_tree` with `copy_completed_from`.
- `on_state_control_changed` gives KUS substates
  (`LOK_substate_colors_on_startup.txt`), except on the Nationalist path
  (user decision).
- Validator: `python agent_tools/validate_kusnurk.py`.

- The Free Market focuses, decision category and missions are parked. Restore the mission callers and red meddling tick with that branch.
- Pythagoras uses Titan Engine I as a pre-project prototype. Gegenschlag is a fixed ballistic submarine. Both production rewards use named variants.

<!-- GENERATED BEGIN: agent_tools/country_overview.py, do not edit by hand -->

## Generated overview

- `KUS_TREE` in `KUS.txt` has selector tags KUS. Includes 218 KUS_ focuses.
  - Loaded at `common/on_actions/LOK_on_actions.txt:10069`
  - Loaded at `common/on_actions/LOK_on_actions.txt:10084`

Focus trees: `KUS_TREE`, 218 focuses. Coordinates are absolute (relative chains resolved).

### Branches (root focus, size, x range, y range, gate shared by most of it)

| root | focuses | x | y | gate |
|---|---|---|---|---|
| `KUS_get_off_the_ground` | 23 | -14..-3 | 0..8 | - |
| `KUS_lay_a_foundation` | 24 | -14..-3 | 0..8 | - |
| `KUS_a_loyal_friend` | 91 | 1..22 | 0..21 | has_democratic_gov_group |
| `KUS_subdue_jarvalin` | 28 | 11..22 | 0..10 | has_government=authoritarian_democratic |
| `KUS_kua_reborn` | 71 | 22..55 | 0..11 | - |

### Country flags gating focuses (count, x range, where set)

- `KUS_unitary_state_path`: 25 focuses, x 4..14; set in events/KUS_katzenursk_events.txt:250 (KUS_katzenursk.3); common/on_actions/LOK_on_actions.txt:10068
- `KUS_katzenursk_path`: 20 focuses, x 16..22; set in events/KUS_katzenursk_events.txt:72 (KUS_katzenursk.1); events/KUS_katzenursk_events.txt:181 (KUS_katzenursk.1); common/on_actions/LOK_on_actions.txt:10057
- `KUS_federal_path`: 5 focuses, x 4..6; set in events/KUS_events.txt:1015 (KUS_event.101); events/KUS_katzenursk_events.txt:15 (KUS_katzenursk.1); events/KUS_katzenursk_events.txt:257 (KUS_katzenursk.3)
- `KUS_confederal_path`: 5 focuses, x 3..6; set in events/KUS_events.txt:1041 (KUS_event.102); events/KUS_free_market_events.txt:28 (KUS_free_market.1)
- `KUS_leap_cooldown`: 3 focuses, x 11..11; never set by script
- `KUS_flusiobalkan_associate`: 1 focuses, x 2..2; set in common/scripted_effects/KUS_flusiobalkan_scripted_effects.txt:354
- `KUS_technocratic_coup_complete`: 1 focuses, x 13..13; set in events/KUS_events.txt:208 (KUS_event.24)
- `KUS_vixenoids_as_allies`: 1 focuses, x 9..9; set in events/KUS_nationalist_events.txt:151 (KUS_nationalist.20)
- `KUS_vixenoids_must_be_conquered`: 1 focuses, x 11..11; set in events/KUS_nationalist_events.txt:161 (KUS_nationalist.20); events/KUS_nationalist_events.txt:237 (KUS_nationalist.32)

### Files

- Focus trees: `common/national_focus/KUS.txt`
- Events: `events/KUS_events.txt`, `events/KUS_free_market_events.txt`, `events/KUS_katzenursk_events.txt`, `events/KUS_nationalist_events.txt`, `events/KUS_NEK_war_events.txt`
- Decisions: `common/decisions/KUS_decisions.txt`, `common/decisions/KUS_free_market_decisions.txt`, `common/decisions/KUS_katzenursk_decisions.txt`, `common/decisions/KUS_nationalist_decisions.txt`, `common/decisions/KUS_NEK_war_decisions.txt`
- Scripted effects: `common/scripted_effects/KUS_flusiobalkan_scripted_effects.md`, `common/scripted_effects/KUS_flusiobalkan_scripted_effects.txt`, `common/scripted_effects/KUS_free_market_effects.txt`, `common/scripted_effects/KUS_nationalist_effects.txt`
- Scripted triggers: `common/scripted_triggers/KUS_nationalist_triggers.txt`
- Dynamic modifiers: `common/dynamic_modifiers/KUS_dynamic_modifiers.txt`, `common/dynamic_modifiers/KUS_NEK_war_dynamic_modifiers.txt`
- Ideas: `common/ideas/lok_KUS_ideas.txt`
- Characters: `common/characters/KUS.txt`
- Localisation: `localisation/english/countries/KUS_l_english.yml`
- History: `history/countries/KUS - Kusnurk.txt`
- Event namespaces: `KUS_event` (70 events, KUS_events.txt), `KUS_free_market` (17 events, KUS_free_market_events.txt), `KUS_katzenursk` (13 events, KUS_katzenursk_events.txt), `KUS_katzenursk_news` (6 events, KUS_katzenursk_events.txt), `KUS_nationalist` (13 events, KUS_nationalist_events.txt), `KUS_NEK_war` (19 events, KUS_NEK_war_events.txt)
- Decision categories (in lok_general_decision_categories.txt): `KUS_vao_extraction_decisions`, `KUS_flusiobalkans_union_cat`, `KUS_cybernetics_cat`, `KUS_NEK_war_mediation_cat`, `KUS_basilisk_cat`, `KUS_katzenursk_decisions`, `KUS_nationalist_decisions`
- Validators: `agent_tools/validate_kusnurk.py`, `agent_tools/validate_naval_designer.py`, `agent_tools/validate_playtest_repairs.py`

<!-- GENERATED END -->
