# Country-load crash investigation (2026-12-05)

Branch: new-muno-xenon, existing dirty checkout preserved.

## Milestones

- [x] Inspect three fresh native crashes and current source/map relationships.
- [x] Extend map validation to require placements for every coastal land province;
      reproduce failure before repairing the source.
- [x] Add missing Jublio placements with bitmap-verified land/sea coordinates.
- [x] Run map/startup validation, review diffs and attempt affected game path.
      Launch was blocked; actual country loading remains unverified.

## Evidence and bounds

Crashes hoi4_20261205_095813, _095913 and _100043 have identical unsymbolicated
exception stacks. Their error logs identify coastal provinces 21519 and 21520
without naval-base nudger positions. The latest crash records LastRead:
start_game_command (1), IsOldSave: false. This strongly implicates the missing
placements; the stack alone does not establish a named engine function.

Current bitmap/definitions show both new provinces subdivide impassable state
1902 / strategic region 413, introduced by the December 3 filler repair. Existing
positions remain only in the original halves 21479/21480. An all-coastal scan
finds exactly these two missing positions. Previous validation checked only
historically built naval bases and incorrectly passed this defect.

Scope: add map model positions and a validator check. Preserve state ownership,
impassability, physical coastlines and built naval-base levels. Existing external
Toolpack/music diagnostics and unrelated dirty changes stay outside this repair.

## Repair and validation

- map/buildings.txt: four new rows, naval_base and matching naval_base_spawn for
  each affected province. Land pixels (1916,736)/(2427,736), world Z 2335, height
  97/10 = 9.70. Direct northern neighbor pixels are sea 21514/21510.
- agent_tools/validate_map.py: include every declared coastal land province in the
  required naval-base placement set, retaining historical built-port coverage.
- Source references searched with git grep; existing Jublio positions and
  legacy_of_kattail_painter/painter_data/state_positions.py establish the paired spawn pattern.
  Local Building modding documentation explains coordinate/sea fields.
- python agent_tools/validate_map.py: before the position repair, fails with exactly
  the two missing provinces; after repair, passes (21521 maximum ID, 20932 land
  memberships, 413 strategic regions, no X crossings).
- python -B -m unittest discover -s tools -p test_validate_map.py: 12 passed.
- python -m py_compile agent_tools/validate_map.py: passed.
- python agent_tools/validate_startup.py --help: inspected current CLI.
- python agent_tools/validate_startup.py --game
  "C:\Program Files (x86)\Steam\steamapps\common\Hearts of Iron IV": passed
  (129 modern/83 basic equipment contexts).
- git -c core.fsmonitor=false diff --check / --stat / diff: reviewed; no whitespace
  errors. Unrelated pre-existing modifications preserved. Map text CRLF retained.
- No game test: Windows launch rejected with "Computer Use was not approved to use
  hoi4". No alternate launch attempted. No fresh engine log produced.

## Exact crash evidence

All three exception Stack Trace bodies SHA-256:
70d5ece6404519bf5d90d5c3e910f47558051955a8e2412b252a1517d7da2f6a

Latest local evidence (outside repository):
../../crashes/hoi4_20261205_100043/logs/error.log lines 130-131;
../../crashes/hoi4_20261205_100043/meta.yml: LastRead start_game_command (1),
IsOldSave false. The two earlier crash directories contain the same warnings at
lines 130-131. Evidence strongly supports this repair but does not prove crash
resolution without an engine retest. No new gameplay or localisation IDs.
