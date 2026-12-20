# Painter: GFX tab with a Focus Icon Generator (plan, revised 2026-11-30)

Status: implemented 2026-11-30 (milestones 1-7). Decisions taken: Pillow + numpy renderer, drafts written by Save, "fill shape with flag" included, outlines on flag/image layers; per-tag overrides and a PNG template editor deferred. No game check yet.

## Goal

A new top-level **GFX** workspace in the painter (next to MAP / CHARACTERS /
COUNTRIES) holding a **Focus Icon Generator** sub-tab. An icon is a stack of
layers on a background. Layers are images, country flags (in a flag template)
or country shapes, and flag and shape layers are either **fixed** (one chosen
country / set of states) or **dynamic** (filled in per tag during a batch).
Output goes to `gfx/interface/goals/country_targets/` and
`interface/lok_national_focus_country_targets_icons.gfx` (plain + `_shine`
sprites). Generated shapes are dumped in the painter folder, and a whole editor
setup can be saved and reloaded.

## What already exists (verified)

- `painter.py` builds the workspaces in `Painter._build` (`ttk.Notebook`,
  `CharacterWorkspace(frame, app)`, `CountryWorkspace(frame, app)`).
- `World` (model.py) is draft-aware: `map_ids`, `states[sid].owner/.provinces`,
  `provinces[pid]` (incl. continent), `province_states`, `country_colours()`.
- `CountryStore.flag(tag, ideology)` reads `gfx/flags/<TAG>[_<ideology>].tga`
  (82x52) through the drafts with a fallback to the base flag;
  `CountryStore.ideologies()` lists ideologies. Most tags have all 10 ideology
  flags; some (e.g. KUS) have no base flag.
- `Documents.stage_bytes` / `replace` / `grouped()` / `save()` give staged,
  undoable, backed-up writes (country flags already use this).
- Map picking: `begin_geography_pick(...)` picks one state;
  `map_image(..., state_preview=pids, state_target=sid)` tints a province set.
- `agent_tools/generate_invasion_focus_icons.py` holds the shape rendering, fitting,
  territory, filters and `.gfx` writer (uses scipy; the painter needs only
  Pillow + numpy).
- Elongated tags: SNO, NGE and BSS span 100% of the map width; next is 32%.
- Flag templates in `Documents/Modding/Hearts of Iron IV/Legacy of Kattail/Icon Repo/Focus & National Spirits Pieces`:
  - `Flag Waving.psd` (65x54): base layer `Blank Flag` (pole + white shaded
    cloth); smart-object layer `Flag` multiplied at 90% opacity, placed with a
    four-corner perspective transform, no warp.
  - `Flag Sideways (Smart Object).psd` (54x77): base `Icon copy 2`; smart
    object `Flag Template` multiplied at 90%, clipped to the base, bent with a
    4x4 custom envelope mesh and then a four-corner transform.
  - `Flag Overlay.png` (94x77): cloth-fold shading drawn over a flag.
  - `Flag Overlay2.png` (102x66): picture frame with inner cloth shading.
  The PSDs embed their warp parameters (`PlLd`/`SoLd` descriptors) and a sample
  flag; Pillow cannot read their layers, so a small PSD reader is needed.

## Layer model

| Layer | Fixed | Dynamic (batch) | Options |
|---|---|---|---|
| Image | an imported image | – | position, scale, mirror, opacity, visible |
| Flag | a tag + ideology | the batch tag + ideology rule | template, position, scale, mirror (+ mirror artwork), opacity |
| Country shape | a tag, or states picked on the map | the batch tag's territory | colour, fit circle, rotation, grime, shading, opacity |

- Background is the fixed bottom and sets the icon size. All other layers are in
  one ordered list (drag to reorder), so guns can sit in front of a shape, a
  fixed AUR flag behind a dynamic shape, etc. Multiple flag and shape layers
  are allowed.
- **Mode follows the layers:** no dynamic layer → bespoke icon; any dynamic
  layer → batch. A batch allows at most one dynamic flag layer and at most one
  dynamic shape layer; both follow the same tag, so "conquer X" can show X's
  shape and X's flag together. Validation blocks Generate otherwise.
- **Ideology rule** for flags: a chosen ideology, or the tag's starting ruling
  party (from its history). Fallback: chosen → base flag → first ideology flag
  found; tags with no flag at all are listed and skipped (dynamic) or refused
  (fixed).
- **Mirror** on every layer. For flag layers the template is mirrored (pole on
  the other side) while the flag artwork stays readable; "Mirror artwork too"
  flips the flag image as well.
- Shape colour: country colour (for picked states: owner of the largest picked
  state) or a custom colour. Optional extra: "fill with flag", like
  `Canada with Flag.png` in the icon repo.
- Grime and shading are per shape layer (on/off, opacity, texture; defaults are
  the current template layers).

## Flag templates

