# Muno / Xenon map proposal

Approved proposal and implementation record, 2026-11-28, branch `new-muno-xenon`.
Revision 3 doubles the combined MON sector area relative to revision 2 and
increases province size/shape variation and border wriggles. MON's native
circle/three-sector structure remains preserved.
Approved for implementation by the user, with the supplied `Muno color.png`
and `Xenon color.png` textures. Preserve the existing stars/nebula for the void.
Migration is applied; the frame correction awaits an engine visual check.
Proposal-era validation below remains historical.

## Milestones

- [x] Read project guidance and inspect current map, state and space setup.
- [x] Audit every reusable space land ID and candidate coupled references.
- [x] Generate exact layout, province and ownership previews for review.
- [x] Record the proposed migration, validation and engine-test gates.
- [x] User reviews proposal; resolve odd province count and layout choices.
- [x] Implement synchronized map and script migration after review.
- [ ] Validate static data and exercise affected gameplay in HOI4.

## Implementation milestones

- [x] Verify supplied 2048 x 1024 moon textures and existing baked void artwork.
- [x] Stage deterministic map/state/region migration with guarded source backups.
- [x] Apply all coupled map layers, state data, placements and retired starts.
- [x] Apply moon bypasses and selective rendering mask; preserve Flusion straits.
- [x] Run map/startup checks and inspect final textures/geometry.
- [ ] Fresh campaign engine validation, including movement across both local seams.

Stage and statically validate the complete reversible export before the fresh
campaign checks, so those checks exercise the final geometry and its actual
seams. Engine verification remains a separate milestone and must not be
represented as complete before exercised.

## Current installed build

The migration is applied. Source images are the user's `Muno color.png` and
`Xenon color.png` in the supplied Planet Maps directory. Native blue star/nebula
pixels are reused for the void. Native DDS dimensions, uncompressed 32-bit pixel
formats and explicit one-mip headers are retained. A texture-only brushed metal panel did not render as the requested frame.
The current build adds native blank-frame mesh derivatives, described below. No descriptor versions or replace_path entries changed.

The first user engine run crashed before the menu at naval-distance generation.
Its fresh log exposed oversized projected polar/metal provinces, an orphan seam
pixel, empty retired-country histories and a trailing empty building record.
Do not claim that the exact crash cause was isolated: the build now corrects
these concrete engine errors and restores the repository's existing blank-Type,
Through=-1 bypass pattern in place of the unverified explicit `land` type.

Five oversized polar cells were split with gently curved meridian cuts. Eleven
small, non-colonial NPC cells were merged into neighbours to release the IDs.
The total remains 210 Muno / 209 Xenon, with all original lunar ownership/flags
and the full 6,802-pixel MON circle/three-sector patch intact. Metal cells now
stay strictly below 512 x 384; three already-existing lower-divider
IDs extend upward, and a few old-divider pixels are adjusted to remove the seam
fragment. Flusion pixels and the supplied texture footprints remain unchanged.
The final graph has 18 Muno and 20 Xenon bypass pairs.

Retired tags remain defined and landless, with only their original nominal
capital and zero research slots retained to give the engine a valid history.
Old armies/technology/politics/cores are not transplanted. Recycled states use
existing `MUN`/`XEN` name keys, preserving all authored localisation files.

Current checks: both `validate_map.py` and `validate_moon_map.py` pass; the map
validator now checks engine bounding boxes, with three new regression cases
(ten tests total). The general startup validator still stops on the pre-existing
KRO nominal capital 1044, owned by KKN. Its country/state inputs are unchanged
from HEAD; do not reassign the user's capital to silence the checker.

The user confirmed the second launch works without a crash, and the fresh log
shows a KTZ campaign loaded. Frame rendering after the latest correction, wrap
transit time/combat and AI behaviour remain pending user verification. Desktop UI automation failed
with `Managed execution requires a usable CODEX_CLI_PATH`, so the user performs
launches and this agent reads the resulting logs. Installed engine: 1.20.1;
declared 1.17.* compatibility and version 1.15.* remain unchanged.

