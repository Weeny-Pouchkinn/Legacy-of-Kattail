# Katzenursk playtest repairs - 2026-12-03

User authorizes all fixes from the 2026-12-03 catalogue. Baseline is committed
checkout e788fa5e2 (`new-muno-xenon`); preserve concurrent work. The original
catalogue is evidence of the pre-repair session, not a mutable test result.

Milestones:

- [x] Repair KUS rewards, nuclear threat, retirement and state/country scope errors.
- [x] Repair missing rewards/templates, PM database roles, elections and diplomacy.
- [x] Repair occupation/High Command localisation and known icon/asset errors; V-01 runtime attribution remains pending.
- [x] Inspect and repair map/history diagnostics with coordinated validation.
- [x] Identify external providers and prepare/test all compatible repairs; installed locations are outside writable roots.
- [x] Run regression/reference/localisation/map checks and record each catalogue outcome.

Keep all 35 groups accounted for. Informational notices need no speculative game
changes. Record unavailable external sources or engine-only verification plainly.
Retain the latest approved political ideology mapping and deferred F-2 decision.

Checkpoint: KUS/CKG checks pass; High Command owner guards and database roles are
implemented. Generator inputs now preserve authored role labels/card layout;
scrollbar/extent matches actual card dimensions. Known absent icons supplied.
Two event DDS assets re-exported without mip chains with exact decoded pixels;
Loxian mesh's embedded texture strings now point to lossless DDS exports of the
existing PNGs. Roqualian attack WAV resampled 48 to 44.1 kHz.

Map: six 511-pixel filler provinces split into 21516–21521, retaining state 1902
and region 413 footprint/ownership; definitions/coasts/adjacency/stack positions
updated. 38 river pixels repaired. agent_tools/validate_map.py passes (21521 maximum ID,
20932 assigned provinces, 413 regions, no X crossings). map_repairs.json records
every river change and before/after hashes. Capital 1045 is owned KRO's highest-VP
city (Magnitokronsk). Startup validator now advances past the capital and exposed
a pre-existing missing-buildings handling bug; zero-buildings fallback repaired.

Installed Toolpack+ (2735339350) and TFR music (3350892196) sources identified.
Their files and launcher descriptors are outside writable roots. A reviewable
hash-locked manifest/application helper is prepared. All 49 repairs apply to
temporary copies, repeat changes zero files, and installed input hashes remain
unchanged. No installed addons were modified. Remaining local installation:
python agent_tools/apply_playtest_addon_fixes.py --apply.

Final outcomes and exact validation: ../katzenursk_log_audit_20261203/FIXES.md.
All source/asset/static checks pass; no game/CWTools run. A fresh game log must
verify the uncertain V-01 origin and actual reward/event/asset behavior. No
speculative changes made for the engine AI/front/parser-summary notices.
