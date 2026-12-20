# Orbitally Transport Troops: implementation plan

Status: **implemented 2026-11-29, statically validated, not yet run in game.** Builds on the
OLC system (`plans/olc-space-logistics.md`). The user's answers ("Decisions" below) override
anything in §3-§6 that disagrees.

## Decisions (user, 2026-11-29)

- Icon converted by the user: `state_actions_space.dds` (92x46, 2 frames).
- Zero organisation is accepted as "completely defenceless".
- **5 OLC per battalion**, minimum duration **1 week**, default priority **5**.
- **Both** the source and the destination must be fully owned **and** controlled.
- Encirclement is not a concern: an encircled state is not fully controlled.
- In the panel the transport is its own group, not part of the satellite constellations.
- Also requested: the Mondkanone decision moves to the political actions and the space decision
  category is removed.

## Implementation

- `common/scripted_effects/lok_ott_effects.txt`:
  - battalion count (binary search, `meta_trigger` on `num_battalions_in_states`, up to 999);
  - select source / start / recount / weekly update / complete (`teleport_armies` via
    `meta_effect`) / cancel with notice / end (single cleanup) / daily grounding;
  - the button click (`lok_ott_action_click`).
- `common/scripted_triggers/lok_ott_triggers.txt`: endpoint validity, "has battalions here",
  and button visible/enabled (`lok_ott_action_*`).
- State flags `lok_ott_source_@TAG` / `lok_ott_target_@TAG`; button frame var
  `lok_ott_button_@TAG`.
- `lok_ott_grounded` state dynamic modifier on the source: speed -1000%, no strategic
  redeployment, icon `GFX_lok_state_actions_orbital_transport_modifier`.
- Events: `lok_olc.7` (hidden, daily, zeroes organisation while active, self-rescheduling with
  `lok_ott_daily_pending`); `lok_olc.8` (arrived); `lok_olc.9` (cancelled).
- OLC category 7, `transport`, in the hand-maintained `lok_olc_effects.txt`: weight, accrual,
  demand (cost / `min_weeks_transport`), water-filling, rate, ETA, frame, share and pie wedge.
  `lok_ott_update` runs at the start of `lok_olc_resolve`. Constants:
  `transport_olc_per_battalion = 5`, `min_weeks_transport = 1`, `transport_search_max = 999`,
  `allocation_categories = 7`.
- Toolbar: a new last row `orbital_transport` in `gen_state_actions.py` (7 actions, 28 copies);
  the regenerated files only gained lines.
- Panel (`interface/lok_olc.gui`, targeted edits):
  - `lok_olc_transport_group` under the colonies: header, priority, empty/selecting texts, and
    a row with battalions, bar, status and cancel;
  - a teal pie wedge (`lok_olc_pie_transport`, drawn right after the base);
  - a legend row (swatch frame 8). The resources block moved down one row and the panel is
    721 px tall.
- Decisions: the four troop-movement decisions are removed (and their loc). The Mondkanone
  decision is in `political_actions`. The `lok_space_program_cat` category is deleted (its loc
  is left unused). The Exo-Atmospheric Ballistics tooltip no longer mentions the space
  decisions.

Known limits:
- The panel shows the battalion count but not the state names (loc cannot read a state from a
  variable here). The arrival and cancellation events name both states.
- Battalion counts above 999 read as 999.



- A new state action, "Orbitally Transport Troops", replaces the "move units to/from space"
  decisions.
- Available on any state where we have units. Click it, then click a destination state.
- The destination must be **owned and fully controlled** by us. It can be anywhere: another
  moon, point-to-point on Flusion, Muno to Muno, Muno to Xenon...
- While active, our units in the source state are completely defenceless and cannot move.
- Cost: **1 OLC per battalion** in the source state. It is an OLC project, shown in the space
  panel.
- Weekly recount: more battalions lengthen the project, fewer shorten it. When it completes,
  the units are teleported to the destination.
- Clicking the button again cancels it. Only one transport at a time.
- Cancelled if the destination stops being owned or fully controlled.

## 2. What the engine offers (checked in the 1.20 documentation)

