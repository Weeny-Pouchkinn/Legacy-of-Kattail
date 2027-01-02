# aircraft_paint.py

Paints planes in shared liveries and the helicopters in the land camouflage, on top of vehicle_camo.py.
It only reads the installed models. Sheets go to agent_tools/output/aircraft_paint.

| Stage | Does | Rerun after |
| --- | --- | --- |
| prepare | Reads the downloads in `IMPORTS`, unwraps each model, bakes shading | Changing a source model |
| parts | Lists the solid parts with their position and old colour | - |
| paint | Applies `LIVERIES` or the land `SCHEMES` | Editing a colour or a rule in `classify` |
| render | Renders the previews and icon views in Blender | paint |
| sheet | Builds proposal_planes_normal.png, proposal_planes_nuclear.png and proposal_helicopters.png | render |
| blimp | Draws blimp_icon.png from the blimp carrier model, bow to the right | - |

- Fixed-wing aircraft use the blue Flanker v7 for the Arivoejo tags (the ships' measure21 list). Herzlands and Katzen tags use Light Grey (user decision). All 4BO nations including WAC retain Soviet aircraft. Land Party tags also use Party aircraft. Others use Light Grey. Helicopters follow all land palettes.
- Old textures are not reused on painted surfaces, which is what removes roundels, tail codes and squadron art. They only help to find glass and engine openings.
- Installed aircraft have the nose at -z and y up. Check a new model's nose before writing rules by position.
- Downloads that stand on their wheels need a `CLOSE` entry: it takes off gear, ramps, stairs and hinged doors and puts lids over the openings. Check the result from below and in profile.
- Map length is mesh length times the entity scale, which an entity inherits from its source: 0.144 for base game fighters, 0.21 medium, 0.27 to 0.29 heavy. Use the real scales in any size comparison.
- Fins that lean outward count as underside on their outer face. Exclude them from `wrap_belly`.
- Rotor blades need `fit_thin`, or the icon crops them.
- Nuclear planes use the same model in the blue-grey livery with a trefoil on the tail fin (user decision). `MARKS` places it.
- `ICON_SIZE` and `ICON_FRAME` set the icon canvas. The A-10 and F-16 share one frame, so they are equally wide (user decision). The Viking is a little narrower, because its tall tail would reach the title. Every aircraft has one icon for the technology box and the production list (user decision). `ICON_CENTRE` sets its height for both. Planes fill a canvas like the helicopters'.
- Aircraft icons are 60 pixels tall and the base game's about 40, so a window that places them by the top-left corner shows them too low. Centre the icon in the window (`centerposition = yes`), as interface/airselectionview.gui does, and never shift the shared icons.
- `smooth` draws an icon at four times its size first. Without it, rotor blades break into steps and outlines look jagged, so every aircraft uses it.
- The Chinook and Viking previews borrow the Apache's skeleton. install_aircraft.py writes their real rigs: two rotor bones and three clips for the Chinook, the one-bone flight rig for the Viking.
- The Viking download is tilted, has 36,000 triangles and only vertex colours. `straighten` levels it, and its lettering is cut into the mesh, so outlines around it are removed.
- Normal planes wear `normal` on the map and the lighter `light` in their icons (user decision). `light` is mixed slightly warm, because the bluish sky light of the renders turns it into the neutral grey the user wants.
- This tool installs nothing, install_aircraft.py does. The blimp icon was copied by hand to gfx/interface/technologies/armored_blimp_carrier_equipment.dds. Never run it at the same time as vehicle_camo.py, because both use the same Blender add-on settings and cache.

## Installing

`python agent_tools/install_aircraft.py` writes the meshes and textures of the aircraft folders, their part of the entity files (unit_layout.md), LOK_aircraft_icons.gfx and the Chinook clips. It repoints existing sprites in place.

- `ICON`, `HELICOPTER_ICON` and `NUCLEAR` say which technology, colour and tier uses which model.
- `icons` redraws only the icons. The arrows of a production line cover everything beyond 67 pixels left of the centre, and `ICON_FRAME` stays inside that.
- Every aircraft sprite exists once without a nation (grey nations) and once per painted nation, spread over Technologies.gfx, LOK_miscellaneous_icons.gfx, LOK_aviation.gfx and LOK_aircraft_icons.gfx. `default_icons` lists the nationless ones of both trees and `check` compares them. Add a new fixed tier to `LIST_ICON`.
- `scripts` rewrites only text, `check` follows sprites to meshes, textures and icons. After a change to `NATIONS` in install_camo.py run `install_aircraft.py scripts` too.
- The old meshes and textures (f16.mesh, f16_diffuse.dds and so on) are the painter's sources, in agent_tools/model_sources/modern. Keep them.
- An equipment `sprite` is inherited by its later tiers. A tier 0 that flies another model needs its own `sprite`, and tier I needs the shared one again. Every tier and its equipment choices live in 01_lok_aircraft.txt. Tier zero uses the propeller planes in PROPELLER of install_aircraft.py, in every nation.
- The designer pools of 01_lok_aircraft.txt may only name equipment that exists in common/units/equipment. Names that only supply an icon go in DESIGNER_ONLY.

## Fixed-wing palettes

The game uses fixed equipment without By Blood Alone and the designer with it, so keep both right. Always generate country-prefixed models and both technology and production sprites. Designer pools only colour what is designed in the game: a scripted design takes no icon or model from them, so LOK_starting_aircraft_variants.txt names both for each paint. A nation only gets designs for the planes in its air order of battle, so rerun `scripts` after changing history/units (DESIGNS holds the design for each plane). `check` rejects an airframe tier that flies a base game model. Keep separate Light Grey model names so the country prefix cannot override an explicit choice.

Run python agent_tools/aircraft_palettes.py --palette flanker then python agent_tools/install_aircraft.py flanker for the blue set. Keep the same blue pattern underneath. Match the engine housings to the grey nose and tint both blue-grey on nuclear variants.

Run python agent_tools/aircraft_palettes.py --palette soviet then python agent_tools/install_aircraft.py soviet to rebuild and install only the Soviet set. The four nuclear aircraft keep the trefoil and blue-grey underside. Transport uses the unnumbered C-17 and scouts use the F-111F. `python agent_tools/install_aircraft.py planes c17` installs only the named downloads.

Run python agent_tools/aircraft_palettes.py --palette party then python agent_tools/install_aircraft.py party. Use the tank palette, patch shares and frequency across the whole airframe, including the underside. Nuclear aircraft add the trefoil. When palette names overlap, select the source material and icon jobs by aircraft family. Helicopters replace woodland and fixed-wing planes replace normal.

## Fixed-wing palette previews

Run python agent_tools/aircraft_palettes.py after the standard render. Use --sheet-only for cached renders. Sheets and equipment DDS go under agent_tools/output/aircraft_paint/palettes without installing assets.
Keep Light Grey as the default with normal map colours and lighter icons. Define alternate upper colours and patches in PALETTES. Nuclear versions retain the tail trefoil and use the nuclear blue-grey on the trim for Flanker or belly for Soviet. Both equipment and research use the same numbered icons.

Keep the complete nose cone grey on conventional and nuclear aircraft. Apply it after the belly mask so neither camouflage nor underside colour reaches the radome. For wrap_belly palettes, check intake walls, nacelles and ventral fins in profile and from below. Downward normals alone miss vertical surfaces. Use component IDs or local height limits per airframe and keep intake openings and exhaust metal distinct. Increase frequency for more patches without changing colour shares.

The Atomic Airframe is the Zvezda (`zvezda`). `python agent_tools/install_aircraft.py atomic` installs only that one, in its nuclear, soviet, flanker and party liveries. Its entity clones medium_plane_entity: a clone of another of our aircraft fails when that aircraft's file is read later in the alphabet.
