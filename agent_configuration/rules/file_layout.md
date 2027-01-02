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

For compact research nodes, check the small GUI widget and the folder-specific small background sprites for available, unavailable, researched and currently researching states. In the non-NSB armor tree, missing standard sprites left a small icon on a full-width background even with force_use_small_tech_layout enabled (in-game screenshot, 2026-12-30). Special-project sprites cover a separate set of states.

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

Before removing equipment sprites, check inherited interface files and DLC for literal sprite references. In 1.17, vanilla interface/divisiondesignerview.gui uses GFX_unit_super_heavy_armor_icon_medium for both div_templ_symbol_button controls even without the unit. Keep one definition in subuniticons.gfx and verify each inherited reference still resolves.

## Unit models

When a tank role borrows its parent tank art, compare the whole pool at each tier for the default and country overrides. Cover duplicated chassis and explicitly defined equipment separately. In install_camo.py, TANK_FALLBACKS handles TD and heavy/atomic AA. Remove a role there when it gains its own art.

- Check designer pool keys against actual equipment IDs. In the 2026-12-29 startup log, 12 thermobaric variant names produced 576 unknown equipment errors. Use the duplicated *_tank_flame_chassis_1 through _4 in graphic_db and reserve *_tank_flame_equipment_* for localisation.
- Check texture basenames against the installed game as well as the mod. HOI4 1.17 reported duplicate infantry maps in different folders. Rename the mod maps and update embedded mesh and meshsettings references together. Run unit_layout.py and install_camo.py check.
- For a sound category use a compressor block as in lok_blimp_carrier_sounds.asset. The scalar master_compressor in the Riesigerkatzenpanzer asset preceded unexpected tokens on every following sound declaration in the 2026-12-29 log.

Each unit has one folder in gfx/models/units and one z_lok_<unit>.gfx and .asset in gfx/entities. Colours are texture settings on one mesh, never extra mesh files. Read agent_tools/unit_layout.md before adding, moving or renaming a model, and compare agent_tools/entity_snapshot.py before and after. Keep unpainted originals in agent_tools/model_sources.

Match transport proportions against vanilla motorized_frame_mesh before adjusting scale. Its idle vehicle bone scales to 0.7 with a 0.6 vehicle entity and a deliberately oversized 0.8 infantry entity. The mod uses 1.0 for the escort. The move clip hides infantry and restores full vehicle bone scale.
For two-handed animations, derive both hand targets from one weapon transform. Reimport the exported clip and check both grip positions in weapon space every frame, including recoil and the loop boundary.
Check shared infantry weapons on both rifle and MG idle bones. Their grip origins differ. Move muzzle and cartridge locators with the geometry. For detachable rounds, put the muzzle at the tube opening and check the reimported projectile against its impact locator in each stance. Hide it before returning it to the weapon and verify the full loop.

Overriding a vanilla .mesh or .anim path also affects every DLC mesh bound to it. Search
the install's dlc/*/gfx/entities for the animation names and compare joint counts.
So keep our models under their own names in the unit folders, and point a copy of the base game .gfx at them (unit_layout.py redirect).
Texture filenames must be unique across all model folders, even for identical files.

Run Blender in background mode with -P agent_tools/check_vehicle_models.py for registered vehicles. Check imported GLB material links through Mix nodes before flattening textures. Verify locomotive origin against the vanilla rear coupling and preserve wagon spacing.

Label naval previews using the English replacement localisation. Keep class letters, frame dimensions, rig and wake points with the destination class when moving a hull. Check destroyer (FF frigate) and light_cruiser (DD destroyer) against interface/subuniticons.gfx and the actual two-frame DDS.

Check that every unit sprite has a matching NAME_entity in the mod or the base game. Two ship classes named entities that never existed.
For ship replacements, compare the bow with front_moving_water_effect in the installed mesh. In 1.17 generic_carrier has positive Z forward and generic_destroyer has negative Z forward. Check the painted waterline at Y=0, then reimport each class with its own animation files. Check both frames of the naval combat sprite separately from research and equipment icons.

