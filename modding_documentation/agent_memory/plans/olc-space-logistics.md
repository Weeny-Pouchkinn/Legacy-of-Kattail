# OLC space logistics: implementation plan

Status: **proposal, 2026-11-28. Nothing implemented.** Values and the open decisions in §2 await
user review. Written on branch `new-muno-xenon`, which carries about 450 uncommitted moon-map files;
implement on a fresh branch (`olc-space-logistics`) once that work is committed.

## 1. What the user asked for (condensed)

- One unit: **OLC** (Orbital Logistics Capacity), produced monthly.
- Bottom-right button opens a custom panel. Two sliders: % of *available* civs and % of mils.
  1 civ = 1 OLC, 1 mil = 0.5 OLC. The share is turned into OLC and a modifier removes those factories.
- OLC that no project can use is **never generated**: you keep those factories.
- A **max throughput** cap.
- Five **priority** sliders (spy, GPS, relay sats, colony establishment, colony upgrades). Priority is
  a weight: 2x priority means twice the share.
- Satellites: spy (intel, spy effectiveness), GPS (planning, movement), relay (coordination,
  initiative). Upgraded level by level, each level dearer.
- Colonies: a button on any free space state starts colonisation with a progress bar; can be
  abandoned; several nations can race for one state and the first to finish wins. A colony can be
  upgraded 24 times (+1 building slot, +1000 pop each), with rising cost.
- Special projects: Orbital Rocketry (unlocks satellites), Offworld Settlement (unlocks Muno and
  Xenon colonies), Reusable Rocketry (more OLC per factory).
- Modifiers: OLC from civs (% and flat), OLC from mils (% and flat), efficiency of each satellite
  type, colony establishment cost %, colony upgrade cost %.
- The old space system is removed. Muno and Xenon space states sit on their own continents.

Answer to "five levels for each?": **yes, five levels per satellite type** (values in §3.4).

## 2. Decisions for the user (recommendation first)

| # | Question | Recommended | Alternative |
|---|---|---|---|
| D1 | How are mils deducted? HOI4 has `civilian_factory_use` but no military counterpart. | **Military output cut**: a dynamic modifier lowers `industrial_capacity_factory` by exactly the allocated mils' share of output. Always works, but it shows as an output % and not as fewer factories. | **Negative offsite arms factories** (`add_offsite_building`, level -N): the mil count really drops. The repo only uses negative levels to undo earlier positive ones; a net negative count is untested. Try in M0. |
| D2 | Where does the throughput cap come from? | **Launch pads**: 20 OLC/month base + 15 per owned `rocket_site` level, x(1 + throughput factor). Gives the existing rocket sites (12 states, max 3 per state) a job. | A flat cap raised only by techs and projects. |
| D3 | When a race is lost, what happens to the loser's progress? | **Lost**, with a notification event. | 50% kept as credit for the loser's next colony. |
| D4 | Do colonies cost OLC upkeep? | **No.** OLC is spent only on building things. The old 50/level upkeep and the colony-damage roll go away. | Small upkeep per level, taken off the top before priorities. |
| D5 | Surveys | **Removed.** Any free Muno/Xenon state can be colonised straight away. | Keep the survey as a cheap first step. |
| D6 | 181 of 206 Xenon states use `state_category = wasteland`, while every Muno state uses `space`. | **Convert colonisable Xenon states to `space`** so both moons work the same way. | Leave them as they are. |
| D7 | Forced shares or priorities? | **Priority weights only** (0 to 10, where 0 pauses a category). Matches the last idea in the brief. | Add a reserved % floor per category before the weights apply. |
| D8 | The old rocket tech chain (light/heavy/reusable chemical, NERVA) | **Keep the techs other files still use and re-point them** to OLC modifiers. Delete the techs that only unlocked the rocket equipment. | Delete the whole chain. |

## 3. Values

### 3.1 Generation

