# Rules for changing the painter

Use [the shared file layout](../../agent_configuration/rules/file_layout.md). Route writes with painter_data/file_layout.py. Keep sorting at the Save boundary, after span edits and before validation. Add fixture coverage for new destinations.

The painter edits a real mod that the user plays and tests. These rules keep that safe. The mod-level
rules in `../../AGENTS.md` and `../../agent_configuration/rules/hoi4-modding-guide.md` also apply. They cover the
user's working style, localisation conventions and shared-repo etiquette.

## 1. All mod edits go through the draft store

- Feature code never writes mod files with `open()`/`write_bytes()`. It calls `world.docs.replace(path,
  text)` for text and `world.docs.stage_bytes(path, blob)` for binaries (DDS, PNG). **Save** then writes
  everything at once with backups, conflict checks and rollback (see ARCHITECTURE.md).
- Wrap one user action that touches several files in `with world.docs.grouped():`. That makes it a single
  Undo step, and if an exception is raised inside the block, every draft it touched is restored.
- Exceptions: outputs that are explicitly *outside the mod*, which are written immediately into
  `painter_data/` folders. Examples are "Generate outside mod" icons in `generated_icons/`, saved
  setups, shapes, library images and focus tree prototypes (`focus_prototypes/`). Keep them under `painter_data/`, never elsewhere in the mod.
- The only things that may write without the user pressing Save are tests on disposable fixtures and
  one-off tools the user asked for. Such tools must back up the files they change (see RECIPES.md).

## 2. Never damage the bytes you don't mean to change

- Edit text by splicing at parser positions (`Node.start`, `value_start`, `end`) or by line. Do not
  regenerate a whole file from a parse tree, because that loses comments and layout.
- Keep encoding and line endings. `Documents` does this for you through `encode_source`: it keeps the
  UTF-8 BOM and CRLF/LF of the original. New `.yml` files are written as UTF-8 with BOM. Don't bypass it.
- English localisation files must keep the BOM and the first line `l_english:`. Save refuses duplicate
  loc keys across files, so edit the existing definition instead of adding a second one.
- Never hand-edit files the painter generates. Change their inputs and let the painter regenerate them:
  - `common/scripted_effects/LOK_rename_state_effects.txt` (from the name lists);
  - `# LOK PAINTER DEMOGRAPHICS BEGIN/END` blocks in `history/states/*.txt`.

## 3. Codes are stored, labels are shown

- Lists show localized names but store script codes. Use `select_ui.Choice(code, name)` and
  `ChoiceBox`; `.get()` returns the code. A display label must never end up in a script file as an ID.

## 4. Tests and checks never touch the real mod

- Tests build disposable mods in `tempfile.TemporaryDirectory()`. Benchmarks and `verify_real.py` read
  the real mod but must never call Save.
- UI checks run with hidden windows: `root.withdraw()` or `root.attributes('-alpha', 0)`. They collect
  Tk callback errors through `root.report_callback_exception`. Do not steal focus or drive the user's
  mouse and keyboard. The user may be playing HOI4 at the same time.
- Do not launch Hearts of Iron IV. The user tests in game. Report which static checks you ran; never
  claim something was tested in game.

## 5. Respect the user's work

- `git status` first. Uncommitted changes may belong to another agent or to the user. Don't revert,
  reformat or commit them. Commit only when asked.
- A painter that is open holds unsaved drafts in memory, and Save refuses files that changed on disk
  since they were loaded. If you edit mod files while the painter is open, tell the user to reload.
- To stop a running painter, kill it by its exact process ID, never by name pattern.
- Backups in `painter_data/backups/` are the user's safety net. Don't delete them without asking.
