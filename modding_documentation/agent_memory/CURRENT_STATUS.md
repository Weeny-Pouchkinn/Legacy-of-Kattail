# Current status

Entries dated before 2026-12-01 are in CURRENT_STATUS_ARCHIVE.md (grep it by subsystem).

## Solar Constellation, 10 tiers, constellation modifiers - Claude Code (2026-12-06)

Fifth constellation `solar` (tan, `§L`; -5% factory_energy_consumption per tier, shared cost
curve, event lok_olc.10). All constellations go to tier 10 (per-tier values unchanged). Tiers are
unlocked by base constants plus new modifier `lok_<type>_sat_max_tier` on techs (Solar base 0:
solar_power_generation_tech +4, _tech_2 +3, _tech_3 +3; others base 10). New modifiers: per-type
efficiency/cost/max tier, all-constellation efficiency and cost, `lok_olc_factor`, `lok_olc_flat`
(free OLC, used before factory OLC), `lok_ott_cost_factor`; all OLC modifiers have vanilla-style
names and `_desc`. Solar construction techs -25% tier cost, output techs +10% efficiency. Tier costs
recompute every update, also mid-tier. Panel 900x756 with a Solar row, legend entry, pie wedge and
"Requires Research" state. Static checks: validate_interceptor_constellation.py (extended) PASS,
olc validate.py baseline only, check.py only the pre-existing lok_culture tooltip newline. Not run
in game; unverified: custom modifiers inside technology blocks. Plan: plans/solar-constellation.md.

## KUS focus tooltip crash fix - Claude Code (2026-12-06)

Four crashes (2026-12-05/06) shared one stack; crash data log gave LastScript KUS.txt in
`KUS_ensure_we_can_strike_back`. Its two `add_equipment_production` used `creator = ROOT`
(error.log: "ROOT - is not in the tag list"; ROOT only works in `create_ship`) and no
`version_name`. Now: variant `name = "Gegenschlag"` (placeholder) and production uses
`creator = "KUS"` + `version_name`. `tools/validate_playtest_repairs.py` updated to match.
check.py: only pre-existing failures (validate_kusnurk.py KUS_nuked_state marker, one tooltip
newline). Not run in game. Open: KUS.txt `KUS_proclaim_new_kusnurk` has an `else_if` with no
`if` (~line 4106), so its follow-up events never fire.

## Painter: technology icons and folder libraries - Claude Code (2026-12-06)

GFX maker has a Technology type (64x64, sprites GFX_<name>_medium in
interface/zz_lok_tech_icons.gfx, no batches). "Use it as the icon of an existing technology"
names the icon after the picked tech and replaces its old sprite elsewhere. Image libraries
are the folders of painter_data/focus_icon_library (New library / Open folder / Refresh in the
picker). 328 painter tests pass; hidden-window smoke run; not run in game.

## KUS idea icons and white culture map colours - Claude Code (2026-12-06)

common/ideas/lok_KUS_ideas.txt: 13 national spirits (KUS_linguistic_centralization through
KUS_curtailed_persona_inc, incl. KUS_radiation_treatment_infrastructure and
KUS_eyes_towards_roqualian_sphere) sat inside `industrial_concern`; moved into `country`
unchanged. LOK_culture_map_mode.txt: the "no culture -> grey" fallback is last again, after
cultures 104-113 (it was adding 0.5 grey to them); painter set_map_color fixed to insert before
it. Culture 71 Crumblumbian (ex-"Galletian") is stored as near-white #FFFDE6 since April, not
a save bug. 324 painter tests pass; check.py shows only pre-existing problems. Not run in game.

## Painter GFX maker: cast shadow, hue/tint, import fit, speed - Claude Code (2026-12-06)

Layers gained a cast shadow, hue shift and tint; new outlines default to 0.5/0.5; imported
images and flags shrink to fit the icon; Load setup lists only the current icon type. Redraws
are 4-30x faster (masked layers, shape drags, rescaling) and drags update continuously. 323
painter tests pass; hidden-window smoke run; not run in game. Details: painter MODLOG.

## Painter portrait maker, relative masks, aligned portrait sprites - Claude Code (2026-12-06)

GFX maker has a Portrait type (156x210, grey gradient default background, no batches). Generate
asks new pair or replace an existing definition, then opens the portrait pair window with the
image, a generated small portrait and credit "Elowiny Kitbash". Layer masks can follow the layer
(default) or stay fixed on the background. interface/lok_leader_portraits.gfx is now column
aligned (whitespace only, tokens identical) and the Save formatter skips it. 315 painter tests
pass; hidden-window smoke run on a fixture; not run in game. Details: painter MODLOG.

