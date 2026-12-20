# Space Logistics

In country scope initialization is guarded by lok_olc_initialized. The tick
loads constants, accrues and resolves previous work, runs AI for AI countries,
then plans and applies. Check the phase before changing a computed value.
Inspect lok_olc_civ_share, lok_olc_mil_share and the relevant weights together.

Hand-edit lok_olc_effects.txt, lok_olc_guis.txt and LOK_ui_olc.gui. Retired plan
generators can overwrite current logic. Use agent_tools/validate_olc_ai.py for AI checks.

<!-- sources: lok_olc_tick lok_olc_init_country lok_olc_accrue lok_olc_resolve lok_olc_plan lok_olc_apply -->

## Source definitions

- [lok_olc_tick](../../common/scripted_effects/lok_olc_effects.txt#L167)
- [lok_olc_init_country](../../common/scripted_effects/lok_olc_effects.txt#L82)
- [lok_olc_accrue](../../common/scripted_effects/lok_olc_effects.txt#L183)
- [lok_olc_resolve](../../common/scripted_effects/lok_olc_effects.txt#L244)
- [lok_olc_plan](../../common/scripted_effects/lok_olc_effects.txt#L803)
- [lok_olc_apply](../../common/scripted_effects/lok_olc_effects.txt#L1511)
