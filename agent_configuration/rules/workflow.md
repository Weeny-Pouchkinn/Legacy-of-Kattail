## How the user works

- **The user tests in game.** Do not launch HOI4 or drive the desktop. Never say
  something was "tested in game"; say what static checks ran.
- No AI-generated art. For new icons reuse existing sprites (vanilla generic ones
  are fine) and say which.
- Keep code simple. Reuse one targeted decision with `targets = { ... }` or
  `target_array` rather than one decision per state; reuse existing scripted
  effects rather than writing parallel ones.
- Tooltips follow vanilla/mod style. Effects are shown in tooltips, never in
  focus/decision/event descriptions.
- The user often answers plans in one batch. For big content, propose a plan
  with open questions first; once answered, implement without re-asking.
- Shorthand in plans: prod = state productivity, pop = state population
  (manpower), PP = political power, WS = war support, authdem =
  authoritarian_democratic, coring array = `potential_cores_array`.

## Sharing the repo with other agents

Claude Code and ChatGPT/Codex both work in this repo, sometimes one right
after the other.

- Start with `git status` and the top entry of `CURRENT_STATUS.md`.
  Uncommitted changes may be another agent's unfinished work: do not revert,
  reformat, "clean up" or commit changes you did not make. If they collide with
  your task, ask the user.
- Stage and commit only your own changes, and only when the user asks.
- Hand off through the repo, not private memory. Each agent's own memory is
  invisible to the others. After substantial work, add the CURRENT_STATUS
  entry (see Project memory) and name the agent in its heading.
- Shared rules live only here and in the guide. Agent-specific files
  (`CLAUDE.md`) hold tool tips only. When the user changes a rule, update this
  file.

## Generated or tool-owned content (do not hand-edit)

- In CREDITS.txt, leave a blank line after the 3D introduction. Use one
  unindented Creator - work entry per creator in the category. Indent each
  source URL, additional work and link, licence exception and final LoK
  adaptation note. Check aliases against embedded source metadata and model
  links. Run python agent_tools/generate_credits.py after edits.
- `common/scripted_effects/LOK_rename_state_effects.txt` (painter, from
  `localisation/english/geography/<folder>/` and
  `legacy_of_kattail_painter/painter_data/state_name_lists.json`).
- `# LOK PAINTER DEMOGRAPHICS BEGIN/END` blocks in `history/states/*.txt`
  (painter).
- `common/units/names_ships/00_TAG_ship_names.txt` and starting ship names in
  `history/units/TAG_1936_naval.txt` (`agent_tools/generate_ship_names.py`, see its .md).
- `lok_khc_registry_generated.txt` (`agent_tools/generate_khc_registry.py`). The OLC files
  (`lok_olc_effects.txt`, `lok_olc_guis.txt`, `LOK_ui_olc.gui`) are hand-maintained now: edit in
  place, never rerun the old generators in `plans/olc-space-logistics/`.
- The painter owns characters, flags, focus icons, state setup and names.
  Change those through it or its input files.

## Validation (static only)

Report exactly what ran. After moving tools, verify generated header paths with the owning generator and check that Git sees every relocated input despite ignore rules.

- Always: `python agent_tools/check.py` (all files changed vs HEAD; pass `FILE ...`
  to limit it to yours). It runs `git diff --check`, brace balance, `<=`/`>=`,
  encoding and line-ending changes, loc BOM and duplicate keys, missing loc keys
  for focuses/decisions/events/tooltips, the tooltip newline rule, Python
  compile, and the validators matching the changed files or country (map
  changes: `validate_map.py`). It prints only new problems; problems already in
  HEAD count as pre-existing. Then review `git diff --stat` for unrelated edits.
- check.py does not run agent_tools/test_*.py. Run the one of every subsystem you touch, for example test_khc.py
  after changing what lok_khc_effects.txt calls.
- Validator failures are not compared with HEAD: map failures block unless
  proven pre-existing.
- `loc_analyzer.py` rewrites the tracked `loc_analysis_results.txt`; restore it
  afterwards, and expect false positives for event IDs inside focus rewards.
- Read a tool's source or `--help` before guessing its flags; most repair tools
  are dry-run by default.

## Project memory

- Promote reusable lessons into instructions before handing off. Ask what a future
  agent working on another country would need to do differently. State when the
  rule applies, the safe pattern, the failure it prevents and how to verify it.
- Treat explicit user preferences as project conventions. For engine behavior,
  cite a log, working example or test and record the game version when relevant.
  Distinguish the observed error from a proposed remedy. Keep unconfirmed theories
  in task notes until verified. Static success alone cannot establish runtime behavior.
- Edit the existing rule where possible. Keep universal requirements in AGENTS.md,
  implementation patterns in the relevant rules guide and country details
  in the country notes. Resolve contradictions, deduplicate and remove stale advice.
  When a checker missed the bug, exercise the failing case and a valid control.
- `agent_configuration/memory/CURRENT_STATUS.md` is newest-first. Read
  only the top few sections, or grep for the subsystem. Do not read it whole.
  Entries before 2026-12-01 are in `CURRENT_STATUS_ARCHIVE.md` (grep only).
- `DECISIONS.md`: grep for the subsystem; never read it whole.
- Active plans: `agent_configuration/memory/plans/<task>.md`.
- After substantial work, add a short entry at the top of CURRENT_STATUS (what
  changed, validation actually run, next step) and record real design decisions
  in DECISIONS. Facts and decisions only, no transcripts.
- Keep this file under about 1,500 words. New facts go in a subsystem doc or a
  country file, with at most a one-line pointer here.

## Finish

End with: what changed, files, important IDs, validation actually run,
uncertainties, and genuine follow-ups only.
- The user edits .gui and .yml files by hand between turns. Before regenerating or rewriting one, compare its modification time with your last write, and if it is newer edit it in place and keep their positions and texts.