Exact hashes, all changed paths, input texture hashes and original/repair backup
locations: `implementation.json`, `engine_repair.json`. Original country/tag
reference audit: `retired_tag_references.json`. Actual geometry/render previews:
`applied_provinces.png`, `applied_texture_preview.png`.

One-use exporter: `agent_tools/apply_moon_map.py` (dry run by default; --apply includes
the engine-size repair), `agent_tools/repair_moon_engine.py` (repair-stage dry run by
default), `agent_tools/validate_moon_map.py` (read only). Do not regenerate the approved
proposal against the already migrated native sources.

## Frame correction after successful campaign load

The user requested actual vertical bars, a thicker blank middle divider and the
HOI4 bar at the very top. Applied with `agent_tools/install_moon_dividers.py --game
<installed-game-directory> --apply`, after inspecting its dry run.

- `gfx/models/lok_moon_divider_horizontal.mesh`: native blank bottom-frame mesh
  transformed to 4096 x 288 map pixels. Preserves native UVs/materials/triangles;
  normals/tangents and AABB transformed with the geometry.
- `gfx/models/lok_moon_divider_vertical.mesh`: same blank source, turned upright
  and transformed to 128 x 736 pixels. Equal width at both interior positions
  and the split global seam.
- `gfx/entities/lok_moon_dividers.gfx` and `.asset`: two unique mesh/entity
  registrations, using native map_border diffuse/normal/specular textures.
- `map/ambient_object.txt`: blank frame at world z 2048-2336 (image y 736-1024);
  vertical instances at x 0/1600/2496/4096, z 2336-3072; HOI4 logo moved from
  z 2130.25 to 3148 on the existing top frame. Both old middle frames removed.

The second log still contained eight TOO LARGE BOX warnings for widths exactly
512. The initial inclusive validator missed that boundary. Nine horizontal metal
segments now stay strictly below 512 x 384, reusing existing lower metal IDs
20852/20865/20971. All 419 land IDs, moon geometry, MON footprint, colony histories,
source texture pixels and Flusion pixels are unchanged. Engine-generated missing
stack types used centroids far from the previous maximum-clearance points;
existing affected unitstacks now use the nearest interior pixel to the centroid.
These warning corrections need a fresh log to confirm their engine result.

Geometry follow-up changes: `map/provinces.bmp`, `map/weatherpositions.txt`,
`map/unitstacks.txt`, `map/buildings.txt`, and
`agent_configuration/province_adjacencies.csv`. Native RGBs/IDs preserved.
Code: `agent_tools/repair_moon_engine.py`, `agent_tools/install_moon_dividers.py`,
`agent_tools/validate_map.py`, `agent_tools/validate_moon_map.py`. Exact data hashes and backup
paths are recorded in `implementation.json`, `engine_repair.json` and
`divider_graphics.json`.

Checks performed after installation:

- `python -B agent_tools/validate_map.py` — pass, 21,515 provinces/20,926 state-assigned,
  413 regions, no X crossings, strict engine bounds.
- `python -B agent_tools/validate_moon_map.py --textures <supplied-Planet-Maps-directory>`
  — pass, preservation/flags/38 wraps/textures/native formats and new frame models.
- `python -B -m unittest discover -s tools -p test_validate_map.py` — ten pass.
- `python -m py_compile agent_tools/install_moon_dividers.py agent_tools/repair_moon_engine.py
  agent_tools/apply_moon_map.py agent_tools/validate_moon_map.py agent_tools/validate_map.py
  agent_tools/test_validate_map.py
  agent_configuration/memory/plans/muno-xenon-map/generate_previews.py`
  — pass; PYTHONPYCACHEPREFIX redirected to the temporary directory.
- New model geometry: 4,994 vertices each; finite coordinates, normalized and
  orthogonal normal/tangent frames, matching bounds and native texture references.
  Ambient syntax/bindings/positions checked; targeted and complete diffs reviewed.

Next: restart HOI4 (models require reload), inspect the three bars and blank
horizontal frame/top logo; inspect fresh error.log. Local seam movement/combat,
naval blocking, AI paths and colony gameplay still need manual exercise.

## Review recommendation

