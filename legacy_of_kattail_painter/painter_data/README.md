# Legacy of Kattail Painter

Start it with the **Legacy of Kattail Painter** shortcut in `legacy_of_kattail_painter/`. The shortcut
uses no console window and has its own icon, which also shows in the taskbar. If it stops working after
the mod folder or Python moves, run `python -B make_shortcut.py` from this folder to rebuild it. Use
`run_painter.bat` instead when you want a console that shows error output.

It needs Python 3.10+ and the packages in `requirements.txt`. Install them if necessary with
`python -m pip install -r requirements.txt`. Both launchers disable bytecode generation.

All code and data live in this `painter_data/` folder. Documentation for agents and developers changing
the code is in `../agent_documentation/`.

Painting refreshes reuse unchanged state/region parses and Imperium definitions.
Idea searches reuse their search index, debounce typing and load visible
thumbnails; the thumbnail cache is limited to 256 images. The first asset scan
still reads the asset library. Vanilla catalogs are cached for the session;
restart after changing installed game files or adding assets outside the painter.
Normal imports, draft edits, Undo/Redo and Cancel refresh their affected data.

For a repeatable, no-Save performance check, run
`python -B legacy_of_kattail_painter/painter_data/benchmark_painter.py --profile` from the mod
root. It uses temporary UI windows and in-memory edits, reports timings and
external source changes, then closes its test windows. Save current work and
restart the painter to load code updates.

## GFX: Focus Icon Generator

Choose **GFX > Focus Icon Generator**. An icon is a background plus a layer list
(top first): **images** (any imported picture), **flags** (a country flag drawn
through a flag template) and **country shapes** (territory, shaded like the
invade icons). Flag and shape layers are **fixed** (a chosen tag, or states
picked with **Pick states on map…**: picked states are striped red; switch
between picking states and whole strategic regions at any time, **Clear
selection** empties it, Enter confirms) or
**dynamic** (filled in with each tag of a batch). Any dynamic layer makes the
composition a batch; a batch allows one dynamic flag layer and one dynamic
shape layer, and both follow the same tag. **Text** and **freedraw** layers
are always fixed.

- **Text** (+ Text): type one or more lines and pick any installed font, size,
  colour and alignment. Setups store the font's name, not the font, so another
  computer needs it installed too. Restart the painter after installing a font.
- **Freedraw** (+ Freedraw): with **Draw in the preview** ticked, each left drag
  adds a line, Shift makes it straight, a click makes a dot and right-click
  removes a line. The pen's colour and width apply to new lines; **Use pen for
  all lines** restyles the others. Untick it to move or resize the drawing.
- Flags: template (Flag Waving, Flag Sideways, Flag Overlay, Flag Overlay2),
  ideology (a fixed ideology or the tag's starting ruling party; falls back to
  the base flag, then any ideology flag), Mirror (pole on the other side; the
  artwork stays readable unless "Mirror the flag artwork too"), outline.
- Shapes: fill with the country colour (picked states: owner of the largest
  state), a custom colour or a flag. **Flag from** picks whose flag: the shape's
  own country, any tag (e.g. a conquered country in the conqueror's flag), or
  the batch tag (e.g. a fixed AUR shape in each generated country's flag; this
  makes the composition a batch); fit circle (centre, radius, flow-out),
  auto fit with an allowed rotation range, or manual rotation and scale;
  grime and shading per layer. Every layer (shapes, flag-filled shapes, flags,
  images) has an Outline (dark edge with a soft edge shadow) with a width in
  pixels and a strength (0 = none, up to 2 = darker; new layers start at 0.5 /
  0.5), a **Cast shadow** (offset X/Y and blur in pixels, opacity, colour; off
  by default) drawn under the layer and its outline, and **Colour** settings:
  **Hue shift** (degrees, turns every colour round the colour wheel like an
  image editor's hue slider) and **Tint** (a colour and a strength: 0 = none,
  1 = fully recoloured, keeping light and dark). Lakes stay open; space and off-map states never
  count. A tag without land at start uses its core states unless batch filter
  "Only tags with land" is on.
- Batch filters: space / non-playable (`is_non_playable_country`,
  `is_space_nation`), elongated (spans at least half the map width: SNO, BSS),
  land only, manual excludes. **Only these tags** limits the batch to the listed
  tags (empty = every tag); listed tags skip the filters, **Exclude tags** still
  wins, unknown tags are reported. Both fields update the count as you type.
  **Contact sheet…** previews every batch icon.
- **Library:** backgrounds (Background > Choose…) and images (+ Image…,
  Replace image…) are picked from thumbnails in `focus_icon_library/` or
  imported. New images and flags are shrunk to fit inside the icon (never
  enlarged) and centred; Replace image keeps the layer's centre and fits the new
  picture the same way. An imported picture already in the library (same pixels, any file
  format) reuses the library copy; otherwise you are asked whether to save it
  and under which name. Paint.NET `.pdn` files import as their flattened image.
  The library ships with the 23 frames from the icon repo's "Frames for
  Paint.NET" plus every picture earlier setups used.
  Each library is a folder in `focus_icon_library/`, read when the picker opens:
  add, rename or fill folders by hand (PNG, DDS, TGA, JPG, BMP or PDN files), or
  use **New library…** (e.g. `characters`, `focus pieces`) and **Open folder** in
  the picker; **Refresh** rereads it. Any library can be browsed from any button;
  the picker reopens on the library you last took a picture from for that button
  (+ Image… remembers `characters`, Choose background… its own).
- **Masks:** every layer can hide parts of itself without erasing anything:
  tick "Paint mask in the preview" (left hides, right reveals, brush size in
  pixels), Clear / Invert mask. "Outline the cut edge" traces the cut with the
  layer's outline; off gives a clean cut through layer and outline. "Soft cut
  edge" (default) anti-aliases it; off keeps a sharp pixel edge. **Mask
  follows** picks how the mask is anchored: *the layer* (default) moves,
  resizes, turns and mirrors it with the layer; *the background* keeps it fixed
  on the icon, so a dynamic shape is cut in the same place for every tag.
  Switching keeps what is hidden right now where it is. Setups and saved shapes
  from before this option keep their masks fixed.
- **View:** wheel zooms about the cursor (1x to 24x), dragging empty space or
  middle-dragging pans, **Fit** centres the icon.
- Preview works like an image editor: click a layer to select it, drag inside
  to move, drag a corner to resize in proportion (opposite corner fixed), drag a
  side to stretch the width or height only, drag the round knob to rotate (Shift
  snaps to 15°). A shape stays centred on its circle: corners set the radius.
  The stretch and skew are also fields in the properties.
- **Several layers:** Shift+click (or Ctrl+click) layers in the preview, or
  Shift / Ctrl select them in the list. The box round them moves, resizes,
  stretches and rotates them as one picture, with their outlines and cast
  shadows resized to match. Masks that follow the background stay where they
  are. Clicking one of them without dragging selects it alone. Duplicate, Remove, Up, Down and
  Show/Hide work on all of them.
- **Undo edit / Redo edit** (Ctrl+Z / Ctrl+Y or Ctrl+Shift+Z) step through every change to
  the icon, including New and Load setup, up to 200 steps. Generated icons are
  drafts: the main window's Undo and Redo are for those.
  Ctrl+wheel: radius / scale; Shift+wheel: rotation. Image and flag layers also
  have an Angle field.
- **Icon type** (top of the panel): Focus (100×88), National spirit (60×68),
  Decision (33×32), Decision category (52×40), Portrait (156×210) or
  Technology (64×64). The type
  sets the canvas size, the background pool and where icons are saved; images,
  flags, shapes, masks, batches and setups work the same for all of them
  (portraits and technologies have no batches yet). Switching type rescales the layers and keeps the
  background only if it already fits the new size; otherwise it becomes the
  type's default (Focus: the medallion, Portrait: the grey gradient, others:
  empty).

  | Type | Folder root | Sprite file | Sprite name | Shine |
  |---|---|---|---|---|
  | Focus | `gfx/interface/goals` | `interface/LOK_focus_icons.gfx` | `<name>` | yes |
  | National spirit | `gfx/interface/ideas` | `interface/LOK_idea_icons.gfx` | `GFX_idea_<name>` | no |
  | Decision | `gfx/interface/decisions` | `interface/LOK_decision_icons.gfx` | `GFX_decision_<name>` | no |
  | Decision category | `gfx/interface/decisions` | `interface/LOK_decision_icons.gfx` | `GFX_decision_category_<name>` | no |
  | Technology | `gfx/interface/technologies` | `interface/LOK_technology_icons.gfx` | `GFX_<name>_medium` | no |

  Use the name without the prefix in script (`picture = <name>` in an idea,
  `icon = <name>` in a decision or category); the status line says so after
  Generate. Each type has its own background pool in the library
  (`backgrounds`, `idea_backgrounds`, `decision_backgrounds`,
  `decision_category_backgrounds`, `tech_backgrounds`; spirit backgrounds were seeded from
  `Icon Repo/National Spirit Backgrounds`), and **Choose background…** also
  offers **Empty background**. Folder `(root)` saves straight into the root.
- **Portraits:** the Portrait type starts on the grey gradient background
  (`portrait_backgrounds` library) with no layers, and has no output folder or
  batch options. **Generate…** asks whether to **create a new portrait pair** or
  **replace an existing portrait definition** (searchable list with a preview),
  then opens the usual portrait pair window with the generated large image, the
  small portrait generated from it and the image credit set to "Elowiny
  Kitbash" (all editable there, and later in the Portraits gallery). Apply makes
  it a draft like any portrait pair edit; Save writes it. **Generate outside
  mod…** writes both images and a `.gfx` into `generated_icons/<name>/`.
