# ship_models.py

Simplifies downloaded warships, paints them in the fleet's grey and red, and draws preview sheets. install_ships.py puts them in the mod.

| Stage | Does | Rerun after |
| --- | --- | --- |
| build | Orients, simplifies and unwraps each ship, then bakes its colours and shading | Changing a source or its `SHIPS` entry |
| paint | Paints the texture | Changing colours, `water` or deck markings |
| render | Draws each ship and the whole fleet | paint |
| sheet | Writes the ship, fleet and icon sheets | render |

Limit build, paint and render with `--only NAME`. render also redraws the fleet.

- `water` is the waterline above the keel as a share of the ship's length. Everything below it turns red.
- `length` is the size on the map. `LENGTHS` lists the installed hulls on the same scale.
- Weld a textured ship part by part. Welding parts that only touch makes simplification tear the hull apart.
- `ICONS` lists every ship class. All icons, old classes included, come from one function so their borders match (user preference: a solid dark border of about two pixels).
- Capital ships keep the base game's blue mark beside the numeral (user decision). The mark is cut from its carrier icon.

# ship_camo.py

Paints the installed ships in the dazzle pattern of vehicle_camo.py for the nations with dazzle vehicles (Puffians only, no other camouflage on ships, user decision). Hulls are black below the water, not red (user decision). Without arguments it only draws the preview. `install` writes meshes, textures, icons and text, `scripts` only the text, and `check` follows the names. Run it again after changing a ship in install_ships.py or the dazzle nations in install_camo.py.

- A painted ship has a mesh of its own, because the carrier and the smaller ships share and mirror parts of their texture. `check` compares its bones, gun places and shape with the grey ship.
- `BANDS` sets how fine the pattern is on the map. Icons use the wider `ICON_BANDS`, or the pattern turns to noise.
- The mod has no ship pools in graphic_db, so TAG_<sprite>_entity picks the model and GFX_TAG_<technology>_medium the icon. visual_level adds its number: PUF_carrier_2_entity.
- Designer pictures and combat silhouettes are line drawings and stay the same for everyone.
- To rename a material's texture, match text fields only. A mesh also calls its point normals "n".

# install_ships.py

Installs the ships: exports each hull, gives it a base game ship's skeleton, and writes textures, entities, icons and combat silhouettes. `icons`, `scripts` and `check` run one part.

- Ships point their bow at -Z with the waterline at height zero. `check` reports ships that sail backwards, as the old carrier did.
- `TURRETS` hangs Missouri's turrets on the battleship's bones. The generic_battleship animations are copies with moved turrets. Guns in `GUNS` stay fixed and only flash.
- All carriers use the carrier sprite. visual_level picks carrier_2_entity (supercarriers) or carrier_3_entity (battlecarrier).
- Icon numerals and the letters of the silhouettes come from data/ship_silhouettes, never from installed icons.
- An equipment's `model = x` picks x_entity and beats the unit's sprite. Check it first when a class shows a base game ship. Super-heavies keep the base game's `super_heavy_battleship`, whose mesh file is ours, because `SH_battleship` did not work in game.
- The base game's submarine meshes store zeros as bones. Never use them as a skeleton: the ship becomes invisible. `check` finds collapsed bones.
- `repair` fixes the older carrier, frigate and submarine once and skips them afterwards.
