# Performance: findings and plan

Status: implemented 2026-12-26, waits for the in-game test. Static audit, no timings from the game.
Differences from the plan: strategic resources are shelved (marked SHELVED) instead of optimised. The state
buttons have no `dirty` variable, because they would go stale when political power changes; their
conditions were cut from 36 to 16 buttons instead, same behaviour. Spreading countries over the week was not done.
The release decisions search states once a week (`lok_update_release_candidates`), at the user's request.
How often the engine checks things comes from the game's `common/decisions/_documentation.md`
(`visible` and `available` every frame while the interface refreshes, `target_trigger` once a day)
and `common/scripted_guis/_documentation.md` (interfaces without `dirty` update every tick).

## Findings

| # | Where | What it costs | Effect |
|---|---|---|---|
| 1 | `decide_fate_of_nation` (lok_general_decisions.txt) | No target list. About 200 tags pass `target_trigger`, and each one runs `any_core_state` in `visible`: about 1,800 state checks per refresh. AI countries evaluate it too. | Lag in the decision view |
| 2 | `return_occupied_cores_to_puppet` | `visible` scans every owned state for each released nation. | Same, worse for large empires |
| 3 | `on_state_control_changed` | `calculate_strategic_resource_modifiers` loops over every state of both countries for each state that changes hands. 34 separate news checks run as well, also in peace. | Hitches when a country is annexed or a peace deal is signed |
| 4 | `on_weekly` | Productivity, food (up to 3 passes), deaths, noncore states and wonders each loop over the states separately, for all countries. 406 of the 1,911 states belong to moons, sea and wasteland, whose productivity is always 0. | Possible weekly hitch |
| 5 | `lok_state_actions` interface | 649 lines of button conditions with 21 `meta_trigger`, no `dirty` variable. | Lag while a state window is open |
| 6 | `lok_khc_toggle` interface | `any_character` search for the player on every tick. | Small, constant |
| 7 | `on_daily` | Two state loops, only for owners of a blimp carrier. The nuclear war mode part is debug only. | Small |

Checked and fine: other targeted decisions use short lists or arrays, the Stage 1 to 6 hooks run once
a week for one country, dynamic modifiers have no loops, and only 7 events run on their own.

## Plan

1. **Release decisions (1, 2).** `target_root_trigger` of the first also asks for one releasable conquest
   among our own states, so most countries stop there. The `any_core_state` check moves to `target_trigger`
   (daily). `visible` keeps only the flags and the released nation check. The second gets the same move,
   plus a one-day flag so the AI cannot repeat it before the daily refresh.
   Side effect: a newly conquered nation can appear up to a day later.
2. **State changes (3).** Skip the strategic resource recount when neither country nor the state has one.
   Put the news checks inside one shared war check. Same results.
3. **Weekly work (4).** Skip nonplayable owners in the productivity loop and merge the passes that can share
   one. Same numbers. Only if a hitch remains: spread countries over the week, which needs `on_daily`.
4. **State window (5, 6).** Replace `meta_trigger` where a plain trigger works, add a `dirty` variable,
   and turn the High Command check into a flag refreshed weekly.
5. **Regression check.** New `agent_tools/audit_performance.py`: fails on state or country loops in the
   `visible` or `available` of targeted decisions without a target list, and lists loops in daily hooks.
   Rules go in script.md.

Order: 1 and 5 first, test, then 2, 3 and 4 one at a time so a difference can be traced.

## Test

`profile_capture` is not available in the release build. The console also lists `profile` (on, off, print, clear),
untested. Otherwise time the same 30 days at maximum speed with a stopwatch.

Same save, same speed, before and after each step: decision view open as a large occupier, a full
annexation, and the days around a weekly tick. Nation releases, food, productivity and strategic
resource values must not change.
