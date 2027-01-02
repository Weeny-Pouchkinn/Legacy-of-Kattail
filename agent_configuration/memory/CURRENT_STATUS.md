# Current status

Entries dated before 2026-12-01 are in CURRENT_STATUS_ARCHIVE.md (grep it by subsystem).

## 2027-01-02 - Wonders panel rework and province icons - Claude

Panel back to 760 wide with new row texts, yellow steps and a new scroll set-up. Wonder 45, the Betharian Power Plant, is new in Ost-Meon and the university moved to Meon. All 24 Wonders have a landmark building without a map model, so their icon shows in the province view. New Purrlin Stock Exchange icon. The "invalid scope" lines of the contributor flags in error.log are fixed.
Static checks only. Every control transfer now moves a Wonder's bonuses and shows a popup (lok_wonder_check_holder, with a weekly pass for what the on_action misses).
Overlords now share their Wonders with their subjects (before: only the other way round).
24 Herzlands decisions checked is_herzlands_warlord in allowed, which rejects its flag. It is in visible now, so noble house splinters get them too.
Check in game after a restart (new building types and the sound need one): popups 17 and 18 when joining and leaving a faction, HAR and KAR get Bunville Palace from PLR, the Great Shipyards in Auralia (state 1408, province 4970), the mouse wheel over the list, the province icons of the 19 crossings (built ones at the start, others once opened), the sound of the start button, clicking a row's icon goes to its state, the three tooltips of a row, the order, a Wonder given away by peace deal and by focus, the icon in the province view of each Wonder, the level tooltip, Steelloft's icon after a move, error.log.

## 2027-01-02 - All Wonders on levels - Claude

23 Wonders and 19 crossings use the level panel. One table makes their data, spirits, names, icons and texts: agent_tools/wonder_data.py (--write). Notes: common/scripted_effects/lok_wonder_effects.md. The old wonder system stays in the files but only acts for the downed airships.
New: effective level with its reasons, six filters, popups 13 and 14 when a Wonder is seized, map mode and state view with levels and crossings, all crossing decisions AI only. Focuses that doubled a Wonder give a level, the tripling one two.
Static checks only. Check in game: capital bonus after moving the capital, seizure popups, custom costs (siegebreaker, frigate, destroyer) in production, a canal opened from the panel, Steelloft moving, map mode tooltip. validate_playtest_repairs.py (river pixel) failed before this too.

## 2027-01-02 - Province borders smoothed - Claude

About 13,100 provinces were reshaped to remove thin arms, needles, sharp corners and noodles (5,257 ugly before, 798 after, listed in agent_tools/output/fugly_provinces/fugly.csv). Tool and steps: agent_tools/province_relax/README.md. Country borders at game start are pixel-identical (the first version moved them and was replaced). State borders inside a country did move. Water, moons, space, dams and crossings are unchanged.
42 provinces lost their strip of coast and 37 gained one, 50 rail lines got a detour, and building, port and unit positions moved with their province. province_adjacencies.csv and the flood water were rebuilt. Backup of the old files: agent_tools/output/fugly_provinces/backup_before_reshape (not in git).
Because state borders moved, CKG_march_to_purrsia now lists state 536 and CKG_royal_logistics_clique no longer lists 535. Static checks only. validate_playtest_repairs.py (river pixel) failed before this too. Check in game: loading and error.log, port direction on the 37 new coasts (flag loses_sea in the list marks the lost ones), both dams and the flooded areas.

## 2027-01-02 - Space Centers use oil and scale with shortages - Claude

Centers use aluminium, oil and power. Output follows the average of the three "% met" values shown in the panel (lok_olc_met_*). Modifiers lok_olc_center_chromium* are now lok_olc_center_oil*. Static checks only. Check in game: the row "Drawing" in the panel fits, and oil used by centers lowers the fuel gain.

## 2027-01-02 - Wonders prototype - Claude

Roqualia has a Wonders panel (button above the High Command one): Lutecie Tower (level 3 of 5), Grand Canal (1 of 1) and the Solakean Strait Bridge to build (146,000 IC). Notes: common/scripted_effects/lok_wonder_effects.md, plan: plans/wonders.md.
The tower left the old wonder arrays for hidden spirits and has a landmark building in province 8959. The bridge decision is AI only now. A guarantee is not enough to build from a shore, so Roqualia must first ally, puppet or conquer RSA, which holds both.
The frames of the 1b and 2b window borders are even on all sides in every window that uses them (agent_tools/even_window_border.py).
Times are in weeks, projects start and pause without losing progress, and finished levels show a corner popup (types 11 and 12).
Puppets, the overlord and allies can contribute to each other's projects. Rows show the owner's flag and contributor flags with tooltips, and three filters (Subjects, Allies, Unbuilt). AI puppets help their overlord. Wonders of puppets and faction members give their bonus one level lower. Every country runs lok_wonder_refresh weekly in the existing block.
Rows have three lines in named groups. Spirits and texts come from the same wonder_modifiers_values (agent_tools/wonder_ideas.py). The High Command button and panel show for every country.
The user saw the first version in game: panel, flags and checkboxes work. The rest has static checks only. validate_playtest_repairs.py fails on a river pixel that is the same in HEAD. Check in game: the factory pool stays stable from week to week (else set civ_pool_add_back to 0), the new rows, flag tooltips, the numbers in the state view, selecting the tower province under fog, spirits after losing the tower, the finished bridge, scrolling with many rows.

## 2027-01-02 - Wonder landmark icon prototypes - Claude

agent_tools/wonder_icons.py draws the 25 wonders in the base game's landmark style (agent_tools/output/wonder_icons/preview.png).
crossing_icons.py does the same for the 19 bridges, tunnels and canals. Only the three Wonders of the prototype are installed (wonder_assets.py).

## 2027-01-02 - Rail tree and models - Claude

The rail technologies are the base game's four again (DECISIONS.md), and sp_land_super_heavy_railway_gun gives the Rail Missile System. 142 countries lost the old wartime_train, since the root technology is now the diesel. The models are installed: build_rail_units.py builds them, rail_camo.py paints, rigs and installs them (`install`, again after editing NATIONS in install_camo.py). Diesel and electric trains have one civilian paint everywhere. The armored train with its gun wagon, railway gun and missile system follow the nation's vehicle camouflage, as entities, GFX_TAG_ sprites and blocks in gfx/train_gfx_database/generic.txt. FRA gets ours instead of the base game's French ones through copies of its railway gun entity files and NSB_generic.txt, and FRA_ icons. Installed files were rendered at map size beside the base game's wagons. The ChME3 is no longer on the map, but MIO and focus icons still draw from it. Six technology icons of the old tiers are unused (railway_gun_equipment_2 and _3, train_equipment_armored_2 and _3, train_equipment_wartime_2 and _3).

Static checks only. Check in game: the tree, the project and its free first missile system, that trains appear at all (the first installation had none, its wagons were defined too late), wagon spacing, train direction, both firing clips, the missile's launch smoke and its burst in the air (size in z_lok_rail_missile.gfx). After the user's first look in game the launcher rises to 45 degrees only, and the missile bursts instead of snapping back.

## 2027-01-02 - Error log clean-up - Claude

Designer pools no longer name the missing tier 4 planes and tier 3 and 4 scouts. The space equipment and space_center tokens are registered. lok_debug_corner_popups lost its is_debug allowed block (visible still has it). (Superseded: Bobert is now recruited in FKN history.) Bobert was created by WSF_install_zimmewrman instead of recruited. The ten duplicate texts in text.log repeat base game keys. Static checks only. Check in game: error.log at startup and Bobert leading FKN in the civil war.

## 2027-01-02 - Claude: new models for the two giant dams

Katlantropa (25 map pixels, 39 spillway gates, waving Katzen flags) and the Great Lake Dam have their own models at true map length:
agent_tools/build_dams.py (shape) and install_dams.py (bake, export, check), entities in gfx/entities/lok_dams.*, notes in
mechanics/flooded_sea.md. LOK_spawn_katlantropa_dam and LOK_spawn_great_lake_dam place them at startup, IDs 900002 and 900004.
State 1018 lost its `dam = 1` building in commit ef46e0ef0, so the Great Lake had no model and no dam bonus. The bonus is still
missing. If the building returns, its base game model will show beside the new one. Static checks only. Check in game: height and
position of both, the flags, the small gates when zoomed out, and the debug decisions that remove and restore each dam.

## 2027-01-02 - Claude: equipment pieces for focus icons

agent_tools/focus_assets.py draws 50 vehicles from 8 sides in the style of the user's focus pieces. 1,200 pictures (256 px) are in the
Painter's focus_icon_library folders equip_greyscale_*, equip_monochrome_* (green, red, blue) and equip_colored_* (default game colours).
Folder names are the user's. 512 px originals and sheets are in agent_tools/output/focus_assets. Credits regenerated. Not committed.

## 2027-01-01 - MIO companies per country installed - Claude

Every country (225 tags) now has four companies, one each for tanks, navy, air and materiel, instead of the six shared ones. The templates in 00_generic_organization.txt list their countries in allowed, and the names are TAG_<template> keys in global/LOK_mio_l_english.yml, written by mio_company_names.py --install (plans/mio-company-names.md). Nine unnamed infantry tank traits got names in lok_research. Static checks only. Check in game: the four companies and their names for one Katzen, one Roqualian and one English country, and KTN.

## 2027-01-01 - Space Centers and space equipment - Claude

The space programme runs on Space Centers, Satellite Buses and Habitat Modules instead of factory shares (plans/space-centers.md, mechanics/space_logistics.md). New: building space_center, lok_space_equipment.txt, lok_space_center_tech, lok_space_ai.txt, eight lok_olc_center_* modifiers, the panel's top half and both stock strips, icons from space_icons.py. The map model is the Buran Energia launchpad (build_space_center.py). Static checks only. Check in game: the power cost in the spirit (country_resource_cost_energy is not in the engine's list), building and equipment unlocked from day one, the starting centers and stock of ROQ, GAL, KTN, MON and KTZ, the panel layout, and AI production after a few months.

## 2027-01-01 - Plane icons in the air wing list - Claude

interface/airselectionview.gui is a copy of the base game's with one change: the wing entry centres its icon (x 49, y 21), because our plane icons are taller and sat too low. Static checks only. Check in game: every plane type in the air wing list.

## 2027-01-01 - Building icons in the base game style - Claude

The building icon strip is redrawn in flat orange by agent_tools/building_icons.py: 13 new icons, and the base game's own for the Industrial Complex, Manufacturing Center and every other frame. The four power plants share a yellow bolt. Tiles that sat a few pixels off are aligned. Static checks only. Check in game: the icons in the state window, the construction list and the technology tree.

## 2027-01-01 - MIO category names and icons - Claude

mio_icons.py draws 65 category and 58 trait icons for the MIO windows from the unit models, in the base game's green, red and blue. New names for the leftover Light, Medium and Heavy Tank texts are in plans/mio-categories.md. Both are installed: lok_mio_*.dds with a mod copy of industrial_organization_department_icons.gfx, and the names in replace/lok_research_l_english.yml. After a game update that changes that list, rerun mio_icons.py --install. Static checks only. Check in game: the MIO list, details window and trait trees.

## 2027-01-01 - Ship silhouettes turned round - Claude

The lettered combat silhouettes of every class except the battlecruiser pointed their bow the wrong way. The first frame now faces left like the base game (install_ships.py, generate_naval_class_icons.py), with letters and numerals unflipped. Static checks only. Check in game: the SHBB, CVN and SSBN letters beside their towers.

## 2027-01-01 - Amphibious Drive project - Claude

The standalone amphibious tank, its technology and its battalion are gone. The Amphibious Drive special project (sp_lok_amphibious_drive) needs improved amtracs, any improved tank and both 104 engine and armor technologies. With No Step Back it unlocks the Amphibious Kit and the three amphibious battalions. Without it, it unlocks the battalion and a fixed amphibious tank for every tank tier researched, before or after the project (lok_<size>_amphibious_<tier>). IFV, MBT and Siegebreaker have their own amphibious map models, icons, designer drawings and battalion icons in every national paint. The AI designs amphibious MBTs and uses them in late marine divisions. Static checks only. Check in game: the project window, the water effect at sea and the model height.

## 2027-01-01 - C-17, MiG-31, F-111F and B-1 heavy airframe - Claude

Transports fly and show a C-17 (`c17`), in every national paint. Heavy airframes, maritime patrol planes and fixed strategic bombers use the B-1, with its designer side profile. Interceptors use the MiG-31 and tactical bombers and scouts the F-111F, nuclear versions included. The F-15C and B-52 are unused but still installed. Static checks only. Check in game: the size and height of the C-17, MiG-31, F-111F and B-1 on the map.

## 2027-01-01 - Tank and ship component descriptions - Claude

Every tank, land cruiser and ship component has its own one-line description in the style of the aircraft ones, and so do the Naval Support technologies that unlock them. Turrets and scrap parts had none in the mod. Static checks only.

## 2027-01-01 - Satlink cells split from railguns - Claude

Naval Support has separate rows for satlink cells (lok_strike_battery, lok_smart_battery, lok_satlink_battery) and capital batteries (basic_heavy_battery, improved_heavy_battery, advanced_heavy_battery). Each costs 1 instead of 1.5 for the old bundle. Every later row moved down one. The eight countries that started with the bundle keep both halves. validate_naval_designer.py checks the rows and their labels. Static checks only. Check in game: the lines from Naval Systems and the bottom of the scroll area.

## 2027-01-01 - Missile chain, Prekaiser planes and AI aircraft designs - Claude

The anti-air missile technologies are one chain (I, II, III) and only radar unlocks the mini-missile turrets. Imaging attack went from 12/24 to 14/28. The reconnaissance technology and the Prekaiser heavy airframe are gone. Prekaiser Aviation gives the recon pod, and its airframes use the propeller icons and models. air_ai_designs.py writes 144 AI designs that fill the weapon and support slots, checked for weight, limits and technologies by validate_aviation.py. The imaging missile icons and the x6 engine icons are redrawn. Heavy Fighters are called Interceptors everywhere. Models for a transport plane and two medium aircraft are proposed in plans/air-assets.md. Static checks only. Check in game: that the AI has the air experience for the fuller designs and replaces old ones.

## 2027-01-01 - Air tree layout, reserve designs and icon redraw - Claude

The air tree has the base game's column order, with component heights set by year. One Prekaiser Aviation technology opens the three airframe columns. The food techs are back at x 1390. Armour piercing bombs are removed. Components for several airframe sizes share one name and icon and end in (S), (M) or (L) (user). Turrets are now remote guns, point-defence guns and mini-missile launchers. The Atomic Airframe has all 12 slots of the Nextgen large airframe and its limits on repeated parts. The blue aircraft paint moved from the Herzlands and Katzen nations to the Arivoejo ones. Starting designs come from history/units (install_aircraft.py scripts). Thirteen icon groups are redrawn and the radiation sign is painted on the nuclear engine models (module_icons.draw paint=). Every air component, airframe and technology has a one-line description in lok_aviation_l_english.yml. Check in game: tree spacing, free designs, AI medium and heavy designs.

## 2027-01-01 - Air designer clean-up and national aircraft paint - Claude

Removed the three extra reactor engines and every carrier airframe (equipment, units, AI designs, MIO lists, bonuses, enums, windows). Starting designs, airframe technologies and prekaiser airframes now use the nation's paint (install_aircraft.py: DESIGNS, TECH_ICON, LOK_starting_aircraft_variants.txt). Nuclear engine icons carry the trefoil. Check in game: free designs in the designer and on the map, carrier wings of the player and the AI with the small airframe.

## 2027-01-01 - Atomic Airframe model and air designer pictures - Claude

Atomic Airframe map model, icons and nuclear liveries from the PAK DA Zvezda. It is now only a tactical bomber or heavy fighter. Side profiles for every airframe (plane_blueprints.py), own icons for all 99 components and their categories (plane_icons.py), and the three chemical rocket engines removed. Nothing used them except the engine slot of the light frames. Air, naval and tank armour/engine technologies now show those components in the research trees (tech_icons.py). Static checks only. Check in game: the hover highlights on the profiles, the icons in their slots, and the Zvezda's size and flight on the map.

## 2027-01-01 - Yinjite soldiers - Claude

Installed the Yinjite infantry for YIN, DAW and BAZ with desert, snow and grey helmets and the exoskeleton, built by agent_tools/yinjite_infantry.py. Ear lobes roll backwards (ROLL), helmet and strap are sculpted with the head. Base game clips and transport places. Static checks and Blender renders only. Check on the map: the soldier beside trucks, the helmet in desert and snow, and night glow. The soldier has 9,557 triangles (15,458 with the exoskeleton), about 950 over the Procione's.

## 2027-01-01 - Air designer repairs - Claude

Fixed the audited air designer flaws: units, windows and AI designs for the atomic roles, AI designs for carrier CAS, carrier naval bombers, scouts and maritime patrol, research categories, gates, year rows and setup for released countries. Closed-cycle engines are now x1 to x4 and the Atomic Airframe no longer takes open-cycle ramjets. Nextgen shows the regular icon with a IV and the base game's plane pools are empty. Moved the food research branch off fuel refining. validate_aviation.py covers all of it. Static checks only. The placeholders it left are replaced (entry above).

## 2027-01-01 - Air component models and designer audit - Claude

Model candidates for the air component icons and the Atomic Airframe, and an audit of the air designer, in agent_tools/output/model_scout/air_plan.md. Nothing downloaded or installed. The flaws are fixed (entry above). Waiting for the user's choice of models.

## 2027-01-01 - West Flusion regional tags - Claude

Replaced the dynamic WSF splinters with eight regional tags (FKN reused). Painter wrote their cores, names, flags and portraits. WSF_return_to_region undoes the civil war identity. Static checks only. To test in game: days 1 to 17 of the civil war, Bobert, a winner, and releasing a beaten region.

