# Module map

All paths are in `painter_data/`. "Writes" lists the mod files a store edits, through drafts unless
marked otherwise. The constants are at the top of each module, so grep there for the exact current
values.

## Core

| Module | Role |
|---|---|
| `painter.py` | Entry point (`main`), the main window `Painter` (tabs, map canvas, brushes, `pick`, `save`, `_sync`), map definition dialogs, and the app icon. About 1,900 lines: grep it, don't read it whole. |
| `model.py` | Clausewitz tokenizer and parser (`parse`, `Node`, `value`, `scalar`, `child`, `walk`, `read_text`); `Documents` (drafts); `World` (loaded mod: states, provinces, regions, loc, map images, owner and core painting); `Emblems` (flag symbols from the EU4 painter and Stellaris installs); `default_paths()` (game and tool install paths). |
| `source_io.py` | `encode_source` (keeps BOM and newlines), `atomic_bytes`, `write_changes` (backup, guard, rollback). |
| `script_format.py` | Formatter applied on Save to edited script blocks only (`format_changes`, `script_path`). Files in `OWN_LAYOUT` (`interface/LOK_named_leader_portraits.gfx`) are skipped because their store lays them out. |
| `select_ui.py` | `Choice`, `ChoiceIndex`, `ChoiceBox` (searchable code-plus-label picker), text colour pickers, `TraitChoices`. |
| `map_render.py` | `MapConfig` (view settings) and `MapRenderer` (compositing, names, numbers, railways). |

## Feature stores and their UI

| Store (model) | UI | Writes |
|---|---|---|
| `CharacterStore` (`character_model.py`) | `character_ui.py` (`CharacterWorkspace`, character, role and portrait dialogs, `DraftDialog` base) | `common/characters/`, `localisation/english/national_attributes/LOK_characters_l_english.yml`, `interface/LOK_named_leader_portraits.gfx`, portrait DDS files, `painter_data/characters_painter_data.json` |
| `TraitStore` (`trait_model.py`, created lazily by `CharacterStore.trait_store`) | `trait_ui.py` | trait files, `localisation/english/national_attributes/LOK_character_traits_l_english.yml` |
| `GenericPortraitStore` (`generic_portrait_model.py`) | `generic_portrait_ui.py` | `portraits/LOK_portraits.txt`, generic portrait GFX, `painter_data/generic_portrait_groups.json` |
| `stellaris_batch_model.py` (looks, variants, `add_portraits`), `stellaris_portraits.py` (read-only Stellaris catalogue and renderer) | `stellaris_batch_ui.py` | Same files through `GenericPortraitStore`, `gfx/leaders/{large,small}_portraits/generic/<group>/`; looks in `painter_data/stellaris_looks.json` (written at once) |
| `CountryStore` (`country_model.py`) | `country_ui.py` (`CountryWorkspace`, country, leader, spirit and icon dialogs), `flag_designer.py` | `history/countries/`, `common/countries/`, country tags, `national_attributes/LOK_countries_l_english.yml`, `common/ideas/lok_misc_ideas.txt`, `global/LOK_ideas_l_english.yml or countries/TAG_l_english.yml`, `interface/LOK_idea_icons.gfx`, flag TGAs, `gfx/interface/ideas/eaw|custom/` |
| `DiplomacyStore` (`diplomacy_model.py`) | `diplomacy_ui.py` | starting diplomacy in country history |
| `LandOobStore` (`land_oob_model.py`) | `land_oob_ui.py` | `history/units/` OOB files, `common/units/` names |
| `MapCatalogStore` and `Setup` (`demographics.py`) | `MapDefinitions` in `painter.py` | cultures, species, wonders, and the demographic blocks in `history/states/` |
| `GeographyStore` (`geography_model.py`) | `geography_ui.py` | state and region fields, VPs, `state_names_l_english.yml`, `strategic_region_names_l_english.yml`, `victory_points_l_english.yml`, state categories |
| `StateNames` (`state_names_model.py`) | `state_names_ui.py` (`LocalizedNamesPanel`, `NameListsDialog`) | `localisation/english/geography/<folder>/LOK_<folder>_{state_names,victory_points}_l_english.yml`, the generated `common/scripted_effects/LOK_rename_state_effects.txt`, `painter_data/state_name_lists.json` |
| `StateBoundaryStore` (`state_boundary_model.py`), `StatePositions` (`state_positions.py`) | `state_boundary_ui.py` | state membership, new states, `map/buildings.txt` placements |
| `RailwayStore` (`railway_model.py`) | in `painter.py` | `map/railways.txt`, supply nodes |
| `ImperiumStore` (`imperium_model.py`) | `imperium_ui.py` | Katzenartig Imperium map mode, scripted loc and loc files |
| Focus Icon Generator (`focus_icon_model.py`: `Renderer`, `Composition`, `FlagTemplate`, `transform_layer`, `assign_icon`; `layer_art.py`: fonts, text and freedraw layers) | `focus_icon_ui.py` (`GfxWorkspace`, `FocusIconGenerator`, `BespokeDialog`, `PortraitTargetDialog`; the Portrait type hands its image to `character_ui.PortraitDialog`, so portraits are written by `CharacterStore.edit_portrait`) | DDS files in `gfx/interface/goals/` and related folders, `interface/LOK_focus_icons.gfx` and the other sprite files per icon type, and the `icon =`/`picture =` lines of the assigned focus, idea or decision (technology icons are applied by sprite name `GFX_<tech>_medium`, `interface/LOK_technology_icons.gfx`). Image libraries are the folders of `focus_icon_library/` (`library_kinds`). Written immediately into `painter_data/` (not the mod): `generated_icons/`, `focus_icon_setups/`, `saved_shapes/`, `focus_icon_library/` |

