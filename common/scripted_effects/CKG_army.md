# Royal Army focus effects

Country scope. CKG_define_stances runs at coronation. House IDs 101 to 132
exclude Crownland (113) and retired IDs 104 and 115. Army indices 1 to 4 mean Mobility, Preparedness,
Firepower and Quantity. Other stance indices are listed above their arrays.

Only select_effect calls the opening effects. CKG_army_round is 0 for doctrine,
1 to 4 for procurement, and -1 between focuses. The selection event stores the
choice only. CKG_army_offer_1 through _4 are used for both effect_tooltip and
actual delivery. CKG_army_finish applies the roster opinion changes once.

For a balance change, update the matching minimum delivery threshold in
common/scripted_triggers/CKG_army.txt. Keep stance initialization, reactions,
availability groups and the recruitment/management descriptions in sync.
Run agent_tools/validate_ckg.py and agent_tools/test_ckg_estate_counting.py.

All three services award one 100% research use plus one per full 150 supporting power on procurement.
