# Solar Constellation, 10 tiers and constellation modifiers: plan

Status: **implemented 2026-12-06 (Claude Code), uncommitted, statically validated, not run in
the game.** User answers (authoritative, override the text below where they differ): Q1 tiers
1-4 `solar_power_generation_tech`, 5-7 `_tech_2`, 8-10 `_tech_3`; Q2 keep per-tier strength;
Q3 **Solar is tan** (RGB 195/176/145, `§L`), Colony Upgrades keep orange; Q4 additive stacking;
Q5 recompute mid-tier costs; Q6 renames approved; Q7 flat OLC free and used first.
See "Implementation" at the end. Builds on `olc-space-logistics.md` and
`interceptor-constellation.md`. `lok_olc_effects.txt`, `lok_olc_guis.txt` and `lok_olc.gui` are
hand-maintained: edit them in place, never regenerate them.

## 1. Solar Constellation (5th type, `solar`)

- Same lifecycle as the other four: start/pause/resume, priority "- N +", progress bar, ETA,
  completion event, AI, pie wedge, legend entry.
- Cost: the shared tier curve, like Spy/GPS/Relay (no multiplier).
- Effect per tier: `factory_energy_consumption` **-5%** (constant `solar_energy_per_level = -0.05`),
  in the existing visible modifier `lok_space_exploitation`.
- Colour: orange (pie, swatch, label `§O`). See Q3: Colony Upgrades already use that orange.
- IDs (all checked free before use): `lok_sat_level_solar`, `lok_sat_progress_solar`,
  `lok_sat_cost_solar`, `lok_sat_rate_solar`, `lok_sat_eta_solar`, `lok_sat_frame_solar`, flag
  `lok_sat_active_solar`; `lok_olc_w_solar`, `lok_olc_rate_solar`, `lok_olc_pct_solar`,
  `lok_olc_pie_frame_solar`; value `lok_sat_solar_energy`; effects
  `lok_olc_start_satellite_solar`, `lok_olc_cancel_satellite_solar`,
  `lok_olc_complete_satellite_solar`, `lok_olc_gui_weight_change_solar`; trigger
  `lok_can_start_solar_satellite`; event `lok_olc.10`; sprite `GFX_lok_olc_pie_solar`.
- Constant `allocation_categories` 7 -> 8. Countries already initialised get `lok_sat_level_solar`
  and `lok_olc_w_solar` from the unguarded part of `lok_olc_init_country` (same pattern as
  `lok_olc_w_transport`).
- No country starts with Solar tiers.

## 2. Every constellation goes to tier 10

- `satellite_max_level` 5 -> 10. The cost curve simply continues:

| Tier | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | Total |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Spy/GPS/Relay/Solar | 200 | 350 | 550 | 800 | 1100 | 1450 | 1850 | 2300 | 2800 | 3350 | 14,750 |
| Interceptor (x2) | 400 | 700 | 1100 | 1600 | 2200 | 2900 | 3700 | 4600 | 5600 | 6700 | 29,500 |

- Per-tier values stay as they are (Q2), so tier 10 is double today's maximum: Spy +50% intel,
  +40% network gain, +20% operation outcome; GPS +40% planning speed, +20% division speed; Relay
  +20% coordination, +30% initiative; Interceptor +20 Superweapon Defense; Solar -50% factory
  energy consumption.
- Tooltips describe the per-tier effect, already scaled by efficiency, then the current total:

      Solar Constellation
      Each tier: Factory Energy Consumption -6.0%
      Current (tier 4 of 10): Factory Energy Consumption -24.0%
      Unlocked tiers: 7 of 10
      Constellation efficiency: +20%   Tier cost: -25%

  Per-tier values are stored as variables (`lok_sat_<type>_<effect>_per_tier`) in `lok_olc_apply`
  so the tooltip always matches the modifier.

## 3. Tiers unlocked by technology (generic, the "test implementation")

- New modifier per type, `lok_<type>_sat_max_tier` (number). Unlocked tiers =
  constant `<type>_base_tiers` + `modifier@lok_<type>_sat_max_tier`, clamped to 0..10, stored in
  `lok_sat_unlocked_<type>` each tick. `lok_can_start_<type>_satellite` checks
  `level < unlocked` instead of `level < max`.
- Existing four types: base 10, so nothing changes for them now. Solar: base 0.
- Solar techs (pending Q1): `solar_power_generation_tech` +4, `_tech_2` +3, `_tech_3` +3. The tech
  tooltip then shows "Solar Constellation Tiers: +4" on its own, in vanilla style.
- To gate another constellation later: set its base constant to 0 and add
  `lok_<type>_sat_max_tier = N` lines to techs. No script change.
- GUI: a third row state besides "next tier" and "All Levels Launched": **"Requires Research"**,
  with a tooltip naming the techs and the tiers each unlocks (static loc per type).