Keep vanilla aircraft component research separate and leave space for helicopter columns. Keep year rows evenly spaced with AKA labels. Keep the base game's column spacing. An UP gridbox centres its content, so an item sits at box x + half the box width + slot width times its position. Forgetting the half width reports overlaps that do not exist. Full cards start 60 left of that, compact ones on it. Use research textures for numbered tech nodes. Validate full card widths across trees and keep each path within a single grid per folder.

For aircraft engine restrictions, check inherited tier-zero slots as well as each explicit tier. Use module category IDs, not gui_category labels. Run python agent_tools/validate_aviation.py after designer changes.

When aircraft models differ by tier, check both fighter_equipment and the
airframes. Scope designer models by tier. The base game's plane pools are emptied by
install_aircraft.py, so every airframe tier needs its own row there (`check` tests it).
A new equipment archetype also needs a unit with `need` in common/units, an
equipment_designer_<archetype> window and an AI design. An AI design must name every slot and
ask for every technology it uses: edit air_ai_designs.py, never lok_planes.txt.
A technology without enable_equipments gets the 72 pixel box: give it a square icon of at most 64 pixels.
Check the tech preview entity separately from designer pools and starting variants.
For bright square artifacts inspect the exported tangent frames before removing effects.
Run python agent_tools/check_mesh_tangents.py MESH on single-surface PDX exports.
Collapsed UV islands can leave tangents parallel to normals, so the shader cannot
normalize the cross product. Blender reimport alone does not detect this.
Vehicle camouflage: avoid black patches, which stand out too much (user preference). Use a dark green near the base tone.
Threshold a separate noise field per colour. Slicing one field into bands draws contour rings around every patch.
Project UVs per side, since one projection for the whole vehicle smears the roof and front. See agent_tools/repaint_himars.py.
Use agent_tools/aircraft_paint.py and install_aircraft.py (aircraft_paint.md) for planes and helicopters.
Use agent_tools/vehicle_camo.py (vehicle_camo.md) to repaint any land vehicle or mech in every colour of its `SCHEMES` with icons.
Use agent_tools/infantry_camo.py for the Katzen, Loxian, Sobaki and generic soldiers. Roqualian infantry has no camouflage (user decision). Each species has its own pattern in the shared scheme colours.
The game swaps camouflage by itself: a texture named like the diffuse plus _desert or _snow, in the same folder, replaces it once a division is over 50% acclimatized and in that terrain. It needs no script. See vanilla common/acclimatation.txt. Use it for soldiers only. Vehicles keep their nation's colour in every climate (user decision).
Change which nations start on which vehicle colour only in `NATIONS` in agent_tools/install_camo.py, then run it with `scripts check`. It also owns every file that starts with its Generated by line.
Never use external models or art tagged NoAI by their author (user decision). Read the full tag list and description on the source page before proposing a model, and check again before importing it. Tags vary (`no_ai`, `createdwithai`), and a free licence does not make a model taken from a game (War Thunder, WARNO, KSP) the uploader's to give. agent_tools/model_scout.py searches Sketchfab and warns about all of these.
Render simplified models from behind and below with backface culling. Armour made as single sheets vanishes from behind and needs inner faces.
Vehicle icons need a full dark outline and a slight soft shadow behind them (user preference).
Leave joints, tracks, guns and lower track guards as bare metal and mark panel seams. Vehicles camouflaged all over look bland (user preference).
Attached models inherit the scale of the joint they hang on. Measure the frame animation before changing an entity scale, because the artillery frame enlarges the gun only while firing.