## Painter moved to painter_data; agent docs and launcher - Claude Code (2026-12-06)

All painter code/data now lives in legacy_of_kattail_painter/painter_data/ (imports: sys.path
ROOT/'legacy_of_kattail_painter/painter_data'). Agent docs: legacy_of_kattail_painter/agent_documentation/
(read README.md first). Launcher: legacy_of_kattail_painter/Legacy of Kattail Painter.lnk (rebuild with
painter_data/make_shortcut.py). 310 tests pass; window/taskbar icon not yet seen by the user.

## Agent tooling for cheaper sessions - Claude Code (2026-12-06)

New read-only tools: `tools/check.py` (one validation command over changed
files; new problems only, HEAD problems shown as pre-existing),
`tools/focus_info.py`, `tools/id_check.py`, `tools/focus_layout.py`. Pure Python,
no ripgrep (in Claude Code `rg` is only a shell shim). `country_overview.py` now
assigns trees by their country selector (Cat Kingdom tree in TAI.md, CAT.md
removed) and lists other content prefixes (`CKG_` under TAI). Story notes added
to KUS/AUR/TAI/TAK country docs (drafted from focus text; user to correct lore).
Guide: dead `~/projects`, chaosx and mtth-skill references replaced, cost and
requirement examples condensed. AGENTS.md: guide duplicates removed, tool
pointers added. Entries before 2026-12-01 moved to CURRENT_STATUS_ARCHIVE.md.

Validation: each tool run on real IDs/trees; check.py negative test (planted
brace, `>=`, LF, missing BOM, duplicate and missing loc keys: all caught, then
deleted). Pre-existing validator failures at the time: validate_kusnurk
(`KUS_nuked_state` marker missing), validate_interceptor_constellation
(unsupported trigger `has_variable`), validate_moon_map (post-export change to
provinces.bmp). Not touched.

## Country-load crash - source repaired; engine retest blocked (2026-12-05)

Three native crashes today (_095813, _095913, _100043) have identical stacks and
error.log lines 130-131 warning that coastal provinces 21519/21520 have no nudger
port positions and may crash. Both were added by the December 3 filler subdivision
in impassable Jublio state 1902 / region 413. The bitmap scan confirms they were
the only coastal land provinces without naval-base placements. Prior map-validator
success did not cover unbuilt ports and must not be treated as proof of safety.

Added naval_base and paired naval_base_spawn positions in map/buildings.txt at
1916/2335 and 2427/2335 (world X/Z), height 9.70, pointing to bitmap-verified
adjacent sea provinces 21514 and 21510. State ownership/impassability and physical
map assets were not changed. tools/validate_map.py now requires naval-base model
positions for ALL coastal land, including impassable states with no built port.

Negative control: new validator failed on precisely 21519 and 21520 before the
map fix; repaired map passes. Also passed 12 existing map helper tests, Python
compilation, installed-game startup validator and git diff --check. No fresh-game
claim: Windows game launch was rejected with "Computer Use was not approved to use
hoi4". Next concrete action: restart HOI4, start a country and inspect the new log;
confirm the missing-port warnings disappear and campaign initialization succeeds.
Full evidence, commands and scope: plans/country-load-crash-20261205.md.


## Katzenursk playtest repairs - source applied; addon installation pending (2026-12-03)

User authorized all 35 catalogue groups after the audit. Applied KUS submarine
prototype/compliance repairs, launcher-scoped nuclear threat, one-pass native
retirement, persistent occupation country pointer, database PM roles on actual
characters, real MEW garrison spawns, NEU/PAW state coring, war/treaty guards,
generic reward and stability scale. High Command owner guards preserve dossiers;
generator inputs preserve authored labels/layout and restore functional scrolling.
Missing sprites/icons, Loxian material paths, event DDS mip metadata and 44.1 kHz
attack sound repaired. KRO capital is owned highest-VP Magnitokronsk (1045).
Six impassable filler subdivisions add provinces 21516-21521 within the same state
1902/region 413 footprint; definitions/coasts/adjacency/stacks synchronized. Thirty-
eight river pixels corrected, recorded with before/after hashes in map_repairs.json.

