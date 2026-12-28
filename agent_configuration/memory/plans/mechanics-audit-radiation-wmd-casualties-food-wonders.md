# Mechanics audit: radiation, WMD, casualties, food, wonders (2026-11-29)

Status: **implementation in progress (2026-11-29)**; see "Implementation log" at the end. Branch `new-muno-xenon`; the
uncommitted OLC work (`lok_olc_*`) also touches `LOK_on_actions.txt`,
`LOK_scripted_effects.txt` and `lok_state_view_stuff.txt`. Line numbers below are
for the working tree on 2026-11-29 and will drift; re-locate by the quoted text.

Engine: installed 1.20.1 (descriptor declares 1.17.*). Docs:
`Steam/.../Hearts of Iron IV/documentation/*.md`.

## Evidence base and limits

- **Static reading:** every effect, trigger, on_action block, GUI, scripted GUI and
  loc key named below was read in the current branch.
- **Error log:** `logs/error.log` (2026-11-29 11:42–11:57, game date 0100.01.01 to
  0100.04.04, 112 lines) has **no** entries from these five systems. It holds:
  invalid `supported_version` in Workshop `.mod` files, `TOO LARGE BOX` provinces
  21455/21477-21481 (Muno/Xenon map work), the known KRO capital 1044, units placed
  in enemy territory, one empty texture path, and AI `order_assign_command` spam.
  None of these is in scope. The session was short and peaceful, so nukes,
  radiation, starvation and combat deaths were never exercised; the clean log is
  **not** evidence that they work.
- **Game log:** `game.log` shows 418 "event LOK_nuke.1" lines at 0100.01.01. They
  are really `LOK_food.1` (copy-paste log label, see W-1), fired twice for each of
  209 possible countries (79 non-existent). About 130 countries exist at start.
- **Scale for estimates:** 1,902 state history files (`history/states`); about
  130 existing countries.
- **Not available:** no game launch, no CWTools run, no screenshot. Items marked
  **[verify]** need the in-game check listed in Milestone 0 before fixing.

Severity: **High** = wrong gameplay or a broken feature; **Medium** = wrong
numbers, drift or notable cost; **Low** = cosmetic, dead code, minor cost.

---

## 1. Radiation and soot

### Code map

| Piece | Location |
| --- | --- |
| Startup init: zero counters, `lok_radiation_level = 0`, add `lok_radiation_state_modifier` to **every** state, add `lok_soot_state_modifier` to every non-space state, soot globals, `global.lok_nuclear_soot_perc_weekly_decay = 0.1` | `common/on_actions/LOK_on_actions.txt:1166-1222` |
| Weekly singleton (country ZZZ): soot decay, `every_state` → soot copy, `calculate_radiation_in_state`, `calculate_radiation_state_modifiers`, `apply_radiation_effects`, 12 display-variable ops, depopulation collapse; global display vars; radiation map refresh | `LOK_on_actions.txt:5081-5138` (`on_weekly_ZZZ`) |
| Decay/spread/collapse | `common/scripted_effects/LOK_scripted_effects.txt:2604-2635` (`calculate_radiation_in_state`) |
| State modifier values + productivity loss | `LOK_scripted_effects.txt:2638-2664` (`calculate_radiation_state_modifiers`) |
| Weekly radiation deaths | `LOK_scripted_effects.txt:2667-2707` (`apply_radiation_effects`) |
| Soot % update | `LOK_scripted_effects.txt:2386-2391` (`update_nuclear_soot_perc`) |
| Dynamic modifiers | `common/dynamic_modifiers/LOK_dynamic_modifiers.txt:232-252` |
| GUI | `interface/lok_radiation_counter.gui`, `interface/lok_soot_tracker.gui`, `common/scripted_guis/lok_soot.txt`, `lok_state_view_stuff.txt:35-42` |
| Map mode / scripted loc | `common/map_modes/LOK_radiation_map_mode.txt`, `common/scripted_localisation/LOK_scripted_localisation.txt:716-736` |
| Other writers | `events/AUR_events.txt:491,500` (sets 100/500 directly), `nuke_state_fission` (`LOK_scripted_effects.txt:956`) |

### Findings

