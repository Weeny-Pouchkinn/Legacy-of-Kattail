# Moon names and Muno contrast texture

**Naming superseded on 2026-11-29:** the user requested all original space-state
names restored by state ID. See ../original-space-state-names/README.md. The Sharp
Muno texture and grey colour changes below remain in effect. Naming verifiers
for this historical geographic snapshot are no longer current.

Applied on 2026-11-29. Existing working-tree edits were retained.

## Result

- Reprojected the frozen pre-migration Van der Grinten I state footprints into the current 1472 x 736 equirectangular rectangles.
- Moved 31 uncolonized proper names to their closest eligible geographic matches. All 44 original proper names occur once: 31 relocated and 13 retained at their nation-owned states.
- Preserved every state owned by a country other than MUN/XEN, including the MON sectors and lunar colonies. No owner, core, culture, population, building, province assignment or state category changed.
- Added 101 directional names to immediate cardinal neighbours. Historical names and protected states take priority; conflicting directional claims go to the closer anchor, with deterministic state-ID tie breaking.
- Applied Muno Color Sharp.png to the four existing terrain/water DDS colour maps. All non-Muno pixels, all alpha values and native DDS formats/dimensions/mip headers are preserved.
- Changed MUN map colour from RGB (128,128,128) to (80,80,80); the UI swatch stays (128,128,128).

## Matching and projection

