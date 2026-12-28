# Modern cities and urban ground

## State (2026-12-27)

Installed, not seen in game. The user chose Paluush for PLR, HAR and KAR, fortress for the tags in is_herzlands_warlord, modern for the rest. Current reference: agent_configuration/mechanics/city_styles.md. The sections below describe the prototype and the map before installation.

## How the map draws cities

- Terrain palette index 13 is the only one with spawn_city = yes. map/cities.bmp picks the city group, map/cities.txt gives one mesh per distance to the city edge. cities.txt is still identical to vanilla.
- Urban pixels by group: 15 western 91,351, 0 asian 24,351, 1 french 17,479, 2 unciv 11,323. Group 0 has density 0.00001, so it probably draws almost no buildings (check in game).
- The ground is tile 10 (third row, third column) of the 4 x 4 atlas in map/terrain/atlas0-2.dds, with normals in atlas_normal0-2.dds. One tile spans 24 map pixels. Diffuse alpha is gloss, normal alpha is specular.
- colormap_rgb_cityemissivemask_a.dds tints the ground at 75%. Its most common colour under cities is forest green (46, 67, 27), so a new tile alone still looks green. It needs neutral grey under urban pixels.
- The alpha of the same file is the city light mask. Only 28% of urban ground is lit at night.

## Prototype

| Mesh | Role | Triangles | Height | Edge distance |
|---|---|---|---|---|
| modern_city_01 | suburbs | 154 | 0.17 | 1 |
| modern_city_02 | mid-rise and retail | 70 | 0.36 | 2 |
| modern_city_03 | business district | 130 | 0.56 | 4 |
| modern_city_04 | high-rise | 130 | 0.86 | 8 |
| modern_city_05 | skyline | 178 | 1.48 | 13 |

The vanilla western set uses 112 to 409 triangles, so this is lighter. All five share one 512 atlas and PdxMeshAdvancedSnow, with lit windows in the blue channel of the normal map. Exported meshes reimport and pass check_mesh_tangents.py.
A procedural farmland tile was tried and dropped: it looked worse than the current photographic tile.

## Paluush and Katzen sets

| Mesh | Content | Triangles | Height | Edge distance |
|---|---|---|---|---|
| paluush_city_01 | cottages, orchards, windmill | 178 | 0.51 | 1 |
| paluush_city_02 | town houses around garden courts | 198 | 0.33 | 2 |
| paluush_city_03 | market square, loggia, bell tower | 150 | 1.02 | 3 |
| paluush_city_04 | domed cathedral and palazzi | 232 | 1.14 | 5 |
| katzen_city_01 | barracks, pillboxes, gun pit | 200 | 0.38 | 1 |
| katzen_city_02 | slab housing, rooftop AA, AA tower | 266 | 0.79 | 2 |
| katzen_city_03 | command blocks, missiles, flak tower | 356 | 0.91 | 4 |
| katzen_city_04 | large flak tower quarter | 346 | 1.04 | 8 |
| katzen_city_05 | citadel | 442 | 1.29 | 13 |

- Each set has its own atlas and ground tile. AA mounts are oversized to read at map zoom. They are scenery, with no link to anti-air buildings.
- Majority Paluush states hold 1,265 urban pixels, all in group 1, which other species also use (17,479 in total). Majority Katzen states hold 47,733 of 144,504, 44,662 of them in group 15.
- Separate styles need new city groups in cities.txt, with cities.bmp repainted by starting species. The style belongs to the place and does not follow conquest or population change.
- Separate ground needs its own atlas tile. Tiles 3, 13 and 14 are unused on this map and palette indices 23 to 26 and 28 to 30 are undefined. That means new urban entries with spawn_city = yes in common/terrain and a terrain.bmp repaint. Untested, vanilla has one such entry.
- The game glows in the diffuse colour, so lit windows must be painted warm in the diffuse map.