| ID | File:line | Issue | Sev. | Proposed fix | Perf gain | Risk |
| --- | --- | --- | --- | --- | --- | --- |
| R-1 | `LOK_scripted_effects.txt:2660` | `multiply_variable = { lok_radiation_death_percent = var:CONTROLLER.modifier@lok_country_radiation_effect_factor }` multiplies the **death percent** (overwritten every week in `apply_radiation_effects`) instead of `lok_radiation_modifier`. The country "radiation effects" modifier (base 1 in `LOK_base_modifier_definitions`, `common/ideas/lok_misc_ideas.txt:640`) never reaches the state modifier. | Medium | Multiply `lok_radiation_modifier` by `var:controller.modifier@lok_country_radiation_effect_factor` (base 1, so no default change); drop the stray line. | – | Low; changes balance only where ideas alter the factor. |
| R-2 | `LOK_scripted_effects.txt:2681-2684` | `factor = 1 + modifier@lok_country_radiation_casualties_factor`, but that modifier already has **base 1** (`lok_misc_ideas.txt`, `LOK_base_modifier_definitions`). Default radiation deaths are therefore **2×**. The blast factor at 2541-2546 follows the "1 + modifier" convention correctly (no base value). | Medium | Use the modifier value directly (`set_temp_variable = { … = var:controller.modifier@… }`), or remove the base 1 from the idea. Pick one convention and document it in the modifier definition comment. | – | Medium: halves current radiation deaths; tell the user. |
| R-3 | `LOK_scripted_effects.txt:2294, 2660, 2669, 2683, 2700`; also `common/scripted_triggers/00_scripted_triggers.txt:73` | Uppercase `var:CONTROLLER`. The engine variable is `controller` (`dynamic_variables_documentation.md` "### controller"); everywhere else the mod uses `var:controller` (~100 sites). If lookups are case-sensitive, the threshold/casualty modifiers read 0 and country/global **radiation and starvation** counters never increase. **[verify]** | High if confirmed | Normalise to `var:controller` (zero-risk textual fix). | – | None. |
| R-4 | `LOK_on_actions.txt:5088-5097` and 2604-2707 | Weekly work on **all 1,902 states** even with zero radiation: soot copy, decay check, about 12 variable ops in `calculate_radiation_state_modifiers`, 2 modifier reads in `apply_radiation_effects`. That is about 25-35 ops per state, so **about 50-65k ops/week** in peacetime. | Medium (perf) | Keep a `global.lok_irradiated_states` array (or a `lok_irradiated` state flag plus array). Add to it wherever radiation is added (salvo, spread, AUR events, `nuke_state_fission`) through one helper `lok_add_state_radiation`. The weekly singleton iterates only that array; it removes a state, zeros its modifier variables once and removes the dynamic modifier when the level hits 0. Not a new world loop: it shrinks an existing one. | Radiation part about −95% in peacetime | Medium: every radiation writer must use the helper; AUR events set the level directly today. |
| R-5 | `LOK_on_actions.txt:1210-1215` | `lok_radiation_state_modifier` (9 modifier lines) and `lok_soot_state_modifier` are attached to every state for the whole game, so 1,902 states carry about 10 extra variable-driven modifier entries. | Low-Medium (perf) | Attach on first radiation (R-4 helper) and remove at 0. Attach soot only while `global.lok_nuclear_soot_perc_raw > 0`, and remove it when it decays to 0 (one pass on transition only). | Smaller modifier stacks | Low. |
| R-6 | `LOK_on_actions.txt:5089-5092` | Soot value copied into every non-space state weekly, even when soot is 0 and unchanged. | Low (perf) | Only copy when the global changed this week (compare with `global.lok_nuclear_soot_perc_last`). First check whether a dynamic modifier may read `global.lok_nuclear_soot_perc` directly; if it can, drop the per-state copy. **[verify]** | about 1,900 ops/week | Low. |
| R-7 | `LOK_scripted_effects.txt:2614-2617, 2597-2601` | `collapse_into_anarchy` runs every week for a state with radiation > 50 even after it is already AAA (destroys units, re-transfers, re-sets DMZ). No check on controller playability. | Low | Add `NOT = { is_controlled_by = AAA }` (or the playable-controller check used by the depopulation branch). | – | Low. |
| R-8 | `LOK_scripted_effects.txt:2620`, `2650-2651` | Comments contradict code: "Half life of one week" with ×0.75; "divide by 1000" with /500. Magic numbers: 0.2 cutoff, 50 collapse, 0.75 decay, 0.5 spread, 10 rad = −100%, 500 deaths divisor. | Low | Move to `common/script_constants/lok_radiation_constants.txt`; fix comments. | – | Low. |
| R-9 | `LOK_radiation_map_mode.txt` and scripted loc 716-736 | Bands use `< 5`/`> 5` and `< 50`/`> 50`: levels exactly 5 or 50 get no colour or text. | Low | Use `compare = less_than_or_equals` on one side. | – | None. |
| R-10 | `LOK_scripted_effects.txt:2622-2633` | Spread lands in a neighbour that may already have been processed this week, so its modifiers lag a week. | Low | Acceptable; with R-4 the helper recalculates the receiver immediately. | – | – |
| R-11 | `LOK_on_actions.txt:5081` | All weekly global simulation hangs on `on_weekly_ZZZ`, which only fires while ZZZ exists. ZZZ owns 6 states (1902, 224, 298, 388, 966, 967); 966/967 are off-map and likely safe, but nothing guarantees it. | Low (latent High) | Document the dependency in `DECISIONS.md` and add a startup assertion that ZZZ owns an off-map state. Optionally guard the hook. | – | Low. |
| R-12 | `common/dynamic_modifiers/LOK_dynamic_modifiers.txt:118-123` | `LOK_nuclear_soot_modifier` is unreferenced and duplicates `country_resource_cost_food = country_food_consumption_modifier`; if anyone attaches it, food consumption doubles. | Low | Delete after a final reference search. | – | None. |

---

## 2. Custom WMD system (stockpile, salvo, AI, retaliation)

### Code map

| Piece | Location |
| --- | --- |
| Equipment (archetypes + `_0` variants) | `common/units/equipment/nukes.txt` |
| AI monthly production (`LOK_nukes_factories` donates mils) | `LOK_on_actions.txt:6087` (`on_monthly`), `LOK_scripted_effects.txt:1729-1787` |
| Stockpile count (weekly, every country) | `LOK_on_actions.txt:5212` (`on_weekly`), `LOK_scripted_effects.txt:1789-1796` |
| Salvo capacity (weekly per playable country + every control change) | `LOK_scripted_effects.txt:1798-1844`; callers `LOK_on_actions.txt:5316, 5434, 5439`, `LOK_scripted_effects.txt:2568` |
| AI firing (weekly) | `LOK_on_actions.txt:5301-5313`, `LOK_scripted_effects.txt:1847-1987` |
| Salvo execution | `LOK_scripted_effects.txt:2394-2594` (`fire_thermonuclear_salvo`) |
| Refill | `events/LOK_events.txt:577-594` (`LOK_nuke.1`) |
| Retaliation | `LOK_on_actions.txt:6172-6252` (`on_nuke_drop`), modifier `lok_nuclear_retaliation_factor` (base 1, `lok_misc_ideas.txt`) |
| GUI | `common/scripted_guis/lok_state_view_stuff.txt:431-664`, `interface/lok_thermonuclear_salvo.gui`, `interface/lok_nuke_tracker.gui` |
| Debug nuclear war mode (daily) | `LOK_on_actions.txt:6145-6156` |

