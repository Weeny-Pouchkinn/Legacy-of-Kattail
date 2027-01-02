# Monuments: plan

Status: **proposed 2027-01-02 (Claude), waiting for the user's answers.** No script, interface or texture is in the mod.
Pictures (not in git): `agent_tools/output/monuments/mockup.png`, `agent_tools/output/wonder_icons/preview.png`,
`agent_tools/output/crossing_icons/preview.png`.

## User's design

- Wonders become Monuments. The megabridges, tunnels and canals join them.
- A scrollable list of the country's Monuments: icon, name, level out of the maximum, granted modifier,
  cost of the next level, upgrade button. Buildable Monuments follow at the bottom with a grey icon.
- Costs are in IC, like buildings. The player gives a percentage of the civilian factories. The system uses
  as many as it needs, by priority, and construction speed modifiers count.
- From the message before: landmarks, no innate modifiers, levels 1 to 5, hidden spirits,
  one level lower on a non-core, one higher in the capital.
- Bridge icons: the two states with the viaduct between them, never rails. North to south ones pivot slightly.

## What exists

- 25 wonder types (24 is on nine states) and 19 crossings: 10 bridges, 2 tunnels and 7 canals. 11 crossings are open at the start and 8 can be built, today by decisions in
  `lok_general_decisions.txt`. No wonder shares a state with a crossing.
- Crossings start with `LOK_finish_*` (`LOK_crossing_effects.txt`). Closed canals are the global flags
  `EZIKATZEN_CANAL_DISABLED` and `FISHY_PASS_CANAL_DISABLED`.
- The space programme used exactly the wanted factory share until 2027-01-01. The code is in git at `71220685e`
  (`lok_olc_plan`, share bar in `LOK_ui_olc.gui`). The current `lok_olc_share_by_priority` has one fixed
  slot per category, so Monuments need a loop over an array instead.

## Data

One state holds at most one Monument. Country lists are arrays of states, which the interface can show directly.

| Name | Scope | Meaning |
|---|---|---|
| `lok_monument` | state | id. 1 to 25 are today's `wonder` ids, 26 to 44 the crossings |
| `lok_monument_level`, `_max` | state | real level. 0 is not built or destroyed |
| `lok_monument_effective` | state | level after capital, non-core and modifiers, 0 to 6 |
| `lok_monument_progress`, `_cost`, `_rate`, `_eta`, `_frame`, `_weight` | state | the running project |
| `lok_monument_builder` | state | country that is building. Reserves a crossing, as the "being built" flags do today |
| `lok_monuments`, `lok_monuments_buildable`, `lok_monument_projects` | country arrays | the two lists and the queue |
| `global.lok_monument_states` | global array | every Monument, filled once at startup |
| `lok_monument_share`, `_civs_in_use`, `_output` | country | factory share, factories drawn, IC a day |

- A crossing sits on its own state (1401 and so on). A canal sits on the state of its canal province
  (1561, 293, 626, 553, 567, 441, 93).
- The state variable is the truth. The landmark building is the map model, the state view icon and the raid
  target, set with `set_building_level`. Reading a provincial building's level from a state is not proven.
- **IC is stored in thousands.** Script numbers stop at 2,147,483 and the Megatunnel costs 876,000 IC, so
  progress times 40 bar frames would overflow. Always divide before multiplying.

## Factories and IC

1. Pool = `num_of_civilian_factories_available_for_projects` + factories already drawn. Assigned = pool x share.
2. IC per factory a day = 4 (`BASE_FACTORY_SPEED`) x (1 + `production_speed_buildings_factor`
   + a new `lok_monument_speed_factor`). State speed modifiers apply to that state's project.
3. Each project may use at most cost / minimum days. Priorities 0 to 10 split the output, and what a project
   cannot use goes to the others.
4. Only the factories needed are drawn, rounded up, through `civilian_factory_use` in a dynamic modifier.
5. Runs in the existing weekly country block next to `lok_olc_tick`, and after every click. No new world loop.
6. Progress is kept when a project is paused. A crossing pauses while a shore is lost and frees its
   reservation after 180 days.

The space notes never confirmed that the engine takes our drawn factories out of the pool counter.
If it does not, step 1 counts them twice and the share creeps up. This is the first thing to test.

## Levels and effects

- Level 3 on a core gives **today's values**, so each level is a third of them. A level 5 Monument in the
  capital counts as 6 and gives double, which is what a capital gives today.
