# Fitted infantry previews

Run Blender 4.3 with io_pdx_mesh using `-b -P agent_tools/infantry_head_studies.py --`. Add `subset 1 5` to render only the two tailed soldiers. The scene always contains all ten. Switch both viewport and render visibility when changing collections.

For a new head, retain the Procione body and both helmet sections. Bind to `head` in rest coordinates and attach tails to `Hip`. Check the posed head direction before positioning cameras. The MG idle turns the face relative to the body, and a frontal view can completely conceal a long tail.

Resolve shared textures by basename across unit folders. The importer can leave empty image slots when a map lives outside the mesh folder. Verify the three used diffuse maps after packing and reopening the scene.

## Sculpted heads

agent_tools/yinjite_infantry.py replaces the first Yinjite study. MUZZLE sets how far the face protrudes (user decision: nearly flat, like the portrait). The head, helmet and chin strap are distance fields, so the helmet is cut round the ear lobes by subtracting them, and paint and contact shadows are worked out per texel.

Check that marching cubes triangles face outwards (positive signed volume) before painting or exporting. Inverted ones still render, but the skin comes out dark. The head bone turns at z 6.5, so centre the neck's blend to back_mid on that height and run it the whole length of the neck. A blend that sits only near the collar kinks. Keep the face, helmet, strap and barbels on one constant weight, or they distort. CALM gives the whole wide head a quarter of back_mid, which softens the tilt of the vanilla aim clip. Judge the neck in neck.png, not in the idle pose. DEPTH and NECK slim it from front to back and at the neck. CROWN and FACE lower the finished sculpt without touching the eyes (user decision: the head must not look tall, and the eyes stay wide open). The ear lobes are written straight out to the sides and rolled backwards by bend() and unbend(); ROLL is the radius (user decision: lobes curve back and take little width). Measure anything on a lobe (bowl, veins, helmet cut) at unbend(q), and the face at q. Remove the human's loose throat from the shared body when a new neck replaces it. Do not use mirrored decimation, it folds triangles.

YIN, DAW and BAZ use infantry_yinjite (SPECIES in install_camo.py). Its helmet is painted into the head texture, so lok_yinjite_head_diffuse needs its own _desert and _snow copies, and a _grey one named in the .gfx. After a change run the tool with `again`, `review` and `install`, then install_camo.unit_entities(), `install_power_armor.py entities` and both checks. Compare review_close.png: this neck blends over its whole length and holds in the crouch. The pose renders run one after another because io_pdx_mesh races on its settings file.

## Downloaded head studies

Run Blender 4.3 with `-b -P agent_tools/fit_downloaded_heads.py -- cache` to import the eight credited GLBs from Downloads, then repeat without `cache` to build output/fitted_heads/Fitted.blend. The intermediate sources.blend can be removed after rendering. Use `-- quick subset 1 4` for the Macaquian and Kapy only. Each run rebuilds the scene and replaces renders for the selected species.

Inspect source orientation and the posed silhouette in both front and side views. Apply the evaluated world transform before cropping a GLB, retain UVs by triangle corner and bind the result to the infantry rig. Check the original eye positions before adding extra pairs. Scan meshes can span several objects with different texture maps. Keep every piece intersecting the head and verify all used maps are packed.

## Sculpted heads

agent_tools/arivoejo_infantry.py sculpts the KAP, SMP and MUL heads after their leader portraits (BDR characters). Look up the leader portrait before modelling a species. The generic portraits can show another creature: species_44 is a horned one, while the Swamplands leader is a real platypus.

Measure thin shapes such as bills as rounded sheets. A scaled ellipse distance is far too small beside a thin section, so rounding or smooth joins make it flare sideways. Lean the neck back to y -0.19 at the collar, or its cut edge shows in front of the chest. Importing yinjite_infantry.py inside Blender runs its own job.

KAP and KPE use infantry_kapybara, SMP infantry_platypus and MUL infantry_mole. Transports, clips, places and sizes are the base game's (user decision), so add no offsets or custom clips. After changing a model run the tool, then its install step, install_camo.unit_entities(), `install_power_armor.py entities`, `species_infantry.py check` and `install_camo.py check`. Aim at the Procione's 8,600 triangles (14,500 with the exoskeleton).

Make the head and the neck separate parts. Keep the head rigid on its bone, and give the whole neck the weights of the nearest collar cloth, with its top hidden in the head. A neck bound to the head swings out over the back when the soldier crouches, and one blended between them drapes like a sack. Look at the crouch with `arivoejo_infantry.py crouch`, since standing poses hide this. The helmet on these three sits further back and tips up (PIVOT, BACK, TIP) so the face shows.

agent_tools/macaquian_infantry.py shows how to add a species without copying the pipeline: import arivoejo_infantry, register the tag in NAMES, SKINS, TAILS and PAINTS, and set OUT and TRIANGLES. Lay a tall face on its back to use loft(). Paint thin grooves by their distance seen from the front, since the reduced mesh and the groove's own depth otherwise hide the line. Use paint and quick while tuning colours. SAR, FMT and ELC use infantry_macaquian. To give a new species to nations, add it to FITTED in species_infantry.py, FOLDERS in unit_layout.py and SPECIES in install_camo.py before the install steps, and compare entity_snapshot.py records from before and after.
