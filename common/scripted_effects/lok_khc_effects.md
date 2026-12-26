# Katzen High Command dossiers

The player-context overview uses `global.lok_khc_members`, an ordered array of
stable numeric dossier IDs. One grouped `lok_khc_member_entry` is repeated in a
three-column grid inside a native clipped scroll container. There is no vertical
slot limit, manually placed roster row, legend or fixed eleven-member denominator.
The header is outside the viewport. The grid declares its full registry-derived
content height so the parent can expose overflow; the native scrollbar is always
visible. Scroll behaviour/retention still require an engine check; Python tests
do not emulate UI rendering.

## Adding a member

1. Define/recruit the real character and their existing name and portrait normally.
2. Add one object to `agent_tools/data/katzen_high_command_members.json`. Required fields:
   unique positive `id`, `character` token, starting `country` tag, `role` text and
   boolean `initial`. List order controls display order. IDs must not be reused
   for another person. Optional `name_key` and `portrait` override inference from
   the character definition; they must reference existing localisation/sprites.
3. Run `python -B agent_tools/generate_khc_registry.py --dry-run`, then `--write`, then
   `--check`. The helper validates every record before writing; handwritten
   character/gameplay files are never generation targets. Inspect its diff.
4. Run `python -B agent_tools/test_khc.py`. Start a fresh game to test initial members.

`initial: true` registers the character in the existing post-recruitment startup
block. Ensure their country history actually recruits them at startup.
`initial: false` reserves their data and generated bindings without adding a card.
In their creation event, recruit the character first, then call the generated
`lok_khc_register_<id> = yes` from their **current owning country's scope**.
Repeated calls do not duplicate membership or increase the counters twice.
Keep registration inside `hidden_effect` when called from a player-visible option.
Merely assigning the membership flag cannot provide a new responsibility/portrait
binding: add the registry record and refresh generated outputs as described.

## Effects and scope contracts

| Effect | Scope and inputs | Outputs / side effects |
| --- | --- | --- |
| `lok_khc_register_initial_members` | Explicit startup `ZZZ` country scope, after recruitment | Calls registry-generated country/member registration bindings in list order |
| `lok_khc_register_<id>` | Country currently owning that recruited character | Saves its original named global character target, registers dossier and notifies open panels |
| `lok_khc_register_member = yes` | Character; generated binding has set `lok_khc_dossier_id` | Sets `katzen_high_command_member`, `lok_khc_dossier_id`; appends ID once; updates legacy living counters once; snapshots location/death |
| `lok_khc_remember_member = yes` | Registered character; reads `lok_khc_dossier_id` | Checks `owner = { exists = yes }` before entering owner scope (`country_exists = OWNER` does not resolve in character scope); saves non-ZZZ owner as `lok_khc_location_<id>` global country target; records `lok_khc_dead_<id>` even when no owner remains; never clears confirmed death |
| `lok_khc_record_current_member` | Registered character | Calls the guarded snapshot effect; its native `meta_effect` constructs the per-ID target/flag names; no-op when ID absent |
| `lok_khc_sync_roster` | Any context | Syncs only registered, available named character targets; does not remove dossiers |
| `lok_khc_recount` | Viewer country | Sets `lok_khc_total`, `lok_khc_surviving`, `lok_khc_here`; uses a local `lok_khc_viewer` target rather than assuming event ROOT is this viewer |
| `lok_khc_notify` | Any context, after a relevant change | Syncs the bounded roster; recounts eligible open countries in `global.lok_khc_viewers`; no world scan or scheduled pulse |
| `lok_khc_open_panel` | Eligible player country | Closes Space Program, syncs/recounts and subscribes viewer once, opens overview |
| `lok_khc_close_panel` | Country | Closes overview and removes its subscription; retains dossier list |

On a new nationality/status path, call `lok_khc_record_current_member` from the
character after the change and `lok_khc_notify` from the enclosing event. For a
known escape into ZZZ, snapshot **before** the transfer so the last meaningful
country remains available; current location is nevertheless Unknown Location.
For execution, set `leader_is_dead` and snapshot **before** `retire = yes`, then
notify after fate resolution. These bookkeeping calls belong in `hidden_effect`
inside player-visible options. See the existing high-command fate event hooks.

No recurring on-action was added. Membership flags and original named character
targets remain compatible with the existing capture/fate logic. The original
global/country living counters remain for that logic; header counts are derived
from dossiers. Unknown fate counts as surviving until death is confirmed.

## Presentation and persistence

