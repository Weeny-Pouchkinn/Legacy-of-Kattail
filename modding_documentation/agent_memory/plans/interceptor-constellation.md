# Interceptor Constellation implementation

Status: implemented and numerically/statically validated on `new-muno-xenon`,
2026-11-29. Not tested in game. The approved proposal was amended by the user:
interceptor tiers cost twice as much as other constellations and give +2 defence.

## Completed milestones

- [x] Fourth constellation lifecycle: initialization, accrual, completion, allocation,
  demand caps, priorities, progress, ETA, pause/resume and AI selection.
- [x] Additive country defence integration, including captured/occupied states.
- [x] Grouped GUI row, chart wedge, seven-entry legend, red/purple graphics and localisation.
- [x] Starting Orbital Rocketry grant, excluding PLR/HAR/KAR and reconciling colony setup.
- [x] Numeric/static regression checks, source/encoding review and schematic layout inspection.
- [ ] Fresh campaign and actual salvo/UI validation in the engine.

## Behaviour and tuning

Interceptor Constellation has five tiers. Costs are **400 / 700 / 1100 / 1600 / 2200 OLC**,
6000 total; each tier adds **+2 Superweapon Defense** to every controlled state, up to
**+10**. Costs multiply the shared satellite cost curve by `interceptor_cost_multiplier = 2`.
Yield uses `interceptor_defense_per_level = 2`. Both constants live in
`common/script_constants/lok_olc_constants.txt`.

Other constellation costs and benefits remain unchanged. Interceptors share the same
6.5-week minimum tier duration, priority weights, completion tolerance and pause/resume
behaviour. Completed tiers have no upkeep. A paused tier preserves progress and stops
using OLC. Priority zero gives it no allocation. No interceptor efficiency multiplier.

