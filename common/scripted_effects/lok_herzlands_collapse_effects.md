# Collapse of a Herzlands Uniter

Started when a Uniter drops below 0% war support (`lok_update_herzlands_pressure`) by AUR_event.40 and .41, or by debug decisions. AUR has the flag `exempt_from_warlord_collapse_mechanics` (history file), so war support never brings it down. Rules: `agent_configuration/memory/plans/herzlands-warlords.md`.

| Effect | Scope | Does |
| --- | --- | --- |
| `lok_start_herzlands_collapse` | Uniter, must be ROOT | Peace, subjects freed, faction left, living nations get their cores back, dead ones except KTW rebel with their original tag, all at war with the Uniter. |
| `lok_create_collapse_nation` | dead nation, ROOT the Uniter | Its capital or most populated free core, a random ideology. |
| `lok_share_out_collapsing_forces` | Uniter, must be ROOT | Input temp `lok_collapse_handout`: part of its present forces to split equally between the living sides. |
| `lok_check_collapsing_uniters` | any | Daily from `on_daily_ZZZ`. Fells a Uniter that controls no state. |
| `lok_fell_herzlands_uniter` | Uniter, must be ROOT | A collapsing Uniter that falls. Other Uniters get a normal peace conference. Ends its wars first, so there is no peace conference. Enemies own what they control, the rest goes ring by ring to neighbouring splinters, or victors if there are none. |
| `lok_return_land_outside_herzlands` | Uniter, must be ROOT | Land no warlord owned at the start goes back to its first owner (`lok_starting_owner`). A dead one is released in peace on its original cores. |
| `lok_free_subjects_and_leave_faction` | Uniter, must be ROOT | Frees subjects, leaves or dissolves the faction. |
| `lok_settle_occupied_states` | Uniter, must be ROOT | Occupiers and living warlords get their cores, then the occupiers the rest of what they held. |
| `lok_give_rebels_more_states` | Uniter, must be ROOT | Grows each rebel to a connected block of 1 to 4 of its cores (`starting_states_max`). |
| `lok_spawn_splinter_garrisons` | splinter or released nation | Input temp `lok_collapse_garrisons`: infantry and as many motorized divisions in each owned state, and fuel. |
| `lok_make_splinter_regionalist` | side | Regionalist flags, spirit and war support modifier, no national content. |
| `lok_give_splinters_their_cores` | Uniter, must be ROOT | At the fall: cores and claims on the own land, none elsewhere in the land of other splinters. |

The others are steps of these. Events: `lok_herzlands.10` start, `.11` weekly handout, `.12` fall, `.13` and `.14` write reports,
`.2` to the Uniter, `.19` to its enemies, `.20` to other Uniters, `.21` to living warlords that get cores back.
The Uniter keeps its splinters ("sides") in the
array `lok_collapse_sides`. Numbers are in common/script_constants/lok_herzlands_collapse_constants.txt.

Example, in an event of the Uniter: `lok_start_herzlands_collapse = yes`

No civil wars and no dynamic tags, by decision of the user. The only exception is the Cat Kingdom, which falls apart into up to 8 noble houses, see lok_noble_house_effects.md.
