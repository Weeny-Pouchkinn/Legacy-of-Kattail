# Pitfalls

Things that broke before. Add to this list when you find a new one.

## Drafts and saving

- **Stale nodes after a splice.** `Node` positions refer to the text they were parsed from. After
  `docs.replace`, re-parse before the next splice in the same file. Save formats only at the operation
  boundary for this reason (`format_script_drafts`).
- **"File changed outside the painter; reload before saving."** Save compares disk bytes with the
  bytes loaded at startup. If you or a tool edit a mod file while the painter is open, the user must
  restart it. Discard does not help: `Documents.reset` keeps the old disk snapshots (fix planned in
  `agent_configuration/memory/plans/painter-audit-20261224.md`). Tell them.
- **The Save formatter rewrites generated text.** If a generator emits a layout the formatter changes,
  for example a one-line `set_province_name = { id = 1 name = X }`, the next Save changes the file again.
  Emit the formatter's layout and test it for identity (RECIPES.md).
- **A store that lays out a whole file itself** (column alignment, grouping) must add the file to
  `script_format.OWN_LAYOUT`, or Save re-formats every changed line and collapses the padding
  (`interface/LOK_named_leader_portraits.gfx` is the example).
- **Layer masks have two frames.** A relative mask (`Layer.mask_relative`, the default) is not
  canvas-sized: read it with `canvas_mask(layer, canvas, renderer.geometry(layer))`, never
  `mask_array`, which only handles fixed masks.
- **A no-op sync must not create drafts.** Compare before calling `replace`. `Documents.replace`
  ignores identical text, but building a slightly different string, such as one with different
  newlines, still counts as an edit.
- **Duplicate loc keys are refused at Save.** Search `loc_records()` for an existing definition and
  update that one.
- **Undo for dialogs.** A Cancel that must drop several edits restores `docs.drafts`, `undo_stack` and
  `redo_stack` from a snapshot and bumps `docs.revision`. `grouped()` alone only protects against
  exceptions.

## Encoding

- Mod text files are mostly UTF-8 (English loc with a BOM), and some are cp1252. Always read through
  `docs.text` / `read_text`, which falls back to cp1252, and write through `Documents`, which keeps the
  original encoding, BOM and CRLF/LF.
- In loc and script strings, `\n` is the two characters backslash and `n`. Inside Python source, write
  `"\\n"` or a raw string. Shells (bash heredocs, PowerShell here-strings) can also eat or double
  backslashes. When code contains escape sequences, prefer writing files with your editor tools over
  shell heredocs.

## Paths

- Inside the painter, use mod-relative POSIX paths (`'history/states/1.txt'`). `Documents._path`
  rejects paths outside the mod root.
- Painter-owned files are under `legacy_of_kattail_painter/painter_data/`. That folder is two levels
  below the mod root: use `parents[2]`, not `parent.parent`.
- Windows: paths contain spaces (`Paradox Interactive`, `Hearts of Iron IV`). Quote them in shell
  commands.

## UI

- Tk callbacks swallow exceptions into stderr unless you set `report_callback_exception`. In tests,
  collect them and assert the list is empty.
- `ChoiceBox.commit()` silently restores the old choice when typed text is not an exact entry. For a list
  the user types into, resolve it with `focus_prototype_ui.chosen`, which accepts one match or raises.
- UI tests that call `ChoiceBox.set` skip what a user does. Also test typed text, empty fields and first use
  with nothing saved.
- `ChoiceBox` returns the **code**, so don't compare it with display labels.
- `painter.py` is large. Grep for the method you need, such as `def pick`, `def _sync` or
  `def save`, instead of reading the whole file.
- Image previews must keep a Python reference to the `PhotoImage` object, for example on `self`.
  Otherwise Tk shows a blank image.

- **Do not reuse Tk method names** for attributes or helpers of a widget class (`focus`, `frame`,
  `_options`). Tk calls some of them itself and fails far from the cause.

## Stellaris portraits

- A whole figure can be one mesh with overlapping triangles: draw them in file order, never one
  texel per pixel. Order separate meshes by depth, largest z first; the shader has no depth test.
- Parts of one model can carry different bind poses. The game poses one skeleton, so
  `bind_poses` takes the value most parts share.
- A colour can belong to one upgrade stage (`tied_texture`), and many mods use one picture
  (`texturefile`) instead of a model.
- New widgets report `winfo_reqwidth() == 1` until `update_idletasks()`; call it before laying out by width.
- Closed or displaced eyes and a seam on the chin mean mixed skeletons. `bind_poses` breaks a tied vote
  towards the part that sides with the majority on the other bones.
- Scientists and operatives have their own backgrounds (`ROLE_BACKGROUNDS`); pass `batch` to `finish`.
- Raise `DRAWING` in `stellaris_batch_ui.py` when the renderer draws differently, or old pictures stay cached.
- Read their textures with `read_texture`: Pillow takes half a second for one uncompressed DDS.
- New generic art belongs in `large_portraits/generic` and `small_portraits/generic`, on the group's
  placeholder sprites first. Use `art_paths` and `place_sprites`; never invent a parallel folder.

## Performance

- **`focus_icon_model.blur` is approximate for wide blurs** (half resolution, mean error ~0.02%).
  Use `_blur_exact` where exact values matter. The GFX preview redraw is throttled
  (`schedule_render`), not debounced: do not reintroduce `after_cancel` there or drags stop updating.

- `World` loads every state at startup. Avoid per-click full rescans: use the store caches keyed on
  `docs.revision`, and `characters.files()` inventories.
- Map rendering is limited to the visible box. Use `schedule_map()`, not repeated `draw_map()`, while
  dragging.
- Measure with `benchmark_painter.py --profile` before and after any change that could be slow.

## Process and environment

- The painter runs as `pythonw.exe` from the shortcut, so it has no console. Tracebacks at startup
  only appear in the error dialog, or when you run `run_painter.bat` or `python -B painter.py`.
- After moving the mod folder, rebuild the shortcut with `make_shortcut.py`, because shortcuts hold
  absolute paths.
- Only one painter should edit the mod at a time. Two instances would each refuse the other's
  changes at Save.
- The culture mapmode's colour block ends with a "no culture -> grey" fallback that must stay
  last. `set_map_color` inserts new id branches after the last id branch, not at the block end.
- **Icon generator edits need no undo code.** `FocusIconGenerator.record()` compares the composition with
  the last step, and `schedule_render()` queues it. Call `record()` before and after a one-click action so
  it does not merge with typing. Undo replaces `self.comp`, so never keep a layer object across edits.

## Focus icons and canvas captures

- Many mod focus icons have no `GFX_` prefix, and `CharacterStore.image` treats such names as file paths. Look the sprite up in `sprites()` and pass its texture.
- Pan a canvas before placing an embedded window. Panning afterwards leaves ghost images.
- To see a layout without showing it, place an `overrideredirect` window off-screen with alpha 0.99 and use PrintWindow. With alpha 1 Windows does not paint it and the picture is black.