```
civ_pool  = num_of_available_civilian_factories + lok_olc_civs_in_use   # add back our own deduction
mil_pool  = num_of_military_factories
civ_alloc = round(civ_pool * civ_share / 100)      # civ_share, mil_share: 0..100, step 5
mil_alloc = mil_pool * mil_share / 100

olc_civ   = civ_alloc * (1.0 + lok_olc_per_civ) * (1 + lok_olc_from_civs_factor)
olc_mil   = mil_alloc * (0.5 + lok_olc_per_mil) * (1 + lok_olc_from_mils_factor)
potential = olc_civ + olc_mil                       # OLC/month if every project could use it
cap       = (20 + 15 * rocket_site_levels) * (1 + lok_olc_throughput_factor) + lok_olc_throughput
offer     = min(potential, cap)
used      = what the allocator actually hands out (<= offer)
r         = used / potential                        # share of the allocation really consumed

civilian_factory_use        = round(civ_alloc * r)
military output cut (D1)    = mil_alloc * r / num_of_military_factories
industrial_capacity_factory = -cut * (1 + other_factory_output_bonus)   # exact share of real output
```

"Flat" modifiers raise OLC **per allocated factory**, the same lever Reusable Rocketry pulls. A flat
national OLC bonus would be free OLC that costs no factories, so it is left out. It is easy to add
if wanted.

Calibration from start-date history: the biggest nations have 100 to 160 factories (WSF 110 civs /
46 mils, SIL 58/52, ROQ 84/4); the median nation has 10 civs.

| Case | Allocation | OLC/month |
|---|---|---|
| Mid power, early (60 available civs, 50 mils) | 20% civs, 10% mils | 12 + 2.5 = **14.5** |
| Top power, early (65 available civs, 46 mils) | 30% / 20% | 19.5 + 4.6 = **24** |
| Top power, late (150 available civs, 150 mils) | 50% / 30% | 75 + 22.5 = **97.5**, the user's "100" |

### 3.2 Throughput and project pacing

- National cap: see D2. Four rocket-site levels plus Reusable Rocketry give (20+60)x1.25 = 100.
- **Per-project pacing.** A project takes at most `cost / min_months` OLC per month, so huge budgets
  cannot finish anything instantly. Whatever no project can take is simply not generated.
  - Satellite level: 3 months minimum. Colony establishment: 6. Colony upgrade: 3.

### 3.3 Priorities (the allocator)

- Five weights from 0 to 10, default 5 each. A weight of 0 pauses that category.
- **Between categories**: weighted water-filling over at most 5 passes. Each category with demand
  gets `remaining * w / sum(w)`, never more than its demand. Any leftover is shared out again among
  the categories that still want more.
- **Within a category**: every project gets a share proportional to its demand cap. That takes one
  pass and never exceeds a project's cap. Two equal colonies get equal halves.
- Checks against the brief: 100 OLC and one 1000-OLC colony gives 10 months. Two colonies give 50
  each, and both finish after 20 months. 300 OLC across spy L1, GPS L1 and a colony at equal
  weights gives 100 each, as long as every project can take that much.

### 3.4 Satellites (five levels per type)

Level costs before modifiers: **200 / 350 / 550 / 800 / 1100** (3000 per type, 9000 for all three).
Only one level per type can be in progress at a time.