Check sprite fallbacks, active designer model pools and scripted starting variants.
Set model explicitly beside icon in create_equipment_variant for a required default.
When a source mesh combines a gun with running gear, verify recoil by measuring exported vertex displacement on both parts. Check wheel hubs for daylight after reducing rims.
For vehicle reductions, weld across material seams before simplifying connected parts. Delete tiny loose parts before the reduction, never after it, and keep rivets and other surface detail for the texture bake only (build_rail_units.py). When a long, very dense body still tears, measure a new closed shell around it with rays (skin in that script) instead of reducing it further. Preserve large panels and give wheel rims a separate budget. Separate tracks, tyres and hubs before camouflage passes. Inspect the reduced side profile for round wheels and unpainted running gear at render and icon size. Compare the reimported DDS render with the approved preview.
For closed armour meshes, test exported edge incidence after welding UV seams by position. Check for duplicate faces separately. A clean render alone cannot confirm closure. For floating details, check connectivity through shared positions and contacting surfaces on the reimported mesh during recoil and movement as well as at rest.
Check the transition from any idle frame to attack start for mismatched turret poses.
Generic entities can be shared across equipment classes. Keep third-party credits,
licences and changes with the distributed models. Reimport meshes and animations
in background Blender to check bone weights, locator names, motion and texture paths.
When turning a static grip into an animated assembly, include the small claw hinge meshes with the moving weapon. Check their relative transforms during recoil. For a walking preview with root travel, check planted foot positions in world space before converting to in-place game motion.
For single-clip Blender 4.3 GLB previews with multiple animated objects, use ACTIVE_ACTIONS and verify one clip on reimport. SCENE can split the attack by object.
With Blender 4.3 and io_pdx_mesh, use join_materials=False on multi-material imports
to avoid the obsolete object.join context override.

For organic models, mirror a tilted sculpted head about its own fitted symmetry plane and move it rigidly. Bending it with the neck makes it lopsided.
An effect that flies away from the unit (such as a fireball) must shrink to nothing and return to the body before its clip ends, or the game visibly drags it back when the state restarts. paluush_infantry.py asserts this.
Vanilla infantry map attack to a charge, defend to a standing shot, support_attack to a crouched shot and training to drills such as pushups. Give custom infantry separate attack, defend and training clips.
Check carried gear from behind and above, not only from the front. A shield can look strapped on while hanging clear of the arm.
Render every soldier from about 48 degrees above as well, close to the game camera. Hats and helmets that look fine from the front can hide the whole face.
In Blender, import a second skinned PDX model before creating another skeleton, or io_pdx_mesh fails with a missing vertex group. Hide its collision box.
Before modelling a species from its portraits, enlarge them 4 times without smoothing. Tell skin from uniform (on Puffians the grey part is a natural collar of skin over the white stalk, the gold band belongs to the coat) before shaping either.
When a portrait cuts off the limbs, use full-body references to trace each limb to its attachment before rigging. Keep alternative limb layouts selectable until the user chooses one. For a claw grip, position both jaws relative to the weapon and check contact at the grip and handguard in close-up and from above.
Preview soldiers only beside what the game shows them with: motorized, mechanized, artillery and anti-air (`motorized_frame_mesh`, `frame_artillery_mesh`), at the frame's own places and sizes and with the attached weapons. Anti-tank is the soldier alone with the RPG-7, or the railgun at level 4. Tanks and cars show no soldier.
When joining game meshes for a new atlas, reset UV layers and select every face before Smart UV Project. Check UV coverage before baking. Keep source maps in a separate directory from previews because case-only filename differences collide on Windows.

For attachment previews, sample the actual frame clip and child idle clip. Apply the full locator matrix including scale before the child entity scale (motorized idle 0.7 times 0.6). Show unmodified placement separately from any proposed soldier offset. Check visually even when triangles clear, since a vehicle can sit between the legs. See kronk_attachments.py.
When a sculpted hand loses its weapon, curl the fingers closed around the old shaft axis. A filler shape in the palm reads as a ball.
Two-sided effect ribbons need separate vertices for each side. Shared ones cancel their normals and fail the tangent check.
For a patterned shell with a different lining material, check face winding before applying Solidify. An inverted outer surface shows the lining instead of the pattern. Inspect the rim and top in the render.
For portable Blender previews, pack required textures explicitly even when Image.has_data is false. Reopen the saved file and check packed_file on each required image. Blender 4.3 skipped the M16 diffuse when filtered by has_data in the Kronk study.
Do not start several Blender processes with io_pdx_mesh at once. They race on its settings file.
Particle position offsets are turned a quarter round from velocity: z moves an effect sideways, not ahead. Put effects on a locator at the right place instead. Flat ground effects inside a unit mesh enlarge its hitbox.