- **Assign to an existing focus / spirit / decision / category:** the bespoke
  Generate dialog has **Also assign it to an existing …** (off by default) and a
  searchable list of every focus (`common/national_focus`), idea
  (`common/ideas`), decision (`common/decisions`) or category
  (`common/decisions/categories`) of the current icon type, shown by loc name and
  code. The thing's `icon =` (`picture =` for ideas) is rewritten in place (a
  missing one is added after `id =` / at the top of the block; extra or dynamic
  `icon = { }` assignments are folded into one); the old sprite and icon file are
  kept. It is staged with the icon (one Undo step, Save writes it). Not offered for
  batches or Generate outside mod.
- **Technology icons:** the game finds a technology's icon by name
  (`GFX_<technology>_medium`), so the Technology type has **Use it as the icon of
  an existing technology**: pick one from the list (every technology in
  `common/technologies`, with its current icon file) and the icon is named after
  it; no script line changes. A same-named sprite in another sprite file
  (`Technologies.gfx`, `LOK_miscellaneous_icons.gfx`, ...) is replaced, and its old icon
  file is deleted only if nothing else uses it; you are asked first. Without
  ticking it, type a name (a new technology's id). Technology icons start with
  an empty background and no layers; the output folder works as for the other
  types (`(root)` or a sub-folder such as `nukes`).
- **Output folder** (top of the panel) picks the folder inside
  `gfx/interface/goals/` (every existing folder, or **New folder…**, created on
  Save); setups remember it. **Generate…** asks for a group (batch:
  `<folder>/<group>/LOK_<group>_<TAG>.tga`) or a sprite name (bespoke:
  `<folder>/LOK_develop_chalsace.tga`) and adds plain + `_shine` sprites to
  `interface/LOK_focus_icons.gfx`.
  replaces instead of duplicating: names match whatever the letter case, an
  existing definition in any other `.gfx` is removed, and old icon files no
  sprite uses any more are deleted. Regenerating a group with fewer tags asks
  whether to remove the group's icons for the tags left out. One confirmation
  lists all of it first. Icons are drafts: one
  Undo in the main window removes a whole batch, Save writes them with backups. Shapes of a
  dynamic shape layer are dumped to `generated_shapes/<group or name>/`.
- **Generate outside mod…** writes the same icons immediately into
  `generated_icons/<group or name>/`, laid out like the mod
  (`gfx/interface/goals/country_targets/...` plus
  `interface/lok_national_focus_<name>_icons.gfx`), so the folder's contents
  can be copied into the mod later; the folder is emptied first, so a rerun
  leaves no stale icons. The mod itself is not touched.
- **Duplicate** copies the selected layer above itself (a copy of a dynamic
  layer becomes fixed to the previewed tag, since a batch allows one dynamic
  layer per kind). **Save shape…** on a shape layer stores it (territory or
  picked states, fill, outline, placement) in `saved_shapes/<name>.json`;
  **+ Saved shape…** adds it back to any composition.
- **Save setup…** stores the composition in `focus_icon_setups/<name>/` with
  copies of every static file it uses; **Load setup…** restores it and lists
  only the setups made for the icon type being edited (setups from before icon
  types count as Focus).
  `python agent_tools/generate_invasion_focus_icons.py --group NAME --setup SETUP`
  regenerates a batch headlessly.
- Flag templates live in `flag_templates/`; `psd_import.py` re-imports them
  from the icon repo (PSD smart-object corner transforms, custom warp mesh and
  Puppet Warp are reproduced).

## Localized state and VP names

Tick **Localized names** in the **State setup** sidebar. While it is ticked a plain map
click selects a state (no painting). The panel shows the state's **default names**
(state + every VP, editable) and then one box per **name list** (Katzen, Roqualian,
Estalai, Basilisk, …) with the same rows. An empty field shows, in grey, what the game
shows instead: the default name or the list's pattern. **Apply names** stages the loc
and the regenerated rename effects as one Undo step; Save writes them.

- Names live in paired state and victory point files under localisation/english/geography/.
  KTZ uses katzen, ROQ roqualian, KUS estalai and BASILISK basilisk.
  New lists use their lowercase suffix. Display label edits leave paths unchanged.
  Save copies defaults for new states and VPs, or uses the configured pattern.
  Auto rows follow changes to defaults. Enter a name to override it, or clear the
  field to resume automatic naming. Unused overrides are retained for later.
- Lists: `legacy_of_kattail_painter/painter_data/state_name_lists.json` (name, suffix, effect, flag,
  VPs yes/no, optional patterns). **Name lists…** creates, edits, reorders and deletes
  lists (it warns when an effect is still called somewhere).
- Effects: `common/scripted_effects/LOK_rename_state_effects.txt` is generated: a list's
  effect has a branch only for states with at least one differing name; on such a state
  it sets the list's names, resets the others to default and sets the list's flag; on
  any other state it does nothing. `clear_state_rename_flags` and `reset_state_names`
  (restores everything; used by debug event lok_debug.18) are generated too. Other
  definitions in the file (e.g. `create_petite_charles`) are kept as they are.
- Patterns (`{id}`, `{hex3}`, `{hex4}`, `{name}`, `{name:SUFFIX}`) fill every state/VP
  without a name of its own, including new ones: every Save re-syncs the lists and
  effects. Basilisk uses `Sector #{hex3}` / `Torment Nexus #{hex4}` (space states too).
- Takicardien (`state_names_TAK`) and Petite Charles names are not part of this yet.

## Land OOB

Choose **Land OOB** in the map view, then choose a country and a template in
the left palette. The map colours provinces by the number of that template's
divisions and displays the counts. **All templates** shows that country's total;
**Global view** shows all nations and all templates and disables placement.

- Left-click/drag places the entered number of divisions once per province.
- Right-click/drag removes that number of the selected template's divisions.
- Shift-click picks a template already present for the selected country.
- **Edit division names** makes a province click open every division there.
  Select a row and Apply name, Generate name, or remove that individual division.
- **Division list** opens the country's complete list (all countries in Global
  view). Done accepts its edits; Cancel rolls them back.

**New template** and **Edit definition** open the combat/support cell lists. Set
a battalion type, column and row; support companies use their own section.
The native designer dimensions, slot collisions, column groups and support types
are validated. **Copy template** copies a template and its extra native fields
from another country without copying its divisions. A template rename updates
its deployed divisions' template references while retaining their unit names.

Every editable template has a **Shortened name**. New placements are named
`1st [state name] [shortened template name]`, `2nd ...`, etc.; numbering is scoped
to the country's selected template and skips already-used numeric prefixes.
Existing templates initially use their full name as the short-name fallback;
set a shorter label in their editor. Existing authored/game-ordered division
names are preserved until explicitly overridden or regenerated. Short names are
stored in native comments, never unsupported game fields.

Shared OOBs are copied to a private country file before the first edit, preserving
other countries. Countries without an OOB get a native reference when their first
template is created/copied. Source selection exposes conditional/dated variants;
Global view uses primary undated land OOBs, not a simulation of DLC or future
event loads. Divisions can be placed on any assigned land province; province
ownership is not changed. Air/naval units, production effects and extra fields
inside the file are retained. Save uses existing formatting, conflict checks and
backups; Undo/Redo includes reference/file creation.

The obsolete shared placeholder OOB family and its 19 country-history references
were removed at the user's request. Those countries have no placeholder army;
use this editor to give them their own deployments.

## Editing state boundaries

Choose **States > State boundaries**, select a destination state in the left
list, and left-click/drag provinces into it. Colours preview the stroke; release
the mouse to apply it as one Undo operation. Shift-click picks a destination.
Province borders are visible in this mode. **New state** asks for a name and an
initial province; paint additional provinces into it afterwards.

States must retain land and remain wholly inside one strategic region. Existing
lake memberships are retained. VPs and province buildings move with their
province, including dated history. VP names, province geometry/IDs, railway
paths, supply nodes and unit positions retain their province references. New
states inherit the seed state's owner/cores/claims, category, infrastructure,
demographics and Imperium assignment. Existing state owner/core/claim lists
stay with their states; a province moved across owners acquires its destination
state's ownership.

| Option | Default | Estimate |
| --- | --- | --- |
| Recalculate Population | On | Province pixel area × terrain weight, plus a strong VP weight |
| Recalculate Resources | On | Province pixel area |
| Recalculate Industry | Off | Province count + 2 × VP value; shared-slot state buildings |

Each original state's quantities are divided between the states receiving its
provinces. Largest-remainder rounding conserves each total; population and
building counts remain whole numbers. Population's VP weight is 10 × the source
state's mean province area × VP value. This is an editing heuristic, not a
demographic model: moving a 50-VP city can move most of its original population.
Terrain weights are plains 1, urban 4, forest 0.6, hills 0.65, jungle 0.4,
mountain/desert 0.2, marsh 0.35, frozen/volcanic 0.1 and lakes 0.02. Additional
defined land terrains use 1 / max(1, movement cost)²; otherwise the fallback is
0.5. Turning an option off retains the existing states' corresponding values;
new states start at zero for those quantities. Infrastructure is inherited as a
level, while other state buildings are not duplicated.

Building/spawn model positions regenerate for affected states using the native
definitions, province pixels and heightmap. Existing valid state model slots
are retained where possible; ports keep adjacent ocean access and manual
landmarks retain their physical locations. **Each affected state gets a valid
airbase placement; this never creates or upgrades an airbase building.** Coastal
industry cannot be left inland: keep a coastal province or enable industry
redistribution. Invalid operations roll back together. Save uses the normal
conflict checks and backups.

These placements are generated by the painter; they have not been visually
verified in the game engine or compared with the proprietary Nudge algorithm.

## Country diplomacy

Open **Countries > Edit selected > Diplomacy** to see incoming and outgoing
starting relations. **Add relation**, **Edit selected** and **Remove selected**
support faction leaders/members, wars, subjects/puppets, guarantees, military
access, non-aggression pacts and equipment-market access. Country pickers include
landless tags. Use **Show all countries** and search to browse the complete list.

