# Invasion focus icon generator

## Scope (2026-11-30)

Build a deterministic, offline country silhouette/compositing tool using the
user-supplied six PNG layers. Produce SAR, WSF, LAU, DOM, NEK and KUS samples.
Read map and starting ownership only; do not change map data or assign focuses.
The current checkout is `new-muno-xenon`, rather than the branch named in root
guidance; preserve this checkout and its existing unrelated changes.

## Milestones

- [x] Inspect template, project guidance, existing parser and image utilities.
- [x] Implement ownership extraction, fit/rotation, shading and masked composition.
- [x] Generate and inspect all six outputs; verify repeatability and safe writes.
- [x] Document invocation, output paths, assumptions and validation results.

## Design assumptions to verify

- Country means land provinces in states owned at the starting bookmark, including
  islands, rather than claims/cores or event-driven territorial changes.
- Modest rotation may improve fit; north should remain broadly upward.
- The blue cutoff layer encodes removal through alpha, not blue brightness.
- Samples should be available as transparent PNGs and game-ready textures without
  changing existing focuses.

## Completed implementation and validation

User refinements: tint each country with its own map colour; put TOP LAYER
SHADING above country and below GRIME MASK. Both are implemented. Map colour
comes from `common/countries/colors.txt` when present, otherwise the tag's country
definition. All six template files are copied byte-for-byte into
`agent_tools/templates/invasion_icons/`; its README gives invocation and limitations.

Generator: `agent_tools/generate_invasion_icons.py`; regression checks:
`agent_tools/test_invasion_icons.py`. Deliberate sample outputs (no runtime sprite IDs):
`gfx/interface/goals/invasion_samples/goal_invade_{SAR,WSF,LAU,DOM,NEK,KUS}.{png,dds}`,
`preview.png` and `manifest.json`. All are 100x88 transparent RGBA; preview labels
show native and twice-native sizes, country colours and chosen rotation.

Actual commands/checks:

- `python -m py_compile agent_tools/generate_invasion_icons.py agent_tools/test_invasion_icons.py`: passed.
- `python -m unittest discover -s tools -p test_invasion_icons.py`: 7 passed.
- `python agent_tools/generate_invasion_icons.py SAR WSF LAU DOM NEK KUS --write`: 6 icons / 14 files.
- Same invocation without `--write`: dry run passed, no changed outputs.
- Fresh temporary `--output-root` regeneration: all 14 files byte-identical.
- Modified temporary SAR PNG then retried with `--replace-generated`: correctly
  refused before any batch write; all temporary file hashes remained unchanged.
- All six PNG/DDS pairs checked pixel-identical, 100x88 RGBA and transparent.
- All six copied source PNGs byte-identical to the supplied originals.
- `python agent_tools/validate_map.py`: passed, no map source changes.
- Contact sheet visually reviewed: all six country colours, silhouettes,
  outlines/grime, lower cutoff and transparency inspected.
- `git diff --check`: passed; `git diff --stat` and `git diff` checked for task
  scope. New untracked Python/Markdown/JSON whitespace checked separately and
  passed. Tracked diff includes unrelated concurrent work, preserved unchanged.

No game launch/CWTools run; no focuses are assigned these samples. History is
evaluated directly at the earliest bookmark `100.1.1.12`, not through startup
events. WSF keeps disconnected territories; lakes/holes remain unfilled.
A separate `agent_tools/generate_invasion_focus_icons.py` appeared concurrently during
this task and was left untouched; this record concerns only the sample generator
named above. Existing unrelated Kusnurk/unit-voice work remains untouched.

Next action: user art review of the six samples; only after choosing the desired
appearance should normal/shine sprites and actual focus assignments be added.
