## Localisation

- UTF-8 **with BOM**, first line `l_english:` untouched, `:0` markers, CRLF.
- Always use three ASCII periods (`...`) for an ellipsis. Never use U+2026,
  which renders as `?` in game. Convert it even in pasted or user-supplied text.
- `custom_effect_tooltip` loc must **end** with `\n` and never start with one
  (proven in game 2026-12-05). Check: `python tools/fix_custom_tooltip_newlines.py --check`
  (`--write` fixes).
- Colours: §G good, §R bad, §Y names/values, §H highlighted.
- Text icons: `£pol_power`, `£command_power`, `£army_experience`,
  `£navy_experience`, `£infantry_equipment_text_icon`, `£manpower_texticon`.
- Name modifiers through existing keys: vanilla
  `localisation/english/modifiers_l_english.yml` (install) or the mod's
  `localisation/english/replace/lok_modifiers_l_english.yml`. Grep the exact
  case: `$MODIFIER_STABILITY_WEEKLY$` but `$economy_cost_factor$`.
- Never overwrite human-written loc.
