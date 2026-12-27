# West Flusion civil war

The timer invokes LOK_WSF.1 on WSF. ZZZ schedules each subsequent event so a defeated federal government cannot stop the second wave. Startup records the original territory with WSF_starting_state. NWG, PRO and KOT never get WSF_claimant.

Inside create_dynamic_country, save THIS as the temporary country WSF_contender and transfer the allocated states before calling the setup effect. Example for the Uststadt Republik:

    set_temp_variable = { WSF_contender = THIS }
    910 = { transfer_state_to = var:WSF_contender }
    WSF_set_up_claimant = yes
    set_politics = { ruling_party = social_liberal elections_allowed = no }
    set_popularities = { social_liberal = 100 }
    set_cosmetic_tag = FKN_NEU
    set_variable = { WSF_claimant_id = 106 }
    set_capital = { state = 910 remember_old_capital = no }
    WSF_raise_katzen = yes
    country_event = { id = LOK_WSF.17 hours = 1 }

Keep political and capital values literal. The engine rejected the former PARTY, COSMETIC and CAPITAL block and skipped subsequent events. Setup grants all original cores, the generic tree and faction rules, and removes inherited disarray. Roqualian claimants receive WSF transfers instead of WSF_raise_katzen.

LOK_WSF.17 runs with the new country as ROOT one hour later. Katzen claimants load their WSF_FKN_* deployments using the shared Katzoshie Infantry template. WSF_enter_war pairs each newcomer with all earlier claimants after setup has flagged it. WSF_raise_guard creates eight infantry divisions for each peaceful secession in country scope.

LOK_WSF.12 sets WSF_war_ready directly. The weekly country hook runs WSF_reunite on the sole independent, uncapitulated claimant controlling eligible starting territory. WSF_claimant_id (101–108) selects the deployment and victory announcement independently of the cosmetic tag. It closes the check, absorbs remaining defeated opponents and its own claimant puppets, moves the capital to Crngrad and unlocks the decisions through WSF_reunified. The seven splinters use _UNITED cosmetic tags upon victory. The federal government retains its name. The global WSF_claimants array records all eight tags at entry. Reunification checks even annexed countries against that array and removes every core of each losing claimant before clearing the array.

WSF_install_zimmewrman (scope: claimant 107, from LOK_WSF.17) creates FKN_Zimmewrman as leader. recruit_character and set_nationality both failed for this dynamic country.

## After the war

WSF_reunite gives WSF_civil_war_recovery for 730 days. Once it ends, the decision WSF_align_in_the_world runs WSF_align (ROOT and scope: the reunified country), which reads WSF_claimant_id: 101 and 108 join the Socintern, 104, 106 and 107 ZETO, 105 the KW, 102 Roqualia under Delaparte (LOK_WSF.40), 103 stays neutral. The democrats also stay neutral if ZETO has no leader. It sets WSF_aligned, which unlocks the Norwegen, Propania and Roquijgrad wars. Claimants carry can_join_factions = no, so WSF_open_to_factions must run before any join.

WSF_rally_aid (scope: a claimant) makes nations with the same government group want to send lend-lease (WSF_helpers array). Volunteers come from majors anywhere (WSF_major_volunteers) and minors on the same continent (WSF_minor_volunteers), other minors are put off (WSF_distant_minors). Each nation is sorted once, when the claimant appears. WSF_withdraw_aid cancels each with the opposite value. Example: `WSF_rally_aid = yes` in LOK_WSF.17.

WSF_debug_win and WSF_debug_end_recovery are debug decisions for testing each outcome.

Run python agent_tools/validate_wsf.py after changing the schedule, borders, capitals or outcomes.

WSF_raise_standard_army runs only on WSF during the startup fallback. Each pair of eligible states receives three foot divisions and one motorized division. The Katzen templates are separate and their four deployments fix the mix at 40 foot and 14 motorized divisions. The zz_WSF_units and zz_WSF_voices assets mirror ROQ models with Polish samples and SIL models with German samples.
