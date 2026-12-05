# Custom focus bypass audit (2026-12-03)

## Scope and policy

Proposal only: inspect all authored national focuses in the current checkout,
including shared focuses and the modified generic tree as a comparison. Do not
edit gameplay scripts. Recommend bypasses only when no substantive reward,
cost, event outcome, flag, decision unlock or other secondary effect is lost.
Ownership is distinct from control. Check indirect rewards and downstream
`has_completed_focus` consumers before recommending a condition.

Actual checkout: `new-muno-xenon`, initial HEAD `e788fa5e2`, rather than the
branch named in the repository instructions. Existing painter edits and the
untracked Katzenursk fix plan belong to other work and must be preserved.

## Milestones

- [x] Read repository instructions, relevant focus documentation and memory;
      establish branch and initial worktree state.
- [x] Inventory and screen every uncommented focus definition; inspect potential
      candidates, existing bypasses and directly coupled events/effects.
- [x] Produce source-linked candidate/exclusion tables and implementation batches,
      including ownership and mixed-reward acceptance scenarios.
- [x] Check report references/counts, review the complete documentation diff and
      record outcomes in CURRENT_STATUS.md.

## Validation boundary

Static audit of current source only. No fresh game or CWTools validation is
claimed. Empty/stub rewards are not proof that a focus is safe to skip: its
completion can unlock decisions or act as a political choice elsewhere.

## Deliverables

`modding_documentation/agent_memory/focus_bypass_audit_20261203/README.md` and a
machine-readable inventory, candidates table and evidence JSON alongside it.

## Findings

836 uncommented authored focus definitions (780 custom + 56 generic), 54 existing
bypasses and no duplicate IDs in the inventory. 23 straightforward
candidates and 1 conditional candidate; 63 inspected near misses excluded or
already covered, 10 existing bypasses explicitly flagged for review. The README
contains all exact IDs, sources, conditions, ordered implementation work and
the required acceptance scenarios. No gameplay implementation is authorized by
this proposal-only request.

Source edits from other work appeared during the audit; final evidence pins the
reviewed bytes rather than attributing those changes to this audit. Preserve them.
All 18 focus source files pass the final quote/comment-aware brace scan and its
independent cross-check. Source parsing is not proof of engine load/reachability.

Read-only checks: repository text and tracked-git reference searches, all authored
reward/lifecycle screening, focused event/effect and economic callback tracing,
LMB/RQA immediate history-core lookup and independent quote/comment-aware brace
scan. Artifact count/reference/hash checks and exact diff outcomes follow below.

## Final validation

- `python -B C:/Users/elowi/AppData/Local/Temp/check_focus_bypass_audit.py` passed:
  836 unique definitions (780 custom / 56 generic), 23 candidates + 1 conditional,
  10 existing-bypass review rows, independent 836-definition count, all 18 focus
  files brace-balanced, 44 unchanged source hashes, 117 resolving local links,
  23 required country tags and 20 required states verified. Existing status body
  preserved. This was temporary read-only audit tooling, not a game validator.
- `git -c core.fsmonitor=false diff --check -- modding_documentation/agent_memory/CURRENT_STATUS.md`
  passed. New audit artifacts were checked for whitespace and reference consistency.
- `git -c core.fsmonitor=false diff --stat` and `git -c core.fsmonitor=false diff`
  were run; the audit's status insertion and complete generated documentation
  were reviewed. The full diff contains extensive concurrent work unrelated to
  this audit; no gameplay/painter changes were made by the audit.
- Whole-worktree `git -c core.fsmonitor=false diff --check` failed on unrelated
  concurrent trailing whitespace in `tools/templates/lok_khc.gui.in:133`
  (`format = left `). It was left outside this documentation task.
- No CWTools, game launch, fresh log, game validators or playtest scenarios run.
  Implementation and the README acceptance matrix remain future work.