All 35 outcomes, exact files/IDs, decisions and command results:
katzenursk_log_audit_20261203/FIXES.md and repair_status.json. Earlier audit remains
historical. V-01 empty-icon producer still unproven: actual missing PAW/UMR icons
supplied; only a fresh engine log can establish whether all 5082 entries disappear.

Installed Toolpack+ and TFR music are outside writable roots. Prepared 39 source/
GUI/descriptor fixes and ten audio conversions, review.patch/manifest.json under
the audit's addon_fixes directory. tools/apply_playtest_addon_fixes.py defaults to
preview; --apply is the local installation step. Application to temporary copies
passes (49 repairs), repeat is a no-op (49 already repaired), ten converted audio
rates verified, 48 original installed input hashes unchanged. Do not claim the
installed addons were patched. No speculative engine-AI/front-summary changes.

Validation passed: validate_playtest_repairs, validate_kusnurk, validate_ckg,
15 High Command tests, nine agendas tests, four counting tests, 12 map helper tests,
generator --check, validate_map (max ID 21521; 20932 assigned; 413 regions; no X),
validate_startup (129 modern/83 basic equipment contexts), Python compilation,
30 changed HOI4 block/brace checks, BOM/header/duplicates, git diff --check.
Global localisation heuristic still reports 2286 missing candidates/8053 unused;
not a localisation-clean claim. No game/CWTools run. Next concrete actions: apply
the external installer locally and verify affected paths with fresh game logs.
Latest ideology mapping preserved; earlier F-2 Dominion design remains deferred.

## Bare English localisation audit - report only (2026-12-03)

Scanned 4,221 script/UI files and 106 English localisation files on the current
new-muno-xenon dirty checkout. 482 distinct missing-key candidates at 502 references;
these include dormant content and are not 482 confirmed runtime exposures. Main
repairs: TAI new-monarchy title/reward and heir requirement, DRO journal names and
requirements, called AUR/CKG/journal event text, PAW/FRA names, custom UI hovers and
research-bonus labels. No gameplay or localisation was changed by this audit.

Complete source-linked findings, repair order, uncertainty and excluded cases:
bare_localisation_audit_20261203/{README.md,candidates.csv,evidence.json}.
Read-only rerunnable tool: tools/audit_bare_localisation.py. Milestones:
plans/bare-localisation-audit.md. Generated lookup branches, GUI templates, debug
content, hidden references, data tokens, optional descriptions and normal vanilla
fallbacks are separate statuses. Do not equate every absent definition with bare UI.

Additional risks: called CKG text uses [FROM]; five faction strings call removed
vanilla GetCountryContinent; two authored localisation lines have malformed syntax.
The TAI house-entry stubs, old food/IPF spirits and several KUS opinion definitions
lack proven direct callers. No speculative text, deletion or renaming was performed.
Installed game is 1.20.1.0 versus descriptor supported 1.17.* / version 1.15.*;
vanilla fallback on the declared target and dynamic engine presentation are untested.

Validation: full scan parsed all files without exceptions; Python compile and CLI
help passed; CSV counts, source paths/line ranges, report links and source hashes
were checked. Concurrent High Command edits caused the first hash check to fail;
refreshed evidence retains the same findings. Task-owned whitespace checks passed.
Whole-worktree git diff --check reports unrelated trailing whitespace in
tools/templates/lok_khc.gui.in:133; it was left untouched. No game/CWTools run.
Next: implement the report's small mechanical/UI batch using approved visible text,
then playtest the exact hovers, decisions and event chains against a fresh log.


## Custom focus bypass audit - proposal only (2026-12-03)

Screened 780 custom authored focus definitions plus the 56-focus modified generic
tree on new-muno-xenon / e788fa5e2. Quote/comment-aware inventory includes mixed-case
UMR definitions; counts and balanced braces do not prove engine load/reachability.
23 straightforward candidates, 1 conditional candidate, 63 excluded/already-covered
near misses and 10 existing bypasses requiring review. No gameplay changes by this
audit. Full source links, exact IDs, per-focus inventory, source hashes and acceptance
matrix: focus_bypass_audit_20261203/{README.md,inventory.csv,candidates.csv,evidence.json}.
Milestones: plans/custom-focus-bypass-audit.md.

KUS A Lesson Well-Taught must require ownership of 293 plus every LMB/RQA core AND
peace with ROQ: normal completion also makes white peace. Do not bypass mixed
war/compliance, claim, research, sanity, estate or scripted-choice rewards. PAW's
three-state transfer is pure ownership; CKG has 13 pure declaration candidates.
FRA's NAV integration stages can use absence-only tests. TAK's exact civilian law
is a candidate; AUR's total-mobilisation law has a Herald sanity on_add callback.

