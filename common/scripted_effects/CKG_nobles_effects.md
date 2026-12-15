# CKG_nobles_effects.txt — Cat Kingdom noble houses

Plan and design: `modding_documentation/agent_memory/plans/ckg-noble-houses-rework.md`.
Tuning: `common/script_constants/CKG_nobles_constants.txt` (`constant:ckg_nobles.*`).
Triggers: `common/scripted_triggers/CKG_nobles_triggers.txt`.

## Data (country scope = the kingdom, TAI with `forming_cat_kingdom`)

| Name | Kind | Meaning |
|---|---|---|
| `CKG_accepted_houses_array` | array | accepted houses (max `max_accepted` = 8) |
| `CKG_dismissed_houses_array` | array | houses sent away, can be summoned |
| `TAI_unlocked_noble_house_array` | array | introduced houses (accepted + dismissed) |
| `CKG_house_slot_array^<house>` | array | focus-tree slot 1..8 of a house (0 = none) |
| `CKG_slot_house_array^<slot>` | array | house in a slot (0 = empty, shows "Unrevealed Noble House") |
| `noble_house_states_array^<house>` | array | states held, rebuilt by `CKG_refresh_houses` |
| `currently_managing_noble_house` | var | house selected in the list for State Action grants |
| `CKG_selected_house_states` | var | states of the selected house (for triggers/tooltips) |
| `CKG_kingdom_states`, `CKG_crown_slots_used` | var | owned states / permanent Crownland designations |
| `CKG_overmighty_house` | var | house above `overmighty_share`, or 0 |
| `CKG_overmighty_event_house` | var | house named by events CKG_nobles.1/.2 |
| `CKG_house_share_array^<house>` | array | share of owned states (0..1), house list |
| `CKG_grant_makes_overmighty` | flag | one more state would make the selected house overmighty (State Action warning) |
| `CKG_stewards_houses_array` | array | houses whose states get `CKG_noble_stewards_state` |
| `CKG_farm_productivity_houses_array` | array | houses whose states gain prod per new farm |