`lok_country_superweapon_defense` is a new additive country modifier. Its constellation
contribution is supplied by `lok_interceptor_satellites`, using the variable
`lok_sat_interceptor_defense`. State defence is:

    max(0, (modifier@lok_state_superweapon_defense
            + current controller's modifier@lok_country_superweapon_defense)
           * (1 + modifier@lok_state_superweapon_defense_factor))

Superseded 2026-12-07: buildings set the state modifiers in `state_modifiers` (AA +2,
Anti-ICBM Network +20 per level, Autonomous Fortification Network +25% factor). Read the
controller in state scope via `var:controller`, independently of ROOT or ownership.
The same `lok_calculate_superweapon_defense` calculation supplies tooltips and salvo
resolution. Existing actual firing already recalculates it. Cached values also refresh
for the country's controlled states when its interceptor tier changes, and for the
changed state on the existing state-control hook. No new global recurring scan.

With no other defences, tier five stops the first two attack-5 fusion warheads in a
salvo; the third has a 50% pass chance, and the fourth passes. This follows the existing
cumulative attack/defence formula; these are defence points, not a flat percentage.

The existing AI obtains its first interceptor tier before the relay/GPS/spy chain,
then returns to interceptor tiers after the other types. Its current wartime factory
shares remain zero. This does not remove benefits from already completed tiers.

## GUI and graphics

The existing hand-maintained panel gains a fourth grouped row, with shared controls
aligned after a wider label column. Colonies move down by 35 pixels. The panel is
900 x 665. The legend is slightly wider to accommodate the 150-pixel interceptor name
in the installed hoi_16mbs font. Do not regenerate this GUI with `gen_gui_layout.py`.

| Category | Colour | Swatch frame |
| --- | --- | --- |
| Spy | Existing blue | 1 |
| GPS | Existing green | 2 |
| Relay | Existing yellow | 3 |
| Interceptor | Red, RGB 226 / 64 / 52 | 4 |
| Colony establishment | Purple, RGB 160 / 90 / 210 | 5 |
| Colony upgrades | Existing orange | 6 |
| Unused | Existing grey | 7 |

Cumulative pie order is spy, GPS, relay, interceptor, colony, upgrade. Draw the layers
in reverse order over the unused grey base. The interceptor wedge strip is 6528 x 128,
51 frames; the swatches are 112 x 16, seven frames. Generated existing unchanged
wedges remain byte-identical. Colony legend text uses the existing purple colour code
`0` from `interface/core.gfx`; no global font/palette definitions were changed.

## Starting projects

The one-time startup grant completes `sp_lok_orbital_rocketry` for all existing countries
except **PLR / HAR / KAR**, then explicitly initializes each granted country. Initialization
here uses only country scope; target-state OLC work remains in the country's tick.

All constellation tiers and player factory allocation sliders start at zero. The three
exceptions can research the project normally later. No extra political exclusions were
introduced. Existing non-playable-country tick guards remain in place.

The old colony-owner block no longer grants Orbital Rocketry, preventing an indirect
bypass. It still initializes existing colonies and retains Offworld Settlement grants.
General colonisation still requires `sp_lok_sustained_offworld_habitation`; starting
Orbital Rocketry does not grant that project or Exo-Atmospheric Ballistics. No new
release/annexation/daily grants were added.

## Important identifiers

- Country modifier: `lok_country_superweapon_defense`.
- Dynamic modifier/value: `lok_interceptor_satellites`, `lok_sat_interceptor_defense`.
- Lifecycle variables: `lok_sat_level_interceptor`, `lok_sat_progress_interceptor`,
  `lok_sat_cost_interceptor`, `lok_sat_rate_interceptor`, `lok_sat_eta_interceptor`,
  `lok_sat_frame_interceptor`; active flag `lok_sat_active_interceptor`.
- Priority/usage: `lok_olc_w_interceptor`, `lok_olc_rate_interceptor`,
  `lok_olc_pct_interceptor`, `lok_olc_pie_frame_interceptor`.
- Effects: `lok_olc_start_satellite_interceptor`, `lok_olc_cancel_satellite_interceptor`,
  `lok_olc_complete_satellite_interceptor`, `lok_olc_gui_weight_change_interceptor`.
- Trigger: `lok_can_start_interceptor_satellite`.
- Completion notification: `lok_olc.6`, using the existing `lok_olc` namespace.
- Sprite: `GFX_lok_olc_pie_interceptor`; GUI/loc prefixes `lok_olc_sat_interceptor`,
  `lok_olc_w_interceptor`, `lok_olc_legend_interceptor`.

## Files changed for this task

- `common/script_constants/lok_olc_constants.txt`
- `common/modifier_definitions/lok_olc_modifier_definitions.txt`
- `common/dynamic_modifiers/lok_olc_dynamic_modifiers.txt`
- `common/scripted_effects/lok_olc_effects.txt`
- `common/scripted_effects/LOK_scripted_effects.txt` (defence calculation only)
- `common/scripted_triggers/lok_olc_triggers.txt`
- `common/on_actions/LOK_on_actions.txt` (space grants/control-change defence refresh)
- `common/scripted_guis/lok_olc_guis.txt`
- `interface/lok_olc.gui`
- `interface/lok_olc.gfx`
- `localisation/english/lok_olc_l_english.yml`
- `events/lok_olc_events.txt`
- `gfx/interface/olc/lok_olc_pie_interceptor.png` (new)
- `gfx/interface/olc/lok_olc_pie_colony.png`
- `gfx/interface/olc/lok_olc_pie_swatches.png`
- `modding_documentation/agent_memory/plans/olc-space-logistics/gen_pie_sprites.py`
- `tools/validate_interceptor_constellation.py` (new)
- `modding_documentation/agent_memory/CURRENT_STATUS.md`
- `modding_documentation/agent_memory/DECISIONS.md`
- `modding_documentation/agent_memory/plans/interceptor-constellation.md`

Concurrent unrelated edits, including other hunks in the shared on-action/effects files,
were preserved. Earlier OLC/WMD memory entries claiming the baseline was uncommitted
are stale: the checkout was clean before this proposal was created.

## Validation actually performed

- `python tools/validate_interceptor_constellation.py`: PASS. Executes the relevant
  numeric/flag subset of actual parsed effects with three-decimal arithmetic. Covers
  all tier costs, priorities 0/1/5/10, shared allocation totals, pause/resume, accrual,
  completion tolerance, tier cap, modifier stacking, control changes, cached refresh,
  AI activity guard, startup exclusions, GUI binding uniqueness, graphics and loc BOM.
  This intentionally does not emulate the full engine or colony simulation.
- `python -m py_compile tools/validate_interceptor_constellation.py modding_documentation/agent_memory/plans/olc-space-logistics/gen_pie_sprites.py`: PASS.
- `python modding_documentation/agent_memory/plans/olc-space-logistics/gen_pie_sprites.py`:
  regenerated and inspected the changed graphics; unchanged categories did not change.
- `python modding_documentation/agent_memory/plans/olc-space-logistics/preview_gui.py lok_olc_panel_window <scratch PNG>`:
  inspected the 900 x 665 schematic; grouped fourth row, colonies and legend fit.
  The schematic shows mutually exclusive status text boxes together, not engine rendering.
- `python modding_documentation/agent_memory/plans/olc-space-logistics/validate.py`:
  two baseline findings, no interceptor findings: old `experimental_rockets_tree` in
  `interface/countrytechtreeview.gui` and the commented-out `lok_olc_reason_full` binding.
  Verified both in `git show HEAD:<path>`; did not remove unrelated content.
- `python tools/validate_startup.py --game <installed HOI4 directory>`:
  blocked by existing `('foreign capital', 'KRO', '1044')`, also recorded in prior memory.
- `loc_analyzer.py` current `main()` via import: 2279 missing / 8042 potentially unused
  keys repository-wide. Only its report destination was redirected to scratch; the
  tracked diagnostic was untouched. OLC validator confirms new required keys resolve.
- `git diff --check`, `git diff --stat`, `git diff`: reviewed; no patch whitespace errors.
  UTF-8 BOM/header and existing CRLF script/localisation line endings preserved.

## Remaining validation

No game was launched and no CWTools diagnostics were run. Start a fresh campaign,
verify an ordinary country, a colony owner and PLR/HAR/KAR; open the Space Program;
complete and pause interceptor tiers; capture a state; fire salvos at several defence
levels; inspect chart colours, tooltips, factory draws and fresh engine logs.
