# Flooded Lower Crabspian Sea and Great Lake

HOI4 cannot change the sea level, so dismantle_katlantropa_dam gives states 183, 201
and 1319-1324 to WWW and LOK_spawn_lower_crabspian_sea (any scope) puts a water surface
over them. Entity IDs are 900001 (water) and 900002 (dam). The debug decisions lok_remove_katlantropa_dam and
lok_spawn_katlantropa_dam add and remove it, and the first runs the real effect. The area is still land for the rules.

flood_great_lake does the same for states 1022-1025 (LOK_spawn_great_lake, ID 900003). Only the
debug decision lok_refill_great_lake calls it, and lok_drain_great_lake undoes it. Another lake
needs a line in WATERS of the build script, a mesh and entity, and an effect like these.

- Build: `python agent_tools/build_flood_water.py`. `check` compiles the shader outside
  the game with Windows' D3DCompile and compares the installed files. Run the build after
  a game update (it copies the new pdxmesh.shader) or a change to the map or those states.
- gfx/FX/pdxmesh.shader is the base game file plus the effects PdxMeshLokWater, PdxMeshLokFoliage (Vasmar leaves) and PdxMeshLokGlass (Puffian helmets). Edit
  agent_tools/templates/lok_water.shader.txt, never the output. An error in it hides
  every model on the map. LOK_WATER_SPEED and LOK_WATER_BRIGHTNESS tune the look.
- The .dds of each water holds the seabed colour, the shore, the sea's reflection cube unrolled
  (meshes get a different cube) and how near the province lines are. surface() in the script
  describes the layout. The wave textures are the base game's lean1 and lean2.
- Lines have the two tiers of the sea. Thin ones between the lake provinces below, and a thick
  one where the water meets the open sea, as if it were its own strategic region. Like the
  game's lines they have no zoom limit but get fainter once thinner than a screen pixel.
  Matched to a screenshot at about 1.5 screen pixels per map pixel, where a real region line
  darkens the water by 36% and a province line by 9-12%.
- The depth colours come from the real sea near each water, not from the whole map.
- The build also adds a few lines to gfx/FX/strait.shader that make crossing marks inside these
  waters invisible, flooded or dry. The crossings still work. Placing the marks under the surface
  failed in game: they show through it. Run the build again after apply_moon_map.py, which
  rewrites that file.
- The water reaches REACH map pixels over the land to hide the borders the game draws on the
  shore. The province lines continue the borders of the lakes to the nearest shore.
- Entity IDs in create_entity must stay below 2,147,483. destroy_entity did not remove the dam
  under its old ID 9999998, probably because script values overflow above that. The dam also
  has `visible = katlantropa_dam_model_visible` (flag katlantropa_dam_dismantled) as a second
  way to hide it. Not yet confirmed in game. The bridges still use 99999xx.
- No effect removes a railway. set_building_level rail_way 0 is used, untested in game.
- The mesh's tangents hold its map position and the shader ignores the entity's own
  place, height and scale. Move it by rebuilding, not in create_entity.
- The dams are entities 900002 (Katlantropa) and 900004 (Great Lake), made by LOK_spawn_katlantropa_dam and
  LOK_spawn_great_lake_dam from the models of agent_tools/install_dams.py. Each has a visible trigger. In create_entity x and y
  shift the model from the middle of the province (east and north), z is the height, and rotation is in radians
  counterclockwise (base game ports confirm the direction for map/buildings.txt).
- Model textures: fill unbaked and underground texels with the nearest good colour, apply ambient shadow in linear light, and
  use a specular map whose blue (metal) is 0, or the model turns into a dark shape when zoomed out. Aim for the base game's
  brightness (about 100 to 130 of 255). install_dams.py check tests this at every mipmap level, and that no port stands on the Great Lake dam.
- The ports of 6499 and 7346 in map/buildings.txt and map/unitstacks.txt (types 19 and 20, ships) were moved off the Great Lake dam.
  7346 only touches the sea under the dam, so its unused port stands by the river. Regenerating positions would put them back.
- Mesh files hold (east, up, north), a left-handed space: write Blender's (x, y, z) as (x, z, y) and turn the triangles around.
- Map models need a high cull_distance in the pdxmesh and a high min_zoom in
  create_entity to stay visible when zoomed out.
- A map pixel in column c and row r is at x = c, z = 3071 - r.
- great_lake_filled.* in gfx/entities and gfx/models is the old Great Lake model, no longer used.
