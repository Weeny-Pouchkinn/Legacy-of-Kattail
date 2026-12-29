# Riesigerkatzenpanzer

Builds and installs the model, animations and effects of ultra_heavy_armor. Run from the mod root. WORK is a scratch copy of the sources:

    cp -r agent_tools/model_sources/riesigerkatzenpanzer agent_tools/cache/riesigerkatzenpanzer

## Change animations, cracks or effects

    python agent_tools/riesigerkatzenpanzer/rig.py WORK
    python agent_tools/riesigerkatzenpanzer/install.py WORK

- rig.py: bones, muzzle points, cracks, missiles and the idle, move and attack clips. It also decides when everything fires.
- effects.py: every particle effect and timeline(), which ties effects and sounds to moments of the attack.
- install.py: writes the unit folder, the two entity files and gfx/particles/vehicles/lok_riesiger_*.asset, and checks every reference.

Check with clearance.py WORK 0 to 3 (aircraft and missiles against the hull and each other), verify.py (reads the files back in Blender) and preview.py plus video.py. The preview only approximates the game's particles.

## Change the shape or paint

textures.py, build.py, bake.py, grade.py, geometry.py in that order, then the two steps above. Each names its command at the top. icon_render.py makes the side view that division_icons.py uses.

## Driving sound

engine_sound.py layers slowed base game engines and tracks over a generated earth rumble into sound/lok_riesigerkatzenpanzer, three loops of 16 seconds. Run it on its own. Volume is in the .asset file there.

## Rules learnt

- The game allows 50 bones a mesh. This one has 48, so parts that never move alone share a bone.
- Particles leave along the -z axis of their locator, so each locator is turned to look along its barrel. Aircraft that face backwards need theirs turned too.
- Cracks grow without a shader: each ring slopes down outwards, and raising its bone uncovers it from the inside out.
- The attack is a 20 second loop. Nothing in it may last longer, and first and last frame must match.
- The base game hides back faces. Flags and fins need both sides.
- Tracks are a second mesh with PdxMeshAdvancedAnim and texture_anim_speed in the entity.
- Size and place are SIZE, BACK and FIGHT_BACK at the top of rig.py. The hull is 21 units long, like the giant Tiger it replaced, and pulls back a further 4.5 to fight. It snaps there: blend times are 0, or it would slide.
- TG and AIR in rig.py say where missiles, rockets and aircraft fire hit, 12 to 15 game units ahead of the map position. The enemy stands about 10 ahead in a normal province and further off in big ones.
- Never put an x or z offset in a particle. The game turns offsets a quarter round from the direction of flight, so the flash lands beside the muzzle. Give it its own locator ahead of the muzzle. effects.py refuses such offsets.
- The hitbox follows the box round the stored mesh. Cracks are stored at a quarter of their size and enlarged by their bones, and the box in the file covers the hull only.
- Locators start with fx_, so none shares a name with a bone.
