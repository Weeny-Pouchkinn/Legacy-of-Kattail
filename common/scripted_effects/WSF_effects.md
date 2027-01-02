# West Flusion civil war

The timer invokes LOK_WSF.1 on WSF. ZZZ schedules each subsequent event so a defeated federal government cannot stop the second wave. Startup records the original territory with WSF_starting_state. NWG, PRO and KOT never get WSF_claimant.

The seven splinters are regions of West Flusion with their own tags: DHA, BLA, ORE, CHE, USR, FKN and NDR. Each has cores on its region from the start in state history, so any owner can release it. NVO (Novoshia) is an eighth region that never rises. The regions are listed in agent_tools/west_flusion_flags.py, which the validator reads.

A splinter event transfers the region, then runs the setup in the scope of the tag. Example for Uststadt:

    186 = { transfer_state_to = USR }
    910 = { transfer_state_to = USR }
    930 = { transfer_state_to = USR }
    USR = {
        WSF_set_up_claimant = yes
        set_politics = { ruling_party = social_liberal elections_allowed = no }
        set_popularities = { social_liberal = 100 }
        set_cosmetic_tag = USR_CIVIL_WAR
        set_capital = { state = 910 remember_old_capital = no }
        WSF_raise_katzen = yes
        country_event = { id = LOK_WSF.17 hours = 1 }
    }

Keep political and capital values literal. WSF_set_up_claimant flags the tag, copies the technology of WSF, adds cores on all WSF_starting_state states and loads the generic tree and faction rules. DHA, BLA and ORE receive WSF divisions instead of WSF_raise_katzen.

WSF_return_to_region (scope: a beaten country from global.WSF_claimants, alive or dead) removes the civil war name, flag and status, retires Bobert, and removes every core outside original_cores_array. It runs from on_annex, on_peaceconference_ended and WSF_reunite. The winner stays in the array, so it also returns to its region if it is conquered later. WSF keeps its name and its starting cores. Example: `FROM = { WSF_return_to_region = yes }`, limited by WSF_has_civil_war_identity.

LOK_WSF.17 runs with the new country as ROOT one hour later. Katzen claimants load history/units/<TAG>_civil_war.txt using the shared Katzoshie Infantry template. WSF_enter_war pairs each newcomer with all earlier claimants after setup has flagged it. WSF_raise_guard creates eight infantry divisions for each peaceful secession in country scope.

LOK_WSF.12 sets WSF_war_ready directly. The weekly country hook runs WSF_reunite on the sole independent, uncapitulated claimant controlling eligible starting territory. The tag selects the deployment and the victory announcement. It closes the check, absorbs remaining defeated opponents and its own claimant puppets, moves the capital to Crngrad and unlocks the decisions through WSF_reunified. The seven splinters use _UNITED cosmetic tags upon victory. The federal government retains its name. The global WSF_claimants array records all eight tags at entry.

WSF_install_zimmewrman (scope: FKN, from LOK_WSF.17, no inputs) creates FKN_Zimmewrman as the conservative leader. Example: `WSF_install_zimmewrman = yes`. He is not in its history, so a released Belkansavet gets a generic leader.

## After the war

WSF_reunite gives WSF_civil_war_recovery for 730 days. Once it ends, the decision WSF_align_in_the_world runs WSF_align (ROOT and scope: the reunified country), which reads the tag: WSF and NDR join the Socintern, ORE, USR and FKN ZETO, CHE the KW, DHA Roqualia under Delaparte (LOK_WSF.40), BLA stays neutral. The democrats also stay neutral if ZETO has no leader. It sets WSF_aligned, which unlocks the Norwegen, Propania and Roquijgrad wars. Claimants carry can_join_factions = no, so WSF_open_to_factions must run before any join.

WSF_rally_aid (scope: a claimant) makes nations with the same government group want to send lend-lease (WSF_helpers array). Volunteers come from majors anywhere (WSF_major_volunteers) and minors on the same continent (WSF_minor_volunteers), other minors are put off (WSF_distant_minors). Each nation is sorted once, when the claimant appears. WSF_withdraw_aid cancels each with the opposite value. Example: `WSF_rally_aid = yes` in LOK_WSF.17.

WSF_debug_win and WSF_debug_end_recovery are debug decisions for testing each outcome.

Run python agent_tools/validate_wsf.py after changing the schedule, borders, capitals or outcomes.

WSF_raise_standard_army runs only on WSF during the startup fallback. Each pair of eligible states receives three foot divisions and one motorized division. The Katzen templates are separate and their four deployments fix the mix at 47 foot and 15 motorized divisions. The zz_WSF_units and zz_WSF_voices assets mirror ROQ models with Polish samples and SIL models with German samples.