`num_equipment@<archetype>` counts all variants (the docs' own example,
`infantry_equipment`, is an archetype), so counting archetypes while the AI adds
`_0` variants is **not** a bug.

### Findings

| ID | File:line | Issue | Sev. | Proposed fix | Perf gain | Risk |
| --- | --- | --- | --- | --- | --- | --- |
| W-1 | `events/LOK_events.txt:580-594` (`LOK_nuke.1`), `607-625` (`LOK_food.1`) | Each event has **two** top-level `immediate` blocks: a log line, then the real effect. Vanilla has **zero** events like this (scan of `vanilla_events`); the mod has 18. `game.log` proves the **first** block runs. Whether the second runs is unproven. If it does not, salvo capacity never recharges and the startup food refill never happens. `LOK_food.1` also logs itself as "LOK_nuke.1". **[verify]** | High if confirmed | Merge the log line into the single real `immediate` (inside `hidden_effect` per the repo guide) and fix the label. List the other 16 events (AUR_industry.1-3, AUR_event.2/20/29/35, CKG_event.2/4, DOM_event.3/4, lok_debug.1/10, LOK_private_sector.1, LOK_NEK.1, ROQ_event.5) as a separate follow-up. | – | None. |
| W-2 | `LOK_scripted_effects.txt:2398-2403, 2576, 2583, 2590` | Interception reads `event_target:lok_thermonuclear_salvo_state.anti_wmd_level(_negative)`, but those are **temp** variables. Per the repo guide, temp variables have no scope, so a scoped read returns 0. Both intercept weights are therefore 0: **anti-WMD buildings never intercept anything.** | High | Read the temp vars unprefixed (`add = anti_wmd_level_negative`). Fix the weights in the same change (W-3). | – | Medium: interception suddenly works, so nukes become less effective. |
| W-3 | `LOK_scripted_effects.txt:2578-2591` | Weight modifiers run in order: `factor = 0` (Mondkanone) and `factor = 0.25` (Sturmer) apply **before** `add = anti_wmd`, so they do nothing. Two intercept options both add the full anti-WMD weight, so the intercept weight doubles for every type. Hit weight `100 − 18×level` goes negative from level 6. | Medium (High once W-2 is fixed) | One intercept option: weight = `anti_wmd_level × constant`, then `factor = 0` for Mondkanone and `factor = 0.25` for Sturmer **after** the add. Clamp the hit weight at ≥ 0. Put 18 and the factors in script constants. | – | Low. |
| W-4 | `LOK_on_actions.txt:5432-5440` and `5482-5486` | `on_state_control_changed` runs `apply_wonder_effects`, `calculate_salvo_capacity` and `calculate_strategic_resource_modifiers` for **both** countries on **every** state flip, unconditionally, then `apply_wonder_effects` **again** when the state has a wonder. `calculate_salvo_capacity` walks every controlled state of the country. In a large war (say 100 flips/day, about 60 controlled states each) that is **about 12k state visits/day ≈ 84k/week**, more than all weekly loops in this audit combined. | High (perf) | Delete the unconditional wonder calls (the guarded block at 5482 stays). Recalculate salvo capacity only if the state has `rocket_site` (any level, damaged included) and the country is not AI (AI capacity is overwritten to 100 anyway). Strategic resources: only if the state has `stratres > 0` (outside this audit; mention to the user). | about −95% of flip cost | Low; capital/core-only changes are still covered weekly (see WD-3). |
| W-5 | `LOK_scripted_effects.txt:2394-2594` | Per **nuke** inside a salvo (up to 500): queues `LOK_nuke.1` (500 events), recalculates the victim's salvo capacity (one victim controlled-state pass per nuke), spreads radiation to every neighbour with a modifier recalculation, `for_loop` of up to about 200 × `add_manpower = -10000`, 3 queued `LOK_utility.1` events, plus `launch_nuke` firing `on_nuke_drop` (another queued news event and a radiation map rebuild per nuke). A 500-nuke salvo is about 500 × 300 ops and about 2,500 queued events: a visible hitch. | Medium (perf) | Aggregate per salvo: (a) one refill event carrying `lok_salvo_recharge_pending`; (b) victim salvo capacity once after the loop; (c) casualties as one or two `add_manpower` chunks clamped below ±2,000,000; (d) one manpower save/restore per victim per salvo (M-1); (e) in `on_nuke_drop`, skip the news event and map rebuild while `num_nukes_left_to_drop > 0` (documented trigger), keeping the retaliation bookkeeping; (f) one map refresh at the end. | about −80-90% salvo cost | Medium: touches the heaviest gameplay effect; test with the debug nuclear-war flag. |
| W-6 | `LOK_on_actions.txt:6175` | `news_event = { id = nuke_dropped.2 days = 1 }` is vanilla "Hiroshima": `fire_only_once`, trigger `FROM.FROM = { state = 529 }`. It is queued for every nuke and almost never fires. The comment claims "every city with a fall event". | Low | Remove it, or replace it with a LoK news event under a proper guard. | Fewer queued events | None. |
| W-7 | `LOK_on_actions.txt:6176-6212` | Casualty/radiation code for **vanilla** nukes is commented out, so a non-scripted nuke (and `nuke_state_fission`, `LOK_scripted_effects.txt:956`) writes no deaths. | Low | Either route both through the shared casualty helper (M-2) or document them as non-lethal. User decision. | – | Low. |
| W-8 | `lok_state_view_stuff.txt:557-660` | The fire button allows `nuke_launch_count = 0` (fires an empty salvo and still shows success). `current_nuke_type = 0` shows the misleading "Insufficient ICBMs" tooltip. Increase clamps at 500 (474-486) but decrease clamps at 10000 (494-500). | Low | Add `nuke_launch_count > 0` and a "select a warhead type" tooltip; use one script constant for the 500 cap. | – | None. |
| W-9 | `LOK_scripted_effects.txt:1806, 1817-1830, 1834` | Comment "10 nukes per ballistic sub" but ×20 (the loc says 20). Great Missile Array: the core branch is tested before the capital branch, so a core capital gets 50, not 100. The ID 275, wonder 23 and 25/50/100 are hard-coded. | Low | Test capital first; move the numbers to constants; fix the comment. | – | None. |
| W-10 | `LOK_scripted_effects.txt:1798-1844`, `LOK_on_actions.txt:5316` | Weekly salvo pass over every controlled state for every playable country, while AI results are then overwritten with 100. | Low-Medium (perf) | AI: set 100 and skip the loop. Players without `nukes` tech or the special project: skip. | about −1 full state pass/week | Low. |
| W-11 | `LOK_scripted_effects.txt:1847-1987` | `ai_fire_nuke` subtracts the planned score even when `random_enemy_country`/`random_controlled_state` finds no target, so score is lost. Comment says "next month", but it runs weekly. Sturmer is never fired. | Low | Count the actual launches (a counter incremented inside the target block) and subtract that. | – | Low. |
| W-12 | `LOK_scripted_effects.txt:1729-1787` | AI produces nukes monthly with no stockpile cap (unbounded growth and permanent mil donation). | Low (design) | Optional cap (e.g. stop above 2× salvo capacity), user decision. | – | Balance. |
| W-13 | `LOK_on_actions.txt:6145-6156` | Debug nuclear-war mode: `random_state` world scan per country per day, uses whatever `nuke_launch_count` the country has (often 0). Debug only. | Low | Set `nuke_launch_count = 1` locally; fine to keep for testing. | – | None. |

