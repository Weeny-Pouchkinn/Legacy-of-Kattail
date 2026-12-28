# vehicle_camo.py

Paints land vehicles and mechs in every scheme, then renders previews and matching icons.
It only reads the installed models and icons. Results go to agent_tools/output/vehicle_camo.

| Stage | Does | Rerun after |
| --- | --- | --- |
| prepare | Unwraps each model, bakes shading, transfers the old texture, writes a new mesh | Changing a source model, its texture or a `paint` rule |
| paint | Paints each scheme | Editing `SCHEMES` or `PATCHES_PER_LENGTH` |
| render | Renders the previews and icon views in Blender | paint |
| sheet | Builds the proposal sheets and icons | render |
| export | Writes meshes, DXT1 textures and icons to `--dest` | Approving a look |

Limit any stage with `--only NAME`, and paint and render with `--schemes NAME`. Add a scheme by adding a line to `SCHEMES`, and a vehicle by adding one to `VEHICLES`.

- Use `camo_parts` when a vehicle needs bare metal. Run vehicle_parts.py NAME for a numbered drawing of its parts. A function in `FINISH` can add finer rules, such as the landcruiser's bare lower skirts and panel joints.
- `seams` draws dark lines on hard edges. Plain schemes depend on it to stay readable.
- Export does not register anything. Entities, sprites and nation assignment are separate.
- Use new file names when installing, because the current models are the source.
- light_mech takes its texture from a meshsettings block in gfx/entities/mech_walker.gfx, so that block must change too.
- Needs Blender 4.3 with io_pdx_mesh, ImageMagick and the game files (HOI4_ROOT, BLENDER). Run one copy at a time.
- The cache in agent_tools/cache/vehicle_camo takes over 1 GB and can be deleted. prepare rebuilds it.

## infantry_camo.py

Paints the uniforms of the Katzen, Loxian, Sobaki and generic soldiers in the same schemes. Stages are build, paint, render, sheet and export. The sheets are proposal_katzen.png, proposal_infantry.png and proposal_details.png.

- It keeps the existing UVs. Cloth outlines are in `SHARED` (Loxian, Sobaki, generic) and `KATZEN`. `stretch` and `patch` shape each species' pattern.
- The generic soldier already wears camouflage from generate_infantry_camo.py, so `recolour` swaps its tones and keeps its gear.
- Installing over the original texture makes it the next source. Restore the original before painting again.
- build uses soldier_parts.py to make three meshes from the originals: katzen (raised heels), katzen_pickelhaube (raised heels, the game's own German pickelhaube as a second mesh part with its own textures) and generic (goggles over a painted ski mask).
- The pickelhaube is GER_neutrality_infantry.mesh from integrated_dlc/dlc022_waking_the_tiger. `paint_helmet` swaps its eagle for a fleur-de-lys and camouflages the leather. When installing it, add it to the Paradox entry in CREDITS.txt.
- Export points each mesh at its exported diffuse texture. Normal and specular maps keep the original names, so install the meshes beside the originals.
- The generic soldier is masked because it stands for any species. The unmasked human is called solakean.
- `IMPERIAL` holds the Katzenartig Imperium uniform colours.
- Export names the desert and tundra textures `_desert` and `_snow`, which the game swaps in for acclimatized divisions. `_grey` and `_imperial` have no automatic use.

## chassis_icons.py

Draws the undesigned chassis icons from the light, medium and heavy tank hulls without turrets, in grey. Each hull keeps the scale it has in the designed icon. Run vehicle_camo.py prepare and paint first. `--dest` writes the DDS icons, which would replace the lok_*_tech.dds files.

## Uniforms by nation

`LOOKS` in infantry_camo.py lists who wears what (user decisions). Each look needs its own diffuse name with `_desert` and `_snow` beside it, so the game swaps them by temperature. sheet writes review_soldiers.png.

- The pickelhaube has no cockades and the Katzen ears are painted as part of it. They get their own texture space, because they shared fur with the head.
- Raised heels are lifted straight up over a flat sole, like the Loxian boot. Rotating the foot made a bulge that looked like tiptoeing.

## build_btr82.py

Rigs and animates the BTR-82A for amphibious mechanized infantry. Run it, then vehicle_camo.py for `amphibious_mechanized`, then build_btr82.py --install. The unit names its own sprite, lok_btr82, because the base game already has an amphibious_mechanized entity.

## tank_blueprints.py

Draws the tank designer's white line drawings and part highlights from the same models. Run vehicle_camo.py prepare first. `DRAWINGS` marks the gun, turret and suspension areas in picture pixels.

- Every drawing needs matching highlights. The base game's highlights are cut from its own drawings.
- Installing needs the GFX_TC_* and GFX_TM_* sprites repointed, including the _ger, _eng and other country versions. Modern tanks borrow the heavy tank sprites in the base game but use the Leopard model here.

## Model repairs

- fix_akatsiya_tracks.py rebuilt the Akatsiya's tracks, which simplification had pinched shut. Look at tracks from the front and rear after simplifying a model.
- shrink_firing_artillery.py replaces the base game's artillery_frame_attack.anim. That frame enlarges every towed gun 1.5 times while it fires, whatever the gun entity's scale says.