## 2027-01-01 - Macaquian soldiers - Claude

Installed the four-eyed, tailed Macaquian infantry for SAR, FMT and ELC with desert, snow and grey uniforms and exoskeletons, built by agent_tools/macaquian_infantry.py. Base game clips and transport places. An entity snapshot shows that only these three nations changed. Static checks and Blender renders only. Check the three nations on the map. The tail sinks into the ground in the death clip.

## 2027-01-01 - Air research layout - Codex

Replaced bundled weapons with individual vanilla component branches, offset BBA grids 550 pixels and separated helicopters. Registered equipment enums and fixed AI tag lists and CKG tier checks. Restart before verifying because the running game retained old tech IDs. The debug is_debug check remains by request.

## 2027-01-01 - Aircraft designer - Codex

Restored the BBA tree, aircraft slots, starting designs, AI plans, transport tiers and Atomic/Fusion progression. Existing air wings retain their original stock. Check the two DLC layouts, starting production and project grants in game. Run python agent_tools/validate_aviation.py and python agent_tools/install_aircraft.py check.

## 2027-01-01 - Katown cores and pyramid assault - Claude

LOK_SIL.1 now gives KTW cores on all of Greater Katown as it breaks away. KTW_assault_pyramid needs 34, 36, 44 and 45 under own, subject or faction control. A dead KTW no longer returns in Uniter collapses. Static checks only. Check both in an Elwin collapse game.

## 2027-01-01 - Arivoejo soldiers - Claude

Installed capybara (KAP KPE), platypus (SMP) and mole (MUL) infantry with desert, snow and grey uniforms and exoskeletons, built by agent_tools/arivoejo_infantry.py. Base game clips and transport places. Static checks and Blender renders only. Check the four nations on the map, and the tails beside trucks and in the death clip. Helmets sit further back and the neck is its own part, so crouching no longer folds it. KTN now has the woodland Katzen soldiers (NEW_SOLDIERS in install_camo.py).

## 2027-01-01 - Ship namelists - Claude

Added People, Cities and Regions ship namelists for every static tag and renamed the 40 starting fleets with agent_tools/generate_ship_names.py (see its .md). Static checks only. Check in the ship designer that Regions is the default for capitals Cities for screens and People for submarines, with People selectable for all, and that new ships skip names already in service.

## 2027-01-01 - Corner popups - Claude

Added lok_toast, a copy of the vanilla lower-right notifications. It replaces the event windows for finished space projects and reports weekly coring and nuclear strikes. Static checks only. Run the debug decision "Test the Corner Popups" and follow plans/corner-notifications.md. Look confirmed in game. Popups closed after one hour because the self-rescheduling event with hours = 1 repeated at once: now every 12 hours, 6 times per popup, retest pending.

## 2026-12-30 - Party aircraft - Codex

Installed full-body Party aircraft for ROQ LMB PER WSF. Verified 10 textures, 26 icons and unchanged helicopter assets. Check PER and ROQ in research and production.

## 2026-12-30 - Herzlands aircraft - Codex

Flanker v7 for 42 Herzlands tags, excluding WAC. F-16 and B-1B paints match approved v7 exactly. Check FRA and WAC production and flight visuals.

## 2026-12-30 - Soviet aircraft - Codex

Installed Soviet paint on six fixed-wing types and four nuclear variants for the nine 4BO tags. Check ACR research, production and air missions against a Light Grey nation. Designer pools are dormant.

## 2026-12-30 - Running RPG attack - Codex

All five rigs now use lok_rpg_run in attack with one slight kick. Blender verified the impact height and 10-unit forward target. Check the running loop and province placement in game.

## 2026-12-30 - Infantry fire and heavy SPG - Codex

Added five RPG holds with a provisional 10-unit impact distance. Kronk scale is 0.8 with recoil-timed muzzle events. Heavy SPG idle is fixed and its pivot pins reach the cradle. Vehicle, species, layout and camo checks passed. Check map impact distance and flash timing in game.

## 2026-12-30 - 4BO vehicles - Codex

Built 4BO icons and models for nine national defaults. All three source textures match the approved preview. Vehicle and aircraft checks passed. Check DAW and ACR in the designer and on the map.

## 2026-12-30 - Regional ship defaults - Codex

Measure 21 v6 is selectable on all 31 hulls and preferred for nine Arivoejo tags. Mist is preferred for 43 Herzlands tags including MEC. Check KTN and FRA designer defaults in game.

## 2026-12-30 - Ship finishes - Codex

Installed Mist v2 as an optional ship model and icon on 31 hulls. Regenerated party models and icons with purple lower hulls. Keep national defaults unchanged. Check the ship designer and map in game.

## 2026-12-30 - Non-NSB armor - Codex

Fixed armor now mirrors NSB research. Walker Prototypes pairs with each tank tier, including the NMI, PER and ROQ starts. install_camo.py covers fixed tech and equipment art. validate_fixed_armor.py, validate_land_ai.py and install_camo.py check passed. Verify production, both walker unlock orders and tier IV visuals in game without NSB.

## 2026-12-30 - Party ships - Claude

All ten warships and their icons also come in party camouflage, the default for ROQ, LMB, PER and WSF. The ship designer offers grey, dazzle and party to every nation. Made by ship_camo.py, which now takes any colour in SCHEMES. Not seen in game.

## 2026-12-30 - Bradley and Akatsiya armour - Codex

Recessed the Bradley inner roof and trimmed overlapping armour on medium_spg and em_spg at vehicle_camo export. Eight static views per installed mesh showed under 0.15% near-overlap. Check map zoom and moving turrets in game.

## 2026-12-29 - Dazzle ships - Claude

Installed dazzle versions of all ten warships and their 31 research icons for the Puffian nations, with black hulls below the water (user decisions). ship_camo.py makes everything, see ship_models.md. Other nations keep the grey ships. Turrets and icons are untested in game.

## 2026-12-29 - Kronk game units - Codex

Installed eight-legged Kronk infantry for ACR, EUL, KRO and NKR. Rebuild from Kronk_Motion.blend with kronk_bake.py then install_kronk.py. Verified exported poses and uniforms with kronk_verify.py and idle frame clearance with kronk_attachments.py -- installed quick. Game playback and climate swaps remain untested.

## 2026-12-29 - Kronk motion study - Codex

Use the lighter refined eight-legged model. Run kronk_motion.py on Kronk_Claws_Eight_Refined.blend in Blender, then python agent_tools/kronk_video.py. Walk, advancing fire and planted fire occupy 72 frames each. Preview uses real travel, not in-place game clips. Checked limb lengths and foot contact. No game installation.

## 2026-12-29 - Kronk attachment previews - Codex

Use the refined Stellaris-style eight-legged head. Blender kronk_attachments.py samples idle frames with the existing M16 grip. In the preview a +3.85 local X shift of the soldier cleared all four equipment meshes. Still unrigged. Test movement and firing separately before installation.

## 2026-12-29 - Kronk patterned head - Codex

Use Blender kronk_infantry.py -- claws crown for the new eight-legged study in output/kronk_claws_eight_crown. Only iterate the eight-legged body. The shell uses dense geometry for pigment bands and needs baking before game export.

## 2026-12-29 - Kronk claw grip variants - Codex

Blender kronk_infantry.py -- claws renders eight legs, -- claws biped renders two. Both omit the tentacles and grip the M16 with smaller claws. Checked grip, side and map previews. Both are static studies pending selection.

## 2026-12-29 - SPG and AA designer icons - Claude

Added graphic_db rows for the light, medium and heavy SPG and light and medium SPAA chassis _0 to _4, which only had `_equipment_N` rows, so tiers showed I or the plain tank model. install_camo.py writes and checks them. Its run also dropped leftover super-heavy entities from three copied tank asset files. Checked statically, no game run.

## 2026-12-29 - 3D credits - Codex

Grouped 106 model links by creator, preserved licence exceptions and added generator checks for names, links and adaptation notes. Verified 93 coloured entries and 71 unit notices statically. Roqualian soldier and gun authorship and original mech licence details remain unresolved. No game run.

## 2026-12-29 - Detailed designer icons - Claude

71 ship and tank component icons redrawn from downloaded models or with more detail (detailed_icons.py, installed by ship_icons.py and component_icons.py), category icons redrawn to match, 18 more models credited. Not seen in game. Plan and models tried without success in agent_tools/output/icon_rework/plan.md.

## 2026-12-29 - Downloaded infantry head prototypes - Codex

agent_tools/fit_downloaded_heads.py builds eight helmeted studies from credited GLBs. See agent_tools/output/fitted_heads/Review.png and Fitted.blend. No replacement Yinjite or Ravkan. Preview only. Clean cut edges, reduce scans and check other poses before export.

## 2026-12-29 - Ten helmeted infantry studies - Codex

Blender 4.3 generator agent_tools/infantry_head_studies.py, output/head_studies/Review.png and Infantry.blend. Procione body and helmets, ten switchable species collections. Idle previews only, no game changes.

## 2026-12-29 - Dazzle, muted zebra and party vehicles - Claude

New vehicle colours dazzle, black bands over white and grey panels (all Puffian-infantry nations), zebra_muted (GAL UMR KOL BRA) and party, muted colour splotches over 40% of blotchy grey (Roqualian-infantry nations ROQ LMB PER WSF; TAK stays plain grey). They cover land vehicles, mechs, helicopters, towed guns, designer choices, starting tanks and icons, including the howitzer and SAM technologies. Soldiers are unchanged. install_camo.py check: 0 faults. The black and white zebra and the glowing neon were removed and stay in PROPOSALS in vehicle_camo.py. Not seen in game.

## 2026-12-29 - Designer category icons and model list - Claude

57 category icons of the ship and tank designers redrawn to match the components (category_icons.py --install), five of which had no icon. Not seen in game: check that each engine and battery category shows its own drawing (interface/zz_LOK_component_categories.gfx). 30 CC BY 4.0 Sketchfab models are in agent_tools/data (licence and NoAI tags checked in the files and on the site). 27 are drawn in the ship icons, the three fixed superstructures and the Anti-Air Laser (icon_models.py) and credited. type-730_ciws, submarine_propeller and vessel_reactor are unused.

## 2026-12-29 - Bipedal Kronk study - Codex

Run kronk_infantry.py with Blender -- biped for output/kronk_biped. Reviewed static rifle, raised-claw and equipment case poses. The two central legs and large lateral claws follow the supplied sketch. Neither prototype is rigged or installed.

## 2026-12-29 - Ship designer names, icons and ship pictures - Claude

42 ship components and 11 slot titles renamed (technologies that unlock them follow), all 101 components have their own icon (ship_icons.py --install), and the designer shows our own ships instead of the base game's hulls (ship_blueprints.py --install, ten ships, eleven windows). Not seen in game: check that supercarriers and submarines use their own window, that filled slots tint their part of the ship, and that hovering lights it up.

## 2026-12-29 - Kronk infantry study - Codex

agent_tools/kronk_infantry.py renders the four-legged woodland prototype in output/kronk. Checked the 48-degree view, Katzen/Puffian lineup and packed rifle diffuse on reopen. Await design feedback before rigging or installation.

## 2026-12-29 - Tank designer role defaults - Codex

Updated the generic and 47 country pools with install_camo.py. All 2,208 TD and heavy/atomic AA entries match the parent tank. Repeated generation was identical and install_camo.py check passed. Verify the default icon when switching a fresh tier IV Siegebreaker to Anti-Air.

## 2026-12-29 - Designer and startup log fixes - Codex

Changed 576 flame tank pool keys to real chassis IDs, fixed the Riesigerkatzenpanzer compressor block and gave the shared human normal and specular maps unique names. Updated generators. unit_layout.py and install_camo.py check passed. Verify on a fresh startup. The IFV Artillery override and two external Workshop descriptor warnings remain.

## 2026-12-29 - Super-heavy tanks removed - Codex

Removed the four tank roles, designs, bonuses and dedicated assets. Compared 18 surviving chassis and AI blocks against HEAD. Landcruiser project and shared modules unchanged. Keep one old counter sprite for vanilla divisiondesignerview.gui. Unit icons and land AI passed. The playtest validator sees the same two river pixel mismatches in HEAD at x=1155, y=2425 and 2426. In game check template buttons and landcruiser production.

## 2026-12-29 - Puffian infantry installed - Claude Code

PUF, its puppets PMA, PMW, PMD, PMM and PMC, PMT and VIV use the Puffian mushroom soldier, built and exported by agent_tools/puffian_infantry.py --install (42 bones, about 10,000 triangles). His cap leans back and his face is enlarged, because the game's camera hid the face under a level cap (user's screenshot; the glass helmet does show see-through in game). Red cap everywhere, woodland uniform that turns desert or snow with the climate. Clips: idle, move, attack (advancing), defend (standing), push-ups, retreat and death, plus copies that stand 1.1 units further out beside vehicles. The power armor levels show him with the coilgun, at the user's request, because it would need its own skeleton. The helmet uses the new shader effect PdxMeshLokGlass (template lok_water.shader.txt). Not seen in game since the head changed: check the face, the muzzle flash against the recoil, and the push-ups. Previews: agent_tools/output/puffian (clips.gif, camo.png, camo_vehicles.png, camo_guns.png).

## 2026-12-29 - Thermobaric vehicles, electromagnetic howitzers and icons - Claude Code

agent_tools/build_thermobaric.py makes and installs light, medium, heavy and atomic thermobaric vehicles (the TOS-1A launcher the user downloaded, on our hulls) and the towed and mobile electromagnetic howitzers (railgun on the Msta carriage and in the Akatsiya), in four colours with icons. Flame chassis, flame tank units, both howitzer units and the flame battalion icons use them. The atomic one has no chassis or unit yet. New legged locomotion module icon (module_icons.py). All 28 special project icons are installed as blueprint drawings (project_icons.py install). The thermobaric projectors have their own designer drawings and component icons. All tank components have new icons (component_icons.py --install) and short names in replace/LOK_tank_designer_l_english.yml. The two rikstanken parts keep shared icons, since no technology unlocks them. Not seen in game yet. Component icon sizes are now a rule in file_layout.md. The launchers fire an eight-rocket salvo with own fuel-air blast particles, and the heavy one has working rams. Not seen in game: check scale beside other vehicles, the salvo and nation colours. Details in agent_tools/vehicle_camo.md.

## 2026-12-29 - Heavy and atomic SPGs installed - Claude Code