Existing reward-loss risks include naval/landing research, FRA core 543, KUS core
claims, AUR sanity, TAK dam rewards, KUS forts and Quepler's untested PLA target.
Do not treat these as repaired. AUR's pure five-target declaration needs all five
targets resolved, not just one absent target. All 18 focus source files pass the
final independent brace scan; no structural defect is alleged by this audit.

Validation: full text/reference scan, source/core lookup, independent brace scan,
inventory/count/link/hash checks and documentation diff review. No game/CWTools or
gameplay-validator run for this proposal. Other work edited sources concurrently;
check evidence hashes before implementing. Audit-only diff checks pass; whole-tree
diff --check flags concurrent whitespace in tools/templates/lok_khc.gui.in:133.
Next: apply the reviewed narrow bypass
batch, then address reward-losing existing bypasses in a separate patch and playtest.

## Katzenursk playtest log audit — proposals only (2026-12-03)

Audited native 17:45–18:48 logs, gameplay 102.7.22–107.5.31, on current
new-muno-xenon / 7f2a8e1cb dirty checkout. No gameplay changes. Catalogue covers
all 12,078 timestamped error entries / 229 exact messages in 35 groups, including
external-provider diagnostics, cosmetics and informational summaries.
Report, precise source/log evidence, input hashes, complete counts and proposed
acceptance checks: katzenursk_log_audit_20261203/{README.md,catalogue.csv,evidence.json}.
Milestones: plans/katzenursk-playtest-log-audit.md.

Confirmed KUS reward failures: Unification compliance on states without resistance
(2), Strike Back missing local ballistic-submarine designs (2). Shared nuclear
threat effects run in state scope (124). Occupation target localisation fails
(874), but its cause and puppet-effect impact need reproduction. Other confirmed
defects: character retirement in character scope plus nested accumulating loop
(4,465); NEU coring helper called in country scope (80); MEW missing partisan
template/spawn errors (192); generic Secret Weapons missing spirit (79); obsolete
mobilisation idea (543); stability threshold 60 instead of 0.6 (4).

Fresh log supersedes the earlier CKG “source complete; engine pending” assumption:
all six scripted PM roles retain visible/available triggers and produce 24 startup
diagnostics. Database-gated roles on the actual characters are the proposed repair.
Do not treat these as fixed. Empty `_small` icon source (5,082) remains unresolved;
PAW/UMR missing focus icons are candidates, not a proven attribution. High Command
owner failure is also a candidate requiring tracing. Preserve those distinctions.

Validation: python -B tools/validate_kusnurk.py passed earlier-fix checks; startup
validator with installed --game failed on KRO foreign capital 1044, matching log.
Catalogue count/link checks and git diff --check passed; source hashes recorded.
No game launch/CWTools run, map edits, binary changes or fix implementation.
Next: implement the prioritized proposals if requested, starting with submarine
design initialization, launcher-scoped nuclear threat and compliance eligibility.
Previously deferred Dominion F-2 remains deferred; ideology mapping is unchanged.

## TAI / CKG agendas and actual PMs - source complete, engine check pending (2026-12-01)

User confirmed house state counts now work. Preserve unconditional clear/resize of
all tally caches, bounded lowercase iterators and private loop-break variables.
Founders retain the 6/6 starting-TAI split excluding capital 84; other estates keep
regional thirds. Revocation stays 50 PP, all-house -5 opinion, protected final state
and 30-day state cooldown. Compact rows and removed focus background remain.

Seven agendas implemented: Catburg regional +5/-2 grant bursts (no Crown-return
penalty); Kibbles weekly trade law; Purrsen strict <20% / >40% FACTORY-weighted Crown
power; Kattensbach no rival regional holdings; Pawlissier monthly owned-state farm
growth with ownership baselines; Ludenclaw nine excavation research bursts;
Chameownix regional +1 grants. Book icons expose bullet lists; weekly opinion
reasons say Agenda Fulfilled / Agenda Unfulfilled. State grants preview burst gains.

Six PM copies removed. Appointments transfer the actual TAI/FOD/CAT/MEO/FRA/LIO
characters, create and activate hidden-until-appointed head_of_gov roles, and update
High Command records. Dismissal removes only the PM role. Literal native effects
avoid unsupported argument blocks; dynamic advisor roles omit allowed. Estate
State Actions and establishment force-update LOK_substates_map_mode.

