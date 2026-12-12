# AI nuclear retaliation (effects in LOK_scripted_effects.txt)

AI countries never strike first. When an AI is nuked, it owes a retaliation score and pays it
back with one salvo per week at one well-chosen state, sized to get through Superweapon Defense.
Tuning: `common/script_constants/lok_wmd_constants.txt` (`lok_wmd`).

## Flow

1. `fire_thermonuclear_salvo` (any launcher) ends with `lok_register_nuclear_strike`.
   The target's controller gets `nuked_by_<launcher>`, even if every warhead was intercepted.
   An AI controller adds `hits x retaliation_<type> x lok_nuclear_retaliation_factor` to the
   country variable `lok_nuke_retaliation_debt` and gets the flag `lok_nuke_retaliation_pending`.
   Salvos fired as AI retaliation (temp `lok_salvo_is_retaliation = 1`) add no debt.
2. `on_weekly` (LOK_on_actions.txt), AI with the pending flag:
   no enemy that nuked it any more -> `lok_clear_nuke_retaliation`;
   otherwise, with the `nukes` tech and warheads in stock -> `ai_fire_nuke`.
3. `ai_fire_nuke`: owed score H = debt rounded, at least 1. Up to `ai_retarget_attempts` times:
   pick a target, plan a salvo, fire it. A state where not even one hit can be expected gets the
   timed flag `lok_ai_retaliation_unreachable` (`ai_unreachable_days`) and the next is tried.
   After firing, the debt drops by `actual hits x weight`; once something hit and under 0.5 is
   owed, the debt and flag are cleared. Otherwise the rest is fired next week.

## Effects

| Effect | Scope | Inputs | Outputs |
|---|---|---|---|
| `lok_register_nuclear_strike` | launcher (ROOT) | event_target:lok_thermonuclear_salvo_state, current_nuke_type, temp lok_salvo_hits, lok_salvo_is_retaliation | flag nuked_by_, debt, pending flag on the target's controller |
| `ai_fire_nuke` | AI country (ROOT) | lok_nuke_retaliation_debt | fires at most one salvo |
| `lok_clear_nuke_retaliation` | country | - | debt 0, pending flag cleared |
| `lok_ai_load_type_stock` | country | current_nuke_type | temp lok_ai_type_stock |
| `lok_ai_pick_retaliation_target` | AI country (ROOT) | temp lok_ai_owed, lok_ai_best_attack | global event target lok_thermonuclear_salvo_state, temp lok_ai_target_found |
| `lok_ai_score_retaliation_states` | a candidate enemy | weight temps set by the picker | updates the best target |
| `lok_ai_plan_retaliation_salvo` | AI country | event target, temp lok_ai_owed | temp lok_plan_type (0 = none), lok_plan_count |
| `lok_ai_plan_warhead_type` | AI country | current_nuke_type, plan temps | updates best plan / fallback |

## Targeting

Candidates: states controlled by enemies that nuked the AI; the allies of those enemies only if
none of them has a valid state. Excluded: space states, the AI's cores, states whose owner is not
at war with the AI, states flagged unreachable.

`value = 2 arms + 1 civilian + 1 dockyard + 6 silo levels (undamaged) + 3 x enemy divisions
- 4 x divisions of the AI, its faction and its subjects`. States with value <= 0 are skipped.
`priority = value / (H + ai_defense_overhead x defense / strongest warhead attack in stock)`.

## Salvo planning

For each warhead type (1 fission, 2 fusion, 3 cobalt, 4 Mondkanone, 5 Sturmer) in stock:
hits needed = ceil(H / weight), at least 1. The planner walks the salvo with the same rule as
`fire_thermonuclear_salvo` (cumulative attack A vs defense D: A <= D intercepted, D < A <= 2D
chance (A - D) / D, A > 2D hits), adding expected hits until they cover the hits needed. A type is
limited by stock, salvo capacity (not Mondkanone) and `max_salvo_size`. The chosen type has the
lowest `warheads x weight` among types that cover H. If none can, the fallback is the type with
the highest expected score from everything it can launch, if that is at least one expected hit.

## Example

Player lands 5 fission hits on an AI with factor 1: debt 5. Best target has D = 40.
Fission (attack 3) needs 25 warheads (cost 25); fusion needs 2 hits, 14 warheads (cost 42);
Mondkanone (attack 20, if in stock) needs 3 hits, 6 warheads (cost 12) and is chosen.
If all of the player's warheads were intercepted: debt 0, pending flag set, so H = 1.
