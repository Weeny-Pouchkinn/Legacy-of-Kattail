# Bare localisation audit (2026-12-03)

Scope: audit English player-facing raw-key exposure in the current dirty checkout.
Do not change gameplay, localisation or existing diagnostic snapshots.

## Milestones

- [x] Read instructions, current memory and existing analyser; inspect source layout.
- [x] Index English mod and installed vanilla localisation; scan explicit references,
  implicit object labels, localisation substitutions and GUI/scripted localisation.
- [x] Trace representative candidates, separate absent keys from literals, optional
  descriptions, dynamic expressions and vanilla fallback; prioritise repairs.
- [x] Save source-linked report and complete candidate inventory; validate outputs
  and record limitations in current status.

## Established constraints

- Checkout is `new-muno-xenon`, rather than the branch named in the instructions.
  Audit the checkout as it exists; preserve pre-existing changes.
- Installed launcher reports 1.20.1.0; descriptor declares supported 1.17.* and
  version 1.15.*. Installed vanilla is a comparison source, not a proven 1.17 baseline.
- Existing `loc_analyzer.py` scans only some surfaces, conflates literal names
  with keys, and overwrites `loc_analysis_results.txt` when run normally. Use its
  extraction functions read-only without replacing the snapshot.
- `rg` is unavailable; use Python/PowerShell searches.

## Completed findings

Report and source-linked implementation order:
`../bare_localisation_audit_20261203/README.md`. The complete CSV has 8,594
review/fallback rows. The principal source-gap bucket contains 482 distinct keys
at 502 references. These are candidates, including dormant definitions, rather
than an in-game exposure count. Generated, debug, template, optional and data-token
findings remain separate. No localisation or gameplay implementation was requested
or performed.

## Validation performed

```powershell
python -B agent_tools/audit_bare_localisation.py --game 'C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV' --output-dir agent_configuration/memory/bare_localisation_audit_20261203
python -m py_compile agent_tools/audit_bare_localisation.py
python -B agent_tools/audit_bare_localisation.py --help
git -c core.fsmonitor=false diff --check
git -c core.fsmonitor=false diff --stat
git -c core.fsmonitor=false diff
```

Scan: 4,221 parsed files, zero parser exceptions, 21,643 reference records;
compile/help pass. The compile cache was removed. Existing analyser extraction
functions ran read-only; the previous diagnostic snapshot was not overwritten.
Independent Python checks verified CSV status and unique-key counts, source paths
and line ranges, report link targets, source hashes and task-owned text whitespace.
Source/hash checks initially caught concurrent High Command edits; the evidence
was regenerated and all hashes subsequently matched, with unchanged result counts.

Whole-worktree diff --check reports an unrelated trailing space in
`agent_tools/templates/lok_khc.gui.in:133`. Preserve the other work; no fix to it is part
of this audit. Normal diff excludes untracked additions, so those were separately
reviewed with no-index diff and output integrity checks. No game or CWTools run.
The installed version mismatch and indirect/meta/GUI/DLC paths remain unverified.

Next concrete action: implement the report's first mechanical/UI repair batch
using approved visible names/text, then exercise the exact paths in game.
