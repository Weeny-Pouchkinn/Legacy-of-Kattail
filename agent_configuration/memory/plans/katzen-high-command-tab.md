# Katzen High Command tab: implementation and validation

Date: 2026-11-29. Revision 2: expandable array-backed roster; no legend.
User approved revision 2. Implemented 2026-11-29; static/regression validation
completed initially. User engine test found an empty roster; correction and
post-fix verification status are recorded at the end of this file.
Inspected checkout: `new-muno-xenon` (the root instructions name
`Legacy-of-Kattail-Main`; use this checkout's actual implementation).

## Intended behaviour

Replace the decision-category roster with a standalone, movable Katzen High
Command panel, following the Space Program interface. Keep all 11 original
members in the roster, including dead, retired, imprisoned and missing members.
There is no 11-member limit: additional registered members extend the list.
Existing recruitment, release, imprisonment and execution events remain the
gameplay interface; the new panel is an overview.

Use one shared country-scope eligibility trigger for the category, toggle and
panel: `katzen_high_command_decision_active` set, and `nation_content_ended`
absent. Do not substitute a fixed country list or add a space-research gate.
These are the category's exact current conditions
(`common/decisions/categories/lok_general_decision_categories.txt:81-89`).
Startup currently grants the flag to Herzlands warlords, FST, FSR and DOM
(`common/on_actions/LOK_on_actions.txt:4451-4465`); the flag remains authoritative.

The current category contains its roster in localisation and has no directly
defined decisions found by the repository-wide category-ID search. Proposed
implementation hides that empty roster category once the new overview replaces
it, retains its human-authored text, and reuses its eligibility through the shared
trigger. Do not remove the category definition or change fate-event options.

## Layout and grouping

- Retain the existing 900 x 630 Space Program window size, centred and movable,
  with title and close/ESC controls. The roster extends vertically inside it;
  extension does not require a larger window or a manually resized GUI.
- Fixed header summary: registered members, surviving members, and living members
  currently in the player's country. Derive all counts from the registry/dossiers;
  neither the total nor the denominator is hardcoded to 11.
- One three-column, vertically scrolling dynamic grid below the fixed header.
  One reusable `lok_khc_member_entry` container is instantiated once per array
  element. No manually placed row groups and no special last-row slot.
- No legend, legend cell, explanatory footer, or reserved empty dossier.
  Incomplete final rows simply end after the last actual member.
- Proposed content area: x=18, y=86, width=864, height=526. Reserve 18 pixels on
  the right for the native vertical scrollbar. Card width 274, column step 282;
  card height 140, row step 150. This fits three full rows and part of the next,
  visibly indicating overflow with the initial roster. Portraits remain 78 x 105;
  allow two lines for long names and country names.
- The viewport clips its content. Mouse wheel and draggable scrollbar move only
  roster entries. Title, summary and close button remain stationary. Scrollbar
  hides or disables when content fits. Grid content height follows the number of
  entries and row step; never cap it at four rows or eleven entries.
- Retain the scroll position during status/portrait refresh; clamp only if list
  shrinkage invalidates the previous offset. Append newly registered members
  without moving the existing dossiers. Reopening may restore the previous offset.
- Every entry is a `containerWindowType` group. Its portrait subgroup owns the
  face, frame, prison bars, grayscale layer and question mark; its text subgroup
  owns name, responsibility, location and status. Moving the entry moves all its
  children. Only the grid positions entries; there are no per-member coordinates.
- Stable registry order; fate changes do not reorder cards. Text accompanies
  status colours, and cards remain individually readable without a legend.
- Screen-edge toggle remains x=-52, y=-378, `lower_right`, size 50 x 50, with
  the supplied 46 x 46 icon at x=2,y=2. Space Program stays x=-52,y=-326.
  Eligibility is independent; neither icon moves with the overview window.
- Opening one overview closes the other. Losing eligibility hides the open panel.

Verified array-to-entry pattern:
`common/scripted_guis/lok_olc_guis.txt:44-54` binds `lok_colony_upgrades` to
`lok_olc_upgrade_entry`; `interface/lok_olc.gui:916-924,1255-1258` defines the
matching grid and entry. That example has explicit slot limits, so copying its
five-slot limit would not establish an expandable roster.

Local engine reference:
`agent_configuration/references/vanilla_folders/vanilla_common/scripted_guis/_documentation.md:78-105`
documents array-driven entries, value/index bindings, entry containers and refresh.
`agent_configuration/references/vanilla_folders/vanilla_interface/countrypoliticsview.gui:1182-1205`
provides the clipped scroll container with `verticalScrollbar`, wheel scrolling
and a child grid. Exact dynamic-grid content sizing and scroll-position retention
remain engine-validation items, not features proven by the concept image.

## Roster

Names must use the existing character/localisation data, including dynamic
renaming where available. Responsibilities below come directly from the current
category description, not inferred current appointments.

| Character ID | Existing name | Responsibility | Starting country scope |
| --- | --- | --- | --- |
| AUR_Pawtton | Meorge Pawtton | Ground Troops | AUR |
| AUR_Meorwin | Meorwin Rommeowl | Armor | AUR |
| NAV_Koko_Von_Beumien | Koko Von Beumien | Submarine Forces | NAV |
| NAV_Kimitz | Kimitz Fischer | Grand Admiral | NAV |
| CLE_Itch | Itch Cheumienbeumien | Police | CLE |
| FRA_Hell | Hell Schmeodt | Anomalous Research | FRA |
| CAT_Rex | Rex Meöwller | Head Economist | CAT |
| FSR_Stefan_Katzauffe | Stefan Katzauffe | Colonial Integration | FSR |
| OST_Katzhaum | Katzhaum Meowstein | Infrastructure | OST |
| KTW_Douclaw | Douclaw MacCathur | Generalissimo | KTW |
| FOD_Loris | Loris von Kattensbach | Head Governor | FOD |

The illustrative image uses an ASCII spelling for Rex's surname; it is not a
localisation change. Actual GUI labels must preserve the source spelling above.

Sources: `localisation/english/LOK_decisions_l_english.yml:38`,
`localisation/english/characters_l_english.yml`, and startup registration/global
character targets in `common/on_actions/LOK_on_actions.txt:4467-4545`.
All 11 large portrait sprites resolve to existing 156 x 210 TGA files in
`gfx/leaders/large_portraits/`, registered in `interface/lok_leader_portraits.gfx`.

## Status and location

| Condition | Visible status | Portrait | Location text |
| --- | --- | --- | --- |
| Confirmed `leader_is_dead` | Dead | Original portrait with shared native red X | Last known: recorded country, or Unknown Location |
| Living member without a valid known location | Missing | Original portrait, dimmed, with question mark | Unknown Location |
| Located member with `leader_is_jailed` | In prison | Colour portrait with native prison bars | Current country of custody |
| Located member with `leader_is_retired` | Retired | Colour portrait | Current known country |
| Located member awaiting fate event | Awaiting decision | Colour portrait | Current country of custody |
| Otherwise located and alive | Free | Colour portrait | Current country |

Proposed precedence: confirmed death stays Dead even when its last location is
unknown. Missing is a living/unknown-fate fallback and must not erase a confirmed
death. Missing takes precedence over stale prison/retirement flags if location
has actually become unknown. Pending-fate flags describe custody, not freedom.

Location is country-level: current script supplies `character.owner`, not a
physical province or prison. Do not invent a capital/state as an exact location.
Use current country/cosmetic names, rather than the original country tag's name.
Do not assume a real country with no states makes every character missing;
exile and nationality are separate from a known escape into a placeholder tag.

Treat owner `ZZZ` as unknown for these dossiers: it is explicitly registered as
No Owner (Unused States), and Loris is moved there when escaping defeat
(`common/country_tags/00_countries.txt:244`,
`common/on_actions/LOK_on_actions.txt:6649-6654`,
`events/ACR_events.txt:218-219`). Never expose ZZZ as a meaningful location.
Missing/invalid character targets must also yield the complete Missing / Unknown
Location fallback without blank text or engine-error strings. Preserve the
member's static identity and portrait even when the live character is unavailable.

The current `GetLeaderStatus` supplies Free, Jailed, Retired and Dead, but has no
missing-location or pending-fate branch
(`common/scripted_localisation/LOK_scripted_localisation.txt:307-329`). Extend
the new panel's status handling without casually changing unrelated users.

## Assets

- Toggle source supplied by user:
  `C:\Users\elowi\Documents\Modding\Hearts of Iron IV\Legacy of Kattail\high command.dds`
  (verified 46 x 46). Proposed in-mod destination:
  `gfx/interface/khc/high_command.dds`; preserve its bytes/format.
- Native prison-bar asset found in the installed game:
  `gfx/interface/captured_general_bars.dds` (80 x 105), sprite
  `GFX_captured_general_bars`, defined in installed
  `interface/unitleaderwindow.gfx:657-660` and used by `captured_overlay` in
  `interface/unitleaderwindow.gui:732-736`. It matches the requested captured
  officer treatment. Its exact DLC origin/ownership gate has not been established;
  do not claim verified newest-DLC provenance. Reuse the native sprite and verify
  availability in the intended game configuration.
- Dead portraits use the original portrait with shared native `GFX_red_cross_small`
  (13 x 13, scale 5) inside the portrait group. No extra portrait sprite or texture.
  This supersedes the initial grayscale request, per the user's latest instruction.
- Use an independent question-mark overlay within the portrait group. Keep the
  existing face visible. Overlay icons must not intercept member tooltips.
- The generated mockup is an illustration, not an importable GUI, texture sheet
  or exact rendering of native asset bytes. The production buttons are anchored
  to the screen edge, not parented to the panel as a concept image might suggest.

## Data and update strategy

### One authoring registry, one reusable GUI entry

Use `global.lok_khc_members` as the canonical ordered array of stable numeric
**dossier IDs**, initially containing the existing 11 members. Each member has
one registry definition supplying a stable key/ID, character token, existing
name key, portrait sprite, responsibility key, and display order. Existing
character portrait/name data should be resolved by the registration tooling
where unambiguous; responsibility still needs an explicit definition.

Recommended authoring source: `agent_tools/data/katzen_high_command_members.json`.
A narrow deterministic `agent_tools/generate_khc_registry.py` helper expands this data
into native registration and scripted-localisation/property lookup bindings.
The registry is author input, not an unsupported custom engine database. It does
not contain hand-authored replacements for the original character definitions.
Generated bindings stay separate from handwritten gameplay/GUI files and support
`--check` / dry-run before writing. Validate uniqueness and referenced characters,
localisation and sprites before generating any output.

Adding a future member means adding **one registry record** and refreshing the
bindings. The generated startup registration populates the array, the generic
entry appears automatically, and totals update without changing the GUI, adding
coordinates or changing row limits. The generation step is explicit: assigning
`katzen_high_command_member` alone cannot supply an arbitrary new role/portrait
mapping. A registered character introduced during a campaign uses the same
idempotent registration effect at its creation/recruitment event; no polling scan.

This is an array of IDs referencing persistent dossier data, not an assumed array
of arbitrary string/object records. The generic dynamic list consumes the numeric
ID through the documented `value`/`index` bindings, without an unverified character
`change_scope` dependency. Generated mappings provide name/portrait/role for that
ID; mutable dossier fields record current owner, last known owner and confirmed
fate. A bounded player-local view array copied on opening is an acceptable fallback
if this engine cannot directly bind a global array. It must remain a view of the
canonical roster, never a separate manually maintained membership list.

### Registration and persistence

- Registration adds the dossier ID only if absent; repeated startup/event calls
  must not duplicate cards or inflate counts. New metadata IDs are stable and
  independent of the member's original tag or current country.
- Set the existing `katzen_high_command_member` character flag through registration
  so the capture/fate system and overview agree on membership. Do not maintain a
  second hardcoded eleven-member count or a second registration list.
- Do not remove a dossier when the member dies, retires, changes country or becomes
  missing. Preserve identity, portrait, confirmed death and last known location
  outside the live character scope, recording before retirement/destruction.
- Track the live per-member character target while available. A missing or invalid
  target falls back to its dossier, not disappearance of the grid entry. Confirmed
  death remains Dead; otherwise unresolved current location produces Missing /
  Unknown Location and the question mark.
- Never use the transient `lok_hc_member_being_dealt_with` target as the identity
  of every card: it identifies only the current fate event.
- Compute total from canonical membership, and aggregate surviving/in-country
  counts over that same bounded set. Fate changes update fields, not membership.
- Initial ordering follows the current 11-member description. New members append
  in registry order by default; explicit reordering is a data change, not a GUI edit.

Relevant transitions to hook and test:

- Startup registration and later capture/nationality transfer:
  `common/on_actions/LOK_on_actions.txt:4449-4545,6644-6678`.
- Recruit, retire, jail and execute options, including AUR's execution option:
  `events/LOK_events.txt:301-456`. Capture the last location before `retire = yes`.
- Loris's two escape paths listed above.
- Itch's transfer to SIL: `events/LOK_journal_events.txt:675-678`.
- Character renaming in `common/national_focus/TAI.txt:271-272,387-388`.

Counts must match dossier facts: dynamic registered roster total; dead members excluded
from surviving and in-country living totals. Compare existing counters with the
roster before deciding whether to reuse them; do not silently change capture/fate
gameplay to make a summary look consistent. Missing with unknown fate does not
constitute confirmed death.

No new daily/weekly/monthly world pass. Iterate only the registered dossier array
for roster summaries and GUI updates; preserve facts at actual transitions.
Start without an unproven dirty-cache dependency. If caching is needed, test
updates caused by foreign countries while the player's panel remains open.

## Proposed files and identifiers

No `lok_khc_` or `GFX_lok_khc` tracked references existed in the inspected checkout.
Preserve all existing character IDs, category ID, fate namespace and flags.

| File | Proposed responsibility |
| --- | --- |
| `interface/lok_khc.gui` | Toggle, fixed header, scroll viewport/grid and one grouped member-entry template |
| `interface/lok_khc.gfx` | Supplied toggle sprite; death cross is inherited |
| `agent_tools/templates/lok_khc.gui.in` | Handwritten grouped GUI source; generated content extent comes from registry rows |
| `common/scripted_guis/lok_khc_guis.txt` | Player-context visibility, toggle/close, per-card properties/triggers |
| `common/scripted_triggers/lok_khc_triggers.txt` | Shared `lok_khc_is_eligible` trigger |
| `common/scripted_localisation/lok_khc_scripted_loc.txt` | Scoped names, locations, status fallbacks |
| `localisation/english/lok_khc_l_english.yml` | Minimal interface labels; UTF-8 BOM and untouched header rules |
| `gfx/interface/khc/` | Supplied icon and only necessary new assets |
| `agent_tools/data/katzen_high_command_members.json` | Single authoring registry for all dossier metadata |
| `agent_tools/generate_khc_registry.py` | Deterministic validation/generation of native registration and lookup bindings |
| `common/scripted_effects/lok_khc_effects.txt` | Idempotent registration, persistent dossier updates and bounded summaries |
| `common/scripted_effects/lok_khc_registry_generated.txt` | Registry-generated startup bindings, separate from handwritten effects |
| Existing category, OLC GUI logic, fate/startup/transfer files above | Shared eligibility, mutually exclusive overview opening, durable death/location capture |

Candidate new IDs: `lok_khc_toggle`, `lok_khc_panel`,
`lok_khc_toggle_window`, `lok_khc_panel_window`, `lok_khc_panel_open`,
`lok_khc_is_eligible`, `GFX_lok_khc_toggle`, `GFX_lok_khc_missing`,
`lok_khc_member_list`, `lok_khc_member_entry`, `global.lok_khc_members`,
`lok_khc_register_member`. These are proposed, not implemented.
Repeat the collision search at implementation time. Player-visible functional
labels follow the requested terms and existing names; no new narrative lore.

## Milestones

- [x] Inspect category, eligibility initialization, full roster, portraits, fate
  events, Space Program grouping/anchors and native prison overlay.
- [x] Produce the original visual proposal with all 11 members/status examples.
- [x] Supersede the fixed-grid proposal with this scrollable array-backed design
  and a revised mockup without any legend.
- [x] Implement and validate the single metadata registry, generation helper and
  idempotent startup/runtime registration; then bind one reusable entry template.
- [x] Implement the grouped interface, shared eligibility and persistence hooks.
- [x] Validate every reference, localisation BOM/duplicates, grouped coordinates,
  transitions, counts, sprites and narrow repository checks.
- [ ] In game: test eligible/ineligible countries and `nation_content_ended`,
  independent space eligibility, both overview toggles/ESC, UI scales, all fate
  options, both Loris escapes, Itch's transfer, dead persistence, target fallback,
  current cosmetic names, and foreign changes while the overview remains open.
- [ ] Verify automatic growth with 0, 1, 11, 12, 13 and 30 registered entries;
  three-column wrapping, final-row reachability, mouse wheel/scrollbar, clipping,
  stationary header, duplicate registration, preserved scrolling during refresh,
  and membership additions after startup. Temporary synthetic fixtures must not
  ship as real High Command characters.

## Validation performed for this proposal

Repository-wide tracked identifier/reference searches; direct source reads;
all 11 large portrait textures opened and dimensions checked; supplied icon and
native overlay decoded and visually inspected in a reference sheet; visual
mockup inspected. `rg` unavailable: used `git grep` and Python file inspection.
No HOI4 script was changed, localisation generated, or game launched.
`git diff --check` passed; `git diff --stat` and `git diff` reviewed. The new
untracked plan was also reviewed with `git diff --no-index -- NUL <plan>` and
its `--check` / `--stat` variants: no whitespace errors. Diff exit status 1
means a new file differs from NUL. Pre-existing interceptor notes/proposal and
an independently appearing OLC `__pycache__` directory were left untouched.
No gameplay files changed; implementation and engine validation remain pending.


### Revision 2 verification

Re-read the active proposal/status and current colony-upgrade GUI/list code;
inspected local scripted-GUI documentation and vanilla clipped scroll-container
examples. Revision changes only this plan and its existing CURRENT_STATUS entry.
The fixed-grid mockup/proposal is superseded; all fates in the new image remain
illustrative. No generator, runtime registry, GUI or gameplay code implemented.

Revision 2 checks: `git diff --check` passed (only an unrelated Git line-ending
warning); `git diff --stat` and the status-file diff reviewed. The full new plan
was reviewed using `git diff --no-index -- NUL <plan>` and its `--check` / `--stat`
variants; no whitespace errors. Repository-wide tracked searches found no runtime
collisions for the proposed array/list/entry/registration IDs. Concurrent working
tree changes were not modified or validated as part of this proposal.


## Implemented result (2026-11-29)

The preceding proposal records the design rationale; this section describes the
actual patch and supersedes proposal-only status text above.

- One native dynamic grid bound directly to `global.lok_khc_members`, using a
  numeric `lok_khc_member_id` and one grouped `lok_khc_member_entry` template.
  Three columns, no vertical slot cap or legend. Native clipped scroll container,
  fixed header, wheel/scrollbar support; 274 x 140 cards in 282 x 150 slots.
- Single authoring registry and dry-run/write/check generator. Portrait/name
  metadata is inferred from actual character definitions unless overridden.
  Stable dossier IDs, guarded registration and legacy counters replace the old
  hardcoded startup list/count. Existing per-character named targets retained.
- Generated per-ID bindings use documented numeric-list and scripted-localisation
  patterns, also present in the project's TAI noble-house GUI. Sync/count bindings
  are generated bounded membership checks, not runtime world scans.
- Live character name/country/status, persistent confirmed-death flags and
  last-known country targets; no lost card on missing target. Invalid owner scope
  and ZZZ owner both resolve to Missing / Unknown Location. Death overrides missing.
- Native captured-general prison bars; dead members retain their original portrait
  under one shared native red-X overlay. The supplied DDS
  icon is copied byte-identically (SHA-256
  `540104cdb80390b3d46260689109d5bdcc697051a20135addebbd3bcfe5ea724`).
- Screen toggle above Space Program, exact existing eligibility, mutual overview
  closing, and mouse-transparent portrait overlays. Empty old category is hidden
  using `visible_when_empty = no`, retaining its definition and authored text.
- Relevant fate/transfer effects notify only the bounded subscribed-viewer array.
  Captures record nationality changes; fate resolution refreshes open panels;
  both execution options snapshot death before retirement. All **three** Loris
  escape paths (two in on-actions, one in ACR events) and Itch's SIL transfer are
  connected. Bookkeeping in player-visible event options is hidden.
- No daily/weekly/monthly on-action, descriptor change, map edit or character-
  localisation rewrite. Pre-existing working-tree changes were preserved.

Authoring and effect contracts: `common/scripted_effects/lok_khc_effects.md`.
Add one registry object, preview/write/check the bindings, and start a new campaign
for an initial member. A later recruited character uses the generated registration
binding from their current owning country. Generated member assets/bindings need
no additional GUI coordinates or conditions written by hand.

### Actual verification

- `python -B agent_tools/generate_khc_registry.py --dry-run`: inspected planned outputs
  before the first write. `--write` generated them. Final `--check`: 11 members,
  zero differing outputs.
- `python -B agent_tools/test_khc.py`: 10 tests pass, interpreting actual native effect /
  trigger source with explicit scopes. Covers idempotence, late registration,
  0/1/11/12/13/30 dossiers, death after target loss, missing owners/targets, fate
  precedence, foreign transfers with another country's viewer, eligibility and
  duplicate subscriptions; also generated bytes, grayscale channels/alpha and
  array-driven uncapped layout. Latest follow-up expands the suite to 15 tests
  including native call contracts and registry-derived scroll extents.
- `python -m py_compile agent_tools/generate_khc_registry.py agent_tools/test_khc.py`: pass;
  bytecode output redirected to temporary storage.
- Independent parse/quote-aware brace checks on 15 relevant script/interface files
  passed. 31 unique new effect definitions, six unique new trigger definitions,
  71 unique High Command localisation keys. All initial characters' recruitment
  and name/portrait references verified. Native scrollbar and transparent-text
  examples verified from installed interface files. Six static GUI sprite paths
  resolve, including inherited dependencies; exact path case checked.
- Both new English localisation files retain UTF-8 BOM and `l_english:`. Existing
  localisation files were not edited. Ran the actual `loc_analyzer.py` interface
  with only diagnostic output redirected to temporary storage: 2279 missing and
  8042 potentially unused keys globally (same baseline counts); no missing KHC keys.
- `python -B agent_tools/validate_startup.py --game <installed game>` remains blocked by
  the documented, unrelated foreign KRO capital 1044. KRO/state source files were
  not edited. This is not a passing full-startup validation.
- No game launch or CWTools validation. Native global-array list binding, actual
  scroll sizing/retention, glyphs/wrapping, overlay rendering and the fresh-start
  gameplay paths still need the engine checks in the milestones above.

Final review: `git diff --check` passes for tracked changes; every new text file
also passes the no-index whitespace check. Full task changes in shared files were
reviewed against a captured pre-task baseline, preserving concurrent work and each
file's original BOM/newline family. New/generated sources and the file manifest
were reviewed. Top/bottom geometry schematics were inspected from the production
layout dimensions: the last row is reachable with the header fixed. These are
schematics, not an engine rendering or proof of native scrollbar behaviour.

### Exact current task file list

- `common/decisions/categories/lok_general_decision_categories.txt`
- `common/on_actions/LOK_on_actions.txt`
- `common/scripted_guis/lok_olc_guis.txt`
- `events/ACR_events.txt`
- `events/LOK_events.txt`
- `events/LOK_journal_events.txt`
- `common/scripted_effects/lok_khc_effects.md`
- `common/scripted_effects/lok_khc_effects.txt`
- `common/scripted_effects/lok_khc_registry_generated.txt`
- `common/scripted_guis/lok_khc_guis.txt`
- `common/scripted_localisation/lok_khc_registry_generated.txt`
- `common/scripted_localisation/lok_khc_scripted_loc.txt`
- `common/scripted_triggers/lok_khc_registry_generated.txt`
- `common/scripted_triggers/lok_khc_triggers.txt`
- `gfx/interface/khc/high_command.dds`
- `interface/lok_khc.gfx`
- `interface/lok_khc.gui`
- `localisation/english/lok_khc_l_english.yml`
- `localisation/english/lok_khc_registry_generated_l_english.yml`
- `agent_tools/data/katzen_high_command_members.json`
- `agent_tools/generate_khc_registry.py`
- `agent_tools/templates/lok_khc.gui.in`
- `agent_tools/test_khc.py`
- `agent_configuration/memory/CURRENT_STATUS.md`
- `agent_configuration/memory/DECISIONS.md`
- `agent_configuration/memory/plans/katzen-high-command-tab.md`


## Engine-reported empty roster: correction (2026-11-29)

The user exercised the GUI in game and supplied a screenshot with 0 members.
Fresh installed-game error.log reports:

- 16:09:43: Invalid effect 'ID' in `common/scripted_effects/lok_khc_effects.txt`
  line 17, with the same parser failure propagated through the generated bindings.
- 16:10:11: `common/on_actions/LOK_on_actions.txt:4494` initializer Invalid Scope,
  provided None. Startup's root effect block does not provide a country scope.
- 16:12:22: Invalid index to remove in close-panel `remove_from_array`.

Thus the earlier static/interpreted success did not prove native script loading;
its parameter expansion and permissive missing-value removal masked these errors.
The earlier completion entry is superseded by this engine observation.

Corrections: generated registration assigns `lok_khc_dossier_id` numerically and
calls ordinary effects with `= yes`. Generic registration reads that variable.
Native `meta_effect` constructs the location target/death flag, without assuming
custom-effect argument blocks or `$ID$` macros. The initializer now runs inside an
explicit ZZZ scope. Close-panel removal is guarded by membership.

Tests now reject effect argument blocks, null scripted-effect scopes and missing
array removals; native meta expansion preserves repeated `if` statements rather
than collapsing them into a dictionary. 13 tests pass. The generator regenerates
only its effects binding file for this change; existing portraits, localisation,
GUI layout, IDs and metadata remain unchanged.

The user was asked to restart HOI4 and open the roster in a fresh eligible
campaign. No corrected-build engine result is available yet. In particular,
populated-list binding, scrolling, overlays and fate transitions still require
that retest. Historical startup/parser failures in other systems are out of scope.

Changed for this correction (existing implementation paths):

- `common/scripted_effects/lok_khc_effects.txt`
- `common/scripted_effects/lok_khc_registry_generated.txt`
- `common/on_actions/LOK_on_actions.txt` (only explicit ZZZ wrapper)
- `agent_tools/generate_khc_registry.py`
- `agent_tools/test_khc.py`
- `common/scripted_effects/lok_khc_effects.md`
- `agent_configuration/memory/CURRENT_STATUS.md`
- `agent_configuration/memory/plans/katzen-high-command-tab.md`


## Confirmed roster, scrollbar correction and revised death treatment

The user replied that the restarted roster works but has no scrollbar. The fresh
engine error log had no KHC entries, confirming the original parser/scope/removal
faults were absent in that run. This confirms roster loading, not all fate paths.

The grid's old `height = 100%%` declared only the 526-pixel viewport's height.
The follow-up GUI template declares the complete row extent: ceiling(member
metadata count / columns) times row step. Both dimensions come from the template,
so adding members and regenerating grows the scroll region without manual size
edits. Current 11 entries reserve 600 pixels; 13 reserve 750; 30 reserve 1500.
Native `autohide_scrollbars = no` keeps its scrollbar visible. Header remains
outside the viewport. Local native equipmentdesignerview.gui:1158-1181 provides
the explicit child-grid extent pattern; actual scrolling awaits the user's retest.

The user then explicitly requested **no separate dead portrait GFX**, replacing
grayscale with a red cross. Original sprite selection is now identical for living
and dead members. A single mouse-transparent `lok_khc_dead_overlay` reuses native
`GFX_red_cross_small` (13 x 13, scale 5), controlled by the existing death predicate.
Removed `interface/lok_khc_portraits_generated.gfx` and
`gfx/interface/khc/portraits/dead_1.png` through `dead_11.png` after verifying exact
old-generator bytes and backing them up outside the repository. Original portrait
art is unchanged. The generator no longer writes portrait images or GFX aliases.

Latest validation: 15 native-subset/registry regressions pass; original-portrait
lookup and shared cross reuse, no grayscale assets, scalar effect calls, explicit
startup scope, guarded close, registry-derived overflow and reachable final-row
bounds are checked. Generator --check and Python compilation pass. New engine
scroll/cross validation remains pending; the user has been asked to restart and
verify the full final row using wheel/drag. Do not report that as passed yet.


## Final follow-up result

The user confirmed **Scrolling works** after the content-height update. Combined
with the previous confirmation, roster population and native scrolling to the
final row are now exercised in the user's game. Fresh error.log has zero entries
matching lok_khc / high_command / red_cross_small. No separate death/prison/missing
rendering test or scroll-retention-during-live-update test was reported.

`python -B agent_tools/test_khc.py`: 15 pass. `python -B agent_tools/generate_khc_registry.py
--check`: 11 members, zero differing outputs. `python -m py_compile
 agent_tools/generate_khc_registry.py agent_tools/test_khc.py`: pass, temporary bytecode output.
Native sources/generated GUI parse, shared sprite registration, unchanged English
BOM/headers and absence of all per-member dead-sprite runtime references verified.
Scoped `git diff --check` and new template/generated-GUI no-index checks pass;
full-tree check still finds unrelated existing trailing whitespace in
common/scripted_triggers/lok_species_trait_scripted_triggers.txt:28. This task's
diff was reviewed separately against its captured baseline; concurrent work retained.

Further paths changed in the scrollbar/death follow-up:

- `agent_tools/templates/lok_khc.gui.in` (new source template)
- `interface/lok_khc.gui` (now generated, full content extent and shared red X)
- `common/scripted_guis/lok_khc_guis.txt` (shared death-overlay visibility)
- `common/scripted_localisation/lok_khc_registry_generated.txt` (original sprite for every fate)
- `agent_tools/generate_khc_registry.py` (generated layout, no image/GFX generation)
- `agent_tools/test_khc.py` (scroll extent/native contracts/original-portrait reuse)
- `common/scripted_effects/lok_khc_effects.md` (updated authoring/effect contracts)
- `agent_configuration/memory/DECISIONS.md`
- `agent_configuration/memory/CURRENT_STATUS.md`
- `agent_configuration/memory/plans/katzen-high-command-tab.md`

Retired generated files: `interface/lok_khc_portraits_generated.gfx` and all eleven
`gfx/interface/khc/portraits/dead_<id>.png` files (IDs 1 through 11). These no longer
exist or have active references. Existing IDs/character targets/death flags retained;
new shared element ID: `lok_khc_dead_overlay`, native sprite: `GFX_red_cross_small`.
