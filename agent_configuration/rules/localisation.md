## Localisation

Read [file layout](file_layout.md) before choosing a destination. Cosmetic names sort under their own key in national_attributes/LOK_countries_l_english.yml. When tracing ownership, use the country receiving set_cosmetic_tag, even when another country activates it.

- UTF-8 **with BOM**, first line `l_english:` untouched, `:0` markers, CRLF.
- Always use three ASCII periods (`...`) for an ellipsis. Never use U+2026,
  which renders as `?` in game. Convert it even in pasted or user-supplied text.
- `custom_effect_tooltip` loc must **end** with `\n` and never start with one
  (proven in game 2026-12-05). Check: `python agent_tools/fix_custom_tooltip_newlines.py --check`
  (`--write` fixes).
- Colours: §G good, §R bad, §Y names/values, §H highlighted.
- Text icons: `£pol_power`, `£command_power`, `£army_experience`,
  `£navy_experience`, `£infantry_equipment_text_icon`, `£manpower_texticon`.
- Name modifiers through existing keys: vanilla
  `localisation/english/modifiers_l_english.yml` (install) or the mod's
  `localisation/english/replace/lok_modifiers_l_english.yml`. Grep the exact
  case: `$MODIFIER_STABILITY_WEEKLY$` but `$economy_cost_factor$`.
- A technology without its own name borrows the name of the equipment it enables, but only when it enables one.
  With two or more the raw ID shows in game, so add `tech` and `tech_desc` keys that reference the main equipment
  (seen in game 2026-12-28).
- Never overwrite human-written loc.
- Tank variant names (user scheme): [Tier] IFV/MBT/Siegebreaker/Atomic + Artillery (short SPG), Anti-Air (AA),
  Anti-Tank (AT) or Thermobaric Projector, and [Tier] Amphibious IFV/MBT/Siegebreaker. Tiers 0-4: Prototype, Kaisertech,
  Improved, Advanced, Next-Generation. Atomic has no tier. Name both the chassis_N and equipment_N keys, since vanilla stops at tier 3.
  Battalions and support companies use the same names without a tier.
- Aircraft component names use at most three words excluding counts like 2x or 4x. Capitalise every word,
  omit calibres and abbreviate long terms, e.g. AP Guided Bombs and 2x Imaging Anti-Air Missiles.
- An aircraft component that exists for several airframe sizes has the same name, description and icon in each, and ends in
  (S), (M) or (L) (user rule), which does not count towards the three words.
- Tank and ship component names (user rule): two or three words, shorter than what they replace, no calibre and no long acronym.
  Turrets are "N-Crew Turret" and "Fixed Superstructure" in every size. A new name also goes into the component's
  modifier_module_X_design_cost_factor key and any tooltip that names it.
- Aircraft, tank and ship component descriptions (user rule): one plain line saying what the part is and does, normally under 90
  characters, different for each tier and without repeating stats. A technology that unlocks one ship component references that
  component's description.
- Check mapmode tooltip FROM separately from the colour scope. Food showed a
  state name (Aurlean, state 743) despite country colouring. Resolve the name
  and country variable through the same country scope. HOI4 logged invalid
  variable syntax for [?FROM.controller.country_food_needs_met_perc].
  Use a direct state variable for the tooltip, refreshed on recalculation
  and control changes.

## Context and effect previews

- Use plain house names in event prose and options. Keep colored display keys
  separate for management interfaces, traits and option tooltips. House names
  may be colored in the tooltip even when the option label uses plain text. Share one tooltip key across
  controls that show the same information.
- Let visible native effects render their own rewards and amounts. For regional
  rewards use explicit state scopes calling one parameterless effect per state.
  Hide bookkeeping and use custom text only for context the game cannot express.
  Check the visible state IDs against the authoritative list for omissions and
  duplicates. Use native advisor previews when appropriate.
- Decision tooltips name nations with their current name in yellow: §Y[VPL.GetName]§!, never fixed text or $VPL$ (user request).
