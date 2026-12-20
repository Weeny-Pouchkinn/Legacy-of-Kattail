# Country invasion focus samples

The six PNGs in this folder are exact copies of the user-supplied Focus Icon
Generator artwork. `EXAMPLE COUNTRY.png` and `EXAMPLE OUTPUT.png` are visual
references; the other four are actual generator inputs. No external source
directory is required after checkout.

Requires Python 3.12, Pillow, NumPy and SciPy (validated with Pillow 10.4.0,
NumPy 2.1.3 and SciPy 1.15.1). Uses the existing Clausewitz parser in
`legacy_of_kattail_painter/painter_data/model.py`.

From the repository root:

```powershell
# Dry run; default tags are SAR WSF LAU DOM NEK KUS.
python agent_tools/generate_invasion_icons.py

# Write samples; permit regeneration of untouched previous generated files.
python agent_tools/generate_invasion_icons.py SAR WSF LAU DOM NEK KUS --write --replace-generated

# Keep north exactly upward, or generate a different country into a staging root.
python agent_tools/generate_invasion_icons.py SLR --max-rotation 0 --output-root <staging-folder> --write

python -m unittest discover -s tools -p test_invasion_icons.py
```

## Sources and shape policy

- Reads the earliest current bookmark (currently `100.1.1.12`), or `--date`.
- Resolves direct `owner` values in state history and dated direct overrides.
  Comments, claims, cores and nested scripted effects do not supply ownership.
  Event/on-action-driven transfers and cosmetic colours are not simulated.
- Reads land province colours from `map/definition.csv` and actual pixels from
  `map/provinces.bmp`. All owned land is retained, including disconnected islands,
  enclaves and inland holes. Ocean pixels are excluded. Longitude wrap is handled.
  Extremely small islands may become subpixel details at icon size.
- Map tint comes from `common/countries/colors.txt` (`color`, **not** `color_ui`),
  falling back to the file selected by `common/country_tags/*.txt`. This matters:
  SLR's country file and override differ; NEK's map and UI colours differ.

## Rendering

Uses uniform scaling without stretching, mirroring, or flipping geography. The
grime layer's authored alpha bounds define the fitting rectangle. Searches integer
rotations within 25 degrees of north-up (configurable 0..45); a small tilt penalty
keeps unnecessary rotation down. Positive reported angles are counterclockwise.
WSF retains all separated territories, so its main silhouette appears smaller.

Layer order: background, outlined/bevelled country with its own map tint,
top-layer shading, then grime. Shading is stretched across the fitted country;
grime is extended from its original oval to cover the entire silhouette and
clipped to it, preserving lakes and gaps. Grime darkens the tint through neutral
texture rather than covering it with opaque white. The complete foreground stack,
including shadow and outline, is erased with the cutoff mask's **alpha** (blue is
not painted). Fourfold supersampling and a 0.32-pixel feather soften the cutoff.

## Outputs and overwrite protection

All outputs are intentionally retained in `gfx/interface/goals/invasion_samples/`:

- `goal_invade_<TAG>.png`: transparent 100 × 88 artwork.
- `goal_invade_<TAG>.dds`: uncompressed RGBA copy without mipmaps; decoded pixels
  are identical to PNG. Engine rendering has not yet been checked.
- `preview.png`: labelled comparison at twice native size and at native size.
- `manifest.json`: country RGB, source hashes, selected states/provinces, rotation,
  placement and output SHA-256 hashes.

No sprite IDs or focus assignments are added at this sample stage. To use an
approved icon later, define the normal and `_shine` sprites following the existing
pattern in `interface/lok_national_focus_icons.gfx` and the local reference
`agent_configuration/references/wiki_doc/National Focus Modding.md`, lines 351–403.

Writes are opt-in. An existing different image is only replaced with
`--replace-generated` and when its current hash matches the prior generator
manifest. Hand-edited images are refused. The whole batch is checked before any
file is written. A new tag batch replaces the preview/manifest's selection; old
image files are retained, never automatically deleted. Use one full tag batch
when regenerating a shared destination.