Validation: nine agenda model tests, four count regression tests, validate_ckg.py,
Python compile and diff --check pass. No fresh game/CWTools run; fresh campaign
recommended for PM history changes. Exact paths, IDs, accepted rules and limitations:
plans/ckg-house-agendas.md. Previous source audits/reports below are historical.

## Kusnurk free market (ancap) path: implemented; engine checks pending (2026-12-01)

Market Liberal (`democratic`) > 50% at Proclaim fires KUS_free_market.1 (flag
`KUS_free_market_path`). 19 focuses at x-8..x-3 / y+1..y+10 from Proclaim. The 15
democratic-only post-Proclaim focuses (Crown, Roqualian Alliance, Anti-Katzen,
Operations, Union and Flusiobalkan economy chain, Appease) now exclude the path.
New files: KUS_free_market_{effects,decisions,events,on_actions,scripted_loc},
ideas/lok_market_appeal_ideas.txt, cosmetic flags KUS_SOLAKATZEN_ENTERPRISE_ZONE.
SFTZ dynamic modifier `KUS_solakatzen_free_trade_zone` (vars `KUS_sftz_*`), synced
to Reshaping-the-World puppets by `KUS_sync_sftz` (hook in LOK_scripted_effects.txt).
Hooks: private-sector build loop in LOK_private_sector.1; trade/economy/conscription
law `available` lock flags; on_capitulation now releases BAS (ROQ guarantee, Kibbles,
food top-up) instead of the Roqualia flip, and PRL's fall to AUR sends KUS investors
(+10% Market Liberal). PRL_event.4 keeps Kibbles as a USF advisor.
Market Appeal: shared `lok_market_appeal_cat` (5 decisions) for KUS and the target;
globals `lok_ma_challenger_appeal`/`lok_ma_target_appeal`; 730-day mission resolves.
Persona event (.25) description is "PLACEHOLDER" for the user.
Validation: validate_kusnurk.py passes, braces, duplicate focus IDs/loc keys,
referenced loc keys, BOM/line endings, git diff --check. No game/CWTools run.
Unverified engine behaviour: meta_effect generate_character with scripted-loc trait,
start_civil_war states_filter, random_owned_state prioritize, release + immediate
promote_character in on_capitulation_immediate.
2026-12-01 follow-up: KUS_free_market.1 option B keeps Gemeetra (KUS_confederal_path) and
spawns the Enterprise Zone as a dynamic rebel (213, 1564, 1402, 1403; 45% forces); if KUS
capitulates, the rebel loads KUS_TREE with KUS_free_market_path. on_weekly_KUS was replaced by
the hidden self-rescheduling KUS_free_market.40 so a dynamic winner still runs the radar and
Red Meddling checks. Script advisor roles no longer carry `allowed` (engine error at PRL_events:121).

## TAI / CKG source audit (2026-12-01)

Audited current working tree on new-muno-xenon, HEAD 0208e1f83 (not the branch
named in root instructions). Gameplay was not changed. Full evidence, source
lines, 13-house matrix and ordered repair backlog:
plans/tai-ckg-content-audit.md.

14 TAI focuses, 68 CKG focuses (67 substantive rewards), 30 distinct CKG events;
all 82 focus icons and 13 house portrait references resolve to existing textures.
The restoration campaign is substantially authored; Estates General is partial.
Only houses 102/104/106/109/111 have normal focus unlocks; even those have incomplete
initialisation/assignment. Management only selects an ID; support has no approval
gates. The old category points to a commented-out GUI window. Assignment scopes a
temporary variable as TAI.substate_id_temp and hardcodes TAI cores; Purrsen raises
in state scope. NAV refusal calls the OST response; Meon uses an unsaved Purrsia
target; fallback actions reference nonexistent KTZ_local_heir. Local monarchy,
Klaus and status-quo follow-through remain incomplete. Scandal has no caller.

Validation: 18 coupled files pass quote/comment-aware brace checks; no duplicate
TAI/CKG focus IDs or CKG event IDs; feature localisation BOM/header retained and
relevant duplicate keys absent. Existing loc_analyzer functions invoked read-only;
false positives separated from actual missing keys. No game/CWTools run.
git -c core.fsmonitor=false diff --check passed; diff/stat reviewed, source links
resolve. Existing unrelated EOL notices only. No gameplay identifiers changed.

