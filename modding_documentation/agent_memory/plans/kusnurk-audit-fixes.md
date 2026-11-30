# Kusnurk audit fixes — 2026-11-30

User approved F-1, F-3, K-1, K-2, K-3, F-4, F-5 and F-6. F-2 is explicitly
deferred. P-1/P-2/L-1 and the remaining runtime-sensitive audit questions are
outside this patch. Starting working tree is clean on `new-muno-xenon`.

## Milestones

- [x] Re-read current implementations, audit and local engine/reference contracts.
- [x] Allow the three final focuses after either True Union or National Defence Protocols.
- [x] Enroll existing/future faction members, with an idempotent notification;
  inspect invitation, native join, reformed-neighbor and occupation-puppet paths.
- [x] Gate NEK conquest rewards, support original KUS nuclear strikes, guard
  civil-war state transfers and keep their capitals on owned territory.
- [x] Correct 1.5x industry comparisons; leave previous factions on acceptance;
  free integration refusers before the subsequent annexation war.
- [x] Extend narrow regressions, inspect the full diff, run validators and update
  the audit/memory with actual outcomes and outstanding game checks.

## Scope choices

K-1 ownership uses ROOT (the acting Kusnurk/Katzenursk), so it works for both
current tag KUS and its dynamic civil-war successor. No new recurring scan.
Research enrollment reuses the current faction-sync pass and adds native join
hooks; current membership prevents duplicate enrollment/notification.

## Implementation and current evidence

| Request | Implemented behavior | Source |
| --- | --- | --- |
| F-1 | Each of Associates, Solakean Strait and Safeguard Solakea has one OR prerequisite block containing True Union and National Defence Protocols. Other availability rules remain. | `common/national_focus/KUS.txt` |
| F-3 | Joint Technology Board enrolls the current faction. The existing sync pass enrolls later scripted additions, native offer/join hooks enroll FROM/ROOT, and an existing-member guard prevents duplicate enrollment/notices. | `common/scripted_effects/KUS_flusiobalkan_scripted_effects.txt`, `common/on_actions/00_on_actions.txt`, `events/KUS_events.txt` |
| K-1 | Four post-conquest focuses require NEK to be absent and every NEK core to be owned by ROOT, with cancellation if the requirement is lost and one clear requirement tooltip. | `common/national_focus/KUS.txt` |
| K-2 | The nuclear strike flag setter checks `original_tag = KUS`. | `common/scripted_effects/LOK_scripted_effects.txt` |
| K-3 | All six fixed rebel seed transfers check KUS ownership. All three explicit capital setters prefer owned Krrama, then owned Kikol, then owned Tarva. | `events/KUS_katzenursk_events.txt` |
| F-4 | Civilian/military thresholds calculate FROM's factories x 1.5 in temporary trigger variables and compare with greater_than_or_equals. Exact equality now passes. | `common/decisions/KUS_decisions.txt` |
| F-5 | Pressure acceptance leaves a different existing faction before the KUS add_to_faction effect. | `events/KUS_events.txt`, KUS_event.80 |
| F-6 | Refusal immediately grants autonomy_free and leaves the KUS faction before notifying KUS for its existing subsequent annexation war; unrelated wars are retained. | `events/KUS_events.txt`, KUS_event.70/72 |

F-2's KUS_event.60/61 blocks were compared to the exact initial bytes and remain
identical. Their known malformed autonomy keys/tier mismatch are intentionally
not repaired. P-1/P-2/L-1 and the original runtime-sensitive concerns remain open.

## Research entry paths checked

- KUS_event.50: invitation acceptance adds ROOT and immediately syncs.
- KUS_event.80: pressure acceptance exits its old faction, adds ROOT and syncs.
- KUS_release_reformed_neighbors: both dynamic republic additions and subject
  creation precede its final sync.
- The federal occupation-puppet branch in LOK_scripted_effects.txt adds the
  dynamic puppet and immediately syncs.
- Native on_offer_join_faction uses FROM; native on_join_faction uses ROOT,
  matching the installed game source's scope comments.
- Existing weekly sync reconciles group membership without a new pulse/loop.
  Benefits apply immediately; KUS_event.111 is only an informational popup.

## Exact files changed