| Need | Tool | Notes |
|---|---|---|
| Count our battalions in a state | trigger `num_battalions_in_states = { count > N states = { ID } }` (country scope) | Comparison only, no readable value. Count by binary search (10 checks for 0..1023) through `meta_trigger`, with the state ID injected. |
| "Has units here" for the button | same trigger, `count > 0` | Evaluated live in the GUI through `meta_trigger`. |
| Move the units | effect `teleport_armies = { to_state = ID limit = { tag = ROOT } }` (state scope) | Land armies only; the limit filters by army owner, so allies stay put. The target ID goes in through `meta_effect`. |
| Make them defenceless | **No per-state attack/defence modifier exists.** State modifiers only reach the controller's units for speed, attrition, supply and strategic redeployment. | Substitute: effect `damage_units = { state = ID org_damage = 1 ratio = yes army = yes limit = { tag = ROOT } }`, which sets organisation to zero. Divisions with 0 organisation cannot attack or hold and are overrun by any attack. |
| Stop them moving | state modifier `army_speed_factor_for_controller = -10` and `disable_strategic_redeployment_for_controller = 1` | Only works when **we control** the source state. |
| Destination check | triggers `is_owned_by = ROOT`, `is_fully_controlled_by = ROOT` | Both exist. |
| State ID as text | loc `[THIS.GetID]`, or `[?var]` of a state-valued variable | Needed by the meta triggers and effects. |

## 3. Design

### 3.1 State action (one row in `gen_state_actions.py`)

There is one button, `orbital_transport`, placed last in the dynamic toolbar. What it does
depends on the situation:

| Situation | Shown on | Click does | Frame |
|---|---|---|---|
| No transport, not choosing | any state where we have at least 1 battalion | saves this state as the source (`lok_ott_source`), sets flag `lok_ott_selecting` | 1 |
| Choosing a destination | every state we own and fully control, other than the source | sets the destination, counts battalions, starts the project and the debuff | 1 |
| Choosing, on the source state | source | cancels the selection | 2 |
| Transport active | source and destination | cancels the transport (progress lost) | 2 |

The tooltip comes from scripted loc, one text per situation. It shows the battalion count,
cost, progress, weeks left, source → destination, and the conditions.

All of this requires `lok_has_olc_program`, and one transport per country.

### 3.2 OLC project: new allocation category `transport` (the 7th)

- Cost = battalions x `transport_olc_per_battalion` (constant, **1**). Optional minimum
  duration `min_weeks_transport` (see §6).
- Weekly in `lok_olc_tick`, before planning:
  1. Recount battalions and set cost = count x 1. Progress is kept: more battalions lengthen
     the project, fewer shorten it.
  2. Validate. Cancel if the destination is not owned or fully controlled, if no battalions
     are left in the source, or if either state is gone.
  3. If progress ≥ cost - tolerance: complete.
- **Complete**: `teleport_armies` from the source to the destination (ours only), remove the
  debuff, notify (event).
- **Cancel**: remove the debuff, clear all `lok_ott_*` data, notify if the system cancelled it.
- Panel:
  - a "Troop Transport" row with source → destination, battalions, a progress bar, the
    usual active/waiting texts, a cancel button and a priority control;
  - a pie wedge (new colour, teal) and a legend row.

  Default priority: see §6.
- AI: none for now. The removed decisions were player-only too.

### 3.3 Debuff while active

- On start: a dynamic modifier on the source state, `lok_ott_grounded`, with
  `army_speed_factor_for_controller = -10` and `disable_strategic_redeployment_for_controller = 1`.
  It is removed on completion or cancellation.
- Daily while active: a hidden, self-repeating country event (`lok_olc.20`) runs
  `damage_units` on our armies in the source state with `org_damage = 1`. It only exists for
  a country that has a transport running, so at most one per country. The weekly tick alone
  would let organisation regrow for six days.

### 3.4 Removal

- Delete `lok_move_units_from_space_to_capital`, `lok_move_units_from_capital_to_space`,
  `lok_show_space_troop_movement_decisions` and `lok_hide_space_troop_movement_decisions`,
  together with their loc.
- `lok_space_program_cat` keeps the Mondkanone decision.
- `global.space_states_array` stays, because the AI colony picker uses it.

### 3.5 Files

- **Hand-maintained:** `lok_olc_effects.txt`, `lok_olc_guis.txt`, `interface/lok_olc.gui`,
  `lok_olc_triggers.txt`, `lok_olc_constants.txt`, `lok_olc_dynamic_modifiers.txt` (state
  modifier), `lok_olc_l_english.yml`, `lok_olc_scripted_loc.txt`, `events/lok_olc_events.txt`,
  `lok_space_decisions.txt`.
- **Generated:** `gen_state_actions.py` (new row) → toolbar files. `gen_pie_sprites.py` (teal
  strip and swatch) → pie PNGs.
- **Art:** the user's icon `state_actions_space.pdn` (see issue 1).

## 4. Values