Next: repair assignment/initialisation and concrete routing/reference defects,
then finish management and agree the missing house roles/approval thresholds.
Existing puppet implementations are not proof of completed Estates integration.

## Kusnurk current ideology mapping: unitary SC, technocrat authdem (2026-12-01)

User supersedes prior mappings: nationalist/unitary -> social_conservative /
conservatism; technocrats -> authoritarian_democratic / technocracy; neutrality
reserved for a possible kingdom. Both unitary outcomes/leaders, all event support
shares and One People, One Government drift/tooltip follow SC. Jon's old 20 SC +
10 authdem support merges to 30 SC. 21 unitary focuses / 3 decisions require SC;
28 coup focuses/support/drift and Roko/provisional roles use authdem. Names,
party labels and 9 flag assets reassigned; neutrality has only the prior Kingdom
name/pre-Roko flag and a generic party label, no new kingdom mechanics.
All prior audit fixes and concurrent focus-icon work retained. Exact paths,
IDs, hashes and checks: plans/kusnurk-final-ideology-mapping.md.
Dedicated regressions and Python compile pass; all 5 event popularity totals are
100, 218 focus IDs/links resolve, BOM/newline/duplicate and source-byte checks
pass. Loc analyser current global snapshot: 2283 missing / 8049 unused; not a
clean whole-repository result. No game/CWTools run; F-2 remains deferred.
Next: fresh unitary/coup outcomes, decision/drift, cosmetic names/flags and later
gestalt checks. Older Kusnurk ideology mapping notes are historical.

## Custom tooltip line breaks: convention applied; verified in game (2026-12-05)

In-game test (lok_debug.99, now removed) showed custom_effect_tooltip lines get indent + text but
NO line break. Convention: custom tooltip loc ENDS with \n and never STARTS with one.
tools/fix_custom_tooltip_newlines.py --write fixed 508 entries in 30 English loc files and removed
the LOK_change_state_manpower_tooltip spacer (call + loc). Left alone: 26 tech advice tooltips and
state_core_threshold_set_100 (embedded in journal loc). Backup
legacy_of_kattail_painter/painter_data/backups/tooltip_newlines_20261205_215347. Run
`python tools/fix_custom_tooltip_newlines.py --check` after adding tooltips (exit 1 = breaks rule).
Plan: plans/tooltip-line-breaks.md. Verified in game on the KUS Isle of Nyan decision (user screenshot).

## Localized state names: painter-owned name lists; migrated, no game run (2026-12-05)

LOK_rename_state_effects.txt is now GENERATED by the painter (state_names_model.py) from
localisation/english/localized_state_names/names_<KTZ|ROQ|KUS|BASILISK>_l_english.yml and
legacy_of_kattail_painter/painter_data/state_name_lists.json; do not hand-edit those effects (non-generated
definitions such as create_petite_charles are kept). Rename effects only touch states that have
differing names in the list; missing names reset to default. Old state_names_/victory_points_
files for those 4 lists were removed (backup save_20261205_204857_769713). TAK and Petite Charles
untouched. Plan: plans/state-localized-names.md. Needs an in-game check with lok_debug.15-18.

## Painter icon generator: assign to existing things (2026-12-05)

Bespoke Generate can also point an existing focus / idea / decision / decision
category at the new sprite (opt-in box + searchable list); only that icon =/picture =
line changes, old sprites stay. 303 painter tests pass; Tk smoke run for all four
types, nothing saved. Nothing generated or assigned in the mod yet.

## Painter icon generator: national spirits and decisions (2026-12-03)

The GFX tab's Icon type dropdown now also makes national spirit (60x68,
gfx/interface/ideas, GFX_idea_ in interface/lok_ideas.gfx), decision (33x32) and
decision category (52x40) icons (gfx/interface/decisions, GFX_decision_ /
GFX_decision_category_ in the new interface/lok_decisions.gfx, created on first
Save), no shine sprites; separate background pools, Empty background, shared images.
297 painter tests pass; Tk smoke run staged correct files, nothing saved. No icons
generated into the mod yet; nothing in game.

## Focus icon sprites moved into lok_national_focus_icons.gfx (2026-12-01)

interface/lok_national_focus_country_targets_icons.gfx was merged into
interface/lok_national_focus_icons.gfx (446 sprites appended, 2218 unique) and removed;
the painter GFX tab and tools/generate_invasion_focus_icons.py write there now and let
the user pick the folder inside gfx/interface/goals. Older notes naming the targets
file are historical. No game run.
