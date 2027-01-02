# vehicle_camo.py

Paints land vehicles and mechs in every scheme, then renders previews and matching icons.
It only reads the installed models and icons. Results go to agent_tools/output/vehicle_camo.

| Stage | Does | Rerun after |
| --- | --- | --- |
| prepare | Unwraps each model, bakes shading, transfers the old texture, writes a new mesh | Changing a source model, its texture or a `paint` rule |
| paint | Paints each scheme | Editing `SCHEMES` or `PATCHES_PER_LENGTH` |
| render | Renders the previews and icon views in Blender | paint |
| sheet | Builds the proposal sheets and icons | render |
| export | Writes meshes, DXT1 textures and icons to `--dest` | Approving a look |

The export step uses `vehicle_armour.py` (Shapely 2.1+, GEOS 3.10+) for light_tank, medium_spg and em_spg.
Run on the unmodified bake cache only. Keep topology changes after painting and variant assembly, since both use original face or component indices.
For z-fighting, check overlapping surface area from above and oblique views on the exported meshes. Duplicate triangle checks miss partial overlaps between different triangulations. Check the silhouette and never cut against another animated bone.

Limit any stage with `--only NAME`, and paint and render with `--schemes NAME`. Add a scheme by adding a line to `SCHEMES`, and a vehicle by adding one to `VEHICLES`.

Looks in `PROPOSALS` are only painted when named, such as `paint render sheet --only light_tank --schemes zebra zebra_muted`, and get their own sheet. export and the installers skip them. To approve one, move it to `SCHEMES`, then paint and render it, give it nations in `NATIONS` in install_camo.py and follow "Adding a colour" below.

- `stripes` paints zebra stripes: along the hull on vehicles, as finer rings around the limbs on mechs.
- `dazzle` paints ship dazzle: straight dark bands that kink at every panel. `DAZZLE_BANDS` sets how fine they are.
- `lamps` turns bare grey metal into an evenly glowing light without streaks (user decision). Brightness and the glow on the paint beside it are measured on the model, so texture seams do not show.
- Tyres, wheels and tracks never glow (user decision). `running_gear` finds them by shape, so look at every new vehicle.
- Missiles keep their metal and get at most two thin rings (user decision). List a new vehicle's missiles in `MISSILES`.
- The mask is saved as NAME_SCHEME_glow.png. export writes it into the blue channel of a flat normal map, which the game lights up at night. The sheet adds a night view.

- Use `camo_parts` when a vehicle needs bare metal. Run vehicle_parts.py NAME for a numbered drawing of its parts. A function in `FINISH` can add finer rules, such as the landcruiser's bare lower skirts and panel joints.
- `seams` draws dark lines on hard edges. Plain schemes depend on it to stay readable.
- Export does not register anything. install_camo.py installs and registers every approved look.
- Use new file names when installing, because the current models are the source.
- Patterns outside `FULL_SIZE` are saved at 1024 instead of 2048, a quarter of the file (user decision).
- rail_camo.py adds the rail models to `VEHICLES` only while it runs, because install_camo.py installs everything listed there. Do the same for any other prototype. It has its own `install`, which reads NATIONS: run it too after editing that table.
- Needs Blender 4.3 with io_pdx_mesh, ImageMagick and the game files (HOI4_ROOT, BLENDER). Run one copy at a time.
- The cache in agent_tools/cache/vehicle_camo takes over 1 GB and can be deleted. prepare rebuilds it.

## install_camo.py

Installs the approved vehicles, soldiers, icons and designer drawings. Run it after painting anything new. `scripts check` only rewrites the text files, for example after moving a nation in `NATIONS`.

