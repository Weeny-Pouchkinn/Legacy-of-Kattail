# Country files and sprite destinations

Use python agent_tools/lok.py paths TAG and python agent_tools/lok.py sprites TYPE.
The shared code is legacy_of_kattail_painter/painter_data/file_layout.py.
The registry is agent_configuration/file_layout.json. Review new exceptions explicitly.

## English localisation

Keep the registered root-level vanilla overrides at their exact paths with only
the language header and comments. Moving the original files without leaving
these overrides reloaded 13,256 duplicate keys in the 2026-12-20 game log.
Keep actual keys in the organised subfolders. When removing comment markers,
remove the entire obsolete comment or retain a leading # on the remaining text.

- countries/TAG_l_english.yml holds country content, including events, decisions,
  focuses, tooltips and spirits. CKG is a shared project. Reuse an existing topic
  section or use a short topic heading in the form # === Estates ===.
- national_attributes/LOK_countries_l_english.yml holds normal, cosmetic and
  ideology-specific names, including DEF and ADJ. Alphabetise by the actual key.
  PURRSIA sorts under P. Trace the recipient when recording ownership. TAI
  applies PURRSIA to FRA in common/national_focus/TAI.txt, lines 397-400.
- national_attributes/LOK_parties_l_english.yml holds party names and long names.
- national_attributes/LOK_characters_l_english.yml holds character names and bios.
- national_attributes/LOK_character_traits_l_english.yml holds character traits.
  Keep existing shared traits in global/LOK_traits_l_english.yml and ideology
  definitions in global/LOK_ideologies_l_english.yml.
- Use global/LOK_mechanic_l_english.yml for shared systems. Keep geography,
  misc_and_generated and replace separate. The machine namelist and KHC registry
  belong in misc_and_generated. Use the KHC generator for registry changes.
- Painter owns geography/<folder>/LOK_<folder>_{state_names,victory_points}_l_english.yml.
  Use StateNames.sync() to create default copies after map edits. The stable paths
  come from file_layout.name_paths. Keep list suffixes and effect IDs unchanged.
  Only actual differences trigger renames. Verify a second sync produces no drafts.
  Preserve replace precedence. Never create a feature-specific country file.
- Indent localisation keys and headers by one space. Remove obsolete regional or
  status banners from national attributes. Preserve disabled keys and author notes.
- For obsolete character localisation, check active character definitions and
  script references first. A matching texture filename alone does not use a name key.
- Keep one # TAG - Country Name heading per contiguous country group and sort
  keys case-insensitively within sections. Keep comments with the entry they
  describe. Use the neutral name, falling back to the registry for unnamed tags.

## Characters and interface

- Painter writes common/characters/TAG.txt. The permanent home is independent
  of later recruitment. Unowned definitions can use LOK_shared.txt. Keep one
  characters wrapper, a country header and alphabetical character IDs.
- For scripted mapmode icons, draw the one-pixel gold frame inside the selected
  texture only. Verify all four edges and preserve the working sprite aliases.
- Use the sprite registry by asset type. Decision categories and decisions
  have separate destinations. Keep names and texture references intact.
  Sort by country then sprite ID. Portrait pairs retain their dedicated formatter.
  Species portraits keep native species sections and a sorted custom upload section.
- Keep UI layout order, native overrides and deliberately ordered files intact.
  Use LOK_feature.gui and LOK_feature.gfx for custom screens and their private art.
  Never sort fields inside definitions. Update the responsible generator for
  generated output. Archive obsolete content outside the runtime folders.
- Run python agent_tools/validate_file_layout.py and python agent_tools/check.py.
  Painter applies the same ordering before a guarded Save. Validate moves by
  comparing multisets of complete localisation lines and parsed definitions.

## Unit models
For two-handed animations, derive both hand targets from one weapon transform. Reimport the exported clip and check both grip positions in weapon space every frame, including recoil and the loop boundary.
Check shared infantry weapons on both rifle and MG idle bones. Their grip origins differ. Move muzzle and cartridge locators with the geometry.

Overriding a vanilla .mesh or .anim path also affects every DLC mesh bound to it. Search
the install's dlc/*/gfx/entities for the animation names and compare joint counts.
gfx/entities/BBA_meshes_tanks.gfx points the ETH and SWI tanks at the generic meshes for this
reason. Texture filenames must be unique across all model folders, even for identical files.

Run Blender in background mode with -P agent_tools/check_vehicle_models.py for registered vehicles. Check imported GLB material links through Mix nodes before flattening textures. Verify locomotive origin against the vanilla rear coupling and preserve wagon spacing.

When aircraft models differ by tier, check both fighter_equipment and land/carrier
airframes. Scope designer models by tier and keep shared icon pools intact.
Check the tech preview entity separately from designer pools and starting variants.
For bright square artifacts inspect the exported tangent frames before removing effects.
Run python agent_tools/check_mesh_tangents.py MESH on single-surface PDX exports.
Collapsed UV islands can leave tangents parallel to normals, so the shader cannot
normalize the cross product. Blender reimport alone does not detect this.

Check sprite fallbacks, active designer model pools and scripted starting variants.
Set model explicitly beside icon in create_equipment_variant for a required default.
When a source mesh combines a gun with running gear, verify recoil by measuring exported vertex displacement on both parts. Check wheel hubs for daylight after reducing rims.
For vehicle reductions, weld across material seams before simplifying connected parts. Preserve large panels and give wheel rims a separate budget. Compare the reimported DDS render with the approved preview.
For closed armour meshes, test exported edge incidence after welding UV seams by position. Check for duplicate faces separately. A clean render alone cannot confirm closure. For floating details, check connectivity through shared positions and contacting surfaces on the reimported mesh during recoil and movement as well as at rest.
Check the transition from any idle frame to attack start for mismatched turret poses.
Generic entities can be shared across equipment classes. Keep third-party credits,
licences and changes with the distributed models. Reimport meshes and animations
in background Blender to check bone weights, locator names, motion and texture paths.
For single-clip Blender 4.3 GLB previews with multiple animated objects, use ACTIVE_ACTIONS and verify one clip on reimport. SCENE can split the attack by object.
With Blender 4.3 and io_pdx_mesh, use join_materials=False on multi-material imports
to avoid the obsolete object.join context override.
Check reimported recoil weights by spatial bounds. A single weight per vertex can still assign front hull parts to the gun if selection uses only distance along the vehicle.
For imported skinned models, inspect evaluated pose bounds by bone before scaling. Distorted cable weights can extend far beyond the vehicle and skew its apparent size.
Check the entire walker as one connected assembly after simplification. Checking only isolated small pieces misses detached limbs that are internally connected.

Country infantry models need `TAG_infantry_1_entity` to `_3_` and also `TAG_infantry_entity`, which infantry_equipment_0 (visual_level 0) uses. Without them the human model appears. Katzen tags are in gfx/entities/z_lok_units_infantry.asset.

When replacing a generic unit mesh, compare mesh scale times entity scale on both the custom and fallback paths. Recheck the vanilla tanks.gfx override after game updates.

Check equipment art at actual production size with all tier markers. Audit research, numbered chassis and archetype sprites separately from designer pools and explicit variant icons. Preserve original canvas, placement and alpha when recolouring bare chassis. Check tier-zero derived variant names separately from chassis names. Scale vehicle renders uniformly to fit the icon, then pad transparently. Never force both dimensions to meet a size target.

The tank designer role icon has three sources: GFX_<role> (role_icons/), GFX_<role>_texticon and one frame of land_equipment_role_icons.dds (10 frames of 36x35). Replace all three. Mechs use the engine role "rocket", frame 4.
