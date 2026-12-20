# Crown Authority

TAI setup zeroes authority and used slots, increases authority once, then
designates state 84. Each point gives one slot and 5% PP gain through
CKG_crown_pp, including unused capacity. Use the increment effect.

Designation runs on a Herzlands state with the kingdom as ROOT. It cores
immediately. CKG_permanent_crownland survives loss of ownership, and
CKG_crown_slots_used includes lost land. The displayed owned share can change
independently. Never use legacy crown_land_states for the capacity calculation.
See common/scripted_effects/CKG_nobles_effects.md.

<!-- sources: CKG_nobles_setup CKG_increase_crown_authority CKG_designate_crownland CKG_restore_crownland -->

## Source definitions

- [CKG_nobles_setup](../../common/scripted_effects/CKG_nobles_effects.txt#L26)
- [CKG_increase_crown_authority](../../common/scripted_effects/CKG_nobles_effects.txt#L1509)
- [CKG_designate_crownland](../../common/scripted_effects/CKG_nobles_effects.txt#L1533)
- [CKG_restore_crownland](../../common/scripted_effects/CKG_nobles_effects.txt#L1523)
