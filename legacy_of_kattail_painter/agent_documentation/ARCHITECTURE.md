# Architecture

```
 mod files on disk ──read──► Documents (world.docs) ◄──replace / stage_bytes── stores (*_model.py)
                              originals | drafts | undo/redo                      ▲         │
                                      │                                         calls    reads
                                    Save                                          │         ▼
                    format → validate → write_changes (backup, guard, rollback)  workspaces (*_ui.py)
                                                                                 inside Painter (painter.py)
```

## Startup (`painter.py: main`)

1. `set_app_id()` gives the process its own Windows taskbar identity, and `apply_app_icon(root)` sets the
   window and taskbar icon from `assets/painter_icon.ico` and `.png`.
2. `World(mod_root)` loads the basics eagerly: localisation (English and replace), country tags,
   country histories, every state history, `map/definition.csv` and strategic regions. Load errors
   become `world.warnings`; they are not exceptions.
3. `Setup(world).load()` evaluates the startup demographics (`demographics.py`).
4. `Painter(root, world, emblems)` creates every store, then builds the notebook tabs **MAP, CHARACTERS,
   COUNTRIES and GFX**.
   - The MAP tab has a sidebar notebook with *Paint*, *State setup* and *Sources*.
   - Its main notebook has the map, source fields, flags, *Map definitions* and *States / regions / VPs*.
   - The brush mode radio buttons, boundary controls and land OOB controls (`LandOobControls`) are in
     the Paint sidebar tab, built in `Painter._palette_panel`.

## The draft store: `model.Documents` (`world.docs`)

| Member | Meaning |
|---|---|
| `text(rel)` / `binary(rel)` | Current content: the draft if there is one, else the disk version, loaded lazily. A missing file reads as `''` or `None`. |
| `parsed(rel)` | `(text, nodes)`, cached by text identity. |
| `replace(rel, new_text)` | Validates the text (parses scripts; for `.json` loads it; for `.yml` checks the header and duplicate keys), then stores the draft and pushes Undo. |
| `stage_bytes(rel, blob)` | Same for binary files. |
| `edit(rel, node, new)` | Replaces one node's value. |
| `grouped()` | Context manager: everything inside becomes one Undo entry. On an exception, every draft it touched is rolled back. |
| `undo()` / `redo()` / `reset()` | History. `reset()` drops all drafts. |
| `changed` | Paths whose draft bytes differ from disk. |
| `revision` | An integer bumped on every change. Caches compare against it. |
| `originals` / `snapshots` | Decoded and raw disk content at load time, used by the conflict guard. |
| `before_save` | Hook called first by `save()`. The Painter sets it to `Painter.prepare_save`. |

### Save (`Painter.save` → `Documents.save`)

1. `Painter.save` commits pending state-boundary edits and normalises demographics. If anything
   changed, it calls `StateNames.sync()` to regenerate the rename effects.
2. `Documents.save()`:
   1. `before_save()` runs `Painter.prepare_save`, which runs each store's `validate_save()` /
      `prepare_save()`. Raise `ValueError` there to block a bad save with a message.
   2. `format_script_drafts()` (`script_format.py`) tidies the layout of only the edited blocks in
      changed script files. It checks that every token and comment is unchanged.
   3. `validate_localisation_changes()` checks the BOM and refuses duplicate keys.
   4. `source_io.write_changes(root, {rel: (disk_bytes_at_load, new_bytes)})`:
      - refuses if any file changed on disk since load ("reload before saving");
      - copies the originals to `painter_data/backups/save_<timestamp>/` with a `manifest.json` of hashes;
      - writes each file atomically (temp file plus `os.replace`). A `None` blob deletes the file;
      - if a write fails, the files already written are rolled back.
3. `Painter._sync()` refreshes every store and panel from the new state.

## Stores (`*_model.py`)

A store owns one domain and is created once in `Painter.__init__`. It usually receives `world` plus
the other stores it needs. Its job:

- read the mod files it owns via `world.docs` and turn them into plain objects or choices;
- offer edit methods that splice text and call `docs.replace` (use `grouped()` for multi-file edits);
- `validate_save()` / `prepare_save()` hooks, wired into `Painter.prepare_save`;
- `sync_world()` or a cache, so data is recomputed when `docs.revision` changes.

`CharacterStore` (`character_model.py`) is the shared helper hub that most stores receive:

| Member | Use |
|---|---|
| `files(prefix, suffix)` | Mod file inventory, including draft-only new files. |
| `parsed(rel)` | Cached parse. |
| `loc_records()` | key → [(file, line, raw value)], aware of drafts. |
| `localisations()` | key → unescaped text. |
| `choices(kind)` | Cached `Choice` lists, e.g. `'countries'`. |
| `cached(key)` | Revision-aware cache. Each key is invalidated by the folder prefixes that changed (see the method). |
| `set_loc(key, text)` | Upserts into the characters loc file. Other stores have their own loc writers for their files (see RECIPES.md). |

Store dependency order (from `Painter.__init__`): Character → MapCatalog → Country → Diplomacy →
LandOob → Geography → StateNames → Imperium → Railway → StateBoundary → MapRenderer.

## Workspaces and dialogs (`*_ui.py`)

- A workspace is a `ttk.Frame` built as `SomeWorkspace(parent_frame, app)`, where `app` is the `Painter`.
  It reaches data through `app.<store>` and `app.world`, and exposes `refresh()`, which
  `Painter._sync()` calls after Undo, Redo, Save or Discard.
- Dialogs are modal `tk.Toplevel`s. They edit drafts and then call back into the app. On Cancel, the
  pattern is to snapshot `docs.drafts`, `undo_stack` and `redo_stack` and restore them (see the
  `MapDefinitionDialog.ok` error path in `painter.py`).
- Searchable pickers use `select_ui.ChoiceBox(values=[Choice(code, label)...])`. It matches the code and
  the localized name, accent-insensitively. `HintEntry` (`state_names_ui.py`) is an entry with grey
  placeholder text.

## Map

- `World.load_map()` reads `map/provinces.bmp` into `world.map_ids` (province ID per pixel).
  `world.province_states` and `world.province_regions` map provinces to their state and region.
- Drawing: `Painter.draw_map` → `MapRenderer.composite(MapConfig, overlay, ...)` → `World.map_image(layer=...)`
  plus annotations (names, VPs, numbers, railways). Rendering is limited to the visible box and scheduled
  with `schedule_map()` / `flush_map()`.
- Clicks: `Painter.pick(event)` turns the pixel into a province ID and then dispatches. Active pickers
  (states picker, geography picker, capital picker, localized names) take the click first. Otherwise
  it goes to the current brush or palette (railways, OOB, owners, culture and so on) through `World.paint`
  and store methods.
- View layers are the `layer` combobox values. Brushes are the `brush` combobox values. Both are
  hard-coded lists in `Painter._build`.