- `common/national_focus/KUS.txt`
- `common/decisions/KUS_decisions.txt`
- `common/on_actions/00_on_actions.txt`
- `common/scripted_effects/KUS_flusiobalkan_scripted_effects.txt`
- `common/scripted_effects/KUS_flusiobalkan_scripted_effects.md` (new contract)
- `common/scripted_effects/LOK_scripted_effects.txt`
- `events/KUS_events.txt`
- `events/KUS_katzenursk_events.txt`
- `localisation/english/KUS_l_english.yml`
- `tools/validate_kusnurk.py`
- `modding_documentation/agent_memory/plans/kusnurk-audit-fixes.md`
- `modding_documentation/agent_memory/plans/kusnurk-nontechnocrat-audit.md`
- `modding_documentation/agent_memory/plans/kusnurk-coup-and-audit.md`
- `modding_documentation/agent_memory/CURRENT_STATUS.md`
- `modding_documentation/agent_memory/DECISIONS.md`

## Identifiers

New effect: `KUS_join_flusiobalkan_research`.
New notification: `KUS_event.111`, with `.t`, `.desc`, `.a` localisation.
New tooltips: `KUS_joint_technology_board_members_tt`,
`KUS_nekaston_fully_annexed_tt`.
New file-local tuning: `@kus_integration_factory_ratio = 1.5`.
Temporary trigger variables: `KUS_integration_required_civs`,
`KUS_integration_required_mils`. No persistent new variables or flags.
Existing focus/event IDs and `KUS_nuked_state` are retained.

## Validation actually performed

- `python -B tools/validate_kusnurk.py`: passed, including the prior coup/peace
  regressions and all eight approved fixes. Checks both prerequisite alternatives,
  all four conquest gates, enrollment/idempotence guards and native scopes,
  six ownership guards, nine guarded capital choices, faction exit/release order,
  and factory boundaries 14/15/16 vs 10, 4/5 vs 3, and 0 vs 0.
- `python -X pycache_prefix=C:/Users/elowi/AppData/Local/Temp/lok_kus_pycache
  -m py_compile tools/validate_kusnurk.py`: passed. Cache output is outside repo.
- `python -B tools/validate_map.py`: passed, 21,515 provinces, 20,926 state-assigned
  provinces, 413 strategic regions, no X crossings. No map/history files changed.
- `loc_analyzer.py` ran through its actual main via runpy, redirecting only its
  diagnostic output file to temporary storage. Current global snapshot: 2,275
  missing / 8,050 potentially unused keys. None of the five new keys appear in
  that diagnostic; direct whole-English-localisation checks prove uniqueness and
  resolution. Earlier audit totals describe a different repository snapshot.
- `python -B tools/validate_startup.py --game
  'C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV'`: still blocked
  by the known `('foreign capital', 'KRO', '1044')`. Not a passing startup test.
- `git -c core.fsmonitor=false diff --check`, `git diff --stat` and full task diff:
  reviewed; whitespace check passes. Exact initial-byte comparisons verify BOM/
  newline-style preservation and unchanged F-2 event blocks. New docs separately
  checked for whitespace. core.fsmonitor=false avoids the environment's earlier
  fsmonitor IPC issue.
- Direct scans: 197 focus IDs/links/positions, no missing references or exact
  overlaps; new event and localisation keys are globally unique. New effect
  references, declared namespace and reused event picture are valid.

No game launch or CWTools diagnostic run. The tests validate structure and
numeric boundaries, not engine gameplay.

## References and remaining work

Native installed documentation confirms set_temp_variable and
multiply_temp_variable are valid triggers, so the new comparisons do not require
an update pulse or persistent cached factory totals. Existing local focus
reference confirms that multiple focus entries inside one prerequisite are OR.
Sharing and on-action contracts are documented alongside the enrollment helper.

Next engine check: complete each final focus through each prerequisite route;
finish Joint Technology Board with existing allies, then invite/pressure/release
new members and join via native diplomacy; check one notice per enrollment and
actual sharing bonuses. Test NEK still existing / third-party core ownership /
full annexation, loss of ownership mid-focus, dynamic KUS nuclear strikes, lost
Krrama civil-war splits, exact industry thresholds, cross-faction acceptance and
independence/faction exit before the integration-refusal war.

F-2 is deliberately deferred; the other unapproved audit/design questions remain
follow-up work and are not described as fixed.

