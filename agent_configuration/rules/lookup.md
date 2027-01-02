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
- Focus tree plans exported by the Painter are in `painter_data/focus_prototypes/exports/`.
  Follow the file, then run `python -B agent_tools/focus_prototype.py check "NAME"`.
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


## Credits window

Edit root CREDITS.txt, then run python agent_tools/generate_credits.py before
launching. Put (button label) above [page title]. Text immediately below
the title is normal introductory prose until the first blank line. Then use
Name - contribution with indented continuation lines. Keep editor instructions
before the first section. Change the source instead of generated files.
Use --check to verify generated outputs. LOK_tutorial.10 opens the panel.
Escape and Close return to the welcome menu.

In HOI4 1.17 the credits window rendered all nested scroll containers at
once despite their _visible triggers. Keep one viewport per window with a
page check in the scripted GUI visible block. Retest All credits, Contact
and a long section after changing the generator.

Change shared positions and dimensions in the layout block at the start
of agent_tools/generate_credits.py. Preserve any manual page adjustments
there before rebuilding. All Credits failed to scroll with one tall child
window. Keep rows directly inside the scrolling frame and test the wheel
and slider down to Contact in game.

Scripted lists that scroll in other mods share one set-up: a container with verticalScrollbar, margin and
a background (GFX_tiled_window_transparent), around a gridBoxType of 100%% width and height. Their rows do not
set clipping = no. The slider works in the Wonders panel (user, in game). The background must not have
alwaystransparent = yes: with it the slider worked but the mouse wheel did not, and 170 of 199 wheel lists in the base
game have a background that catches the mouse. The wheel fix is not confirmed in game yet.
- Starting food balance per country, species traits included: python agent_tools/food_audit.py [--all].