State data: `substate_id` (house ID or 113 for Crownland,
see trigger `CKG_state_unassigned`; conquered states may keep another country's ID), array `CKG_claiming_houses`, flags
`CKG_noble_coring` (state put in the coring array by a grant), `CKG_wonder_monopoly`,
`CKG_farm_baseline_set` + var `CKG_farm_baseline`.

House IDs: 101 Pawlissier, 102 Catburg, 103 Chameownix, 104 Kibbles, 105 Kattensbach,
106 Purrsen, 107 Bayarn, 108 Ludenclaw, 109 Goridolf, 110 Highclaw, 111 Clatz, 112 Meorner,
114 Beumien, 115 Glong, 116 Krallenzollern, 117 Verratel. 113 = Mewtail, the Crown.

## Effects

All house effects read temp `substate_id_temp` (house ID).

- `CKG_nobles_setup` (once, coronation, before `load_focus_tree`): claims, empties the
  coring array, adds `CKG_nobles_provide`, accepts 101 and 103 (slots 1-2), gives each
  `founding_states_per_house` of TAI's starting states (84 stays Crown).
  Call `CKG_refresh_houses` after the tree is loaded.
- `CKG_accept_house` / `CKG_accept_house_silent`: accept, take the next free slot,
  `mark_focus_tree_layout_dirty`, refresh (root focus auto-completes).
- `CKG_unlock_house_<name>` (16, lowercase house name, e.g. `CKG_unlock_house_bayarn`):
  accept that house if `CKG_can_accept_house` (not accepted, fewer than 8 houses).
- `CKG_dismiss_house`: send away; available for summoning.
- Summon decisions pay 150 PP and call CKG_accept_house.
- `CKG_grant_state_to_house` (state scope, ROOT = kingdom): set `substate_id` and
  `previous_owner` (so a later occupation is not mistaken for a change of owner); if not a
  core, `CKG_set_noble_coring_threshold` puts it in `potential_cores_array` at
  `grant_compliance` (60) or `claim_compliance` (40) if the house claims it; stewards
  modifier and farm baseline. Callers check room and refresh.
- `CKG_refresh_houses`: recount, land shares, the grant warning flag,
  `CKG_complete_house_focuses`, `CKG_check_overmighty`, decision counters. Safe to call any time; runs on grants, acceptance and on_weekly_TAI.
- `CKG_complete_house_focuses`: per house (all 16 have a tree), completes only the root
  `CKG_<House>_0` once accepted. `_1/_2/_3` (10/20/30 states) are taken by the player.
  **Add a block when a house is added.**
- `CKG_set_house_mood`: temp `ckg_mood_temp` 1 = Elated, -1 = Outraged; timed ideas
  `CKG_house_<ID>_elated/_outraged` (`mood_days`), each removes the other.
- `CKG_check_overmighty`: above `overmighty_share` of owned states (once the kingdom has
  `overmighty_min_states`): idea `CKG_overmighty_house` and event CKG_nobles.1; when no
  house is overmighty any more the idea goes and CKG_nobles.2 fires. No mood change.
- `CKG_apply_house_stewards`, `CKG_enable_house_farm_productivity`,
  `CKG_monthly_noble_farms` (on_monthly_TAI), `CKG_add_noble_food` (state scope):
  reusable house-focus rewards.
- `CKG_init_house_claims`: hand-edited claim lists (state -> house). Claims may overlap.
- `CKG_on_noble_state_lost` (state scope, ownership change): leaves the old owner's
  coring array, loses stewards/monopoly/farm baseline.

Pitfall: never name a temp variable (or a dynamic-list value) `substate_id`; inside
`every_owned_state` it hides the state variable.

## Focus tree contract

House focus IDs are `CKG_<House>_<n>`: 0 root (auto), 1 "Bolster the Von X" (10 states),
2 "Elevate the Von X" (20 states), 3 "X Ascendant" (30 states, needs 2);
11/12 beside 1, 21/24 and 22/23 around 2, 31/32 above 3 (layout drawn by the user on
Pawlissier). Eight slots, two rows of four.
The root has `allow_branch` on acceptance and seven `offset` blocks (slots 2-8) reading
`CKG_house_slot_array^<ID>`; children use `relative_position_id = CKG_<House>_0`.

Milestones complete automatically and swap the previous spirit. Each house
reduces PP gain by 5%, 10% or 15% at the respective tiers.
In state scope, CKG_sync_estate_mood reads the owner and substate ID.
It applies one matching estate modifier or clears both on return to neutral.

## Example: a debug arrival

```
set_temp_variable = { substate_id_temp = 107 }
CKG_accept_house = yes   # Bayarn takes the next slot, its branch appears
```

## Management and expansion

CKG_toggle_estate (country, temp substate_id_temp) toggles the State Action
recipient and refreshes counts. Example: CKG_manage_103 selects Chameownix.
CKG_ski_reward (state) pays the owner once, tracked by CKG_ski_paid.
CKG_record_accessions snapshots eligible TAI land at setup and after settlements.
CKG_check_accessions (TAI on peace or annexation) schedules .206/.212 for new
qualifying land. They check ownership and capacity before .106/.112.
Console arrival IDs are the house numbers above. No debug event for the Crown.

## Crown Authority

Country scope. Use CKG_increase_crown_authority = yes once per point.
CKG_crown_pp stores 0.05 times authority, even with unused capacity.
CKG_designate_crownland runs on the selected state with the kingdom as ROOT.
It immediately cores the state and permanently consumes one slot. The
CKG_permanent_crownland flag survives ownership changes. CKG_restore_crownland
restores the map color and modifier on owned estates during the house refresh.
The list percentage uses currently owned Crownland, while the capacity
counter includes all designations. The debug decision adds one point.
