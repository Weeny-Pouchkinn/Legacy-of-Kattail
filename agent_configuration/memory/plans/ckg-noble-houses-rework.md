# Cat Kingdom rework: Noble Houses and Königplans (plan, 2026-12-06)

Status: phases 1-8 IMPLEMENTED 2026-12-06 (static checks only, not run in game).
Phase 9 (cleanup) and the other houses' content remain. User answers are in
section 8; they override the defaults in sections 3 and 7.
Author: Claude Code. Scope: TAI after `TAI_proclaim_the_corronation`
(`forming_cat_kingdom`, `CAT_KINGDOM_TREE`).

## 1. Goal

Turn the Cat Kingdom from flat geographic conquest into a kingdom built around
restoring old noble houses:

- Houses arrive by event (accept / accept and promise land / send away).
- An accepted house gets a 13-focus subtree in one of 10 house slots. Its tier
  focuses complete automatically at 10 / 20 / 30 held states (national spirits);
  its other focuses need specific states or tiers.
- Houses get land only from the player (State Action, grant only, never taken
  back). Granting is the **only** way to core: on formation the coring array is
  emptied; a granted state goes back in at 60% (40% if the house claims it).
- Houses can be Elated or Outraged (timed national spirits, mutually exclusive).
- A house holding more than 50% of the kingdom's states gives a large penalty
  and outrages every other house.
- Expansion moves to six "Königplan" branches at the top of the tree, built from
  the existing conquest focuses.
- Parliament / Estates General, opinions, drift, agendas, seats, elections and
  revocation are disconnected now and deleted in the final cleanup phase.

## 2. What exists today (verified 2026-12-06)

- House IDs are substate IDs on the state variable `substate_id`: 101 Pawlissier,
  102 Catburg, 103 Chameownix, 104 Kibbles, 105 Kattensbach, 106 Purrsen,
  107 Bayarn, 108 Ludenclaw, 109 Goridolf, 110 Highclaw, 111 Clatz, 112 Meorner,
  113 Mewtail (= the Crown, never a house). Names: `substate_id_name_<N>`.
  IDs 114-200 are free (other substates use 201+, 301+). Map mode:
  `common/map_modes/LOK_substates_map_mode.txt`.
- Range checks `substate_id > 100` / `< 113` are hard-coded in many places
  (`CKG_estates_effects.txt`, `CKG_estates_triggers.txt`, `LOK_scripted_effects.txt`
  `assign_state_to_noble_house_and_core` / `calculate_noble_house_power`, scripted loc).
- Formation: `TAI_proclaim_the_corronation` (TAI.txt ~l.300) sets
  `forming_cat_kingdom`, calls `CKG_found_estates` (6/6 split of TAI's 12 starting
  states 69, 78, 535-538, 1452-1457 between 101 and 103; 84 stays Crown), loads the
  tree, appoints Eliaw Brawnner PM.
- Recount: `calculate_noble_house_power` (LOK_scripted_effects.txt ~l.3442) rebuilds
  per-house state counts (`noble_house_states_array`) and also runs agendas, drift
  and seat maths. It is called on grants and on the existing TAI weekly pulse.
- Current grant (`assign_state_to_noble_house_and_core`) adds the core instantly
  and adds `noble_house_substate_modifier` (-50% factories, -50% resources,
  +50% food, -25% building speed) to the state.
- State Action: generated button `lok_state_actions_estate_button_s0..7` ->
  `lok_state_action_estate_click` -> `CKG_state_estate_click` (grant to
  `currently_managing_noble_house`, or revoke for 50 PP); tooltip
  `CKG_state_estate_action_tt`; 30-day `CKG_estate_transfer_cooldown`.
- House list: `TAI_estates_scripted_gui` (decision view, `CKG_politics_cat`),
  `interface/TAI_estates.gui`: parliament diagram, support block, cards with
  portrait, stats, agenda book. Clicking a card sets `currently_managing_noble_house`.
- Parliament: `CKG_has_parliamentary_support` is used in 43 diplomacy triggers,
  35 laws (3 idea files), 34 times in CAT_KINGDOM.txt, 7 times in events.
- Conquest focuses (no prerequisites) declare war (`annex_everything`) when you
  border the target, and lower the coring threshold of the target's core states.
  Six focuses and CKG_events / CKG_estates events call `CKG_establish_<house>`.
- Punchiestadt Orchards = wonder 11 on state 583 (`LOK_on_actions.txt` ~l.2082),
  applied by `apply_wonder_effects` (meta_effect per modifier, already multiplies
  ×2 in capitals and ×0.5 in non-cores).
- Pawlissier farm agenda already keeps per-state hydroponics baselines monthly
  (`CKG_snapshot_farm_agenda_state`, `CKG_monthly_agenda_farms`,
  `on_monthly_TAI` in `CKG_agendas_on_actions.txt`).
