# Wonders: plan

Status: **phases 1 to 3 and the map mode written 2027-01-02 (Claude). The user saw the three-Wonder prototype in game, not this version.** Open: AI owners start nothing, modes. Where this plan and the code notes differ, the code notes are right. Code notes: `common/scripted_effects/lok_wonder_effects.md`.
User's answers: a non-core Wonder can drop to level 0, crossings have one level, blimp carriers stay as they are and are
not Wonders. Not answered, so as proposed: wonders start at level 3, modes come later, Rakvir is unlocked by its focus.
Pictures (not in git): `agent_tools/output/wonders/mockup.png`, `agent_tools/output/wonder_icons/preview.png`,
`agent_tools/output/crossing_icons/preview.png`.

## User's design

- Wonders get levels. The megabridges, tunnels and canals join them. Called Monuments for a day, then Wonders again (user decision).
- A scrollable list of the country's Wonders: icon, name, level out of the maximum, granted modifier,
  cost of the next level, upgrade button. Buildable Wonders follow at the bottom with a grey icon.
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
  slot per category, so Wonders need a loop over an array instead.

## Data

One state holds at most one Wonder. Country lists are arrays of states, which the interface can show directly.

| Name | Scope | Meaning |
|---|---|---|
| `lok_wonder` | state | id. 1 to 25 are the old `wonder` ids, 26 to 44 the crossings, 45 and up Wonders again |
| `lok_wonder_level`, `_max` | state | real level. 0 is not built or destroyed |
| `lok_wonder_effective` | state | level after capital, non-core and modifiers, 0 to 6 |
| `lok_wonder_progress`, `_cost`, `_rate`, `_eta`, `_frame`, `_weight` | state | the running project |
| `lok_wonder_builder` | state | country that is building. Reserves a crossing, as the "being built" flags do today |
| `lok_wonders`, `lok_wonders_buildable`, `lok_wonder_projects` | country arrays | the two lists and the queue |
| `global.lok_wonder_states` | global array | every Wonder, filled once at startup |
| `lok_wonder_share`, `_civs_in_use`, `_output` | country | factory share, factories drawn, IC a week |

- A crossing sits on its own state (1401 and so on). A canal sits on the state of its canal province
  (1561, 293, 626, 553, 567, 441, 93).
- The state variable is the truth. The landmark building is the map model, the state view icon and the raid
  target, set with `set_building_level`. Reading a provincial building's level from a state is not proven.
- **IC is stored in thousands.** Script numbers stop at 2,147,483 and the Megatunnel costs 876,000 IC, so
  progress times 40 bar frames would overflow. Always divide before multiplying.

## Factories and IC

1. Pool = `num_of_civilian_factories_available_for_projects` + factories already drawn. Assigned = pool x share.
2. IC per factory a week = 28 (7 x `BASE_FACTORY_SPEED`) x (1 + `production_speed_buildings_factor`
   + a new `lok_wonder_speed_factor`). State speed modifiers apply to that state's project.
3. Each project may use at most cost / minimum weeks (26 for a level, 52 for a crossing). Priorities 0 to 10 split the output, and what a project
   cannot use goes to the others.
4. Only the factories needed are drawn, rounded up, through `civilian_factory_use` in a dynamic modifier.
5. Runs in the existing weekly country block next to `lok_olc_tick`, and after every click. No new world loop.
6. Progress is kept when a project is paused. A crossing pauses while a shore is lost and frees its
   reservation after 26 weeks. Everything shown to the player is in weeks (user decision).
7. Start and pause are one button (user decision). A paused project uses no factories and keeps its progress.

The space notes never confirmed that the engine takes our drawn factories out of the pool counter.
If it does not, step 1 counts them twice and the share creeps up. This is the first thing to test.

## Levels and effects

- Level 3 on a core gives **today's values**, so each level is a third of them. A level 5 Wonder in the
  capital counts as 6 and gives double, which is what a capital gives today.
- Non-core: one level less, down to 0 (user decision).
- `lok_wonder_output_mult` is only used by a debug spirit. Replace it with `lok_wonder_level_bonus`.
- One hidden spirit for each Wonder and effective level: 24 x 6 = 144 for the wonders. Swapped only when the
  effective level changes, in `lok_wonder_refresh`: control, capital, core, level or modifier change.
- Bonuses are round steps per level in `agent_tools/wonder_data.py`, at most three each (user decision).
- Gated behaviour keeps working through the id and level: Katown Pyramid nuclear protection, missile array salvos.

### Exceptions

