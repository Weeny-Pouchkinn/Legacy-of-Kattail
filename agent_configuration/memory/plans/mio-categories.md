# MIO category names and icons (2027-01-01)

Installed 2027-01-01 (user approved both). The names are in replace/lok_research_l_english.yml.

## Icons

`python agent_tools/mio_icons.py` draws them all in about 12 seconds. Sheets in agent_tools/output/mio_icons: proposal.png (before and after), review.png, traits.png.
`--install` writes 65 category icons (lok_mio_*.dds), a mod copy of the base game's industrial_organization_department_icons.gfx that points at them, and 58 trait icons at the base game's paths.
Kept from the base game: support equipment, the anchor of general ships, convoys, harbours, the propeller, the armour plate and the shells.
Anti-tank versions, and the Siegebreaker and Atomic anti-air, have no model of their own. They show their tank with the base game's shell or crosshair.

## Names

### Equipment groups (the MIO tooltip, base game text before)

| Key | Before | After |
| --- | --- | --- |
| mio_cat_eq_all_light_tank | All Light Tank Equipment | All IFVs |
| mio_cat_eq_all_medium_tank | All Medium Tank Equipment | All MBTs and Atomic Tanks |
| mio_cat_eq_all_heavy_tank | All Heavy Tank Equipment | All Siegebreakers |
| mio_cat_eq_all_tank_destroyers | All Tank Destroyer Equipment | All Anti-Tank Vehicles |
| mio_cat_eq_all_carrier | All Carrier Ships | All Carriers |
| mio_cat_eq_all_cruiser | All Cruiser Ships | All Destroyers and Cruisers |
| mio_cat_eq_all_destroyer | All Destroyer Ship | All Frigates |
| mio_cat_eq_all_battleship | All Battleship | All Battleships |
| mio_cat_eq_all_small_plane | All Small and Carrier Planes | All Light Aircraft |
| mio_cat_eq_all_medium_plane | All Medium Planes | All Medium Aircraft |
| mio_cat_eq_all_large_plane | All Large Planes | All Heavy Aircraft |
| mio_cat_eq_all_cv_aircraft | All Carrier Aircraft | All Light Aircraft |
| mio_cat_eq_only_light_fighter | Fighter and Carrier Fighter | Light Fighters |
| mio_cat_eq_only_light_fighter_no_cv | Fighter | Light Fighters |
| mio_cat_eq_only_tactical_bomber | Tactical Bomber | Tactical Bombers |
| mio_cat_eq_only_strategic_bomber | Strategic Bomber | Strategic Bombers |

### Technology groups (mod file lok_research_l_english.yml)

| Key | Before | After |
| --- | --- | --- |
| mio_cat_tech_light_armor_and_modules | Light Armor Technologies | IFV Technologies |
| mio_cat_tech_medium_armor_and_modules | Medium Armor Technologies | MBT Technologies |
| mio_cat_tech_heavy_armor_and_modules | Heavy Armor Technologies | Siegebreaker Technologies |
| mio_cat_all_cas_and_modules | All CAS Technologies | All Light Bomber Technologies |
| cat_light_armor | Light Tank models | IFV models |
| cat_medium_armor | Medium Tank models | MBT models |
| cat_heavy_armor | Heavy Tank models | Siegebreaker models |
| cas_bomber | Close Air Support models | Light Bomber models |

### Organizations, designers and traits (base game text before)

| Key | Before | After |
| --- | --- | --- |
| generic_medium_tank_organization | Medium Tank Manufacturer | MBT Manufacturer |
| generic_heavy_tank_organization | Heavy Tank Manufacturer | Siegebreaker Manufacturer |
| generic_infantry_tank_organization | Infantry Tank Manufacturer | Infantry Support Armor Manufacturer |
| generic_cas_aircraft_organization | CAS Aircraft Manufacturer | Light Bomber Manufacturer |
| generic_mio_initial_trait_medium_tank_designer | Medium Tank Designer | MBT Designer |
| generic_mio_initial_trait_heavy_tank_designer | Heavy Tank Designer | Siegebreaker Designer |
| generic_mio_initial_trait_infantry_tanks_designer | Infantry Tank Designer | Infantry Support Armor Designer |
| generic_mio_initial_trait_cas_aircraft_designer | CAS Aircraft Designer | Light Bomber Designer |
| generic_mio_trait_light_tank_specialization | Light Tank Specialization | IFV Specialization |
| generic_mio_trait_medium_tank_specialization | Medium Tank Specialization | MBT Specialization |
| generic_mio_trait_heavy_tank_specialization | Heavy Tank Specialization | Siegebreaker Specialization |
| generic_mio_trait_close_air_support_expertise | Close Air Support Expertise | Ground Attack Expertise |
| generic_mio_trait_close_air_support_specialization | Close Air Support Specialization | Ground Attack Specialization |
| generic_mio_trait_anti_tank_rifle | Anti-Tank Rifle | Anti-Tank Launcher |
| mio_header_light_tank_department | Light Tank Department | IFV Department |
| mio_header_medium_tank_department | Medium Tank Department | MBT Department |
| mio_header_heavy_tank_department | Heavy Tank Department | Siegebreaker Department |