| Value | Proposal |
|---|---|
| OLC per battalion | 1 (user) |
| Minimum duration | 1 week (so the debuff always has a cost); see §6 |
| Default priority | 5, like every other category; see §6 |
| Speed penalty in source | -1000% (`-10`) |
| Organisation damage | 100% daily |

## 5. Potential issues

1. **Icon format.** The supplied icon is a Paint.NET project (`.pdn`), which HOI4 cannot load. It
   needs exporting to PNG or DDS, 92x46 with two frames (normal / active) like the other state
   actions. The recolonize copy is a placeholder until then.
2. **No true "-1000% stats" per state.** HOI4 has no state-local attack/defence modifier, and the
   country-wide ones would hit every unit we have. Zero organisation is the closest thing: the
   units cannot attack, cannot hold, and are overrun by any attack. Strength is untouched.
3. **The movement lock only applies if we control the source state.** In a state controlled by
   someone else (an ally's state, or occupied land we are standing in), only the organisation
   damage applies. Units at 0 organisation can still be ordered to walk out, which drops them
   from the transport.
4. **Units arrive with about 0 organisation.** They recover at the normal rate. If enemies are
   in or next to the destination, they will be vulnerable. Unlike the old decisions, the
   destination can be any owned state, including front-line ones.
5. **`teleport_armies` details are not verified in game:**
   - which province of the destination they land in (likely the capital or a random one);
   - whether units in combat, retreating or encircled are moved;
   - whether they keep their army, general and front orders (orders could make them march
     back).

   Escaping an encirclement is possible in principle, but costs a full project of
   defencelessness.
6. **Battalion counting relies on `meta_trigger` with the state ID put into text.** This is
   documented but untested here. If `[THIS.GetID]` does not resolve in that context, the
   fallback is a state-valued variable printed with `[?var]`. Either way it is up to 10
   checks per weekly update for one country.
7. **Choosing the destination means opening that state.** The state actions toolbar has no
   map-highlight targeting mode. Decisions do (map targeting), but you asked for a state
   action. It is workable, but less convenient for distant states.
8. **Balance.** At 1 OLC per battalion, 240 battalions cost 240 OLC, which is a few weeks at
   typical rates. That is a very cheap strategic teleport anywhere on Flusion (and the
   defencelessness happens in the source, which may be safe). Options: a minimum duration,
   a higher price for Flusion-to-Flusion trips, or a cap on battalions per trip.
9. **Destination fully controlled but with enemy units passing through.** The units can land
   straight into combat at 0 organisation.
10. **Supply on the moons.** Units landed on Muno/Xenon live off the space-colony supply
    (`local_supplies = space_colony_level`). Large stacks will suffer attrition.
11. **Only land units move.** Navies and air wings are not handled by `teleport_armies`.
12. **The panel grows.** The 7th category touches several hand-maintained files and the pie
    and legend layout (one more wedge, one more legend row, one more priority control).
13. **Daily event.** It runs only during an active transport (at most one per country), so the
    performance cost is negligible. It must be cleaned up on every end path; the plan clears
    it on completion, cancellation and invalidation.

## 6. Questions for the user

1. Is zero organisation, plus the movement lock where we control the state, acceptable as
   "completely defenceless"? A true per-state stat penalty is not possible.
2. Minimum duration: 1 week, none, or scaled with distance or planet?
3. Default priority for the transport category: 5 like the rest, or higher (it is urgent)?
4. Can the source be a state we don't control (our units standing in an ally's or enemy's
   state)? If yes, the movement lock does not apply there (issue 3).
5. Please export `state_actions_space.pdn` to PNG (92x46, two frames), or say if one frame is
   fine.

## 7. Milestones

- [ ] User answers §6 and provides the icon export.
- [ ] Constants, triggers, state modifier, the daily event and the transport effects
  (start / recount / validate / complete / cancel).
- [ ] 7th OLC category: allocation, panel row, priority, pie wedge and legend.
- [ ] Toolbar row in `gen_state_actions.py`; scripted loc tooltips.
- [ ] Remove the four decisions and their loc; static validation.
- [ ] In-game test: count, debuff, recount, cancel paths, teleport result.

**First test (2026-11-29, user):** counting and teleporting work, and the transport ends. The
panel still showed a "0 Battalions in Transit, 0/0" row under the idle text, because
`lok_olc_transport_row_group_visible` sat on a containerWindowType, and HOI4 evidently ignores
`_visible` triggers on containers. Visibility is now set on each element of the row. Use
per-element `_visible` triggers in scripted GUIs, never on container groups.