Use all 419 existing space land IDs: 210 on Muno, 209 on Xenon. There is no
integer 50/50 split. Do not create an extra province merely to even the count.
Both maps are 1472 x 736 pixels, exactly 2:1, on the unchanged 4096 x 3072 canvas.
The generated ownership colours are explanatory swatches, not proposed changes
to countries' native colours or flags.
MON's four provinces now occupy 6,802 pixels compared with revision 2's 3,383:
2.0106x the drawn area, or 2.0056x the latitude-weighted spherical surface area.

![Province layout](province_preview.png)

![Muno centre](muno_centre.png)

Full-resolution files:

- `layout.png`: requested colour guide over the native Flusion province map.
- `provinces.png`: proposed native-RGB land provinces in that same layout.
- `ownership.png`: proposed ownership over the full canvas.
- `ownership_detail.png`: both moon maps and an owner legend.
- `muno_centre.png`: enlarged centre, labelled with existing state IDs.
- `mon_source_structure.png`: labelled native-source crop for comparison.
- `province_preview.png`: compact labelled preview of the new upper map.
- `current.png`: current province map at reduced size for comparison.
- `province_assignment.csv`: all 419 old IDs and proposed destination/owner.
- `audit.json`: exact assignments, state source hashes, candidate references,
  source-definition hashes, seam pairs and limitations.
- `generate_previews.py`: reproducible proposal generator; writes only here.

Project memory updated alongside the proposal:
`agent_configuration/memory/CURRENT_STATUS.md` and
`agent_configuration/memory/DECISIONS.md`.

These are planning images, not drop-in BMP exports. The guide blue is the future
void-ocean footprint; its actual texture would match the existing void ocean.

## Exact layout

All ranges below are image coordinates, origin at the top left, end exclusive.
The horizontal division's new top edge is y=736. The old chart ends at y=888;
the existing divider below that retains its lower boundary against Flusion.
Flusion's underlying pixels outside the old chart must remain unchanged.

| Element | X range | Y range | Width x height |
| --- | --- | --- | --- |
| Seam divider, left half | 0..64 | 0..736 | 64 x 736 |
| Muno | 64..1536 | 0..736 | 1472 x 736 |
| Divider B | 1536..1664 | 0..736 | 128 x 736 |
| Void ocean | 1664..2432 | 0..736 | 768 x 736 |
| Divider C | 2432..2560 | 0..736 | 128 x 736 |
| Xenon | 2560..4032 | 0..736 | 1472 x 736 |
| Seam divider, right half | 4032..4096 | 0..736 | 64 x 736 |
| Upward extension of existing horizontal divider | 0..4096 | 736..888 | 4096 x 152 |

There are three vertical dividers. The two edge halves form one 128-pixel
divider across HOI4's existing global seam. They must be blocked as well, so
that global wrapping cannot connect Muno directly to Xenon.

Reuse the existing metal/frame appearance, with rotated/scaled instances or
matched mesh geometry as necessary. Inspect the current placements in
`map/ambient_object.txt`; black/grey guide fills are not a finished metal asset.
The blue area stays empty of new asteroids, as requested.
Retain its existing void-ocean gameplay treatment as well as its appearance:
`map/strategicregions/150-Inner Jublio System.txt`, `151-Outer Jublio System.txt`
and `152-Flusion Orbit.txt` use `naval_terrain=water_space`. Plain `ocean` in a
province definition alone does not preserve that strategic-region assignment.

## Audited province pool

Source: current `map/definition.csv`, actual `map/provinces.bmp` pixels, and all
state files. The audit covers the complete old space chart, not just continents.

| Existing body | Land IDs |
| --- | ---: |
| Muno, including its land-type orbit province | 18 |
| Xenon, including its land-type orbit province | 28 |
| Merries, including its four-ID land-type orbit state | 27 |
| Doughland | 82 |
| Other removed bodies | 264 |
| Total | 419 |

Six land IDs would be missed by a continent-only audit: 11446, 20866, 20908,
21465, 21466, 21467. They are in the space chart and have lunar/Merries terrain,
but carry continent 1. The 14 `meogartha` land IDs in the old chart are divider
geometry, excluded from the reusable planetary pool and retained for dividers.
Water IDs are also excluded from the 419 land IDs.