- There is no food technology category. The 23 food techs (`lok_food_*`,
  `lok_hydroponics_*` in `common/technologies/industry.txt`) are tagged
  `industry` / `synth_resources`. Ideas accept `research_bonus = { <category> = x }`
  (used in `lok_AUR_ideas.txt`); dynamic modifiers do not.
- Engine facts checked: `offset = { x y trigger }` on a branch root moves the whole
  `relative_position_id` branch, refreshed by `mark_focus_tree_layout_dirty`
  (wiki doc). `bypass` completes a focus *without* its reward, so tiers use
  `complete_national_focus` instead.

## 3. Design

### 3.1 House roster and IDs

| # | House | ID | Region (claims later) | Note |
|---|---|---|---|---|
| 1 | Chameownix | 103 | Tailsbaden area | starts accepted, slot 2 |
| 2 | Kibbles | 104 | Purrlin | created |
| 3 | Kattensbach | 105 | north | |
| 4 | Purrsen | 106 | Frankfurr | |
| 5 | Pawlissier | 101 | Clermeowth / Pawris | starts accepted, slot 1 |
| 6 | Bayarn | 107 | Struken | user wrote "Bayern"; loc says Bayarn |
| 7 | Ludenclaw | 108 | Quarries | |
| 8 | Goridolf | 109 | Transportstaat | created |
| 9 | Highclaw | 110 | Meon | created |
| 10 | Catburg | 102 | Catburg | |
| 11 | Clatz | 111 | Auralia | |
| 12 | Tabbwalde | 114 | Katzen Mountains, Aur | new |
| 13 | Beumien | 115 | Purrsia, Neu-Kibbles | new |
| 14 | Glong | 116 | Imperial Frontier, Hypurrborea | new |
| 15 | Krallenzollern | 117 | north | new (spelling to confirm) |
| 16 | Verratel | 118 | - | new, created |
| - | Meorner | 112 | - | not in the new list (Q2) |
| - | Mewtail | 113 | - | the Crown, unchanged |

All range checks go through one new scripted trigger `CKG_is_noble_house_id`
(reads temp `ckg_house_check`) with bounds in `constant:ckg_nobles.first_house_id`
/ `last_house_id`, and arrays are sized from `constant:ckg_nobles.house_array_size`
(119). New names `substate_id_name_114..118`, map-mode colours for 114-118.

### 3.2 House states (country-scope data on the kingdom)

- `CKG_accepted_houses_array` (replaces `CKG_established_noble_house_array`).
- `CKG_dismissed_houses_array`: houses sent away, can be summoned later.
- `CKG_house_slot_array^<id>` = slot 1..10 (0 = no slot); `CKG_slot_house_array^<slot>`.
- `noble_house_states_array^<id>` kept (counting code already works; keep the
  lowercase iterators and loop-break variables from ckg-counting-fix.md).
- `currently_managing_noble_house` kept as the selected house for grants.
- Limits in `common/script_constants/CKG_nobles_constants.txt`:
  `max_states_per_house = 30`, `tier_1/2/3 = 10/20/30`, `max_accepted = 10`,
  `grant_compliance = 60`, `claim_compliance = 40`, `overmighty_share = 0.5`,
  `summon_pp_cost`, `mood_days`, mission days/size.

### 3.3 Scripted effects and triggers (new file pair)

`common/scripted_effects/CKG_nobles_effects.txt` (+ `.md` doc, per the guide),
`common/scripted_triggers/CKG_nobles_triggers.txt`. All take temp
`substate_id_temp` = house ID, like the current code.

- `CKG_accept_house`: add to accepted array, remove from dismissed, take the next
  free slot, `complete_national_focus = CKG_house_<id>_root` (meta_effect),
  `mark_focus_tree_layout_dirty = yes`, refresh.
- `CKG_dismiss_house` / `CKG_summon_house` (PP cost, re-fires the arrival event
  or accepts directly, see Q7).
- `CKG_grant_state_to_house` (state scope, ROOT = kingdom): blocked when the house
  has 30 states; sets `substate_id`; puts the state into
  `ROOT.potential_cores_array` (reuse `KUS_add_state_to_coring_array` pattern);
  clears any old `compliance_XX_@ROOT` flag and sets `compliance_60_@ROOT`, or
  `compliance_40_@ROOT` if the house claims the state; applies house-specific
  state hooks (e.g. Pawlissier stewards modifier); refreshes. Shown with
  `custom_effect_tooltip` ("Grant to House X. Coring threshold: 40%").
  Note: existing `clear_compliance_coring_threshold` always clears the 90 flag
  (bug); the new effect clears all eleven flags itself (or fix that helper).
