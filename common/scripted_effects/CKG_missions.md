# Cat Kingdom missions

In TAI country scope, CKG_dispatch_mission = yes draws one eligible house
and then one eligible request. The monthly hook and CKG_debug_dispatch use
the same gates. The debug draw sets CKG_debug_offer_mode for country popups.
Specific debug buttons reserve the slot and fire a country event directly.
For leader offers the country variant uses the original ID plus 3000. CKG_issue_101 = yes reserves Pawlissier before the popup.
Acceptance starts the timer and records baselines. Both refusals and all
outcomes call CKG_close_request with temp substate_id_temp set to the house ID.
It releases the slot and applies the 180-day cooldown.

CKG_track_construction counts increases over state highs for farms, military
factories and AA. CKG_count_siege adds only positive daily changes in total
fielded and stored inventory. The grant effect counts new estates only while
the recipient is in CKG_land_requests. Each house has one such mission.