Retaliation (`on_nuke_drop`, 6213-6248): scopes are correct (ROOT = launcher, FROM =
state, the victim is `FROM.var:controller`), `lok_nuclear_retaliation_factor` has
base 1 and is read in the victim scope as intended. No defect found beyond W-11.

---

## 3. Casualty counters (why they "often fail to display")

### Code map

| Piece | Location |
| --- | --- |
| Init (globals, every possible country, every state) | `LOK_on_actions.txt:1170-1205` |
| Writers | combat `LOK_scripted_effects.txt:2331-2384`; starvation 2272-2301; radiation 2667-2707; nukes 2537-2572; misc `LOK_change_state_manpower` 791-811, `kill_all_state_population` 699-718 |
| Weekly display derivation (state: 12 ops; global: /1000 → M) | `LOK_on_actions.txt:5098-5134` |
| Manpower bookkeeping | `save_current_manpower` / `restore_previous_manpower` 3111-3149, `LOK_utility.1` (`events/LOK_events.txt:596-604`) |
| GUIs | `common/scripted_guis/lok_death_counter.txt` (top bar), `lok_state_view_stuff.txt:26-33` (state), `interface/lok_death_counter.gui` |
| Loc | `localisation/english/lok_misc_l_english.yml:409-413` |

All GUI loc keys exist; the GUIs show the **raw** variables
(`[?lok_state_deaths|0]K`, `[?lok_country_deaths|0]K`) except the global box, which
shows `global.lok_global_deaths_display`.

### Concrete reasons, most certain first

| ID | File:line | Reason the number is missing or wrong | Sev. | Proposed fix | Risk |
| --- | --- | --- | --- | --- | --- |
| C-1 | `LOK_scripted_effects.txt:803-808`; caller `common/national_focus/AUR.txt:1528` | `LOK_change_state_manpower` passes deaths to the country and global counters via `PREV.manpower_change`. When the caller used `set_temp_variable` (AUR focus at 1528), the scoped read is 0, so the **state** counter rises but the **country and global** counters do not. The effect also mutates the caller's variable (divides it by −1000). | High | Copy into a dedicated state variable (`lok_last_misc_deaths`) and pass that; never mutate the input. | Low. |
| C-2 | R-3 sites | Uppercase `var:CONTROLLER` in starvation and radiation: country/global totals likely never increase for those causes. **[verify]** | High if confirmed | R-3. | None. |
| C-3 | `LOK_scripted_effects.txt:2365` | Combat deaths are spread with weight `state_population_k / ROOT.max_manpower_k`. `max_manpower_k` is documented as "maximum manpower of country", which in vanilla is the **recruitable** pool, not total population. The weights then sum to about 1/recruitable-share (e.g. 20× at 5%), so states lose far more people than the country's casualties, and per-state counters disagree with the country counter. The food tooltip (`LOK_decisions_l_english.yml:33`) also labels `max_manpower_k` as "citizens". **[verify]** with one debug log of `max_manpower_k` vs Σ`state_population_k`. | High if confirmed | Sum the controlled `state_population_k` first (in the same loop pass, store it on ROOT) and divide by that. | Medium: depopulation from war drops sharply; balance change. |
| C-4 | `interface/lok_death_counter.gui:3-58`; `interface/LOK_alert_scripted_gui.gui:28-31`; `interface/topbar.gui:893-896` | Country and global boxes sit at x = 585, y = 82-137 in the top bar, in the band where alerts appear: the LOK alert row (728 × 43, anchored in `after_intel_agency_button`) and vanilla alerts. When alerts are present, the boxes can be drawn under them. This matches "often" (only with alerts). **[verify with a screenshot]** | Medium (probable) | Move both boxes to a free top-bar slot (beside the food/nuke/soot trackers at y = 8), or into the country flag hover tooltip. | Low. |
| C-5 | `LOK_on_actions.txt:5081-5134` | Global numbers refresh only in `on_weekly_ZZZ`: they show 0.00M until the first weekly tick, values under 5k show 0.00M, and nothing refreshes if ZZZ disappears (R-11). | Low | Refresh the global display inside each writer (cheap: 2 ops), or keep the weekly refresh and show `|1` K below 1M via scripted loc. | None. |
| C-6 | No writer anywhere | "From Bombing" is written only by scripted ICBM salvos. Conventional strategic bombing, vanilla nukes (W-7) and `nuke_state_fission` never write it, so it stays 0. | Low | Rename the tooltip line to "Nuclear strikes", or add writers. User decision. | None. |
| C-7 | `LOK_on_actions.txt:5098-5109`, `LOK_scripted_effects.txt:704, 803, 2565` | Per-state `_display` variables are computed for 1,902 states weekly (12 ops each, about 23k ops/week) but **no GUI or loc reads them**. Some writers add to `_display` directly and the weekly overwrite hides it. | Low (perf) | Delete the per-state and per-country `_display` variables and their writes; keep the global ones (the global tooltip uses them). | None. |
| C-8 | `LOK_scripted_effects.txt:3111-3127`; callers 2548-2558, 2689-2692, 708-717, 793-795 | **Manpower drift.** `save_current_manpower` stores the pool, and the restore runs later via 3 queued `LOK_utility.1` events. When one controller loses population in several states in the same tick (radiation weekly loop, salvo, AUR every_core_state, KUS basilisk), each save overwrites the previous one, so only the **last** state's change is restored. Combat and starvation save once per country and are fine. Every call also queues 3 events. | Medium | A save that is idempotent per tick: skip it if the country flag `lok_manpower_restore_pending` is set (timed 1 day); a single restore event clears the flag. One event instead of three; drop the "call it 3 times" hack after a test. | Medium: test that the pool really returns to the pre-loss value. |
| C-9 | `LOK_on_actions.txt:4917-4930` (`on_weekly_KUS`) | Basilisk depopulation calls `LOK_change_state_manpower` once per 10k deaths per state, so each iteration queues 3 events and recalculates productivity. The target grows ×1.2/week, so the cost grows exponentially (capped only by `for_loop_effect` limits). | Medium (perf) | One call per state with the full amount (chunked below 2,000,000). | Low. |

