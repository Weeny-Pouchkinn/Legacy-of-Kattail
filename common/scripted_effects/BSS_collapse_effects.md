# BSS collapse effects

Sudflusionien (BSS) breaks up in two phases. Plan and event tree:
`agent_configuration/memory/plans/bss-collapse.md`. Successor regions are the
successors' starting cores in `history/states`, so no state list lives in script.

| Effect | Scope | Inputs | Does |
| --- | --- | --- | --- |
| `bss_collapse_split` | BSS, ROOT = BSS | optional event target `bss_player_choice` | Phase 1. KIP takes its region first; Dietrich is flagged `bss_stays_behind`, snapshotted for the High Command and retired (shows Missing); every other BSS character goes to KIP and KIP promotes Kattman (authdem), before any other unit transfer can carry generals away; then the player's pick takes its region and `change_tag_from = ROOT`; then WHA, EHA, FEN. Removes every BSS core, notifies the High Command, fires news `.3`, schedules FEN's `.10` after `@BSS_FEN_COLLAPSE_DELAY`. Sets global flag `bss_collapse_happened`. |
| `bss_collapse_fen_split` | FEN, ROOT = FEN | optional `bss_player_choice` | Phase 2: player's pick first, then PEN, JAA, ULA. Gives PEN the timed flag `bss_pen_independence_cooldown` (`constant:bss_collapse.pen_integration_wait_days`). News `.11`. Global flag `bss_fen_collapse_happened`. |
| `bss_successor_takes_region` | successor country (may not exist yet), ROOT = collapsing country | temp `bss_remaining_states` | Once per successor (country flag `bss_successor_spawned`): every ROOT-owned state cored by the successor is remilitarized and transferred, ROOT hands over `region / remaining` of its units and stockpile (`transfer_units_fraction` via `meta_effect`), `bss_remaining_states` is reduced, garrisons spawn. |
| `bss_spawn_garrisons` | country | `constant:bss_collapse.garrisons_per_state` | Adds the "Basic Garrison" template (4 infantry) and that many divisions in each owned state. |
| `bss_collapse_flip_species` | BSS, before states move | `constant:bss_collapse.haranian_species`, `katzen_species`, `no_minority_species` | Heartland states (not FEN- or KIP-cored): Haranian majority, Katzen minority. KIP-cored states: Katzen, no minority. |
| `bss_take_blimp_carriers` | BSS | none | Sets temp `bss_blimp_carriers` to its blimp carrier battalions; if any, clears their state bonuses, deletes the "Armored Blimp Carrier" divisions and the blimp flag. |
| `bss_give_blimp_carriers` | KIP (spawned) | temp `bss_blimp_carriers` | Rebuilds that many blimp carrier divisions in its capital and sets `has_armored_blimp_carrier`. |
| `bss_fortify_kipu` | KIP | `constant:bss_collapse.kipu_fort_level` | Land forts and coastal forts in every province, anti-air in every owned state, at that level (`set_building_level` via `meta_effect`). |
| `bss_fortify_coast` | country | temp `bss_fort_level` | Coastal forts at that level in every coastal province it owns. Used by Kipu and by `BSS_close_borders`. |

Side effects: temp variables `bss_remaining_states`, `bss_region_states`, `bss_unit_share`,
`bss_garrisons`, `bss_core_threshold`, `bss_pen_wait`; event targets `bss_successor`,
`bss_garrison_owner`.

Order matters: a successor must exist (own a state) before it receives units, characters
or the player, and the collapsing country must still own states when the player switches.

Example (BSS event option, player picked West Harania):

```
hidden_effect = {
	WHA = { save_event_target_as = bss_player_choice }
	bss_collapse_split = yes
}
```