- `CKG_refresh_houses`: replaces the body of `calculate_noble_house_power`
  (count only; no agendas/drift/seats), then: auto-complete tier focuses
  (`CKG_house_<id>_tier_1/2/3` via meta_effect when count >= 10/20/30 and the
  house is accepted), then the overmighty check (3.6), then GUI dirty bump.
  Called on grant, accept, the existing weekly TAI pulse and ownership changes.
- `CKG_set_house_mood`: temp `ckg_mood_temp` (1 elated / -1 outraged); removes
  the opposite idea and adds `add_timed_idea` `CKG_house_<id>_elated` /
  `_outraged` (meta_effect for the idea name and days).
- `CKG_clear_kingdom_coring`: on formation, `clear_array = potential_cores_array`
  and clear compliance flags of non-core states. Existing cores stay.
- `CKG_init_house_claims`: claims as state arrays `CKG_claiming_houses` (house IDs)
  on each state. First data: Pawlissier = starting TAI + OST states,
  Chameownix = starting TAI + CLE states. Resolved from history owners into
  explicit state IDs (small generator `agent_tools/gen_ckg_house_claims.py` reading
  `CKG_house_claims.json`, house -> tags/states), so the user can remap later.
- Ownership-change hook (existing block `LOK_on_actions.txt` ~l.6384, which
  already zeroes `substate_id`): also remove the state from the previous owner's
  coring array if it was a CKG grant, remove house state modifiers and the
  wonder-doubling flag.

### 3.4 Arrival events

New namespace `CKG_nobles` in `events/CKG_nobles_events.txt`. One generic event,
house passed in `CKG_arriving_house` (country variable), text and picture by
scripted loc / per-house `picture` triggers:

- A: Accept -> `CKG_accept_house`.
- B: Accept and promise land -> accept + start the promise mission (3.5).
- C: Send them away -> dismissed array; they can be summoned later for PP from
  the house list (button on the dismissed row).
- Not available when 10 houses are accepted (option A/B blocked with tooltip).

Arrival conditions are per house and come later (Q6). The six focuses / events
that call `CKG_establish_<house>` today fire that house's arrival event instead.
Testing: a debug-only decision (`is_debug = yes`) that fires the event for any
house, so the 8 empty slots can be tested.

### 3.5 Promise mission

One timed mission per house (missions need static IDs; the bodies call shared
effects/triggers, so each mission is a ~15-line stub, generated from a template).
Default terms (Q8): give the house N of its claimed states within D days.
Success: Elated. Timeout: Outraged.

### 3.6 Overmighty house

In `CKG_refresh_houses`: if any house holds more than 50% of the kingdom's owned
states, add `CKG_overmighty_house` (name shows the house via scripted loc, large
penalties) and set every other accepted house Outraged (re-applied while it
lasts). Removed when no house is above 50%.
Warning: with the 6/6 founding split and 13 states, Pawlissier at 8/15 already
triggers it (Q10).

### 3.7 "The Nobles Provide" dynamic modifier (shared by all houses)

Country dynamic modifier `CKG_nobles_provide` in `LOK_dynamic_modifiers.txt`,
added at formation, every value a variable (`how_to_add_a_dynamic_modifier.md`
pattern). Starting variables for Pawlissier:
`CKG_np_lok_food_resources_factor`, `CKG_np_production_speed_hydroponics_farm_factor`.
Other houses add their own variables to the same modifier later. Focus tooltips:
"Modify §YThe Nobles Provide§! by:\n...". Tier spirits and Ascendant are normal
ideas (they need `research_bonus`, which dynamic modifiers cannot hold).

### 3.8 Food technology category

Add `cat_food` to `common/technology_tags/00_technology.txt`, add it to the
categories of the 23 `lok_food_*` / `lok_hydroponics_*` techs (keeping their
current categories), loc `cat_food:0 "Food"` (category name used by
`add_tech_bonus` and research tooltips).

### 3.9 Focus tree layout

```
y0..~5   Königplans: 6 branches side by side (root -> A -> B | C -> D)
gap
row 1    [slot1 Pawlissier] [slot2 Chameownix] [slot3] [slot4] [slot5]
gap
row 2    [slot6] [slot7] [slot8] [slot9] [slot10]
```