agent_tools/build_spg.py makes the heavy SPG (Siegebreaker hull, open mount after the 2S7 Pion) and the atomic SPG (Atomic Tank hull, twin naval turret, the tank's copper coils and vents), in four colours with icons and nation colours. Units heavy_, super_heavy_ and modern_sp_artillery_brigade use them through their sprites, and the designer offers them for heavy_tank_artillery (four numbered icons) and modern_tank_artillery. Not seen in game: check scale, recoil, muzzle flashes, nation colours, the designer's model picker and its new line drawings (tank_blueprints.py). Preview: agent_tools/output/vehicle_camo/proposal_spg.png. Details in agent_tools/vehicle_camo.md.

## 2026-12-29 - Species infantry repaired - Claude Code

The new soldiers were broken in game. Fixed with agent_tools/species_infantry.py: the Nekaston (solakatzen) skeleton was 19 units off, the Vasmar leaves named a shader that does not exist (now PdxMeshLokFoliage in pdxmesh.shader), all six sets had a normal map that glows at night, and the giants had torn weights, stretched limbs, rotation flips and a backwards retreat. Vasmar and Nekeox have new weights and seven clips including squats for training and a death. They stand further out beside transports, artillery and anti-air. Preview: agent_tools/output/species_infantry.png. Not seen in game since: check leaves, giants in combat and dying, colours by night. lok_flat_normal.dds still has the glow on the M16 and the thundermaster.

## 2026-12-29 - Species infantry - Codex

Installed six infantry sets and their equipment variants for 11 tags. See SPECIES in agent_tools/install_camo.py and install_power_armor.py. Shared vehicle frames use the transport-specific poses for Vasmar and Nekeox. PRC's vanilla infantry names are redirected by the generator. Updated credits. Layout, camo, regeneration and credits checks passed. In game, inspect giant transport transitions, canopy alpha, lava colours, training weapons and firing. Giant death currently uses idle.

## 2026-12-29 - Riesigerkatzenpanzer and blimp carrier presence - Claude Code

lok_riesigerkatzenpanzer_modifier: supply impact -20%, enemy attrition +20%, organization regain +20% and 2 air base levels (only if the state has an air base, up to level 10) in controlled states with an ultra_heavy_armor battalion. The blimp carrier bonus now uses the same logic (LOK_unit_presence_effects.txt, called from on_daily, on_state_control_changed and the BSS collapse, tuning in lok_unit_presence_constants.txt), because its old daily remove and re-add wore air bases down. smart_remove_buildings no longer removes level_diff twice, so AUR and TAK focuses that use it now cost the number of buildings their tooltips say. Its level_set mode now subtracts from the right variable. Both icons are renders of the models (agent_tools/presence_icons.py). The Riesiger modifier's description is empty. Not seen in game.

## 2026-12-29 - Armored blimp carrier planes and gunfire - Claude Code

The carrier is one rigged model (lok_armored_blimp_carrier) with two parked planes and five from the hangar that take off, strafe and land in a steady stream, plus gunfire ahead and to both sides, in a 24 second loop. Carrier scale is 1.8 (was 1.6), planes are small enough to park side by side, it snaps back 4.5 to fight like the Riesigerkatzenpanzer, and moving plays an engine burst and then its own jet and propeller loop (sound/lok_blimp_carrier). The first sound file never loaded: compressor = master_compressor breaks it. sound/lok_riesigerkatzenpanzer has the same line and the same errors. Tools and rules: agent_tools/blimp_carrier. Its unit used the ultra_heavy_armor sprite, which is now the Riesigerkatzenpanzer, so the sprite became armored_blimp_carrier. Previews: agent_tools/output/blimp_carrier. Not seen in game: check that the carrier appears, its height (4.8, worked out from the old locator and scale), the planes' colour, flashes at the guns, and that the engine sound plays, at a good volume.

## 2026-12-29 - Crabspian Sea and Great Lake water surfaces - Claude Code

Dismantling the Katlantropa Dam spawns lok_lower_crabspian_sea_entity (ID 900001), a sea-like surface over the flooded states, through LOK_spawn_lower_crabspian_sea. New gfx/FX/pdxmesh.shader override, built by agent_tools/build_flood_water.py. Shader compiles outside the game. The look was approved in game, then it got wider shores and province lines, and dismantle_katlantropa_dam now clears all victory points and railways there and hides the dam model (new ID 900002). The join with the open sea has a thick strategic region line. flood_great_lake (debug decision only) does the same for the Great Lake. The build also patches strait.shader to remove the Great Lake's crossing marks. Lines and depth colours are matched to a screenshot of the real sea. Check in game: all of these and save and reload. Details: mechanics/flooded_sea.md.

## 2026-12-28 - Riesigerkatzenpanzer model and icon - Claude Code

ultra_heavy_armor has its own model, animations, effects and division icon in place of the giant Tiger (gfx/models/units/riesigerkatzenpanzer, z_lok_riesigerkatzenpanzer.gfx and .asset, gfx/particles/vehicles/lok_riesiger_*, tools in agent_tools/riesigerkatzenpanzer). Its texture is 4096, the largest of any unit. Seen in game once, then resized to the old Tiger's length, set back in combat, and its flash offset and hitbox corrected (not seen since). Details: plans/riesigerkatzenpanzer-model.md.

## 2026-12-28 - Unit models by folder, log fixes - Claude Code

One folder per unit in gfx/models/units and one z_lok_<unit>.gfx and .asset in gfx/entities (agent_tools/unit_layout.md). Colours are texture settings on one mesh. 559 files and 783 MB became 450 and 513 MB, with the originals in agent_tools/model_sources. entity_snapshot.py shows no change for any entity of a mod nation, and a full reinstall gave identical files. Log fixes: designer types ending in _equipment_0, FKN cosmetic tags in graphic_db, USA charge_mg clips, duplicate textures, rivers.bmp header (likely cause of the palette warning). Untested in game: check colours of all units, soldiers in snow and desert, battleship turrets and error.log. validate_playtest_repairs.py fails on river pixel 1155,2425, as it did before. Waiting for the user: textures at 1024 (agent_tools/output/texture_size/comparison.png). Missing sources: light mech, super-heavy mech, Roqualian soldier and gun.

## 2026-12-28 - Division icons and NATO symbols - Claude Code

Installed with agent_tools/division_icons.py: division, map and text icons for the atomic units, mechs, blimp carrier, anti-tank, anti-air, artillery and motorized rocket artillery, new pictures for seven Paluush masters, and NATO symbols for these, power armor, Meowrines, Paluush units and the Riesigerkatzenpanzer. Several files replace base game ones by name. Meowrines still share the power armor fist. The towed rocket_artillery support unit is unchanged. Second round (2026-12-29, 186 files in all): light, medium and heavy tanks with their variants and flame tanks, motorized, mechanized, amtrac, armored car, land cruiser, recon, helicopter and Remote ... Systems icons, plain smooth shapes for walkers and guns, tanks and variants on one hull (PLACES). All map icons are centred on one point, light_motorized included. 64 unit pictures can be chosen in the division icon selector (GFX_div_templ_122 to 185, interface/LOK_division_template_icons.gfx). Large pictures are at most 25 pixels high so that they fit the division list, whose unit_icon moved from x 21 to 23 in unitview.gui. Both super-heavy howitzers have icons from their new models (em_howitzer, em_spg). Still base game art: super-heavy tanks, amphibious tanks, railway gun, motorized military police, support rocket artillery. Not seen in game.

## 2026-12-28 - Atomic Tank and Atomic Mech - Claude Code

Installed: rigged models (build_atomic_units.py), icons, designer drawings and wireframe, light, medium and heavy undesigned chassis in four colours, sp_lok_atomic_tank (land_projects.txt), units modern_armor and atomic_mech, engine categories tank_naval_reactor_type and tank_atomic_engine_type, three new engines (tank_liquid_metal_reactor, tank_gas_core_reactor, and tank_compact_fusion_core from fusion_power_plant_tech_3), conventional tier 4 tanks. Without No Step Back the project gives fixed equipment. The AI can design Atomic Tanks but never starts the project (ai_will_do 0) because no AI template uses them. Placeholder: the new engines share the modular reactor's icon. Waiting for the user: the project description, which is empty. Check in game: designer window, turrets and guns, switching to the mech role, engine choice for each chassis, the project's requirements, model size and walk, balance.

## 2026-12-28 - Warships and ship icons installed - Claude Code

New models for battleships (Missouri, turning turrets), super-heavies, supercarriers, the battlecarrier and ballistic submarines, one icon style for all ten classes, and new combat silhouettes (install_ships.py, gfx/entities/zzz_lok_ships.*, plans/naval-models.md). Supercarriers have visual_level 2 and the battlecarrier 3. The old carrier sailed backwards and is turned round, the frigate has a real helipad, the submarine is lighter. Three base game entity files are replaced so FRA and PRC get our ships. After the first look in game: ballistic submarines name their model in the equipment and have working bones, super-heavies replace the base game's mesh file like the battleships (still to be confirmed), the cruiser icon is larger and lines up. Ship tiers are Kaisertech, Improved, Advanced and Nextgen; two-tier classes are plain and Nextgen. Starting designs and fleets use the same names. Check in game: each class on the map, turrets, muzzle flashes and wakes in battle, sinking, icon positions in the naval technology window. Combat silhouettes now show the same numerals as the technology icons (subuniticons.gfx).

## 2026-12-28 - Power armor installed, Meowrines shelved - Claude Code

Exoskeleton, power armor and power motorized models are in for every nation (install_power_armor.py, gfx/entities/zzz_lok_power_armor.*). exoskeleton_4 "Advanced Power Armor" is an ordinary technology with a placeholder icon. sp_lok_genetically_perfected_infantry is commented out and superpowered_armor_tech is out of the tree. Not seen in game. Details: plans/power-armor.md.

## 2026-12-28 - Armored cars, anti-air, coilguns and weapon icons - Claude Code

Installed (build_ground_units.py, weapon_icons.py, install_camo.py, plans/ground-units.md): HMMWV warcars, anti-tank car armored_car_at_equipment unlocked by armored_car_at_upgrade under armored_car3, Aerocar model, Hawk launcher beside infantry for the anti_air sprite, coilgun in the hands of level 3 infantry, railgun for anti_tank_3_entity, new rifle, ROQ soundrifle, anti-tank, anti-air and artillery icons. Early and Assault Coilgun names, ROQ soundrifle names. AUR vehicles are grey. Check in game: railgun soldiers appear at tier IV anti-tank, the anti-tank car's slot beside Advanced Warcar, launcher size and launch, vehicle sizes.

After the first look in game: armored_car_0_entity now replaces the base game one, the railgun mesh was rebuilt with locators and valid tangents (still to be confirmed in game), icons are drawn like the aircraft ones, Laser-Enhanced and Laser-Dual SAM, Nextgen Mechanized and Katzyusha without fissiles, warcars III and IV in the rows of mechanized III and IV.

## 2026-12-28 - Aircraft models, icons and air technologies - Claude Code

Installed the painted planes (normal and nuclear), nation-coloured AH-64 and CH-47, a new S-3 Viking naval bomber and matching icons (agent_tools/install_aircraft.py, plans/aircraft-paint.md). The early bomber flies the base game's propeller model. fighter1 and fighter2 unlock scout planes, strategic_bomber1 unlocks transport planes, super-heavy fighters are shelved and the golden square covers strategic bombers. Check in game: Chinook size and rotors, plane sizes, the air technology window and paradrops by nations without strategic_bomber1.

## 2026-12-28 - Vehicle camo, BTR and drawings - Claude Code

Installed: all vehicles, mechs and the howitzer in woodland, desert, tundra and grey, soldiers by nation, grey undesigned chassis icons, tank designer drawings, BTR-82A as amphibious mechanized, smaller towed guns while firing, and rebuilt Akatsiya tracks. agent_tools/install_camo.py installs and checks it (agent_tools/vehicle_camo.md). User decisions: SIL, CLE, PAW, NEU, TAK and AUR are grey (AUR keeps its navy landcruiser), cold and desert nations (including FRU) are tundra and desert, the rest woodland, for icons and models. Vehicles keep that colour in every climate and only soldiers switch. Every colour stays selectable in the tank designer. Imperial blue with pickelhaube for AUR, KTZ and KTW, human Solakean soldiers for ALK, CRE, RST, RSA and others, no camo for Roqualians, no cockades, howitzer icon unchanged. The super-heavy mech keeps its model for now. Early Truck keeps a plain icon in every nation. Game entity files that clash with ours are replaced by generated copies. Check in game: BTR in the technology window, error.log without "Duplicate of" lines, default and other colours in the designer, soldiers changing camo in snow and desert while vehicles do not, woodland picked by hand in KTN, grey units of SIL, soldiers of KTZ and ALK, all designer drawings, BTR driving, swimming and firing, and the towed gun's size when it fires.

## 2026-12-28 - HIMARS repaint - Claude Code

Repaired 1,770 broken tangents (white squares at the doors), remapped the hull UVs and repainted it in green and brown without black. The profile icons keep their original art (user decision). agent_tools/repaint_himars.py also makes olive and desert versions. Check the doors and paint in game.

## 2026-12-28 - Food balance - Claude Code

Raised state food through Painter in the 17 nations that started below 50% of needs (RSA RQP PMM DUR SNO PGN DAR ANS MEO IMF NKS PMW PTQ NAE UMR HYP VPL, 75 states), aiming at 80% before imports. Added Nederkattens to has_mostly_carnivorous_trait as their description says, so KTN eats 959 instead of 898 (about 91% met). Targets are calibrated on the 100.1.4 save because raw estimates miss undelivered food, notably in SNO. agent_tools/food_audit.py reports every country. Check in game: food map mode after two weeks, SNO first.

## 2026-12-28 - Vanilla railway trusses - Codex

Reverted the viaduct. Both vanilla meshes use one concrete and steel diffuse override. Rendered both sizes together. Check the river approach in game.

## 2026-12-28 - Concrete viaducts - Codex

Both railway bridge sizes use the concrete viaduct. Checked rail endpoints and rendered three joined spans. Verify approach height and pier depth on the megabridges in game.

## 2026-12-28 - Power plant models - Codex

Solar and fusion use lok_power meshes. Check fusion night emission and destroyed state in game, plus solar visibility at the shared nuclear_reactor_spawn.

## 2026-12-28 - Focus tree prototypes - Claude Code

Painter tab Focus Trees has a Prototyping Trees subtab for planning trees and exporting them to agents. Plans in painter_data/focus_prototypes, checked with agent_tools/focus_prototype.py. 404 Painter tests passed. User should check readability and dragging in the real window.

## 2026-12-28 - Modern airbase - Codex

Replaced hangar_flight and both airbase icon strips. Static mesh, tangent and DDS checks passed. Check the three F-15s and the seven icon states at both map zooms in game.

## 2026-12-28 - Katzyusha previews - Codex

Only the four Katzyusha equipment nodes use HIMARS profiles. Check the research popup for the closed-cab vehicle in game.

## 2026-12-28 - Fleet paint and class swap - Codex

Type 055 now uses the FF slot and Sovremenny the DD slot. Surface ships have grey decks and red lower hulls. Virginia stays dark grey. Updated equipment and research profiles and the two screen silhouettes. Check wake and combat effect alignment in game.

## 2026-12-27 - Default soldier camouflage - Claude Code

The default human soldier wears woodland camo, plate carrier, gloves, knee pads and tan boots. generate_infantry_camo.py writes the three western_europe_infantry textures over vanilla, with the mesh and rig unchanged. Preview in agent_tools/output/infantry_camo.png. Soldier, RPG team, artillery crew and transport escort scale raised from 0.8 to 1.0 to match Katzens and Roqualians. Check in game: readability at map zoom and vest shading, and escort size beside trucks.

## 2026-12-27 - Ship hull codes - Claude Code

Small ship icons now say FF, DD and CG, with new SSBN, CVN and BCV art (generate_naval_class_icons.py). Registered ballistic submarine, supercarrier and Battlecarrier sprites. Kaisertech silhouettes have no numeral and later tiers shift down one. The Kirov heavy_cruiser*.dds from Modern fleet were overwritten, then rebuilt from modern_fleet.png with CG letters at the user's choice. The other Modern fleet silhouettes had clipped letters and carrier diamonds, now fixed by reletter_modern_fleet.py with hulls kept. Sprite names for the new classes are inferred, check in game.

## 2026-12-27 - Modern fleet - Codex

Replaced generic destroyer, light/heavy cruiser, carrier and submarine meshes, tier I-IV profiles and combat silhouettes. Preview in agent_tools/output/modern_fleet.png. Hulls are rigid on the ship bone. Verify wakes, combat effect positions and production icons in game. Convoys unchanged.

## 2026-12-27 - Unit icons - Claude Code

Added missing small icons for Firemasters, Paluush specialists, Meowrines, attack helicopter and jet heavy fighter, naval combat icons for both aircraft and the large Cruiser Walker counter. All reuse existing art. validate_unit_icons.py checks every ground and air unit and skips space_infantry. The seven specialists still share placeholder Firemaster art. Check in game.

## 2026-12-27 - Motorized and mechanized transports - Codex

Ural 4320 and M113 use the existing motorized frame. Check soldier scale and move/retreat transitions in game. Preview both attachments with frame bone scales and child entity scales applied together. Restored vanilla 0.8 escort scale and added four numbered icons plus bare archetypes for each transport.

## 2026-12-27 - City styles - Claude Code

Modern, Paluush Renaissance and Katzen fortress cities are live with their own ground tiles, assigned by starting owner (mechanics/city_styles.md). Changed terrain.bmp, cities.bmp, cities.txt, 00_terrain.txt, both atlases and the colormap. Check in game: five distance tiers, the two new spawn_city terrain entries, night, snow, unit visibility and frame rate.

## 2026-12-27 - Land-based CAS - Codex

Land-based CAS uses lok_a10 with darker grey paint. Check designer selection, flight scale and nose fire in game. Carrier CAS is unchanged.

## 2026-12-27 - HIMARS - Codex

Added closed-cab woodland HIMARS, three validated clips and four equipment profiles. Check salvo particle timing and unit scale in game.

## 2026-12-27 - RPG-7 firing cycle - Codex

lok_rpg7_entity uses standing and crouched rocket clips, a timed explosion and a hidden return to the tube. Blender validation passed. Check particle timing and ground alignment in battle. Impact is relative to the launcher.

## 2026-12-27 - AUR allies, league mandates, beaten warlords - Claude Code

AUR claims ELO with its war focus and cores it at 20% after A Dark Night. Its AI rolls once whether it seeks the NMI, and waits for an alliance focus before Swallow the Free Sun until 105. Collaboration governments are off (is_available_to_collaboration_government), the operation stays. Nations released by the Southern Feline League become supervised states of PRL and always join its union. Felinean States keep democratic and authoritarian democratic leaders only. Warlords beaten in a peace deal, annexed or collapsing lose every core they did not start with. Not tested in game: all of it, most of all the supervised state set on a nation released in the same effect, and who leads a Felinean State after a leader is retired.

## 2026-12-27 - West Flusion breakaway crash - Claude Code

Crash hoi4_20261227_190707 (offset 26032608, 101.1.1.9) diagnosed, not fixed. LOK_WSF.5 created the National Rebirth Army and the AI of WSF read its uninitialised AI in the same hour. The CLE save of the same day passed the same schedule. All seven breakaways carry the risk. New tool agent_tools/crash_dump.py. A fix needs the decision of the user and a test in game.

## 2026-12-27 - Heirs of Elwin, puppets of Uniters, MEC - Claude Code

CLE, PAW, KKH, KVK and KTV claim all former lands of SIL when they break away, AKR and PMB their painted lists, BLM nothing. New Uniters annex their Herzlander puppets with 40% compliance (not PRL or AUR). Uniters demand the submission of MEC before a war and the AI leaves it for last. The shared IPF/KSK decisions no longer change ideologies, AUR keeps its suppression drift (user, 29 November). PAW is shelved behind lok_paw_content_is_enabled. Not tested in game: the claims after LOK_SIL.1 and the full collapse, compliance after the annexation, both answers of MEC, PAW on the generic tree.

## 2026-12-27 - Freistaat demand and volunteers - Claude

Roqualia can demand the Freistaat states from any owner it is not at war with, also during another war and after Delaparte was asked. The AI no longer justifies wargoals by hand, and DOM, FSR and RQA get no claims on KUS when they unite the Katzens. In the regional wars, minors send volunteers on their own continent only. Not tested in game: the demand to KUS after it annexed FSR, that no AI justifies while scripted wars of the AI still start, and the number of volunteers.

## 2026-12-27 - Paluush spearman and firemaster - Claude

- firemasters now use lok_paluush_firemaster: no spear or shield, orange scarf, alternating punches at 0.3 and 1.3 s that each launch a fireball with vanilla flame particles and flamethrower ignition sounds. Untested in game.
- New rabbit model lok_paluush_spearman (spear, Paluush flag shield, waving scarf) used by thundermasters and electromaster_coordinators, at entity scale 1.2 like the firemaster. The old lok_thundermaster model stays registered but unused. Set sprite = "lok_thundermaster" on thundermasters to bring it back.
- Clips follow the vanilla infantry states: attack charges and fires, defend and support_attack fire standing still, training does pushups with the weapons on the ground, plus idle, move and death. Attack states use no blend time, like vanilla. Edit and rebuild with agent_tools/paluush_infantry.py spearman|firemaster. Reimport matched the intended poses. Each discharge at 0.25 and 1.45 s fires glow particles, a blue light and a vanilla thunderclap (sound/lok_misc_sounds.asset). Scale, glow, sound and speed are untested in game.
- Both sources are CC BY-NC 4.0 and credited.

## 2026-12-27 - Herzlands settlement and alignment - Claude Code

Reunification needs the capital in Katown and no other independent warlord. Both victories give every warlord the settlement for 180 days, then lok_herzlands_look_outwards joins it to a bloc (new: Flusionian Treaty Organization). Uniters can backstab allies. Countries can no longer create factions outside script. The Steel Steppes Union dissolves completely without Roqualia, and MCF invites DOM and FSR until they answer (MCF_event.3). Not tested in game: the alignment of each ideology, the refusal of ZETO, TAI reaching Katown, subjects following their overlord into a bloc.

## 2026-12-27 - Felinean States release nations - Claude Code

Felinean States can release their non-core land as further Felinean States under PRL. The confederal faction is the United States of Felinea, and PRL stays the Felinean Central Administration after reunification. Not tested in game: a release by a Felinean State, both of a dead nation and of one that lives.

## 2026-12-27 - Noble house collapse - Claude Code

A collapsing Cat Kingdom breaks into its 8 most influential houses (lok_noble_house_effects.md) with flags from generate_house_flags.py. Player warlords can release conquered Herzlands land, and nations without content can release nations. Not tested in game. Test first with "Debug: Annex the Northern Herzlands for the Noble Houses" as TAI, then "Debug: Collapse this Warlord": names and flags of the houses, their leaders, Mewry, and whether they see the Herzlands decisions.

## 2026-12-27 - Herzlands coring rights - Claude Code

Coring rights in the Herzlands come with the warlord type: Uniter 80% everywhere (not confederal PRL), Regionalist 40% on its claims, Ambivalent none. STR and PTQ start as Regionalists, AUR becomes a Uniter in AUR_chew_slowly or AUR_i_need_it_all, AI claim wars wait until 105. The eastern wars of MEW give cores and WAC is asked to join the CSS (LOK_MEW.2). Not tested in game: the start of STR and PTQ, the coring map mode after a proclamation, the answer of WAC. TAI becomes a Uniter at the coronation, but cores only through noble houses.

## 2026-12-27 - Ground models - Codex

Installed Shilka and Gepard SPAA, generic and Katzen Landcruisers, centered Msta-B and hand-mounted RPG-7. KTN starts with the Gepard model. Static reimport passed. In game check national Landcruiser selection, artillery movement and RPG hand placement and flash timing.

## 2026-12-27 - Southern Feline League - Claude Code

PRL content reworked, untested in game: one invitation per member, The South Ascendant (PRL_event.8), Felinean States (autonomy_felinean_state, 20% of the factories, leaders kept) or Growlzi's Gambit. All warlords now reach war targets through subjects and faction members (lok_herzlands_war_reach). Also flank wars on AUR and MEW from 106 and, for the confederation, PRL_relocate_to_katown. Test with "Debug: Southern League" (as PRL) and "Debug: Log War Reach". Test first: leaders a day after joining, releases as Felinean States, refusal wars, the homeland release.

## 2026-12-27 - Heavy fighters - Codex

Regular and jet heavy fighters use lok_f15c. Tactical bombers keep lok_b1. Check designer selection and map flight in game.

## 2026-12-27 - Amphibian reconstruction - Claude Code

One two-year mission now decides Amphibia (ACR_end_reconstruction): survival leads to the Socintern under the Kraksist Councils, collapse frees the zone as NKR. The final term and ACR_news.3 are gone. The dam takes 365 days. Not tested in game: both outcomes and the leader swap.

## 2026-12-27 - Smallest release first - Claude Code

The AI only releases the candidate with the fewest core states (lok_pick_smallest_fate_candidate, see LOK_release_effects.md). Parents such as ROQ and ACR come last with the land left over. Not tested in game.

## 2026-12-27 - Painter icon editor - Claude Code

The Focus Icon Generator has multi-selection, side stretching, text and freedraw layers, a layer scrollbar and its own Undo/Redo. Tests pass, not yet tried by the user. See painter_data/MODLOG.md.

## 2026-12-27 - Herzlands stage 5, countries - Claude Code

Built and untested in game: Realize Our Regional Identity (splinters included), Uniter paths of CLE, KTW, HYP, NEU, MEW, PRL and SIL, HYP's march, spirits for CLE, PAW and KTW, united names. National decisions are in lok_herzlands_country_decisions.txt. FRA is shelved behind lok_fra_content_is_enabled. MEW no longer attacks OST, and attacks LIO and MEO in 106 without the pact. Open: AUR and TAI proclamations, claim lists from the painted maps, AUR focus weights.

## 2026-12-27 - Mech rework - Claude Code

One leg module, tank_legged_locomotion (+50% cost, -40% armour, -20% reliability), replaces the four leg types. The four walker techs are gone: sp_land_walker_prototypes unlocks the module and all four mech battalions. The terrain bonuses from those techs are gone too. New placeholder role icon in role_icons/lok_walker_role.dds and frame 4 of land_equipment_role_icons.dds. Not tested in game: the role list, production icons, project output and the NMI, PER and ROQ starting walker.

## 2026-12-27 - Herzlands collapse complete - Claude Code

A Uniter below 0% war support now collapses for real. New since the engine test: events for enemies, other Uniters and living warlords (lok_herzlands.2, .19 to .21), cores and claims for splinters at the fall, Regionalist spirit for all of them, ships only for sides with a port. The prototype is gone. Splinter civil wars were removed again on request: every dead nation rebels in a connected block of 1 to 4 cores around its capital with its original tag, 6 infantry and 6 motorized divisions per state. Land outside the Herzlands returns to its original owner, a dead one is released in peace (lok_return_land_outside_herzlands). A collapsing Uniter that surrenders disappears without a peace conference (lok_fell_herzlands_uniter), other Uniters get a normal one. AUR_event.40 and .41 start the same collapse, and the flag exempt_from_warlord_collapse_mechanics keeps AUR out of the war support pressure. To The Bitter End blocks training and halves army stats. Untested in game, results are the "herzlands collapse" lines in game.log, look for FAILED.

## 2026-12-27 - Herzlands campaigns and demands - Claude Code

The collapse test works in game, stages 4b to 4e can be built. Sides now get 3 garrisons per state. Katzen infantry models for AKR, BLM, KTV, KTW and PMB, also for infantry_equipment_0 (with KKH and KVK). Uniter campaigns take 60 days, warn the target and avoid players. Regionalists demand partial claims first (lok_herzlands.16 to .18). Not tested in game: the models, the demand and the campaigns.

## 2026-12-27 - Puppet colours, engine test - Claude Code

Stage 1 of plans/puppet-colors.md is built and untested: debug decision "Test Puppet Colors" (lok_debug.24), log lines under "puppet colour test". Do not build the generator before the user has reported the results. Special puppets will opt out with the country flag exclude_from_dynamic_puppet.

## 2026-12-27 - AI navy crash - Claude Code

The crash in the first game days (15 crash folders since 2026-12-13, offset 11433824) came from the AI navy. The base game's ENG task force templates still loaded and used battle_cruiser, removed on 2026-12-13. KEP hits it when planning a naval invasion. Overrode the 14 country templates in common/ai_navy/taskforce and fleet with empty files. validate_naval_designer.py now rejects unknown ship types. The user played past the crash date without a crash. Collapse rivals that win take the original cosmetic tag. PMB has two different colours in colors.txt (lines 414 and 444), cosmetic.txt uses the second.

## 2026-12-27 - SP artillery - Codex

Installed woodland PLL-05 and 2S3 models for light and medium artillery. Blender reimport passed. Check scale and firing effects in game.

## 2026-12-27 - Chassis artwork - Codex

Used 144 x 56 design icons with increasing IFV, MBT and Siegebreaker sizes. Preserved original bare chassis dimensions and added Prototype equipment names. Check unmodified chassis and saved variants side by side in production.

## 2026-12-27 - Equipment profiles - Codex

Installed 24 side-profile equipment defaults and 12 tank chassis research images. Verify new designs and the four Kaisertech variants in game.

## 2026-12-27 - Thundermaster charge - Codex

- Rebuilt lok_thundermaster with muted armour, rabbit muzzle and a two-handed running attack. Build attack, --idle and --run with build_thundermaster.py before export_thundermaster.py. Reimport passed grip, lunge, discharge and loop checks. Runtime untested.

## 2026-12-27 - Herzlands warlords, second pass - Claude

- The user played NKB as a debug Uniter and saw no conquest decisions: they were limited to SIL, MEW and PRL. Now every Uniter has them except AUR and TAI while their content runs.
- The strife ends weekly for all warlords at once (lok_check_herzlandish_strife), no decision any more. Three warlord spirits, one per type, cancel war support loss from war. Events lok_herzlands.5 and .6 mark the start and end of the weekly loss.
- POT is a warlord. The scripted CLE and PAW wars are gone. Debug decisions: assign all types, split Elwin for good (lok_debug.22, SIL disappears). Untested in game.
- War decisions need a border with the target, except MEC and NAV from listed coasts. Others stay visible for Regionalists only.
- The end of the strife and reunite_herzlands remove the katzen_collapse spirits for free.
- Hover lag of reunite_herzlands and move_capital_to_katown: their state loops moved to the hidden events lok_herzlands.8 and .9.
- Lag with visible claim wars: their highlight searched the 282-state array for every state on the map. Fixed, validate_performance.py now checks highlights. Not measured in game.
- Stage 4a, an engine test of the collapse into paired civil wars, worked in game (2026-12-27). 4b to 4e are built.
- Check in game: has_offensive_war must cancel exactly the -20% of an offensive war. Open: what to do with a Regionalist that never reaches 80%, see the plan.

## 2026-12-26 - Thundermaster in-game trial - Codex

- thundermasters now uses lok_thundermaster_entity. PLR Royal Thundermaster Guard starts in Greater Bunville. Revert the sprite in common/units/paluush.txt to infantry to disable. Build both studies with agent_tools/build_thundermaster.py then run agent_tools/export_thundermaster.py. Four PDX clips reimported. Runtime scale and lightning untested.

## 2026-12-27 - Herzlands warlords, stages 2 and 3 - Claude

- Untested in game: reunite_herzlands now needs a Uniter at peace, weekly war support loss of fighting Uniters, war support for states taken, annexed or lost, and three war decisions in herzlands_unification_cat (30 days of preparation).
- Test with the debug decisions "Become a Uniter" and "Become a Regionalist". War support below 0% does nothing until stage 4, which the user wants more chaotic than the prototype.
- Open: 11 older scripted wars between warlords overlap with the new decisions, listed in the plan.

## 2026-12-26 - Herzlands warlords, stages 0 and 1 - Claude

- The five old types are gone. A warlord is Ambivalent, Regionalist or Uniter, set only through lok_herzlands_effects.txt (see its .md). Plan: memory/plans/herzlands-warlords.md.
- Until stage 5 nobody becomes a Uniter: SIL, MEW and PRL turn Regionalist on day 1825. The user still owes the claim lists, only CLE and PAW have one.

## 2026-12-26 - Test game fixes, AI construction and mechs - Claude

- Read from a text save (ROQ_109_08_19_14 NB). Beaten KKN, FOD and TEM lose their cores. Releases give the releaser its cores back (this is how ROQ lost 818 264 228 1431 1432). 846 and 261 joined the natural borders.
- PROTOTYPES, untested in game: lok_construction_ai.txt (power plants no longer eat all construction, air bases), supply_building tag on supply_node, three NAI defines, role mechs (mechs_generic): divisions of medium_mech only, never mixed with tanks by user decision, for countries with light_walker_locomotion.
- Open: CRA, IRT and other nations start without railways or hubs, which the AI cannot fix from nothing. Peace leftovers: cheaper conference costs plus LOK_peace_remnant_effects.txt (lok_peace.2 and .3), untested in game.

## 2026-12-26 - M16 prototype - Codex

- agent_tools/build_m16.py imports the credited low_poly_m16.glb M16A2. Shared infantry and vehicle riders use MG animations and lok_m16_mesh. ROQ keeps its own gun. Generic and Katzen idle and generic MG firing pose rendered. In-game combat untested.

## 2026-12-26 - Portraits and names for the Antarctic breakaways - Claude

- Generic portraits: WHA and EHA use Species_21 (Haranian), KIP Species_1 (Katzen), FEN, JAA and ULA Species_12 (Loxian). PEN is left without any on purpose.
- Name lists: KIP copies the shared Katzen list, FEN, JAA and ULA copy KUS (Loxian). WHA and EHA share a new elven-inspired Haranian list at the end of misc_names.txt, marked `!`. Nothing tested in game.

## 2026-12-26 - Performance pass - Claude

- decide_fate_of_nation and return_occupied_cores_to_puppet use lists refilled weekly by lok_update_release_candidates instead of searching states every frame. Each occupier decides the fate of a nation once, for good. Later land goes through return_occupied_cores_to_puppet.
- Strategic resources are shelved: startup, on_state_control_changed and the stratres_screen interface, all marked SHELVED.
- on_state_control_changed checks for war once for all city news. on_weekly skips unplayable owners except AAA. State buttons cut from 36 to 16 in gen_state_actions.py. High Command button reads lok_khc_holds_member.
- New agent_tools/validate_performance.py. Details in plans/performance.md. Nothing tested in game.
- Repaired the failing checks: see-through WSF flag row, two tooltips without a line break, outdated asserts in validate_kusnurk.py and validate_playtest_repairs.py.

## 2026-12-26 - World war Stage 6, Roqualia changes - Claude

- Sudflusionien: BSS_our_place_in_the_world (from 106, if it did not collapse) asks for isolation (BSS_closed_borders, level 4 coastal forts) or openness (BSS_join_the_kw).
- Delaparte's takeover cores every state of global.roq_natural_border_states_array (59, the original list plus the states split off from it in July, without Tenetia, the southern Khaganate and the Unionstaat). State 324 moved to Pawtique; the Grand Federation and Reorganize the East now use its old land, 1431 and 1432. The southeast and Plaveta campaigns wait for the natural borders.
- Removed the access between ZETO and guaranteed nations. The guarantee and joining ZETO when attacked stay.
- Nothing tested in game. All six stages of plans/world-war.md are now written.

## 2026-12-26 - Stellaris portrait batches in the Painter - Claude

CHARACTERS > Generic Portrait Groups > Generate Batch from Stellaris. Renders base-game and mod portraits with numpy and Pillow, one look for all, results go to the generic pools as drafts. New stellaris_portraits.py, stellaris_batch_model.py, stellaris_batch_ui.py and test_stellaris_batch.py. The user generated portraits for Species 13, 22, 30, 31, 32, 34 and 49, in the usual generic folders; scientists and operatives have the vanilla role backgrounds. Nothing seen in game. CREDITS.txt needs an entry when mod art is used.

## 2026-12-26 - World war Stage 5, double releases - Claude

- Two ZETO members could both answer lok_peace.1 for the same nation and create it twice. The second answer now hands its land to the first nation (lok_add_to_existing_release). The monthly merge never worked: any_country_with_original_tag lacked original_tag_to_check. Fixed for all three rules.
- Roqualia: ROQ_demand_the_freistaat, Delaparte's takeover (ROQ_advance_delaparte, weekly on ROQ only), three campaigns, Third Great War news. ZETO guarantees Solakea (lok_zeto.20), guaranteed nations enter ZETO when attacked.
- The Steel Steppes Union uses faction_template_ssu and breaks up when ROQ is gone or a subject (MCF_dissolve_ssu, weekly on ZZZ). KUS_stand_with_the_ssu is in political_actions.
- New agent_tools/validate_solakea.py. Nothing tested in game. Next: Stage 6.

## 2026-12-26 - Nordkrabben starts the feud, name lists - Claude

- KKN, not FOD, has KKN_settle_amphibian_question: claims on all FOD core states, war together with TEM. The peace hook only annexes FOD (KKN_annex_foederation). KKN_establish_amphibian_colonization then founds the Katzkolonies once FOD is gone and KKN, its puppets or faction hold all FOD core states.
- KKN lost its cores because the colonies copied KKN and had them removed again. They now copy BPT and nothing removes cores. KKN gets its home cores last.
- common/names: every nation on the map has a list, no placeholders or doubles. The 103 silent_workhorse_<species> traits are random = no. New agent_tools/validate_names.py.
- Not tested in game. Check that the colonies have no cores on KKN land. Next: Stage 5.

## 2026-12-26 - World war Stage 4, Saru's duchy, two leaders - Claude

- ZETO: Novania is a member at start and leaves from 101 (NFS_leave_zeto), founds the Arikhanate from 105. Katteneiland federalises from 107 (KTN_federalize_zeto), one member per day, cosmetic tag BDR last. Releases by members become Bondsmandaats of the leader (lok_become_bondsmandaat) with the values of the vanilla supervised state, so they gain autonomy until they are free. Katteneiland fights Novania half of the time. The Arikhanate invites EUL, UST and PAN one by one (NFS_invite_to_the_arikhanate, 15 days, 180 days apart).
- decide_fate_of_nation asks through lok_peace.1 again, the AI too so that options can get weights. The lock deciding_nation_fate expires after 14 days with a visible tooltip.
- Saru starts as the Duchy with claims in the state files (startup duplicate removed) and proclaims the Grand Duchy (SAR_GRAND_DUCHY). Leaders added through Painter: SAR_Bonobo_Sun_Saru_I, INT_Stephane_Poussiere. INT_eu4_import_leader is kept but no longer recruited.
- LOK_news.7 now fires with the Grand Duchy decision, not when FMT falls. political_actions has lok_open_welcome_screen. World war journal decisions hide for nation_content_ended.
- Nothing tested in game. Next: Stage 5.

## 2026-12-26 - World war Stage 3 - Claude

Oshia: FRU and SAR decisions, events, effects, triggers and loc, Infernal Tithe, SAR_HOLY_OSHIA with placeholder flags, two peace hooks, SAR at war with FMT from the start, new agent_tools/validate_oshia.py. Also: progress gates of journal decisions moved from visible to available, lok_peace_decisions_cat merged into foreign_influence, Bobert only through create_country_leader. After the first test: Pyroclastic Vanguard, Saru's submission, The Rising Flame, spheres deal without a shared faction, state-based checks, live nation names in tooltips. decide_fate_of_nation releases at once because an unanswered lok_peace.1 blocked all later releases (seen in the autosave, cause of the unanswered window unknown). The corrections are not tested in game. Next: Stage 4, ZETO and Arivoejo.

## 2026-12-26 - World war Stage 2 - Claude

Amphibia: shared victory effects in ACR, FOD and KKN_effects.txt, NKR as reconstruction zone, FOD against KKN and TEM, three dynamic Katzkolonies, KRO alignment. NKR holdouts removed through the Painter store. New agent_tools/validate_amphibia.py. The user confirmed Stage 1. After the first Stage 2 test: colonies lose inherited KKN cores, DAW, BAZ and EUL are neutral, 1036 and 1536 start with KKN, TEM cores ENO, then 93, 1534 and 1535 also start with KKN, the feud waits a year for FOD_amphibian_stabilization, colony borders changed, and FKN_Zimmewrman is recruited by WSF_install_zimmewrman. The user set VOLUNTEERS_DIVISIONS_REQUIRED to 20. The last round is not tested in game. Next: Stage 3, Oshia.

## 2026-12-26 - World war Stage 1 - Claude

West Flusion recovery spirit, WSF_align_in_the_world, gated NWG/PRO/KOT wars, AI aid for claimants and two debug decisions. validate_wsf.py updated and passing. The user confirmed Stage 0 works in game, Stage 1 was confirmed later. Next: Stage 2, Amphibia.

## 2026-12-26 - World war Stage 0 - Claude

Plan and accepted answers: plans/world-war.md. Removed the Reclamation system and ACR kraksism decisions. Added the Socintern, KW and ZETO templates with lok_<name>_join effects, volunteers for five more ideologies from 10 divisions, and AI aid for the regional wars. Roqualia is passive until Stage 5. Not tested in game. validate_kusnurk.py, validate_playtest_repairs.py, the tooltip newline check and the WSF_communism flag check fail for reasons outside this change.

## 2026-12-24 - Painter audit - Claude

Audit and plans only, no Painter code changed: plans/painter-audit-20261224.md. An external edit to a drafted file blocks Painter Save until restart, and Discard does not clear it. Awaiting the user's choice of plan.

## 2026-12-24 - Error log fixes - Claude

Fixed the mod-owned errors from the 19:16 log: superregion loops (also in the Painter generator), CKG capital, FKN leader transfer, syndicalism icon, merries portraits, duplicate tank textures and ETH/SWI tank rigs. check_vehicle_models.py passed. Check the superregion map mode and LOK_WSF.10 in a new game. "No font with name" (blank) is unresolved, no source found in this mod or Toolpack. Existing check.py failures: tooltip newlines, WSF_communism flag.

## 2026-12-24 - Local Toolpack copy - Claude

The playset uses Toolpack without the Errors (2913150560), not Toolpack+ (2735339350). Fixed copy: ../Toolpack-LoK, outside this repo. Do not run apply_playtest_addon_fixes.py for Toolpack: its battle_cruiser_hull no longer exists here. Ship spawner (sst_design_ship) still uses vanilla hull techs. Verify with a fresh error.log after swapping the playset entry.

## 2026-12-24 - Painter Focus Trees - Codex

Native Focus Trees workspace with phase comments, effect templates and layout editing. All 15 definitions / 849 focuses round-tripped base positions in memory. Verify game appearance and tooltip timing manually. No real mod saves.

## 2026-12-24 - Credits window - Codex

Welcome > View Mod Credits opens the scrollable player panel via LOK_tutorial.10. Rebuild with python agent_tools/generate_credits.py. Static routing and source sync passed. Test scrolling and event return in game.

## 2026-12-24 - Walker joints and quadruped - Codex

Reinforced Battle Walker hip and shoulder joints. Added the 17,666-triangle quadruped for heavy_mech. Check both walkers in motion in game.

## 2026-12-24 - Battle Walker - Codex

Installed the 12,343-triangle woodland Battle Walker. Check stride, scale and twin cannon fire in game.

## 2026-12-24 - Woodland Leopard - Codex

Installed the 12,400-triangle woodland Leopard. Checked closed surfaces and connected parts on reimport. Verify the medium chassis preview and firing in game.

## 2026-12-24 - Siegebreaker - Codex

Installed the 12,060-triangle Siegebreaker with static tracks. Check the heavy chassis preview and firing in game. Leopard redesign remains preview-only.

## 2026-12-23 - Vehicle repair - Codex

Bradley at 0.67 with closed 11,210-triangle geometry. Apache rotor grey. Restored stock motorized/mechanized sprites and archived the custom assets in agent_tools/output/modern_units/shelved_ural_m113.zip. Retest Bradley viewing. Crash 190852 was an access violation with no model identified.

## 2026-12-23 - Woodland Bradley - Codex

Installed the 11,759-triangle Bradley with baked woodland camouflage at map scale 1.0. Check in-game size and detail at zoom.

## 2026-12-23 - Vehicle fleet - Codex

Installed seven CC BY models. Blender check_vehicle_models.py passed for all nine vehicles and 16 clip bindings. Check train spacing, rotor, aircraft scale and designer selection in game. Existing tooltip newline failure persists.

## 2026-12-23 - Leopard rendering - Codex

Repaired 2,286 near-parallel tangents. Use gfx/models/units/tanks/generic_tank_medium.mesh for the medium tech preview and doubled map entity. Check moving tanks for white squares and inspect Improved MBT Chassis in game.

## 2026-12-23 - Medium tank follow-up - Codex

Rebuilt Leopard tracks and turret shading, aligned idle and firing poses, and set Kaisertech MBT model explicitly. Test fresh starting variant and designer defaults on medium chassis 0-4.

## 2026-12-23 - Modern vehicle models - Codex

Added lok_leopard_2a6_entity for medium armor and lok_f16_entity for land and carrier small airframes. Mesh, locator, texture and animation reimports passed. Check designer selection, map scale and effects in game. Existing tooltip newline check still fails.

## 2026-12-21 - Circular moons - Codex

Applied projection 50, 40 Muno and 80 Xenon cells, 64 px MON and two six-part impassable rims. validate_map.py and validate_moon_map.py passed. Existing tooltip newlines and WSF flag still fail check.py. Check load, surface wraps and shipbuilding exclusion in game. Backup moon_map_20261221_170311_671074.

## 2026-12-21 - Painter substates and PLR - Codex

Painter Substates supports startup, control, acquisition and scripted plans. PLR grants HAR 204 and KAR 205. Paidi explicitly sets AuthDem. Fourteen tests and five in-memory renders passed. Check.py still reports tooltip newlines, the Loxian mesh and WSF flag. Verify controls and both annexations in game.

## 2026-12-21 - Kingdom claims and focus views - Codex

Rebalanced the 29-house claim roster and preserved all initial grants. The two founders start at 50% and recruits at 65%. Console events CKG_event.901 and .902 toggle the regional integration and conquest layers. Regenerated the thinner map inlay. validate_ckg and 20 estate tests passed. Check layer switching in game.

## 2026-12-20 - Kingdom estates - Codex

TAI coronation initializes Herzlandish Feudalism and 29 possible delegations plus Crownland. Test from before coronation. Compare a non-core state before and after transfer, then change approval and check local penalties. Verify regional grants and pending integration locks.

## 2026-12-20 - Localisation log fixes - Codex

Cleaned eight stray lines and restored 12 vanilla paths as header-only files.
All 13,256 logged key pairs accounted for. Layout checks pass. Existing tooltip
newline failure remains. Confirm error.log and text.log on next launch.

## 2026-12-20 - National attribute cleanup - Codex

Standardised indentation, removed obsolete banners and 82 unused KTZ character
keys plus the disabled Dietrich duplicate. Kaiser Kattail and Pawldrin remain
defined. Layout tests passed. Existing tooltip newline issue remains.

## 2026-12-20 - Geography name lists - Codex

Painter now syncs paired geography files for Katzen, Roqualian, Estalai and Basilisk.
KHC and MACHINE moved to misc_and_generated. All 10 name-list and 78 tool tests
passed. Real second sync clean. Scoped check only flagged existing remove_culture_group_18_tt.
Nine active VPs lack base names. Check alternate names in game.

## 2026-12-20 - Localisation, characters and interface - Codex

See rules/file_layout.md and lok.py paths TAG. Character definitions, sprite types
and English localisation reorganised. Painter and agents share routing and sorting.
Git comparison preserved 54,598 localisation rows, 297 characters, 11,761 graphical
definitions and 53 active GUIs. Painter 338 and tools 78 tests passed. Full check
still reports the existing tooltip, Kusnurk, mesh and WSF flag issues. Verify
portraits, focus icons, cosmetics and custom windows in game.

## 2026-12-20 - Repository layout - Codex

Moved tools and documentation into agent_tools and agent_configuration. Run python agent_tools/check.py. Map validation and tool tests passed. Original HEAD validators reproduced failures in moon map checksum, Kusnurk, playtest mesh and WSF startup flag checks. The protected .agents guide remains a legacy copy.

## 2026-12-19 - Mewtail recovery - Codex

TAI recovery replaces the old decisions. Verify the four payments, controller notice, free Meo bypass and party leadership before coronation.

## 2026-12-19 - Royal commissions and Zuspri - Codex

Royal service branches and the Zuspri settlement implemented. Estates validator and 19 replay tests pass. Verify ship lines and diplomatic replies in game. Global newline check flags unrelated remove_culture_group_18_tt.

## 2026-12-19 - Royal Army - Codex

Five 70-day army stages share (2,7). Coronation initializes 16 house profiles. Selection opens CKG_army.1 to .5 immediately. Check in-game previews, stockpile models, research uses and automatic replacement. Run tools/validate_ckg.py and tools/test_ckg_estate_counting.py.

## 2026-12-18 - Cat Kingdom Estates General - Codex

Petition draws now zero invalid weights and verify membership before dispatch. Advisor callbacks explicitly enter TAI scope. Registered 18 synchronized modifier tokens. External Toolpack errors remain separate.

Startup repair for the 19:55 crash: Mewry now uses direct advisor effects. Removed the unsupported inlay container property. Confirm startup in game.

Added escalating demands, three dynamic monthly petitions and a debug dispatcher. All 16 houses have influence factors and colored affiliations. Mewry alone uses the cabinet pilot. Test on a new coronation.

All 27 investment focuses now expose the actual rewards in explicit state scopes.

Implemented the Estates General, transferable Crownland, 16 houses and 27 regional positions. CKG_event.9 refreshes stages one hour after ordinary conquest/integration completion only. Removed the bypass and save recovery refreshes. All houses enter at 50% opinion. Founders get three local estates each. Thinned all 34 seat outlines. The chart groups supporters and opponents. Strict majorities for laws and new focuses, Overmighty penalties and weekly opinion tooltips are active. Removed the obsolete pre-coronation history call. The blue core and yellow periphery use starting state borders. Conquest checks and dashed links derive from tools/ckg_inlay.py. Coronation claims the global Herzlands states and changes TAI to uniter. Only six smaller tiles load in game because the full DDS exceeded MAX_TEXTURE_SIZE. Manage and seat tooltips share delegation strings. House decisions follow Pawlissier formatting. A separate majority line sits below the chamber. The hidden baseline cancels default PP and the coronation stability anchor. Verify the screenshot-derived inlay offset in game. Run tools/ckg_inlay.py to rebuild. Check in-game focus transitions, chart placement and economy on a fresh coronation.

## 2026-12-16 - Startup log repairs - Codex

Restored TEM capital 1315 and faction_members, synchronized siegebreaker_walker_chassis, removed the buildings EOF blank and widened bridges 20032/20035/20036/20056 without changing borders. Map validator passed. Existing Moon digest, tooltip newline and WSF_communism alpha failures remain. Verify on fresh launch against local error.log.

## 2026-12-15 - Land and northern sea consolidation - Codex

Applied Land_Exclusions preview to 765c5e1b4. 21,384 provinces, 63,968 unique borders. Kept all 1,476 active VP provinces and 44 fleet home bases. Reassigned 43 unit locations, rebuilt affected model slots, verified 3,223 port exits, rerouted 15 railway links and remapped crossing scripts. Map validator and 12 tests passed. Checks retain prior Moon export digest and tooltip failures. Startup validator also flags unchanged TEM capital 1514 owned by KKN. In game verify border rendering, unit models, ports and crossing routes. See DECISIONS for ID mapping.

## 2026-12-15 - Planetary sea split - Codex

500 to 2,085 planetary sea provinces. Verified unchanged land, space, small tiles and region masks against 0f817a2fa. All 3,328 port exits and 26 explicit spawns touch their assigned sea, all 45 fleet bases and 49 locations still resolve. Map, WSF and naval designer validators pass. Existing Moon export digest and one tooltip newline still fail. In game check fleet exits, Duuhr crossings, bridge rules, canal routes and speed.

## 2026-12-15 - Painter national spirit speed - Codex

Incremental Tk icon scan and picker batches, deferred new spirit choices. 65 tests passed. First form 4.03 to 0.92 s in hidden no-Save benchmark. Immediate icon access can still wait for the remaining scan.

## 2026-12-15 - West Flusion reunification - Codex

Added seven victory names and defeated claimant core removal, fixed popularity splits, Arlenisk Bridge for PRO, mixed deployments, models, voices and news art. validate_wsf.py passed. Asset comparison matched 69 voice pools, 112 model aliases and both pictures. Scoped check.py still reports the tooltip newline and WSF_communism flag failures. Verify cosmetic model and voice fallback and eliminated cores after victory in game.

## 2026-12-15 - Indexed mod lookup and static checks - Codex

See tools/lok.md for lookup, editing, generation, audits and benchmarks. Split
AGENTS.md into task rules, added 11 mechanic notes, refreshed CKG/TAI/TAK.
Seven fixtures passed, source links current, validate_ckg passed. Targeted
CKG mission audit found no advisories. Its global tooltip check still flags
remove_culture_group_18_tt in HEAD. No gameplay changes. Refresh mechanic
links with tools/mechanic_sources.py --write after moving definitions.

## 2026-12-14 - Eligible house draws - Codex

Monthly and debug draws now sample explicit eligible lists, skipping singleton rolls. Chameownix uses country events with a generic portrait. Added draw and offer logs. validate_ckg, event references and diff checks passed. Targeted check.py flags existing culture tooltip newline. Verify consecutive founding house offers in game.

## 2026-12-14 - Shared mission dispatcher - Codex

Removed 24 debug demand buttons and ten debug events. CKG_debug_dispatch uses the monthly draw and normal offers. Three Alice fallbacks remain. validate_ckg, event references and diff checks passed. Targeted check.py still flags the unrelated tooltip newline.

## 2026-12-14 - Crown Authority - Codex

TAI starts with 84 as Crownland. Manage Crownland reuses state actions and ID 113. CKG_increase_crown_authority is called by CKG_event.1.b and .4.c. Restored constitution offer at the Heart focus. Updated Borehole and AA eligibility. TAI overview regenerated. validate_ckg and diff check passed. Targeted check.py flagged only the unrelated culture tooltip at line 541. Verify the category display and state action in game.

## 2026-12-14 - Direct debug mission offers - Codex

Individual debug decisions call country events directly. Random debug draw also uses country offers. Monthly leader offers unchanged in normal play. validate_ckg and 24 offer checks passed. Targeted check.py flagged the existing culture tooltip newline. Confirm actual window in game with CKG_debug_mission_101 or event CKG_missions.3101 TAI.

## 2026-12-14 - House mission offers - Codex

Explicit Pawlliam, Alice and Meorner portraits. Removed resource gates from all 27 offers while keeping costs. Debug decisions hide acceptance previews. validate_ckg traced 24 buttons to offers. Targeted check.py only flagged existing culture tooltip newline. Verify portraits and resource shortfalls in game.

## 2026-12-14 - Restore forced estate redraws - Codex

Restored forced redraws on establishment and grant, with daily updates off. All 14 bursts of 104 Getting continent IDs matched the exact set of strategic regions containing sea provinces. Likely engine logging. Both files match HEAD. Targeted check.py passed validate_ckg and flagged the existing culture tooltip newline.

## 2026-12-14 - Norweskian Viaduct and bridge models - Codex

1903 starts WSF-owned and cored with level 5 rail. Removed its project and
news.31. Startup places all seven spans in WSF scope after the log reported
None. Map, WSF, model/reset and rail checks passed. Scoped check.py still
flags tooltip newlines, Loxian mesh and WSF flag. Verify models on a new start.

## 2026-12-14 - Estate redraws and cooldowns - Codex

Removed both forced substate redraws after 104-line log bursts. Daily redraw may lag while paused. Explicit TAI scope for leader offers, 16 literal cooldown flags, 24 issue guards and 48 PP rewards updated. TAI overview regenerated. validate_ckg passed, targeted check.py reported the unrelated culture tooltip newline. Verify paused grants and 180-day lockouts in game.

## 2026-12-14 - Painter flag setups and ordering - Codex

Country flag designer reorders tabs and saves standalone flag_setups/<name>.json with embedded masks. All 36 test_countries tests passed. Manual layout check remains open.

## 2026-12-14 - Cat Kingdom houses and missions - Codex

Added Clatz, head transfers, estate moods, paid refusals, 16 land and eight unique missions. Restored automatic thresholds with replacement PP penalties. CKG_debug_dispatch runs the normal draw. Regenerated TAI overview. validate_ckg and mission reference checks passed. Targeted check.py flags culture tooltip, KUS marker, Loxian mesh and WSF flag. Verify transfers, marriage, mission counters and tier swaps in game.

## 2026-12-14 - WSF victory and KOT - Codex

Replaced KJG with KOT, moved Max Katzburg and the two species assignments, and updated the four claimant governments. LOK_WSF.12 arms victory directly. Country on_weekly checks WSF_active_claimant and dispatches news using WSF_claimant_id. No conclusive runtime error in the latest log. Static WSF checks and a parsed simulation of 256 claimant subsets and 8 news routes passed. Scoped check.py still flags tooltip newlines and WSF_communism.tga. Verify news and journal access within a week of the last rival falling in a fresh campaign.

## 2026-12-14 - Painter country flag emblems - Codex

Country flag designer reads personal alpha masks from painter_data/custom_emblems on browsing and offers four built-in shapes. All 35 test_countries tests passed. Manual folder opening remains unchecked.

## 2026-12-14 - WSF breakaway repairs and Kotijgrad - Codex

The game log rejected PARTY/COSMETIC/CAPITAL and skipped LOK_WSF.6/.8/.10. Replaced with literal setup. LOK_WSF.17 runs on each new claimant an hour later for ROOT war targets and fixed Katzen deployments. KJG secedes on day 3, final uprising day 17. No KJG reclamation. validate_wsf and validate_interceptor_constellation passed. Scoped check.py only reports the existing tooltip newline issue. Verify all splinters, deployments and wars on a fresh game after day 17.

## 2026-12-14 - West Flusion civil war - Codex

WSF_events and WSF_effects replace the old journal collapse and Droogian intervention. NWG/PRO secede peacefully, then seven claimants join WSF in two waves. ZZZ checks for a winner after day 16. VAR now receives the Droogian species idea. See countries/WSF.md.
Static validate_wsf.py passed. Scoped check.py passed WSF, CKG and interceptor checks but still reports the culture group 18 tooltip, KUS marker, mesh and WSF_communism flag failures seen before this change. Verify day 16 wars, transfer rounding, victory and ultimatum responses in game.

## 2026-12-14 - Noble house missions - Codex

Added mandatory monthly Pawlissier and Chameownix assignments in CKG_politics_cat
with six character events and debug buttons. See CKG_missions.md and TAI.md.
validate_ckg.py, mission wiring and farm capacity checks passed. check.py flags
the existing remove_culture_group_18_tt newline. Verify portraits and deadlines in game.

## 2026-12-14 - Crossing crash repair - Codex

The 12:27 crash log showed invalid STATE parameters and railway parse errors
for 1911. Switched all crossing helpers to explicit state scopes with yes
calls and native create_entity blocks. Static checks passed for seven projects,
debug resets, rail paths and 19 spans. Scoped check.py reports the existing
tooltip newline issue. Retest Paluushian after restart and check the new log.

## 2026-12-14 - Flusion crossings - Codex

States 1903-1911, provinces 21522-21545. Six new projects plus Solakean
share finish effects in LOK_crossing_effects.txt, news LOK_news.31-37.
Arlenisk, Western Kastra and Northern Crabpsian start open. Map validation,
ID checks and static route, rail, model, port and access checks passed.
Scoped check.py also flagged the old moon export hash (already differs in HEAD),
culture group 18 tooltip, CKG category, WSF flag and Loxian mesh. Check naval
routing, level 5 rails and model alignment in game, especially the world seam.

## 2026-12-13 - Amphibian pockets - Codex

Applied MAP VIEW TOO. Static reparse verified 102 ACR, 36 NKR, 8 ENO and 10 FOD marked provinces, all 421 land placements and grace scopes across 32 states. NKR uses 1487 and NKR_1936. ACR air wing moved from contested 227 to 266. check.py flagged unrelated tooltip newline, validate_startup passed history then failed WSF_communism.tga. Verify pre-start control, locked deployments and supply grace in game.

## 2026-12-13 - Amphibian front - Codex

Restored c6af924b ownership and control within the 96-state ACR footprint. WAC untouched. FOD capital 1519, TEM 1514. All 287 divisions on contact provinces, including KKN on allied FOD soil. Province changes proposed only. Static bitmap, border, core, OOB and diff checks passed. Scoped check.py flagged unrelated remove_culture_group_18_tt, validate_startup passed history then failed on WSF_communism.tga. Verify allied KKN deployments in game.

## Canal construction - Codex (2026-12-13)

Economic decisions open Kattenburg (LOK_news.29) and Felindaltenkat (.30).
Debug toggles skip rewards/news. No map changes. ID, state coverage, cancellation,
tooltip and diff checks passed for canals. Scoped check.py still flags existing
culture group 18 tooltip and Loxian mesh issues. Verify naval rerouting and
world news after completion in game.

## Cat Kingdom houses - Codex (2026-12-13)

Filled 103/106/112 branches and updated claims including 101. Replaced house GUI
with Manage/Summon decisions. Debug event CKG_nobles.<ID> for all 16 houses.
Natural .106/.112 invitations follow settlements by 30 days. See TAI.md.
validate_ckg.py, static claim/slot/province checks passed. check.py reports
existing culture tooltip 18, KUS marker and Loxian mesh failures confirmed in HEAD.
Follow-up to 15:50 log: removed unsupported parameter blocks from estate
checks, arrivals and TAI rebel general generation. Guard array removals.
validate_ckg.py passed. Recheck fresh startup and coronation log in game.

## Militarist Resistance - Codex (2026-12-13)

Removed TAI approval. TAI_opening.5-.7 announce paths (empty descriptions
for authoring). .8/.9 resolve the eight-state decision. Take Down Militarists
ends resistance peacefully or fires the same revolt as .9. Weekly WS stays
at -0.20%. Static layout, subset modeling, CKG, startup and interceptor
checks passed. Scoped check.py still flags culture tooltip, Kusnurk and mesh
issues plus three old TAI keys. Verify retry, lock and rebel transfers in game.

## Tailsbaden rebel references - Codex (2026-12-13)

TAI_opening.4 logged undefined local event targets. Each dynamic country now
gets states, leaders and forces inside its creation block. TAI stores the
Front ID until the second block finishes declaring the three wars. Parsed
scope references, 5/7/1 ownership and all three war pairs checked statically.
validate_ckg passed. Scoped check.py still flags the unrelated tooltip newline.
Next verify event TAI_opening.4 as TAI from a pre-split save.

## Tailsbaden opening - Codex (2026-12-13)

Elliaw and TAI start authdem. TAI_opening.1 through .4 replace the opening
PP reward and administration review with the report, two hearings and the
double-pledge crisis. See countries/TAI.md for routing. Static checks passed
for both orders of all four choices, the 5/7/1 state split, all three war
pairs, sprites, TAI tooltip endings, layout and validate_ckg.py. Scoped
check.py still flags remove_culture_group_18_tt (unchanged in HEAD) and lists
three old TAI localisation gaps. Next verify the long event text, leaders,
colours and unit transfers in a fresh TAI campaign.

## Startup log repairs - Codex (2026-12-13)

Corrected BSS localisation and all 13 text.log conflicts. The renamed naval IDs
are lok_light_plating_1..3 and lok_strike_battery. Fixed duplicate light hull
windows, the mine tech category, AI tender production and Blast Plate fitting.
Registered the two defence tokens and max_strength_factor. Removed dangling
KUS mission calls and the parked CKG exclusion. TEM now starts in 1315.
Static checks covered all five affected designs, mission references, ownership
and collisions. CKG, interceptor and naval validators passed. Scoped check.py
still reports the unrelated culture tooltip, KUS flag and Loxian mesh checks.
Next check fresh error.log and text.log after starting a campaign.

## Naval Support research and Kaisertech - Codex (2026-12-13)

Renamed six hulls, their shared variants and 848 starting references across 33
fleets. Naval Systems links all support rows. Shifted the year headers to
100–112 AKA, used small engine and reactor graphics and added project-only
lok_fleet_auxiliaries and lok_fleet_replenishment before their upgrades.
validate_naval_designer.py passed. Checked seven 64 px icons, year positions
and eight DLC layouts statically. Scoped check.py still flags the unrelated
remove_culture_group_18_tt newline, KUS_nuked_state and Loxian mesh checks.
Check connector rendering and both project awards in game.

## Railgun Emplacement - Codex (2026-12-13)

Removed railway_building_1. The Gotterdammerung land project now requires the
Heavy Electromagnetic Howitzer and is the sole unlock. Shortened English text
and set barrage range to 1,200 km in emplacement_gun_ammo.txt.

Static checks passed for the vanilla project chain, range, other stats, loc
references and git diff --check. Scoped tools/check.py flagged only the existing
state_core_threshold_set_100 newline. Verify the range overlay and DLC visibility
in game.

## Naval command and logistics - Codex (2026-12-12)

[Implementation](plans/naval-command-and-logistics.md). Level 8 construction
requirement retained. NAV starts with a DLC-gated HQ in Pawmuda and FOD with a
supply hub at Katlantropa. Fixed tenders, replenishment, damage control, new
invasion limits and naval AI restored. Escort carrier branch removed. GAL moved
to 1374. IZW’s 13 ships removed. Refreshed GAL and IZW overviews.

Naval validator passed (40 orders of battle, 1,537 ships and owned home ports).
Map validation, atlas comparison, plan links and git diff --check passed.
Scoped tools/check.py still reports the known state_core_threshold_set_100
newline, missing KUS_nuked_state marker and playtest repairs mesh assertion.
Check Pawmuda’s level 5 exception, DLC combinations, AI tender assignment,
convoy costs and effective invasion caps in game.

## Modular naval designer - Codex (2026-12-12)

[Implementation and cost table](plans/navy-designer.md). Migrated five hull
files, 101 modules including six cores, Navy and Naval Support, six blueprint
layouts, AI, doctrine rewards, focuses and starting fleets. Option 8A retains
47 Fleet Cruisers at 18 heavy attack. Keep battlecruiser_supremacy as the
internal spirit key and ship_armor_bc_* as light armour only.

python tools/validate_naval_designer.py passed (28 modular, 3 fixed, 1,550
ships, 56 AI targets, 6 named modular rewards). ID checks, git diff --check
and sprite reference checks ran. Refreshed AUR, KUS and TAK overviews.
tools/check.py on the naval file set reproduced baseline failures for the
state_core_threshold_set_100 newline, validate_kusnurk.py missing marker
and validate_playtest_repairs.py mesh assertion. Next in game verify the
fixed ships, project access, reactor fuel and refits, Pythagoras before its
project, starting orders of battle and AI design selection.

## Space AI and silent Orbital Rocketry grant - Claude Code (2026-12-07)

`lok_olc_ai` rewritten (plan `plans/ai-space-program.md`, all 8 questions answered with the
recommendations): AI space tier `lok_olc_ai_tier` from civilian factories, war rules,
satellite pick by need (interceptor vs nuclear enemies/neighbours, GPS/relay at war, spy with
an agency, solar on energy deficit, fewer points per completed tier), colony scoring by
resources/shortages/adjacency with contest and friend checks, search every 28 days, abandon
after 4 weeks clearly behind, upgrades lowest level first. Tuning: `ai_*` in
`lok_olc_constants.txt`; triggers `lok_olc_ai_*` in `lok_olc_triggers.txt`; `ai_will_do` on the
four space projects. Orbital Rocketry moved from the startup on-action to 214 history files
(not PLR/HAR/KAR/MUN/XEN; includes the untracked new EHA/FEN/JAA/KIP/PEN/ULA/WHA files).
Validation: new `tools/validate_olc_ai.py` passes; `validate_interceptor_constellation.py`
passes (startup check now checks history grants); check.py only pre-existing problems
(lok_culture tooltip, validate_kusnurk, validate_playtest_repairs); OLC `validate.py` baseline.
Not run in game: check that no popup shows at start and watch an AI's Space Program.

## Scripted resource bonuses replaced by vanilla modifiers - Claude Code (2026-12-07)

Removed `calculate_bonus_resources_from_modifiers`, dynamic modifier
`LOK_extra_resources_modifier`, the hidden event `LOK_tech.1` (and its four food-tech calls),
plus the custom modifiers `lok_mineral/food/oil/fissiles_resources_factor` (definitions,
synchronized tokens, loc). Every use now names vanilla modifiers:
`lok_mineral_resources_factor` became seven `local_resources_<res>_factor` lines (oil,
aluminium, tungsten, steel, chromium, fissiles, supertensiles; not rubber, energy or food).
The other three map one-to-one to `local_resources_food/oil/fissiles_factor`. The wonder modifier
slots 17/42 and `CKG_nobles_provide` read the same variables as before. The food state pass
(`country_food_consumption_states`, `lok_controlled_population_k`) moved into
`calculate_total_food_consumption`. New loc: food/fissiles gain efficiency; oil is now named
"Fossil Fuels Gain Efficiency". check.py: only pre-existing problems (lok_culture tooltip,
validate_kusnurk, validate_playtest_repairs mesh check). Not run in game.

## Event loc TODO list - Claude Code (2026-12-07)

New read-only `tools/event_loc_todo.py` lists non-hidden, non-debug events whose title/desc/option
loc is missing, empty, `PLACEHOLDER`-style or marked `#AI-Generated...`/`#TODO`; `--write`
regenerates the user's checklist `modding_documentation/event_loc_todo.md` (106 events, 20 files
at writing). Keys defined only in vanilla loc count as fine. The user asked to leave out routine
demand/offer events and their accepted/refused replies: those IDs are in
`tools/data/event_loc_todo_skip.txt` (add new ones there). No mod script or loc changed.