For an alliance, create a **Faction leader** with its name first, then add
**Faction member** relations from a country in that faction to each member.
For subjects, the source is the overlord and target is the subject; choose a
native autonomy level, including the mod's custom levels, and optional 0–1
freedom value. For wars, source is attacker and target is defender; choose the
war goal. To move a member between factions or change an overlord, remove its
old relation first. Subject and war conflicts/cycles are checked before staging.

The list reads country/general history and on_startup effects, including nested
country scopes, dated/conditional declarations and reachable scripted effects.
It shows source files/lines, conditions and dates. Faction-filtered country loops
are expanded for current draft ownership/faction membership. Editing/removing a
country's instance adds a tag guard inside the existing loop and leaves other
members' declarations intact. Declarations inside shared scripted effects or
unresolved dynamic scopes are shown with **Source edit required**. This is a
source editor, not a simulation of runtime events, DLC conditions or history
execution order; conditional declarations are labeled rather than asserted active.

New subjects are set up in their own history before politics, preserving wars
and existing subordinate subjects. Existing conditions, extra fields and comments
are retained on edits. Cancelling the country dialog rolls back nested diplomacy
edits. Apply stages drafts; ordinary Undo/Redo and Save/conflict checks/backups
apply. Opening the tab makes no changes.

## Painting

The interface follows the EU4 painter: native light controls, compact toolbar,
left palette and dark map canvas.

The main **MAP** tab contains these map tools. **CHARACTERS** opens the
character editor and its independent **Portrait definitions** library.
**COUNTRIES** opens native country setup, ideological names/flags and starting
leaders, technologies and national spirits.

Dropdowns accept typing: search either the localized name or the internal ID.
Entries display `Name (ID)` wherever a localized name exists and sort by name.
Suggestions ignore case/accents and offer near matches for typos. Use Down/Up
and Enter, or click a suggestion; Escape closes the suggestions. Typing a full
unambiguous name or ID and pressing Tab also selects it. IDs remain the stored
values. Trait selection supports multiple traits with individual removal.
Countries, traits, ideologies, portraits, tags, species, cultures and ordinary
mode selectors use the same control. A portrait tag may still be entered as a
new three-letter value. Palette/source/emblem lists have matching search fields;
typing while a list has focus moves directly into its search field.

1. Choose **Culture**, **Species** or **Owner** in **Paint**.
2. Search the **Paint** sidebar and select a named entry with its colour swatch.
3. Choose **State** or **Strategic region** in **Paint scope**, then click or
   drag to assign that entry. State scope changes the clicked state; Strategic
   region changes all states in the clicked region. Each regional action undoes
   as one operation, and a state is painted only once per drag.
4. Use **Save** or **Ctrl+S** to write edited source files. Undo/Redo apply to
   unsaved edits; saving establishes a new baseline and clears undo history.

Culture supports **Set**, **Add** and **Remove**. Set replaces the state's culture
list; Add/Remove retain other entries and their order. Existing three-culture
states are preserved until explicitly painted or edited.

Species has **Majority** and **Minority** selectors. Each changes its own field;
if the resulting species are identical, the minority is automatically cleared.
This also repairs equal pairs loaded from source files or entered in the source
editor, including before Save. Choose **No minority** to clear the minority
(runtime value `1000`, which cannot be used as a majority species).
The **Species** view shows minority-coloured diagonal stripes over the majority
colour. Water stays water-coloured. The separate Minority view remains available.

**Shift-click** picks the current layer's assignment without painting; for a
multi-culture state it picks the first culture. The rest of that drag gesture
also remains unpainted. **Inspect** opens the state form. Right-drag pans;
the wheel and toolbar zoom; Fit frames the map. **View** changes the map overlay
independently of the paint brush.

**Province boundaries**, **State boundaries** and **Strategic region boundaries**
can be toggled independently. Their lines are 1, 2 and 3 screen pixels wide,
respectively, including after zooming. These display options are independent of
the paint scope and start switched off.

Culture, majority, minority and owner brushes all support both scopes. A region
containing a state that crosses its boundary is refused before any painting,
because state-level data cannot be split safely between regions. The current
map has no such split states. Province/region memberships are loaded when the
painter starts; restart after editing map topology externally.

The sidebar also contains **State setup** for full ordered culture lists,
majority/minority values and owner changes, and **Sources** for country/state
histories and other mod scripts. MAP contains Map, All source fields and Flag
maker subtabs. State forms scroll and flag previews fit narrower panes.

## Saving and source fields

All edits remain drafts until Save. Save writes changed text and portrait assets,
including edits in All source fields, after structural parsing and checking that each
changed file still matches its originally loaded bytes. External edits block
the entire save before any source write. Reload the painter to incorporate them.

Original bytes are backed up under `backups/save_<timestamp>/` in this painter
folder, preserving relative paths. Each source replacement is atomic; a write
failure restores previously written sources and keeps the drafts. This is not a
power-loss-safe transaction across multiple files. Source encoding/BOM and
newline style are preserved. Backups and bytecode are excluded from Git.

All source fields exposes nested and repeated fields with scope, occurrence and
line number, including mod-specific resources, buildings, government variables,
technologies, characters, space data, food, WMDs and arbitrary custom fields.
Whole-source editing is also available. The parser checks structure, not engine
scopes or gameplay semantics. Four pre-existing OOB files (EUL/GAL/KKN/KTZ) have
excess closing braces; raw text remains available but structured fields cannot
be displayed until corrected.

MAP > Flag maker sketches remain session-only. COUNTRIES > Flags drafts are
written by Save as native large/medium/small TGA assets.
Discard removes unsaved source changes and session flags. Closing warns when
unsaved changes or session flags remain.

## Defined map colours

The painter reads the actual RGB components from:

- `common/map_modes/LOK_culture_map_mode.txt`: `culture_<id>_red/green/blue`.
- `common/map_modes/LOK_species_map_mode.txt`: majority bottom and minority top
  branches, using the original numeric species IDs.

Single-culture states use their defined colour; multiple cultures use the
arithmetic mean of those colours. This represents the definitions rather than
simulating the in-game culture map shader's extra initial grey contribution.
Species stripes use the defined minority colour without shader alpha blending.
The catalogs currently contain 101 culture colours and 61 species colours.
Culture 102 (Katzenurkisch) has a name but no colour in the map-mode source;
it remains selectable and is shown in neutral grey, labelled accordingly.
No assigned migrated culture or species ID lacks a defined colour.

## State-history demographics

The initial demographic migration was applied on 2026-11-24. All 1,902 states
now define their initial demographics in their native `history` effect block:

```text
history = {
	# owner, cores, buildings and other existing history
	# LOK PAINTER DEMOGRAPHICS BEGIN
	clear_array = state_cultures
	add_to_array = { array = state_cultures value = 85 }
	set_variable = { species = 20 }
	set_variable = { minority = 19 }
	# LOK PAINTER DEMOGRAPHICS END
}
```

The 1,655 old startup assignment statements were removed. Runtime
`state_cultures`, `species` and `minority` names remain intact, as do global
culture-group catalogs, country species ideas, derived-modifier setup and later
gameplay conversions. Those are consumers/catalogs, not duplicate state setup.
All initial values were compared against the original evaluator and preserved.
Originals are under `backups/migration_20261124_101441_420939/`.

For another unmigrated checkout, generate and review a new stage **outside**
the mod, then apply it. The existing-stage apply checks all original/staged hashes
and makes backups; it refuses stale stages and reapplication:

```powershell
python -B migrate_state_setup.py --mod '<mod root>' --output '<new external staging directory>'
python -B migrate_state_setup.py --mod '<mod root>' --output '<reviewed staging directory>' --apply
```

This is initial undated setup. The painter does not simulate arbitrary events,
DLC conditions, dated bookmarks or every on_action. Moving definitions before
startup changes their availability to earlier startup scripts. Engine validation
in a fresh campaign remains required; none is claimed here. Native evidence:
`agent_configuration/references/wiki_doc/State modding - Hearts of Iron 4 Wiki.md`, History
section (state histories are effect blocks), and installed
`history/states/271-ethiopia.txt` (native `set_variable` effects in history).

## Flag maker

This MAP sketchpad remains available. For persistent imports and patterned flag
editing, use **COUNTRIES > Flags** (documented below).

Choose one solid background and one optionally tinted flat Stellaris emblem.
Background and emblem colours are independent; Refresh colours applies entered
hex values. Only white/flat masks are read: Stellaris `flags/<category>/map/*.dds`,
Gigastructures `flags/flusionian/map/*.dds`, and existing EU4 painter
`stellaris_flags/emblems/*/*__mask.png`. Gold/gilded textures are never loaded.
No asset caches are created. Override paths with `--eu4-painter`, `--stellaris`
and `--gigastructures` if necessary.

| Size | Width × height |
|---|---|
| Large | 82 × 52 px |
| Medium | 41 × 26 px |
| Small | 10 × 7 px |

Dimensions come from the mod's actual `AAA.tga` flags. Masks retain their aspect
ratio and each native size is rendered independently. Existing external assets
remain in their local installations; none are bundled here.

## Validation

Run `python -B -m unittest discover -s . -p test_painter.py -v` from this folder.
The suite covers parser behavior, draft isolation, migration equivalence,
guarded saves, rollback, encoding, defined colours, stripes and flag masks.
`verify_real.py` checks current source data without saving its test drafts; use
`--mod '<mod root>' --output '<temporary diagnostics directory>'`.
See MODLOG.md for actual commands, results, existing map errors and UI checks.

## Characters and portrait definitions

**CHARACTERS → Characters** shows full-size portraits, sorted by localised name.
Choose **Nation** sorting for country sections, or filter a country and search
names/IDs. **Not recruited at start** includes characters with no unconditional,
undated recruitment in country history. Dated and conditional recruitment is
preserved; this editor does not simulate it. A character recruited by several
countries appears in each country's filter and sorts under its first tag.

Click a card to edit its name, description, art source, gender, starting country,
roles, traits and stats. Repeated roles remain independent. The role editor
includes the native script for conditions and fields beyond the basic controls.
Unknown existing fields are preserved. Changing the starting country changes
only undated `recruit_character` statements. Empty country means unrecruited.
New characters use `common/characters/TAG.txt`.