- `assets` writes models, textures, icons and drawings. `scripts` writes the generated files and the marked parts of the unit entity files (unit_layout.md). Each vehicle has one mesh, and its colours are texture settings. `check` follows every name from icon or entity to its file.
- Every nation can pick every colour for icons and models in the tank designer. `NATIONS` only sets which one comes first. Unlisted nations get woodland.
- Vehicles keep their nation's colour in every climate, so each nation has its own look (user decision). Only soldiers switch. Never put a `_desert` or `_snow` texture beside a vehicle's texture, because the game would swap it in.
- The game prefers TAG_ entities over a plain model name. Designer lists therefore use NAME_woodland_entity, or picking woodland would give the nation's own colour.
- `scripts` also rewrites the vehicle and gun attachments in z_lok_units_infantry.asset and zz_WSF_units.asset. The soldiers there stay hand-written.
- `BORROWED_TAGS` lists tags that also belong to real-world nations, whose own vehicles would otherwise show.
- Grey, desert and cold nations get their own TAG_ entities for every vehicle sprite, because units without a designed vehicle ignore the designer lists.
- The Early Truck keeps its plain icon without a numeral in every nation (user decision). The later trucks are I, II and III. Each truck has an equipment sprite and a technology sprite.
- The technology window's 3D view shows a unit by its own name, such as amphibious_mechanized_entity, and ignores the sprite in common/units. `PREVIEWS` lists those names.
- Two entities with one name are an error in the game's log. `scripts` copies each game file that clashes with ours and renames its entities to vanilla_NAME. Run it again after a game update.
- Mechanized, motorized, amphibious and rocket artillery icons cannot be picked in game, so nations get GFX_TAG_ versions instead. The towed howitzer and the SAM launcher follow the nation too (user decision). Their upgrade technologies in between keep one symbol for everyone.
- Katzen nations keep their navy landcruiser livery first, AUR included. Only SIL, CLE, PAW and NEU have a grey one.
- Never name a model NAME_entity_desert or NAME_entity_snow by accident. The game loads those as climate versions.
- The designer looks up icons and models by the duplicated chassis (light_tank_aa_chassis_4), not by its `_equipment_4` alias. A chassis tier without its own row in graphic_db falls back to the wrong numeral or model. `check` tests every tier.
- Starting tanks in LOK_starting_tank_variants.txt branch on LOK_vehicle_camo_triggers.txt. Scripted variants elsewhere need the right icon by hand.
- Apply fine paint noise in model space before downsampling so it crosses UV seams. Compare the original preview textures pixel for pixel before DDS compression. Keep each tag in one NATIONS entry so country sprites and attachments agree.
- Adding a colour: paint and render it with vehicle_camo.py and aircraft_paint.py paint --schemes NAME, run weapon_icons.py howitzer, chassis_icons.py and build_atomic_units.py sheet, then install_camo.py assets --colours NAME, install_aircraft.py colours NAME, install_camo.py scripts, install_aircraft.py scripts and install_power_armor.py entities. Add its branches to LOK_starting_tank_variants.txt.
- `--colours` leaves soldiers, meshes and the other colours alone. A nation's vehicle colour never changes its soldiers.
- Nations with Puffian infantry use dazzle (it replaced zebra), and those with Roqualian infantry use party, except TAK in plain grey (user decision). neon is stored in `PROPOSALS`, removed from the game because the user found it ugly. Keep the lists in `NATIONS` in step with their soldiers.
- Modern tank windows are copies of the base game's with the medium drawings. Copy them again after a game update.

## infantry_camo.py

Paints the uniforms of the Katzen, Loxian, Sobaki and generic soldiers in the same schemes. Stages are build, paint, render, sheet and export. The sheets are proposal_katzen.png, proposal_infantry.png and proposal_details.png.