## Space resources: supertensiles, food, energy - Claude Code (2026-12-07)

Controlled space colonies now also return supertensiles, food and energy (`lok_space_res_*`,
summed in `lok_olc_resolve`, granted by `lok_space_exploitation`, counted in
`lok_has_space_gains`). The panel's Space Resources block is a 3x3 grid (group x 686, width 184,
cells 61 px apart). No moon state has these deposits yet (`sprinkle_moon_resources.py` only
places oil/steel/chromium/aluminium/tungsten/fissiles). check.py: only pre-existing problems
(lok_culture tooltip newline, TAI loc key from other work); OLC validate.py baseline only;
preview_gui schematic fits. Not run in game.

## BSS collapse tweaks + 7 new High Command members - Claude Code (2026-12-07)

BSS: claims on the 27 southern states; on collapse heartland states turn Haranian/Katzen
minority, Kipu Katzen only, the blimp carrier is rebuilt for Kipu, Kipu gets level 4 land/coastal
forts and AA. New Journal Entry `bss_hrn_reclaim_kipu`; Birthright now gives cores. South pole
decisions are in `lok_journal_entries_cat` (user moved them; no new category).
KHC: the user's GUI edits (1151x775 panel, 4 columns, no scrollbar) ported into
`tools/templates/lok_khc.gui.in`; `test_khc.py` now checks the roster fits the 700 px viewport
when there is no scrollbar (20 members = 672 px, a 21st needs a scrollbar or taller viewport).
New members 14-20: OST_Stron (Space Construction), KTW_Steve_von_Stevensson (Imperial Advisor),
FRA_Pawllas (Education Head), FRA_Pawlbert (Research Head), PTQ_Pawl_Birch (Megaconstruction),
PTQ_Strobel_Tarbel (Extraction Minister), SIL_Mark_Ungers (Warforge Overseer). The five new
characters are hired political advisors with new traits in `common/country_leader/lok_traits.txt`;
portraits via painter (backup `save_20261207_174358_486183`), Stron reuses his existing TGAs.
Static: check.py on changed files (only the pre-existing lok_culture tooltip and validate_kusnurk
items), validate_startup.py passed, KHC generator --check, test_khc.py 16 OK. Not run in game.
Unverified: `local_resources_supertensiles_factor` for a mod resource; "factory resource usage"
has no vanilla modifier, approximated with `production_lack_of_resource_penalty_factor`.