**Portrait definitions** is a separate library of large/small pairs. Each has a
unique sprite ID, a three-character uppercase tag, art source and notes. The tag
can be any three letters; it need not identify a country. Tag edits change
grouping without renaming public sprites. Assign different pairs to civilian,
army and navy slots, and link additional variants for later use. **Create pair
and assign** opens the same portrait editor from a character. Multiple characters
can share a pair. Credits and extra variant links live in
`characters_painter_data.json`; descriptions use native English localisation.
Existing animated sprites retain their properties. The gallery uses their first
frame; importing a regular replacement image makes that sprite static.

Choose a large image and click **Generate small portrait** to preview the exact
Ministermaker transformation: resize to 37 × 51 px, rotate 5° counter-clockwise,
centre on a transparent 65 × 67 px canvas, then composite the supplied border at
(8, 1). The original Ministermaker border is bundled in `assets/`; its other
files are untouched. **Apply portrait pair** stages the preview; **Save** writes
it with a backup. Cancel discards the dialog's changes. You can also import a
hand-made small image. New large imports fit a transparent 156 × 210 px canvas;
small imports fit 65 × 67 px. Existing art is not resized merely by opening it.

Save sorts national_attributes/LOK_characters_l_english.yml by key under country headers. Recruitment changes preserve the original definition file. Existing authored
values, tokens and BOM are preserved. `LOK_named_leader_portraits.gfx` groups native
sprite pairs by their portrait tag; simple sprites remain single-line entries,
with name, `texturefile` and closing brace lined up in columns over the whole file
(spaces; the Save formatter leaves this file alone).
Portrait files now use `gfx/leaders/large_portraits/` and
`gfx/leaders/small_portraits/`. All 1,408 moved originals retain their exact bytes;
42 additional small images were generated and two existing images reused.

Run both fixture suites from the mod root:

```powershell
python -B -m unittest discover -s legacy_of_kattail_painter/painter_data -p 'test*.py'
python -B legacy_of_kattail_painter/painter_data/verify_characters.py
```

The second command checks the migration snapshot against its original-byte
backup, all moved hashes, authored localisation, recruitment/roles and repeat
Save stability. Deliberate subsequent edits invalidate that snapshot. The exact
changed paths, hashes and pre-existing unresolved portrait references are in
`agent_configuration/memory/plans/character-refactor-audit.json`.

## Character performance

Parsed files, localization, recruitment, trait/ideology catalogs and sprites
are reused until a relevant draft changes. Portrait decoding and gallery images
are bounded caches; changing stats or credits does not reload every portrait.
Unchanged identity fields are not reapplied when opening a role or assigning art.
The first role dialog loads native trait translations once (about 1 s in the
measured run); subsequent opens reuse them. Restart to incorporate external edits.

`python -B legacy_of_kattail_painter/painter_data/benchmark_characters.py --profile` reproduces
the measured source operations using unsaved drafts and checks loaded source
snapshots afterward. It never saves sources. Omit `--profile` for ordinary timings.
See MODLOG.md for before/after measurements and separate actual Tk timings.

## Trait database and random commander rolls

Open **CHARACTERS → Trait database** for General, Admiral and Political advisor
traits (plus other unit traits such as operative/status definitions). The reader
loads both the installed game's and the mod's `common/unit_leader/` and
`common/country_leader/` files. Mod file replacements, including empty files,
are respected. Enable **Show overridden vanilla** to compare definitions that
the mod replaces. Names/IDs are searchable and sorted by localized name; source
files and active/overridden status remain visible.

**New trait** creates a definition with the supplied ID, name, description and
modifiers. Choose modifiers by localized name or code, enter their game-unit
value, and use **Add / update** or **Remove**. Military modifiers normally go in
`modifier`; the other native modifier blocks and direct trait stat bonuses are
also available. Political modifiers go directly on the trait. The picker shows
modifier categories; advanced nested effects, conditions, icons and special
modifier blocks remain editable in **Other fields and conditions**. Native
modifier documentation and both gameside/mod custom modifier definitions supply
the catalog. Names without a known translation use a readable ID-derived label.

The shared modifier catalog includes every fixed ID and parameterized type
listed in the installed game's `documentation/modifiers_documentation.md`.
Building, equipment, doctrine, resource, operation and other parameterized names
expand from the documentation's actual **Modified types** lists, retaining case.
The current installation supplies 4,528 vanilla IDs (722 fixed, 3,806 expanded),
plus registered custom definitions and separate military trait stat fields.

National spirits expose ordinary modifiers across all tooltip categories,
including `army_core_defence_factor`. Categories such as army/defensive describe
tooltip grouping, not a country-idea whitelist. Military trait stat bonuses
remain in their proper editor. Documented Boolean modifiers accept `yes`/`no`;
numeric modifiers use finite game-unit numbers. Counts, sources and validation:
`agent_configuration/memory/vanilla_modifier_catalog/README.md`.

National-spirit editing now has **Modifiers**, **Research bonuses** and
**Equipment bonuses** tabs. Research bonuses choose a searchable technology
category and a native bonus value (for example, `0.1` for 10%). Equipment bonuses
choose an equipment ID/type, equipment stat and value; negative `build_cost_ic`
reduces cost. Use **Add / update** or select a row and **Remove**.

Equipment **When to apply** offers **Immediately** (`instant = yes`), **New
variants only** (`instant = no`) and **Native default** (omitted, also new
variants). New equipment entries start with Immediately selected. Existing
values and omitted flags load as authored; the chosen setting applies to all
stat bonuses for that equipment target. Changing a stat keeps the other stats.

Apply stages native `research_bonus` and `equipment_bonus` blocks in the spirit's
own file. Existing repeated blocks, untouched variable values, comments and
unrelated conditions/effects are retained. Cancel discards the dialog's changes;
Undo/Redo and guarded Save work as usual. See exact files, sources and checks in
`agent_configuration/memory/spirit_research_equipment_bonuses/README.md`.

Vanilla definitions are read-only. **Clone with new ID** copies one into the
mod, resolving its file-local constants first. Existing mod traits edit their
own source so existing public IDs/conditions are preserved. Added definitions go
into `common/unit_leader/lok_traits.txt` or
`common/country_leader/lok_traits.txt`, alphabetically by ID. Their names and
descriptions go into `localisation/english/national_attributes/LOK_character_traits_l_english.yml` with
UTF-8 BOM and alphabetic keys. The distinct subfolder retains the requested
basename without writing over the installed file. Empty descriptions stay empty;
the editor invents no lore or traits. Files are created only when a new draft is
saved. Apply/Cancel, Undo/Redo and guarded Save work as for characters.

In a general/field-marshal/admiral role editor:

- **Randomize skills from current level** keeps the level and rolls its four
  base stats using active skill tables and level-up defines. With current
  vanilla rules the budget is `4 + 3 × (level − 1)`, each stat 1–10 and overall
  level 1–9. Land/naval fields differ. This editor policy excludes trait bonuses;
  it does not simulate all conditional game generation weights. Unsupported Lua
  expressions or incomplete skill tables produce an error instead of a guess.
- **Roll traits** selects the requested count of generic vanilla trait IDs that
  exist in the active mod setup. **Replace vanilla** replaces only eligible
  generic traits; **Add** retains them. Both retain custom traits, injuries/status
  and country-restricted/scripted traits. The roller avoids explicit
  incompatibilities, unavailable parents and restricted traits. Field marshals
  can also receive general traits. Roll results stay in the role dialog until
  Apply and are discarded by Cancel.

Fresh traits do not enter the game's automatic generation pool by default;
clones retain the source's generation rules. Assign fresh traits to a character
or explicitly edit their generation rules. Read-only
vanilla files are never written. Restart the painter to load these controls.


## Faster map painting (2026-11-24)

Restart the painter to load the optimized renderer. It now colors only the
visible viewport (with a small pan margin), samples province IDs before coloring,
and reuses geometry, static palettes, country colors, map images and wonder icons.
Painting applies each state immediately; map/inspector updates share a 25 ms
frame queue, with a final flush on mouse release. Repeated motion within an
already-painted state skips the brush. Save, state/region scope and undo retain
their existing behavior. All caches are in memory; no cache/data files are added.

In a same-run warm comparison at 25% zoom, culture redraw was 170.44 -> 17.75 ms,
species 281.82 -> 26.27 ms, owners 251.32 -> 25.75 ms and wonders
211.37 -> 15.64 ms. These are local redraw measurements, not guaranteed frame
rates or total stroke times. First loading a layer/icon can take longer.
See MODLOG.md for methodology and validation.


## Country editor

Restart the painter and open **COUNTRIES**. Select a country and choose **Edit
selected**, or use **New country**. The Owner palette's New/Edit buttons and a
double-click on a country in the source library also open this editor. **Paint on
map** selects the country for the Owner brush. Creating a country registers it;
assign its territory separately with the Owner brush.

The country form has seven tabs:

- **Setup**: tag, base name, map color, capital (search or **Pick on map**),
  stability/war support in percent, mobilization and economy laws, optional
  national economic model, national attribute and national species. New countries
  default to `volunteer_only` and `civilian_economy`. Escape cancels a map pick.
- **Parties & popularity**: ruling ideology and popularity values with a live pie
  chart in the ideology colors. **Assign random weights to remaining ideologies**
  fills non-Gestalt blank/zero entries with the unused percentage, preserving
  positive values at the game's 0.001% precision. Gestalt is entered manually.
  **Normalize to 100** rescales all entered weights proportionally; all-zero
  weights become equal non-Gestalt shares. Both update the chart and total
  immediately, rounding to exactly 100%. Apply uses the same precision so values
  still total 100 after the game reads them. Invalid inputs leave fields unchanged.
- **Ideology names**: normal and DEF names for the base and each ideology. Copy to
  all or only undefined ideology fields; duplicate normal to DEF with/without
  `the`. Missing overrides inherit base names. Existing explicit empty strings
  count as defined and are preserved by the undefined-only action.
