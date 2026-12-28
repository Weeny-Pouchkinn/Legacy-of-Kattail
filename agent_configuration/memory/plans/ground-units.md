# Armored cars, anti-air, artillery and weapon icons

Status 2026-12-28: installed after the user approved. Not seen in game yet.

Rebuild, one after the other: build_ground_units.py, vehicle_camo.py prepare paint render --only armored_car armored_car_missile aerocar anti_air, build_ground_units.py --install, weapon_icons.py, weapon_icons.py howitzer, install_camo.py. Preview sheets: build_ground_units.py beside, then scratch/unit_proposals.py.

## User decisions

- Warcar I to III share the turret HMMWV and its icon with numerals. The Aerocar has its own model.
- The anti-tank car uses the missile HMMWV, belongs to tier III and must be unlockable.
- Anti-air uses one launcher with two missiles for every tier, numerals I to IV, and stands next to infantry. No lasers in this line.
- Rifle icons I to III as proposed. infantry_equipment_4 becomes Early Coilgun, _5 becomes Assault Coilgun, one icon with I and II, and one coilgun model in the soldiers' hands.
- ROQ: Early, Improved, Advanced, Tuned and Harmonic Soundrifle for infantry_equipment_1 to _5, Roqualian gun icon with I to V, same stats and costs, very bland description.
- Coilgun model and icon: Sci-fi Gauss Rifle. Railgun model and icon: Sci-Fi Rifle Railgun (CC BY-SA 4.0, so our adapted mesh, texture and icon carry the same licence). Railgun infantry get their own model, other anti-tank tiers only icons.
- Artillery icons from the current howitzer with numerals.
- Railgun and coilgun dark grey with strong contrast, the coilgun without the model number lettering.
- Anti-air tier III is Laser-Enhanced SAM and tier IV Laser-Dual SAM. Mechanized IV and Katzyusha IV are Nextgen, cost no fissiles and do not mention nuclear power.
- Warcars III and IV share the rows of mechanized III and IV.

## How it was installed

1. Armored cars: rigs, clips and locators as in build_btr82.py. gw_, _1 and _2 at visual_level 0, anti-tank car 1, Aerocar 2, with armored_car_entity and its level entities. Nation colours from NATIONS, icons per nation.
2. Anti-tank car: define armored_car_at_equipment (archetype armored_car_equipment, parent armored_car_equipment_2) and add armored_car_at_upgrade as sub_technologies of armored_car3, as in the base game. Its line in common/script_enums.txt is active. Stats against the Advanced Warcar, in the base game's proportions: soft attack 12 (16), hard attack 14 (8), piercing 138 (80), speed 20 (22), cost 10 (8), one tungsten.
3. Anti-air: own sprite and entity for anti_air, anti_air_brigade and mot_anti_air_brigade, built like artillery_entity, launcher at 1.6 units per metre and 2.9 units to the side. Launch clip.
4. Coilgun in hand: _4 and _5 already use visual_level 3. Move infantry_equipment_3 to 2, then only the TAG_infantry_3_entity versions need the coilgun, so no level above 3 is needed. ROQ, PER, LMB and TAK keep the Roqualian gun.
5. Railgun in hand: anti_tank_equipment_4 already has visual_level 3. Add anti_tank_3_entity and TAG_anti_tank_3_entity, cloned from the rifle infantry of the same look with the railgun attached, so they hold and fire it like a rifle instead of the RPG-7 on the shoulder. Naming follows infantry_3_entity and the base game's GER_anti_tank_0_entity, but has to be seen in game.
6. ROQ names: ROQ_infantry_equipment_1 to _5 with _short and _desc, sprites GFX_ROQ_<technology>_medium. advanced_infantry_weapons and infantry_weapons_4 have no technology names of their own any more, so the technology shows the equipment name of the nation.
7. Icons for all technologies above. The upgrade technologies keep their pictures.

## Open questions

Left as they were until the user decides. The anti-tank car has the proposed stats.

- Descriptions of anti_air_equipment_3 and _4, which speak of pure laser weapons and a miniature reactor.
- infantry_weapons_5 still needs the nuclear backpack project, and the description of infantry_equipment_5 speaks of a nuclear backpack and depleted uranium.
- PER and LMB also carry the Roqualian gun: same soundrifles or not.
