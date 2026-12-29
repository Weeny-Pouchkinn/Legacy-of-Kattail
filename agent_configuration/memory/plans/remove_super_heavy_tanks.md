# Remove super-heavy tanks and retain landcruisers

Implemented 2026-12-29. One counter sprite remains for the inherited division designer. The checks below describe the original scope.

Proposed 2026-12-29. Paths below are relative to the repository. Line numbers refer to the working tree at review time.

## Scope

No active chassis unlock found in mod technologies, special projects or history. The AI still has a dedicated design. Remove the entire family in one change, with no replacement unlock, bonus transfer or save migration.

| Unit in common/units | File | Equipment stem |
| --- | --- | --- |
| super_heavy_armor | super_heavy_armor.txt | super_heavy_tank |
| super_heavy_sp_artillery_brigade | sp_artillery_brigade.txt | super_heavy_tank_artillery |
| super_heavy_sp_anti_air_brigade | sp_anti-air_brigade.txt | super_heavy_tank_aa |
| super_heavy_tank_destroyer_brigade | tank_destroyer_brigade.txt | super_heavy_tank_destroyer |

## Implementation order

1. Recheck the working tree before editing. The SP artillery file already has unrelated changes. Coordinate overlapping edits. Capture the landcruiser project and surviving chassis, module and AI blocks for comparison.
2. Remove generic_super_heavy_tanks from common/ai_equipment/generic_tank.txt (2310). Drop only the four units' bonuses from technologies/artillery.txt and infantry.txt, design discounts from ideas/army_spirits.txt, chassis modifiers from country_leader/KTZ_traits.txt and ideas/lok_KUS_ideas.txt, and matching alternatives in scripted_triggers/00_scripted_triggers.txt and unit_leader/00_traits.txt. Check remaining OR lists and remove empty wrappers. Prune equipment_groups/mio_equipment_groups.txt, units/names/00_names.txt and units/equipment/tank_filters.txt under common.
3. Remove the four unit blocks above. In common/units/equipment remove the base chassis and its first model from tank_chassis.txt (1033-1214), the three role chassis and four equipment variants from x_tank_chassis.txt (174-200 and 2148 onward, by block). Remove the 12 corresponding entries from common/script_enums.txt (415-416, 545-547, 626-628, 673-676). Check for generated enum sources before editing.
4. Keep valid empty overrides for super_heavy_armor.txt and the already inactive tank_super_heavy.txt. The installed game has its own super_heavy_armor.txt and descriptor.mod does not replace all of common/units or equipment. Do not delete the overrides or broaden replace_path.
5. Remove obsolete designer mappings in gfx/interface/equipmentdesigner/graphic_db/00_tank_icons.txt and audit interface/subuniticons.gfx, Technologies.gfx and entity aliases. Remove only exclusive bindings. Check both English equipment localisation files and replace/lok_unit_l_english.yml for exclusive keys. Preserve human text and leave unused inherited strings alone where ownership is unclear.

## Protected dependencies

- Preserve sp_land_land_cruiser in common/special_projects/projects/land_projects.txt (359 onward), its rewards, land_cruiser_chassis and _1, land_cruiser_equipment_1, lc_* modules, cruiser walkers, AI designs, icons, models and ultra_heavy_* components. Keep archetype_super_heavy_tank_equipment as a picture key. It is also used at tank_chassis.txt line 1420, by the blimp carrier, ultra-heavy components and nukes.
- Keep tank_super_heavy_cannon (155 mm ETC Gun), both super-heavy turrets and their categories. LOK_NSB_armor.txt lines 23 and 159 enable modules independently. modern_tank_chassis accepts the turret category at tank_chassis.txt line 879. Other AI designs use the cannon at generic_tank.txt lines 1878-1977.
- Exclude standalone super-heavy artillery, mechs, railway guns, aircraft and naval armour. Never delete by substring.

## Acceptance checks

- Search uncommented definitions and references for all four unit IDs, each equipment stem with _chassis, _chassis_1 and _equipment variants, the AI design and land_super_heavy_tank. Include inherited vanilla files outside replaced paths and same-name overrides. Review remaining picture, sprite and localisation matches individually.
- Compare protected blocks with the captured baseline. Confirm the landcruiser project still unlocks its chassis and equipment (lines 462-477) and modern tanks retain their modules.
- Run python agent_tools/check.py with the edited paths, git diff --check and git diff --stat scoped to the change. Review the hunks. Leave in-game confirmation to the player. On a fresh start check the designer and division list, complete the landcruiser project and verify production, model and icon selection.
