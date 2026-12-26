# Painter audit and plans - 2026-12-24

Status: PROPOSED. No Painter code changed. Audited at 3091802b4.
Existing work this builds on: painter-optimization.md, ../painter_optimization.md.

## Method and limits

- 355/355 tests pass (63 s in one process).
- Bugs marked CONFIRMED were reproduced on temporary fixtures or in the real UI with
  the disk writer stubbed out. Nothing was saved to the mod.
- Timings are single runs on real data on this PC, without a profiler unless stated.
  They vary by run (Save measured 1.0 to 1.5 s for the same edit).
- Read closely: model, source_io, file_layout, script_format, focus_tree_*, and the save,
  sync and close paths. Sampled only: geography, railway, OOB, country and character
  editors, focus icon renderer. Not reviewed: migration and installer scripts.

## Findings

| # | Sev | Finding | Evidence |
|---|---|---|---|
| 1 | High | An external edit to a file with a draft blocks Save until restart. Discard does not help: `Documents.reset` (model.py) keeps the old `originals` and `snapshots`, so the next edit starts from stale text and is refused again. No reload command exists, though the error says to reload. | CONFIRMED, fixture |
| 2 | High | Unexpected errors in Tk callbacks vanish. The shortcut runs pythonw (no stderr) and no `report_callback_exception` is installed. `Painter.save` catches only ValueError, OSError and UnicodeError, so another exception makes Save do nothing visibly. | CONFIRMED, script with no stderr |
| 3 | High | Rollback stops at its first failure (`write_changes`, source_io.py). With file c locked and b locked on restore, a and b kept new bytes, c old, and the error did not mention the partial state or the backup. Needs two failures, so rare. | CONFIRMED, fixture |
| 4 | Med | A refused Save leaves formatter edits in the drafts as extra Undo steps (1 became 3) and skips `_sync`. The next Focus Trees edit then fails with "Source changed. Reopen tree." | CONFIRMED, real UI |
| 5 | Med | Unsaved drafts exist only in memory. A crash, or the restart that #1 forces, loses them. | Code reading |
| 6 | Med | Files the Painter read but did not edit are not checked at Save. Generated output, such as rename effects, can be built from stale inputs. | Code reading |
| 7 | Med | focus_tree_ui.py and focus_tree_model.py (about 900 lines, newest module) have 2 tests. Dialog apply, delete, duplicate, notes and effect insertion need cover. | Test count |
| 8 | Low | `setup.json` and saved shapes are written in place (`save_setup`, `save_shape`). `write_outside` deletes the old folder before writing the new one. A crash can lose the old version. | Code reading |
| 9 | Low | `prepare` (file_layout.py) sorts whole files without the token-preservation check the formatter has. No loss was observed. | Code reading |
| 10 | Low | Some cache signatures use `id()` of drafts (`_portrait_size`, `spirit_icon_catalog`). A reused ID could show a stale result. | Code reading |
| 11 | Low | Backups have no retention: 2.1 GB. 27 moon_map runs use about 1.6 GB, one save (20261124_155821) 127 MB, all other saves together about 90 MB. Git-ignored. | Measured |

Checked and not a current problem: mixed line endings (Save would normalise them) and
cp1252 files (a character outside cp1252 raises). The mod currently has 0 of either.

### Where time goes

| Action | Time | Main cost |
|---|---|---|
| Start | about 4.7 s | imports 0.6, World 2.0, demographics 0.2, window 1.9 |
| First spirit icon catalogue | 2.9 s, 16.6 s on the first run (profiled) | opening about 6,700 image headers; suspected cold disk cache or antivirus |
| Save, one state | 1.0 to 1.5 s | demographics normalised 3 times 0.45, name sync 0.43, membership check 0.23 |
| Save, one loc file | 2.0 s | same, plus `_sync` 0.53 and duplicate-key scan 0.11 |
| Undo or Redo | 0.14 to 0.2 s, 0.34 to 0.44 s on Focus Trees | every panel refreshes |
| Paint stroke, map frame | 0.05 to 0.08 s, 0.03 s | fine, leave alone |