| Type | Per level, times (1 + that type's efficiency) | At level 5 |
|---|---|---|
| Spy | `civilian_intel_factor`, `army_intel_factor`, `navy_intel_factor`, `airforce_intel_factor` +0.05 each; `intel_network_gain_factor` +0.04; `operation_outcome` +0.02 | +25% intel, +20% network gain, +10% operation outcome |
| GPS | `planning_speed` +0.04; `army_speed_factor` +0.02 | +20% planning speed, +10% land speed |
| Relay | `coordination_bonus` +0.02; `initiative_factor` +0.03 | +10% coordination, +15% initiative |

All of these modifier keys appear in the installed game's `documentation/modifiers_documentation.md`
(engine 1.20.1).

### 3.5 Colonies

- **Establishment**: 1000 OLC x (1 + `lok_colony_establish_cost_factor`), at least 6 months.
  The rewards stay as they are today: state transferred, core, `colonize_space_state_culture_effect`,
  +1 shared slot, +1000 manpower, infrastructure 1, `space_colony_level = 1`.
- **Upgrade** from level n to n+1 (n = 1..24, so the maximum is level 25, as in today's build-up
  limit): cost **250 + 50n** (300 for the first, 1450 for the 24th, 21,000 in total), times
  (1 + `lok_colony_upgrade_cost_factor`). Each upgrade gives +1 shared slot and +1000 manpower, at
  most one upgrade per colony at a time.
- Targets: any state owned by MUN or XEN that is not impassable. Up to 5 establishments per country
  at once (keeps the loops bounded). Any number of countries can work on the same state.
- **Race**: the first to finish takes the state. Every other colonising country has its project on
  that state cancelled and gets an event (D3).
- **Abandon**: the project is removed and its progress lost. An upgrade is cancelled if the colony
  is lost; while an enemy controls the colony, it is skipped.

Reference: 1000 OLC takes 10 months at 100 OLC/month and about 69 months for the mid power above.
Space is late-game content here; the base costs are the main tuning knobs.

### 3.6 Special projects and techs

| Project | ID | Requirement | Output |
|---|---|---|---|
| Orbital Rocketry | **new** `sp_lok_orbital_rocketry` | `sp_lok_exo_atmospheric_ballistics` completed | Unlocks OLC, the panel and satellites; cap base 20 + 15 per site |
| Offworld Settlement | reuse `sp_lok_sustained_offworld_habitation` (only the display name changes; IDs stay) | Orbital Rocketry, replacing the `muno_exp`/`xenon_exp` check | Unlocks Muno and Xenon colonisation |
| Reusable Rocketry | reuse `sp_lok_reusable_rocketry` | Orbital Rocketry, replacing the `space_exp` check | `lok_olc_per_civ` +0.25, `lok_olc_per_mil` +0.125, `lok_olc_throughput_factor` +0.25 |
| Atomic Rocketry (existing) | `sp_lok_atomic_rocketry` | Reusable Rocketry plus `naval_nuclear_power`, replacing the `space_exp`/rocket-tech check | Proposed: per-factory +0.25 / +0.125 again, plus throughput +0.25 |

`sp_lok_exo_atmospheric_ballistics` stays: the nuclear salvo GUI, the decision category and the AI
auto-completion depend on it.

Retained rocket techs (D8) get small OLC bonuses instead of rocket equipment. Proposed:
`improved_rocket_engines` +10% OLC from civs and mils; `advanced_rocket_engines` +25% throughput.

### 3.7 Custom modifiers (`common/modifier_definitions/`)

`lok_olc_per_civ`, `lok_olc_from_civs_factor`, `lok_olc_per_mil`, `lok_olc_from_mils_factor`,
`lok_olc_throughput`, `lok_olc_throughput_factor`, `lok_spy_sat_efficiency`,
`lok_gps_sat_efficiency`, `lok_relay_sat_efficiency`, `lok_colony_establish_cost_factor`,
`lok_colony_upgrade_cost_factor`. The two cost factors use `color_type = bad`, so a reduction
shows in green. Script reads them with `modifier@<name>`.

## 4. Technical design

### 4.1 Files

| New file | Contents |
|---|---|
| `common/scripted_effects/lok_olc_effects.txt` | `lok_olc_tick` (accrue, complete, plan, apply), pools/cap, allocator, start/abandon/complete effects per project type |
| `common/scripted_triggers/lok_olc_triggers.txt` | `lok_has_olc_program`, `lok_can_colonize_space_state`, `lok_can_upgrade_space_colony`, ... |
| `common/dynamic_modifiers/lok_olc_dynamic_modifiers.txt` | `lok_olc_factory_draw` (civ use + mil cut), `lok_spy_satellites`, `lok_gps_satellites`, `lok_relay_satellites`, all driven by variables |
| `common/modifier_definitions/lok_olc_modifier_definitions.txt` | §3.7 |
| `common/scripted_guis/lok_olc_guis.txt` | `lok_olc_toggle` (bottom-right button), `lok_olc_panel`, `lok_olc_state_colony` (state view) |
| `common/scripted_localisation/lok_olc_scripted_loc.txt` | Slider labels, ETAs, status lines |
| `interface/lok_olc.gui`, `interface/lok_olc.gfx`, `gfx/interface/olc/` | Windows, sprites; a 21-frame slider bar, an 11-frame weight bar, a 51-frame progress bar, button and satellite icons |
| `events/lok_olc_events.txt` (namespace `lok_olc`) | Colony founded, race lost, colony upgraded, satellite level, first-colony news |
| `localisation/english/lok_olc_l_english.yml` | UTF-8 with BOM; placeholders marked `#AI-Generated Placeholder, change later!` |

Edited: `LOK_on_actions.txt` (weekly and startup blocks), `lok_projects.txt`,
`technologies/space.txt`, `lok_space_decisions.txt` (trimmed), the four state-view GUIs that test
survey flags, and `lok_general_decision_categories.txt` (category visibility).

### 4.2 State and storage

Country variables:
- Sliders: `lok_olc_civ_share`, `lok_olc_mil_share`, `lok_olc_w_spy`, `lok_olc_w_gps`,
  `lok_olc_w_relay`, `lok_olc_w_colony`, `lok_olc_w_upgrade`.
- Readouts: `lok_olc_civ_pool`, `lok_olc_mil_pool`, `lok_olc_potential`, `lok_olc_cap`,
  `lok_olc_used`, `lok_olc_civs_in_use`, `lok_olc_mil_cut`, `lok_olc_alloc_<category>`.
- Satellites: `lok_sat_level_<type>` (0..5), `lok_sat_progress_<type>`, `lok_sat_rate_<type>`.
- Timing: `lok_olc_last_day` (from `global.num_days`).
- Arrays: `lok_colony_targets` (states being colonised), `lok_colony_upgrading` (colonies being
  upgraded).

State variables: `space_colony_level` (kept), `lok_colony_progress@<TAG>` and `lok_colony_rate@<TAG>`
(targeted variables, so several countries can store progress on one state; the repo already uses
`@ROOT` targeting in `00_operations.txt`), `lok_colony_upgrade_progress`, `lok_colony_upgrade_rate`.
State array `lok_colonizers` lists the countries racing for that state.

### 4.3 Tick (pay-as-you-go accrual)

`lok_olc_tick` runs from the existing `on_weekly` block, only for `lok_has_olc_program = yes`
countries. It also runs straight after any slider or project change in the GUI.

1. **Accrue**: `days = global.num_days - lok_olc_last_day`. Add `rate * days / 30` to every active
   project, using the rates set by the last plan.
2. **Complete**: run the effects for every project that reached its cost. A finished colony cancels
   the state's other `lok_colonizers`.
3. **Plan**: recompute pools, potential, cap and demands, run the allocator, store the new rates.
4. **Apply**: set the dynamic-modifier variables (factory draw, satellite effects); set
   `lok_olc_last_day`.

Because progress is credited for the days that actually passed under each plan, nudging a slider
just before the weekly tick gains nothing. No world scans: the tick loops only over the country's
own arrays.

### 4.4 GUI

- **Toggle** (`lok_olc_toggle`, `player_context`, top-level window anchored `lower_right`): a 48 px
  button next to the map-mode buttons. Shown once Orbital Rocketry is done or the country owns a
  colony. It flips `lok_olc_panel_open`. The final offset needs an in-game check.
- **Panel** (`lok_olc_panel`):
  - Header: OLC used, potential and cap; civs and mils drawn.
  - Sliders: civ % and mil %, with live "N civs to X OLC" text.
  - Priorities: five rows, each with a weight bar, the current OLC/month and the active project count.
  - Satellites: three cards with five level pips, the next level's cost and effect, start/cancel,
    a progress bar and an ETA.
  - Colonies: dynamic lists over `lok_colony_targets` and owned colonies (progress, ETA, abandon,
    upgrade).
- **Sliders**: HOI4 scripted GUIs have no draggable slider. Each one is a frame-indexed bar
  (`frame = lok_olc_civ_share / 5`, a pattern the repo already uses in `LOK_alert_scripted_guis.txt`
  and `TAI_estates_scripted_gui.txt`), with -/+ buttons (click ±5, shift-click ±25), right-click
  to reset, and optionally 20 invisible click cells over the bar, generated by a script.
- **State view** (`lok_olc_state_colony`, `selected_state_context`, parent `selected_state_view`):
  on free Muno/Xenon states it offers Colonise or Abandon, a progress bar and an "N other nations
  racing" line. On your own colony it offers Upgrade (level x/25, cost, progress).
- Every tooltip reads the same variables the effects use, so the numbers shown always match.

### 4.5 AI

A monthly AI pass for countries with the programme: at peace, 15% civs and 0% mils; at war, 0/0
unless the AI is strategically safe. Satellites get started in the order relay, GPS, spy. At most
one colony at a time, on a random free state.

### 4.6 Start-date colonies

The startup block in `LOK_on_actions.txt` (about line 4397) gives playable owners of space states
(KTZ, ROQ, GAL, KTN) level 3 colonies and 300 rockets. It becomes: keep `space_colony_level = 3`
(two upgrades done) and the existing buildings, drop the rockets, `space_exp`/`muno_exp` and the
rocket techs, and complete Orbital Rocketry and Offworld Settlement for those owners. MON keeps its
current exclusion.

## 5. Removal inventory (old system)

The audit happens in M1 with a repo-wide search before anything is deleted (AGENTS.md rule).

- Decisions in `lok_space_decisions.txt`: Flusion suborbital/orbital flights, the commented-out spy
  satellite, Muno and Xenon landing prep/landing/survey/colonise/build-up. **Keep** the troop
  movement decisions and `lok_seize_the_mondkanone`.
- Effects in `LOK_scripted_effects.txt`: `calculate_orbital_logistics_capacity`,
  `attrition_space_rockets`, `damage_muno_colonies`, `damage_xenon_colonies`, the mission-odds
  effects, the upkeep parts of `calculate_*_colonies_stats`. Level/pop counters stay if the GUI
  wants them.
- On-actions: the weekly space block (`LOK_on_actions.txt` about lines 5237 to 5249) and the
  startup rocket and exp setup.
- Modifier `lok_orbital_logistics_extra`; the related parts of `LOK_space_scripted_loc.txt`,
  `synchronized_dynamic_tokens.txt` and `script_enums.txt` (rocket entries).
- Equipment `common/units/equipment/rockets.txt` (`lok_*_chemical_rocket*`, `lok_nerva_heavy_rocket`).
- Rocket-equipment unlocks in `technologies/space.txt` (D8); `space_exp`, `muno_exp`, `xenon_exp`
  and `flusion_exp` everywhere they appear (techs, projects, `PLR_expedition_events.txt`,
  `LOK_events.txt`).
- `AUR.txt` line 1136: a focus that grants 250 reusable heavy rockets. It needs a replacement
  reward, for example a completed satellite level or OLC modifiers.
- `LOK_space.*` events (33 in `LOK_events.txt`): retire the ones that only removed decisions call;
  reuse the first-landing news event's idea for the first colony.
- Survey flag `lok_space_state_surveyed_by_@...`: four state-view GUIs and the culture effects test
  it. With D5, those checks change to "is a colony / is a free space state".

## 6. Continents

Checked against `map/definition.csv` and `history/states` on 2026-11-28:
- Muno: 210 land provinces, all on continent 13 (`muno`); 201 states.
- Xenon: 209 land provinces, all on continent 14 (`xenon`); 206 states.
- No state mixes moon and non-moon provinces.

This requirement is already met. M8 adds a validator check so it stays true. `is_space_state`
already tests exactly these two continents.

## 7. Milestones

- [ ] **M0 Engine spikes** (throwaway debug mod, no content): (a) a dynamic modifier with a variable
  `civilian_factory_use` lowers `num_of_available_civilian_factories` and construction;
  (b) `industrial_capacity_factory` cut maths, and the negative offsite option (D1); (c) targeted
  `@TAG` state variables read in GUI text; (d) a top-level `lower_right` scripted GUI button;
  (e) frame bars. A failed spike changes the design before any content is written.
- [ ] **M1 Retire the old system** (§5) with a reference audit; the game must still reach a campaign.
- [ ] **M2 Core economy**: modifiers, pools, cap, factory draw, tick and accrual, debug readout.
- [ ] **M3 Allocator and satellites.**
- [ ] **M4 Colonies**: establish, race, abandon, upgrade, state GUI, events.
- [ ] **M5 Main panel**: art (copied placeholders or generated, as the project guide allows) and
  localisation.
- [ ] **M6 Projects, techs, start-date colonies.**
- [ ] **M7 AI.**
- [ ] **M8 Validation**: error log clean of new errors; slider changes move factories in the
  production and construction views; the race resolves correctly with two tags (one through the
  console); 24 upgrades cap; balance pass on §3; validator check for the continents; update
  `CURRENT_STATUS.md` and `DECISIONS.md`.

## 8. Risks and unknowns

- Whether `civilian_factory_use` works in a dynamic modifier and is reflected in the available-civ
  count is **unverified** (M0a). If not, fall back to a hidden-decision modifier block.
- The military cut is approximate when other output modifiers change mid-week. It is corrected at
  each tick.
- `civilian_factory_use` takes whole factories, so rounding can cost or gift up to 0.5 OLC/month.
- AI factory diversion could slow AI wars, so keep AI shares conservative.
- Space-state GUIs and events must not fire for the NPC owners MUN and XEN.