## Sudflusionien (BSS) collapse skeleton + KHC scroll layout - Claude Code (2026-12-07)

Plan, event tree and "events to write" list: `plans/bss-collapse.md`. New tags WHA EHA KIP
FEN PEN JAA ULA (painter one-off, backup `painter_data/backups/save_20261207_164054_379295`),
cosmetic HRN. 27 southern states demilitarized and lose the BSS core; successor cores added;
southern demographics Penguin/Loxian with Katzen minority. New files: `events/BSS_collapse_events.txt`
(namespace `bss_collapse`), `common/scripted_effects/BSS_collapse_effects.txt` (+ .md),
`common/decisions/BSS_collapse_decisions.txt` (in Journal Entries),
`common/on_actions/BSS_collapse_on_actions.txt`, `lok_bss_collapse_constants.txt`,
`localisation/english/BSS_l_english.yml` (placeholders). Kattman Pawburg (`BSS_Kattman_Pawburg`,
user portrait) recruited/hired by BSS; `BSS_Kattman_trait` now +15% special project speed.
KHC members 12 Dietrich (Intelligence Head), 13 Kattman (Esoteric Researcher). KHC grid columns
narrowed (template `tools/templates/lok_khc.gui.in`: slot 278, card 285) so the third column clears
the scrollbar; 13 members now scroll 146 px. Static: check.py on the changed files (only the
pre-existing lok_culture tooltip item and validate_kusnurk failing on a line absent from HEAD),
validate_startup.py passed, KHC generator --check, test_khc.py 16 OK. Not run in game.
Unverified engine points: `transfer_units_fraction` size via meta_effect, units to a successor
spawned in the same effect, `change_tag_from` while the old tag is being dissolved.

