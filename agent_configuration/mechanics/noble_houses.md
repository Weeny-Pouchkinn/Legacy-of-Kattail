# Noble Houses

TAI enters CAT_KINGDOM_TREE through the coronation sequence. Keep
CKG_PARKED_TREE separate. CKG_accepted_houses_array and
CKG_dismissed_houses_array distinguish membership from introduction.
CKG_house_slot_array and CKG_slot_house_array map between houses and slots.

State actions use currently_managing_noble_house. Refresh rebuilds holdings,
so trace a grant through the substate and subsequent refresh before changing
counts. See common/scripted_effects/CKG_nobles_effects.md for the full data
contract and common/script_constants/CKG_nobles_constants.txt for tuning.

<!-- sources: CKG_nobles_setup CKG_grant_state_to_house CKG_refresh_houses -->

## Source definitions

- [CKG_nobles_setup](../../common/scripted_effects/CKG_nobles_effects.txt#L26)
- [CKG_grant_state_to_house](../../common/scripted_effects/CKG_nobles_effects.txt#L370)
- [CKG_refresh_houses](../../common/scripted_effects/CKG_nobles_effects.txt#L621)