House subtree (5 wide × 5 tall, x relative to the root; matches the user's image):

```
y+0                    1 root
y+1          5 ─────── 2 tier 10 ─────── 9
y+2   6 ──── 7 ─────── 3 tier 20 ──── 10 ──── 11
y+3          8 ─────── 4 tier 30 ─────── 12
y+4                    13 ascendant (needs 8, 4 and 12)
```
x offsets: row1 -1/0/+1, row2 -2..+2, row3 -1/0/+1. Slot centres every 6
columns (one empty column between subtrees). Final coordinates are set with
`agent_tools/focus_layout.py` during implementation.

Slot mechanics: each slot has a placeholder focus `CKG_unrevealed_house_<slot>`
("Unrevealed Noble House", no effect, `available = { always = no }`), shown by
`allow_branch` while the slot is empty. Each house's root sits at a home
position, hidden by `allow_branch` until accepted, with 10 `offset` blocks
(`check_variable = { CKG_house_slot_array^<id> = <slot> }`) that move the whole
branch into its slot. So any house can take any slot in acceptance order;
`mark_focus_tree_layout_dirty` refreshes the layout. Hidden subtrees may share
positions. Fallback if offsets misbehave in game: fixed slot per house.

Focus IDs: generic parts use the numeric ID so shared effects can address them
by meta_effect: `CKG_house_<id>_root`, `_tier_1`, `_tier_2`, `_tier_3`,
`_ascendant`. House-specific ones get readable IDs (`CKG_pawlissier_...`).
Tier focuses: `available` = house holds >= N states (custom trigger tooltip),
completed automatically by `CKG_refresh_houses` (player can also click them).

### 3.10 House Von Pawlissier (101), full content

| # | Focus | Needs | Reward |
|---|---|---|---|
| 1 | House Von Pawlissier (`CKG_house_101_root`) | completed on acceptance | none |
| 2 | 10 states (`_tier_1`) | 10 held states | spirit: -0.10 daily PP, +5% `cat_food` research |
| 3 | 20 states (`_tier_2`) | 20 | swaps to -0.15 PP, +10% |
| 4 | 30 states (`_tier_3`) | 30 | swaps to -0.20 PP, +15% |
| 5 | Restore the Catsden Estates | 1; Pawlissier holds Catsden (580) | 580: +1 civ, +1 hydroponics farm, +5% prod (`increase_state_productivity`) |
| 9 | Stronberg Terraces | 1; holds Stronberg (651) | 651: +25 food (`add_resource`) |
| 6 | Kiat Ricefields | 2; holds Kiat (581) | 581: +25 food |
| 7 | Grants for Fertilizer Management | 2 | 3 × 100% `cat_food` research bonus (`add_tech_bonus`, uses 3) |
| 10 | Agricultural Re-Mechanization | 2 | Nobles Provide: +10% food production (`lok_food_resources_factor`) |
| 11 | Noble Farm Stewards | 2 | state dynamic modifier `CKG_noble_stewards_state` (+10% `compliance_growth`) on all Pawlissier states now and on every later grant (house in `CKG_stewards_houses_array`) |
| 8 | Experimental Crop Imports | 3 | Nobles Provide: +25% hydroponics farm build speed |
| 12 | Monopoly over Punchiestadt | 3; holds Punchiestadt (583) | doubles the Orchards wonder: state flag read inside `apply_wonder_effects`' meta block (×2), then re-apply |
| 13 | Pawlissier Ascendant (`_ascendant`) | 8, 4 and 12 | spirit replaces tier spirit: -0.25 PP, +20% `cat_food` research; +5% prod in a state whenever a hydroponics farm is built there |

Ascendant farm rule reuses the agenda's monthly per-state farm baseline (moved
into `CKG_nobles_effects.txt`): monthly, +5% productivity × new farms per state.
"Food research speed" is implemented as idea `research_bonus = { cat_food = x }`.
Costs: 35 days (5) for player-taken focuses unless told otherwise.
Spirit IDs: `CKG_pawlissier_tier_1/2/3`, `CKG_pawlissier_ascendant`; icons
reuse existing vanilla/mod idea sprites.

### 3.11 House Chameownix (103), test skeleton

Same 13-node shape, generic IDs for root/tiers/ascendant, eight
`CKG_chameownix_placeholder_<n>` focuses, empty rewards and empty loc. Tier
auto-completion works (no spirits yet).

### 3.12 Königplans (expansion, top of the tree)

Each branch: new root focus "Königplan X" -> existing focus A -> existing B and C
side by side -> existing D (D needs B and C, Q11). Reused focuses keep their war
declarations and rewards but lose their old coring-threshold reductions and
`CKG_has_parliamentary_support`. Proposed mapping (Q12):

