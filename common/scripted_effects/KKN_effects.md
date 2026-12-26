# KKN_effects.txt

- `KKN_divide_amphibia` (any scope): KKN annexes FOD, cores its own area, ends the Ost-Katzpakt, founds the three Katzkolonies, joins the KW and schedules the attack on TEM (KKN_event.1, 7 days).
- `KKN_found_sudkronk`, `KKN_found_bundengrad`, `KKN_found_sudgrad` (scope KKN): a dynamic country copied from KKN, with cosmetic tag KKN_SUDKRONK, KKN_BUNDENGRAD or KKN_SUDGRAD. It cores its whole area and receives only what KKN or TEM owns. Nothing is founded if they own none of it.
- `KKN_set_up_colony` (scope: the new colony): focus tree, politics, eight guard divisions, puppet of KKN.
- `KKN_trim_colony_cores` (scope: a colony): removes the KKN cores a dynamic country inherits. Runs in setup and again in KKN_event.2.
- `KKN_bring_colonies_into_faction` (scope KKN): adds colonies that did not follow KKN into the KW.
- `KKN_absorb_southern_enotita` (any scope): KKN cores and annexes TEM.

Areas are in common/scripted_triggers/KKN_triggers.txt. Run agent_tools/validate_amphibia.py after changing them.

    KKN_divide_amphibia = yes