Scopes of the scripted GUIs themselves are fine (`selected_state_context`
resolves `[?var]` on the state, the same pattern the radiation counter and
species icon use); there is no `dirty` on the death counters, so they re-evaluate
continuously. The failure is in the data (C-1 to C-3, C-6) and probably the
placement (C-4), not in a GUI visibility trigger.

---

## 4. Food

### Code map

| Piece | Location |
| --- | --- |
| Startup: stockpile vars, `LOK_food_consumption_modifier`, `LOK_extra_resources_modifier`; `LOK_food.1` twice per possible country | `LOK_on_actions.txt:1087-1091, 4737-4744` |
| Weekly per country (excluding ZZZ/MUN/XEN/J*): modifier re-add, `calculate_total_food_consumption`, one-time refill | `LOK_on_actions.txt:5195-5207` |
| Bonus production (weekly, every country via `on_weekly`) | `LOK_scripted_effects.txt:2087-2100` (`calculate_bonus_resources_from_modifiers`) |
| Consumption, stockpile, deficit modifiers, starvation | `LOK_scripted_effects.txt:2124-2303` |
| Modifiers | `LOK_dynamic_modifiers.txt:111-166`; buildings `food_silo` (+50 capacity) and `hydroponics_farm` (+10 food) `common/buildings/lok_buildings.txt:34-67`; infrastructure +10 capacity `00_buildings.txt:50` |
| GUI/loc | `interface/lok_food_tracker.gui`, `localisation/english/LOK_decisions_l_english.yml:31-34` |

### Findings

| ID | File:line | Issue | Sev. | Proposed fix | Perf gain | Risk |
| --- | --- | --- | --- | --- | --- | --- |
| F-1 | `LOK_scripted_effects.txt:2141-2149` | Production = `resource_produced@food` + imports + **last week's consumption modifier**. The comment assumes `resource_produced` is net of `country_resource_cost_food`; the docs call it "number of resources produced" (gross) and offer separate `resource_consumed@`. If gross, production is overstated by consumption, `needs_met` is ≥ 100% whenever production ≥ 0, and **deficits and starvation can never trigger**. **[verify]**: log `resource_produced@food`, `resource_consumed@food`, `resource@food` once. | High if confirmed | Compute production from known parts: Σ state `resource@food` (already summed in `calculate_bonus_resources_from_modifiers` as `lok_total_food_prod`) + `lok_total_extra_food` + wonder food (`wonder_modifiers_values^22`) + imports. No engine-lag compensation is then needed. | – | Medium: food balance changes for every country; needs a balance pass. |
| F-2 | `LOK_scripted_effects.txt:2095-2099` and `2151-2157` | Two separate weekly passes over every controlled state (food production in one effect, consumption in the other), each for every country, so 2 × 1,902 visits/week. | Low-Medium (perf) | Do both in one pass inside `calculate_total_food_consumption` (call order: bonus resources → food). | −1,902 visits/week | Low. |
| F-3 | `LOK_scripted_effects.txt:2272-2301` | Starvation: 10 `add_manpower` calls per state (overflow workaround). One call is safe below 2,000,000 people (`state_population_k` < about 71,000 at 3%). Otherwise correct, and it saves/restores once per country. | Low (perf) | One call; two only above the limit. | −90% starvation ops | None. |
| F-4 | `LOK_scripted_effects.txt:2147` comment, `2163` | AI-written comments addressed to "you" ("Your commented-out excavation tech logic…"); the commented-out idea ladder is dead (2245-2265). | Low | Clean the comments, remove the dead block. | – | None. |
| F-5 | `LOK_on_actions.txt:5195-5207` vs `events/LOK_events.txt:607-625` | The weekly block duplicates `LOK_food.1` (modifier re-add + one-time refill), and `LOK_food.1` is fired twice at startup for 209 possible countries, including 79 that do not exist. | Low | Keep one path: startup fires once for existing countries (`every_country`), weekly does the calculation only. | −400 startup events | Low. |
| F-6 | `LOK_scripted_effects.txt:2203-2206` | AI deficit penalty ×0.75 is hard-coded; 0.5 storage efficiency, 3% starvation, 50/75/100% thresholds and the "100k eat 1 food" ratio are magic numbers. | Low | Move to `common/script_constants/lok_food_constants.txt`. | – | None. |
| F-7 | `LOK_decisions_l_english.yml:33` | Tooltip calls `max_manpower_k` "citizens" (see C-3). | Low | Show Σ state population (store it while summing consumption). | – | None. |