| Königplan | A | B / C | D | followers kept under them |
|---|---|---|---|---|
| Schlussfaschism | PAW `CKG_northern_purrgundy` | SIL `CKG_stamp_out_elwins_influence` / Breakaways (Q13) | HYP `CKG_crush_silly_mechanists` | `CKG_the_northern_naval_base` |
| Ost | NKB `CKG_march_to_purrsia` | NEU `CKG_crush_northern_racism` / FRA `CKG_strike_at_frankfurr` | NAV `CKG_our_loyal_fleet` | `CKG_reinstate_king_walter`, `CKG_restore_purrsia`, `CKG_modern_institute` |
| Westen | CLE `CKG_integrate_the_rattish` | ELO `CKG_eastern_purrgundy` / AUR `CKG_crush_the_mad_herald` | MEC `CKG_cross_high_sea` | `CKG_healing_the_scars_of_kaiserism` |
| Süd | PRL `CKG_down_south_in_capitalism_land` | CAT `CKG_southern_breadbasket` / MEO `CKG_towards_the_frontier` | HIM `CKG_strike_at_himezulte` | `CKG_hand_out_noble_titles`, `CKG_the_house_of_catburg`, `CKG_southern_center_of_learning`, `CKG_a_modern_airbase_for_a_modern_kingdom` |
| Feline | OST `CKG_royal_logistics_clique` | WPR `CKG_onto_the_mountains` / MEW `CKG_stamp_out_communism` | STR `CKG_restore_order_to_the_east` | `CKG_royal_ski_resort`, `CKG_a_little_bit_of_stern_action`, `CKG_restore_bavawria` |
| Ezikanien | PTQ `CKG_the_ludenclaws` | IMF `CKG_reclaim_the_frontier` / ZUS `CKG_an_alliance_with_the_zuspri` | - | Zuspri branch: `CKG_the_zuspri_march`, `CKG_fortify_against_the_nekeox`, `CKG_our_lifeblood` |

Breakaway candidates (Q13): `CKG_destroy_the_katzenvolk` (KTV Meop),
`CKG_a_deal_with_fritz` (KKH Meowenberg), `CKG_a_deal_with_alice` (KVK),
`CKG_utilize_the_bunkers` (BLM/PMB), `CKG_northern_minerals` (BLM),
`CKG_rally_northern_monarchists`.
Not mapped (Q14): LIO `CKG_the_staunch_defenders_of_katzenkind`,
`CKG_a_modern_knightly_order` (Meorner); KTW `CKG_the_mewtails_heritage`;
WAC `CKG_liberate_katzens_of_wacegia`; and ~20 economy focuses
(`CKG_the_heart_of_the_herzlands`, `CKG_the_northern_breadbasket`,
`CKG_house_of_chameownix`, `CKG_drilling_ever_deeper`, `CKG_riches_of_meopinstaat`,
`CKG_reconnecting_south_and_center`, `CKG_the_forges_roar`, `CKG_gateway_to_solakea`,
`CKG_securing_the_channel`, `CKG_southern_logging`, `CKG_drakwald_dams`,
`CKG_feline_sea_ports`, `CKG_the_great_dockyards`, `CKG_the_great_airbase`,
`CKG_the_riches_of_the_katpines`, `CKG_to_connect_our_kingdom`,
`CKG_the_royal_superhighwah`, `CKG_mend_macaquian_ties`,
`CKG_refurbish_auralian_docks`).

### 3.13 House list (decision view) and State Action

- House list keeps `TAI_estates_scripted_gui` / `TAI_estates_gui` but becomes
  compact rows: house name + "12/30 states", selected-row highlight, small
  Elated/Outraged marker, and a "Summon (£pol_power N)" button on dismissed rows.
  Parliament diagram, support block, portraits, stats and agenda book removed
  from the window. Clicking a row sets `currently_managing_noble_house`.
- State Action (same generated button and slot): visible on Crown land
  (`substate_id = 0`) of the kingdom; enabled when a house is selected and it has
  fewer than 30 states. No revocation, no PP cost, no cooldown. Tooltip:
  "Grant to House X (12/30)", "Coring threshold: 60%/40%", and
  "Claimed by: ..." built from one scripted-loc entry per house
  (`[CKGClaim101][CKGClaim103]...`, each returning "House name\n" or "").
  Noble land shows "Held by House X" and no button.

## 4. Implementation phases

Each phase ends with `python agent_tools/check.py` on the changed files and a
CURRENT_STATUS entry. Old content is disconnected, not deleted, until Phase 9.

1. **Foundation.** Constants file, `CKG_is_noble_house_id`, IDs 114-118 (names,
   map colours, scripted-loc names/portrait fallbacks), array sizes, replace the
   hard-coded `< 113` checks. `cat_food` category + tagging + loc.
2. **Core noble system.** `CKG_nobles_effects/triggers` (+ .md), accept / dismiss /
   summon / grant / refresh / mood / claims / coring clear; strip agendas, drift
   and seats out of the recount; formation hook in `TAI_proclaim_the_corronation`
   (keep founding split per Q10, clear coring array, add Nobles Provide, accept
   101 and 103 into slots 1-2); ownership-change hook; Ascendant monthly farm hook
   moved off the agenda code.