- Unverified engine point: a custom modifier inside a technology block. Vanilla techs carry plain
  modifiers at top level and `modifier@` reads the country total, so it should work. Fallback if
  it does not: `has_tech` checks in `lok_olc_refresh_bonuses` setting the same variable.

## 4. Modifier definitions

All in `common/modifier_definitions/lok_olc_modifier_definitions.txt`, `category = country`, each
added to `synchronized_dynamic_tokens.txt` (needed for `modifier@`).

| Modifier | Type | Colour | Name (loc) |
|---|---|---|---|
| `lok_<type>_sat_efficiency` x5 (spy/gps/relay exist; interceptor, solar new) | % | good | "<Type> Constellation Efficiency" |
| `lok_<type>_sat_cost_factor` x5 (new) | % | bad | "<Type> Constellation Tier Cost" |
| `lok_<type>_sat_max_tier` x5 (new) | number | good | "<Type> Constellation Tiers" |
| `lok_sat_efficiency` (new) | % | good | "Satellite Constellation Efficiency" |
| `lok_sat_cost_factor` (new) | % | bad | "Satellite Constellation Tier Cost" |
| `lok_olc_factor` (new) | % | good | "Orbital Logistics Capacity" |
| `lok_olc_flat` (new) | number, 1 decimal | good | "Weekly Orbital Logistics Capacity" |
| `lok_ott_cost_factor` (new) | % | bad | "Orbital Troop Transport Cost" |

Formulas (Q4: additive stacking, as vanilla does with general and specific factors):

- Per-tier effect = base per-tier value x (1 + type efficiency + all-constellation efficiency),
  floored at 0. Efficiency is relative to the base: +10% turns -5% into -5.5%, never into -15%.
- Tier cost = curve (x2 for Interceptor) x (1 + type cost + all-constellation cost), rounded,
  at least 1. Recomputed every tick, also for the tier in progress (Q5): progress is kept, and a
  tier whose progress already covers the new cost completes.
- OLC per civ = (1 + `lok_olc_per_civ`) x (1 + `lok_olc_from_civs_factor` + `lok_olc_factor`); the
  same for mils. Theoretical OLC = civ part + mil part + `lok_olc_flat`.
- Flat OLC is free (Q7): projects use it first, and factories are drawn only for usage above it
  (draw ratio = max(0, used - flat) / (theoretical - flat)). The panel summary shows it as its own
  amount next to the factory icons.
- Troop transport cost = battalions x `transport_olc_per_battalion` x (1 + `lok_ott_cost_factor`),
  rounded, at least 1, in both places `lok_ott_effects.txt` computes it.

Solar techs:
- `solar_power_generation_construction_tech_1` and `_2`: `lok_solar_sat_cost_factor = -0.25` each.
- `solar_power_generation_output_tech_1` and `_2`: `lok_solar_sat_efficiency = 0.10` each.
- Both pairs are `xor`, so a country ends with -50% cost, or +20% effect (-6% per tier), or one of
  each.

## 5. Localisation audit (vanilla style)