Memory was 468 MB, peak 645 MB. No action proposed.

## Plan A - Save safety (do first)

Fixes 1 to 4 and 6. Files: model.py, source_io.py, painter.py, tests.

1. Error reporter: install `root.report_callback_exception` in `main`. Append the traceback
   to a git-ignored `painter_data/painter_errors.log` and show one dialog per distinct error.
   Make `Painter.save` route unexpected exceptions there too.
2. Failed Save restores drafts, undo, redo and revision to their pre-Save state, then syncs.
3. Rollback tries every file, then raises one error listing the restored files, the
   unrestored files and the backup folder.
4. `Documents.conflicts()` compares size and mtime, then bytes, for all loaded files. Save
   lists every conflicting draft at once and warns when a loaded input changed.
5. Reload from disk command. Drafts on files unchanged on disk survive. For conflicting
   drafts, write a copy to the recovery folder, then load the disk version. Refresh the
   file inventories, states, regions, definition.csv and localisation as well as text.
   Make Discard reread from disk through the same path.

Done when: each CONFIRMED case above is a regression test that failed before the change;
an external edit can be recovered from without a restart; failed Save leaves drafts identical.

## Plan B - Draft recovery

Fixes 5 and 8. Depends on A (shared recovery folder and conflict check).

1. After 30 s idle with changed drafts, write them atomically to `painter_data/recovery/`
   with the hash of each original. Never write mod files. Delete after Save or Discard.
2. On startup offer Restore, Keep for later or Delete. Restore only files whose hash still
   matches; list the others.
3. Use `atomic_bytes` for setups and shapes. Build `write_outside` in a sibling temporary
   folder and swap it in.

Done when: tests cover restore, hash mismatch and a failed write that keeps the old file.

## Plan C - Faster Save, icons and startup

Independent of B. Do after A because both touch Save. Measure each step alone.

1. Save: normalise demographics once per revision instead of 3 times. Reuse parsed state
   snapshots in `StateBoundaryStore.validate_save`. Skip name sync when none of its inputs
   changed since the last sync. Target: a one-state Save under 0.7 s.
2. Icons: persist header results in a git-ignored cache keyed by path, size and mtime. For
   the 3,398 EaW files, stat took 0.03 s against 0.29 s for reading headers. Replace `id()`
   signatures (finding 10) here. Target: under 1 s after the first run.
3. Startup: `World` and `CharacterStore.loc_records` both read localisation; share one read.
   Defer OOB source loading (0.55 s) until its controls are shown. Target: under 3.5 s.
4. Sync: skip panels whose tab is hidden and refresh them when shown, as Focus Trees does.

Done when: benchmark_painter.py gains Save (stubbed writer) and Focus Trees timings, before
and after numbers are recorded, and Undo, Cancel and external reload still invalidate caches.

## Plan D - Tests

1. Focus Trees: cover the gaps in finding 7, plus a multi-tree file and Undo.
2. Sorting: assert that `prepare` keeps every entry and comment, and add the check at runtime.
3. Speed: 3 parallel processes took 40 s against 63 s. The longest group was 37 s, so
   balance groups by duration. Put it in `agent_tools/` as a small runner.

## Plan E - Storage (needs a decision)

Default: delete nothing. Proposed rule for Painter saves: keep all from the last 30 days and
the newest 50. Add a listing tool that prints what it would remove and asks first.
The moon_map backups come from agent_tools/apply_moon_map.py, so handle them separately.

## Not recommended

- Splitting painter.py or restyling the code now. Large diffs, no user benefit, and other
  agents edit these files.
- Threads for loading. Tk and the shared draft store make the risk larger than the gain.

## Order

A, then the Focus Trees tests from D, then C1 and C2, then B, then the rest.
A and C1 change the same Save code and must not run in parallel.

## Decisions for the user

1. Conflicting drafts on Reload: save a copy and load the disk version (proposed), or
   attempt a line merge? A merge is more convenient but can produce wrong script.
2. May old moon_map backups be removed, and which should stay?
