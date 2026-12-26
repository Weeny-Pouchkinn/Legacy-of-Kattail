# KKN_effects.txt

- `KKN_settle_question` (scope KKN): ends the pact with FOD, keeps the Ost-Katzpakt with TEM, claims all FOD core states and declares war on FOD. Sets FOD_settled_question on FOD.
- `KKN_annex_foederation` (any scope): peace hook, KKN annexes FOD.
- `KKN_colonize_amphibia` (scope KKN): used by KKN_establish_amphibian_colonization. Founds the three Katzkolonies, cores the home area, removes the cores of FOD (KKN_holds_foederation needs them until then), joins the KW and schedules the attack on TEM (KKN_event.1, 7 days).
- `KKN_core_home_area` (any scope): gives KKN its cores. Runs again an hour later in KKN_event.2.
- `KKN_found_sudkronk`, `KKN_found_bundengrad`, `KKN_found_sudgrad` (scope KKN): a dynamic country of KKN copied from the blank template BPT, so that it inherits no cores, with cosmetic tag KKN_SUDKRONK, KKN_BUNDENGRAD or KKN_SUDGRAD. It cores its whole area and receives only what KKN or TEM owns. Nothing is founded if they own none of it.
- `KKN_set_up_colony` (scope: the new colony): focus tree, KKN technology, species, politics, eight guard divisions, puppet of KKN.
- `KKN_bring_colonies_into_faction` (scope KKN): adds colonies that did not follow KKN into the KW.
- `KKN_absorb_southern_enotita` (any scope): KKN cores and annexes TEM, which loses its own cores.

Areas are in common/scripted_triggers/KKN_triggers.txt. Run agent_tools/validate_amphibia.py after changing them.

    KKN_annex_foederation = yes
