# Testing

## Run

From the mod root:

```
python -B -m unittest discover -s legacy_of_kattail_painter/painter_data -p "test_*.py"     # everything (~310 tests, ~45 s)
python -B -m unittest discover -s legacy_of_kattail_painter/painter_data -p test_state_names.py
```

- `-B` stops `__pycache__` being written.
- Run the full suite before and after a change, and report both counts. The suite passes on a clean
  checkout. If something fails before you change anything, say so instead of "fixing" unrelated code.

## Writing a test

- Use `unittest`, one `test_<feature>.py` per store.
- Build a tiny disposable mod in `setUp` with `tempfile.TemporaryDirectory()`. Write only the files the
  feature reads, and use `Documents(root)`, a minimal `World(root)`, or `SimpleNamespace` stand-ins.
  `test_state_names.py` uses fake character and geography stores; `test_countries.py` builds a fuller
  fixture.
- Painter-owned registries live at `root / 'legacy_of_kattail_painter/painter_data/...'` inside the
  fixture, so create that folder with `mkdir(parents=True)`.
- Assert on draft text (`docs.text(path)`) and on `docs.changed`. Call `docs.save()` only inside the
  fixture, then check the bytes on disk: BOM, CRLF, and that untouched lines are unchanged.
- For generated files, also assert that the Save formatter leaves them unchanged
  (`format_changes(path, before, text) == text`) and that a second sync produces no new draft.

## UI tests without showing anything

```python
root = tk.Tk(); root.attributes('-alpha', 0)            # or root.withdraw()
errors = []; root.report_callback_exception = lambda *exc: errors.append(exc)
try:
    with patch('country_ui.messagebox.showerror', side_effect=AssertionError('unexpected error dialog')):
        dialog = SpiritDialog(root, store, 'old_spirit'); root.update()
        ...                                              # drive widgets programmatically
    self.assertEqual(errors, [])
finally:
    root.destroy()
```

Never use real mouse or keyboard automation. The user may be in a game.

## Real-data checks (read-only)

- `python -B legacy_of_kattail_painter/painter_data/benchmark_painter.py --profile` builds the real
  UI hidden, runs typical edits in memory and reports timings. It never saves.
- `python -B legacy_of_kattail_painter/painter_data/verify_real.py --mod <mod root> --output <temp dir>`
  checks current data. It writes diagnostics only under `--output`.
- A quick smoke check of a new dialog on real data: load `World`, build the store and dialog under a
  hidden root, exercise it, and **do not** call Save. Check that `world.docs.changed` holds only what
  you expect.

## What tests cannot tell you

- Whether HOI4 accepts the result. The user checks in game. Mod-level static validators live in
  `../../agent_tools/`, for example `validate_startup.py` and `fix_custom_tooltip_newlines.py --check`.
- How the real window looks. If layout matters, ask the user to look, or describe what you could not
  verify.
