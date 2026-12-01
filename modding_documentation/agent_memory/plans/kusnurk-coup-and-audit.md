# Kusnurk coup, North Akiba settlement and non-technocrat audit

**Historical mapping, superseded 2026-12-01:** unitary/nationalist content now uses
social conservative, technocrats authdem, neutrality a future kingdom placeholder.
Current implementation and validation: [ideology mapping](kusnurk-final-ideology-mapping.md).

**Superseded ideology classification (2026-11-30):** technocrats now use
neutrality/technoautocracy, with authdem reserved for nationalists. See
[kusnurk-neutrality.md](kusnurk-neutrality.md). The earlier authdem implementation
below is historical; its settlement/ownership fixes are retained.

Requested 2026-11-29. Working branch is `new-muno-xenon`; preserve it and all
existing uncommitted work (including Roko's already changed character ideology).

## Milestones

- [x] Trace coup, settlement, state identities and coupled files.
- [x] Convert technocrat government, gates and support to authoritarian democracy;
  copy current neutrality flags at all three sizes.
- [x] Require Nekaston to control Northern Akiba (229) and Krrama (225); cede
  both; demilitarize Evla (715), Jarvalin (218) and Kikol (231). Guard post-coup
  actions/rewards against foreign ownership and preserve reachable progression.
- [x] Audit democratic/confederal/federal and Katzenursk content; record concrete
  faults and unfinished content with source locations, without inventing designs.
- [x] Validate changed references, syntax, encodings, flags and map; inspect diff;
  record actual results and remaining engine checks.

## Scope and assumptions

"Evla Jarvalin and Kikol" is interpreted as three states: Evla, Jarvalin and
Kikol. There is no single Evla Jarvalin state in current localisation/history.
The requested audit is a report; unrelated democratic/Katzenursk repairs are
not silently bundled with the coup/settlement implementation. Basilisk's
deliberate later transition to gestalt is retained.

## Implemented behavior

- All 28 technocrat focus government gates now use
  `authoritarian_democratic`. Coup propaganda gives +0.10 authdem popularity
  and +0.10 daily authdem drift for its existing duration; the coup gives its
  existing +0.30 support to authdem, installs that government and explicitly
  promotes the already-recruited technocratic Roko.
- Provisional and restored Roko leaders use `technocracy`. The later deliberate
  Basilisk transition remains `gestalt` / `unitary_gestalt`; no alternative
  Basilisk design was introduced.
- Authdem flags are byte-for-byte copies of the existing neutrality assets at
  normal, medium and small sizes. Original neutrality assets are retained.
- Both the peace decision and its receiving event require NEK control of 229
  and 225. Acceptance cedes both and demilitarizes 715, 218 and 231. The preview,
  peace proposal and news text match. Compliance flags/arrays in the receiving
  event now refer to NEK, rather than the recipient ROOT (KUS).
- The coup registers only its owned non-capital states as rebel targets.
  Suppression now filters ownership, control and actual rebel status, and
  cancels if any cease to apply. Culture reform also checks ownership/control.
  Seven Krrama extraction decisions require ownership/control and cancel if
  either is lost.
- Second Leap and Computronium Factories preserve their former Krrama reward
  at Krrama if held, otherwise choosing an owned, controlled, non-infrastructure
  core state. They no longer develop NEK's Krrama. Other fixed rewards and the
  existing Northern Akiba/Solkatzen Isle reconquest requirement for The Landing
  are retained.
- Subdue Jarvalin removes the new capital DMZ if Jarvalin is still owned and
  controlled; Evla/Kikol remilitarization continues through rebel suppression.
  This permits the established restoration-of-control mechanics after peace.

## Exact files changed by this task

Game script:

- `common/national_focus/KUS.txt`
- `common/decisions/KUS_decisions.txt`
- `common/decisions/KUS_NEK_war_decisions.txt`
- `common/ideas/lok_KUS_ideas.txt`
- `events/KUS_events.txt`
- `events/LOK_journal_events.txt` (only LOK_NEK.1; earlier KHC changes preserved)

Localisation (original UTF-8 BOM, first line and CRLF preserved):

- `localisation/english/KUS_l_english.yml`
- `localisation/english/LOK_journal_entries_l_english.yml`
- `localisation/english/LOK_news_l_english.yml`

Flag assets:

- `gfx/flags/KUS_authoritarian_democratic.tga`
- `gfx/flags/medium/KUS_authoritarian_democratic.tga`
- `gfx/flags/small/KUS_authoritarian_democratic.tga`

Validation and durable records:

- `tools/validate_kusnurk.py`
- `modding_documentation/agent_memory/plans/kusnurk-coup-and-audit.md`
- `modding_documentation/agent_memory/plans/kusnurk-nontechnocrat-audit.md`
- `modding_documentation/agent_memory/CURRENT_STATUS.md`
- `modding_documentation/agent_memory/DECISIONS.md`

The pre-existing edits to `common/characters/KUS - Kusnurk.txt`, country history,
colours, and other systems are not this task's changes.

## Identifiers

No new or renamed public game identifiers. Changed behavior uses existing
`KUS_event.22`, `KUS_event.24`, `KUS_event.42`, `LOK_NEK.1`,
`NEK_kusnurk_peace`, `KUS_technocrat_propaganda`, `KUS_subdue_jarvalin`,
`KUS_second_leap`, `KUS_construct_computronium_factories`, `KUS_crush_rebels`,
`KUS_reform_katzen_culture`, `KUS_rebels_array`, `KUS_has_rebels`,
`KUS_technocratic_coup_complete`, and the seven existing extraction decision IDs.
Changed localisation keys: `KUS_second_leap_desc`, `LOK_NEK.1.d`, `LOK_news.22.d`.
NEK compliance bookkeeping uses existing `compliance_60_@NEK` and
`NEK.potential_cores_array` conventions.

## Validation actually performed

- `python tools/validate_kusnurk.py`: passed. Checks 28 gates, coup/propaganda,
  settlement conditions/preview/effects, ownership cancellation, three exact
  flag copies, localisation BOM/header/key uniqueness, parser and brace checks.
- `python -m py_compile tools/validate_kusnurk.py`: passed.
- `python tools/validate_map.py`: passed, 21,515 provinces, 20,926 state-assigned
  provinces, 413 strategic regions, no X crossings. No map/history data edited.
- `loc_analyzer.py` main ran via `runpy.run_path('loc_analyzer.py',
  run_name='__main__')`, redirecting only its diagnostic output file to temporary
  storage. Existing global totals remain 2,279 missing / 8,042 potentially unused
  keys; direct parsed lookup confirmed the audit's one missing KUS focus desc.
- `python tools/validate_startup.py --game
  'C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV'`: blocked by
  existing `('foreign capital', 'KRO', '1044')`, also recorded before this task.
- `git -c core.fsmonitor=false diff --check`: only pre-existing/concurrent
  whitespace at `common/scripted_triggers/lok_species_trait_scripted_triggers.txt:28`.
  Same command scoped to all task game files passes. `git diff --stat` and full
  task diffs reviewed; initial exact-byte snapshots separate this task from
  existing shared-file changes. `core.fsmonitor=false` avoids a pre-existing
  fsmonitor IPC error in this environment.
- Direct scans: all 197 KUS focuses have resolvable prerequisite/position IDs,
  globally unique KUS focus/event IDs, no exact focus position overlaps, and
  icons present in mod + installed base-game interface. Checked nine edited
  text files against original BOM/line-ending baselines.

## Audit outcome and remaining work

**Subsequent status (2026-11-30):** eight approved audit findings are now repaired
with static checks; F-2 remains deferred. See
[repair record](kusnurk-audit-fixes.md). The remainder of this section records the
original 2026-11-29 completion state.

See [non-technocrat audit](kusnurk-nontechnocrat-audit.md): six priority findings,
six additional gaps/mismatches, four runtime-sensitive checks. These are
reported, not repaired as part of the coup/settlement request. Highest priorities:
federal late-focus deadlock; malformed Dominion autonomy fields; unearned
post-NEK-conquest rewards; dynamic Katzenursk nuke-flag deadlock; civil-war state
transfers stealing foreign Krrama; research-sharing enrollment.

No game launch or CWTools diagnostic run. Next concrete engine check: fresh KUS
campaign, verify NEK peace stays unavailable with only 229 or only 225 captured;
accept with both, inspect 715/218/231 DMZ and transfers, run the coup and verify
Roko/authdem/flag, suppression and industrial fallback with foreign-owned 225.
Then exercise the unchanged Basilisk choice and both civil-war playable sides
before repairing and declaring the audited non-technocrat branches complete.