- **Flags**: import an image or use 56 editable background patterns, four colors,
  and up to eight independently transformed symbol layers. Use the design, then copy to all
  ideologies or only those without an explicit flag. The three native sizes are
  written together: 82x52, 41x26 and 10x7, as RGB TGA. Base flags remain fallback
  flags. Saved flags are ordinary flattened images; design controls are session
  values, not separate metadata. You can remake a pattern or import its image.
- **Leaders**: recruited party leaders/candidates for every ideology. Quickly
  assign an existing character or create a native character with a name,
  description, portrait pair and subideology. Assignment explicitly promotes the
  character. Open the linked character editor for the full roles/traits/portraits
  interface. Existing other roles/recruitments remain unless edited there.
- **Starting technologies**: searchable native technology IDs with levels. Edits
  preserve original assignment positions, popup flags and conditional/dated
  scripts. New technologies join the first unconditional technology block so
  they precede equipment-variant creation.
- **National spirits**: searchable starting spirits and native create/edit with
  localized name, description, country modifiers and an icon. The icon browser
  lists both vanilla and mod sprites (including overridden vanilla alternatives),
  with lazy previews. Minister/character portraits are excluded from both icon
  pickers; existing assignments remain intact. Editing an existing spirit
  changes its shared definition.

**Open emblem folder** opens `painter_data/custom_emblems/`. Drop transparent PNG,
WebP, TGA, DDS or BMP files there, then reopen **Browse symbols** and select
**My emblems**. Only opacity is used. Symbols start white on a fresh layer and
take its tint. Originals stay unchanged. Opaque images appear as rectangles.
For a solid background use the light/dark import modes below instead.
**Basic shapes** contains a circle, square, equilateral triangle and regular hexagon.

The emblem selector reuses the white Stellaris masks, existing EU4 imported
emblems and emblems imported here. **Import reusable emblem** accepts alpha,
white-on-dark or dark-on-light masks. Imported masks become native DDS assets
registered in the existing miscellaneous GFX file, so they remain reusable after
restarting; flags themselves have no external image dependency.

**Apply country** stages an atomic draft. Nested leader, spirit and imported
emblem changes belong to that draft: Cancel restores them, and an accepted form
undoes as one action. **Save** writes the normal game files with guarded backups.
There are no new country/flag/spirit JSON catalogs or painter-specific game-data
files. New countries receive normal tag registrations, country definitions,
history and flags; existing countries keep their existing source filenames.

National species is stored as its native species idea in country history.
Native history flags make startup defaults respect explicit species and
attribute choices. Attribute research bonuses are copied from the existing
native templates and scoped to the edited country; unchanged countries keep
their original default setup. Unconditional starting setup is edited;
conditional/dated game scripts are preserved and are not a full campaign
simulation. No live-game validation is claimed. Exact files and checks: MODLOG.md.


### Visual flag library

In **COUNTRIES > Flags**, click the background or emblem arrow, double-click its
entry, or use **Browse backgrounds / Browse emblems**. Each opens a separate
thumbnail gallery with a larger preview of the full flag, using your current
colors and the full symbol stack (including tint, transforms and outlines). Click a tile to preview; double-click or choose
**Use selected** to apply. Cancel/Escape leaves the design unchanged.

Search matches names and codes, including near matches. The emblem window can
filter basic shapes, My emblems, Stellaris masks, native imports, EU4 imports or No emblem. Arrow keys move
between tiles and Enter accepts. No emblem is a selectable tile. Only visible
rows are rendered, with bounded memory caches; no disk thumbnails/data files are
created. The ordinary entry fields still accept name/ID typing.

### Layered flag designer

In **COUNTRIES > Flags**, background, symbol and outline colors have live swatches
next to their entries. Typing, pasting, choosing a color or changing a numeric
value automatically updates the preview; invalid/incomplete input shows an error
and disables **Use design**, then recovers when corrected. RGB hex values may
include surrounding whitespace. Choose also works after invalid color input.

Select a symbol tab and use **Move backward** or **Move forward** to shift it
one layer toward the background or foreground. The selected symbol stays active.

Type a name in the box above the background selector and click **Save setup**.
Choose a saved name from the dropdown and click **Load setup** to replace the
current design. Save first to keep any unsaved edits. Use a different name to
save a variation. Each `flag_setups/<name>.json` includes the palette, pattern,
layer order, settings and copies of the symbol masks. Setups persist independently
of country drafts. **Use design for selected ideology** still applies the flag.

**Add symbol** creates a tab, up to **Symbol 8**. Each tab independently selects a
reusable emblem, symbol/outline color, outline enable/thickness, size, horizontal/
vertical position, horizontal/vertical stretch and clockwise tilt. Every numeric
setting has a slider and editable value. New symbols start centered at `(0.5,
0.5)`; size is relative to flag height, stretches are multipliers, and outline
thickness is measured in pixels of the native 82x52 flag. Later tabs render above
earlier ones. Click a visible symbol in the preview to select it, then drag to
move it; sliders/inputs follow. Removing a symbol renumbers tabs; removing the
last symbol clears it. Controls scroll while the live preview stays available.

Outlines are generated from transformed masks, including around holes. No
per-emblem outline assets are generated. Decoded masks, transformed silhouettes
and outlines use bounded memory caches; dragging refreshes at intervals rather
than waiting for motion to stop. Symbol/background galleries preview the entire
current composition, changing only the selected background or active symbol.

The background library now has **56 patterns** (39 added): four-color bands,
five/seven/nine stripes, asymmetric bands, diagonal tricolors/bands/stripes,
plain/bordered crosses and saltires, chevrons/triangles, lozenges/diamonds,
checkerboards, stripes with canton, union cross, sunburst, pall, serrated hoist,
rings/borders and four-color gradients, alongside the previous patterns.

**Use design** stages a flattened image for the selected ideology; existing bulk
copy and native large/medium/small TGA Save still apply. Layer controls stay
editable while the country form is open. Saved flat images do not retain a layer
layout to reconstruct after reopening; there are no painter-specific design files.

When creating an unused tag whose country definition/history file already exists
(including an empty history), Apply asks whether to overwrite its setup. **No**
keeps the form open without source changes; **Yes** reuses the existing filename,
patches the form-owned setup and preserves unrelated/dated scripts. Save uses the
usual guarded backups. Multiple conflicting history files still need one clear
source; this action does not silently pick or delete one.

### State/province building map painting

Choose **Paint: States** (or **View: States**), then **Buildings** in the left
bar. The searchable palette lists **all state-scope buildings**, including both
shared-slot factories/refineries and nonshared infrastructure, anti-air, air bases,
radar and modded state buildings. Selecting a building changes the map to its
counts: gray means none, with pale-to-dark blue for increasing levels. Positive
counts appear on each state; **zero counts never have labels**.

**Left-click adds one; right-click removes one.** Dragging changes each state
once per stroke. Counts cannot fall below zero. Defined caps, coastal rules,
exclusive building types and native placement restrictions remain enforced;
blocked changes are explained in the status bar. Matching boundaries turn on
when entering building mode and can still be toggled off.

Choose **Paint/View: Provinces > Buildings** for the same controls on individual
provinces. Its list contains province buildings such as forts, naval bases and
research facilities. Supply nodes preserve their existing native source(s).
Railway connections use **Provinces > Railways**, described below. Province labels
also omit zeroes. State/province painting targets the clicked entity; the generic
State/Strategic region paint-scope selector is disabled in these modes.

**Middle-drag always pans.** Right-drag pans outside building mode; in building
mode it removes levels. Shift-click in building mode reports the current count
without changing it. The existing Edit selected button opens the current state's
full form. Undo/Redo and Apply/Save use the normal native draft pipeline.

In **States > Edit state**, click a state directly to open its form. In
**Strategic regions > Edit region**, click any region (including sea) to edit it.
For **Strategic regions > Assign states**, select a destination region in the left
list and click/drag states to transfer every one of their provinces together.
Shift-click picks a region. Empty regions or split/unassigned states are rejected;
state/province shapes are unchanged. **Provinces > Inspect** keeps the original
province-color map available.

Country color previews now include newly created draft definitions immediately,
before Save, and remain correct after Save/Undo/reopen. Existing native color/UI
overrides for the edited tag update together, including repeated tag definitions.
Country Apply explicitly writes the entered popularity block and reads it back
into the form. The pie legend shows exact percentages and adapts its layout to
fit all entries; decimals are apportioned on the game's 0.001% grid, totaling 100%.

### States, strategic regions and victory points

Restart the painter. In **MAP > States / regions / VPs**, choose a database,
search its localized names/IDs, and double-click an entry. The State setup sidebar
also has **Edit state** and **Edit strategic region**. With the Inspect brush,
double-click the map to edit a state; in the **Strategic regions** view this opens
the region instead, including regions at sea. The States source library also
opens the state editor on double-click.

The state editor changes the displayed name, population, category, building-slot
multiplier, local supplies, impassability, resources, owner/controller, cores,
claims, culture/species and VPs. Buildings distinguish shared slots, nonshared
state buildings and province buildings. Choose a province by name/ID search or
on the map. Defined level limits, coastal requirements, facility groups,
exclusive buildings and required existing facility/dam map placements are checked
when applying. Supply nodes use their existing state-history/map declaration(s).
Railway routes are edited through **Provinces > Railways**; map building spawn positions are not
generated. State/province shapes are fixed.

Region membership moves **whole states**. Add an existing state to move all of its
provinces into the region. Removing a state requires another destination region;
an empty region or a split/unassigned state is rejected. Region indices, map
boundaries and region painting update with Apply/Undo. Sea provinces outside
states remain in their existing region. The region form also edits its localized
name, native naval terrain (for sea provinces, including mixed land/sea regions),
and weather periods, temperature ranges and phenomenon weights. Dates use the
game's zero-based `day.month` calendar. Weights need not sum to one.

