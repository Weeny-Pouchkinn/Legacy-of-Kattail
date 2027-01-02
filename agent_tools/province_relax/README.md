# Province relax

Finds ugly provinces (thin arms, needles, sharp corners, noodles) and smooths their borders like soap foam.
Applied to the map on 2027-01-02. Nothing here writes to `map/`.

To start again from older map files, set RELAX_BASE to the folder that holds them (with a final slash).

Run from a working folder such as agent_tools/scratch/border_safe, which will hold P.npy, Q.npy and the .pkl files:

1. `python ../../province_relax/relax.py` makes the new map Q.npy (about 90 seconds).
2. `final.py` repairs four-corner points, wall gaps and detached bits. It prints what is left.
3. `report.py` and `side.py` print the effect on rail, rivers, states and borders. `list.py` writes fugly.csv.
4. `build.py STAGE` writes the changed map files to a staging folder, moves buildings and units, and runs validate_map.py there.
5. Back up, copy the staged files in with Painter closed, then run build_flood_water.py and every validate_*.py: scripts such as the CKG focuses list bordering states by hand.

Never changed: country borders at game start (owner_groups in common.py), water, the moons and space, provinces with a map model, crossings, canals, their ends and rails (special.py).
