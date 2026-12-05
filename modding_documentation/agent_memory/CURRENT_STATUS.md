# Current status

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
legacy_of_kattail_painter/backups/tooltip_newlines_20261205_215347. Run
`python tools/fix_custom_tooltip_newlines.py --check` after adding tooltips (exit 1 = breaks rule).
Plan: plans/tooltip-line-breaks.md. Verified in game on the KUS Isle of Nyan decision (user screenshot).

## Localized state names: painter-owned name lists; migrated, no game run (2026-12-05)

LOK_rename_state_effects.txt is now GENERATED by the painter (state_names_model.py) from
localisation/english/localized_state_names/names_<KTZ|ROQ|KUS|BASILISK>_l_english.yml and
legacy_of_kattail_painter/state_name_lists.json; do not hand-edit those effects (non-generated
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

## Painter GFX tab / Focus Icon Generator: implemented; no game check (2026-11-30)

New GFX workspace (legacy_of_kattail_painter/focus_icon_*.py, psd_import.py,
flag_templates/, focus_icon_assets/) with image, flag and country-shape layers,
fixed or dynamic, batch filters, contact sheet, setups and a multi-state map
picker. Output: gfx/interface/goals/country_targets/ plus
interface/lok_national_focus_country_targets_icons.gfx, staged as drafts.
Tests: 20 focus-icon + 258 existing pass; real-data Tk smoke runs passed (nothing saved).
Follow-up tweaks (same day): include tags, Flag Waving sliver fix, transform handles,
striped state/region picker with Clear, Generate outside mod (generated_icons/).
Open: invade_1 icons for IOS, NGE, NRW, PRO were drawn by the old CLI from
commented-out cores; kept at the user's request (2026-11-30). Not shown in game.
Plan/details: plans/painter-focus-icon-generator.md, painter MODLOG.md.

## Invade-country focus icons generated (2026-11-30)

tools/generate_invasion_focus_icons.py builds "invade <country>" icons from the
map (start-date owned land; core states if a tag owns none; space/offmap states
excluded) using the user's template layers in
Documents/Modding/Hearts of Iron IV/Legacy of Kattail/Focus Icons/Country Shapes/Focus Icon Generator.
Generated with `--all --exclude SNO BSS` (non-playable and space nations are read
from their scripted triggers): 166 icons in gfx/interface/goals/country_targets/invade_1
(LOK_invade_1_<TAG>.tga), 332 sprites (plain + _shine) in
interface/lok_national_focus_country_targets_icons.gfx. 27 tags have no land or
cores and got none (e.g. KTZ, PUR, MON). Standalone 128x128 shapes went to the
template folder's `shapes` subfolder. Re-run the same command to regenerate.
Validation: sprite names unique across interface/*.gfx, all textures exist,
braces balanced, 100x88 RGBA TGAs. No game run; no focus uses the sprites yet.

## Invasion focus samples: generated, art review pending (2026-11-30)

`tools/generate_invasion_icons.py` extracts owned land at earliest bookmark
100.1.1.12, keeps islands/holes, fits within +/-25 degrees of north-up, tints with
actual map colour, and layers country -> top shading -> grime with soft gun cutoff.
Six 100x88 RGBA PNG/DDS pairs for SAR/WSF/LAU/DOM/NEK/KUS, preview and provenance
manifest are in `gfx/interface/goals/invasion_samples/`. Exact source artwork and
usage README are in `tools/templates/invasion_icons/`. No focus/sprite IDs added.
Seven regression checks, py_compile, map validator, dry run, pixel-exact DDS round
trip, byte-identical fresh regeneration and manual-edit refusal passed. All six
samples visually inspected. No game/CWTools run. Existing unrelated edits and a
concurrently appearing separate invasion-focus generator were left untouched.
Details/limits: plans/invasion-focus-icons.md. Next: review appearance, then assign
approved assets to normal/shine sprites and relevant focuses if requested.

## Kusnurk nationalist (unitary/authdem) path: implemented; engine checks pending (2026-11-30)

21 focuses after Proclaim the New Kusnurk, gated on `KUS_unitary_state_path`,
placed at x+4..x+9 / y+1..y+15 from Proclaim (between the federal/confederal
block and the Katzenursk block). The three Operations and Appease the Roqualian
Titan are now shared: nationalists can take them after Speak Estalai!.
New files: decisions/KUS_nationalist_decisions.txt (Enforce Monolinguism,
Etujoukko Step I, Kusnurkification Step II, each one decision with a `targets`
list), events/KUS_nationalist_events.txt (namespace KUS_nationalist),
scripted_effects/KUS_nationalist_effects.txt, scripted_triggers/KUS_nationalist_triggers.txt.
Dynamic modifier `KUS_one_people_one_government` (variables `KUS_opop_*`).
Hooks: the weekly coring loop re-cultures states flagged `KUS_estalai_recore_pending`
and fires KUS_nationalist.2; on_state_control_changed no longer gives KUS
substates once it has `KUS_one_people_one_government`; a unitary civil-war winner
loads KUS_TREE with KUS's completed focuses.
Events KUS_nationalist.1 and .20 descriptions are "PLACEHOLDER" for the user to write.
State names from rename_state_kusnurk are user-acknowledged German placeholders.
Validation: tools/validate_kusnurk.py passes, brace balance, duplicate focus
IDs/loc keys, loc BOM and every referenced loc key checked, git diff --check clean.
No game/CWTools run.
Next: launch, take the path as KUS (yield in KUS_katzenursk.3), check tooltips,
re-coring popup, Etujoukko decisions, VIX partition/compact events.

## Kusnurk technocrats moved to neutrality (2026-11-30)

User supersedes the earlier authdem classification. All 28 technocrat focus
gates, coup/popularity/drift, Roko and provisional/restored leaders now use
neutrality / technoautocracy. Neutrality carries the Estalai Technocratic State
name and UDR-Technocrats party. Coup clears prior cosmetics before Roko takes
over. Authdem retains the nationalist/unitary path, using its existing name/ERL
party labels and exact pre-overwrite authdem flags restored from 3fcb9da6e^.
Neutrality flags, nationalist events, later Basilisk events and all eight
approved audit fixes are preserved. F-2 remains explicitly deferred.
Exact files/IDs/provenance/validation: plans/kusnurk-neutrality.md.
Dedicated regressions, Python compile, localisation encoding/duplicates, source
byte comparisons and whitespace checks pass. Loc totals unchanged 2275/8050.
No game/CWTools run. Earlier KRO capital-1044 startup limitation is unrelated.
Next: fresh coup (also after federal cosmetics), Roko restoration, and nationalist
name/flag/leader checks. Earlier authdem/technocracy coup notes are historical.

## Kusnurk approved audit repairs: implemented; engine checks pending (2026-11-30)

Applied F-1/F-3/K-1/K-2/K-3/F-4/F-5/F-6. The three final focuses accept either
True Union or National Defence Protocols. Joint Technology Board enrolls current
members; existing sync and native join hooks enroll future members, with one
informational event per enrollment. Four NEK rewards require full annexation and
all cores owned by ROOT; nuclear flags accept original KUS. Six civil-war state
transfers check ownership and three capital selectors use owned 225/231/716.
Factory requirements enforce at least 1.5x; pressure acceptance leaves its old
faction; integration refusers become independent and leave before the war notice.
F-2 explicitly deferred, its event blocks byte-identical. P-1/P-2/L-1 and original
runtime-sensitive concerns remain. No new recurring world scan.
Exact files/IDs/validation/next engine cases: plans/kusnurk-audit-fixes.md.
Dedicated regressions, Python compilation, map validator, reference/key checks,
BOM/line-ending comparisons and whole-tree whitespace checks pass. Loc analyser:
current global snapshot 2275 missing / 8050 potentially unused; no new key issue.
Startup still stops at pre-existing KRO foreign capital 1044. No game/CWTools run.
Next: fresh campaigns, current/future sharing bonuses and notification count,
conquest/ownership gates, dynamic KUS strikes, civil-war splits and refusal wars.

## Original space-state names restored (2026-11-29)

User replaced geographic naming with original per-ID names for all space states.
All 407 original STATE_<id> keys restored; 394 name-only edits, 13 already correct.
Removed generated directional localisation after hash/reference checks. State
ownership/resources/history and current textures/colours unchanged. Earlier
geographic naming notes are historical; Muno Sharp/grey changes remain active.

All restored keys resolve; exact name-only/unchanged-state preservation verified.
Map validator, Python compilation and scoped whitespace checks pass. No game
launch. Exact paths/hashes/backup: plans/original-space-state-names/manifest.json;
summary and tool: its README.md. No implementation blocker remains.

## Kusnurk coup and North Akiba settlement: implemented; audit open (2026-11-29)

Historical status: eight audit findings were repaired on 2026-11-30; see
`plans/kusnurk-audit-fixes.md` and the current entry above.

Converted all 28 technocrat focus gates and the coup/propaganda/provisional/Roko
chain to authdem/technocracy; copied neutrality flags exactly at three sizes.
NEK peace requires 229 + 225, cedes both, and demilitarizes Evla 715, Jarvalin 218
and Kikol 231. Suppression/culture reform and seven Krrama extraction decisions
now guard ownership/control; two Krrama factory rewards have owned-core fallback.
Subdue Jarvalin remilitarizes the owned/controlled capital.
Task script, exact files/IDs and results: plans/kusnurk-coup-and-audit.md.
Non-technocrat static audit: plans/kusnurk-nontechnocrat-audit.md (open findings).
Critical: federal late focuses require confederal True Union; Dominion autonomy
key malformed; unconquered NEK rewards; dynamic Katzenursk cannot set nuke flag;
civil-war transfers can steal foreign Krrama; sharing lacks member enrollment.
Dedicated validator, Python compile, map validator, scoped diff, references,
flag/BOM/CRLF checks pass. Loc totals unchanged 2279 missing / 8042 unused.
Startup remains blocked by pre-existing KRO capital 1044; whole-tree diff check
has unrelated species-trigger whitespace at line 28. No game/CWTools run.
Next: fresh-campaign peace/coup/factory-fallback checks, then audit repairs.

## Unit voice assignments: complete; engine check pending (2026-11-29)

2026-11-30: KUS now has four native Finnish voice contexts (69 samples) in
sound/z_lok_unit_voices.asset; no native KUS collision. All prior effects unchanged.
Mounted-set checks pass; playback after a restart remains untested.

German voices for all 32 explicitly assigned Katzen infantry model tags; French
for PER/ROQ/LMB/TAK/ALK/CRE/KEP/LTR; Chinese SLR; Spanish GAL; Russian
KRO/YIN/ACR/SOB/NKR/BAZ/DAW; Polish MER/WSF; British KTN/SMP; Greek KAP;
Italian PRC; Romanian DRO/VAR/FRO. ROQ/LMB unchanged;
CRE pools switched from Italian in its existing file; most mappings in
sound/z_lok_unit_voices.asset. After user-reported PRC Chinese playback and log
confirmation of rejected duplicate IDs, moved FRA/PRC into exact-path sound/vo.asset
and PER into sound/goe_vo.asset. Removed their 15 additive effects/registrations.
All other native definitions preserved; snapshots require rebasing after native
voice-file updates. DoD audio is integrated for the declared target.
Static checks pass: 59 countries, 288 effects, 945 samples, all WAV paths present,
source-native pools/playback, complete contexts, unique mounted IDs/categories,
parse and encoding checks. Scoped diff checks pass. Whole-tree diff check now
flags unrelated concurrent whitespace at lok_species_trait_scripted_triggers.txt:28.
No engine/CWTools test.
User confirmed NKR and chose Polish for WSF. Bogdessa=BAZ, Svitanok=DAW,
Swamplands=SMP, Kapybara=KAP, Procione=PRC; KPE is separate and unchanged.
Greek uses installed Battle for the Bosporus assets. All requested edits done;
next: restart and verify PRC Italian, FRA German, PER French and cosmetic tags.
No post-fix engine run; GoE-disabled inherited-sample behavior untested.
Details, source paths and next engine checks: plans/unit-voices.md.

## IPF/KSK passive ideology drift removed (2026-11-29)

Removed only passive network ideology drift from LOK_KSK_IPF_activity and
calculate_ipf_ksk_resistance; retired ipf_democratic_drift/ksk_communism_drift.
Removed the two daily-support rows from lok_IPF_KSK_cat_desc and adjusted the
portrait containers for the shorter description (Katlinin -90, Meowrius -217).
All decision effects, including Auralia suppression drift, remain unchanged per
the user's clarification. Other network bonuses/penalties remain unchanged.
Validation: scoped git diff --check passed; stat/diff reviewed. Python -B parser/braces, BOM/header,
unique category key, stale-reference and unchanged-decision checks passed.
loc_analyzer.py ran with only its output redirected to temporary storage; unrelated
repository-wide missing/unused keys remain (2279 missing, 8042 potentially unused).
Whole-tree diff check found concurrent OLC localisation trailing whitespace; task files pass.
No game launch or CWTools check.
Next action: inspect the shortened decision panel and passive modifiers in game.

## Katzen High Command: roster and scrolling confirmed (2026-11-29)

User confirmed roster loading after the rejected ID-argument/null-scope fixes,
then confirmed scrolling works after the generated full-content-height correction.
Fresh engine error log has zero KHC/high_command/red_cross_small entries.
Dead members now retain original portraits under one inherited native red X,
per latest user request; removed 11 verified generated grayscale PNGs and their
portrait GFX file, with no remaining runtime references. No separate dead portrait
GFX is required. Death overlay rendering/fate transitions not separately exercised.
Source layout: tools/templates/lok_khc.gui.in; generator derives row extent from
its column/slot sizes and metadata count (11/13/30 members: 600/750/1500 pixels).
15 regressions, generation check, Python compilation, scoped diff/reference and
encoding checks pass. Full-tree diff check still reports unrelated existing species
trigger whitespace at line 28. Details/current files: plans/katzen-high-command-tab.md;
authoring/effects: common/scripted_effects/lok_khc_effects.md.
No further implementation blocker. Remaining engine checks: death/prison/missing
combinations and scroll retention during live changes; avoid claiming these passed.


## Interceptor Constellation: implemented, not run in game (2026-11-29)

Fourth constellation now gives +2 additive country Superweapon Defense per tier
(up to +10 in every controlled state) at twice the normal tier costs: 400/700/1100/
1600/2200 OLC. Includes full OLC lifecycle, grouped GUI row, AI selection, red usage,
purple colony establishment and guarded starting Orbital Rocketry for all existing
nations except PLR/HAR/KAR. Offworld Settlement remains separately gated.
Plan and exact files/IDs: `plans/interceptor-constellation.md`.
Numeric/static regression suite and Python compilation pass; generated graphics and
layout schematic inspected; OLC validator has only its two verified baseline findings.
Startup validator still stops at pre-existing KRO capital 1044. Loc analyser reports
2279 missing / 8042 potentially unused keys globally; new OLC keys resolve. Diff and
encoding reviewed. No engine/CWTools validation. Next action: fresh-start UI, capture
and salvo checks listed in the plan. Earlier uncommitted-baseline notes are stale.

## Mechanics fixes and WMD defense: implemented, not run in game (2026-11-29)

Implemented the audit plan (plans/mechanics-audit-radiation-wmd-casualties-food-wonders.md)
with the user's decisions (DECISIONS.md 2026-11-29): Superweapon Attack/Defense salvo
interception with attack/defense in the fire tooltip, strategic bombing deaths, casualty
counter fixes, radiation/soot only on affected states, event-driven wonder and salvo
recalculation, food pass merge, four new script_constants files. Static checks pass;
startup validator stops only on pre-existing KRO 1044. Open: F-1 (run the
lok_log_mechanics_diagnostics_debug decision), C-4 (needs a top-bar screenshot). Next
action: in-game checks listed at the end of the plan. Uncommitted, alongside the OLC work.

## Mechanics audit: radiation, WMD, casualties, food, wonders (2026-11-29)

Audit and plan only; no game files changed. Plan with file:line findings,
severity, fixes, perf estimates and 7 milestones:
plans/mechanics-audit-radiation-wmd-casualties-food-wonders.md.
Top items: anti-WMD interception never fires (temp vars read through an event
target); every state flip recomputes wonders and salvo capacity for both
countries (largest perf cost in war); casualty counters lose country/global
deaths (temp manpower_change, uppercase var:CONTROLLER) and combat deaths are
spread by max_manpower_k; LOK_nuke.1/LOK_food.1 have two immediate blocks.
Several items need Milestone 0 in-game checks (marked [verify]); the latest
error.log has no entries from these systems (short peaceful run). Next action:
run Milestone 0 diagnostics, then get user decisions on the balance-changing
fixes (plan section "Decisions needed").

## Moon geographic names and Muno contrast texture (2026-11-29)

Applied 31 uncolonized historical names after Van der Grinten I -> equirectangular
reprojection of the frozen pre-migration chart; all 13 nation-owned lunar names
and histories preserved. All 44 old proper names occur once. Added 101 immediate
cardinal names with original-name priority. Only name scalars in 140 states
changed; all other state content and other state files verified unchanged.

Applied supplied Muno Color Sharp.png to four native DDS maps, retaining all
non-Muno pixels and all alpha/format metadata. MUN map RGB 128 -> 80 (neutral grey),
UI swatch unchanged. Exact paths/hashes/backups, projection limitations and 44-row
mapping table: plans/moon-state-names/README.md, manifest.json,
texture_manifest.json. Source image hash: 00f42e655b4f39c878ec2d42d2d3b7c712298a9f3d9a7dfb058a6e9d34591d91.

Map validator, dedicated name/texture verifiers, five new tests and Python
compilation pass; diffs/encoding checked. Existing OLC work retained. No new game
launch. Next: reload mod and inspect geographic names, grey tint and contrast
texture. Do not rerun the one-use name migration; use --verify. Older migration
hash manifests remain historical, not current validation of unrelated edits.

## OLC space logistics: implemented, not yet run in game (2026-11-28)

Replaced the rocket-based orbital logistics with factory-funded OLC: sliders,
priority weights, five-level spy/GPS/relay satellites, colony races (-33% next to
own colonies) and 24 upgrades, AI. All rates are per week. The throughput cap and
Space Center building were added and then removed at the user's request. Removed the
space tech folder and its 9 techs, rockets, old decisions/events/surveys.
Uncommitted on new-muno-xenon. Static validator, map validator pass; startup and
moon validators fail only on pre-existing issues (see plan). Next action: launch,
open the bottom-right panel, confirm factory draw and pool add-back constants,
check GUI positions and a colony race. Details: plans/olc-space-logistics.md.

## Muno / Xenon applied; frame correction awaiting visual check (2026-11-28)

Applied on `new-muno-xenon`: 210/209 reused land IDs, exact 1472 x 736 moon
rectangles, native MON 707-710 circle/three-sector patch (6802 pixels, 708
centre), retained colonial slivers/flags, 93 reused void-water IDs, supplied
Muno/Xenon textures and native star/nebula background. 407 state groups reused;
30 removed-world starts retired. Authored localisation and descriptor untouched.

The first user launch crashed during naval-distance preparation. Concrete log
errors were repaired (oversized cells, seam fragment, empty retired histories,
building EOF); the exact crash cause was not isolated. The user confirmed the
second build works without a crash. Fresh logs show a KTZ campaign loaded.
Movement/combat across the 18 Muno / 20 Xenon local bypasses is still unverified.

The user reported missing vertical metal dividers and requested a thicker blank
horizontal separator with the HOI4 bar at the very top. Added real native blank
bottom-frame mesh derivatives, preserving UVs/materials/textures: 128-pixel-wide
vertical dividers (one split across the global seam), 288-pixel-thick horizontal
band above Flusion. Moved the logo to the top frame and removed both old middle
frame instances. New names: lok_moon_divider_horizontal/vertical_mesh/entity.
No moon geometry or supplied texture pixels changed during this correction.

Second-run logs still warned on eight metal boxes exactly 512 pixels wide.
The validator's initial inclusive limit was insufficient; use strictly below
map width/8 and height/8. Nine horizontal segments now reuse a third existing
lower metal ID, 20971, alongside 20852/20865; no IDs added. Existing MON/colony
geometry and all Flusion pixels remain intact. Unit stacks now use the nearest
province pixel to its centroid to match engine-generated missing stack positions;
previous maximum-clearance points could lie over 100 pixels from the centroid.
These remaining warning fixes await a fresh engine log.

Both map validators, ten map regression tests and Python compilation pass.
New mesh bounds, normals/tangents, material references and all five ambient
placements are validated. Generic startup validation still stops on pre-existing
KRO nominal capital 1044 (KKN-owned); source files unchanged from HEAD. Preserve
nominal capitals. Installed engine 1.20.1; declared 1.17.* / version 1.15.* unchanged.

Next action: restart the game and inspect vertical/blank/top-logo frames; read
fresh logs, then test bidirectional bypass movement/combat and relevant colony
flows. Current mesh rendering is not yet engine-verified. Desktop UI automation
unavailable: Managed execution requires a usable CODEX_CLI_PATH.

Exact paths, hashes and backup chain: plans/muno-xenon-map/implementation.json,
engine_repair.json and divider_graphics.json. Original backup moon_map_20261128_
164834_224848; current geometry repair 172743_139337; frame repair 172814_303753
(all under legacy_of_kattail_painter/backups). See the plan README for commands.
One-use tools: apply_moon_map.py, repair_moon_engine.py, install_moon_dividers.py;
read-only validate_moon_map.py. Do not regenerate proposal previews from migrated
sources. No commit or private-mod access.

## Land OOB editor and placeholder retirement (2026-11-27)

Added Land OOB view/brush with country/source/template palette, per-province
counts/gradients, global all-nation totals, placement/removal, template grid
create/edit/copy/rename and division list/province name editing. Short names are
native comments; new units get ordinal + state + short name. Existing names,
unknown fields, navy/air/instant effects remain. Shared sources copy privately
before edits; new references/files use normal grouped drafts/Undo/Save safeguards.
Primary/global views count undated OOBs; conditional/date variants selectable.

User additionally ordered removal of the placeholder family: removed its links
in 19 country histories, deleted both land/air files, retired generator special
case; guarded 22-file backup remove_legacy_oob_20261127_230536_514574. No replacement
army invented, no unrelated user state edits altered. All 263 remaining country
OOB references resolve. Exact files/hashes/semantics: land_oob_editor.md.

Nine new tests/full suite 267 pass; nine Python files compile, map validator and
61-file manifest pass. Native inventory: 144 primary references, 317 templates,
1939 divisions, 139 subunits. Draft AUR->AKR copy/place/name/Undo and actual native
mapmode/global UI pass with no drafts/source writes. Optimization holds in final
benchmark: 31-39 ms Imperium strokes, 6 ms search, 3.69 s first idea scan. No game
launch. Next check: chosen real edit in a fresh campaign. Save/restart painter.

## Painter optimization (2026-11-27)

Optimized incremental state/Imperium refresh, reused startup parses, idea catalog
enumeration/header checks, prefix-only native idea sprites, bounded thumbnail
LRU, cached/debounced idea search, shared selector normalization/fuzzy pruning,
and equipment/research source reads. Undo/Redo/Cancel/import invalidation retained;
Save conflict checks unchanged. User continued native Imperium/state edits during
profiling; no native sources were written by the benchmark or this patch.

Comparable profiled timings: Imperium stroke mean .605 -> .046 s; idea search
.394 -> .007 s; first catalog 10.64 -> 5.47 s, same 4429 selectable icons. Final
unprofiled strokes 29-38 ms, search 5 ms, first catalog 3.55 s. World loading and
warm frames remain roughly unchanged. Nine new regressions and full suite 258
pass; eleven Python files compile, manifest and map validator pass. Benchmarks
use actual Tk/native data and never Save. Exact files, timings/caveats and source
checks: painter_optimization.md. Restart painter after saving ongoing work.

## Country diplomacy editor (2026-11-27)

Countries > Edit selected > Diplomacy now reads incoming/outgoing native
faction, subject, war, guarantee, military access, non-aggression and market
access declarations. Add/Edit/Remove use normal drafts/Undo/Save; parent Cancel
rolls back nested edits. Custom autonomy levels, freedom, war goals, landless
country pickers, source lines/conditions/dates and all-country search supported.
Faction-loop wars can be changed for one member via in-loop tag guards. New
subject setup precedes subject politics and preserves wars/subordinate subjects.
Dynamic/shared-script declarations are displayed with source-edit status;
conditions/runtime events are not simulated. Unknown literal tags are flagged.

Nine new tests and full suite 249 pass; six Python files compile. Native read/
staged/Undo/UI probe found 77 declarations, 16 autonomy levels, 10 war goals;
isolated DAW war removal and CAT->ANS subject setup worked. Real EUL tab shows
six applicable declarations; no callback errors or residual drafts. All 212
native country-history hashes stayed unchanged. No game launch or live relation
saves. Exact files, identifiers, source lines and commands:
country_diplomacy_editor.md. Next check: chosen edit in a fresh game.

## State boundary editing and creation (2026-11-27)

Added States > State boundaries with destination palette, province preview/brush,
atomic release, New state/seed picker, Undo/Redo/Save and three estimates:
population/resources on, industry off. Moves native base/dated VP/building payload,
enforces retained land/single strategic region and conserves estimated totals.
New states inherit politics/category/infrastructure/demographics/Imperium and
legacy supply-area membership. Province geometry/IDs and networks remain intact.
Native lake memberships are retained; automatic models stay on land.

Airbase correction: only a valid model placement is required. Actual airbase
levels stay unchanged and new states receive no artificial airbase building.
Affected model/spawn slots regenerate from native definitions/pixels/heights and
ocean adjacency, preserving safe manual placements. This is not the proprietary
Nudge implementation; engine visual validation remains outstanding.

Full suite 240 tests passes; compile and production map validator pass. Disposable
native split/expansion also passes map validator; 1908 source file hashes remain
unchanged. Native UI opens new category/all 1902 states with zero callback errors
or drafts. No production states created or moved, no game launch. Exact changed
files, formulas, identifiers and commands: state_boundary_editor.md. Next action:
edit/save a chosen boundary in painter, load in HOI4 and inspect model placement.

## Live painter progress recovered and closed (2026-11-27)

Recovered 14 pending file changes via native Save save_20261127_180401_868855;
user then closed painter, independently verified by zero remaining windows.
Resolved stale icon-file snapshots using guarded temporary restoration of the
exact expected sources, without disabling the conflict guard or discarding data.
Archived raw session/baselines and 16 verified final files; reapplied flat paths
for all three saved EaW icons, including newly saved colonial_troops.tga.
All non-path session files and image bytes are unchanged. Scripts/loc validate.
ZIP CRC and every final-file hash pass. No code changes or engine launch.

Recovery: legacy_of_kattail_painter/backups/session_recovery_20261127_180150_909272/
PainterProgressRecovery_20261127.zip. Exact sources, user-assisted Save/close,
backup paths and validation: session_progress_recovery_20261127.md. Current mod
already contains the recovered progress; reopen painter normally to continue.

## Flat EaW icon paths and own-image import (2026-11-27)

User explicitly superseded the earlier hash/source-subfolder runtime layout.
EaW imports now use gfx/interface/ideas/eaw/<filename>. Different art with the
same name gets a readable _2/_3 suffix; identical bytes reuse the existing file.
Catalog IDs still retain source-relative paths. Reopened flat sprites recover
original attribution from the existing per-spirit credit records, with unique
library-name fallback; no extra metadata catalog is required. Original EaW credit
paths, badges/source filters and deduplication remain intact.

Audited/applied two current saved textures: CTL_axes.tga and deserttribes.dds.
Updated interface/lok_ideas.gfx and credit Mod texture lines; deleted superseded
native files and empty hash/country folders. Images match their old SHA-256
exactly; original library and EaW credit source paths are unchanged. Backup:
legacy_of_kattail_painter/backups/eaw_flat_paths_20261127_174759_248434.
Second audit: zero changes. All unrelated user edits were retained.

Both spirit dialog and gallery now have Import icon actions for own PNG/JPEG/
DDS/TGA/BMP/WebP files. Preserve aspect/alpha on a transparent 60x68 DDS canvas
under gfx/interface/ideas/custom/<readable filename>. Custom registry sprites
use GFX_idea_lok_custom_icon_<stem>; normal spirit aliases retain GFX_idea_<ID>.
Own imports use the Mod source, remain selectable and share preview, grouped
Apply/Undo/Redo/Cancel/Save, collision protection and guarded backups. No live
custom spirit/icon was seeded by validation.

Validation: 230 tests pass; six Python files compile. Eight EaW and three own-
import integration tests cover flat paths/provenance/credits, missing library,
collisions/reuse, guarded migration/idempotence, source fitting/alpha and both
actual Tk import/Cancel/Apply/Undo/Save paths. Native existing-spirit/gallery
import/preview/Cancel passes with Save forbidden, zero callbacks and 4,226 source
hashes unchanged. Diff checks pass; no game launch. Exact files/proof/limits:
eaw_flat_paths/README.md. Restart painter before saving more icons, so the running
old process no longer creates the superseded paths.

## Owner-core audit and Cores/Claims painter (2026-11-27)

Applied 167 missing owner cores across 38 countries. All 1,898 non-excluded owned
base-history states now have their owner's core. SIL demilitarized Katown states
34/36/44/45 retain KTW cores and remain byte-identical. Third-party cores, claims,
ownership, dated history, comments and all non-owner-core tokens are preserved.
Guarded backup: legacy_of_kattail_painter/backups/
owner_core_audit_20261127_164250_453011. Second audit proposes zero changes.

Owners has Ownership and Cores/Claims categories. Transfer Cores defaults on:
ownership reassignment adds the new owner's core and removes only the previous
owner's core. Same-owner strokes are no-ops. Off leaves cores/claims unchanged.
Shared by brush, state editor,
inspector owner action and native field/source edits. Independent Cores/Claims
shows selected-country cores green, claims yellow (core takes priority), and
blue ownership stripes, including gray owned non-core/non-claim states. All
registered tags are listed, including landless tags. Left/right add/remove cores;
Shift-left/right add/remove claims; middle-drag pans. State/region brush scopes,
Undo/Redo/Save, overlays and current-view export share the existing paths.

User explicitly supersedes the earlier capital-ownership guard: edited capitals
must reference a defined state but may be outside ownership, even when the
country owns other land. No capital or territory is reassigned automatically.

Validation: 224 tests pass (seven new core integration tests); 10 Python files
compile; map validator passes before/after (21,515 provinces, 20,926 assigned,
413 regions, no X crossings). Native UI/model/Undo probe passes using verified
landless AAA, with Save forbidden, no callbacks and 4,225 unchanged source hashes.
KTW owns land and was not used as the landless fixture. Diff checks pass. No
engine launch. Exact files, paths/hashes/proof and limits: core_audit/README.md.
Next: restart painter to load controls; inspect new state history in a fresh game.

## EaW national-spirit assets and credit records (2026-11-27)

Painter now reads the supplied assets/eaw_ideas tree: 3,398 DDS/TGA images,
all decoded successfully; five PSD working files excluded. Minister filtering
leaves 2,219 selectable EaW images (4,420 combined choices). Gallery has Mod /
Vanilla / EaW source checkboxes, remembered for the session and reflected in
the dropdown. The user's eaw sun.png was copied exactly to assets/eaw_sun.png;
its lower-left UI margin is separate from the source/game icon.

Actual Apply imports exact asset bytes to gfx/interface/ideas/eaw/<hash>/<path>,
registers the existing GFX_idea_<spirit> convention and stages an EaW Credits.txt
entry with original gfx\interface\ideas path and national-spirit ID/name.
Credits and images share atomic Undo/Redo/Cancel/Save; identical uses deduplicate.
Existing human notes/BOM/newlines are retained. Runtime path retains EaW origin
and original source path after reload, without requiring the library then.
Installer copies the library and credits; no live spirits/assets were seeded.

Validation: all 217 tests pass; four Python files compile; native existing spirit
and gallery filter/search/select/preview/Cancel passed with Save forbidden,
zero callbacks and 4,226 native hashes unchanged. Native image import/credit
Save/reload is exercised in disposable fixtures. Global diff --check passes.
No game launch. Exact paths, source evidence and remaining limits:
eaw_spirit_assets/README.md and verification.json. Next: restart painter; Apply
then Save actual choices to record their usage in the credits file.

## National-spirit icon picker excludes minister portraits (2026-11-27)

Both searchable dropdown and gallery use CountryStore.spirit_icon_catalog.
Portrait paths/names and standard small/large portrait dimensions are excluded,
including texture aliases and plain-named vanilla ministers. Header dimensions
are cached per texture and image draft. Full icon registry still loads/previews
and preserves existing assignments. No native assets changed.

Native catalog audit: 3,617 registered, 2,201 selectable, 1,416 excluded; known
mod/vanilla ministers removed and genuine spirit icons retained. All 212 tests
pass, including mapped Tk picker/Apply and image replacement/Undo regressions;
three Python files compile; diff --check passes. No engine launch needed for this
painter-only change; none claimed. Exact files/sources/limits:
spirit_icon_picker.md. Next: restart painter to load the filtered choices.

## Land-AI live-log parser and construction pin repair (2026-11-26)

Source fixes applied on Painter-Test; fresh-campaign engine confirmation pending.
The first actual post-change log exposed nine failed AI-role entries, 90 tag
parser errors and 1,967 role-none messages after the introduced empty blocked_for
lists. Replaced them with nonempty PLR/HAR/KAR exclusions, all valid tags already
excluded by target eligibility. Roles/compositions/priorities/upgrade links and
land balance changes are preserved. The prior static pass missed this loader
hazard; the validator now rejects empty/ambiguous lists and the real failing file.

Restored exact installed-vanilla production_building_line_entry.pin_icon,
addressing 12 GUI errors; existing sprite/tooltip are verified. Startup checks
now require the widget. Land checks pass 24 targets/2,080 scenarios, nine filters
and four negative fixtures; source-boundary checks prove only the pin changed
in the GUI. Both modified Python validators compile. Original log rejection
test reports the known 9 missing-role / 1,967 role-none / 12 pin failures.

Evidence, exact paths and commands: plans/land-ai-implementation.md, first live-log
repair section. Pre-fix sources/log are in ignored backups/land_ai_error_fix_20261126.
Six external Workshop descriptor warnings are untouched; 21 invalid-order and
20 dropped-command warnings need fresh-log assessment before assigning causality.
Next: user restarts, starts fresh, opens Construction and advances roughly a week;
inspect the new log (optional validate_land_ai.py --error-log PATH). No live
clearance is claimed until that log exists.

## Land AI, 1.5x ordinary frontage and mechanized equipment (2026-11-26)

The validation record in this entry predates the first live-log repair above.

Implemented on `Painter-Test`; gameplay balance and engine behavior remain
unverified. Exact files, IDs, native references, commands and limits:
`plans/land-ai-implementation.md`. Supersedes the land-only planning restriction
and pre-change width/mechanized findings in the reconnaissance entry below.

Ordinary terrain is 1.5x installed vanilla (including extra directions); custom
terrain/map assets unchanged. Regular mechanized no longer consumes 50 AT.
Generic infantry is foot infantry with 12/18/20-width stages. Added explicit
mobile/assault roles, 20-width starters, 30-width medium/mechanized armor and
a gated 35-width alternative. Garrison/suppression/specialist templates are
affordable and staged; 24 targets total. New country-scope predicates/policies
exclude Paluush/non-playable countries and add no recurring scripted scans.

Economies below 10 military factories do not request an expensive land arm;
armor-oriented regional economies (10-29) aim for 2 or 4 equipped divisions;
industrial economies sustain armor/mobile forces with guarded mechanization.
Native weights are objectives, not hard training-queue caps. Added replacement/
upgrade-reserve floors, rifle-shortage prioritization and land research bootstrap.
Tank design XP follows force eligibility/inherited armor; basic medium fits
gain radio/three-man turret/medium-gun candidates. Modern-family fits disabled.
Corrected land calendar switch to 104 and neutralized conflicting expensive
doctrine role contributions. Aircraft/naval policy effects and sources preserved.

Validation: land validator passes 24 targets / 2,080 scenarios plus reference,
organization, reserve, module, terrain, encoding and source-boundary checks.
Map validator passes (21,515 provinces / 413 regions); startup validator passes
(56,544 localization keys/layers / 159 modern and 53 basic equipment contexts).
Python compilation and task diff/whitespace checks pass. No CWTools CLI found;
no game/observer campaign run. Baseline was initially clean Git HEAD; six native
files modified, two added, all 4,355 other original native files unchanged.
Next: fresh-campaign checks of field upgrades, 2/4 regional demand transitions,
production/queue behavior and AIFC at 104/108. Aircraft remain deferred.

## AI competence reconnaissance and proposal (2026-11-26)

Historical reconnaissance before the implementation entry above. Proposal:
`plans/ai-competence-proposal.md`. Verified legacy-vs-NSB priority mismatches,
WWII calendar checks, universal motorized infantry targets, a requested mobile
role without a dedicated target group, commented plane/naval design AI and
existing doctrine Force Concentration hooks. Ordinary terrain widths are twice
the vanilla guide values; mechanized consumes 50 AT equipment per battalion.
No modern-tank technology equipment unlock found in active research; proposal
uses existing light/medium/heavy families and excludes `modern_armor`.

Compared online template advice with current units/equipment/tech/OOBs and
installed 1.20.1 primary AI docs. Read-only parser inventory found no unknown
module/category tokens in tank AI prescriptions, including repeated module
containers. All 30 local proposal links resolve; task-scoped whitespace checks
pass. Global diff check reports pre-existing portrait whitespace warnings.
No game, observer campaign, CWTools or balance test performed; numbers are
proposed benchmarks. Descriptor remains supported 1.17.* / version 1.15.*.
Next, if implementation is requested: repair selection/progression and prove
small-country/AUR field upgrades before expanding military profiles. Modular
aircraft AI remains coupled to designer-restoration feasibility.

## Painter script formatting audit and repair (2026-11-26)

Audited 41 painter Python sources plus direct generation gateways. Native Save
now formats only changed Clausewitz containers with actual nesting tabs and
expanded complex definitions. Small inline parameters/lists retain nearby
native style. Shared field insertion uses syntax depth rather than line column.
Formatting runs after span-based edits, before guarded native writes and CLI
output hashes. Earlier claims of exact source-layout preservation are superseded
for edited containers only; tokens, comments, order and unedited scopes remain.

Applied whitespace-only repair to 180 native files using 63 Save manifests as
provenance. Exact token/comment streams and ordered structures match before and
after for every file. Backup: legacy_of_kattail_painter/backups/
painter_script_formatting_20261126_172635_615366. Of 3,307 provenance records,
3,269 resolve; 38 lack sufficient byte witnesses and are not used for ownership.
Second dry run: zero changes. No gameplay values, IDs or localisation changed.

Validation: all 211 tests pass; 11 Python files compile; map validator passes
before and after. Real existing/new spirit dialog Apply/Undo checks passed,
Save forbidden, zero callbacks and 4,325 native source hashes unchanged.
Scoped diff whitespace checks pass. Global diff check retains 933 inherited
portrait carriage-return warnings; untouched portrait areas were not normalized.
No game/CWTools test. Full exact paths, audit, proof and limits:
painter_script_formatting/README.md. Next: restart painter to load formatter.
## National-spirit research and equipment bonuses (2026-11-26)

Spirit dialog now has Modifiers / Research bonuses / Equipment bonuses tabs.
Search/add/update/remove research-category bonuses and equipment stat bonuses,
with explicit immediate/new-variant/native-default instant mode. New equipment
targets default to immediate; existing flags and omitted defaults load unchanged.
Effective catalogs currently provide 139 categories, 393 equipment IDs/type
tokens, and 57 stats from equipment/module definitions, excluding metadata.

Writer edits only changed scalar leaves across repeated native bonus blocks,
preserving comments, unknown/nested fields and untouched variables. Optional
None API inputs preserve their entire family. Apply/Cancel/Undo/Redo/Save remain
atomic. No live game content or localisation changed.

Validation: seven focused tests and full 204-test suite pass; four Python files
compile. Real AUR_one_aircraft_rule_all mapped dialog load/search/Add/Apply/Undo/
Cancel passed with live Save forbidden, no callbacks, 4,324 native hashes
unchanged. Scoped whitespace/diff checks pass. Game and CWTools not run. Exact
files/IDs/native syntax sources/limits: spirit_research_equipment_bonuses/
README.md and verification.json. Next: restart painter and exercise saved bonus
effects in a fresh campaign.

## Air/naval designer reconnaissance and plan (2026-11-26)

Planning only; no game content changed. Inspected branch is `Painter-Test`.
Older branch statements below remain historical. Detailed evidence, proposed
reskins, milestones and validation gates: `plans/air-navy-designer-restoration.md`.

Verified 86 aircraft and 95 naval modules remain. Designer research tabs are
hidden, BBA research and generic plane/naval AI templates are commented out,
and all nine naval archetypes lack slot blocks. Existing aircraft and naval
localisation already establishes jets, nuclear ramjets and railgun warships.

Proposed approach: freeze current module IDs, prove one existing fighter and
frigate, then restore research/default fits/GUI/AI with existing components.
Cruiser equipment says screen while its sub-unit says capital; intended behavior
needs engine verification. Nuclear engine names alone cannot supply endurance;
fixed special equipment remains the initial fallback. No architecture has been
implemented or validated in game. Installed references are 1.20.1, while the
unchanged descriptor declares supported 1.17.* / version 1.15.*.

Validation: read-only source/reference searches and comment-aware module/tech
inventory; Git diff checks and local Markdown-link checks. Live wiki pages
returned 401. No CWTools/game launch, localisation or map edits. Next concrete
action, if implementation is requested: milestone 1 on the intended branch.

## Vanilla modifier catalog and national-spirit picker (2026-11-26)

Fixed the spirit picker/save check treating tooltip categories as scope rules:
army_core_defence_factor and other army/air/production modifiers are available.
Only synthetic military trait stat fields stay excluded from spirit lists.
Shared catalog now expands the engine documentation's actual Modified types,
preserving case, section boundaries, duplicate-template category unions and
custom overrides. Carries precision and Boolean metadata; spirits accept yes/no
for Boolean modifiers. Wonder help correctly labels categories.

Independent audit: 722 fixed + 3,806 parameterized vanilla IDs = 4,528, all present
in catalog and spirit picker. Total catalog 4,581 / spirit choices 4,569 including
custom definitions, excluding 12 military stat fields only from spirit choices.
Validation: 197 tests pass, six Python files compile; real native spirit exact-ID
search/Add/Apply/Undo and trait picker/Cancel passed with Save forbidden, zero
callbacks and 4,324 native hashes unchanged. No live game content edits. Game
effects/CWTools untested; wiki returned 401 and searches had no results, so
installed primary documentation was authoritative. Full paths, primary lines,
coverage and proof: vanilla_modifier_catalog/README.md, coverage.json,
verification.json. Next: restart painter to load the rebuilt shared catalog.

## Flag symbol picker / Small checkerboard (2026-11-26)

Fixed pre-modal validation in FlagLibraryPicker: 1x1 render collapsed eight
checkerboard columns into inverted rectangles, producing the screenshot's x1/x0
error. Uses existing THUMB (144x92) now. No symbol geometry or game data changed.
Mapped two-symbol checkerboard/Small-checkerboard gallery regression passes,
including green 2x-stretched second symbol, background/symbol acceptance and
grab cleanup. All 31 country/flag tests pass; two Python files compile; all 56
backgrounds render at validation size. Exact files/details: painter MODLOG entry
"Symbol picker with small checkerboard background". No engine test needed for
the UI; no engine verification claimed.

## Imperium shared colors (2026-11-26)

Removed Imperium color uniqueness/reserved-gray restrictions from Apply and
Save; the dialog now says Map color. Distinct elements/states may share any
valid RGB while retaining their IDs and tooltips. Earlier uniqueness notes are
superseded. No native data changed. Three Python files compile and all 10 focused
Imperium tests pass, including duplicate/gray Save/reload with distinct pointers.
Details and exact files: katzenartig_imperium/README.md (color policy update).

## Generic Portrait Groups and country/species integration (2026-11-26)

Added Characters > Generic Portrait Groups: 101 reserved species slots and both
special groups. Altarian labels Species_61 dynamically and retains placeholders.
Role/ideology/gender pool editor supports upload/add/replace/remove with 156x210
large and automatically generated 65x67 Ministermaker small TGAs, previews,
atomic drafts/Cancel/Undo/Save. Shared pool changes update group countries while
preserving their unrelated fields. Vacant pool templates persist only when
needed in legacy_of_kattail_painter/generic_portrait_groups.json; native blocks win.

Species creation automatically allocates its matching slot, including placeholder
registrations beyond 100. Fixed native default layout is independent of editable
Species_0. Country Setup selects a group, suggests national species for new tags,
preserves explicit overrides, and moves native tag pools without duplication.

Coupled native repair: corrected 140 Amphibian + 980 Roqualian sprite references
to the existing registered names; all 38 referenced large/small pairs verified.
151 country blocks and original bytes otherwise unchanged. No live species,
country membership, history, localization or image content changed for this task.

Validation: 192 tests pass including 10 new; nine Python files compile. Actual
native mapped UI probe passes, live Save forbidden, no callbacks; 4,328 native
sources unchanged by probe. All 103 groups' large sprite references resolve.
Scoped code/new source whitespace checks pass. Global diff --check flags 416
changed portrait lines with inherited CRCRLF; before/after byte-only prefix
comparison proves no added line-ending damage. No game/CWTools test. Exact files,
sources, audit/recovery: generic_portrait_groups/README.md, native_repair.json,
verification.json. Next: restart painter, choose/upload a pool and country group,
Save and verify generated leaders/scientists/operatives in a fresh campaign.

## Current error-log audit and repair plan (2026-11-25)

Analysis only on actual branch Painter-Test, HEAD a5958d259. Inspected the fresh
local logs/error.log (22:17:30 UTC), installed HOI4 1.20.0.0.8873, companion
text.log and current sources. Classified all 1,526 timestamped records / 1,528
physical lines into 16 families. No game content or descriptor changes.

Major findings: outdated GUI contracts (including two undefined windows),
startup army templates requiring unavailable equipment, missing random name and
scientist portrait pools, ownership/capital/deployment mismatches, 21 overfilled
states, 198 distinct 24-bit flag files and orphaned Sabaton playlists. text.log
expands one collision warning into 3,542 duplicate keys (2,599 differing values).
Six Workshop descriptor warnings belong outside this repository.

Correction to earlier map-validation confidence: the current validator passes,
but its X-crossing scan omits horizontal wrap. Independent current-bitmap scan
finds two seam crossings matching the fresh log's x=4095 region. Earlier
validator pass statements describe the checks actually performed, not proof of
seam correctness. Imperium's earlier empty-scaffold statement is historical:
current user-authored definitions/assignments were observed and preserved.

Validation: read-only classification/count reconciliation, source/reference
checks, flag-header checks, current-state parsing and python -B
tools/validate_map.py (exit 0, qualified by verified seam gap). No game launch,
CWTools or implementation tests. Full ordered plan, exact sources/paths,
acceptance checks and open design decisions: plans/current-error-log-fix-plan.md.
Complete message/key/path inventory and source hashes:
error_log_audit_20261125/inventory.json. All repair milestones remain pending.
Next action: patch the five GUI overrides against installed 1.20, isolate the
inherited ROM scripted GUI, and verify those interfaces in a fresh campaign.

## Katzenartig Imperium elements and mapmode (2026-11-25)

Implemented States > Katzenartig Imperium with reusable, editable objects in the
same definition database as cultures/species. Each has stable ID, unique RGB,
name and fully manual immediate/delayed text. Left-drag assigns whole states;
right-drag/No element erases, Shift picks. Shared edits propagate; native
Undo/Redo/Cancel and guarded Save apply. Real hover previews show delayed text
after 650 ms, substituting [FROM.GetName]. Names, overlay and export supported.

Installed empty native scripted mapmode, two tooltip dispatchers and BOM English
localization. Element color branches are the catalog; base-history variable
lok_katzenartig_imperium_element is the state pointer. No historical elements or
territory were invented; user defines the extent. No runtime world loop.

Validation: 169 tests pass, eight modified/new Python files compile, map validator
passes (21,515 provinces / 413 strategic regions). Real-mod Tk workflow passed
with live Save forbidden and 4,321 native files unchanged; no callback errors.
Task whitespace checks pass; global pre-existing whitespace remains. Game and
CWTools untested. Exact files/IDs and evidence: katzenartig_imperium/README.md,
verification.json and scaffold.json. Next engine check: author an element, paint,
Save, restart game/new campaign and inspect color plus immediate/delayed tooltip.

## Species/culture map colors and optional groups (2026-11-25)

Fixed painter color writes: literal RGB operands only, every matching duplicate
branch, nearest 0.001 native fractions. Culture 103 had three divisors overwritten
by its RGB literals, producing over-range white; restored num_cultures operands.
Culture averaging no longer includes a gray seed; uncultured gray preserved.
Species mapmode now initializes RGBA in both layers, including transparent
no-minority overlay. Altarian 61 remains #9DFFFF (.616/1/1 in both layers).
The user's reported white Altarian appearance has not been engine-retested;
undefined top-layer output is a plausible cause, not a confirmed diagnosis.

No group supports new/existing cultures, correct array/trigger membership
removal/restoration, and preserved authored ungrouped full descriptions. No
native group/history/localization migration was made. Only the two native
mapmode files were repaired with exact guarded backup; user data retained.

Validation: full painter 160 tests; six focused tests after final tooltip change;
four Python files compile. Native-operation interpreter: 62 majority, 62 minority,
102 culture colors all match painter palettes. Real native Altarian/color and
ungrouped culture 8 UI Apply/Undo passed, no callbacks/drafts, live UI Save
forbidden and 4,213 native hashes unchanged. Map validator passes. Scoped task
whitespace checks pass; global retained/user data has pre-existing whitespace.
No game/CWTools check. Details/files/source locations/recovery:
demographic_map_colors/README.md, audit.json, verification.json. Next: restart
painter and HOI4 and inspect Altarian majority/minority rendering and culture 103.

## Map names, geographic seasons, equator and PNG export (2026-11-25)

Display names now remembers state/region/VP families (defaults off/off/on),
independent of numbers and saved-overlay names. Removed both painting/sidebar
and region-form North/South selectors. Hemisphere always follows exact region
area on the bottom-aligned 2:1 main planet (rows 1024..3071, equator y=2048).
Account for latitude starts on and controls only thermal smoothing inside
+/-10 degrees; rainfall remains climate-led. Off-world regions use direct weather
editing, not an invented main-planet hemisphere. Display equator starts off and
is available in every map mode; current-view PNG export includes overlays,
labels/reference line and crops to actual visible map bounds.

Per explicit user request, all 276 recognized main-planet Koppen regions were
evaluated retaining class: 29 weather files updated, including nine hemisphere
corrections. 247 already match at native precision. One recognized off-world EF
region (282) and 136 custom/unrecognized regions unchanged. Only weather blocks
changed; 4,185 protected sources remained byte-identical. Reapplication backup,
region IDs/latitudes and exact hashes are in map_labels_latitude_export/
reapplication.json. Earlier manual-hemisphere instructions are superseded.

Validation: geography 42 tests, full painter 154 tests, modified Python compilation
and map validation pass. Actual native mapped Tk verifies defaults/independent
names/overlay snapshots, no hemisphere controls, latitude form, global equator
and pixel-exact 1055x733 PNG export. Zero callback errors/drafts; live UI Save
forbidden and 4,213 checked native hashes unchanged. Preview inspected; native
readback verifies all reapplied profiles/classes. git diff checks pass. No game
launch/CWTools; current weather remains an editor approximation. Full exact
files/commands, NASA/NOAA rationale and limitations: map_labels_latitude_export/
README.md. Next: restart painter and check changed weather in a fresh game.

## Terrain blend/trees, province categories and popularity repair (2026-11-25)

Applied refinement supersedes the first masked import's four-pixel height blend,
source normals/colors and EU4 gameplay overrides. Matched relief gain 0.622101,
harmonic correction and inward 48-pixel feather blend into native height style;
regenerated normals/native biome colors and added native tree models. Selected
forest tree cells: 460 -> 2,107; jungle: 0 -> 540. All 580 touched land provinces
now match dominant complete graphical terrain; 160 additional CSV corrections.
2,323 protected hashes and exact exterior/alpha/header/palette checks passed.
Province geometry, graphical terrain, rivers and user's railways stayed fixed.

Provinces now contains Victory points, Railways and gameplay Terrain submodes.
VP/railway features retained; terrain paints only native definition.csv fields,
with Shift-pick, native colors, Undo/Redo and guarded Save. Country writer/helpers
use exact 100% totals on the 0.001 grid. Random fills never allocate Gestalt;
manual positive Gestalt remains supported. Repaired MAJ/ANS/KHO plus PAR/SPT/CER
(same live-log failure), changing only popularity numeric values.

Validation: 148 full painter tests, 11 masked-terrain tests and compilation pass.
Native mapped Tk checks passed all three province modes, terrain Undo/Redo and
MAJ/ANS/KHO politics/random/pie readback: zero callbacks/drafts; 4,214 checked
native hashes unchanged; 1,192 hubs retained. Six repaired fixed-point totals
are exactly 100. After the user's subsequent explicit repair request, the two
impossible routes to isolated province 20841 were removed. All other railway
links/levels remain intact; map validation now passes. Recovery/verification:
railway_jump_repair/README.md and audit.json. Earlier validator failures and
protected railways hashes are historical snapshots before this authorized fix.
git diff --check passes. No game launch/CWTools. Full file list, evidence,
commands, audit/recovery and before/after: terrain_refinement/README.md.
Plan: plans/terrain-blend-province-modes.md. Next: restart painter and verify a
fresh campaign's terrain/trees and six countries' popularity pies in game.

## Masked terrain import and state-history supply hubs (2026-11-25)

Completed both current user requests. Supply reader now finds all 1,192 authored
starting hubs across native state history and supply_nodes.txt. The former
map-only overlay missed 1,146 hubs (1,137 on VP provinces). Shared building counts,
state forms and overlay agree. Removing/re-enabling a history or dual-source hub
patches its original source(s), preserves VPs/date blocks/comments and does not
resurrect it on reopen. No native supply/history/VP migration was made.
145 painter tests, 34 geography and 14 railway tests pass; compilation and native
probe passed. All 1,192 icons render and the read-only probe left 4,224 native
source hashes unchanged with no drafts. See painter MODLOG for exact evidence.

Masked EU4 import applied five map files: terrain.bmp, heightmap.bmp, world_normal,
colormap RGB and definition.csv terrain column. 363 existing province terrain
classifications changed. Preserved every province shape/ID/RGB, water/coastal flag,
state membership, city-light alpha and exterior raster pixel; 2,321 protected
hashes verified. Rivers already matched EU4 exactly inside the mask and remain
unchanged. 3,507 EU4 inland-water pixels that are HOI4 land retain existing assets
and land classification to preserve coastlines. Source EU4 files were read-only.
Five importer tests and byte/pixel readback passed; formats/headers/palettes stayed
native. Exact selection, audit and recovery: masked_eu4_terrain_import/README.md,
audit.json and selection.png. Plan: plans/masked-eu4-terrain-import.md.

Map validator before/after still has only two old railway jumps, now at lines
1308–1309 after the user's railway Save (not the previous 893–894). The user's
existing railway edit was preserved. No game/CWTools validation. Next: restart
painter, then inspect terrain/elevation/river appearance and movement in a fresh
campaign. These remain engine checks, not pending file generation.

## Province railways and supply hub display (2026-11-25)

MAP Paint/View Railways has per-province exact level/erase and left-add/right-
subtract gestures with amount, native cap and Do not add new railways protection.
Railway levels are native links: a province click changes touching links and its
display reports the highest level. New routes need neighboring painted points;
no routing through unpainted land, as explicitly clarified by the user. Preview/
Save compact equal-level links into simple native paths without changing the
network. No metadata, new hubs or native live-file changes were made.

Display supply hubs uses the existing native hub sprite in all modes/overlays.
141 full tests and 13 railway tests passed, including actual Tk gestures, source
preservation, guarded fixture Save/reload, topology/rule cache changes and Undo.
Compilation/scoped whitespace passed; global whitespace remains pre-existing.
Native UI: 5,595 links/5,259 railway provinces, all 46 hub icons, 4,224 source hashes
unchanged, no callbacks/remaining changes. Warm redraws about 40–45 ms.

Known blockers in data, preserved: map validator's two old non-neighbor jumps
(20839–20841, 20841–19461), plus two existing links across explicit impassable
borders (12662–12701 and 13081–13092; adjacencies.csv lines 39/32). New bad links
are rejected. No engine/CWTools check. Next: restart painter; verify resulting
supply/railway behavior in game after an intentional Save. See painter MODLOG and
plans/railway-painting.md. Older deferred-route proposal is now partly superseded.

## Koppen preset painting (2026-11-25)

MAP > Strategic regions has Paint Köppen, a searchable colored left preset list,
and Southern hemisphere (off = North). Click/drag writes complete 12-month native
weather profiles per touched region, including sea-only regions. Shift-click picks
the exact preset and hemisphere; custom weather keeps the current brush. Disabling
restores region edit/assignment. Each preset explicitly includes all nine native
weather fields, with climate-appropriate zeros; existing weights were retained.
Weather painting replaces custom weather but preserves all other region fields.
No climate metadata, game IDs or live native source changes in this task.

31 geography tests and 128 full-suite tests passed; Python compilation and scoped
whitespace checks passed. Native mapped Tk probe passed with live Save forbidden:
4,224 source hashes unchanged, no callback errors or unsaved changes. Fixture
Save/reload, source BOM/CRLF, Undo/Redo and all 60 profiles were verified. Global
whitespace check has pre-existing state-history issues; map validator has only
the known railway jumps at lines 893-894. No game launch/CWTools. Next: restart
the painter; in-game weather still needs checking after an intentional Save.
Details and exact paths/commands: legacy_of_kattail_painter/MODLOG.md.

## Arithmetic precision, building arithmetic and native text colors (2026-11-25)

Resources/population and both state/province building heatmaps now share per-mode
arithmetic controls and Precision range (%). Zero is exact; positive ranges draw
uniform nonnegative integer operands inside the inclusive percentage interval,
once per target per stroke. Reverse gestures subtract/divide sampled operands;
zero division is rejected and integer results round half-up. Resource arithmetic
now also returns whole numbers; precise resource entry retains decimal support.
Normal building clicks remain +/-1 when arithmetic is disabled. Native level,
coast/facility/scope checks still apply, with unchanged targets on failure.

All existing Name color selectors (cultures/groups/species) now discover native
and mod global textcolors, respecting file replacement and case-sensitive IDs.
The current effective table contains 37 codes. Searchable colored rows, swatches
and live name previews update with typing/paste and selection. Preview uses global
RGB, excluding font-local overrides. No color metadata or native GFX changes.

Focused geography and selector suites passed (27 and 10 tests). Native alpha-zero
UI checked all four arithmetic modes, all three color forms with 37 choices,
preview changes, group color Apply/Undo and no callback errors/drafts. All 2,097
checked native source hashes stayed unchanged; live Save was forbidden. Final full suite: 124 tests passed; compilation and whitespace checks passed.
Map validator retains only the two known railway errors; see painter MODLOG. Deferred railway editor proposal
is in legacy_of_kattail_painter/PLAN.md; no railway implementation in this task.

## Categories, resources/population, overlays and summaries (2026-11-25)

States now offer native category create/edit/paint with native color swatches,
shared-slot used/total labels, red over-capacity and faint yellow full stripes.
Capacity is explicitly a static category/state-file check before runtime country
modifiers. Resource/population gradients support precise entry and per-state
Add/Multiply gestures (right-click subtract/divide), clamp at zero and reject
zero division. Population rounds half-up to whole people. Resource colors match
the requested palette. Resources can stripe states whose distinct positive type
count is strictly greater than the entered threshold, including in saved overlays.

Save for Overlay stores one immutable session configuration, rendered against
live drafts at the current camera; opacity and Display numbers affect the shared
raster renderer. Number labels reuse bounded text tiles (16 MiB/4096 entries).
COUNTRIES Summary reports current owned-state starting population/factories/
resources without edits. Strategic regions can color exact native weather matches
to the editor's 30x2 Koppen-inspired presets, with N/S markers and custom gray.
Matching does not store metadata. Category writers use existing native files.

120 tests passed, including fixture Save/reload, real form transactions, strict
resource-type thresholds and arithmetic/overlay edge cases. Native alpha-zero
Tk probes passed across 13 categories, 20 state buildings, 10 resources, climate
matching, country Summary, Undo and Cancel. 3,229 native source hashes stayed
unchanged; no drafts remained and Save was disabled. Warm redraws measured
36.8 ms category, 28.9 ms population, 35.9 ms buildings and 18.4 ms resources on
this machine. Map validation still has only the existing railway errors 893-894.
No live Save/game launch. See painter README/MODLOG for scope and checks.

## Country preview/save consistency and building map modes (2026-11-25)

MAP Paint/View now includes States, Provinces and Strategic regions. States and
Provinces have building submodes with scope-filtered localized palettes, count
heatmaps, positive-only numeric labels and left/right add/remove drag strokes.
All 20 native state-scope building types are listed (shared and nonshared), plus
10 province types; railway routes stay separate. Caps/coasts/placement/group rules
use the existing native state writer. Middle-drag pans. State/region forms open
directly from their map modes; region assignment transfers whole states.

Country color reading now includes draft-only native files and tag/path cache
signatures. Existing duplicate color overrides and UI-color fields synchronize
for the edited country. Apply always writes the entered popularities and refreshes
form/preview from the applied native values. Pie legend percentages are exact and
its layout accommodates all entries. Decimal percentages remain supported by the
installed effects documentation; no integer-only conversion was introduced.

113 full tests pass; 28 country tests passed again after adding an owner-map pixel
assertion. Native UI checked country Apply/Cancel/readback, 20/10 building lists,
once-per-stroke increments/decrements, no zero labels, region controls, matching
boundaries and disabled irrelevant paint scope. Final building redraws were about
50–52 ms locally. Native source hashes stayed unchanged and probes left no drafts.
Compilation and whitespace passed. Map validator still reports only the known
railway errors at 893–894. No live Save or game launch; details in painter MODLOG.

## Layered flags and country overwrite confirmation (2026-11-25)

COUNTRIES > Flags now has live color swatches/paste updates and up to eight symbol
tabs, independent colors/outlines/size/position/stretch/tilt, numeric/slider input
and hit-tested preview dragging. There are 56 backgrounds (39 added). Galleries
preview the full stack, outlines are procedural, and caches stay in memory.
Saved native flag images remain flattened; no persistent layer metadata files.
Unused-tag creation with existing definition/history sources now asks Yes/No,
including empty files; approval reuses filenames/preserves unrelated history and
stages guarded Save. Declining changes no drafts and leaves the form open.

107 painter tests passed. Native mapped alpha-zero UI checked eight actual masks,
all 56 patterns, layered galleries, 1000x730 country layout and Cancel. Cached
eight-symbol preview measured about 91 ms locally. Country/tag/flag source hashes
and drafts stayed unchanged. Python compilation and scoped whitespace checks
passed. No live Save or game launch. Details: legacy_of_kattail_painter/MODLOG.md.

## Country popularity helpers (2026-11-25)

COUNTRIES > Parties & popularity now has random allocation to remaining blank/zero
ideologies (preserving positive entries) and proportional Normalize to 100.
All-zero weights normalize to equal shares. Exact apportionment avoids rounding
drift; both actions update fields and pie together and use existing Apply/Save.
Twenty country tests pass, including four new arithmetic/actual-button tests.
No native data or identifiers changed. Details: painter MODLOG.md.

## Native state/region editors and VP layer (2026-11-24)

On Painter-Test: MAP > States / regions / VPs, sidebar/library and map
double-click entry points now edit state names, native attributes/resources,
shared/nonshared/province buildings, ownership and demographics. Regions move
whole states, reject empty regions and split/unassigned states, and edit names,
naval terrain and weather. Vanilla weather import and 30 editable Köppen-inspired
North/South presets are available. VPs have a gradient map layer, zoomed labels,
map placement/edit/remove and alphabetical base-name localization consolidation.
All data uses existing native files; no painter metadata. No reshaping, railway
route generation or map spawn generation. Restart the painter to load the UI.

All 98 painter tests pass. Isolated model/form tests cover Save/reload,
BOM/versions/comments, unknown/dated
history, building constraints, supply nodes, whole-state transfers/Undo, presets,
vanilla import, VP sorting/conflicts/variants and nested Cancel. Native alpha-zero
mapped Tk checked the three forms, map handoff/grab, minimum-size weather controls,
252 viewport VP items, all 1,902 state rows and unchanged state/region/English-loc
source hashes. Native audit: 413 regions, 1,552 VPs and 4,791 valid weather periods.
Map validation still has only the known railway errors at lines 893–894. No live
Save, game launch or CWTools claim. Exact files/commands: painter/MODLOG (full path
`legacy_of_kattail_painter/MODLOG.md`). Next action: user authoring and game checks
after saving desired edits; no implementation blocker remains.

## Visual flag background/emblem pickers (2026-11-24)

COUNTRIES > Flags arrows, entry double-clicks and Browse buttons now open visual
thumbnail galleries with a large full-flag preview. Current colors/tint/size,
name/code/fuzzy search, source filters, keyboard controls and Cancel/accept are
supported. Rendering is lazy and batched; caches are bounded in memory. No new
assets, native game IDs, data/cache files or writer changes. Restart to load it.

83 tests pass, including three new Tk gallery tests over 1,004 choices. Native
mapped Tk verified 346 emblems (35 visible thumbnails, zero failures), all 17
backgrounds, minimum-size preview layout, arrow callbacks, selection/cancel and
parent grab restoration. Country drafts and checked native source hashes stayed
unchanged. Compilation/whitespace passed; no screenshot review or live Save.
Exact files and commands: legacy_of_kattail_painter/MODLOG.md.


## Native country editor (2026-11-24)

On Painter-Test, added COUNTRIES create/edit with seven tabs: setup and capital
map pick; live party-popularity pie; ideological name/DEF bulk copying/article
helpers; native flag import/design with all/undefined copying; linked character
leaders; starting techs; national spirits/modifiers and vanilla/mod icon library.
17 recolorable flag backgrounds, independent emblem tint, existing Stellaris/EU4
emblems and native reusable DDS mask import are available. New countries register
native definitions/history/flags; Owner palette/library entry points and a Paint
on map button work. No country/flag/spirit JSON/data sidecars are created.

Edited country species/attributes live in country history as native ideas.
Game-consumed lok_country_species_defined_in_history and
lok_country_attribute_defined_in_history flags guard original startup defaults.
Selected attributes reuse native scoped research-bonus templates; untouched tags
keep the previous defaults. No new world loops or global history migration.
Existing character roles/recruitments, dated/conditional setup, unknown fields,
localization BOM and tech/equipment ordering are preserved. Forms support grouped
Undo/Redo/Cancel and native guarded Save.

Validation: 80 tests pass; compilation and scoped whitespace checks pass. All 198
native histories load, with 273 registered tags. Native alpha-zero Tk probes
covered all country tabs, flag/name bulk actions, emblem tint, leader/spirit
creation, icon previews, capital pick/Escape, Apply/Cancel/Undo/Redo and new-country
Owner painting; all 14,521 checked native file hashes stayed unchanged. A full
20-native-file Save/reload fixture passed without a character metadata file.
Guard probe left the other 197 country law setups unchanged. Two existing railway
validator issues remain at lines 893-894. No game/CWTools/screenshot validation.

Restart the painter, open COUNTRIES, edit or create, Apply, then Save. Full source
paths, native destinations, references and limits: legacy_of_kattail_painter/MODLOG.md.
Earlier unrelated working-tree changes and the separate culture/species/wonder
catalog-authoring save/reload milestone are preserved; this does not close that
separate follow-up.


## Painting performance (2026-11-24)

Optimized the existing MAP painter using EU4's viewport rendering pattern.
Only visible pixels plus a pan margin are colored; geometry, static palettes,
country colors, validated catalog parses, Tk images and wonder icons are cached.
Brushes edit immediately; redraw/inspection/status share a 25 ms frame queue,
flushed on release. Repeated motion in painted states skips brush work. Native
catalog existence checks are no longer repeated per province. Undo remains as
before, and caches are bounded and memory-only.

Same-run warm redraw at 25% zoom: culture 170.44 -> 17.75 ms, species
281.82 -> 26.27 ms, owners 251.32 -> 25.75 ms, wonder 211.37 -> 15.64 ms.
Methodology/limits and exact changed paths are in the painter MODLOG.md.
67 fixture tests and compilation pass. Native alpha-zero Tk probes verified all
nine views, pixel-exact viewport/zoom/pan/boundary rendering and actual paint,
release flush, Undo/Redo, discard and fit. All 14,521 checked native file hashes
stayed unchanged. Map validation still reports the two existing railway links on
lines 893-894. No engine/CWTools/screenshot review or game identifiers changed.

Restart the painter to use the optimization. The separate culture/species/wonder
catalog-authoring milestone still needs its full save/reload verification; this
performance task verifies rendering and painting, not every authoring workflow.


## Trait database and commander randomizers (2026-11-24)

Added CHARACTERS / Trait database with General, Admiral, Political advisor and
Other unit views. Reads installed vanilla and mod trait folders; shows origins,
active/overridden definitions and name/ID search. Current data: 3,960 definitions,
1,695 active, 775 searchable modifiers. Native modifier docs/custom definitions
and English localization supply labels/categories. Vanilla is inspect/clone;
file constants resolve on cloning. Mod definitions edit in place. New user traits
write alphabetically to the appropriate common/unit_leader/lok_traits.txt or
common/country_leader/lok_traits.txt and BOM English strings to
localisation/english/painter/traits_l_english.yml. No live dummy traits created.

Military role dialogs roll base skills from current level with active skill
bounds/defines (vanilla 4 + 3*(level-1)), keep level, and roll a chosen count of
generic vanilla traits. Add/replace modes preserve custom/status/scripted traits
and avoid incompatible/unavailable/restricted choices. Field marshals can carry
general traits, matching 25 existing mod cases. All rolls stay local until Apply;
Cancel/Undo/Save guards hold across trait and localisation edits. Existing
character/portrait edits from save_20261124_172934_590513 are preserved.

Validation: 61 fixture tests, compilation, native hidden-Tk source/catalog/
randomizer/editor checks and read-only real verification. All 10,864 current
source hashes unchanged during checks; four pre-existing OOB brace errors remain.
Unchanged view refresh 0.1–0.2 ms, warm role 0.110 s, skills 0.024 s, traits
0.0044 s measured. Changed-code whitespace checks pass. Whole diff still flags
existing common/characters/LOK_eu4_import_characters.txt:35 whitespace.

Historical character migration audit is now stale after the existing save:
portrait GFX, character metadata and English character localisation differ.
Do not revert those authored edits or rewrite the old snapshot to claim a pass.
No live game sources/assets written by this task; future trait files are created
on user Save. No in-game/CWTools/screenshot validation. Exact files/commands and
source references: legacy_of_kattail_painter/MODLOG.md and
plans/trait-database-randomizers.md. Next: restart painter; test saved traits and
tooltips in a fresh game. No editor implementation blocker.

## Painter performance and localized selectors (2026-11-24)

Optimized character-localization prefix matching (removed the measured 87.6
million comparisons), targeted cache invalidation, per-file parsing/catalogs,
batched role edits, unchanged identity and bounded decoded/Tk portrait caches.
Profiled identity apply went from 53.463 s to about 0.52 s; save preparation
29.209 s to about 0.20 s (profiling overhead included). Actual Tk military-stat
apply 0.0256 s, refresh 0.0338 s, warm character/role dialogs 0.190/0.131 s.
First role dialog still loads native names once (1.078 s measured).

All dropdowns accept typing. Localized names precede IDs in parentheses;
alphabetic name/ID ordering, both-field matching, accent/case normalization,
fuzzy suggestions and keyboard/mouse selection share ChoiceBox. TraitChoices
supports multiple localized traits. Country/portrait galleries, nation/tag
filters and map/source/emblem lists use names/IDs consistently. Stored values
remain raw native IDs. New portrait tags can still be typed directly.

Validation: 51 tests, native hidden-Tk interactions with zero callback errors,
Python compilation, original character migration audit and real-data map/tool
checks pass; all 10,863 checked source hashes unchanged. Four pre-existing OOB
parse errors remain. No game content or assets modified for this optimization.
Exact files, commands and measurements: legacy_of_kattail_painter/MODLOG.md and
plans/character-performance-selectors.md. Reproducible read-only benchmark:
`python -B legacy_of_kattail_painter/benchmark_characters.py --profile`.
Next: restart the painter. No remaining implementation blocker; no in-game or
screenshot validation claimed. External source edits still require reload.

## Character workspace and Ministermaker (2026-11-24)

Implemented on Painter-Test: MAP retains existing painting/tools; CHARACTERS has
localised-name/nation galleries, 284 characters (12 unrecruited), native repeated
roles/traits/stats/recruitment and description/credits editing. Independent
portrait library contains 2,565 large/small pairs, arbitrary three-character
tags, additional linked variants and per-native-slot assignment; pair creation
also works inside character editing. Drafts, nested Cancel, Undo/Redo and guarded
Save cover new text/JSON/localisation and binary assets with backup/rollback.

Applied alphabetic tag/neutral-name character localisation and portrait GFX
organisation. All 51,295 English values and 284 character identities/recruitments/
roles preserved. Moved 726 large/source + 682 small original assets; every byte
hash matches. Added 42 derived small portraits, reused two authored images.
Generate small portrait exactly matches the supplied Ministermaker main script
(37x51, 5 degrees, centred 65x67, original border at 8,1), including pixel parity.
An initial overwrite of two small originals was caught/restored from backups;
the regression fix reuses existing art and guards destination collisions.

Validation: 42 fixture tests, 12 Python compilations, read-only audit of 2,869
paths/backups, repeated-Save idempotence, hidden Tk sorting/filter/layout/generator
Apply/Save/reload/Cancel checks pass. Real-data read-only checks preserve 10,863
hashes. Localisation analyser has identical pre/post 2,285 missing-key sets.
Exact paths, identifiers, backups and commands: legacy_of_kattail_painter/MODLOG.md
and plans/character-refactor-audit.json / character-workspace-files.txt.

Limits: five pre-existing generic source textures and ten character sprite
references remain unresolved in available indexes; four existing OOB parse errors
remain. No in-game/CWTools or screenshot validation. No state/map topology work
belongs to this change; concurrent duplicate-history cleanup is preserved below.
Next: restart painter; verify portraits and edited roles in a fresh game.

## State-history duplicate cleanup (2026-11-24)

Current branch verified as Painter-Test. Audited all 1,902 state files and repaired
46 duplicate-history files: removed 39 second ZZZ blocks and merged seven
same-owner blocks (151, 284, 556–559, 953), preserving unique VPs/buildings/claims
and later overlapping building values. All states now contain one history.
Existing edits, state demographics and root data are preserved. One trailing
space in state 557's province list was removed to pass diff validation.

Validation: all state files parse; 1,856 untouched hashes match; all seven merged
VP/building maps and 39 primary histories match originals. Four regression tests,
Python compilation and diff checks pass. Map validator now rejects duplicates;
its only remaining errors are the pre-existing railway links at lines 893–894.
Importer state reader now also rejects duplicate/missing histories. No game test.

Correction to the earlier EU4-import validation note below: that verifier selected
only the first history and did not prove uniqueness. Earlier hashes/counts describe
its snapshot; they are not a current validation after user edits and this cleanup.
50 files have other repeated root resources/scalars, intentionally left unchanged.
Full results/exact paths: state_history_audit/README.md, audit.json and files.txt.
Next: in-game ownership/building check; no duplicate-history implementation blocker.

## EU4 nations in ZZZ territory (2026-11-24)

Installed on Legacy-of-Kattail-Main: 39 countries receive 320 former ZZZ states;
84 remain ZZZ. Reused 34 identities (12 dormant), with LRN -> LAK and NOV -> NFS;
new tags ELC/HIV/INT/MAG/WMD. User explicitly retained all states and excluded
Meogartha. Added missing histories/source leaders, native-sized source flags,
source colours and country species laws. Preserved existing country history/text,
state demographics, all map data and unrelated working edits.

Validation: importer verification passes 631 game output files and 12,102 protected
files. 320 states match originals outside owner/core changes; 234 flags pass exact
pixel/dimension checks. 82 new localisation keys are unique and BOM/header pass.
Localisation analyser's pre/post missing-key sets are identical (2,285); Python
compilation and diff checks pass. Map validator still reports only the existing
railway errors at 893-894. No CWTools executable or in-game validation.

Limits: whole-state geographic approximation; WMD uses its only assigned state 331
because its source capital does not overlap eligible land. Missing histories use
an explicit small starting baseline; unrelated/missing OOBs become an empty OOB.
No force/balance or mission conversion. Existing authored country names prevail.

Exact paths, country mapping, source provenance, validation and recovery:
`eu4_zzz_import/README.md`, `files.txt` and `audit.json`. Tool:
`tools/import_zzz_from_eu4.py --verify`. Originals:
`work/zzz-eu4-import/before/`. Next action: fresh campaign/startup-log check.

## Species invariant, boundary toggles and region brushes (2026-11-24)

Completed on `Legacy-of-Kattail-Main`, based on `ee25bc98`:

- Equal majority/minority species now clears the minority to 1000 in shared
  setters, load/normalisation, raw source edits and the pre-save hook. Majority
  1000 is rejected because it denotes None, not a species. Corrected the three
  existing equal pairs: 447 (1), 888 (44), 1040 (0). Only each minority changed;
  originals are in legacy_of_kattail_painter/backups/save_20261124_104605_259819/.
- Independent boundary toggles draw province/state/strategic-region lines at
  1/2/3 screen pixels. They are off by default and cached at the current zoom.
- State/Strategic region scope applies to culture, majority/minority and owner
  brushes. Region membership comes from map/strategicregions, not country tags
  or a hard-coded state list. Each regional action is grouped for undo/redo,
  deduplicated across a drag and rolled back completely if an edit fails.
  Split states block region painting before any changes. The current 413
  regions have no split states or ambiguous province memberships.

Validation: all 24 fixture tests and four Python compile checks pass. Exact
boundary pixels and width after zoom, source/Save invariant, region membership,
owner/demographic brushes, grouped undo, exclusions, split-state rejection and
failure rollback are covered. Real-data Tk checks passed all toggles, all eight
views, normal/minimum layouts, region 1's five-state painting/undo/redo and raw
source auto-repair. `verify_real.py` passed 1,026 mask-size renders and 10,786
unchanged source hashes during UI-only checks. Existing EUL/GAL/KKN/KTZ OOB brace
errors remain. Map validator before/after has the same railway errors at 893-894;
no map files or localisation changed. Full diff and encoding reviewed.

Next action: restart the painter, select Paint scope and boundary checkboxes.
No new implementation blocker; no in-game validation or screenshot review is
claimed. Map memberships are startup snapshots; restart after topology edits.
Exact changed paths and commands are in legacy_of_kattail_painter/MODLOG.md.

## Persistent state painting and demographic migration (2026-11-24)

Completed on `Legacy-of-Kattail-Main`, based on `a8d83c64`. This supersedes the
read-only limitation in the earlier interface-alignment entry below.

- Applied initial demographics to all 1,902 state-history files and removed
  1,655 startup assignment statements from `common/on_actions/LOK_on_actions.txt`.
  All original culture order/values, majority and minority values are unchanged.
  Four three-culture states (894-897) retain all entries. Runtime `state_cultures`,
  `species`, `minority`, global culture-group catalogs, country species ideas and
  subsequent gameplay/derived-modifier effects are preserved.
- Painter now supports Save/Ctrl+S, exact-byte external-edit checks, source
  backups and rollback for write failures. Source-field drafts also save. Flags
  remain session-only. Backups/bytecode are excluded by the painter's .gitignore.
- Left palette lists named cultures/species/countries with defined-colour swatches.
  Culture has Set/Add/Remove; species has independent Majority/Minority brushes
  and No minority (1000). Species rendering overlays minority-coloured stripes.
  Shift-click picks the assignment and suppresses painting for that gesture.
- Actual map-mode definitions supply 101 culture colours and 61 species colours.
  Named culture 102 (Katzenurkisch) has no defined colour; it remains selectable
  with a labelled grey fallback. All currently assigned IDs have defined colours.

Validation: 16 fixture tests pass, covering save/reload, stale-source rejection,
rollback, BOM/newlines, migration application, exact pixels/stripes and existing
functionality. All seven changed/new Python files compile. Full live-state checks
prove one demographic block per state, exact initial-value equality, preserved
BOM/newlines and identical state text outside the inserted blocks. Surviving
startup syntax trees retain all unrelated effects and ordering.

Real-data checks exercised palettes (102 cultures, 61 majority/62 minority
choices), actual province painting, independent species fields, undo/redo,
all eight views and normal/minimum layouts. `verify_real.py` passed 1,026 mask-size
renders and 10,786 unchanged source hashes during UI-only checks. Four existing
EUL/GAL/KKN/KTZ OOB brace errors remain. `git diff --check` passed. Map validation
before and after reports the same two railway errors on lines 893-894; no map,
localisation or binary graphics files changed. No CWTools executable was found.

Original migration backups:
`legacy_of_kattail_painter/backups/migration_20261124_101441_420939/` (all 1,903
original sources). Exact changed paths are in `plans/painter-editing-files.txt`;
commands/results are in the painter MODLOG.md.

Next action: restart the painter and use Paint > select entry > click/drag > Save.
Fresh-campaign engine validation of state-history initialisation remains pending;
no game launch or screenshot inspection is claimed. Migration runs earlier than
the removed startup assignments, so static equality does not prove timing
equivalence with arbitrary earlier startup effects.

## Painter interface alignment (2026-11-24)

Current branch verified as `Legacy-of-Kattail-Main`. The older sections below
describe work on `jublio-system-backport`; their branch/validation statements are
historical, not a verified status of the current branch.

Changed `legacy_of_kattail_painter/painter.py` to follow the EU4 painter's native
ttk light styling, compact toolbar, left sidebar and dark map canvas. State
controls moved into a scrollable sidebar tab; map/source/flag tabs remain.
Flag previews resize without changing native flag dimensions or mask tinting.
No game scripts, map data, export behavior or game identifiers changed.

Validation: Python compilation and all 11 existing fixture tests passed.
`verify_real.py` exercised real-data Tk controls, demographic drafts, undo/redo,
source filtering and flags; 1,023 renders passed and 10,786 source hashes stayed
unchanged. Additional live Tk geometry checks passed at 1500x900 and 1050x680,
including all tabs, all eight views, state scrolling and preview aspect ratio.
Native `vista` theme was retained. Screenshot inspection was unavailable because
the desktop helper required a usable `CODEX_CLI_PATH`; no screenshot review is
claimed. No game launch was performed.

`python -B tools/validate_map.py` reports railway non-neighbor links on lines
893-894 (20839/20841 and 20841/19461), matching the earlier diagnostic notes.
Map files were untouched. The real-data parser still reports excess closing
braces in EUL/GAL/KKN/KTZ OOBs, already documented in the painter README.

The painter folder was already untracked before this task. Next action: restart
the painter to load the new interface and review its appearance on the user's
display. No implementation blocker remains.

## Jublio system backport (2026-11-04)

Branch `jublio-system-backport`, based on `3abc65d2`. Installed in the working tree, not committed.

**Done:** map grown to 4096x3072 with EU4's solar system chart in rows 0..887; 12 new bodies;
18 Doughland nations at their 100 AKA borders; 11 NPC planet tags; 10 terrains; 12 continents.

**First launch (2026-11-04):** reached nation select, showed a map error warning, then crashed at
game start. Six map errors were logged; all are fixed in the current build.

**Validated (static only):** `work/legacy-kattail-hoi4-space/check_stage.py` passes, including
rules taken from that `error.log`. `tools/validate_map.py` reports the same 2 issues as before the
change, both in `railways.txt` lines 893-894.

**Not validated:** the current build has not been launched, so the crash fix is unconfirmed.
Rendering, AI behaviour and balance are unknown.

**Next action:** launch once and read `error.log`.

**Not done:** space programme decisions for the new bodies; superregion map mode entries;
per-culture state names; final flags.

Generator and full notes: `universal-modder/work/legacy-kattail-hoi4-space/` (`MODLOG.md`). It
reads a pristine export of git HEAD, so re-export it if HEAD moves.

## Conquest release fixes (2026-11-04)

Same branch, uncommitted, independent of the Jublio work. Changed `decide_fate_of_nation`,
`return_occupied_cores_to_puppet`, `lok_peace.1` and `lok_create_blank_occupation_puppet`; added
`common/scripted_triggers/lok_peace_triggers.txt`.

**Validated (static only):** braces and line endings checked, diff reviewed. Not launched.

**Next action:** in game, have two nations carve up a third and release, then check each puppet's
cores match its own land. Then puppet a nation, take more of its land, and confirm only "Return
Territories" shows.

**Unverified:** whether `FROM` keeps its value inside `create_dynamic_country`; what the engine does
when the dynamic tag pool runs out (a failure is only written to `game.log`).