**Import weather** reads a selected region from the installed vanilla game,
optionally shifting seasons by six months and importing its naval terrain. It
does not import province membership, IDs or names. There are 30
[Köppen-inspired climate classes](https://www.gloh2o.org/koppen/), each with North
and South variants selected automatically from location. The classification reference is
[Beck et al. (2023)](https://doi.org/10.1038/s41597-023-02549-6); preset temperatures
and weather weights are editor approximations, not measured climate data or a
conversion of the published dataset. Apply a preset, then edit its monthly values.

Choose **Provinces > Victory points** and click any land province to add/edit its
VP name and positive integer value. Existing points can also be removed. The map
uses a blue-to-red gradient scaled to the largest VP, with markers and names plus
values at zoom 0.65 and above. **New VP on map** also works from the database or
state form. VP geometry is cached in memory; only nearby labels are drawn.

Names use existing native localization owners; state attributes/buildings and
VP values use their state histories, while region data uses
`map/strategicregions/*.txt`. Applying a VP consolidates exact base
`VICTORY_POINTS_<province ID>` names into the existing
`localisation/english/geography/LOK_victory_points_l_english.yml`, sorted alphabetically by
displayed place name, then numeric province ID for ties. Original version markers
and inline comments are retained. Country-specific suffixed VP variants remain
in their original files; conflicting base names stop the operation. Removing a
point retains its authored name. Dated/conditional histories and unrelated script
fields remain intact.

Apply stages drafts; Cancel includes nested VP edits, and Undo/Redo work across
the native files. **Save** writes them with the existing guarded backups. No
painter-specific game-data files, JSON catalogs or disk thumbnail caches are
created. Validation details and limitations are in MODLOG.md.

### State categories, resources and population

In MAP, choose **View: States**, then the sidebar's **State category**,
**Resources** or **Population** option. Category and resource lists show localized
names, native IDs and color swatches; typing in the palette search matches both.

State category lists the native category colors. Click/drag to paint; Shift-click
picks a state's category. **New definition**, **Edit selected**, or the database's
**New category** edit native category names, colors, base shared slots and extra
script fields. Existing categories keep their original file. New categories are
appended to a selected existing `common/state_category/*.txt`; new names use the
existing `localisation/english/global/LOK_generic_l_english.yml` unless already owned elsewhere.

Category and state-building views mark **over capacity with red stripes**, and
**exactly full with faint yellow stripes**. Category labels show used/total shared
slots, including `0/4`; building labels never display a standalone zero. Only
state buildings marked `shares_slots = yes` consume these slots. Capacity is the
static category/state-file value: category slots and category slot factor, state
`buildings_max_level_factor`, direct starting extra shared slots and the installed
numeric `MAX_SHARED_SLOTS` cap. Runtime country ideas, research and scripted effects
are not simulated. This is a starting-setup check, not an in-game capacity forecast.

Resources use a gradient of the selected resource's amount. Steel is light blue,
aluminium white, tungsten gray, food yellow, fissiles green, rubber light gray,
oil dark gray, supertensiles dark blue and chromium gray-blue. Other native types
remain selectable with a pale blue fallback. Population uses a purple gradient.
Zero amounts have no number labels.

Click a state to enter a precise amount. With **Enable arithmetic editor**, choose
**Add** or **Multiply** and enter a value: left-click adds/multiplies; right-click
subtracts/divides. Dragging changes each state once per stroke. Subtraction stops
at zero; division by zero leaves the amount unchanged and reports the error.
Arithmetic operands must be nonnegative whole numbers. Arithmetic results for
resources, population and buildings round to integers, with halves rounded up.
Precise resource entry still supports decimals. Middle-drag pans; Shift-click reports the amount.

In Resources, enable **Highlight states with > [number] resource types**. It adds
red stripes when the state has strictly more than that many distinct resource
types with positive amounts. For example, 3 highlights states with 4 or more
positive types; zero entries do not count. Changing/pasting the threshold refreshes
the view, and changing resources updates the check immediately.

### Map overlays and numeric labels

**Save for Overlay** captures the current map configuration: layer, selected
building/resource, boundaries, numeric label setting and resource-type threshold.
Switch to another map mode, check **Enable Overlay**, then adjust **Opacity**.
The saved configuration uses live draft data and follows the current zoom/pan;
map clicks still edit the active mode. It stays in memory for the session, with
one saved configuration at a time. Saving another configuration replaces it.
The overlay does not include another overlay.

**Display numbers** controls numeric map annotations for buildings, slot capacity,
resources, population and VPs. VP dots remain visible at the usual zoom;
Koppen hemisphere letters remain visible. A saved configuration also retains its
own number setting; the current checkbox can hide numbers across both maps.
**Display names** is independent: initially off for states and strategic regions,
on for VPs. It remembers each family across subcategories and overlay snapshots.
Disabling VP names leaves values visible when numbers are enabled.
Raster labels reuse a bounded in-memory cache.

### Country totals and climate display

Every country editor has a read-only **Summary** tab: population, civilian and
military factories, dockyards, combined totals and all resources. Totals use the
current starting-setup drafts of owned states and refresh when the tab is opened.
They exclude runtime production/resource modifiers and occupation calculations.

In **View: Strategic regions**, check **Show Koppen presets**. Exact matches to the
editor's 30 geographic weather profiles (including latitude adjustments) use
their class color and an **N** or **S**
marker. Custom weather is gray. Matching is derived from native weather values,
so it survives Save/reload without metadata; comments and numeric formatting do
not affect matches. Editing profile values makes the region custom unless they
exactly match another preset. These remain game-weather approximations.

To paint these profiles, choose **Paint/View: Strategic regions** and check
**Paint Köppen** in the left sidebar. Choose a colored preset from the searchable
left list, then click or drag over regions. Hemisphere is always automatic,
using the region's area relative to the **planet's** equator. The main planet
occupies rows 1024-3071; its equator is **y=2048**, not the full-map center.
**Account for latitude**, enabled initially, smoothly softens temperature seasons
inside 10 degrees of the equator. Turning it off keeps automatic hemisphere
selection and uses the original seasonal contrast. Rainfall wet/dry structure
stays climate-led. No North/South selector remains in painting or region forms.
Painting enables preset colors and region boundaries. Shift-click picks a
region's preset; custom weather retains the current brush. Uncheck Paint Köppen to return to region editing/assignment.

Painting replaces the region's complete yearly weather with 12 monthly periods,
including explicit values for clear weather, light/heavy rain, snow, blizzards,
arctic water, mud, sandstorms and minimum snow level. Zero values are intentional
where a phenomenon does not fit that climate. This replaces custom weather inside
the painted region, while keeping its name, provinces, naval terrain and other
region fields. It also works on main-planet sea-only regions; regions on other bodies use
direct weather editing because their latitude is not mapped. Each region is visited once per
stroke; Undo/Redo and guarded Save use the usual native strategic-region files.
No painter metadata is stored. Existing regional weather changes only when painted.

The class palette follows the RGB table in Hylke Beck's `KoppenGeiger.m`,
[lines 20-51 of the published source mirror](https://gist.github.com/pwolfram/376311e23acdc2e1f9159646051ce3f6#file-koppengeiger-m-L20-L51).
See the [authors' project and attribution](https://www.gloh2o.org/koppen/) and
[Beck et al. (2023)](https://doi.org/10.1038/s41597-023-02549-6).
All edits still use native game definitions/history/localization. No new painter
metadata or game-data sidecars are created.

### Arithmetic precision and building levels

Resources, Population, State buildings and Province buildings each have their own
**Enable arithmetic editor**, **Add/Multiply**, amount and **Precision range (%)**.
With arithmetic enabled, left-click adds/multiplies and right-click subtracts/
divides. With building arithmetic disabled, clicks retain the original +1/-1.
Building level/placement/coast/facility limits remain enforced; a rejected change
leaves that target unchanged and reports why in the status bar. Shared-slot red/
yellow capacity warnings remain visible.

Precision defaults to **0%**, which uses the exact entered integer. At **10%**, an
amount of **50** draws a uniform random integer from **45 through 55**, inclusive,
for each target once per stroke. The sampled number is the addition/subtraction
amount or multiplication/division factor, not the final result. For ranges with
fractional endpoints, only integers inside the interval are eligible. Ranges
extending below zero start at zero. Negative/nonfinite ranges and negative or
fractional arithmetic operands are rejected. Reverse multiplication with a sampled
zero leaves the value unchanged, just like any other division by zero. Results
round half-up to whole numbers and subtraction stops at zero. These controls do
not change precise-entry dialogs or save any painter metadata.

### Complete text-color choices

The culture, culture-group and species **Name color** selectors now read global
`bitmapfonts/textcolors` definitions from the installed game and mod interface
GFX files, with native same-path replacements and case-sensitive codes. The
current mod exposes **37** colors, including gradient codes and the species/
ideology additions in `interface/core.gfx`. New native definitions appear after
reloading the painter; draft edits to known interface sources also invalidate the
catalog. Font-local overrides are not merged into the global RGB table.

Choices are searchable by name/code, sorted alphabetically and shown with their
actual RGB background. The editor also shows a color square and a live preview of
the entered name in that color, including while typing/pasting a code. Black and
white previews use contrasting backgrounds. **None** keeps native default styling;
unknown existing codes are retained and marked as unknown rather than assigned a
made-up color. Actual game fonts may override global RGB values. Saving still
writes the native localization formatting code only.

### Railway province painting and supply hubs

Choose **Paint: Provinces** or **View: Provinces**, then **Railways**. The left palette offers
**No railway (erase)** and levels **1–5** (the loaded native NSupply cap).
Province boundaries appear, and railway provinces and route lines use level
colors. Zoom in for level numbers; Display numbers hides them.

- **Paint level:** left-click/drag paints the selected level; right-click/drag erases.
- **Add/remove levels:** left adds and right subtracts **Number of levels to change**.
  Levels stop at zero and the native maximum. Each link changes once per stroke.
- **Do not add new railways:** changes only existing links, so mass upgrades and
  downgrades never create a new connection or put a railway in a bare province.
- **Shift-click:** picks the highest level touching that province. Middle-drag pans.

The native file stores links between provinces, rather than a separate building
level per province. A province click changes all its touching railway links;
colors/numbers report the highest touching level. A junction can therefore touch
several different levels. Changing one link also affects its other endpoint.

To start a route on bare land, click/drag a first province and then a neighboring
province. A lone first point is a temporary anchor until a link can be formed;
it is not a saved isolated railway. Neighboring existing railway provinces can
join the painted province. Drag sampling includes intervening provinces under
the cursor stroke. The brush never searches for a route across unpainted land.
New links require actual land adjacency, including horizontal map wrap, and
respect explicit impassable borders and draft state impassability.

**Save** recomputes continuous same-level native paths from the links in
`map/railways.txt`. It preserves the exact network/levels, deduplicates overlapping
links using their highest level and joins simple chains. Branches, cycles,
comments, BOM and line endings are retained; no new connections are inferred by
compaction. Preview drafts use the same compiler, and Undo/Redo/guarded Save work
as usual. No railway metadata or graph cache files are created.

**Display supply hubs** draws the native supply-hub logo at starting hubs from
both `map/supply_nodes.txt` and direct provincial `supply_node` entries in state
history building blocks, in any map mode and saved overlay configuration. It does
not infer hubs from VPs. Duplicate declarations produce one icon; zeros and
later dated/conditional constructions are excluded. The installed sprite's first
frame is used. The current mod has 1,192 distinct authored starting hubs.

Editing/removing a hub updates its existing native source(s), so history-defined
hubs do not reappear after reopening. Both sources are synchronized when a
province is declared in both. Newly added hubs with no prior declaration use
`map/supply_nodes.txt`. VP values, dated history and unrelated buildings remain
unchanged. Source comments and line endings are preserved.

Existing invalid links are shown in red and preserved; new invalid links are
rejected. The two non-neighbor jumps were repaired and map validation now passes.
Two existing links across explicit impassable borders remain marked red (see
MODLOG.md). In-game supply flow still requires engine verification.

The earlier route/waypoint editor proposal remains in PLAN.md as a separate
future scope; this release implements the requested province painting workflow.

### Province gameplay terrain

Choose **Paint: Provinces** or **View: Provinces**, then **Terrain**. The left
palette lists the active mod's land terrain types by native localized name/color,
including custom terrain. Click/drag paints whole provinces; Shift-click picks
the clicked province's terrain. Right-drag pans. Undo/Redo and guarded Save work
with the other drafts. Water terrain remains in the strategic-region editor.

This sets the province's gameplay terrain in `map/definition.csv`. Graphical
terrain, trees, elevation and province geometry are separate map assets.
**Victory points** and **Railways** are now sibling Provinces subcategories;
their controls, labels, overlay and supply-hub options are retained.

### Equator and image export

**Display equator** is visible in every map mode and starts off. It shows a
dashed gold reference at the main planet's equator, following pan/zoom.
**Export current view as image** saves a PNG of the visible map at current zoom,
including labels, boundaries, supply hubs, overlay/opacity and the equator when
enabled. It excludes toolbars and the offscreen render margin; Cancel saves nothing.

Existing recognized Koppen regions were reapplied with geographic seasons while
preserving their classes: 276 main-planet regions checked, 29 weather files
updated (including nine hemisphere corrections). Custom/off-world weather stays
as authored. Exact audit, sources and validation:
`agent_configuration/memory/map_labels_latitude_export/README.md`.

### Native species/culture colors and optional culture groups

Map colors save as native three-decimal fractions while preserving the selected
byte RGB. Species minority duplicates update together; culture edits preserve
blending divisors/references. The species overlay is transparent for no minority.
Culture colors average the defined cultures without a gray seed; no-culture
states still use gray. Altarian retains light cyan #9DFFFF, and culture 103's
corrupt blending operands were repaired. Restart both the painter and HOI4 to
load the corrected scripts; actual in-game Altarian rendering needs checking.

Culture group now includes **No group** for new and existing cultures. It creates
no fake group, array or trigger. Removing/adding a group updates memberships;
authored ungrouped descriptions are preserved. Native Undo/Redo and guarded Save
work as usual. Exact files, tests, sources and rendering limits:
`agent_configuration/memory/demographic_map_colors/README.md`.

### Katzenartig Imperium elements

Choose **Paint: States > Katzenartig Imperium**. **New element** creates a
reusable object, like a culture or species; **Edit selected** changes its name,
map color, immediate tooltip and delayed tooltip. Colors may be shared. The same objects are
also in **MAP > Definitions > Katzenartig Imperium Elements** and the geography
database. Editing one object updates every state assigned to it.

Write both tooltip texts yourself. For example, the immediate text can be
`[FROM.GetName] was part of the Schutzone Pegasien`. `[FROM.GetName]` inserts the
hovered state's localized name. Multiline text, localization tokens and game
formatting survive Save. The painter previews names and localization tokens;
other dynamic game expressions remain literal in its preview. Delayed text
appears after 650 ms in the painter.

Select an element in the left palette and left-drag to assign whole states.
Right-drag clears the assignment; **No element (erase)** is also available.
Shift-click picks an existing assignment. Undo/Redo, guarded Save, overlays,
state-name display and current-view PNG export apply as usual. Each state holds
one historical element, independent of its current owner.

Save writes native state-history assignments, element colors and both tooltip
strings. Restart HOI4 and start a new campaign to load edited state history; the
new **Katzenartig Imperium** scripted mapmode uses those assignments. Initial
definitions and territory are empty so you can author the historical extent.
Game rendering has not been exercised. Files, identifiers and checks:
`agent_configuration/memory/katzenartig_imperium/README.md`.

### Generic Portrait Groups

Open **CHARACTERS > Generic Portrait Groups**. The list follows the commented
groups in `portraits/LOK_portraits.txt`, including empty **Species_0..100** slots
and **Amphibian_Species / Roqualian_Species**. Species names label their numeric
slots automatically; Altarian is **Species_61**. Double-click a group to edit.

Choose a role/ideology/gender pool, then **Add images to pool**, **Replace selected
image**, or **Remove from this pool**. Political portraits have separate ideology
and gender pools; army, navy, operative and scientist pools have both genders.
An absent ideology/gender pool can be enabled by adding images. Enabled pools
retain at least one image. Imports fit large portraits to 156 x 210 pixels and
automatically generate 65 x 67 small portraits using the existing Ministermaker
transformation. The selected large/small pair previews beside the pool.

Replacing a sprite updates all its uses, including other roles that share it.
Removing a portrait only removes its membership in that pool. Original shared
placeholder textures are preserved; imports use separate group-owned files.
**Apply group** retains drafts; **Cancel** restores the dialog's source/image
changes. Main **Save** writes with backups; Undo/Redo includes the images.

New species automatically receive their matching reserved group. Existing art
is retained; IDs beyond the reserved range get new registrations using the
existing placeholder files. Editing Species_0 does not alter other vacant
species slots or their placeholder art.

#### Generate Batch from Stellaris

**Generate Batch from Stellaris** rebuilds Stellaris portraits from your installed
game or mods and turns them into finished generic portraits. Stellaris is only read.

1. **Stellaris species**: click a picture, or search by name at the top.
2. **Species and batches**: tick the Legacy of Kattail species, the batches
   (military, admiral, civilian, scientist, spy) and male, female or both.
3. **Portraits, Colours, Clothes, Hair, Upgrades**: tick what to keep. Clothes are
   ticked per batch and start with the matching Stellaris uniform. Stellaris has no
   spy uniform, so spies start with the plain governor clothes.
4. **Look**: zoom, position, mirror, outline, shadow and background apply to every
   portrait. Tick **Zoom, move and mirror only the portrait shown** to correct one.
   **Pose** picks another point of the idle animation. **Randomize pose** gives each
   portrait its own point; **Shuffle poses** draws new ones. Every change also redraws
   the pictures on the open tab. Looks can be saved.
5. **Review**: untick what you do not want, then **Add to portrait pools**.

Military goes to army, communism and fascism; admiral to navy; spy to operative;
civilian to every other ideology. Art without separate sexes goes to both pools.
Placeholders are replaced, other portraits stay unless **Replace all current
portraits** is ticked. **At most** limits each batch and gender to a varied
selection; one batch can add up to 2000 portraits. Everything is one Undo step and
stays a draft until the main **Save**. For mod art, record the author and
permission in `CREDITS.txt` first.

Files go to `gfx/leaders/large_portraits/generic/<group>/` and `small_portraits/generic/<group>/`
as `military_1.tga` and so on. They take over the group's placeholder sprites first, then
new numbers. **Replace all current portraits** also overwrites the group's own files that
only the replaced pools use. **Add images to pool** saves in the same folders.

**Scientists and spies get their own background** (on by default) gives those two batches
the vanilla blue and dark backgrounds, whatever Background says.

Animated glow effects are left out. `shroud1` cannot be drawn and `cyb_machine`
shows loose parts.

In **COUNTRIES > New/Edit country > Setup**, choose **Generic portrait group**.
New countries initially follow their national species until you choose a group
manually; **Use national species** restores that suggestion. Existing countries
retain their current group. **Keep existing / native default** preserves sources
outside this group catalog; **Default (remove country-specific pools)** removes
the country's explicit pools. Apply adds its tag under the chosen group and
removes its old country-specific pool, including those in other portrait files.

Unassigned group pool edits are retained in the draft-managed
`generic_portrait_groups.json` template catalog beside the painter. Once a
country uses the group, its native portrait block contains the pools the game
loads. Country tags and pool changes share the normal guarded Save workflow.
The existing special-group sprite references were corrected to their registered
names. Details, sources and validation limits:
`agent_configuration/memory/generic_portrait_groups/README.md`.

### Generated script layout

Save uses tabs for actual nesting and expands complex definitions, modifiers,
research bonuses and equipment bonuses into readable blocks. Short parameter
blocks and province lists retain compact native layouts. Only edited structured
containers are formatted; unedited neighbors keep their source layout. The
formatter checks that every token and comment is unchanged before writing.

Historical painter output has also been repaired where native Save backups prove
which containers the painter edited. Exact paths, backups, audit and validation:
`agent_configuration/memory/painter_script_formatting/README.md`.

### EaW national-spirit icons and credits

The spirit icon browser includes **Mod**, **Vanilla** and **EaW** source
checkboxes. Search includes the source and asset path; filter choices also apply
to the dropdown and are remembered until the painter restarts. EaW images have
the supplied sun badge at the lower left beside their previews. The badge is
painter-only and never becomes part of the game texture.

Put source DDS/TGA images anywhere under `assets/eaw_ideas/`, preserving folders.
Restart the painter after adding files. PSD working files and minister portraits
are excluded. Applying an EaW icon stages an exact native game-texture copy;
**Save** writes it along with the spirit and sprite definition. Original source
files stay intact. Applied icons retain their EaW attribution after reopening.

Apply also records the asset filename, its original EaW `gfx\interface\ideas`
path, the spirit ID/name and the imported texture path in
`credits/EaW Credits.txt`. This is a draft until Save; Undo and enclosing Cancel
also restore credits. Repeating the same use does not duplicate its credit.
Source images do not need to remain installed once their imported copies are
saved. Full files/validation: `agent_configuration/memory/eaw_spirit_assets/README.md`.

### Owners: Ownership and Cores/Claims

Choose **Owners** in View, or **Owner** in Paint. The left panel has
**Ownership** and **Cores/Claims** categories. **Transfer Cores** is enabled by
default: giving a state to a country adds its core and removes the previous
owner's core. Other countries' cores and every claim remain. Same-owner strokes
are no-ops, including on the four Katown exceptions. Turn it off to
change ownership without changing memberships. The same option is available in
the state editor and also governs inspector/native-source ownership changes.

In **Cores/Claims**, select any country, including one that owns no states.
Its cores are green and claims yellow; cores take color precedence when both
exist. Blue stripes show its owned states, independently of cores or claims.

| Gesture | Edit |
| --- | --- |
| Left-click/drag | Add selected country's core |
| Shift-left-click/drag | Add its claim |
| Right-click/drag | Remove its core |
| Shift-right-click/drag | Remove its claim |

Middle-drag pans. These edits retain ownership. State and strategic-region
scopes, Undo/Redo, Save, saved overlays and current-view PNG export work normally.
Countries may retain a defined capital outside their territory; the painter does
not automatically transfer that state or relocate the capital.

The initial core audit added 167 missing owner cores; SIL's demilitarized Katown
states 34/36/44/45 were preserved. Exact files/backups/validation:
`agent_configuration/memory/core_audit/README.md`.

### Flat EaW paths and importing your own spirit icons

Saved EaW textures now use `gfx/interface/ideas/eaw/<filename>`, for example
`eaw/CTL_axes.tga`, with no hash or country folders. Original EaW paths stay in
`credits/EaW Credits.txt`; only the imported destination is flattened. Reopening
an imported icon retains its EaW badge/source. Different art with an occupied
filename gets a readable `_2` suffix; identical files are reused.

Choose **Import icon…** in the national-spirit editor or icon browser to select
PNG, JPEG, DDS, TGA, BMP or WebP art. The painter fits it to a transparent 60×68
canvas while preserving aspect ratio, shows the preview and stores a DDS under
`gfx/interface/ideas/custom/`. It appears under **Mod**, and the browser enables
that source automatically. The source image stays untouched. Apply stages the
spirit; Cancel and Undo include its imported art. **Save** writes the draft with
normal conflict checks/backups. Imported custom art is reusable by other spirits.

Restart the painter after this update. Exact migration, files and validation:
`agent_configuration/memory/eaw_flat_paths/README.md`.

## Superregions

Choose **States**, then **Superregions** beside Katzenartig Imperium. Select a region and click or drag over states. Shift-click picks the displayed region. The strategic region scope paints all its states.
**Unassigned** forces the grey fallback. **Restore startup rules** removes the override so the original ownership, continent and state rules apply again.

Use **New definition** to choose a permanent lowercase ID, tooltip name and map colour. Edit a selected definition to change its name or colour without changing its ID. Keep any desired tooltip articles and colour codes in the name. Undo and Save work as for other brushes. Saved overrides apply at game startup and change the shared superregion arrays.

## Substates

Choose **Substates** in either map dropdown. The upper left selector switches between individual entities, families, types, expansion preview and scripted plans. The upper right filters by country. Blank shows all. The other selectors narrow the palette. Counts reflect the displayed scenario. The selected ID has a white outline.

- Choose **Families** to create or rename a block and set its space-separated country tags. Blank means unrestricted. Blocks span 100 IDs. Named entities start at x01 and use x00 last. IDs 1–99 are shared procedural definitions. Zero means direct administration.
- **Types** edits the shared tooltip title (including colour codes) and description. Use literal \n for line breaks. **New definition** creates a named substate. **New procedural** uses each state's own name and colour. Direct administration is grey. Use an Owners overlay for national colours or **Show country borders** in any mapmode for gold lines between different owners. Country overrides replace the family tags for one entry. Use **Edit selected** to change a definition. Retirement hides an unused ID but preserves its scripts and prevents reuse.
- Paint with left drag, clear to direct administration with right drag, sample with Shift-click. Middle-drag pans. **Restore automatic** removes overrides. One stroke is one undo step. Foreign painting requires the checkbox for restricted starting assignments. Estate IDs 100–199 stay under country scripts. Incomplete badges indicate missing generic type or colour entries.
- Choose a country and open **Expansion rules**. Pick Start, Control, Acquisition or Scripted. Order matters. Put Always last with no argument. Core takes a tag, States takes space-separated IDs, Flag and No flag take one country flag. Target zero means direct administration. To create a new federation, create a family and procedural entry, then add Always rules for Start and Acquisition.
- **Expansion** simulates taking foreign states as the selected country. Control simulates occupation. Acquisition clears the old ID and runs control rules then acquisition rules. Enter simulated country flags separated by spaces and press Enter. Click a state to inspect the result. Preview assumes starting owners control their states and does not simulate unrelated event effects.
- **Scripted** paints a future plan for the selected country, including foreign land. It does not change starting borders. The state-scoped effect `lok_painter_apply_substate_plan = yes` must be called from the relevant decision or event after transfer. Rules run first and painted states override them. Existing journal grants remain independent.

Use Apply to update drafts. Save writes them with the usual guards and backups. Editing the generated rules by hand causes a conflict on import.

## Focus Trees

The tab has two subtabs. Focus Tree Editing changes the real trees and is described first. Prototyping Trees plans changes for an agent.

Select a definition by ID and file, then Open. Locate jumps to a focus even in a stack. Use Filter to isolate a matching allow_branch block. Purple dashed outlines mark possible offsets. This view does not evaluate game triggers. The grid uses 96 by 130 pixels at 100%. Pan with the middle button, zoom with the wheel and drag empty space to select. Ctrl toggles selection. Shift-drag includes descendants, including shared joins. Escape cancels a drag.

Double-click empty space for a root, or select a focus and use New child. Select a destination and choose a source in the second toolbar. AND adds a prerequisite group, OR joins the last group, Exclusive links both sides. Edit native groups in Requirements. Normalise anchors rewrites just the open tree using the closest direct prerequisite, breaking ties to the left. Roots become absolute. Base positions are checked before staging.

Double-click a focus for title, description, duration, icon and native scripts. Existing English keys stay in their files. Check the destination for new keys. Manage effects edits ordered native statements. Insert effect opens templates. Choose a type and Load effect fields. For construction choose specific states on the map (Enter confirms, Escape cancels), or supply a native random scope and limit. For dynamic modifiers load attributes, check units and polarity and review the generated tooltip. Review manually edited scripts and tooltips together. Start and bypass preview text can be included in the visible completion tooltip.

For AI Implementation becomes plain phase-labelled comments in the focus. AI tasks finds these comments. Clear the note once handled. Apply to drafts groups the changes for undo. Save all drafts writes through the shared Painter save process including unrelated drafts. No separate tree project or task registry is used.

### Prototyping Trees

A prototype is a plan. It never changes focus trees, localisation or Painter drafts, and it has its own Save, Undo and Redo. Choose an existing tree or a saved prototype in the list and press Open. New prototype also starts a blank tree. Names are optional. Imported focuses start with "Effects unchanged". Prototypes read the saved trees on disk, not unsaved drafts from the other subtab.

- Drag a focus to move it. Hold Shift to take its descendants along. Drag empty space or use Ctrl to select several.
- Click an icon to choose art with search and previews. If nothing fits, describe the art you want.
- Click the text box to edit title, description, length and effects in plain language. Click elsewhere, Done or Ctrl+Enter keeps the text. Escape cancels. IDs of new focuses follow the title until you type one.
- Double-click or right-click empty space to add a focus.
- Right-click a focus for Add/Remove Mandatory Prereq, Optional Prereq and Mutually Exclusive, then click the other focus. Valid focuses turn green. At least one of the optional prereqs must be done. The menu also has child, duplicate, reset and remove.
- Removed focuses stay crossed out so that the plan states the removal. Restore brings them back.
- Compact shows the game's spacing with titles only. The branch list isolates one allow_branch condition.
- Notes and details holds general instructions for the agent and the ID prefix.
- Update from tree takes over changes made to the real tree since the import, keeps your edits and lists conflicts. Use it too after an agent has implemented the plan.

Export for agent saves the prototype, writes `focus_prototypes/exports/NAME.md` and copies a prompt with its path. Invalid lengths, IDs or cycles block the export. Unclear points are listed for you and in the file. After the work, `python -B agent_tools/focus_prototype.py check "NAME"` compares the real tree with the plan. Effects need reading by hand.
