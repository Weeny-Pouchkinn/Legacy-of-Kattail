# Fitted infantry previews

Run Blender 4.3 with io_pdx_mesh using `-b -P agent_tools/infantry_head_studies.py --`. Add `subset 1 5` to render only the two tailed soldiers. The scene always contains all ten. Switch both viewport and render visibility when changing collections.

For a new head, retain the Procione body and both helmet sections. Bind to `head` in rest coordinates and attach tails to `Hip`. Check the posed head direction before positioning cameras. The MG idle turns the face relative to the body, and a frontal view can completely conceal a long tail.

Resolve shared textures by basename across unit folders. The importer can leave empty image slots when a map lives outside the mesh folder. Verify the three used diffuse maps after packing and reopening the scene.

## Downloaded head studies

Run Blender 4.3 with `-b -P agent_tools/fit_downloaded_heads.py -- cache` to import the eight credited GLBs from Downloads, then repeat without `cache` to build output/fitted_heads/Fitted.blend. The intermediate sources.blend can be removed after rendering. Use `-- quick subset 1 4` for the Macaquian and Kapy only. Each run rebuilds the scene and replaces renders for the selected species.

Inspect source orientation and the posed silhouette in both front and side views. Apply the evaluated world transform before cropping a GLB, retain UVs by triangle corner and bind the result to the infantry rig. Check the original eye positions before adding extra pairs. Scan meshes can span several objects with different texture maps. Keep every piece intersecting the head and verify all used maps are packed.