- One-time import into `legacy_of_kattail_painter/painter_data/flag_templates/<name>/`:
  `base.png` / `overlay.png` and `template.json` describing the mapping and
  blend:
  - `Flag Waving` → mapping `quad` (the PSD's four corners), multiply 90%,
    clipped to the base cloth.
  - `Flag Sideways` → mapping `mesh` (4x4 Bezier control points plus the
    corner transform), multiply 90%, clipped to the base.
  - `Flag Overlay2` → mapping `rect` (the frame's inner rectangle), overlay on
    top in normal blend.
  - `Flag Overlay` → mapping `rect` over the cloth area, clipped to the cloth
    silhouette (overlay alpha, holes filled), overlay on top.
- `psd_import.py`: minimal PSD reader (layer records, RLE/raw channels, blend
  mode, opacity, clipping, `PlLd` descriptor → corners and mesh). Check: render
  each PSD's own embedded sample flag through the template and compare with the
  PSD's composite.
- Warp rendering with Pillow + numpy only: perspective for `quad`; for `mesh`,
  evaluate the Bezier patch on a fine grid and draw each cell with its own small
  perspective transform.
- Later templates: "New flag template…" from a PNG with draggable corners in
  the preview (optional milestone).

## Files

| File | Role |
|---|---|
| `legacy_of_kattail_painter/painter_data/focus_icon_model.py` (new) | Layers, setup (de)serialisation, territory masks, fitting, shape + flag rendering, filters, naming, `.gfx` merge. No Tk. |
| `legacy_of_kattail_painter/painter_data/psd_import.py` (new) | PSD reader for the template import. |
| `legacy_of_kattail_painter/painter_data/focus_icon_ui.py` (new) | `GfxWorkspace` and `FocusIconGenerator`. |
| `painter.py` | Add the GFX workspace; add a multi-state map picker. |
| `agent_tools/generate_invasion_focus_icons.py` | Thin CLI over the model (headless regeneration of a setup). |
| `legacy_of_kattail_painter/painter_data/test_focus_icons.py` (new) | Model tests. |
| `legacy_of_kattail_painter/painter_data/flag_templates/` (new) | Imported flag templates. |
| `legacy_of_kattail_painter/painter_data/focus_icon_setups/<name>/` (new) | Saved editor setups. |
| `legacy_of_kattail_painter/painter_data/generated_shapes/<name>/` (new) | Shape dumps. |

## Editor setups

"Save setup…" asks for a name and writes
`focus_icon_setups/<name>/setup.json` plus copies of every static file it uses
(background, image layers, grime/shading textures; flag templates referenced
by name). Paths in the JSON are relative to the setup folder, with a version
field. "Load setup…" restores the whole stack, including picked states and
batch filters. Setups never contain generated output.

## UI (`focus_icon_ui.py`)

- Toolbar: Load setup, Save setup, Generate…, Save, Undo, Redo, Discard drafts.
- Left: **Background** (Import…). **Layers** list with type, fixed/dynamic and
  visibility; Add image / Add flag / Add country shape, Remove, Up/Down.
  **Layer properties** for the selected layer (the table above). **Batch**
  (shown when a dynamic layer exists): filters (exclude space/non-playable,
  exclude elongated, only tags with land, manual excludes), tag count.
- Centre: preview at 4x with handles: drag moves the selected layer; for shape
  layers the fit circle and centre crosshair are shown, wheel scales, Shift+wheel
  rotates. Batch: tag combobox with previous/next, and a contact sheet window.
- Generate: bespoke asks for a name (`LOK_develop_chalsace`); batch asks for a
  group (`invade_1`, `attack_2`, `diplo`…). Batches run tag by tag with
  `after()`, a progress bar and Cancel, inside one `docs.grouped()` step.

## Output

- Batch: `gfx/interface/goals/country_targets/<group>/LOK_<group>_<TAG>.tga`,
  sprites `LOK_<group>_<TAG>` / `_shine`.
- Bespoke: `gfx/interface/goals/country_targets/<name>.tga`, sprites `<name>` /
  `<name>_shine`.
- `.gfx` merge: replace sprites with the same names, append new ones, keep
  everything else; CRLF, current block format. Names must be `[A-Za-z0-9_]+`
  and unused by sprites in other `interface/*.gfx`; replacing asks first.
- Files are staged as drafts and written by the painter's Save (with backups).
- Shape dumps (dynamic or fixed shape layers) go to
  `generated_shapes/<group or name>/` as PNG + DDS when generating.

## Milestones

1. Model: layers, shape rendering ported to Pillow + numpy (matches the CLI
   output), `.gfx` merge, setups; tests; CLI rewired.
2. Flag templates: PSD reader, import of the four templates, quad/mesh/rect
   rendering, mirroring, ideology rule; checked against the PSD composites.
3. GFX workspace: background, layer list, properties, live preview, dragging.
4. Multi-state map picker for fixed shape layers.
5. Batch: dynamic-layer rules, filters, preview browsing, contact sheet,
   chunked generation, group dialog, staging, shape dumps.
6. Bespoke save, setup save/load.
7. Validation: new + existing painter tests, real-data Tk run, Save/reload in a
   disposable fixture; README, MODLOG, PLAN, CURRENT_STATUS updated.

## Risks

- Preview speed: re-render only the changed layer and cache the rest.
- The PSD reader only needs to cover these two files' structure (one smart
  object over one base layer); other PSDs are out of scope unless they match.
- Batches as drafts: ~170 TGAs (~35 KB each) in memory, fine.
- Sprite names are global in HOI4; the collision check covers all
  `interface/*.gfx`.

## Open decisions

1. Port the renderer to Pillow + numpy (recommended) or add scipy to the
   painter's requirements.
2. Stage outputs as drafts written by Save (recommended) or write immediately.
3. "Fill shape with flag" colour option: include or not.
4. Per-tag placement overrides inside a batch (optional extra milestone).
5. "New flag template from PNG" editor (optional extra milestone).
