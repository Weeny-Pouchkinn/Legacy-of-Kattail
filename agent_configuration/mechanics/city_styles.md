# City styles

Three sets of 3D cities, each with its own ground tile. The style belongs to the place and does not change with conquest.

| Style | States, by starting owner | terrain.bmp | cities.bmp | Atlas tile | Distance tiers |
|---|---|---|---|---|---|
| Modern | all others | 13 | 0, 1, 2, 15 | 10 | 1, 2, 4, 8, 13 |
| Paluush Renaissance | PLR, HAR, KAR | 23 | 4 | 13 | 1, 2, 3, 5 |
| Katzen fortress | tags in is_herzlands_warlord | 24 | 5 | 14 | 1, 2, 4, 8, 13 |

- KTN, SOB, NMI, WAC, BSS and KKN are modern. KAR has no urban ground yet.
- All three terrain indices are urban with spawn_city = yes. Paint new cities with the index of their style. cities.bmp already covers whole states.
- map/cities.txt, gfx/entities/lok_cities.gfx and .asset are written by the installer. Edit STYLES in the installer instead.
- The colormap is neutral under cities, because it tints the ground at 75%. Its alpha, the night light mask, is unchanged and covers only 28% of urban ground.
- AA guns on fortress cities are scenery.

## Rebuild

1. python agent_tools/city_styles/species_urban.py
2. python agent_tools/city_styles/modern_textures.py and sets_textures.py
3. Blender 4.3: blender -b --python-exit-code 1 -P agent_tools/city_styles/modern_build.py -- "<HOI4 install>", then sets_build.py the same way. Not both at once.
4. python agent_tools/install_city_styles.py. It is repeatable. Rerun it after changing state borders, starting owners, the warlord trigger or urban terrain. Use --check to verify only.

Vanilla never uses five distance tiers or several spawn_city entries. If the game rejects them, cut the tiers to four in STYLES, or put all styles back on terrain index 13 with one shared tile.