- It keeps the existing UVs. Cloth outlines are in `SHARED` (Loxian, Sobaki, generic) and `KATZEN`. `stretch` and `patch` shape each species' pattern.
- The generic soldier already wears camouflage from generate_infantry_camo.py, so `recolour` swaps its tones and keeps its gear.
- The originals are in agent_tools/model_sources, apart from the installed textures, so painting again always starts from them.
- build uses soldier_parts.py to make three meshes from the originals: katzen (raised heels), katzen_pickelhaube (raised heels, the game's own German pickelhaube as a second mesh part with its own textures) and generic (goggles over a painted ski mask).
- The pickelhaube is GER_neutrality_infantry.mesh from integrated_dlc/dlc022_waking_the_tiger. `paint_helmet` swaps its eagle for a fleur-de-lys and camouflages the leather.
- Export points each mesh at its exported diffuse texture. Normal and specular maps keep the original names, which the game finds by file name.
- The generic soldier is masked because it stands for any species. The unmasked human is called solakean.
- `IMPERIAL` holds the Katzenartig Imperium uniform colours.
- Export names the desert and tundra textures `_desert` and `_snow`, which the game swaps in for acclimatized divisions. `_grey` and `_imperial` have no automatic use.

## chassis_icons.py

Draws the undesigned chassis icons from the light, medium and heavy tank hulls without turrets, in grey. Each hull keeps the scale it has in the designed icon. Run vehicle_camo.py prepare and paint first. install_camo.py saves them for every tier.

## Uniforms by nation

`LOOKS` in infantry_camo.py lists who wears what (user decisions). Each look needs its own diffuse name with `_desert` and `_snow` beside it, so the game swaps them by temperature. sheet writes review_soldiers.png.

- The pickelhaube has no cockades and the Katzen ears are painted as part of it. They get their own texture space, because they shared fur with the head.
- Raised heels are lifted straight up over a flat sole, like the Loxian boot. Rotating the foot made a bulge that looked like tiptoeing.

## build_btr82.py

Rigs and animates the BTR-82A for amphibious mechanized infantry. Run it, then vehicle_camo.py for `amphibious_mechanized`, then build_btr82.py --install. The unit names its own sprite, lok_btr82, because the base game already has an amphibious_mechanized entity.

## tank_blueprints.py

Draws the tank designer's white line drawings and part highlights from the same models. Run vehicle_camo.py prepare first. `DRAWINGS` marks the gun, turret and suspension areas in picture pixels.

- Every drawing needs matching highlights. The base game's highlights are cut from its own drawings.
- install_camo.py repoints the GFX_TC_* and GFX_TM_* sprites, including the _ger, _eng and other country versions. Modern tanks borrow the heavy tank sprites in the base game but use the Leopard drawing here.

## Model repairs

- fix_akatsiya_tracks.py rebuilt the Akatsiya's tracks, which simplification had pinched shut. Look at tracks from the front and rear after simplifying a model.
- shrink_firing_artillery.py replaces the base game's artillery_frame_attack.anim. That frame enlarges every towed gun 1.5 times while it fires, whatever the gun entity's scale says.

## New ground units and weapon icons

- build_ground_units.py makes the HMMWV cars, the Aerocar, the Hawk launcher, the coilgun and the railgun. `beside [PREFIX]` shows them with soldiers at the attach points of the base game artillery frame.
- build_ground_units.py rigs the armored cars, the Aerocar and the Hawk launcher, and prepares the coilgun and railgun. Its Hawk clips move the launcher to its place on the base game's artillery frame.
- The game picks a model by visual_level: armored_car_1_entity, infantry_3_entity, anti_tank_3_entity. A level without an entity uses the plain name. The base game brings armored_car_0_entity, so level 0 needs its own entity too. `install_camo.py check` reports such leftovers.
- A weapon mesh needs muzzle and cartridge locators and tangents across its normals. build_ground_units.py --install takes care of both. Rebuild a gun after changing its builder, because --install copies the cached mesh.
- Nations with real-world tags bring TAG_armored_car_0_entity and similar from the base game, which win over the generic ones. install_camo.py replaces them.
- Production lines cover an icon beyond about 70 pixels left of its centre with their arrows. REACH in weapon_icons.py keeps icons within 66, like the mechanized ones.
- weapon_icons.py draws hand weapons. `icon()` also gives numerals I to V to any transparent render.
- A render job may carry `pose` to turn one bone, used to raise the howitzer barrel so that it fills its icon.

## Atomic Tank and Atomic Mech (build_atomic_units.py)

Run build_atomic_units.py, then vehicle_camo.py prepare paint render with `--only atomic_tank atomic_mech`, then build_atomic_units.py sheet. It writes proposal_atomic_units.png and an icon for each scheme, including the turretless chassis. Then build_atomic_units.py --install copies the animation clips, tank_blueprints.py `pose`, `draw` and `project` make the designer drawings and the special project wireframe, and install_camo.py installs the rest.

Large division icons must stay inside SAFE: the technology tree cuts them off outside FRAME, which the sheets draw. Units in TANKS and VEHICLES keep their NATO symbol and get pictures from our models. Tank destroyer, artillery and anti-air variants put the Atomic Tank's turrets on each tank's own hull (derived). A tank, its variants and their support versions share one hull at one place (PLACES), so change that instead of single boxes. Support versions of anti-tank, anti-air and artillery stand where the brigade stands, with the plus in the corner. The motorized versions take the brigade's boxes for the weapon, so fit the lorry around it. Base tanks lose part of the barrel (TRIM) and the bigger hulls get flatter artillery and anti-air turrets (SQUASH), so that they fill the box and stay centred. Map icons are shown in rows, so icons() centres every one of them at column 15, row 6, whatever its box. The division list shows only rows 10 to 35 of the large picture, the designer 4 to 40: LIST, ROWS and MIDDLE in the script hold the sizes measured on screenshots, so check new icons against the list, not only the technology tree. SELECTOR offers the pictures in the division icon selector as GFX_div_templ_122 and up (--install-selector). Templates store the number, so only add at its end. Badges such as the flame are cut from the game's pictures (TOOLS). Text icons take the map icon's symbol because several of the game's own are wrong. weapon_icons.py launcher renders the HIMARS with its launcher raised for its division icon. Units in KEPT of division_icons.py only get a NATO symbol, plus an element picture for the Paluush masters in ELEMENTS. Signs on the small plates are pixel stamps (STAMPS), since shrunken ones turn into blobs. division_icons.py draws division icons and NATO symbols for the atomic units, walkers, blimp carrier, anti-tank, anti-air and artillery from the models' silhouettes, shaded like the game's. The Atomic Tank's destroyer, artillery and anti-air versions put drawn superstructures (SHAPES) on its hull. It only writes a preview unless given --install.

- The upper half of each atlas takes camouflage. Small solid parts of the mech's legs go to the lower half, so joints stay metal.
- The tank has Root, Turret and Gun bones. The mech still needs a skeleton. Neither has clips or is installed.

## Worn armor (power_armor.py)

- Soldier meshes do not share one rest pose. The Katzen arms differ from the others, so fit anything skinned to each look's own skeleton and look at every look.
- Simplify a model part by part and leave small parts whole. Collapsing low-poly plates smears their texture.
- Parallel Blenders garble the shared settings of the mesh add-on. Use power_armor.importer() and --factory-startup.
- Weight hard frames by region with short joints, and move rings, discs and pistons as whole solids. Weights from distance to the bones bend and stretch flat plates. Compare source, simplified and fitted shapes in plain grey to find where a fault comes in.
- power_armor.py `proof` renders installed meshes with hidden back faces, textures and a marching pose. Use it after writing any soldier mesh, since Blender normally hides wrong faces.
- The exoskeleton meshes contain the soldiers, so run install_power_armor.py after install_camo.py.
- Use the _mg clips for previews. The _rifle clips do not keep the gun in Right_Hand_node.

## Heavy and atomic SPGs (build_spg.py)

Run build_spg.py, then vehicle_camo.py prepare paint render with `--only heavy_spg atomic_spg`. It joins hulls and guns that the mod already has. Then run build_spg.py --install for the clips and install_camo.py for the rest.

- Units heavy_, super_heavy_ and modern_sp_artillery_brigade use the models through their sprites. A model with several barrels lists them in `muzzles`, or its flash hangs between them.

- tank_blueprints.py draws both in LOWERED, on the move, because the raised guns cross the corner sketch of the designer.
- Do not take parts from the base game's DLC guns: these units must show for players without any DLC (user decision).
- Donors come from the prepared cache with their texture and paint mask, so `paint="mask"` keeps tracks and grilles bare. Flatten a donor's old camouflage first, or it shows through.
- The gun rests level in the mesh and the clips raise it: low on the move, higher when firing. This tells an SPG from a tank at map size.
- Barrels take camouflage, with bare grey sleeves, collars, breech, recoil rods and muzzle in between. Bolts are camouflaged too. Keep them short and thick, since a long barrel shrinks the vehicle in its icon (user preferences).
- End an icon `frame` at row 50 of 56 or higher, or the soft shadow is cut off at the bottom edge.
- Guns need visible machinery, not plain tubes and boxes (user feedback): bolted flanges, piston rods, shaped cheeks. With `barrel=True` in `SPG` only the parts on the Barrel bone recoil.
- While adjusting a shape, paint one scheme only. prepare takes most of the time and paint and render do not need it again.

## Amphibious tanks (build_amphibious.py)

Run build_amphibious.py, build_amphibious.py --install, vehicle_camo.py prepare paint render with `--only light_amphibious medium_amphibious heavy_amphibious`, tank_blueprints.py pose draw and export, division_icons.py with the three units and --install, then install_camo.py scripts.

- They are the installed light, medium and heavy tank with about 900 triangles of floats, bow vane, snorkels and water jets, all on the hull bone, so they use the clips of the plain tanks. Run it again after changing one of those tanks.
- front_moving_water_effect is the locator for the base game's water particle in the naval states. The light tank's hull bone is called root, the others hull.
- They are the models of *_tank_amphibious_chassis and of the amphibious_light_armor, amphibious_medium_armor and amphibious_heavy_armor battalions.
- To add any designer vehicle: an entry in VEHICLES, DESIGNER, FOLDERS and UNITS of check_vehicle_models.py, empty rows in 00_tank_icons.txt, the woodland tier sprites in LOK_tank_designer_icons.gfx and the drawing in DRAWINGS. install_camo.py check names whatever is missing.
- install_camo.py scripts moves its block below the one of install_power_armor.py in the soldier files. That changes nothing in game, so restore files where only the order differs.

## Thermobaric vehicles and electromagnetic howitzers (build_thermobaric.py)

Run build_thermobaric.py, build_thermobaric.py --install, vehicle_camo.py prepare paint render with `--only` its UNITS, then install_camo.py. The render poses each vehicle with its installed idle clip, so install the clips first. It imports the Model class of build_spg.py, and its exporter for the two howitzers, so run it again after changing those. The launchers have their own exporter, `rigged`.

- light_, medium_ and heavy_thermobaric are the models and icons of the flame chassis, and units light_, medium_ and heavy_flame_tank use them through their sprites. atomic_thermobaric is installed as lok_atomic_thermobaric_entity, but there is no Atomic Tank flame chassis or unit yet.
- Their designer windows (tank_chassis_*_tank_flame*.gui) are copies of the base game's with the drawings of tank_blueprints.py, written by install_camo.py. Copy them again after a game update. Their component icons come from module_icons.py.
- The launchers fire a salvo: SALVO sets the shots, tubes and flight, ENEMY where the rockets land. In the attack clip only the Root bone pulls back until the hull reaches NOSE ahead of the map position, so the target has room (user decision, as for the blimp and Riesigerkatzenpanzer). Blend times are 0, or it would slide. `rigged` flies a bone per rocket to its impact point and moves the two rams of the heavy one. `effects` holds the particles (fuel_air is mist, then fire, pressure wave and smoke after IGNITION) in the table format of riesigerkatzenpanzer/effects.py. --install writes gfx/particles/vehicles/lok_thermobaric_*.asset, lok_thermobaric_effects.gfx and the attack states of the .asset, so never edit those states by hand. check_vehicle_models.py checks the flights.
- em_howitzer and em_spg stand behind super_heavy_artillery_entity and self_propelled_super_heavy_artillery_entity.
- The launcher is under Sketchfab's Free Standard licence. The download stays in agent_tools/cache/tos1a, never in the repository, and its T-72 hull must not be used. The howitzers contain a CC BY-SA model, so they stay CC BY-SA.
- A new entity name that the base game also gives to nations goes into PREVIEWS and UNNAMED of install_camo.py, which moves the game's files aside.
- A vehicle with both `icon` and `frame` keeps the numeral of that icon but fills its own frame.