PdxMeshAdvanced reads glow from the blue channel of the normal map, and only at night. Keep blue at 0 except on glowing parts, or the whole model lights up. By day use additive particles and lights in entity state events, placed on exported locators.
agent_tools/paluush_infantry.py is the template for rigged infantry with leg and arm IK and a waving scarf.
The default human soldier is western_european_infantry.mesh, used by every country because all share western_european_gfx. gfx/entities/infantry.gfx points it at infantry_human/lok_generic_infantry.mesh, which wears a mask and uses lok_generic_infantry_diffuse, installed by agent_tools/install_camo.py. Solakean nations use the unmasked lok_solakean_infantry. Its entities use scale 1.0 like the species soldiers, whose meshes are the same height. Keep infantry, anti-tank, artillery crew and transport escort scales equal. Infantry normal maps store +X in red and green and up in alpha. The left third of that texture belongs to a vanilla gun.
For infantry previews, inspect imported helper meshes such as western_european_infantry pCube1. Hide confirmed bounding boxes only in the render and check that the posed soldier remains visible from both sides.
Check reimported recoil weights by spatial bounds. A single weight per vertex can still assign front hull parts to the gun if selection uses only distance along the vehicle.
For imported skinned models, inspect evaluated pose bounds by bone before scaling. Distorted cable weights can extend far beyond the vehicle and skew its apparent size.
Check the entire walker as one connected assembly after simplification. Checking only isolated small pieces misses detached limbs that are internally connected.

A soldier's `attack` state is an advance while firing and `defend` is firing while standing still. `training` needs its own exercise clip. Judge a soldier from the game's camera, 35 to 50 degrees above, turned both ways: a wide hat or helmet hides the face unless the head and hat lean back. A soldier with its own skeleton cannot wear the power armor: list it in `NO_ARMOR` in install_camo.py, and those levels show the plain soldier with the coilgun.

For fitted infantry, set the tag in `SPECIES` in agent_tools/install_camo.py and remove it from any earlier soldier list. Rebuild camouflage entities, then run `python agent_tools/install_power_armor.py entities` and `python agent_tools/install_camo.py check`. Keep the transport-specific poses for giants on both regular and early power transports. Their feet can intersect vehicles in a normal idle pose. Test the exported poses with the animated frame's socket scale, position and rotation.
agent_tools/species_infantry.py repairs the fitted species soldiers and makes the weights and clips of the giants (Vasmar, Nekeox). Run it with `build` after changing their meshes and with `check` before finishing.
A rig exported while its objects stood aside (a render sheet) keeps that offset in its bind pose, and the model flies apart in game. Compare the bind matrices with a working soldier on the same clips, and skin the exported mesh with the exported clip: a render of the rest pose hides it.
The game adds Skinned and Shadow to a mesh's shader name, so never end the name in the mesh with them. PdxMeshAdvancedSkinnedAlphaTest cannot be used. Leaves use PdxMeshLokFoliage and glass uses PdxMeshLokGlass, both from agent_tools/build_flood_water.py. The game's PdxMeshAlphaBlend is opaque: its blend state has BlendEnable = no. Put see-through parts last in the mesh.
Use fleet_normal.dds as the flat normal map. lok_flat_normal.dds has full blue, which glows at night.
In .anim files keep the sign of each quaternion the same from frame to frame, or limbs can snap. A bone has one size for all axes, so a limb stretched along its length in Blender comes out wrong. Vanilla retreat clips face forward like the others.

Country infantry models need `TAG_infantry_1_entity` to `_3_` and also `TAG_infantry_entity`, which infantry_equipment_0 (visual_level 0) uses. Without them the human model appears. Katzen tags are in gfx/entities/z_lok_units_infantry.asset.

When replacing a generic unit mesh, compare mesh scale times entity scale on both the custom and fallback paths. Recheck the vanilla tanks.gfx override after game updates.

Only number icons for multi-tier chassis. Reuse the gold I-IV artwork from mechanized_equipment_1.dds through _4.dds (144x56, crop x=109..143 and y=34..55). Preserve alpha and size, check clearance against the bare profile and compare research and production markers pixel for pixel. For towed weapons, measure the posed frame locators and both entity scales before positioning the gun, then verify the assembled gun and crew from both sides.
Check equipment art at actual production size with all tier markers. Audit research, numbered chassis and archetype sprites separately from designer pools and explicit variant icons. Preserve original canvas, placement and alpha when recolouring bare chassis. Check tier-zero derived variant names separately from chassis names. Scale vehicle renders uniformly to fit the icon, then pad transparently. Never force both dimensions to meet a size target.