Projection reference: [PROJ van der Grinten I documentation](https://proj.org/en/stable/operations/projections/vandg.html), available forms and parameters (lines 4-14, 21-37).
The old native moon masks have square bounds Muno (1399,55)-(1528,184), Xenon (1610,568)-(1774,732), with circle centres (1463,119) and (1691.5,649.5). Radius is half the pixel extent. North is up; the old central meridian maps to the rectangle centre.
Each output pixel is mapped through the Van der Grinten formula into the old disk, then sampled from the frozen province bitmap. This pull resampling avoids holes. Forward/inverse geographic round trips differ by at most 2.07e-8 degrees. Subpixel edge rounding is filled only from the same old moon mask (at most two original pixels). The original low-resolution chart limits geographic precision; numerical round-trip accuracy is not a claim of subpixel cartographic accuracy.
Historical names use representative pixels nearest the unwrapped footprint centroid, including circular longitude handling. A one-to-one minimum-cost assignment chooses the new state footprint closest to each old point; centre distance breaks ties. Thirty of 31 points fall inside their chosen new state. Sulfuric Plains uses the nearest eligible alternative because its old point falls in the protected Osmic Uplands colony.
Cardinal neighbours are the first state encountered by a straight north/south/east/west ray from an interior point near the anchor centroid. East/west wrap within each moon; north/south do not. A protected/proper-name neighbour blocks that directional rename; the algorithm does not jump past it.

## Files and identifiers

Exact state paths, output hashes, source hashes and original backups: manifest.json. Exactly 140 history/states files changed, and only their name scalar. Existing STATE_* localisation keys are reused for historical names; 101 new LOK_MOON_STATE_<state-id> keys are in localisation/english/lok_moon_state_names_l_english.yml (UTF-8 BOM).
Other naming/colour files: common/countries/MUN.txt and common/countries/colors.txt. Tools: agent_tools/restore_moon_state_names.py and agent_tools/test_restore_moon_state_names.py.
Texture files: map/terrain/colormap_rgb_cityemissivemask_a.dds, map/terrain/colormap_water_0.dds, map/terrain/colormap_water_1.dds, map/terrain/colormap_water_2.dds. Tool: agent_tools/update_muno_texture.py. Exact texture hashes, source hash and backup are in texture_manifest.json. The input is saved in that ignored backup for reproducibility.
Names backup: C:\Users\elowi\Documents\Paradox Interactive\Hearts of Iron IV\mod\Legacy-of-Kattail\legacy_of_kattail_painter/painter_data\backups\moon_map_20261129_110350_616273
Texture backup: C:\Users\elowi\Documents\Paradox Interactive\Hearts of Iron IV\mod\Legacy-of-Kattail\legacy_of_kattail_painter/painter_data\backups\moon_map_20261129_110629_544167

## Validation

- python -B agent_tools/restore_moon_state_names.py --verify — passed: unique old names, 13 byte-identical protected states, all unrelated state files unchanged, all changes limited to name scalars.
- python -B agent_tools/update_muno_texture.py --verify — passed: exact resampled source RGB in Muno, every other pixel and all alpha preserved.
- python -B -m unittest discover -s tools -p test_restore_moon_state_names.py — five passed: immediate neighbours, seam/pole handling, one-to-one collisions, nonlinear projection.
- python -B agent_tools/validate_map.py — passed before and after: 21,515 provinces, 20,926 state-assigned provinces, 413 strategic regions, no X crossings.
- python -m py_compile agent_tools/restore_moon_state_names.py agent_tools/test_restore_moon_state_names.py agent_tools/update_muno_texture.py — passed, with PYTHONPYCACHEPREFIX redirected to temporary storage.
- Localisation BOM/unique keys/references and DDS native format headers checked; targeted state and colour diffs reviewed, git diff --check passed.
No new game launch is claimed. Reload the mod and inspect names/tint/texture in game. Older moon-migration manifests are historical snapshots and were not rewritten to hide unrelated working-tree changes.

## Old-to-new anchors

| Moon | Old state | New state | Name | Preserved colony |
| --- | ---: | ---: | --- | --- |
| Muno | 698 | 1698 | Munian North Pole | no |
| Muno | 699 | 1689 | Munian South Pole | no |
| Muno | 700 | 669 | Meerkalt | no |
| Muno | 701 | 701 | Celestial Scar | yes |
| Muno | 702 | 702 | Showering Expanses | yes |
| Muno | 703 | 703 | Meerkognitiv | yes |
| Muno | 704 | 704 | Stormed Plateau | yes |
| Muno | 705 | 705 | Meerdampf | yes |
| Muno | 706 | 706 | Rugged Mesa | yes |
| Muno | 707 | 707 | Western Mondkanone Sector | yes |
| Muno | 708 | 708 | Lunar Defence System | yes |
| Muno | 709 | 709 | Northern Mondkanone Sector | yes |
| Muno | 710 | 710 | Eastern Mondkanone Sector | yes |
| Muno | 711 | 1398 | Grim Wastes | no |
| Muno | 712 | 1400 | The Dreamscape | no |
| Muno | 713 | 713 | Clouded Rifts | yes |
| Muno | 714 | 714 | Kattail Kraters | yes |
| Xenon | 670 | 1893 | Borealian Steppes | no |
| Xenon | 672 | 1731 | Selenic Inlets | no |
| Xenon | 673 | 674 | Great Xenonian Plateau | no |
| Xenon | 674 | 1742 | Fluoric Isles | no |
| Xenon | 675 | 1783 | Bismuthic Fields | no |
| Xenon | 676 | 1795 | Sea of Ash | no |
| Xenon | 677 | 1754 | Alchemical Fields | no |
| Xenon | 678 | 1889 | Calcareous Tracts | no |
| Xenon | 679 | 679 | Osmic Uplands | yes |
| Xenon | 680 | 1851 | Chloric Bayou | no |
| Xenon | 681 | 1772 | Lithic Highlands | no |
| Xenon | 682 | 686 | Sea of Novarat | no |
| Xenon | 683 | 1761 | Titanic Arteries | no |
| Xenon | 684 | 1766 | Phosphoric Paddocks | no |
| Xenon | 685 | 1832 | Brimstone Sea | no |
| Xenon | 686 | 1792 | Giant's Overpass | no |
| Xenon | 687 | 1871 | South Brimstone Sea | no |
| Xenon | 688 | 1863 | Pole Australis | no |
| Xenon | 689 | 1884 | Merlin's Sea | no |
| Xenon | 690 | 1785 | Pole Borealis | no |
| Xenon | 691 | 682 | Sulfuric Plains | no |
| Xenon | 692 | 1824 | Basaltic Expanses | no |
| Xenon | 693 | 683 | Bromic Fjords | no |
| Xenon | 694 | 1883 | Lake of Fire | no |
| Xenon | 695 | 1894 | Australian Steppes | no |
| Xenon | 696 | 1788 | Khymeian Sea | no |
| Xenon | 697 | 673 | Sulfuric Highlands | no |
