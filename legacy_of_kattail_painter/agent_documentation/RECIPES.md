# Recipes

Short patterns copied from working code. Before you write something new, look for the closest
existing feature and copy its shape. For example, `state_names_model.py`/`state_names_ui.py` is a
recent, small, well-tested store and UI pair.

## Edit a value inside a script file

```python
text, nodes = world.docs.parsed(rel)            # cached parse of the current draft
node = child(nodes, 'state')                    # first child with that key (model.child)
target = child(node.children, 'manpower')
world.docs.replace(rel, text[:target.value_start] + '12000' + text[target.end:])
```

- Splice by node positions; never rebuild the file from the tree.
- After one `replace`, any nodes you are still holding are stale. Re-parse before the next splice in
  the same file, or splice from the end of the file towards the start.
- Save formats the edited blocks for you, so you don't need to hand-indent.

## Several files in one action

```python
with world.docs.grouped():          # one Undo step; rolled back if anything raises
    world.docs.replace(script_path, new_script)
    characters.set_loc(key, label)  # or the owning store's loc writer (see below)
    world.docs.stage_bytes(dds_path, dds_blob)
```

## Write localisation

- Use the owning store's loc writer. It updates the key where it is already defined and appends it
  otherwise. The signatures differ, so check the one you call:
  - `CharacterStore.set_loc(key, text)`;
  - `GeographyStore.set_loc(preferred_file, key, name)`;
  - `CountryStore.set_loc(preferred_file, key, content)`;
  - `MapCatalogStore.set_loc(file, key, content)`;
  - `TraitStore.set_localisation(key, name, description)`.
- Read values through `CharacterStore.localisations()`, which sees drafts.
- New loc files: create them through `docs.replace(path, 'l_english:\n...')`. Documents gives a new
  `.yml` file a BOM. Keep the `l_english:` first line.
- Mod convention for text the agent invents rather than the user supplying it: add the comment
  `#AI-Generated Placeholder, change later!` after the entry (see the mod-level rules).

## Add a store

1. Create `<feature>_model.py` with a class taking `(world, characters, ...)`. Keep the paths it owns as
   module constants (mod-relative POSIX strings).
2. Read through `world.docs` or `characters.parsed`. Cache derived data keyed on `docs.revision`, or
   use `characters.cached`.
3. Edit methods splice text and call `docs.replace` inside `grouped()` when they touch more than one file.
4. If it can block a bad save, add `validate_save()` and call it from `Painter.prepare_save`.
5. Create it in `Painter.__init__` after its dependencies.
6. Add `test_<feature>.py` with a disposable fixture mod (see TESTING.md).

## Add a workspace, tab or panel

1. Create `<feature>_ui.py` with `class FeatureWorkspace(ttk.Frame)` taking `(parent, app)`, where
   `app` is the Painter. Build the widgets in `__init__` and add `refresh()`.
2. In `Painter._build`, add a frame to the right notebook (`self.workspace`, `self.tabs` or
   `self.sidebar_tabs`) and instantiate the workspace.
3. Call its `refresh()` from `Painter._sync()`, guarded with `getattr(self, 'x', None)` if it is
   created lazily.
4. For pickers, use `ChoiceBox(parent, values=[Choice(code, label), ...])` and read `.get()` for the code.
5. Report errors with `messagebox.showerror(title, str(exc), parent=...)` and catch `ValueError`,
   `OSError` and `UnicodeError`, as `Painter.save` does.

## Add a map click mode

- Add the radio option to the mode lists in `Painter._palette_panel`, or add a brush or layer to the
  comboboxes in `Painter._build`.
- Dispatch in `Painter.pick` before the generic brush handling. Exclusive pickers check their own
  attribute at the top, as `states_picker`, `geography_picker` and `localized_names` do.
- Redraw with `self.schedule_map()`, or `self.refresh_map()` when data changed.

## Generate a mod file from painter data

Follow `StateNames.render_effects` / `sync`:

- Render the whole generated text deterministically, with sorted order and stable formatting.
- Keep hand-written definitions that the generator does not own (`_kept_definitions`).
- Emit layout the Save formatter leaves unchanged. Test with
  `script_format.format_changes(path, before, generated) == generated`. Otherwise every Save rewrites
  the file.
- Only `replace` when the text differs, so that a no-op sync does not create a draft.
- Add the file to the "generated" list in the mod's `AGENTS.md` and in RULES.md here.

## A command-line tool that uses painter code

```python
ROOT = Path(__file__).resolve().parents[1]                      # mod root (tool in <mod>/agent_tools/)
sys.path.insert(0, str(ROOT / 'legacy_of_kattail_painter/painter_data'))
from model import World
world = World(ROOT)
# ... stage edits with world.docs ...
count, backup = world.docs.save()                               # guarded write with backup
```

- If the tool writes files itself instead, back up the originals first. Put the backups in
  `legacy_of_kattail_painter/painter_data/backups/<tool>_<timestamp>/` and keep the BOM and line endings.
- Default to a dry run or report mode, and write only with `--write`.