Keep all 18 existing Muno IDs on Muno and all 28 existing Xenon IDs on Xenon.
Give Muno another 192 IDs and Xenon another 181. No IDs or RGBs are invented.
The 419 IDs belong to 407 existing states; four old states each have four IDs.
The provisional assignment keeps those groups wholly on a single moon.
Their final province positions must additionally be clustered into connected
states; that additional spatial assignment is not complete in these previews.

The old orbit land IDs become surface provinces. Orbit-only impassability and
old planet/orbit setup need an explicit migration, not accidental carryover.

## Projection and province construction

Use jittered, near-even sites on a sphere, then sample their cells through a
smooth, multiscale spherical displacement field onto a plate-carree raster:
longitude covers 360 degrees, latitude covers
180 degrees. With local moon coordinates, x follows longitude and y follows
latitude. This stretches cells horizontally and increases their drawn area
towards the poles. It avoids an arbitrary planar tessellation or a Mercator map.
Site jitter breaks up the first proposal's regular diagonal rows. Four scales
of continuous sphere-domain distortion give shared borders broad bends and
smaller wiggles while keeping west/east seam sampling consistent. These are
procedurally varied borders, not copies of the old provinces' individual shapes.
Revision 3 increases tangent-site jitter from .055 to .075 radians and strengthens
the three prior distortion scales, adding a fourth finer scale. Fragments under
64 pixels are absorbed before allocation, and the final generator rejects
provinces below that minimum; the current smallest province is 72 pixels.
If seam fragmentation skips the exact ID budget, bisect a large interior cell
through the same warped domain rather than introducing disconnected scraps.

Projection reference: PROJ, *Equidistant Cylindrical*, "Spherical formulas",
https://proj.org/en/stable/operations/projections/eqc.html#spherical-formulas .
The preview generator implements the angular mapping directly.

Split cells cut by the local longitude seam into distinct, connected province
IDs before allocating the final 210/209 counts. A single province colour in two
disconnected edge fragments would defeat the intended bypass topology.
The current previews have one four-neighbour-connected component per ID and
no four-colour X crossings. Polar cap cells that connect across the rectangle
internally can remain a single province.

Reserve a dense central patch on Muno for its existing colonies. This is a
deliberate exception to otherwise near-uniform spherical province size.
The MON patch is resampled from the actual native province raster at
1.5 * sqrt(2), approximately 2.1213x linear scale,
preserving its circular centre and three surrounding sectors; it is excluded
from the procedural warping. Surrounding colony directions are derived from
their native centroids. Final shapes can be adjusted without changing the
layout or ID budget.
The sqrt(2) increase over revision 2 doubles area rather than linear dimensions.
Both raster area and local-sphere area are checked against the revision 2
resampling; discrete pixel rounding explains the small deviation from exactly 2x.

## Ownership, identities and flags

Preserve original lunar state IDs, names, cores, cultures, species, country
flags, scripted colony/survey flags and relevant special state properties.
Retain continent indices 13 (`muno`) and 14 (`xenon`) as the classification used
by `is_space_state`, surveys, upkeep and the existing moon arrays.
No literal state-flag setters were found in the 407 source state files;
important survey flags are assigned by runtime script instead.

Muno's central MON territory comprises the existing states 707, 708, 709, 710.
State 708 is the central circle. State 709 is the northern annular sector,
707 the southwest sector, and 710 the southeast sector. The generator asserts
equality with the resampled native masks and that the central province touches
exactly those three surrounding MON provinces. This supersedes revision 1's
four-quarter MON layout.
Preserve the state 707 demilitarized zone and MON's capital in state 708.
Around MON retain these small adjacent holdings, using the original states:

| Owner | States |
| --- | --- |
| GAL | 701 |
| KTN | 702 |
| ROQ | 703, 704, 706 |
| KTZ | 705, 713, 714 |

Keep KTZ's capital at 714. Retain KTZ's existing Xenon holding in state 679.
The rest of each moon belongs to its existing NPC country, MUN or XEN.
This assumes 'small sliver around that' refers to the existing surrounding
colonial powers, with MON itself occupying the centre, as shown in the preview.