The tank designer role icon has three sources: GFX_<role> (role_icons/), GFX_<role>_texticon and one frame of land_equipment_role_icons.dds (10 frames of 36x35). Replace all three. Mechs use the engine role "rocket", frame 4.

Size of tank designer component icons (user rule, measured on the game's 115 icons). Copy the canvas of the game's icon for the same slot, never a larger one:
- 56x42 by default: turrets, guns, suspensions, armor, engines, specials. Drawing centred at (28, 21), up to 54 wide, 32 to 36 tall, never above 40. Tall narrow things such as legs stay within 36 tall and leave the sides empty.
- 76x42 only for variants with a gold numeral or badge at the left. Drawing centred near x=41, up to 64x40.
- 70x43 only for landcruiser parts (lc_*) and the two projectors (tank_module_flamethrower, _2), up to 66x41 with the badge and numeral.
The outline counts towards the size, the soft shadow does not. Run module_icons.py --check after adding one.
- Ship components keep the size of the icon they replace (mostly 76x42, reactors 70x43). Each has its own gfx name, lok_<module>, because the base game shares icons between components. Use ship_icons.py --install. A drawing in detailed_icons.py wins over the one of the same name in ship_icons.py or component_icons.py. Downloaded models enter through icon_models.py and need a CREDITS.txt line once an icon uses them. Judge a model at real icon size: thin rods and dense clusters turn to clutter, so thicken, trim or keep the plain drawing. After changing a component icon run category_icons.py --install too.
- Designer category icons are found by name (GFX_SMI_<category>, GFX_EMI_<category>), categories have no gfx line. A new category needs that sprite. Redraw them with category_icons.py --install. When a base game sprite must change, replace its texture at the same path first, and only add a second definition where several sprites share the picture.
- The ship designer shows one view per ship (user decision): from above with the bow to the right, submarines from the side. The windows are generated by ship_blueprints.py; rerun it with --install after changing a hull's slots or a ship model.
- Plane components have no gfx line. The game looks for GFX_EMI_<module> first, and a gfx line only when that is missing. Base game components share textures, so plane_icons.py --install points the sprites at our own lok_<module>.dds in the mod's copy of interface/plane_modules_icons.gfx. Never edit that copy by hand.
- Building icons are one strip (GFX_buildings_strip, one 46x46 frame for each icon_frame). Never edit it by hand: change a drawing or the FRAMES table in building_icons.py and run it with install, then match noOfFrames in countrystateview.gfx. Style: flat orange silhouettes like the base game, one or two accent colours, details cut out. Every power plant carries the shared bolt() in the bottom right corner (user decision).
- Landmark icons (special_icon) are 64x32 with two 32x32 frames, intact then ruined: one flat silhouette, one orange gradient over its full height. Draw them in wonder_icons.py.
- Put related elements of a mod window in a named containerWindowType (`clipping = no`) with positions inside it from 0, so the user moves the group with one number. Scripted GUI names stay the same inside groups.
- Show industrial capacity with £civ_factory_output, not the letters IC. Row and card backgrounds use GFX_tiled_window_1b_border.
- Bridge icons show the two states with the same suspension viaduct between them, never ladder-like rails. Bridges running north to south keep their direction and only pivot slightly (crossing_icons.py).
- Window frames must have the same width on every side (user rule). The mod's tiled_window_2b_border.dds fixes the base game's thick right and bottom edges. Measure a border texture before using it for a new screen.
- MIO companies: a country gets a template when its tag is in that template's allowed block in 00_generic_organization.txt. The engine shows the loc key TAG_<template token> if it exists, so a renamed company needs one line in global/LOK_mio_l_english.yml and no copied template. Before opening an unused template, check its trait names have loc: the base game no longer has all of them.
- MIO windows find their equipment icons by name, GFX_military_industrial_organization_<category or archetype> and GFX_mio_cat_eq_<group>, 48x48. Green is land, red is air, blue is sea. Draw them with mio_icons.py. A new archetype in an MIO needs that sprite, or it shows none.
- The tree icon of a component technology shows one component it unlocks, with that component's numeral. Tank armour and engine upgrades use one component each and differ by numeral only (user decision). Rerun tech_icons.py --install after changing a component's drawing, and add new component technologies to its TECHS table.
- The air designer shows a side profile with the nose to the right. plane_blueprints.py generates the windows; rerun it with --install after changing an airframe's slots or an aircraft model.

Match the dark silhouette outline across finished vehicle and walker icons, including artillery, anti-air and landcruisers. Exclude tier numerals from the outline mask and compare at 144 x 56.
For animated projectiles, key the hidden scale at impact before returning to the launcher. Inspect the exported clip at the transition to catch visible reverse travel.
Both bridge_railway meshes share the same three DDS files. Preserve the vanilla shape names and longitudinal endpoints. Align the rails near Y=0.047 in PDX coordinates, measured at the centre of the track rather than the top of the original truss.
For hangar_flight replacements, remove the aircraft shadows baked into the runway when moving the planes. The vanilla UVs extend past U=1, so wrap each island before packing an atlas. Preserve both seven-frame mapicon_building_airbase strips at 189x30 and 309x47.
City models, ground tiles and map/cities.txt come from agent_tools/install_city_styles.py (mechanics/city_styles.md). City ground is atlas tiles 10, 13 and 14, tinted at 75% by colormap_rgb_cityemissivemask_a.dds. Preview any terrain tile through that overlay, since it shifts every colour. Add new city meshes under new names and point map/cities.txt to them: particle_entities.asset reuses vanilla french_city_4_02. Night glow uses the diffuse colour, so paint lit windows warm. Keep foundations shallow (about 0.06), since walls stretch one atlas cell and deep ones bury the windows.
Pillow before 11.2 ignores pixel_format when saving DDS and writes uncompressed data. Use dxt5() from install_city_styles.py for real DXT5, and check the file size.

New ground units need GFX_unit_<id>_icon_medium, _icon_medium_white and _icon_small. Support companies can omit _white. New air units need _icon_small, and combat aircraft also need GFX_navalcombat_air_icon_<equipment> and GFX_navalcombat_air_small_icon_<equipment>. Run python agent_tools/validate_unit_icons.py.

Ship silhouettes use GFX_unit_<equipment>_icon_medium (two frames). Their file numerals match the equipment ID and the technology icon, so destroyer_2 (Improved Frigate) uses destroyer_II.dds. Ship tiers are named Kaisertech, Improved, Advanced and Nextgen, and version_name in history/units must match LOK_starting_ship_variants.txt. Map counters use GFX_unit_<unit sprite>_icon_medium_white and _black. Keep hull codes matched to the displayed class name in silhouettes, counters, text icons and fleet icons.
Rerun git status on the exact target files immediately before overwriting binary assets. Another agent may have changed them since the preview, and uncommitted binaries cannot be restored.
For vehicle replacements target equipment unlocks and preserve standalone upgrade icons. Check the technology ID separately from its equipment ID and map sprite. For 3D research previews inspect DLC entity names in the installed archives, including country overrides.

## Map building textures

For PdxMeshAdvancedSnow put the night emission mask in normal-map blue.
Keep it black on unlit ruins. The installed gfx/FX/pdxmesh.shader uses
this channel to blend toward diffuse colour at night (lines 473-475, 555-560).

For production icons with centerposition enabled, use asymmetric transparent padding for vertical alignment and check the outline and antenna clear every edge.

## Infantry combat animation

Run python agent_tools/infantry_fire.py after regenerating infantry assets and use --check to verify them. install_camo.unit_entities runs it automatically. Match the parent clip to the exact projectile sample rate, including fractional rates. Run agent_tools/check_rpg_run.py in background Blender to check the exported hand transforms. For attached launchers, include the hand transform and entity scale when measuring the impact locator. For independently timed weapons, put muzzle events on the recoil clip using hand-parented locators and silent weapon entities to prevent duplicate bursts.