Vanilla modifier loc is a Title Case noun phrase plus a `<key>_desc` sentence ("Construction
Speed" / "Modifies the speed of all building construction."). Every OLC modifier gets a `_desc`
key. Proposed renames of existing names (Q6, they look human-written so not changed without a yes):

| Key | Now | Proposed |
|---|---|---|
| `lok_olc_per_civ` | £olc_texticon£ per Civilian Factory | Orbital Logistics per Civilian Factory |
| `lok_olc_from_civs_factor` | £olc_texticon£ from Civilian Factories | Orbital Logistics from Civilian Factories |
| `lok_olc_per_mil` | £olc_texticon£ per Military Factory | Orbital Logistics per Military Factory |
| `lok_olc_from_mils_factor` | £olc_texticon£ from Military Factories | Orbital Logistics from Military Factories |
| `lok_spy/gps/relay_sat_efficiency` | Spy/GPS/Relay Satellite Efficiency | Spy/GPS/Relay Constellation Efficiency (matches the panel) |
| `lok_country_superweapon_defense` | Country Superweapon Defense | Superweapon Defense |
| `lok_colony_establish_cost_factor`, `lok_colony_upgrade_cost_factor` | fine | unchanged, `_desc` added |

Hard-coded tooltip numbers that mention these modifiers (`AUR_continue_mondkanone_olc_tt`,
`LOK_SP_*_ROCKETRY_OUTPUT_TT`) pick up the new names through `$key$` automatically. New loc is
marked `#AI-Generated Placeholder, change later!`; descriptions of events stay empty.

## 6. GUI (`interface/lok_olc.gui`, hand edits)

- Solar row `lok_olc_sat_solar_group` at y 171, a copy of the Interceptor row. Satellites group
  height 175 -> 210; colonies and transport groups move down 35; panel 900 x 721 -> 900 x 756.
- Legend: 9 entries, Solar after Interceptor; legend group 288 -> 324 high, allocation group
  466 -> 502; resources group y 516 -> 552 (still inside the panel).
- Pie: new strip `gfx/interface/olc/lok_olc_pie_solar.png` from `gen_pie_sprites.py`, swatches
  8 -> 9 frames; cumulative order spy, GPS, relay, interceptor, solar, colony, upgrade. Unchanged
  strips stay byte-identical.
- Layout checked with `preview_gui.py`.

## 7. AI

Solar is started after relay/GPS/spy and before the remaining interceptor tiers, only while a
tier is unlocked. Wartime factory shares stay 0.

## 8. Validation (static; the user tests in game)

- `python agent_tools/check.py`.
- `agent_tools/validate_interceptor_constellation.py` hard-codes tier 5 and 7 categories: update it and
  extend it for Solar, tiers 1-10, cost and efficiency stacking, tech gating, flat OLC draw and
  troop transport cost.
- `plans/olc-space-logistics/validate.py` and the `preview_gui.py` schematic.

## Files

`common/script_constants/lok_olc_constants.txt`, `common/modifier_definitions/lok_olc_modifier_definitions.txt`,
`common/synchronized_dynamic_tokens/synchronized_dynamic_tokens.txt`,
`common/dynamic_modifiers/lok_olc_dynamic_modifiers.txt`, `common/scripted_effects/lok_olc_effects.txt`,
`common/scripted_effects/lok_ott_effects.txt`, `common/scripted_triggers/lok_olc_triggers.txt`,
`common/scripted_guis/lok_olc_guis.txt`, `common/technologies/electronic_mechanical_engineering.txt`,
`interface/lok_olc.gui`, `interface/lok_olc.gfx`, `gfx/interface/olc/lok_olc_pie_solar.png` (new),
`gfx/interface/olc/lok_olc_pie_swatches.png`, `events/lok_olc_events.txt`,
`localisation/english/lok_olc_l_english.yml`, `gen_pie_sprites.py`, the validator, memory docs.

## Open questions

1. **Tech mapping typo**: tiers 1-4 and 5-7 both say `solar_power_generation_tech_2`. Recommended:
   1-4 `solar_power_generation_tech`, 5-7 `_tech_2`, 8-10 `_tech_3`.
2. **Tier 10 strength**: keep today's per-tier values (tier 10 = double today's max), or halve
   the existing four types' per-tier values so tier 10 equals today's tier 5?
3. **Colour clash**: Colony Upgrades are already orange (`§O`). Recommended: Solar takes the
   orange, Colony Upgrades become tan (RGB 195/176/145, text code `§L`).
4. **Stacking**: type + general modifiers add together (recommended, vanilla-like), or multiply?
5. **Cost changes mid-tier**: recompute the cost of the tier in progress (recommended), or keep
   the cost fixed when the tier was started?
6. **Loc audit**: may the existing modifier names be renamed as in section 5?
7. **Flat OLC**: free and used before factory OLC (recommended)?

## Implementation (2026-12-06)

- Effects (`lok_olc_effects.txt`): `lok_olc_refresh_satellite_limits` (in `lok_olc_init_country`,
  so every update) sets `lok_sat_unlocked_<type>`; `lok_olc_refresh_satellite_cost_<type>` wraps
  `lok_olc_compute_satellite_cost` (inputs `t_level`, `t_cost_mult`, `t_cost_mod`) and runs at the
  start of `lok_olc_resolve` and of the demand step. `lok_olc_apply` stores
  `lok_sat_<type>_<effect>_per_tier`, totals and `lok_sat_eff_<type>`; costs store
  `lok_sat_cost_mod_<type>`. `lok_olc_interceptor_defense_per_level` was removed (tooltip uses
  `lok_sat_interceptor_defense_per_tier`). Flat OLC: `lok_olc_flat_total`.
- Troop transport: `lok_ott_compute_cost` (in `lok_ott_effects.txt`) replaces both inline cost
  computations; `lok_ott_olc_per_battalion` includes the cost modifier.
- GUI: Solar row y 171, colonies y 470, transport y 676, legend Solar at y 144 (swatch frame 9,
  appended), resources y 552, panel height 756. Every row has a `_text_locked` text
  ("Requires Research") with a per-type tooltip.
- Startup grants unchanged: nobody starts with Solar tiers.
- Validation: `agent_tools/validate_interceptor_constellation.py` now also checks 10-tier costs, Solar
  unlock gating and clamping, cost stacking and rounding, mid-tier cost change, efficiency
  stacking and the dynamic modifier value, flat OLC draw, transport cost, modifier loc/_desc/sync
  tokens and the new GUI/sprites. It was stale at HEAD (civ pool counter, missing triggers) and
  was fixed along the way.
- Not verified: custom modifiers inside a technology block (fallback: `has_tech` checks in
  `lok_olc_refresh_satellite_limits`), loc number formats `|-%1` / `|-%0` for "negative is good".