Reset recycled removed-body states to the appropriate existing uncolonized
moon setup. Do not move Doughland's countries, armies, factories, population,
cores or cultures to the moons merely because their province IDs are reused.
Audit retired countries' capital/OOB/faction/diplomacy starts before disabling
them; preserve any unrelated references until their meaning is established.
Preserve handwritten lunar localisation. Recycled states need approved names
or an explicitly approved neutral placeholder scheme; do not invent moon lore.

## Local wrap bypasses and invisible lines

Generate a connection for each distinct west/east edge province pair sharing
a latitude interval on the same moon. Revision 3 produces 21 pairs on
Muno and 23 on Xenon. Do not connect north to south, between moons, or to Flusion.
Remove old space-body seam links and regenerate these from the final raster.

First implementation gate: a minimal reversible one-link engine probe.
Existing `map/adjacencies.csv` has local `JUBLIO SEAM` entries with blank Type
and Through=-1. That is a nearby implementation, not proof of correct engine
movement. Check the installed engine's supported land adjacency syntax and
Through semantics; do not blindly turn these into naval-blockable sea straits.

For the graphic, relocate only these bypasses' four visual endpoint coordinates
into a tiny, nonzero-length segment inside a reserved patch of the horizontal
metal divider. Override `gfx/FX/strait.shader` to set alpha to zero only for
geometry inside that reserved patch. The installed shader samples diffuse
colour at lines 85-90 and enables source-alpha blending at lines 98-104.
This gives a selective hiding mechanism without suppressing Flusion's straits.
It is a proposed technique, not an engine-verified result. Equal endpoints alone
are not the chosen approach, because zero-length renderer behaviour is unknown.

Test bidirectional movement, attack penalties, transit time, AI path choice,
frontline behaviour, naval blocking, all zoom levels and retained Flusion straits.
If the engine cannot support an acceptable wrap connection, stop and report
that result before exporting the full synchronized map. The prototype gate
belongs before the expensive content migration.

## Production map layers to build together

| Files | Planned action |
| --- | --- |
| `map/provinces.bmp`, `map/definition.csv` | Redraw only the old chart footprint; reuse all land IDs/RGBs; redistribute old void-water and divider IDs so none lose all pixels; recompute terrain, continent and coastal properties. |
| `map/heightmap.bmp`, `map/terrain.bmp`, `map/rivers.bmp`, `map/trees.bmp`, `map/cities.bmp` | Match the new masks; remove old planetary rivers/vegetation/cities; reuse valid lunar/void/divider layer values and native palettes. |
| `map/world_normal.bmp` | Regenerate changed normals at its native 2048 x 1536 resolution, preserving the unchanged area. |
| `map/terrain/colormap_rgb_cityemissivemask_a.dds`, `colormap_water_0.dds`, `colormap_water_1.dds`, `colormap_water_2.dds`, `fow_rgb_waterspec_a.dds` | Replace old space chart art with lunar rectangles, existing void texture and metal; retain native dimensions, formats, alpha meanings and mip behaviour. |
| `map/ambient_object.txt`, necessary matching model assets | Extend the existing horizontal metal divider; add three equal-width vertical dividers, accounting for the split global-seam divider. |
| `history/states/`, affected `history/countries/` and `history/units/` | Reassign the 407 states; preserve lunar colonies; retire removed-body political/army starts; remove invalid old coastal buildings and positions. |
| `map/strategicregions/`, `map/weatherpositions.txt` | Repartition lunar and void coverage with exactly one region per province; no mixed moon/void regions; move weather positions and retain explicit moon weather semantics. |
| `map/buildings.txt`, `map/unitstacks.txt`, `map/supply_nodes.txt`, `map/railways.txt` | Rebuild affected placements, spawns and supply references using the final masks; retain unrelated Flusion records. Check the existing legacy supply area. |
| `map/adjacencies.csv`, `map/adjacency_rules.txt`, `gfx/FX/strait.shader` | Retire removed-body links; generate per-moon edge links; selectively hide their visual segments after the engine probe succeeds. |
| `common/on_actions/LOK_on_actions.txt`, space triggers/effects/decisions, map modes, scripted GUIs/localisation | Rebuild classification/arrays from final moon states; retain survey/colony flags and modifiers; remove active old-body selection paths. No new world pulse. |
| Relevant English localisation | Preserve UTF-8 BOM and handwritten moon text; eliminate misleading active removed-body labels only where the feature is retired/replaced. |
| `agent_configuration/province_adjacencies.csv`, painter caches if applicable | Regenerate adjacency reference from the finished pixels plus explicit links; invalidate only affected generated caches. |