## Painter-owned data in `painter_data/`

| Path | What |
|---|---|
| `assets/` | UI images (`painter_icon.*`, `eaw_sun.png`, `ministermaker_border.png`) and the EaW spirit-icon library (`eaw_ideas/`). |
| `credits/` | Attribution for imported art. |
| `flag_templates/<name>/template.json` and images | Flag shapes for the icon generator (imported with `psd_import.py`). |
| `focus_icon_assets/`, `focus_icon_library/`, `focus_icon_setups/`, `saved_shapes/`, `generated_shapes/`, `generated_icons/` | Icon generator inputs and outputs. |
| `characters_painter_data.json`, `generic_portrait_groups.json`, `state_name_lists.json` | Editor registries. They are read and written as drafts like mod files, so Save backs them up. |
| `migration_patch/`, `verification/` | Historical one-off migration evidence. Read-only. |
| `backups/` | One folder per Save or tool run. Git-ignored. |

## Scripts that are not part of the app

| Script | Use |
|---|---|
| `benchmark_painter.py`, `benchmark_characters.py` | Timing on real data with in-memory edits only. |
| `verify_real.py`, `verify_characters.py` | Read-only checks against the real mod. |
| `migrate_state_setup.py`, `refactor_characters.py`, `install.py` | Historical one-off migrations and installer. Don't rerun them without the user. |
| `psd_import.py` | Imports PSD layers as flag templates. |
| `make_shortcut.py` | Rebuilds `../Legacy of Kattail Painter.lnk`. |

Tools in the mod's `agent_tools/` folder import painter modules with
`sys.path.insert(0, str(ROOT / 'legacy_of_kattail_painter/painter_data'))`. Examples are
`validate_startup.py`, `country_overview.py` and `generate_invasion_focus_icons.py`.

## Superregions

`superregions.py` reads the startup rules in LOK_on_actions.txt and owns only the delimited Painter override block. Preserve array order and remove duplicate memberships before adding the selected state. Definitions span LOK_superregion_map_mode.txt, GetSuperregionName in LOK_scripted_localisation.txt and LOK_map_mode_l_english.yml. Test parsers after a formatted Save and fresh reload, since inserted branches can change indentation.

### Substates

substate_ui.Controls drives substates.py. The catalogue reads the map-mode localisation, scripted text, map colours and LOK_on_actions arrays. Edits splice those files through grouped Documents drafts. LOK_painter_substates.txt contains the rule records, reservations and overrides plus generated effects. Keep it in script_format.OWN_LAYOUT so formatter changes cannot break the round-trip guard. Apply control after owner cleanup and check journal IDs when changing country rules. Estate IDs are external.

Keep owner colours in the Owners layer. Substates uses neutral direct administration and raw procedural state colours. Invalidate country boundary masks on draft revisions including undo and redo.

For map colour channels, write RGB / 255 with three decimal places on both create and edit. Six-place Laurnaise entries appeared white in game. Three places preserve every 8-bit channel on readback.

### Focus Trees

focus_tree_model.py resolves native focus_tree blocks by file and ordinal. focus_tree_ui.py stages edits in Documents and routes localisation through CountryStore.set_loc. Keep AI instructions as comments within the focus. Preserve script key spelling and case-fold structural keys for lookup (UMR uses Focus, ID, X and Y). Test position conversion against the entire definition after reparse. Keep placement anchors independent of logical edges. Test against a multi-tree fixture and verify the untouched sibling after formatting.

### Focus tree prototypes

focus_prototype_model.py (no Tk) holds Prototype: import, links, undo, update_from, script_positions, problems, export and compare. focus_prototype_ui.py is the canvas. Both read trees and localisation from disk, because the export is for an agent that sees the disk, and must never write through Documents. JSON plans live in painter_data/focus_prototypes and exports in its exports folder, written at once. Links use internal keys ("+1" for planned focuses), so resolve names with Prototype.id. Links to removed focuses are kept for Restore, so use Prototype.effective for the result. agent_tools/focus_prototype.py imports the model.