## Katzen High Command: every member showed Missing - Claude Code (2026-12-07)

All KHC cards read "Missing / Unknown Location": the owner checks used
`country_exists = OWNER` in character scope, which never resolves there (vanilla never
uses it). Replaced with `owner = { exists = yes ... }` in `lok_khc_effects.txt` and in
`tools/generate_khc_registry.py` (regenerated effects/triggers); `test_khc.py` now rejects
`country_exists`. This also restores the legacy member counters and `lok_khc_location_<id>`
snapshots taken at registration. Needs a new game. Static: generator --check, test_khc.py
(16 pass), check.py on the changed files (only the tooltip-newline item from other loc).

## Cat Kingdom noble houses round 4 (layout, tiers, Heart root) - Claude Code (2026-12-07)

All 16 house trees now use the user's Pawlissier layout (Ascendant = `_3`, needs 30 states;
`_1` Bolster / `_2` Elevate / `_3` Ascendant are taken by the player, only `_0` auto-completes).
Eight house slots. Königplan roots hang off the new `CKG_at_the_heart_of_the_herzlands`
(the user's Königplan edits kept; only the roots were patched). validate_ckg.py PASS;
check.py on the changed files only the tooltip-newline item already in HEAD. Not run in game.
`CKG_a_deal_with_alice` (commented out by the user) removed from `CKG_crush_silly_mechanists`'
prerequisites at the user's request.

## Release-after-war rework - Claude Code (2026-12-07)

Plan and audit: `plans/release-after-war-rework.md`; effect docs `LOK_release_effects.md`.
Release/merge effects moved from `LOK_scripted_effects.txt` to new
`common/scripted_effects/LOK_release_effects.txt`; triggers added to `lok_peace_triggers.txt`;
constants `lok_release_constants.txt`. `decide_fate_of_nation` now allows surviving nations,
hides for our own nation, highlights land, and checks `lok_released_nations` instead of subjects.
`return_occupied_cores_to_puppet` targets `lok_released_nations` (fixes federal KUS union members),
returns puppet cores + homeland array, highlights states, new tooltip
`return_occupied_cores_to_puppet_tt`. `lok_apply_release_style` (ROQ periphery, KUS union, default
puppet). Merges re-enabled monthly with three rules (fixed the temp-variable survivor bug, added
gov group/war/faction checks, overlord absorbs = new event `lok_puppet_management.4`). Vanilla
releases blocked (game rule default, defines, AI peace). Leak sweep `tools/release_leak_audit.py`:
guarded AUR law removal (`_economic.txt`, `_manpower.txt`) and the KUS Estalai recore; remaining
7 hits reviewed safe. `validate_playtest_repairs.py` now reads the new effects file.
Static: check.py on the changed files (braces, encoding, loc, tooltip rule all clean for these
edits); validator failures are pre-existing or other uncommitted work (validate_ckg,
validate_kusnurk, validate_playtest_repairs mesh check, lok_culture tooltip). Not run in game.
Unverified: `any_country_with_original_tag` without `original_tag_to_check` uses the scope's own
original tag (per docs); peace-cost x100 factor actually prices out every puppet/liberate.
Fix after first test: lok_peace.1 release option was never shown (also before this rework):
its trigger used `is_core_of = var:lok_pending_release_country` inside a state, which reads a
state variable. It now checks `any_of_scopes` over `lok_pending_occupation_puppet_states`.
Real-tag first release: if the nation does not exist and is not `cannot_release_as_real_nation`
(ROQ KUS AUR TAK TAI, in lok_peace_triggers.txt), lok_peace.1 brings back the real tag via
`release_puppet` trimmed to the pending land, `nation_content_ended`, `generic_focus`. Bound/merge
checks now use flag `lok_released_nation` (both kinds). Unverified: whether game rule BLOCKED
also blocks scripted `release_puppet`; the log line "real-tag release failed" shows if so.
User decision: any held non-core land stays releasable, not only land taken in war (AI may release in the first days).
Next: in game, two occupiers release one nation; free both and align ideology; check merges.

## State productivity regen fixes - Claude Code (2026-12-07)

Regen is now modifier-driven: `regenerate_state_productivity_modifier` adds
(`constant:lok_productivity.weekly_regen` + controller's `lok_country_weekly_productivity_regen`)
x (1 + state's `lok_state_weekly_productivity_regen`), capped at the gap to base, so
Reconstruction Funds (+100%) now doubles it. The 0.0005 line left the hidden base idea (now the
constant). Regen is skipped in weeks with newly damaged infrastructure (temp `lok_new_infra_damage`;
the old state-variable check was always 0). Removed the wrong clamp and the duplicate modifier
conversion from the regen effect. New `common/script_constants/lok_productivity_constants.txt`
(default/megacity base, weekly regen, infra divisor 100 = 1% per level, capture loss, modifier
clamp); megacity IDs moved to trigger `lok_is_megacity_state`. Loc for both regen modifiers;
both added to synchronized_dynamic_tokens. Static: check.py on the changed files; failures are
pre-existing or other uncommitted work (validate_ckg, validate_kusnurk, validate_playtest_repairs,
tooltip newline in lok_culture). Not run in game. Not done (user deferred): productivity floor,
drift above base.
Follow-up same day: `lok_state_productivity_modifier` now scales every resource except food
(`state_resources_<type>_factor`, list must follow `common/resources`); the old `local_resources = 0`
is gone. Tooltip shows the real regen rate from state variable `lok_state_productivity_regen_rate`
(`lok_calculate_state_productivity_regen_rate`: weekly, at game start, on Reconstruction Funds
start/end) and reads `FROM` for Current Productivity (was `FROM.FROM`).

## AI nuclear retaliation rework - Claude Code (2026-12-07)

AI victims owe `hits x weight x lok_nuclear_retaliation_factor` (min 1 per cycle, also when all
warheads were intercepted) via `lok_register_nuclear_strike` at the end of
`fire_thermonuclear_salvo`; `on_nuke_drop` bookkeeping removed. `ai_fire_nuke` rewritten: one
salvo per week, one type, at the best state (factories, silos, enemy divisions, minus own
divisions; priority divided by estimated warheads incl. defense overhead), sized so expected hits
after Superweapon Defense cover the debt; debt drops by actual hits. AI fires Sturmers; AI
retaliation creates no debt; debt dropped when no longer at war with an attacker. Variable
renamed `lok_nuke_retaliation_score` -> `lok_nuke_retaliation_debt`. Docs:
`common/scripted_effects/LOK_nuclear_retaliation_effects.md`. Static: check.py on the changed
files, only failures that are pre-existing or from other uncommitted work (validate_ckg,
validate_kusnurk, validate_playtest_repairs, tooltip newline). Not run in game. Unverified:
`if` inside `every_state_division`, `num_equipment@` per type for the AI's stock.

## Superweapon Defense as state modifiers - Claude Code (2026-12-07)

New state modifiers `lok_state_superweapon_defense` / `_factor` (lok_modifier_definitions.txt,
loc in lok_misc). AA +2 and Anti-ICBM Network +20 per level, Autonomous Fortification Network
(`stronghold_network`) +25% factor, all in building `state_modifiers`. `lok_calculate_superweapon_defense`
reads them; the factor multiplies flat state + controller country defense. Constants
`defense_per_aa_level` / `defense_per_anti_wmd_level` removed; `anti_wmd_desc` no longer lists
numbers. validate_interceptor_constellation.py updated (factor case added): PASS. Not run in game.
Check in game: building tooltips show the values; whether damaged levels still give defense.

## Cat Kingdom noble houses round 2 (feedback fixes) - Claude Code (2026-12-06)

Focus x spacing doubled; Königplans pruned to conquest focuses (15 more parked, 38 total);
blank trees + `CKG_unlock_house_<name>` effects for all 16 houses; overmighty reworked (no
outrage, new modifiers, events CKG_nobles.1/.2, State Action warning); house list rows are
single buttons (selection fix) with land share (red above 50%); Crown land = not held by an
accepted house, so conquered states are grantable. validate_ckg.py extended: PASS. check.py:
only the 3 failures already present at HEAD. Not run in game. No route to CKG_event.1
(absolute/constitutional) remains in the live tree. Fix after test: the house list value was named
`substate_id`; that temp hid the state variable in CKG_refresh_houses when run from a click
(all states counted for the clicked house). Renamed to `ckg_list_house`.

## Cat Kingdom noble houses + Königplans (phases 1-8) - Claude Code (2026-12-06)

CAT_KINGDOM_TREE rebuilt: six Königplans (44 old conquest focuses, coring effects and
Parliament gates removed) above ten house slots. House branches `CKG_<House>_<n>` move into
their slot with `offset`; empty slots show "Unrevealed Noble House". Pawlissier full (tier
spirits, The Nobles Provide, stewards, Punchiestadt ×2, Ascendant farm prod); Chameownix,
Kattensbach, Bayarn, Ludenclaw empty test trees; arrival events CKG_nobles.105/.107/.108.
Coring only via grants (60%, 40% if claimed); State Action grant-only with claim list; house
list = compact rows (select / summon). New `cat_food` tech category. 23 economy focuses
parked (CKG_parked_focuses.txt). Parliament/agendas/revocation disconnected, not deleted.
Static checks: validate_ckg.py (rewritten) PASS, check.py only pre-existing failures
(validate_kusnurk, validate_playtest_repairs, one tooltip newline; all also at HEAD).
Not run in game. Unverified: offset/allow_branch refresh after acceptance, complete_national_focus
right after load_focus_tree, research_bonus with a mod category. Plan:
plans/ckg-noble-houses-rework.md. Next: in-game test, then cleanup (phase 9).

## Solar Constellation, 10 tiers, constellation modifiers - Claude Code (2026-12-06)

Fifth constellation `solar` (tan, `§L`; -5% factory_energy_consumption per tier, shared cost
curve, event lok_olc.10). All constellations go to tier 10 (per-tier values unchanged). Tiers are
unlocked by base constants plus new modifier `lok_<type>_sat_max_tier` on techs (Solar base 0:
solar_power_generation_tech +4, _tech_2 +3, _tech_3 +3; others base 10). New modifiers: per-type
efficiency/cost/max tier, all-constellation efficiency and cost, `lok_olc_factor`, `lok_olc_flat`
(free OLC, used before factory OLC), `lok_ott_cost_factor`; all OLC modifiers have vanilla-style
names and `_desc`. Solar construction techs -25% tier cost, output techs +10% efficiency. Tier costs
recompute every update, also mid-tier. Panel 900x756 with a Solar row, legend entry, pie wedge and
"Requires Research" state. Static checks: validate_interceptor_constellation.py (extended) PASS,
olc validate.py baseline only, check.py only the pre-existing lok_culture tooltip newline. Not run
in game; unverified: custom modifiers inside technology blocks. Plan: plans/solar-constellation.md.

## KUS focus tooltip crash fix - Claude Code (2026-12-06)

Four crashes (2026-12-05/06) shared one stack; crash data log gave LastScript KUS.txt in
`KUS_ensure_we_can_strike_back`. Its two `add_equipment_production` used `creator = ROOT`
(error.log: "ROOT - is not in the tag list"; ROOT only works in `create_ship`) and no
`version_name`. Now: variant `name = "Gegenschlag"` (placeholder) and production uses
`creator = "KUS"` + `version_name`. `tools/validate_playtest_repairs.py` updated to match.
check.py: only pre-existing failures (validate_kusnurk.py KUS_nuked_state marker, one tooltip
newline). Not run in game. Open: KUS.txt `KUS_proclaim_new_kusnurk` has an `else_if` with no
`if` (~line 4106), so its follow-up events never fire.

## Painter: technology icons and folder libraries - Claude Code (2026-12-06)

GFX maker has a Technology type (64x64, sprites GFX_<name>_medium in
interface/zz_lok_tech_icons.gfx, no batches). "Use it as the icon of an existing technology"
names the icon after the picked tech and replaces its old sprite elsewhere. Image libraries
are the folders of painter_data/focus_icon_library (New library / Open folder / Refresh in the
picker). 328 painter tests pass; hidden-window smoke run; not run in game.

## KUS idea icons and white culture map colours - Claude Code (2026-12-06)

common/ideas/lok_KUS_ideas.txt: 13 national spirits (KUS_linguistic_centralization through
KUS_curtailed_persona_inc, incl. KUS_radiation_treatment_infrastructure and
KUS_eyes_towards_roqualian_sphere) sat inside `industrial_concern`; moved into `country`
unchanged. LOK_culture_map_mode.txt: the "no culture -> grey" fallback is last again, after
cultures 104-113 (it was adding 0.5 grey to them); painter set_map_color fixed to insert before
it. Culture 71 Crumblumbian (ex-"Galletian") is stored as near-white #FFFDE6 since April, not
a save bug. 324 painter tests pass; check.py shows only pre-existing problems. Not run in game.

## Painter GFX maker: cast shadow, hue/tint, import fit, speed - Claude Code (2026-12-06)

Layers gained a cast shadow, hue shift and tint; new outlines default to 0.5/0.5; imported
images and flags shrink to fit the icon; Load setup lists only the current icon type. Redraws
are 4-30x faster (masked layers, shape drags, rescaling) and drags update continuously. 323
painter tests pass; hidden-window smoke run; not run in game. Details: painter MODLOG.

## Painter portrait maker, relative masks, aligned portrait sprites - Claude Code (2026-12-06)

GFX maker has a Portrait type (156x210, grey gradient default background, no batches). Generate
asks new pair or replace an existing definition, then opens the portrait pair window with the
image, a generated small portrait and credit "Elowiny Kitbash". Layer masks can follow the layer
(default) or stay fixed on the background. interface/lok_leader_portraits.gfx is now column
aligned (whitespace only, tokens identical) and the Save formatter skips it. 315 painter tests
pass; hidden-window smoke run on a fixture; not run in game. Details: painter MODLOG.

## Painter moved to painter_data; agent docs and launcher - Claude Code (2026-12-06)

All painter code/data now lives in legacy_of_kattail_painter/painter_data/ (imports: sys.path
ROOT/'legacy_of_kattail_painter/painter_data'). Agent docs: legacy_of_kattail_painter/agent_documentation/
(read README.md first). Launcher: legacy_of_kattail_painter/Legacy of Kattail Painter.lnk (rebuild with
painter_data/make_shortcut.py). 310 tests pass; window/taskbar icon not yet seen by the user.

## Agent tooling for cheaper sessions - Claude Code (2026-12-06)

New read-only tools: `tools/check.py` (one validation command over changed
files; new problems only, HEAD problems shown as pre-existing),
`tools/focus_info.py`, `tools/id_check.py`, `tools/focus_layout.py`. Pure Python,
no ripgrep (in Claude Code `rg` is only a shell shim). `country_overview.py` now
assigns trees by their country selector (Cat Kingdom tree in TAI.md, CAT.md
removed) and lists other content prefixes (`CKG_` under TAI). Story notes added
to KUS/AUR/TAI/TAK country docs (drafted from focus text; user to correct lore).
Guide: dead `~/projects`, chaosx and mtth-skill references replaced, cost and
requirement examples condensed. AGENTS.md: guide duplicates removed, tool
pointers added. Entries before 2026-12-01 moved to CURRENT_STATUS_ARCHIVE.md.

Validation: each tool run on real IDs/trees; check.py negative test (planted
brace, `>=`, LF, missing BOM, duplicate and missing loc keys: all caught, then
deleted). Pre-existing validator failures at the time: validate_kusnurk
(`KUS_nuked_state` marker missing), validate_interceptor_constellation
(unsupported trigger `has_variable`), validate_moon_map (post-export change to
provinces.bmp). Not touched.

## Country-load crash - source repaired; engine retest blocked (2026-12-05)

Three native crashes today (_095813, _095913, _100043) have identical stacks and
error.log lines 130-131 warning that coastal provinces 21519/21520 have no nudger
port positions and may crash. Both were added by the December 3 filler subdivision
in impassable Jublio state 1902 / region 413. The bitmap scan confirms they were
the only coastal land provinces without naval-base placements. Prior map-validator
success did not cover unbuilt ports and must not be treated as proof of safety.

Added naval_base and paired naval_base_spawn positions in map/buildings.txt at
1916/2335 and 2427/2335 (world X/Z), height 9.70, pointing to bitmap-verified
adjacent sea provinces 21514 and 21510. State ownership/impassability and physical
map assets were not changed. tools/validate_map.py now requires naval-base model
positions for ALL coastal land, including impassable states with no built port.

Negative control: new validator failed on precisely 21519 and 21520 before the
map fix; repaired map passes. Also passed 12 existing map helper tests, Python
compilation, installed-game startup validator and git diff --check. No fresh-game
claim: Windows game launch was rejected with "Computer Use was not approved to use
hoi4". Next concrete action: restart HOI4, start a country and inspect the new log;
confirm the missing-port warnings disappear and campaign initialization succeeds.
Full evidence, commands and scope: plans/country-load-crash-20261205.md.


## Katzenursk playtest repairs - source applied; addon installation pending (2026-12-03)

User authorized all 35 catalogue groups after the audit. Applied KUS submarine
prototype/compliance repairs, launcher-scoped nuclear threat, one-pass native
retirement, persistent occupation country pointer, database PM roles on actual
characters, real MEW garrison spawns, NEU/PAW state coring, war/treaty guards,
generic reward and stability scale. High Command owner guards preserve dossiers;
generator inputs preserve authored labels/layout and restore functional scrolling.
Missing sprites/icons, Loxian material paths, event DDS mip metadata and 44.1 kHz
attack sound repaired. KRO capital is owned highest-VP Magnitokronsk (1045).
Six impassable filler subdivisions add provinces 21516-21521 within the same state
1902/region 413 footprint; definitions/coasts/adjacency/stacks synchronized. Thirty-
eight river pixels corrected, recorded with before/after hashes in map_repairs.json.

All 35 outcomes, exact files/IDs, decisions and command results:
katzenursk_log_audit_20261203/FIXES.md and repair_status.json. Earlier audit remains
historical. V-01 empty-icon producer still unproven: actual missing PAW/UMR icons
supplied; only a fresh engine log can establish whether all 5082 entries disappear.

Installed Toolpack+ and TFR music are outside writable roots. Prepared 39 source/
GUI/descriptor fixes and ten audio conversions, review.patch/manifest.json under
the audit's addon_fixes directory. tools/apply_playtest_addon_fixes.py defaults to
preview; --apply is the local installation step. Application to temporary copies
passes (49 repairs), repeat is a no-op (49 already repaired), ten converted audio
rates verified, 48 original installed input hashes unchanged. Do not claim the
installed addons were patched. No speculative engine-AI/front-summary changes.

Validation passed: validate_playtest_repairs, validate_kusnurk, validate_ckg,
15 High Command tests, nine agendas tests, four counting tests, 12 map helper tests,
generator --check, validate_map (max ID 21521; 20932 assigned; 413 regions; no X),
validate_startup (129 modern/83 basic equipment contexts), Python compilation,
30 changed HOI4 block/brace checks, BOM/header/duplicates, git diff --check.
Global localisation heuristic still reports 2286 missing candidates/8053 unused;
not a localisation-clean claim. No game/CWTools run. Next concrete actions: apply
the external installer locally and verify affected paths with fresh game logs.
Latest ideology mapping preserved; earlier F-2 Dominion design remains deferred.

## Bare English localisation audit - report only (2026-12-03)

Scanned 4,221 script/UI files and 106 English localisation files on the current
new-muno-xenon dirty checkout. 482 distinct missing-key candidates at 502 references;
these include dormant content and are not 482 confirmed runtime exposures. Main
repairs: TAI new-monarchy title/reward and heir requirement, DRO journal names and
requirements, called AUR/CKG/journal event text, PAW/FRA names, custom UI hovers and
research-bonus labels. No gameplay or localisation was changed by this audit.

Complete source-linked findings, repair order, uncertainty and excluded cases:
bare_localisation_audit_20261203/{README.md,candidates.csv,evidence.json}.
Read-only rerunnable tool: tools/audit_bare_localisation.py. Milestones:
plans/bare-localisation-audit.md. Generated lookup branches, GUI templates, debug
content, hidden references, data tokens, optional descriptions and normal vanilla
fallbacks are separate statuses. Do not equate every absent definition with bare UI.

Additional risks: called CKG text uses [FROM]; five faction strings call removed
vanilla GetCountryContinent; two authored localisation lines have malformed syntax.
The TAI house-entry stubs, old food/IPF spirits and several KUS opinion definitions
lack proven direct callers. No speculative text, deletion or renaming was performed.
Installed game is 1.20.1.0 versus descriptor supported 1.17.* / version 1.15.*;
vanilla fallback on the declared target and dynamic engine presentation are untested.

Validation: full scan parsed all files without exceptions; Python compile and CLI
help passed; CSV counts, source paths/line ranges, report links and source hashes
were checked. Concurrent High Command edits caused the first hash check to fail;
refreshed evidence retains the same findings. Task-owned whitespace checks passed.
Whole-worktree git diff --check reports unrelated trailing whitespace in
tools/templates/lok_khc.gui.in:133; it was left untouched. No game/CWTools run.
Next: implement the report's small mechanical/UI batch using approved visible text,
then playtest the exact hovers, decisions and event chains against a fresh log.


## Custom focus bypass audit - proposal only (2026-12-03)

Screened 780 custom authored focus definitions plus the 56-focus modified generic
tree on new-muno-xenon / e788fa5e2. Quote/comment-aware inventory includes mixed-case
UMR definitions; counts and balanced braces do not prove engine load/reachability.
23 straightforward candidates, 1 conditional candidate, 63 excluded/already-covered
near misses and 10 existing bypasses requiring review. No gameplay changes by this
audit. Full source links, exact IDs, per-focus inventory, source hashes and acceptance
matrix: focus_bypass_audit_20261203/{README.md,inventory.csv,candidates.csv,evidence.json}.
Milestones: plans/custom-focus-bypass-audit.md.

KUS A Lesson Well-Taught must require ownership of 293 plus every LMB/RQA core AND
peace with ROQ: normal completion also makes white peace. Do not bypass mixed
war/compliance, claim, research, sanity, estate or scripted-choice rewards. PAW's
three-state transfer is pure ownership; CKG has 13 pure declaration candidates.
FRA's NAV integration stages can use absence-only tests. TAK's exact civilian law
is a candidate; AUR's total-mobilisation law has a Herald sanity on_add callback.

Existing reward-loss risks include naval/landing research, FRA core 543, KUS core
claims, AUR sanity, TAK dam rewards, KUS forts and Quepler's untested PLA target.
Do not treat these as repaired. AUR's pure five-target declaration needs all five
targets resolved, not just one absent target. All 18 focus source files pass the
final independent brace scan; no structural defect is alleged by this audit.

Validation: full text/reference scan, source/core lookup, independent brace scan,
inventory/count/link/hash checks and documentation diff review. No game/CWTools or
gameplay-validator run for this proposal. Other work edited sources concurrently;
check evidence hashes before implementing. Audit-only diff checks pass; whole-tree
diff --check flags concurrent whitespace in tools/templates/lok_khc.gui.in:133.
Next: apply the reviewed narrow bypass
batch, then address reward-losing existing bypasses in a separate patch and playtest.

## Katzenursk playtest log audit — proposals only (2026-12-03)

Audited native 17:45–18:48 logs, gameplay 102.7.22–107.5.31, on current
new-muno-xenon / 7f2a8e1cb dirty checkout. No gameplay changes. Catalogue covers
all 12,078 timestamped error entries / 229 exact messages in 35 groups, including
external-provider diagnostics, cosmetics and informational summaries.
Report, precise source/log evidence, input hashes, complete counts and proposed
acceptance checks: katzenursk_log_audit_20261203/{README.md,catalogue.csv,evidence.json}.
Milestones: plans/katzenursk-playtest-log-audit.md.

Confirmed KUS reward failures: Unification compliance on states without resistance
(2), Strike Back missing local ballistic-submarine designs (2). Shared nuclear
threat effects run in state scope (124). Occupation target localisation fails
(874), but its cause and puppet-effect impact need reproduction. Other confirmed
defects: character retirement in character scope plus nested accumulating loop
(4,465); NEU coring helper called in country scope (80); MEW missing partisan
template/spawn errors (192); generic Secret Weapons missing spirit (79); obsolete
mobilisation idea (543); stability threshold 60 instead of 0.6 (4).

Fresh log supersedes the earlier CKG “source complete; engine pending” assumption:
all six scripted PM roles retain visible/available triggers and produce 24 startup
diagnostics. Database-gated roles on the actual characters are the proposed repair.
Do not treat these as fixed. Empty `_small` icon source (5,082) remains unresolved;
PAW/UMR missing focus icons are candidates, not a proven attribution. High Command
owner failure is also a candidate requiring tracing. Preserve those distinctions.

Validation: python -B tools/validate_kusnurk.py passed earlier-fix checks; startup
validator with installed --game failed on KRO foreign capital 1044, matching log.
Catalogue count/link checks and git diff --check passed; source hashes recorded.
No game launch/CWTools run, map edits, binary changes or fix implementation.
Next: implement the prioritized proposals if requested, starting with submarine
design initialization, launcher-scoped nuclear threat and compliance eligibility.
Previously deferred Dominion F-2 remains deferred; ideology mapping is unchanged.

## TAI / CKG agendas and actual PMs - source complete, engine check pending (2026-12-01)

User confirmed house state counts now work. Preserve unconditional clear/resize of
all tally caches, bounded lowercase iterators and private loop-break variables.
Founders retain the 6/6 starting-TAI split excluding capital 84; other estates keep
regional thirds. Revocation stays 50 PP, all-house -5 opinion, protected final state
and 30-day state cooldown. Compact rows and removed focus background remain.

Seven agendas implemented: Catburg regional +5/-2 grant bursts (no Crown-return
penalty); Kibbles weekly trade law; Purrsen strict <20% / >40% FACTORY-weighted Crown
power; Kattensbach no rival regional holdings; Pawlissier monthly owned-state farm
growth with ownership baselines; Ludenclaw nine excavation research bursts;
Chameownix regional +1 grants. Book icons expose bullet lists; weekly opinion
reasons say Agenda Fulfilled / Agenda Unfulfilled. State grants preview burst gains.

Six PM copies removed. Appointments transfer the actual TAI/FOD/CAT/MEO/FRA/LIO
characters, create and activate hidden-until-appointed head_of_gov roles, and update
High Command records. Dismissal removes only the PM role. Literal native effects
avoid unsupported argument blocks; dynamic advisor roles omit allowed. Estate
State Actions and establishment force-update LOK_substates_map_mode.

Validation: nine agenda model tests, four count regression tests, validate_ckg.py,
Python compile and diff --check pass. No fresh game/CWTools run; fresh campaign
recommended for PM history changes. Exact paths, IDs, accepted rules and limitations:
plans/ckg-house-agendas.md. Previous source audits/reports below are historical.

## Kusnurk free market (ancap) path: implemented; engine checks pending (2026-12-01)

Market Liberal (`democratic`) > 50% at Proclaim fires KUS_free_market.1 (flag
`KUS_free_market_path`). 19 focuses at x-8..x-3 / y+1..y+10 from Proclaim. The 15
democratic-only post-Proclaim focuses (Crown, Roqualian Alliance, Anti-Katzen,
Operations, Union and Flusiobalkan economy chain, Appease) now exclude the path.
New files: KUS_free_market_{effects,decisions,events,on_actions,scripted_loc},
ideas/lok_market_appeal_ideas.txt, cosmetic flags KUS_SOLAKATZEN_ENTERPRISE_ZONE.
SFTZ dynamic modifier `KUS_solakatzen_free_trade_zone` (vars `KUS_sftz_*`), synced
to Reshaping-the-World puppets by `KUS_sync_sftz` (hook in LOK_scripted_effects.txt).
Hooks: private-sector build loop in LOK_private_sector.1; trade/economy/conscription
law `available` lock flags; on_capitulation now releases BAS (ROQ guarantee, Kibbles,
food top-up) instead of the Roqualia flip, and PRL's fall to AUR sends KUS investors
(+10% Market Liberal). PRL_event.4 keeps Kibbles as a USF advisor.
Market Appeal: shared `lok_market_appeal_cat` (5 decisions) for KUS and the target;
globals `lok_ma_challenger_appeal`/`lok_ma_target_appeal`; 730-day mission resolves.
Persona event (.25) description is "PLACEHOLDER" for the user.
Validation: validate_kusnurk.py passes, braces, duplicate focus IDs/loc keys,
referenced loc keys, BOM/line endings, git diff --check. No game/CWTools run.
Unverified engine behaviour: meta_effect generate_character with scripted-loc trait,
start_civil_war states_filter, random_owned_state prioritize, release + immediate
promote_character in on_capitulation_immediate.
2026-12-01 follow-up: KUS_free_market.1 option B keeps Gemeetra (KUS_confederal_path) and
spawns the Enterprise Zone as a dynamic rebel (213, 1564, 1402, 1403; 45% forces); if KUS
capitulates, the rebel loads KUS_TREE with KUS_free_market_path. on_weekly_KUS was replaced by
the hidden self-rescheduling KUS_free_market.40 so a dynamic winner still runs the radar and
Red Meddling checks. Script advisor roles no longer carry `allowed` (engine error at PRL_events:121).

## TAI / CKG source audit (2026-12-01)

Audited current working tree on new-muno-xenon, HEAD 0208e1f83 (not the branch
named in root instructions). Gameplay was not changed. Full evidence, source
lines, 13-house matrix and ordered repair backlog:
plans/tai-ckg-content-audit.md.

14 TAI focuses, 68 CKG focuses (67 substantive rewards), 30 distinct CKG events;
all 82 focus icons and 13 house portrait references resolve to existing textures.
The restoration campaign is substantially authored; Estates General is partial.
Only houses 102/104/106/109/111 have normal focus unlocks; even those have incomplete
initialisation/assignment. Management only selects an ID; support has no approval
gates. The old category points to a commented-out GUI window. Assignment scopes a
temporary variable as TAI.substate_id_temp and hardcodes TAI cores; Purrsen raises
in state scope. NAV refusal calls the OST response; Meon uses an unsaved Purrsia
target; fallback actions reference nonexistent KTZ_local_heir. Local monarchy,
Klaus and status-quo follow-through remain incomplete. Scandal has no caller.

Validation: 18 coupled files pass quote/comment-aware brace checks; no duplicate
TAI/CKG focus IDs or CKG event IDs; feature localisation BOM/header retained and
relevant duplicate keys absent. Existing loc_analyzer functions invoked read-only;
false positives separated from actual missing keys. No game/CWTools run.
git -c core.fsmonitor=false diff --check passed; diff/stat reviewed, source links
resolve. Existing unrelated EOL notices only. No gameplay identifiers changed.

Next: repair assignment/initialisation and concrete routing/reference defects,
then finish management and agree the missing house roles/approval thresholds.
Existing puppet implementations are not proof of completed Estates integration.

## Kusnurk current ideology mapping: unitary SC, technocrat authdem (2026-12-01)

User supersedes prior mappings: nationalist/unitary -> social_conservative /
conservatism; technocrats -> authoritarian_democratic / technocracy; neutrality
reserved for a possible kingdom. Both unitary outcomes/leaders, all event support
shares and One People, One Government drift/tooltip follow SC. Jon's old 20 SC +
10 authdem support merges to 30 SC. 21 unitary focuses / 3 decisions require SC;
28 coup focuses/support/drift and Roko/provisional roles use authdem. Names,
party labels and 9 flag assets reassigned; neutrality has only the prior Kingdom
name/pre-Roko flag and a generic party label, no new kingdom mechanics.
All prior audit fixes and concurrent focus-icon work retained. Exact paths,
IDs, hashes and checks: plans/kusnurk-final-ideology-mapping.md.
Dedicated regressions and Python compile pass; all 5 event popularity totals are
100, 218 focus IDs/links resolve, BOM/newline/duplicate and source-byte checks
pass. Loc analyser current global snapshot: 2283 missing / 8049 unused; not a
clean whole-repository result. No game/CWTools run; F-2 remains deferred.
Next: fresh unitary/coup outcomes, decision/drift, cosmetic names/flags and later
gestalt checks. Older Kusnurk ideology mapping notes are historical.

## Custom tooltip line breaks: convention applied; verified in game (2026-12-05)

In-game test (lok_debug.99, now removed) showed custom_effect_tooltip lines get indent + text but
NO line break. Convention: custom tooltip loc ENDS with \n and never STARTS with one.
tools/fix_custom_tooltip_newlines.py --write fixed 508 entries in 30 English loc files and removed
the LOK_change_state_manpower_tooltip spacer (call + loc). Left alone: 26 tech advice tooltips and
state_core_threshold_set_100 (embedded in journal loc). Backup
legacy_of_kattail_painter/painter_data/backups/tooltip_newlines_20261205_215347. Run
`python tools/fix_custom_tooltip_newlines.py --check` after adding tooltips (exit 1 = breaks rule).
Plan: plans/tooltip-line-breaks.md. Verified in game on the KUS Isle of Nyan decision (user screenshot).

## Localized state names: painter-owned name lists; migrated, no game run (2026-12-05)

LOK_rename_state_effects.txt is now GENERATED by the painter (state_names_model.py) from
localisation/english/localized_state_names/names_<KTZ|ROQ|KUS|BASILISK>_l_english.yml and
legacy_of_kattail_painter/painter_data/state_name_lists.json; do not hand-edit those effects (non-generated
definitions such as create_petite_charles are kept). Rename effects only touch states that have
differing names in the list; missing names reset to default. Old state_names_/victory_points_
files for those 4 lists were removed (backup save_20261205_204857_769713). TAK and Petite Charles
untouched. Plan: plans/state-localized-names.md. Needs an in-game check with lok_debug.15-18.

## Painter icon generator: assign to existing things (2026-12-05)

Bespoke Generate can also point an existing focus / idea / decision / decision
category at the new sprite (opt-in box + searchable list); only that icon =/picture =
line changes, old sprites stay. 303 painter tests pass; Tk smoke run for all four
types, nothing saved. Nothing generated or assigned in the mod yet.

## Painter icon generator: national spirits and decisions (2026-12-03)

The GFX tab's Icon type dropdown now also makes national spirit (60x68,
gfx/interface/ideas, GFX_idea_ in interface/lok_ideas.gfx), decision (33x32) and
decision category (52x40) icons (gfx/interface/decisions, GFX_decision_ /
GFX_decision_category_ in the new interface/lok_decisions.gfx, created on first
Save), no shine sprites; separate background pools, Empty background, shared images.
297 painter tests pass; Tk smoke run staged correct files, nothing saved. No icons
generated into the mod yet; nothing in game.

## Focus icon sprites moved into lok_national_focus_icons.gfx (2026-12-01)

interface/lok_national_focus_country_targets_icons.gfx was merged into
interface/lok_national_focus_icons.gfx (446 sprites appended, 2218 unique) and removed;
the painter GFX tab and tools/generate_invasion_focus_icons.py write there now and let
the user pick the folder inside gfx/interface/goals. Older notes naming the targets
file are historical. No game run.
