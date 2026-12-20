# Noble Missions

Both monthly and debug paths call the same dispatcher in TAI scope.
It builds eligible house and request lists, skipping singleton rolls.
The issue effect reserves the house before the offer. Acceptance records
baselines and starts the timer. Refusal and completion close the slot with
substate_id_temp set to the house ID, starting a 180-day cooldown.

Compare CKG mission draw and CKG mission offer in game.log for delivery bugs.
Read common/scripted_effects/CKG_missions.md and run python -B agent_tools/validate_ckg.py
after editing gates, draws, offers or cleanup.

<!-- sources: CKG_debug_dispatch CKG_dispatch_mission CKG_issue_101 CKG_close_request -->

## Source definitions

- [CKG_debug_dispatch](../../common/decisions/CKG_missions.txt#L485)
- [CKG_dispatch_mission](../../common/scripted_effects/CKG_missions.txt#L831)
- [CKG_issue_101](../../common/scripted_effects/CKG_missions.txt#L153)
- [CKG_close_request](../../common/scripted_effects/CKG_missions.txt#L3)