3. **UI.** House list rows, summon button, State Action rewrite and claim tooltip.
   The State Action generator (`plans/olc-space-logistics/gen_state_actions.py`)
   is only re-run if the button set changes; otherwise edit the CKG triggers/effects
   it calls.
4. **Focus tree skeleton.** Rewrite `CAT_KINGDOM.txt` layout: 10 placeholders,
   house home positions with offset blocks, Chameownix skeleton, Pawlissier
   structure, tier auto-completion wiring. Remove `CKG_has_parliamentary_support`
   from every kept focus.
5. **Pawlissier content.** Spirits, Nobles Provide variables, stewards state
   modifier, Punchiestadt doubling in `apply_wonder_effects`, all loc
   (names from the user; descs empty; tooltips in vanilla style).
6. **Königplans.** Six roots, rewire the reused focuses with prerequisites and
   relative positions, drop their coring-threshold effects, replace their
   `CKG_establish_<house>` calls with arrival events. Unmapped focuses handled per Q14.
7. **Arrival events and missions.** `CKG_nobles` namespace, generic event, promise
   mission template, debug decision. Mood ideas `CKG_house_<id>_elated/_outraged`
   (32, template-generated), overmighty idea.
8. **Disconnect the old system.** `CKG_has_parliamentary_support` removed from the
   43 diplomacy triggers, 35 laws and events; PM decisions/election mission,
   agendas (`CKG_agendas_on_actions.txt`), opinion/drift/demanding logic, CKG_estates
   .1-.4 settlement events, revocation and cooldown made unreachable (per Q3-Q5).
   Update `agent_tools/validate_ckg.py` and `agent_tools/test_ckg_estate_counting.py` to the new
   contracts (they assert the old ones and will fail otherwise). Run
   `country_overview.py TAI --write`, update TAI.md notes, DECISIONS, CURRENT_STATUS.
9. **Cleanup (separate, after in-game testing).** Delete dead files, effects,
   triggers, loc keys, GUI elements, constants and the 2026-12-01 estates plans'
   leftovers; one dedicated plan and commit.

Later work (not in this plan): the other 14 house subtrees and arrival
conditions, the real claim map, slots 11-12 if wanted (Q1).

## 5. Files expected to change

New: `common/scripted_effects/CKG_nobles_effects.txt` (+ `.md`),
`common/scripted_triggers/CKG_nobles_triggers.txt`,
`common/script_constants/CKG_nobles_constants.txt`, `events/CKG_nobles_events.txt`,
`common/decisions/CKG_nobles_decisions.txt` (missions, debug),
`common/ideas/lok_CKG_nobles_ideas.txt`, `localisation/english/CKG_nobles_l_english.yml`,
`agent_tools/gen_ckg_house_claims.py` + `CKG_house_claims.json`.
Edited: `common/national_focus/CAT_KINGDOM.txt` (rewrite), `TAI.txt` (coronation
reward), `LOK_scripted_effects.txt` (grant/recount, wonder doubling),
`LOK_on_actions.txt` (ownership hook), `LOK_dynamic_modifiers.txt`,
`common/technology_tags/00_technology.txt`, `common/technologies/industry.txt`,
`TAI_estates_scripted_gui.txt`, `interface/TAI_estates.gui`,
`CKG_estates_triggers.txt` / `CKG_estates_effects.txt` (State Action path),
`LOK_substates_map_mode.txt`, scripted loc files, `diplomacy_scripted_triggers.txt`,
the three law idea files, CKG events, `agent_tools/validate_ckg.py`.

## 6. Risks / to verify in game

- `offset` + `allow_branch` refresh after `mark_focus_tree_layout_dirty` (fallback:
  fixed slots).
- `complete_national_focus` on a focus whose `available` is false at that moment
  (tiers keep `available` true when the count is met, so this should not matter).
- `compliance_growth` inside a state dynamic modifier.
- `research_bonus` with a new mod category in ideas and `add_tech_bonus` tooltip text.
- Clearing `potential_cores_array` must not touch other systems that refill TAI's
  array (audit the 13 `add_core_of` / `potential_cores_array` uses in
  CAT_KINGDOM.txt / CKG_events.txt).

## 7. Open questions (my default in brackets)

1. Slots: 10 houses at once, then nothing else? What did "two more unlocked to
   core new conquests" mean? [10 slots; accepting is blocked when full.]
2. Meorner (112) is not in the 16: drop it? [Drop; LIO focuses stop creating it.]
3. Prime ministers (6 PM decisions) and the absolute/constitutional monarchy
   spirits: part of the removed Estates General? [Remove PMs; keep monarchy spirits.]
4. Keep `noble_house_substate_modifier` (-50% factories/resources, +50% food,
   -25% build speed) on noble land? [Remove it; houses give their bonuses
   through their trees.]
