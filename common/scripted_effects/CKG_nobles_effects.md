# The Estates General

CKG_found_house_lands grants three fixed local claims per founder without opinion bonuses. Founders enter at 50%. Subsequent recruitment starts at 65%. CKG_init_house_claims has 94 states each with zero, one or two claims.

Call CKG_invest_state visibly once per regional state in the focus reward. Keep the final CKG_refresh_houses hidden. agent_tools/validate_ckg.py checks the state lists against the grid CSV.

Herzlandish Feudalism occupies economy_laws. CKG_core_estate immediately removes the non-core factory penalty. CKG_count_votes refreshes the Noble Estate penalty (opinion minus one) for factories, manpower and non-food resources. National investment rewards accumulate in CKG_nobles_provide. Tune opinion changes in common/script_constants/CKG_nobles_constants.txt.

The coronation initializes regional state arrays, claims and seats. Use a new run before coronation.
See [regional coordinates and state IDs](../../agent_configuration/memory/plans/ckg-herzlands-grid.csv).
The independent regional stages share coordinates. Transfers open after integration and resolution of the regional event.
State 84 and the six founding grants skip transfer opinions, prices and cooldowns.

- CKG_accept_house takes substate_id_temp. House 113 represents the Crown and only appears in CKG_delegations.
- CKG_transfer_estate runs in state scope with ROOT as the acting kingdom. Update CKG_refresh_houses after a batch.
- CKG_increase_crown_authority increases capacity. Advisor modifiers are CKG_crownland_capacity and CKG_crownland_capacity_factor.
- CKG_measure_estates counts only allocated states. CKG_weekly_estates applies projected losses once before the vote.
- CKG_count_votes divides supporting weight by all weight. CKG_estates_baseline offsets the coronation anchor and normal PP once. CKG_crown_power displays full support as stability and CKG_base_pp as daily PP. Later stability changes survive. CKG_draw_chamber apportions 300 seats separately.
- To raise demand, add to noble_house_expected_states_array at the house ID. Approval and shares are fractions.
- CKG_invest_state pays once at completion. Moving Entrusted land removes its relationship permanently.

CKG_transfer_estate tests holdings before the grant and raises an already satisfied demand by one. Loss never lowers demand.
CKG_influence_bonus holds additive country modifiers per house. Multiply CKG_base_weight by the nonnegative multiplier before summing CKG_total.
CKG_petitions.txt uses factor-zero modifiers for exclusions and rechecks membership before consuming a cooldown. It draws one eligible type, then one or two distinct numeric house IDs. The pending flag protects event targets. Only the monthly mission schedules its own restart.
Mewry is the only cabinet pilot. Keep the two callbacks inline in his advisor role to avoid the startup parser failure. Use CKG_skip_dismissal during any future scripted dismissal that leaves him eligible for the same office. Death, retirement and loss of the role are checked after one hour.
