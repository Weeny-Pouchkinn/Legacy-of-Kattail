# Space Logistics

In country scope initialization is guarded by lok_olc_initialized. The tick
loads constants, accrues and resolves previous work, runs AI for AI countries,
then plans and applies. Check the phase before changing a computed value.

OLC comes from Space Centers (building space_center, undamaged levels in controlled states), less
what a resource shortage takes away, plus lok_olc_flat. Only OLC that projects use is produced, and
it draws aluminium, oil and power through lok_space_exploitation. Satellites
spend one Satellite Bus per OLC, colonies and upgrades one Habitat Module. Transport spends none.

- lok_olc_limit says what holds the programme back (1 centers, 2-4 resources, 5 buses, 6 modules,
  7 projects). Look at it first, then at lok_olc_centers, the lok_olc_offer_* and the stocks.
- lok_olc_met_<resource> is the share of the full usage we can supply (1 when nothing is used). The
  average of the three scales the output, and each resource is drawn only as far as it is met.
- Equipment is spent in accrue, in whole units. Fractions wait in lok_olc_bus_reserve and
  lok_olc_module_reserve. The plan only lowers demand to what the stock can supply until the next
  weekly update (lok_olc_week_day, set in LOK_on_actions.txt).
- The resource surplus is read once a day, because it does not follow changes made the same day.
  Our own use is added back, or the output would swing every week.
- lok_space_center_tech (hidden, given by lok_olc_init_country) unlocks the building and equipment.
- AI building and production: common/ai_strategy/lok_space_ai.txt, driven by lok_olc_ai_tier and
  the flags lok_olc_ai_needs_buses and lok_olc_ai_needs_modules.
- Numbers: common/script_constants/lok_olc_constants.txt. Project bonuses are also written out in
  their tooltips, and the center values in space_center_desc.

Hand-edit lok_olc_effects.txt, lok_olc_guis.txt and LOK_ui_olc.gui. Retired plan
generators can overwrite current logic. Use agent_tools/validate_olc_ai.py
for the AI and agent_tools/validate_interceptor_constellation.py for everything else.

<!-- sources: lok_olc_tick lok_olc_init_country lok_olc_accrue lok_olc_spend_equipment lok_olc_resolve lok_olc_refresh_centers lok_olc_limit_by_equipment lok_olc_share_by_priority lok_olc_plan lok_olc_apply -->

## Source definitions

- [lok_olc_tick](../../common/scripted_effects/lok_olc_effects.txt#L201)
- [lok_olc_init_country](../../common/scripted_effects/lok_olc_effects.txt#L92)
- [lok_olc_accrue](../../common/scripted_effects/lok_olc_effects.txt#L218)
- [lok_olc_spend_equipment](../../common/scripted_effects/lok_olc_effects.txt#L323)
- [lok_olc_resolve](../../common/scripted_effects/lok_olc_effects.txt#L375)
- [lok_olc_refresh_centers](../../common/scripted_effects/lok_olc_effects.txt#L969)
- [lok_olc_limit_by_equipment](../../common/scripted_effects/lok_olc_effects.txt#L1072)
- [lok_olc_share_by_priority](../../common/scripted_effects/lok_olc_effects.txt#L1149)
- [lok_olc_plan](../../common/scripted_effects/lok_olc_effects.txt#L1349)
- [lok_olc_apply](../../common/scripted_effects/lok_olc_effects.txt#L1849)
