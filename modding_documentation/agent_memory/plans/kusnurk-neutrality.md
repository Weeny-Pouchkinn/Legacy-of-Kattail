# Kusnurk technocrats move to neutrality — 2026-11-30

**Historical mapping, superseded 2026-12-01:** unitary/nationalist content now uses
social conservative, technocrats authdem, neutrality a future kingdom placeholder.
Current implementation and validation: [ideology mapping](kusnurk-final-ideology-mapping.md).

User supersedes the earlier authdem classification: all technocrat coup content,
including country name, flag and Roko, belongs to neutrality. Authdem remains
the existing nationalist/unitary path. Preserve all approved audit repairs and
unrelated concurrent model work.

## Milestones

- [x] Trace all technocrat gates, support, leader roles, country/party names and
  flag history; verify the existing nationalist identifiers.
- [x] Move technocrat government/gates/support to neutrality and KUS-specific
  Roko/provisional roles to the existing neutrality subtype technoautocracy.
- [x] Move technocratic country/party names to neutrality; reuse existing unitary
  name and ERL party labels for authdem, restore prior authdem flag bytes.
- [x] Update regressions, verify nationalist/audit preservation, check encoding,
  references and diffs, and supersede obsolete memory statements.

## Scope choices

- Do not move the global technocracy subtype: other countries still use it in
  authdem. Change KUS's leaders to the already-defined technoautocracy instead.
- Keep the later explicit gestalt Basilisk transition.
- Neutrality's three flags already contain the desired technocrat art; keep
  their bytes. Restore authdem's pre-overwrite assets from
  `3fcb9da6e^:gfx/flags[/medium|/small]/KUS_authoritarian_democratic.tga`.
- Use existing authored names: Estalai Technocratic State / UDR - Technocrats
  for neutrality, Estalai Unitary State / ERL for authdem. No new lore or IDs.
- Clear an earlier cosmetic tag when the coup occurs so the new name/flag apply.

## Implemented behavior

- All 28 technocrat focus gates use neutrality. The provisional leader and
  Roko's character/restoration use technoautocracy, a verified subtype under
  neutrality. The global authdem technocracy subtype remains unchanged.
- KUS_event.22 and KUS_event.24 award their existing +0.10 / +0.30 popularity
  to neutrality. KUS_technocrat_propaganda supplies neutrality_drift = 0.10.
- The coup clears a preceding cosmetic tag and explicitly promotes Roko. It
  therefore presents the neutrality country name/flag even after a prior
  federal cosmetic tag. The later Basilisk gestalt transition is unchanged.
- Neutrality is Estalai Technocratic State (with matching DEF form), with
  UDR - Technocrats / Union for Democratic Renewal - Technocrats as its party.
- Authdem reuses Estalai Unitary State and ERL / Estalai Rahvuslik Liikumine
  from the existing nationalist localisation. The actual unitary events and
  their authoritarian_democracy leader remain byte-identical.
- Neutrality flag bytes are unchanged at all three sizes. Authdem's flag bytes
  are restored exactly from the parent of the earlier flag overwrite commit.

## Exact files changed in this revision

- `common/national_focus/KUS.txt`
- `common/characters/KUS - Kusnurk.txt`
- `common/ideas/lok_KUS_ideas.txt`
- `events/KUS_events.txt`
- `localisation/english/countries_l_english.yml`
- `localisation/english/parties_l_english.yml`
- `gfx/flags/KUS_authoritarian_democratic.tga`
- `gfx/flags/medium/KUS_authoritarian_democratic.tga`
- `gfx/flags/small/KUS_authoritarian_democratic.tga`
- `tools/validate_kusnurk.py`
- `modding_documentation/agent_memory/plans/kusnurk-neutrality.md`
- `modding_documentation/agent_memory/plans/kusnurk-coup-and-audit.md`
- `modding_documentation/agent_memory/CURRENT_STATUS.md`
- `modding_documentation/agent_memory/DECISIONS.md`

No new or renamed public game IDs. Existing KUS_Konstantin_Roko,
KUS_technocrat_propaganda, KUS_event.22/24/42, KUS_the_final_touches,
KUS_technocratic_coup_complete and the existing focus IDs remain. Eight existing
country/party localisation values are reassigned; no new localisation keys.
All prior approved audit fixes and the unrelated Loxian model work are retained.

## Asset provenance

Source: `3fcb9da6e^` (before the technocrat-to-authdem flag overwrite).
Restored authdem asset SHA-256:

| Size | SHA-256 |
| --- | --- |
| Normal | 8daf7ea112a1dfdde510d135f1a30dfe2a7b590f9532e228550c990ca181d2e6 |
| Medium | 74fc16d7b8feb19aa0c85689d416c584044be0c33c01e5732b7bb080fa2c15fe |
| Small | 442c365e4b0f7a37bea737df2b6cbd7d19088dc8801b46fd9fd3b74401019091 |

No generated art, format conversion or loss of alpha/dimensions.

## Validation actually performed

- `python -B tools/validate_kusnurk.py`: passed. Includes 28 neutrality gates,
  popularity/drift, Roko/provisional/restored leader subtype, unchanged global
  technocracy type, distinct ideology flags, country/party names, preserved
  authdem unitary outcomes, coup cosmetic reset and all eight earlier repairs.
- `python -X pycache_prefix=C:/Users/elowi/AppData/Local/Temp/lok_kus_pycache
  -m py_compile tools/validate_kusnurk.py`: passed, caches outside repository.
- `loc_analyzer.py` main ran via runpy with only its diagnostic output redirected
  to temporary storage: 2,275 missing / 8,050 potentially unused keys, unchanged
  from the preceding repair snapshot. No keys added. BOM/headers and duplicate
  keys checked in KUS, countries, parties and the earlier peace/news files.
- Exact initial-byte comparisons verify unchanged KUS_katzenursk_events.txt,
  KUS_decisions.txt, all neutrality flags and all event definitions except
  KUS_event.22/24/42. This includes the deferred F-2 and the later Basilisk events.
- Restored authdem flags match all historical source bytes; image sizes/modes
  agree. Original BOM and newline conventions retained in every touched file.
- `git -c core.fsmonitor=false diff --check`, `git diff --stat` and task-specific
  diffs reviewed. Touched party lines had pre-existing trailing spaces, which
  were removed only on those four edited lines so whitespace checks pass.

No game launch or CWTools run in this revision. No map/history data changed.
The earlier startup validator's KRO foreign-capital 1044 failure remains a known
separate limitation; it was not rerun for this ideology-only correction.

Next concrete check: fresh KUS campaign, trigger the defeat/coup and inspect
neutrality, Roko, the Technocratic State name, party and flag; repeat after an
existing federal cosmetic tag. Test the Roko restoration choice, and confirm the
unitary nationalist outcome still uses authdem with its own name/flag/leader.

