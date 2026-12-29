# Armored blimp carrier

Builds and installs the model with its planes, animations and effects. Run from the mod root. WORK is agent_tools/cache/blimp_carrier. The untouched model and the previous entity are in agent_tools/model_sources/armored_blimp_carrier.

    python agent_tools/blimp_carrier/livery.py
    python agent_tools/blimp_carrier/rig.py WORK
    python agent_tools/blimp_carrier/install.py WORK

- engine_sound.py: layers base game jets and propellers into sound/lok_blimp_carrier: three loops of 12 seconds, and three bursts for the moment it sets off. Run it on its own when only the sound changes.
- livery.py: the planes' pale paint. The normal grey one cannot be seen on the runway.
- rig.py: planes, flight paths (TRIP), muzzle points, clips and when everything fires. Prints the distance of planes to the hull and each other.
- blimp_effects.py: the Riesigerkatzenpanzer's particle effects, resized. Changes to those reach the carrier when install.py runs again.
- install.py: writes the unit folder, both entity files and gfx/particles/vehicles/lok_blimp_*.asset, and checks every reference.
- verify.py reads the installed files back in Blender. preview.py renders frames and videos. Its particles only approximate the game's.

## Rules learnt

- FIGHT_BACK in rig.py pulls the carrier back 4.5 to fight, as the Riesigerkatzenpanzer does (user decision). Only the Root bone moves. Targets and flight paths move forward by as much, so fire still lands on the enemy.
- Size: the carrier stands for about 300 m, and two planes fit side by side on the runway, but the parked pair stands at different points along it (user decisions). SCALE and PLANE in rig.py.
- Move order sounds are fixed in the game: infantry_move and vehicle_move are the only names in hoi4.exe, and no unit file can choose another. A sound at the start of the move state is the closest thing, heard when the unit sets off.
- Write a sound category's compressor as a block. `compressor = master_compressor` makes the game drop everything after the category (seen in error.log).
- A new sound needs a sound, a soundeffect and a category that lists it. Loops need the ends to meet, so everything in engine_sound.py works round the loop.
- The rules in agent_tools/riesigerkatzenpanzer/README.md apply here too.
- Muzzle points are read off the loose barrel parts of the model, so they follow the source mesh.
- The runway only opens ahead. Planes land towards the hangar and turn round behind its inner wall, out of sight.
- Planes come and go in a steady stream (user decision). All seven fly the same timetable, EVERY seconds apart, leaving along the left half of the runway and landing along the right. The two parked ones wait in the take-off lane, and the attack begins with them in the same places. The other five are already in the air or landing at that moment, so they appear at once when a battle starts: a steady loop has no empty first moment.
- Planes strike where the enemy stands, about 10 ahead (AIM), closer than the guns (TARGET, user decision).
- A unit shows the entity named after its sprite. A unit that borrows another's sprite changes when that model does.