| Case | Handling |
|---|---|
| Downed Blimp Carriers (nine states) | not Wonders. They stay exactly as they are (user decision) |
| Great City of Charles | Takicardie's factories are added without limit: each moved state with factories gives one level. Starts at level 1, which equals the old bonus |
| Steelloft | moves its id, level and project to the new state |
| AUR focuses that double or triple | +1 or +2 levels, up to the maximum |
| Kiffrance, Borehole, Wonder decisions | set level 0. Their drawbacks grow with the level too |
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
- One scrolling container holds two lists: `lok_wonders`, then `lok_wonders_buildable`.
- Icon: an `image` property with a scripted localisation that returns the sprite for id and state
  (built, destroyed, grey). To test inside a list: so far the mod only uses `image` outside of lists.
- A blocked entry names the missing state in red. Buttons: start or pause, priority. Clicking the icon goes to the state.
- The Wonders map mode and the state view box read the new variables.

## Shared Wonders

User's design (2027-01-02): puppets and faction members can contribute to our Wonders and we to theirs. Each Wonder
shows its owner. Below it are the flags of everyone working on it, and hovering over a flag shows what that nation
contributes, so the row has no extra numbers. Checkboxes: Subjects (puppets and overlord), Allies, Unbuilt.
**Written 2027-01-02, not tested in game.** Code notes: `common/scripted_effects/lok_wonder_effects.md`.
Answers: contributors get no reward, the owner cannot refuse them, and Wonders of puppets and faction members also give us
their bonus at the holder's effective level minus 1 (capital +1 -1, non-core -1 -1, never below 0). The overlord's Wonders count only
if it is in our faction.

### Rules

- Only the owner starts a project. The owner controls the state. For an unbuilt crossing it is whoever started it, and that
  nation gets the finished crossing. Before that it has no owner.
- Puppets, the overlord and faction members can join a running project, without asking. Joining adds it to their own
  projects: their own factory share, priority and construction speed apply. They can stop at any time and join again. Only the owner has a real pause.
- The minimum weeks limit everybody together. The owner takes what it needs first, contributors fill the rest in the order
  they joined. Factories that find no room stay free.
- Leaving the faction, being released or going to war with the owner ends the contribution. IC already paid stays in.
- Progress belongs to the Wonder. If the owner pauses, contributors go on. If a Wonder is captured, the project ends and the progress stays.
- A country that is both puppet and faction member counts as a puppet, the same for the overlord.

### Interface

- Three lines for each row: progress bar, IC and state of the work, flags (eight, then "+N"). Right: the button on lines one
  and two, the priority on line three. The High Command cards' frame is the background. IC is the civilian output icon.
- Flags through arrays and checkbox buttons work in game.

### Popups

A finished level shows a corner popup like the space programme's (user decision). Ours is titled "Wonder Finished".
Those of puppets, the overlord and allies are titled "[country name] has finished upgrading" and show their flag.
In the prototype: `lok_wonder_announce`, popup types 11 and 12. The AI builds nothing yet, so partner popups need another
player or the debug decision "Test the Corner Popups".

### AI

An AI puppet at peace gives 10% of its factories to its overlord's projects (`ai_share`) and stops in wartime. Other AI countries do
not contribute. AI owners still start nothing.

Test as Roqualia with LMB (reconstruction zone), RQA (Roquatzen autonomy) and PER (Glitchopia), all puppets in its faction, then as
one of them: the tower shows as the overlord's and gives level 3. None of them holds a Wonder at the start.

## AI

Share from the number of civilian factories, 0 in a losing war, as in `lok_olc_ai_set_tier`. It upgrades the cheapest
Wonder first and only starts a crossing above about 60 civilian factories. Only countries with a Wonder or
a buildable crossing run it.

## Phases

1. **Prototype in game**: Roqualia with Lutécie Tower and the Grand Canal, plus one buildable crossing granted by a
   debug decision. Factory draw, queue, panel, one landmark building, spirits.
   Test: pool stays stable, list icons change, selecting a fogged province with a landmark does not crash
   (facilities needed `need_detection = no` for that), spirits swap with the capital.
2. All 24 wonders, exceptions, old dynamic modifier removed.
3. Crossings: queue replaces the eight decisions. Debug decisions follow.
4. AI, map mode, state view, tooltips, documentation (`wonders_documentation.md`, mechanics note).
5. Later: modes for each wonder, raids that ruin Wonders, models. Landmarks can share one placeholder model.

## Questions

Answered: 2 (one level) and 4 (ignore the blimp carriers).

1. Starting level. Proposed: every wonder starts at 3 (today's strength). Alternative: 1 to 3 by country.
2. What should levels 2 and 3 of a crossing give? Proposed: 2 supply and railway capacity, 3 trade and political
   power from traffic. Alternative: crossings have one level.
3. Should the modes (two or three choices for each wonder) be in the first version? Proposed: later.
4. Are the Downed Blimp Carriers fine as salvage instead of Wonders? Proposed: yes.
5. Should Rakvir be built by the focus, or unlocked by it and then paid for? Proposed: unlocked.