Both toggle and panel use `lok_khc_is_eligible`: the country is a Herzlands nation
(`is_herzlands_warlord`, including releasable Herzlands tags) OR currently owns at
least one living character flagged `katzen_high_command_member`. Jailed/retired
members still qualify while present. Dead members alone do not. This checks live
characters, not potentially stale counters or the old startup eligibility flag;
`nation_content_ended` no longer overrides either condition (user request,
2026-12-05). The original category uses the same trigger and is hidden while empty.
The custom icon is the user's original 46 x 46 DDS; it sits
above Space Program at the screen edge, independently of the movable panel.

Names/current countries read the live named targets. Missing targets, missing
owner scopes and ZZZ owners produce Missing / Unknown Location and a question
mark. A known death overrides missing location. Death and last-known country are
stored separately, so a lost/retired character target does not erase the dossier.
The new interface does not use the transient shared fate-event target for identity.

Prison bars reuse installed native `GFX_captured_general_bars` (80 x 105).
Dead members reuse the **same original portrait sprite**, with inherited native
`GFX_red_cross_small` overlaid once through the shared entry template. The native
13 x 13 red X is displayed at scale 5 (65 x 65) over the portrait at x=7,y=20.
No per-member dead texture, alternate portrait sprite or grayscale generation is
needed. The original portrait lookup does not branch on death. Death/last-known
location persistence and the visible Dead status still use the same dossier flags.

Edit GUI layout in `agent_tools/templates/LOK_ui_khc.gui.in`, then regenerate. The helper
reads column count and row step from this source template and writes the marked
`interface/LOK_ui_khc.gui` with a content height covering every registered row. With
11 entries it is 600 pixels, exceeding the 526-pixel viewport; with 13/30 entries
it becomes 750/1500 pixels. All potential registry members are included in the
layout extent so later recruitment fits without rebuilding the UI definition.
The template remains handwritten; the generated interface must not be edited
independently. No arbitrary vertical slot cap is introduced.

The generator owns only its marked text outputs, including that generated GUI.
It checks output ownership before writing and supports non-writing preview and
staleness checks. Obsolete grayscale sprites and all eleven verified generated
portrait PNGs were removed after checking their exact generator-produced bytes
and backing them up. Original portraits and the supplied toggle icon are untouched.
English output uses UTF-8 BOM and `l_english:`. Roles are copied from the original
category description; existing character localisation is reused, not overwritten.

## Verification

`python -B agent_tools/test_khc.py` interprets the actual native effect/trigger subset
with explicit scopes and fails on unsupported operations. It covers idempotent
registration, late registration, empty and 1/11/12/13/30-member registries, death
after target loss, missing owners/targets, jail/retired/pending states, foreign
transfers while another country views the panel, eligibility and subscriptions.
It also verifies deterministic generated bytes, original-portrait reuse and the
single shared native cross, BOM/header, uncapped grouped entry and scroll extents
for 0/1/11/12/13/30 members. This is not CWTools or an engine test.


## Empty-roster engine failure and correction (2026-11-29)

The first in-game screenshot showed the panel with 0 / 0 / 0 and no cards.
The real `logs/error.log` at 16:09:43 rejected `ID` as an effect in the generic
and generated registration code. At 16:10:11 it rejected the initializer's null
on-startup scope; at 16:12:22 it reported an invalid array removal on close.
Earlier Python checks did not validate these engine contracts; their passing
result did not establish that the scripts could load or initialize in HOI4.

All custom-effect calls now use `= yes`. Generated member bindings assign a
normal numeric character variable before registration; only native `meta_effect`
performs token substitution for per-ID targets/flags. No `$ID$` substitution or
custom-effect argument block remains in runtime KHC effects. Startup explicitly
calls the initializer inside ZZZ. Closing checks membership before removal.

The native-subset test runner now rejects argument blocks and null scopes rather
than supplying its own parameter expansion. It also rejects removing absent array
values and preserves repeated effect keys during native meta expansion. Fifteen
regressions pass, including new tests reproducing the three logged faults.
The user confirmed the corrected roster loads in game; the fresh log contained no
KHC errors. They reported no scrollbar. The follow-up layout now exposes the full
registry-derived content extent and forces the native scrollbar visible. That
change and the later requested shared red cross await the next engine retest.


The user subsequently confirmed native scrolling works. The latest engine log has
no KHC entries. Registry population and basic scrolling are therefore confirmed;
death-overlay rendering, other fate combinations and refresh-position retention
are still not separately engine-tested. Fifteen regressions and generator --check
pass for the final source.

## Flag lok_khc_holds_member

Set on a country when a member registers or is captured, refreshed weekly for players in `on_weekly`. Interfaces use
`lok_khc_is_displayed`, which reads it, instead of searching the characters every frame.
