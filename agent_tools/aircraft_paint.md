# aircraft_paint.py

Paints every plane in one shared livery and the helicopters in the land camouflage, on top of vehicle_camo.py.
It only reads the installed models. Sheets go to agent_tools/output/aircraft_paint.

| Stage | Does | Rerun after |
| --- | --- | --- |
| prepare | Reads the downloads in `IMPORTS`, unwraps each model, bakes shading | Changing a source model |
| parts | Lists the solid parts with their position and old colour | - |
| paint | Applies `LIVERIES` or the land `SCHEMES` | Editing a colour or a rule in `classify` |
| render | Renders the previews and icon views in Blender | paint |
| sheet | Builds proposal_planes_normal.png, proposal_planes_nuclear.png and proposal_helicopters.png | render |
| blimp | Draws blimp_icon.png from the blimp carrier model, bow to the right | - |

- Planes never get national camouflage, helicopters do (user decision).
- Old textures are not reused on painted surfaces, which is what removes roundels, tail codes and squadron art. They only help to find glass and engine openings.
- Installed aircraft have the nose at -z and y up. Check a new model's nose before writing rules by position.
- Rotor blades need `fit_thin`, or the icon crops them.
- Nuclear planes use the same model in the blue-grey livery with a trefoil on the tail fin (user decision). `MARKS` places it.
- `ICON_SIZE` and `ICON_FRAME` set the icon canvas. The A-10 and F-16 share one frame, so they are equally wide (user decision). The Viking is a little narrower, because its tall tail would reach the title. Every aircraft has one icon for the technology box and the production list (user decision). `ICON_CENTRE` sets its height for both. Planes fill a canvas like the helicopters'.
- `smooth` draws an icon at four times its size first. Without it, rotor blades break into steps and outlines look jagged, so every aircraft uses it.
- The Chinook and Viking previews borrow the Apache's skeleton. install_aircraft.py writes their real rigs: two rotor bones and three clips for the Chinook, the one-bone flight rig for the Viking.
- The Viking download is tilted, has 36,000 triangles and only vertex colours. `straighten` levels it, and its lettering is cut into the mesh, so outlines around it are removed.
- Normal planes wear `normal` on the map and the lighter `light` in their icons (user decision). `light` is mixed slightly warm, because the bluish sky light of the renders turns it into the neutral grey the user wants.
- This tool installs nothing, install_aircraft.py does. The blimp icon was copied by hand to gfx/interface/technologies/armored_blimp_carrier_equipment.dds. Never run it at the same time as vehicle_camo.py, because both use the same Blender add-on settings and cache.

## Installing

`python agent_tools/install_aircraft.py` writes the meshes and textures of the aircraft folders, their part of the entity files (unit_layout.md), LOK_aircraft_icons.gfx and the Chinook clips. It repoints existing sprites in place.

- `ICON`, `HELICOPTER_ICON` and `NUCLEAR` say which technology, colour and tier uses which model.
- `icons` redraws only the icons. The arrows of a production line cover everything beyond 67 pixels left of the centre, and `ICON_FRAME` stays inside that.
- `scripts` rewrites only text, `check` follows sprites to meshes, textures and icons. After a change to `NATIONS` in install_camo.py run `install_aircraft.py scripts` too.
- The old meshes and textures (f16.mesh, f16_diffuse.dds and so on) are the painter's sources, in agent_tools/model_sources/modern. Keep them.
- An equipment `sprite` is inherited by its later tiers. A tier 0 that flies another model needs its own `sprite`, and tier I needs the shared one again. The model pools in 00_plane_icons.txt follow the same split.
