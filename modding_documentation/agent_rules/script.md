## Writing script

- Tabs; CRLF line endings; UTF-8 (no BOM) for script. Preserve each file's
  existing encoding and line endings when editing.
- Editing from a script: use Python with `newline=''` (plus
  `encoding='utf-8-sig'` for loc) and write back the same way. Never write mod
  files with PowerShell `Set-Content`, `Out-File` or `>`; they change the
  encoding.
- Check every new ID (focus, decision, event namespace+number, flag, variable,
  scripted effect/trigger, loc key, sprite) with `tools/id_check.py` before
  using it. Duplicate focus IDs are never acceptable, in any tree.
- Trace ROOT/FROM/PREV/THIS for every effect.
- For splinter governments, keep shared setup in a parameterless effect and
  write literal ideology, popularity, cosmetic tag and capital values in each
  event (see `events/WSF_events.txt`). HOI4 treated `ruling_party = $PARTY$` and
  `set_popularities = { $PARTY$ = 100 }` as an undefined ideology, parsed the
  `PARTY`/`COSMETIC`/`CAPITAL` arguments as invalid effects and skipped events
  `LOK_WSF.6`, `.8` and `.10` despite balanced braces (2026-12-14 game log).
- Less-known effects that exist: state decisions take `targets = { ... }`;
  `build_railway` takes `start_province`, `target_province`,
  `build_only_on_allied`; `set_compliance`, `set_resistance`.
- Hook periodic logic into existing loops (like the coring loop).
- Events: `add_namespace`, `is_triggered_only = yes`, bookkeeping hidden,
  verify pictures exist.
- Decisions with extra costs: `custom_cost_trigger` + `custom_cost_text`
  (`KEY`, `KEY_blocked`, `KEY_tooltip`, icon-first, no filler words:
  `£pol_power §Y50§! £infantry_equipment_text_icon §Y5000§!`), costs taken in a
  hidden `complete_effect`.