Food silos and hydroponics: definitions are consistent with the tooltip (50 per
silo, 10 per infrastructure level, +10 food per farm). No defect found.

---

## 5. Wonders

### Code map

| Piece | Location |
| --- | --- |
| Array setup / recompute / removal | `LOK_scripted_effects.txt:2858-2958` (`@wonder_modifier_count = 47`, `setup_wonder_array`, `apply_wonder_effects`, `remove_wonder`) |
| Modifier (indices 0-46, all 47 have loc) | `LOK_dynamic_modifiers.txt:179-229` (`lok_wonder_modifier`) |
| Startup definitions (25 wonders) | `LOK_on_actions.txt:1252ff` |
| Recompute triggers | weekly per controlling country `LOK_on_actions.txt:5192-5195`; control change 5432-5440 and 5482-5486; decisions and focuses (MCF, TAK, AUR, KUS, CAT_KINGDOM) |
| GUI | `lok_state_view_stuff.txt:682-698` (`wonder_screen`, `dirty = wonder`), `interface/wonder_icon.gui` |
| Docs | current: `common/dynamic_modifiers/wonders_documentation.md`; stale: `agent_configuration/references/wiki_doc/How to add a Wonder.md` |

### Findings

| ID | File:line | Issue | Sev. | Proposed fix | Perf gain | Risk |
| --- | --- | --- | --- | --- | --- | --- |
| WD-1 | `LOK_scripted_effects.txt:2903` | `var:controller:modifier@lok_wonder_output_mult` uses a colon where every other modifier read uses a dot (`var:controller.modifier@…`). The read most likely returns 0, so `lok_wonder_output_mult` (e.g. the debug spirit's +2, `common/ideas/_debug_spirits.txt:43`) has no effect, despite the docs saying it "works without issue". **[verify]** with the debug spirit. | Medium | Use `var:controller.modifier@lok_wonder_output_mult`. The startup country variable `lok_wonder_output_mult = 1` (`LOK_on_actions.txt:1096`) is then unused; remove it. | – | Low. |
| WD-2 | `LOK_scripted_effects.txt:2895-2943` | For every wonder state, all 47 array slots go through `meta_effect`; the non-zero check is **inside** the meta text, so 47 string builds and parses happen per wonder per recompute, even though a wonder uses 1-4 slots. | Medium (perf) | Do the `v != 0` check before `meta_effect` (plain `if` on `wonder_modifier_value`). Better: use `wonder_modifiers_values^i` / `wonder_modifiers_values_real^i` with the loop index directly; array element writes accept a variable index, so `meta_effect` is probably unnecessary. **[verify]** | about −90% of recompute cost | Low. |
| WD-3 | `LOK_on_actions.txt:5192-5195` | A weekly full recompute for every country that controls a wonder ("for if capitals or cores change"); the comment at 5226 claims it is no longer weekly. Each run removes and re-adds the dynamic modifier. | Low-Medium (perf) | Cache a signature per wonder state (capital, core-of-controller); recompute only when it changed. Or keep the weekly call once WD-2 makes it cheap. | about 20 countries × 47 meta/week | Low. |
| WD-4 | `LOK_scripted_effects.txt:2909-2940` | `wonder_modifiers_values_real^i` is written only for non-zero values and never cleared, so after a modifier is set to 0 (the documented removal method) the state tooltip keeps the old value. | Low | Reset the state's `_real` array at the start of each state's loop iteration. | – | None. |
| WD-5 | `LOK_on_actions.txt:5432-5440` | Duplicate unconditional recompute on every control change (see W-4). | High (perf) | W-4. | see W-4 | Low. |
| WD-6 | `agent_configuration/references/wiki_doc/How to add a Wonder.md` | Describes the obsolete system (`wonder_X_modifier_Y`, `add_to_array`, "Line 87", `var_wonder_desc` with per-wonder variables). Following it produces a broken wonder. | Medium (docs) | Replace the body with a short pointer to `common/dynamic_modifiers/wonders_documentation.md` plus the 3-step summary of the current array system. | – | None. |
| WD-7 | `LOK_dynamic_modifiers.txt:254-268`; `common/ideas/lok_wonders_ideas.txt:401-428` | `wonder_idea_11_normal/capital/noncore` are unused (their ideas are commented out). | Low | Delete after a reference search. | – | None. |
| WD-8 | `lok_state_view_stuff.txt:687` | `wonder_screen` has `dirty = wonder`. If the engine evaluates `dirty` in the player scope (not the selected state), the icon may not refresh when switching between two wonder states. **[verify]**, low priority. | Low | Remove `dirty` or point it at a player variable bumped on selection; only if the bug is seen. | – | Low. |

---

## Performance summary (estimates)

| Hot spot | Today | After plan | Basis |
| --- | --- | --- | --- |
| `on_state_control_changed` (W-4) | ~120+ state visits per flip; ~84k/week in a large war | ~0 for flips without silo/wonder | 2 countries × ~60 controlled states × ~100 flips/day |
| Weekly ZZZ `every_state` (R-4, R-6, C-7) | 1,902 × ~35 ops ≈ 66k ops/week | ~1,902 × 3 (collapse check) + irradiated states ≈ 6-8k | op count from the code |
| Generic `on_weekly` state passes (F-2, W-10) | ~5 passes × 1,902 ≈ 9.5k visits/week | ~3.5 passes ≈ 6.5k | productivity, food ×2, salvo, noncore, combat |
| Salvo of N nukes (W-5) | N × ~300 ops + ~5N queued events | ~N × 30 ops + ~3 events | per-nuke victim pass, neighbours, add_manpower loop, events |
| Wonder recompute (WD-2/3) | 47 meta_effects per wonder per call | 1-4 plain ops per wonder | meta_effect per slot |
| Manpower restore (C-8) | 3 events per call, several calls per tick | 1 event per country per tick | `restore_previous_manpower` |

No new world-wide iteration is proposed. The only remaining world loop is the
existing weekly ZZZ `every_state` for the depopulation collapse check, reduced to
a single comparison per state. If the user wants, that check could move to
monthly; that needs their approval because it changes timing.

---

## Ordered implementation plan

Rules for every milestone: CRLF and tabs in script; loc UTF-8 with BOM; tuning
values in `common/script_constants/`; one milestone per commit; leave
`lok_olc_*` untouched; update this plan and `CURRENT_STATUS.md` after each
milestone.

### Milestone 0: verification (no gameplay change)
1. Add a temporary debug decision (in the existing debug category,
   `common/decisions/_debug_decisions.txt`) that logs:
   `max_manpower_k` vs Σ controlled `state_population_k`; `resource_produced@food`,
   `resource_consumed@food`, `resource@food`, `country_food_consumption_modifier`;
   one state's `var:CONTROLLER.modifier@lok_country_radiation_threshold_value`
   vs `var:controller.…`; `var:controller:modifier@lok_wonder_output_mult` vs
   `.modifier@` with the debug spirit active.
2. Add a `log` line inside the **second** `immediate` of `LOK_nuke.1`; fire it
   from the console (`event LOK_nuke.1`) and check `game.log`.
3. Screenshot the top bar with several alerts active (C-4).
4. Remove the debug decision and log line afterwards, or keep them in the debug
   category if the user prefers.

Validation: `game.log` lines answer W-1, R-3/C-2, C-3, F-1, WD-1; the screenshot
answers C-4. Record results in this plan before Milestone 1.

### Milestone 1: correctness quick wins (small, local, low risk)
W-1 (merge immediates in `LOK_nuke.1`/`LOK_food.1`), R-3 (lowercase), C-1
(misc-death pass-through), R-1, WD-1, W-8, W-9, R-7, R-9, F-4.
R-2 and C-3 change balance: apply them only after the user agrees.

Validation: brace balance and CRLF check on changed files; `git diff --check`;
grep that no `var:CONTROLLER` remains in scope; `python agent_tools/validate_startup.py`
(expect only the pre-existing KRO 1044 stop); in game: debug spirit doubles wonder
output; nuke a state via debug and see the country/global radiation counters rise;
AUR focus at `AUR.txt:1528` raises the country misc counter.

### Milestone 2: WMD interception and salvo cost
W-2 + W-3 together (never W-2 alone), then W-5 (aggregation), W-6, W-10, W-11.
Constants file `common/script_constants/lok_wmd_constants.txt`.

Validation: debug nuclear-war flag on a test save; fire a 1, 50 and 500 salvo at
states with anti-WMD 0, 3 and 6. Check interception frequency per type, the
salvo recharge after 7 days, deaths in the state/country/global counters, soot,
and no news-event spam. Time the 500-salvo frame hitch before and after (wall
clock between two `log` lines).

### Milestone 3: event-driven recalculation (largest perf gain)
W-4/WD-5 guards in `on_state_control_changed`; WD-2 (hoist the check, drop
meta_effect if verified); WD-3; WD-4.

Validation: same save, 60 in-game days of active war at speed 5. Compare the
wall time between monthly `log` lines (a temporary log in `on_monthly_ZZZ`)
before and after. Check wonder modifiers after capturing and recapturing a wonder
state, and after a capital move (weekly fallback). Salvo capacity drops when a
silo state is lost.

### Milestone 4: radiation, soot and casualty bookkeeping
R-4 (irradiated-state array + helper; update `AUR_events.txt:491,500`,
`nuke_state_fission`, salvo, spread), R-5, R-6, C-7 (delete per-state display
vars), C-8 (idempotent save, one restore event), C-9, C-5, R-8 constants
(`lok_radiation_constants.txt`).

Validation: radiation decays to 0 and the modifier is removed; spread adds the
neighbour to the array; the AUR radiation event still applies; the country
manpower pool after a multi-state radiation week equals the pre-loss pool (log
before and after); weekly wall time in peacetime vs Milestone 3 baseline.

### Milestone 5: food
F-1 (based on the Milestone 0 result), F-2, F-3, F-5, F-6, F-7, R-12.

Validation: a food-poor country (e.g. tag with negative balance) reaches deficit
and, at below 50% with an empty stockpile, starvation; the stockpile fills with
silos; the tooltip numbers match the engine resource tooltip; the AI does not
starve at game start.

### Milestone 6: placement, docs, dead code
C-4 (reposition boxes), C-6 (loc wording or writers, user choice), WD-6 (wiki
doc), WD-7, R-11 (document ZZZ dependency in `DECISIONS.md`), W-7/W-12 decisions.

Validation: screenshot at 1920×1080 with alerts; loc BOM preserved; `git diff`
review of the docs.

## User decisions (answered 2026-11-29, see DECISIONS.md)
1. R-2 and C-3: approved.
2. W-2/W-3 are superseded by a **Superweapon Attack/Defense** system:
   - each warhead type has a Superweapon Attack (constants);
   - each state's Superweapon Defense = AA level x small constant + anti-WMD
     level x large constant;
   - walking the salvo in launch order with cumulative attack A: A <= D is
     intercepted, D < A <= 2D passes with chance (A - D) / D, A > 2D passes;
   - the salvo button tooltip shows the salvo's attack and the target's defense.
   Example: fusion 5 attack, defense 50, 30 warheads: warheads 1-10 are
   intercepted, 11-20 increasingly pass, 21-30 all pass.
3. C-6: conventional strategic bombing starts counting toward "From Bombing".
4. W-7: vanilla nukes are disabled in this mod; resolved, no work.
5. W-12: no AI stockpile cap; closed.

## Out of scope, noted for follow-up
- 16 other events with double `immediate` blocks (list in W-1).
- `var:CONTROLLER` in `common/scripted_triggers/00_scripted_triggers.txt:73`
  (same fix as R-3, different system).
- `calculate_strategic_resource_modifiers` on every control change (W-4).
- `interface/lok_olc.gui` line 23: illegal close-button position in `game.log`
  (OLC work, not this audit).

## Implementation log (2026-11-29)

Implemented statically; **nothing has been run in game**. Nothing committed.
New files: `common/script_constants/lok_wmd_constants.txt`, `lok_radiation_constants.txt`,
`lok_food_constants.txt`, `lok_casualty_constants.txt`. Changed: `LOK_scripted_effects.txt`,
`LOK_on_actions.txt`, `lok_state_view_stuff.txt`, `events/LOK_events.txt`,
`events/AUR_events.txt` (one line), `LOK_dynamic_modifiers.txt`, `LOK_radiation_map_mode.txt`,
`LOK_scripted_localisation.txt`, `lok_debug_decisions.txt`, `lok_misc_l_english.yml`,
`LOK_decisions_l_english.yml`, `replace/lok_buildings_l_english.yml`,
`wiki_doc/How to add a Wonder.md`.

| Finding | Status |
| --- | --- |
| W-1 | Done: single `immediate` in `LOK_nuke.1` and `LOK_food.1`; log label fixed. The other 16 events are untouched (follow-up). |
| W-2/W-3 | Replaced by the Superweapon Attack/Defense system (`fire_thermonuclear_salvo`, `lok_load_warhead_profile`, `lok_calculate_superweapon_defense`). Tooltip shows `lok_salvo_attack_preview` and the state's `lok_superweapon_defense`. |
| W-4/WD-5 | Done: no unconditional wonder recalculation on control change; salvo capacity only for rocket sites or wonder 23. |
| W-5 | Done: per-salvo aggregation (one recharge event with a FIFO `lok_salvo_recharge_queue`; radiation, soot, casualties, victim capacity, map refresh once per salvo; `launch_nuke` and troop damage once per hit). |
| W-6 | Done: Hiroshima news event and per-nuke map refresh removed from `on_nuke_drop`. |
| W-7, W-12 | Closed by user decision. |
| W-8 | Done: at least one warhead required (`lok_salvo_needs_warheads`); one max-salvo constant. |
| W-9, W-10, W-11 | Done (capital-first Great Missile Array, constants; AI flat capacity skips the state pass; AI fires one salvo per type and spends score only for launched warheads). |
| R-1, R-2, R-3 | Done (R-2 approved: radiation deaths 1x by default). |
| R-4, R-5, R-6 | Done: `global.lok_irradiated_states` + `lok_mark_state_irradiated`/`lok_add_state_radiation`/`lok_process_irradiated_states`; radiation and soot modifiers only while needed. |
| R-7, R-8, R-9, R-12 | Done. |
| R-10 | Accepted as is. |
| R-11 | Documented in DECISIONS.md. |
| C-1, C-2, C-3 | Done (C-3 approved: spread by summed controlled population). |
| C-4 | **Open**: needs a screenshot of the top bar with alerts before moving the boxes. |
| C-5, C-7, C-8, C-9 | Done (`lok_record_deaths`, `lok_refresh_global_death_display`, `lok_remove_state_population`; idempotent manpower save with `lok_manpower_restore_pending`). |
| C-6 | Done: conventional strategic bombing deaths in the existing weekly controlled-state pass (`lok_apply_bombing_deaths`), only for countries at war. |
| F-1 | **Resolved 2026-12-28**: saves show `resource_produced@food` is net of `country_resource_cost_food` (Intaria stays at 62 produced for 100 eaten in weeks 1 and 5), so adding back last week's consumption is correct. |
| F-2 to F-7 | Done (food consumption and population summed in the bonus-resources pass). |
| WD-1, WD-2, WD-4, WD-6, WD-7 | Done. WD-2 keeps `meta_effect` but only for non-zero slots. |
| WD-3 | Kept weekly; cheap after WD-2. |
| WD-8 | Not changed (only if the bug is seen). |

Static validation performed: brace balance on every changed file; CRLF, tabs and loc BOM
checked; `git diff --check` clean; every new scripted effect and every `constant:` key
resolves; `agent_tools/validate_startup.py` stops only on the pre-existing KRO 1044 capital; the
OLC `validate.py` reports only its two pre-existing OLC problems.

In-game checks still needed:
1. Salvo: fire 30 fusion warheads (attack 150) at a state with defense 50; expect 10
   intercepted, about 5 of the next 10 and all of the last 10 through. Check the
   tooltip numbers, recharge after 7 days, and Mondkanone not using capacity.
2. AI retaliation: nuke an AI with the debug nuclear-war flag; it should answer with one
   salvo per warhead type.
3. Casualty counters: state, country and global values rise for nuke, radiation,
   starvation, AUR focus (misc) and strategic bombing deaths.
4. Manpower pool after a multi-state radiation week returns to the pre-loss value.
5. Radiation decays to 0, the state leaves `global.lok_irradiated_states` and loses the
   modifier; the soot modifier appears with soot and disappears when it is gone.
6. Food: run the diagnostics decision (F-1) and confirm no country starves at start.
7. Wonders: debug spirit `lok_wonder_output_mult = 2` triples (1 + 2) wonder output.
8. Fresh error.log with no new errors from these files; constants load (unknown
   constant keys would be logged).
9. Tuning placeholders to review: Superweapon Attack/Defense values and the bombing
   deaths per damaged level (0.5k), in the constants files. `anti_wmd_desc` hard-codes
   20 and 2 from the constants.