- Non-core: one level less, at least 1. Otherwise capturing a level 1 Monument gives nothing.
- `lok_wonder_output_mult` is only used by a debug spirit. Replace it with `lok_monument_level_bonus`.
- One hidden spirit for each Monument and effective level: 24 x 6 = 144 for the wonders. Swapped only when the
  effective level changes, in `lok_monument_refresh`: control, capital, core, level or modifier change.
- A table (`agent_tools/monuments.csv`) generates spirits, effect texts, startup data and sprites, so the text
  always matches the modifier. 47 numbered modifier slots and their scripted localisation go away.
- Gated behaviour keeps working through the id and level: Katown Pyramid nuclear protection, missile array salvos.

### Exceptions

| Case | Handling |
|---|---|
| Downed Blimp Carriers (nine states) | not Monuments. They keep their restore decision, and a small state modifier |
| Great City of Charles | Takicardie's factories are added without limit: keep a variable factory bonus beside the levels |
| Steelloft | moves its id, level and project to the new state |
| AUR focuses that double or triple | +1 or +2 levels, above the maximum if needed |
| Kiffrance, Borehole, Monument decisions | set level 0. Their drawbacks grow with the level too |
| KUS Rakvir Supercomputer | the focus makes it buildable at level 1, or builds it. User choice |

## Costs

Crossings cost what the decisions take today (factories x days x 4).

| Crossing | Today | IC |
|---|---|---|
| Kattenburg Canal | 50 x 365 | 73,000 |
| Felindaltenkat Canal | 100 x 365 | 146,000 |
| Solakean Strait Bridge, Kotijgrad Bridge | 100 x 365 | 146,000 |
| Eastern Kastran Tunnel | 100 x 540 | 216,000 |
| Great Flusioshian Bridge | 125 x 540 | 270,000 |
| Laurnaise Viaduct | 150 x 730 | 438,000 |
| Paluushian Megatunnel | 200 x 1,095 | 876,000 |

Wonders, proposed: level 2 10,000, level 3 18,000, level 4 32,000, level 5 52,000. Most wonders belong to
countries with 2 to 20 civilian factories. Five factories make about 7,300 IC a year, so level 3 would already
take over two years there. The same level takes a 100 factory country a few months.

The political power price of the decisions goes away. Their reward stays.

## Interface

- A panel like the space panel, opened by a button beside the space one. See the mockup.
- One scrolling container holds two lists: `lok_monuments`, then `lok_monuments_buildable`.
- Icon: an `image` property with a scripted localisation that returns the sprite for id and state
  (built, destroyed, grey). To test inside a list: so far the mod only uses `image` outside of lists.
- A blocked entry names the missing state in red. Buttons: start, cancel, priority. Clicking the icon goes to the state.
- The Wonders map mode and the state view box read the new variables.

## AI

Share from the number of civilian factories, 0 in a losing war, as in `lok_olc_ai_set_tier`. It upgrades the cheapest
Monument first and only starts a crossing above about 60 civilian factories. Only countries with a Monument or
a buildable crossing run it.

## Phases

1. **Prototype in game**: Roqualia with Lutécie Tower and the Grand Canal, plus one buildable crossing granted by a
   debug decision. Factory draw, queue, panel, one landmark building, spirits.
   Test: pool stays stable, list icons change, selecting a fogged province with a landmark does not crash
   (facilities needed `need_detection = no` for that), spirits swap with the capital.
2. Generator and table, all 24 wonders, exceptions, old arrays and dynamic modifier removed.
3. Crossings: queue replaces the eight decisions. Debug decisions follow.
4. AI, map mode, state view, tooltips, documentation (`wonders_documentation.md`, mechanics note).
5. Later: modes for each wonder, raids that ruin Monuments, models. Landmarks can share one placeholder model.

## Questions

1. Starting level. Proposed: every wonder starts at 3 (today's strength). Alternative: 1 to 3 by country.
2. What should levels 2 and 3 of a crossing give? Proposed: 2 supply and railway capacity, 3 trade and political
   power from traffic. Alternative: crossings have one level.
3. Should the modes (two or three choices for each wonder) be in the first version? Proposed: later.
4. Are the Downed Blimp Carriers fine as salvage instead of Monuments? Proposed: yes.
5. Should Rakvir be built by the focus, or unlocked by it and then paid for? Proposed: unlocked.