5. Puppet/autonomy offers of CKG_estates.1-.4 (Bayarn, Ludenclaw, Highclaw,
   Purrsen): drop them for the arrival events? [Drop.]
6. Arrival conditions per house: done house by house later? [Yes; only the
   framework and the debug decision now.]
7. Summoning a dismissed house: accepts it directly for PP, or re-fires the
   event? [Accept directly, 50 PP.]
8. Promise mission terms. [Grant 3 of its claimed states within 365 days;
   success Elated, failure Outraged.]
9. Mood spirits: duration and values, same for every house? [180 days; Elated
   +10% stability, +0.10 PP; Outraged -10% stability, -0.15 PP; generic per house.]
   Other triggers for moods, e.g. giving a claimed state to a different house
   outrages the claimant? [Not now.]
10. Founding: keep the 6/6 split of TAI's starting states? Overmighty test: share
    of all kingdom states, and from what size? [Keep 6/6; >50% of all owned states,
    only checked once the kingdom owns 20+ states.]
    Overmighty penalty values? [-25% stability, -0.5 daily PP, -20% factory output.]
11. Königplans: does D need both B and C, or either? Do roots cost time or give
    anything? [Both; roots 7 days, no effect.]
12. Is the mapping table in 3.12 right (which existing focus is A/B/C/D, which stay
    as followers)?
13. "Breakaways": one new focus covering all of them, or the existing breakaway
    focuses side by side? [Existing ones side by side under PAW, HYP needs SIL only.]
14. Unmapped focuses (LIO, KTW goal, WAC, ~20 economy focuses): attach under the
    nearest Königplan, keep as standalone, or park them until cleanup?
    [Attach under the nearest Königplan node, unchanged.]
15. Tier spirits: permanent once reached, or follow the current count (lost if the
    house drops below 10/20/30 by war)? [Follow the count; focuses stay done.]
16. Ascendant farm bonus: states held by Pawlissier only, or every kingdom state?
    [Pawlissier states only.]
17. House root focus: completed automatically on acceptance, or taken by the
    player? [Automatic.]
18. Spellings: "Krallenzollern" (you wrote Krallenzolelrn), "Bayarn" vs "Bayern",
    "Pawlissier" (loc has "Von Pawlissier"). [Krallenzollern, Bayarn, Pawlissier.]

## 8. User answers (2026-12-06) and what was implemented

Answers (override section 3/7 where different):
1. "Two more" = future post-Herzlands foreign houses (e.g. Roqualia). Not now.
2. Tabbwalde dropped; Meorner (112) stays. New IDs: 114 Beumien, 115 Glong,
   116 Krallenzollern, 117 Verratel (all names start with "Von").
