# Exoskeletons, power armor and power motorized

Installed 2026-12-28. Not seen in game yet.

Tools: agent_tools/power_armor.py makes the models (extract fit paint shape, and render sheet for previews). agent_tools/install_power_armor.py writes meshes, textures and entities. Run it again after install_camo.py has changed a soldier or a nation's look.

## User decisions

- Tiers I and II: the exoskeleton without helmet and fingers, over the regular soldier of each nation. Tiers III and IV: the Heavy Soldier.
- Undersuit in the usual camouflage. Plates in the same camouflage, slightly darker and more muted, with contour lines like the vehicles. Imperial and grey nations get blue and grey plates. The exoskeleton looks metallic and is darker than the armor, to contrast with the uniform.
- The power armor has a black visor and a helmet wider and lower than the source (HELMET in power_armor.py).
- power_motorized wears the same armor beside its truck.
- The last power armor technology, exoskeleton_4, is an ordinary technology and only unlocks better power armor.
- No Meowrine model and no Meowrine project for now. The tool that built the model is kept locally in agent_tools/scratch/power_armor_meowrine.py. The user's download is heavy_trooper.glb.

## How it is built

- power_infantry and power_motorized have sprites of their own names. visual_level 0 to 3 are tiers I to IV: 0 and 1 the exoskeleton, 2 and 3 the power armor.
- Entities: TAG_power_infantry_N_entity and TAG_power_motorized_N_entity in gfx/entities/zzz_lok_power_armor.asset. The plain names show the exoskeleton.
- Meshes lok_exoskeleton_LOOK.mesh beside each soldier and lok_power_armor_COLOUR.mesh in gfx/models/units.
- Tiers I and II hold the M16, III and IV the coilgun, Roqualians their own gun. Roqualians wear grey.
- sp_lok_genetically_perfected_infantry is commented out in lok_projects.txt. superpowered_armor_tech has no place in the tree. To bring them back, restore the block, and give the tech no folder, because exoskeleton_4 has its place.
- GFX_exoskeleton_4_medium is a copy of the tier III icon until there is art.

## To check in game

- power_motorized has motorized_equipment as its transport, which has no visual_level. Its soldier may therefore always wear the exoskeleton.
- Small overlaps: Katzen and Roqualian backpacks against the frame.