The audit identifies 503 candidate files by body names or numeric IDs. This is
an inspection index, not a claim that all 503 need edits; raw numeric matches
can be unrelated values. Large coordinate tables and binary files are handled
by the explicit layer/placement audit instead of this text candidate search.
Do not shift continent indices or remove public identifiers simply because
their old body becomes unused. Do not change descriptor compatibility fields.

## Validation and rollout

1. Review layout, 210/209 allocation, ownership patch and naming policy.
2. Run the one-link bypass/rendering engine probe in a reversible test patch.
3. Build a deterministic dry-run generator against current sources and a
   guarded input manifest; preserve native encodings, palettes and line endings.
4. Export all coupled layers and state/script changes as one coherent patch.
   Cluster four-province states into connected blocks and recheck seam pairs.
5. Prove all 419 land IDs used exactly once, no missing province RGBs, no
   unintended Flusion pixel changes, one connected component per new province,
   one state/region per appropriate province, valid coasts and blocked dividers.
6. Verify every colony flag/classification, location, OOB, owner, capital, core,
   railway and supply placement. Run `python agent_tools/validate_map.py`, relevant
   script/localisation checks and `git diff --check`; review the complete diff.
7. Fresh debug campaign: select countries, enter the map, inspect both moons,
   run all edge crossings, select MON/KTZ, survey/colonize a recycled state,
   inspect supply and check that removed bodies have no active UI/start path.
   Compare a fresh error log; a successful main-menu load is insufficient.

## Validation performed for this proposal

- `python -B agent_tools/validate_map.py`: passed on the untouched production map:
  21,515 provinces, 20,926 state-assigned provinces, 413 strategic regions,
  no X crossings. Older memory's railway failures are not present now.
- `python -B agent_configuration/memory/plans/muno-xenon-map/generate_previews.py`:
  passed; 419 exact IDs, 210/209 split, all original lunar IDs retained, whole
  source-state groups assigned to one moon, one connected component per preview
  province, no local X crossings, lower Flusion pixels unchanged. Exact equality
  with the resampled native MON masks and the core's three sector neighbours
  pass. Revision 3 also checks the minimum province area and verifies that the
  MON patch is within 2.5 percent of twice revision 2's raster and sphere area.
- Deterministic regeneration passed: all nine regenerated map/audit/assignment
  artifacts are byte-identical across two final runs.
- Preview images were opened and inspected. These checks validate planning
  artifacts, not an engine-ready map. No game launch or shader modification.
- `python -m py_compile agent_configuration/memory/plans/muno-xenon-map/generate_previews.py`:
  passed, with `PYTHONPYCACHEPREFIX` redirected to a temporary directory.
- `git -c core.fsmonitor=false diff --check`, `git -c core.fsmonitor=false diff --stat`
  and `git -c core.fsmonitor=false diff`: passed/reviewed for tracked changes.
  Each new text artifact additionally passed `git diff --no-index --check -- NUL <file>`
  and a direct trailing-whitespace check. Git's existing LF/CRLF warnings do not
  indicate whitespace errors; original tracked-file newline styles were retained.
- Independent CSV/raster checks passed exact ID counts, identity sets, positive
  pixel coverage and layout arithmetic. All eight PNG files passed integrity
  checks; all 411 audited native source hashes still match.
- Source hashes and reference data are retained in `audit.json`. No localisation
  analyser was run because production localisation is unchanged.

Pending: user review, engine probe, connected multi-province state placement,
final terrain/art/metal assets, removed-body retirement and fresh-game tests.