3. Prime ministers unchanged for now (to be granted via houses/focuses later).
4. (not answered) default used: `noble_house_substate_modifier` is no longer applied.
5. CKG_estates.1-.4 puppet offers dropped.
6. Arrival conditions later, house by house.
7. Summoning accepts the house directly for PP (50).
8. No promise missions yet (event has Accept / Tell them to shoo only).
9. Each house has its own Elated/Outraged spirits, identical for now.
10. Founding: 5 states each (of TAI's 12 starting states; 2 stay Crown with 84).
    Overmighty defaults kept: >50% of owned states, checked from 20 states.
11. D needs either B or C; roots 7 days, no effect.
12. Mapping table accepted. 13. Breakaways side by side.
14. Conquest focuses attached under a node; 23 economy focuses parked.
15. Tier spirits permanent. 16. Ascendant farm bonus: Pawlissier states only.
17. House root completes automatically on acceptance.
18. Krallenzollern, Bayarn, Pawlissier, all "Von".
- Focus IDs `CKG_<House>_<n>`: 0 root, 1/2/3 tiers, 4 Ascendant, 11/12, 21-24, 31/32.
- Empty test trees for Bayarn, Ludenclaw, Kattensbach plus debug arrival events.

Implemented (files):
- New: `common/scripted_effects/CKG_nobles_effects.txt` (+ `.md`),
  `common/scripted_triggers/CKG_nobles_triggers.txt`,
  `common/script_constants/CKG_nobles_constants.txt`,
  `common/dynamic_modifiers/CKG_dynamic_modifiers.txt` (`CKG_nobles_provide`,
  `CKG_noble_stewards_state`), `common/ideas/lok_CKG_nobles_ideas.txt` (32 mood ideas,
  `CKG_overmighty_house`, Pawlissier tiers/Ascendant),
  `common/scripted_localisation/CKG_nobles_scripted_loc.txt`,
  `common/national_focus/CKG_parked_focuses.txt` (`CKG_PARKED_TREE`, never loaded),
  `events/CKG_nobles_events.txt` (`CKG_nobles.105/.107/.108`),
  `localisation/english/CKG_nobles_l_english.yml`.
- Rewritten: `common/national_focus/CAT_KINGDOM.txt` (6 Königplans with 44 reused
  focuses, 10 placeholders, 5 house trees), `interface/TAI_estates.gui`,
  `common/scripted_guis/TAI_estates_scripted_gui.txt`, `agent_tools/validate_ckg.py`.
- Edited: TAI.txt coronation (setup before tree load, refresh after),
  `CKG_estates_effects.txt` (`CKG_state_estate_click` grant only),
  `CKG_estates_triggers.txt` (State Action triggers; Parliament trigger neutered),
  `LOK_on_actions.txt` (weekly refresh, ownership hook), `CKG_agendas_on_actions.txt`
  (monthly farms), `LOK_scripted_effects.txt` (wonder monopoly ×2),
  `lok_general_decisions.txt` (kingdom excluded from the Herzlands coring refill),
  `CKG_events.txt` (Goridolf/Clatz establishment calls removed), technology tags +
  23 food techs (`cat_food`), substate names/colours/scripted loc for 114-117,
  `test_ckg_agendas.py` (one obsolete test skipped).
- Reused-focus changes: `CKG_has_parliamentary_support`, `CKG_can_establish_house`,
  `CKG_can_release_*_puppet`, coring-threshold reductions and `add_core_of = ROOT`
  removed; `CKG_establish_*` calls removed; CKG_estates.1/.2 replaced by
  `CKG_nobles.107/.108`, .3/.4 removed; `CKG_the_zuspri_march` and
  `CKG_an_alliance_with_the_zuspri` mutually exclusive; 18 focuses got
  `ai_will_do = { factor = 1 }`. Catsden reward adds 2 shared building slots so
  the civ and farm can be built.

Cleanup phase (9) must delete: Parliament references (43 diplomacy, 35 laws, events),
agendas (`CKG_agendas_*`, tech hooks), opinion/drift/seat code in
`calculate_noble_house_power`, `TAI_estates_init`, old establish/release effects,
CKG_estates events, `noble_house_substate_modifier`, unused loc/GFX, old tests.

## 9. Round 2 (user feedback after the first in-game test, 2026-12-06)

- Focus x coordinates doubled (house nodes 2 apart, slots 10 apart, Königplan roots at
  x 4/12/18/24/32/38).
- Königplans keep only conquest focuses (29 + 6 roots). Parked as well (now 38 in
  `CKG_parked_focuses.txt`): naval base, Mewtail heritage, Walter, Restore Purrsia, Institute,
  Scars of Kaiserism, noble titles, Catburg, Highclaw/Meon, airbase, knightly order, ski resort,
  stern action, Restore Bayarn, Ludenclaw Quarries. Side effect: nothing in the live tree offers
  the absolute/constitutional choice (CKG_event.1) any more, and Bayarn/Ludenclaw only arrive
  through `CKG_unlock_house_*` or the debug events.
- All 16 houses have a (blank) tree; `CKG_unlock_house_<name>` for each.
- Overmighty: no outrage; new idea modifiers (-0.1% weekly stability and war support, -25%
  stability, factory and dockyard output, construction speed, -20% compliance growth, +20%
  resistance growth); events CKG_nobles.1 (becomes) / .2 (no longer); State Action warning.
- House list rows are single buttons (text on the button) so clicks select; rows show the
  share of land, red above 50%.
- Crown land = owned and not held by an accepted house, so conquered states with another
  country's substate ID can be granted. Grants set `previous_owner`.
- House list value renamed `substate_id` -> `ckg_list_house`: a temp variable shadows a state
  variable of the same name inside every_owned_state. Cleanup: the old unused
  `TAI_noble_houses` scripted GUI in `lok_decisions.txt` (+ its window in `lok_decision_guis.gui`).

## 10. Round 4 (2026-12-07)

- House trees use the user's Pawlissier layout: 12 focuses, `_4` removed; `_3` is the
  Ascendant (30 states + `_31` and `_32`). `_1`/`_2`/`_3` are no longer auto-completed but
  keep their 10/20/30-state requirement; names "Bolster the Von X", "Elevate the Von X",
  "X Ascendant". `CKG_pawlissier_tier_3` idea removed (Ascendant swaps out tier 2).
- Eight house slots (two rows of four): `max_accepted` 8, `slot_array_size` 9.
- `CKG_at_the_heart_of_the_herzlands` ("At the Heart of the Herzlands", 7 days, no effect)
  is the only absolute Königplan focus: the six roots are relative to it and need it.
- The Königplan section is hand-edited by the user; the generator
  (`gen_ckg_tree.py` in the agent scratchpad) is only used for the NOBLE HOUSES section now.
