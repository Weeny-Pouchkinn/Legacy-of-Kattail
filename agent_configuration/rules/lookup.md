## Legacy of Kattail Painter (the map/data editor)

`legacy_of_kattail_painter/` is the mod's own Python/Tk editor, officially
named "Legacy of Kattail Painter". Layout:
- `Legacy of Kattail Painter.lnk` is the launcher.
- `agent_documentation/` is for agents.
- `painter_data/` holds the code, tests, assets, user manual (`README.md`),
  change journal (`MODLOG.md`) and save backups.

**When asked to work on the painter, read
`legacy_of_kattail_painter/agent_documentation/README.md` first.** It covers
the rules, architecture, module map, recipes, testing and pitfalls. Tools in
`agent_tools/` import painter modules from `legacy_of_kattail_painter/painter_data`.

## Finding things cheaply

- **Working on a country: read `agent_configuration/countries/<TAG>.md`
  first.** It has path routing, branches with absolute coordinates, gating
  flags and where they are set, and the country's files. After changing that
  country's focuses, flags or files, run
  `python agent_tools/country_overview.py <TAG> --write`, and add lasting path facts
  to its Notes section. Tags: `common/country_tags/`.
- Lookup tools (read-only, no ripgrep needed): `python agent_tools/focus_info.py <ID>`
  (or `--find text`) instead of opening a tree; `python agent_tools/id_check.py <id>...`
  for whether IDs are free; `python agent_tools/focus_layout.py <TAG>` with `--grid`,
  `--free-near`, `--place X,Y --relative-to ID` or `--overlaps` for placement.
- Grep before reading. Never read these whole: `LOK_rename_state_effects.txt`
  (48k lines), `interface/LOK_focus_icons.gfx` (40k), big focus trees
  (`common/national_focus/KUS.txt` ~8k), `LOK_on_actions.txt` (~7k).
- State facts (owner, cores, cultures, species, category, manpower, VPs) are in
  `history/states/<id>-*.txt`; names in `localisation/english/geography/LOK_state_names_l_english.yml`
  and `victory_points_l_english.yml`; country names in `localisation/english/national_attributes/LOK_countries_l_english.yml`.
  Strategic regions: `map/strategicregions/<id>-<name>.txt`.
- Country content is tag-prefixed: `common/national_focus/<TAG>.txt`,
  `common/decisions/<TAG>_*.txt`, `events/<TAG>_*.txt`,
  `localisation/english/countries/<TAG>_l_english.yml`, `common/scripted_effects/<TAG>_*`.
  Decision categories are all in `common/decisions/categories/lok_general_decision_categories.txt`.
