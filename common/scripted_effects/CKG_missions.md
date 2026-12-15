# Cat Kingdom missions

In TAI country scope, CKG_dispatch_mission = yes draws one eligible house
and then one eligible request. The monthly hook and CKG_debug_dispatch use
the same gates and offer events. Only the dispatcher has a debug decision.
The draw builds temporary lists of eligible house IDs and then offer IDs.
A single candidate skips the random roll. Chameownix uses country events
with the generic portrait. Search game.log for CKG mission draw and CKG
mission offer to compare selection and event delivery.
CKG_issue_101 = yes reserves Pawlissier before the popup.
Acceptance starts the timer and records baselines. Both refusals and all
outcomes call CKG_close_request with temp substate_id_temp set to the house ID.
It releases the slot and applies the 180-day cooldown.

CKG_track_construction counts increases over state highs for farms, military
factories and AA. CKG_count_siege adds only positive daily changes in total
fielded and stored inventory. The grant effect counts new estates only while
the recipient is in CKG_land_requests. Each house has one such mission.
