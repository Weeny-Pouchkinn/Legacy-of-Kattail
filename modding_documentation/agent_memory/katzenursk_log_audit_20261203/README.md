# Katzenursk playtest: log catalogue and proposed repairs

Audit date: 2026-12-03. **Investigation only; no gameplay files changed.**

## Evidence and limits

The session is the native local log set under
`C:/Users/elowi/Documents/Paradox Interactive/Hearts of Iron IV/logs`, written
17:45–18:48 on 2026-12-03. No separate attachment was visible in the request.
The session starts gameplay at **102.7.22.11**, and `system.log` reaches
**107.5.31.08**. This is not evidence that the campaign's earlier events worked.
`game.log` records Katzenursk Confederation repeatedly (first at line 77) and its
nuclear/occupation events. The submarine failure explicitly identifies current
tag `KUS`; this run does not establish the dynamic-tag civil-war outcome works.

Audited checkout: `new-muno-xenon`, HEAD `7f2a8e1cb`, with substantial pre-existing
working changes. This differs from the branch named in root AGENTS.md. No branch
switch or cleanup was performed. Engine build hash in `code_revisions.log`:
`0fd124c534f1df0b50df6cb8c2714bd8660c0c2a` (timestamp 2026-11-25).
Current installed engine documentation was consulted for effect/trigger scopes.
The log does not identify a complete active mod list. Files absent from this
checkout are separated below; their exact provider is not established.

Raw logs were snapshotted without changing the originals to
`C:/Users/elowi/AppData/Local/Temp/lok-katzenursk-audit-20261203/`.
All `error.log` line citations below refer to that snapshot, not the older
repository `errors.txt`. [evidence.json](evidence.json) preserves input hashes,
counts, exact messages, first/last occurrence locations and times.
[catalogue.csv](catalogue.csv) lists every distinct exact message and its count.
Neither artifact treats each repeated entry as a separate defect.

| Measure | Count |
| --- | ---: |
| Physical error-log lines | 12,126 |
| Timestamped entries | 12,078 |
| Startup entries (`no_game_date`) | 157 |
| Entries with a game date, including history setup | 11,921 |
| Distinct exact messages | 229 |
| Catalogue groups, including warnings/information | 35 |

The 48 remaining physical lines are `create_unit` payload continuations.
The three most frequent messages (`_small`, retirement scope, missing occupation
target) total **10,421 entries / 86.3%**. Retirement errors are a single burst at
102.10.10.01, not 4,465 separate daily incidents. Error volume does not measure
gameplay severity or establish a crash. `graphics.log` additionally contains
18 river diagnostics, catalogued with M-01 below but excluded from these totals.

Priority: **P1** broken gameplay/setup, **P2** incomplete behavior or major UI
defect, **P3** compatibility/cosmetic triage, **Info** no justified script change.
“Confirmed” means log plus matching current source; it does not mean a fix has
been engine-tested. Candidate causes are explicitly labelled.

## Katzenursk and shared systems encountered by the player

### K-01 — P2: Nekaston integration applies compliance to ineligible states (2)

At 103.9.8.01, error.log **7895–7896** reports Northern Nekaston and Akiba “does
not have resistance” for `add_compliance`.
[KUS_unification_of_solakean_felines](../../../common/national_focus/KUS.txt#L6295)
iterates NEK cores and checks control alone before `add_compliance = 20`
([line 6324](../../../common/national_focus/KUS.txt#L6324)). A controlled state
need not support resistance/compliance. **Confirmed** invalid applications; the
other eligible state rewards and decision unlock are not proven to fail.

Proposed fix: require acting-country ownership/control and `has_resistance = yes`
for the compliance effect. Preserve the completion-based unlock of
`KUS_katzenify_nekaston_state`; it exists and is not the cause of these errors
([decision line 34](../../../common/decisions/KUS_katzenursk_decisions.txt#L34)).
Apply the same eligibility guard to resistance/compliance changes in the sibling
`KUS_we_can_learn_from_them` reward ([line 6264](../../../common/national_focus/KUS.txt#L6264));
keep its productivity/coring benefits outside that guard. The sibling failure
is a source-derived risk, not an observed completion in this session.

Test: complete each alternative with a mix of core, occupied and non-resistance
NEK states; inspect actual rewards and decision availability. Engine reference:
`documentation/triggers_documentation.md:4701–4708` (`has_resistance`).

### K-02 — P1: Ensure We Can Strike Back cannot create its two submarine lines (2)

At 104.4.8.01, error.log **8103–8104** says KUS has no
`ballistic_submarine_1` equipment variant created by KUS. Both
`add_equipment_production` calls in
[KUS_ensure_we_can_strike_back](../../../common/national_focus/KUS.txt#L6598)
request this type without ensuring a design exists
([line 6610](../../../common/national_focus/KUS.txt#L6610)). Availability checks
only path/civil-war status. **Confirmed** reward failure. The log proves the
missing variant; it does not prove whether the technology was researched.

The enabling technology is
[`heavy_submarine`](../../../common/technologies/naval.txt#L1472), currently
locked behind the naval special-project system. A research bonus alone does not
create a design. This confirms the concern left open in the earlier static audit.

Proposed fix: guarantee a usable locally owned submarine design before starting
the two lines, retaining the existing half-completion/one-ship rewards. The engine
supports `create_equipment_variant` with `allow_without_tech = yes` for an early
prototype reward; use a valid module layout, then point the lines at that design.
Reuse existing naming conventions; no new lore is required. If the intended
design instead requires prior research, gate the focus on the relevant unlock
and still ensure its design exists. That alternative delays this branch and
therefore needs an explicit gameplay choice.

Preferred proposal is the guaranteed prototype, preserving the existing early
reward. Test without technology, with technology but no design, with an existing
design, and as a dynamic Katzenursk. Verify two actual production lines and
completed ships; a tooltip is insufficient. Engine references:
`documentation/effects_documentation.md:1208–1228,3070–3083`.

### K-03 — P1: nuclear-strike world-tension effects run in state scope (124)

Error.log **8048 onward**, first at 104.2.3.20: 99 fission and 25 fusion
`add_threat` invalid-scope entries. In
[`fire_thermonuclear_salvo`](../../../common/scripted_effects/LOK_scripted_effects.txt#L2554),
the target-state block correctly contains troop damage but also contains the
country-only threat effect ([line 2564](../../../common/scripted_effects/LOK_scripted_effects.txt#L2564)).
**Confirmed** loss of these scripted tension increments. The log does not show
that the strikes or damage failed, nor establish the total tension after any
other engine effects.

Proposed fix: apply threat in the launching-country scope, with the same
per-hit semantics and existing per-warhead values. Repair all five warhead
branches at 2564/2569/2574/2579/2584, even though only two types logged errors.
Preserve `original_tag = KUS` and `KUS_nuked_state` bookkeeping at 2592–2593.
Do not silently change per-hit scaling into a once-per-salvo bonus.

Test one hit, multiple hits, full interception, and all five warhead types;
check attribution and tension deltas as well as casualty/state effects.
Engine reference: `documentation/effects_documentation.md:2236–2243`.

### K-04 — P2: occupation events repeatedly cannot resolve their country label (874)

Error.log **10980–11876**, 106.9.18.17–106.10.11.02:
`Unknown promotion "country_pending_release"`. The occupation title, description
and release tooltip use that target
([localisation lines 99–103](../../../localisation/english/LOK_decisions_l_english.yml#L99)).
The decision saves a regular target from FROM and fires `lok_peace.1`
([decision lines 215–223](../../../common/decisions/lok_general_decisions.txt#L215));
the event and puppet effect also consume it
([event line 663](../../../events/LOK_events.txt#L663),
[effect line 58](../../../common/scripted_effects/LOK_scripted_effects.txt#L58)).

**Confirmed** unresolved localisation in this session. Target-lifetime or
tooltip-context loss is a **candidate cause**, not established by a call stack.
The log does not prove puppet creation or state transfer failed. The bare
`[country_pending_release.GetNameDef]` syntax is valid for event targets; adding
`event_target:` is not the repair. Local reference:
[Data structures, line 277](../../../modding_documentation/wiki_doc/Data%20structures%20-%20Hearts%20of%20Iron%204%20Wiki.md#L277).

Proposed fix: instrument/check target availability in the decision preview, event
immediate/options and actual effect. Persist the chosen country in an
occupier-local country variable for the pending interaction and reconstruct the
event target as needed; guard missing-target text/effects and clear the pending
value on either resolution. Do not substitute event FROM blindly: the helper
documents ROOT/FROM as the occupier. Avoid a single shared global target, which
would let simultaneous countries overwrite each other's pending country.

Test event title/description, accept/annex/cancel, delayed selection, reopening
the UI, and simultaneous AI/player occupation decisions.

## Other confirmed gameplay/setup defects

| ID / priority | Entries | Finding, evidence and proposed repair |
| --- | ---: | --- |
| G-01 / P1 | 4,465 | **Retiring entire rosters fails.** error.log 308–4772: country-only `retire_character` executes in character scope. [`retire_all_characters`, lines 3142–3156](../../../common/scripted_effects/LOK_scripted_effects.txt#L3142) nests the retirement loop inside `every_character` and never clears its temporary array. This also repeatedly traverses a growing list. Clear a dedicated temporary roster, collect tokens in character scope, then iterate once in the saved calling-country scope; use private loop variables. Check both [Amphibian victory calls](../../../common/on_actions/LOK_on_actions.txt#L6731) and [ACR_debug.1](../../../events/ACR_events.txt#L217). Assert one retirement per character and retain the intended Loris escape exception. Engine contract: `effects_documentation.md:6437–6447`. |
| G-02 / P2 | 543 | **Mobilisation event tests a nonexistent idea.** error.log 5318 onward; [`war_justification.18`, line 464](../../../events/WarJustification.txt#L464) checks `totaler_krieg_economy`; there is a localisation key but no active idea definition. The existing OR already includes `tot_economic_mobilisation`, which exists in [`_economic.txt`](../../../common/ideas/_economic.txt). Remove the obsolete alternative after verifying the intended top mobilisation tier; do not create an empty idea to silence it. Test mobilisation-flavoured justification selection. |
| G-03 / P1 | 79 | **Generic Secret Weapons grants a missing spirit.** error.log 5014 and later; [`secret_weapons`, line 1888](../../../common/national_focus/generic.txt#L1888) adds undefined `generic_secret_weapons_ns`. The previous research-bonus reward remains commented out below. Restore a deliberate working research reward or author the intended spirit, with valid current technology categories. Do not silently add an effectless placeholder. Test generic-tree reward and AI completion. |
| G-04 / P1 | 192 | **MEW partisan spawning fails.** 48 attempts each produce a malformed-token error, army-data error, parsing error and missing-template error (error.log 4774–5013). [`MEW_trigger_quarries_civil_war`, line 1013](../../../common/decisions/lok_journal_entries.txt#L1013) names a `MEW Quarry Partisans` template not defined in current OOBs/decisions. Create/reference the intended valid template before spawning, then isolate any remaining payload parse error. The engine's `effects_documentation.md:3279–3297` and current vanilla Denmark examples use the same unwrapped string structure, so missing outer braces are **not** an established cause. A minimal payload using an existing template can distinguish template lookup from naming/parser issues. Confirm intended composition, owner and count; do not invent a partisan army composition. Test valid MEW spawning locations after transfer. |
| G-05 / P1 | 80 | **NEU's coring reduction does not operate on states.** error.log 10787–10866 is eight calls failing all ten branches of [`reduce_compliance_coring_threshold_by_10`](../../../common/scripted_effects/LOK_scripted_effects.txt#L2132). [`NEU_meo_blitz`, lines 286–315](../../../common/decisions/lok_journal_entries.txt#L286) invokes it four times directly in each target country scope, matching the 106.6.1 date. Move reductions into the target's intended state iterator while retaining attacking ROOT for the per-country flag suffix. The same country-scoped pattern appears for PMB/SIL in this decision and for other targets in `PAW_seize_the_north`; repair those callers too, not the state-only helper. Test reduction by 40 and correct attacker's flags. |
| G-06 / P1 | 24 | **Six CKG PM roles fail at load.** error.log 45–56 and 131–142: each role reports unsupported effects/triggers plus `InitPostRead failed`, twice. Current [`CKG_estates_effects.txt:667`](../../../common/scripted_effects/CKG_estates_effects.txt#L667) and the other five blocks at 705/743/781/819/857 retain `visible`/`available` inside runtime `add_advisor_role`. The engine rejects those triggers, even though its generated documentation example still shows `allowed`. Prefer predeclaring the gated PM roles on the six actual characters in the character database, then activating the appropriate role after transfer. Alternatively make runtime roles trigger-free with a verified visibility mechanism. Preserve the actual-character transfer design and dismissal behavior. Test all six appointments, transfers, visibility and dismissals. Earlier memory's “source complete; engine pending” does not override this fresh load failure. |
| G-07 / P2 | 4 | **Election stability threshold has the wrong scale.** error.log 10782–10783 and later; [`can_lose_unity`, line 16](../../../common/scripted_triggers/Elections_scripted_triggers.txt#L16) uses `has_stability > 60`. Change to `> 0.6`, preserving strict comparison. Test below/equal/above 60%. Engine reference: `triggers_documentation.md:4836–4842`. |
| G-08 / P2 | 4 | **Roqualian splinter war declarations repeat existing wars.** Two errors plus two source traces at error.log 10890–10899, including `KUS already at war with OBS`. [`ROQ_event.5:281`](../../../events/ROQ_events.txt#L281) and [`ROQ_event.6:327`](../../../events/ROQ_events.txt#L327) declare without rechecking war state. Check target existence, distinct tags and `NOT has_war_with` at effect execution, preserving transfers and notification options. Test both a new splinter and an already-belligerent splinter. |
| G-09 / P2 | 6 | **Scripted conquests target annexed countries.** Three errors plus three source traces: CLE→PAW, NEU→KKH and NEU→SIL (error.log 10596–10597,11945–11948). [`CLE_fight_PAW:435`](../../../common/decisions/lok_journal_entries.txt#L435) and [`NEU_seize_the_north:544,550`](../../../common/decisions/lok_skeleton_decisions.txt#L544) lack execution-time existence checks. Add existence/war/faction/subject guards as appropriate to each intended conquest, including the other NEU targets. A start-time check alone does not protect a delayed remove effect. |
| G-10 / P2 | 32 | **Auralian rewards change compliance/resistance where neither applies.** error.log 10952–10959,11949–11972; [`AUR.txt:1695`](../../../common/national_focus/AUR.txt#L1695) and [`AUR_looting_their_corpse:1965`](../../../common/national_focus/AUR.txt#L1965). Guard resistance/compliance subeffects with `has_resistance = yes`, preserving equipment rewards outside the guard. Audit equivalent adjacent rewards, including Victory Parades. Test core and non-core rewards separately. |
| G-11 / P2 | 2 | **Auralian NAPs are reapplied.** error.log 5016,7900 names AUR/MEW and AUR/NMI. [`AUR_events.txt:279`](../../../events/AUR_events.txt#L279), [1090](../../../events/AUR_events.txt#L1090): check country existence and whether the relationship already exists before adding it. Test existing and absent agreements; preserve the rest of the alliance chain. |
| G-13 / P1 | 1 | **Kronk's configured capital is foreign.** error.log 158. [`history/countries/KRO - Kronk.txt:1`](../../../history/countries/KRO%20-%20Kronk.txt#L1) sets 1044, but [`1044-Kronk5.txt:7`](../../../history/states/1044-Kronk5.txt#L7) assigns it to KKN. The startup validator independently reproduces this. Choose an actually owned intended KRO capital, or correct territorial ownership only if that is the intended map design. The log does not establish which territory should change. Run startup/map validation and inspect country selection after that decision. |

## UI defects and causes needing a focused reproduction

| ID / priority | Entries | Evidence, confidence and proposal |
| --- | ---: | --- |
| V-01 / P2 | 5,082 | **Empty icon name becomes `_small`.** error.log 5017–10382; confirmed rendering failure, **origin unresolved**. It supplies no source path. Parsed mod focus definitions have no scalar icon on [`PAW_instill_triumvarate_governance:545`](../../../common/national_focus/PAW.txt#L545) and the initial [UMR focus:13](../../../common/national_focus/UMR.txt#L13); the UMR file also uses inconsistent key case. These are candidates, not proof of the spam's source. Current KUS focuses all have scalar icons. Reproduce opening country/focus/idea panels individually, find the actual empty icon producer, then give that object a registered fallback. Do not bulk-rename every KUS icon based on `_small`. |
| K-04 / P2 | 874 | Occupation country-name target missing; diagnosis and proposed lifecycle repair above. Shared occupation UI, not exclusive to the fascist path. |
| G-12 / P2 | 1 | **High Command owner resolution fails.** error.log 10781 (`memfile:3: owner: invalid event target: owner`) coincides with `LOK_high_command.1` for AUR (`game.log:1093`). The generated text in [`lok_khc_remember_member:26`](../../../common/scripted_effects/lok_khc_effects.txt#L26) contains `owner` at precisely the matching relative position; this is a strong candidate, not an engine call stack. [`lok_khc_sync_1:139`](../../../common/scripted_effects/lok_khc_registry_generated.txt#L139) checks target presence but not current ownership. Instrument the character token and recruitment/retirement status, skip owner lookup when the character is unavailable, retain the last known location and confirmed-death flag. Test released, retired, dead, transferred and ZZZ-escaped characters; do not erase dossiers to silence it. |
| G-14 / P2 | 1 | **USF news has an unresolvable localisation scope.** error.log 7899. [`PRL_event.6.d`, line 53](../../../localisation/english/PRL_l_english.yml#L53) contains `[event_target:ussfleader.GetNameDef]`; the target has no setter in this checkout and the prefix is inappropriate in this localisation namespace. Use the actual forming-country/PRL scope established by the event chain, or save a real target and reference its bare name. Verify the news title/description for third-party readers. |
| V-02 / P3 | 110 | **Ultra-heavy armour lacks the small texticon.** error.log 4773 and later names `unit_ultra_heavy_armor_icon_small|1`; [`lok_misc_icons.gfx:554–555`](../../../interface/lok_misc_icons.gfx#L554) defines medium/medium-white variants but not `GFX_unit_ultra_heavy_armor_icon_small`. Add the correctly sized/framed sprite using the appropriate existing small counter texture and confirm the engine-generated unit tooltip renders. No literal localisation token occurs in the mod, so replacing text strings alone will not solve it. |
| V-03 / P3 | 2 | **Two event DDS mipmap warnings.** error.log 8148,10605 names Space Exploration and Herald. Sprites resolve at [`lok_eventpictures.gfx:39,59`](../../../interface/lok_eventpictures.gfx#L39). Both current files advertise 210×176 DXT5 with eight levels; each has exactly the mathematically expected 50,192 bytes. Therefore do **not** call the current files truncated based on the warning alone. Reproduce in the isolated playset and re-export the affected assets with verified HOI4-compatible settings only if the warning persists; inspect actual images and mip metadata first. |
| V-04 / P3 | 4 | **Missing rescue-raid button sprite.** error.log 10691 and later. No mod definition/reference for `GFX_leader_rescue_raid_button` was found; may be inherited UI/DLC or external overrides. Trace the loaded GUI against installed interface before adding a sprite/override. Verify raid access and the rendered panel. |

## Compatibility, assets and map catalogue

These are real diagnostics, but several sources are outside this repository.
Identify the exact active provider before patching or deleting anything. Testing
Legacy of Kattail alone is the first proposed isolation step; it is not evidence
that every unlocated message belongs to another mod.

| ID / priority | Entries | Evidence and proposal |
| --- | ---: | --- |
| X-01 / P3 | 6 | error.log 1–6: invalid `supported_version` in six Workshop descriptors (`ugc_2735339350`, `3305141798`, `3368690477`, `3446246309`, `3679587713`, `3718330259`). These are outside this checkout. Identify/update their providers or isolate the playset. Do not edit this mod's descriptor to fix external descriptor warnings. Its separate existing `version="1.15.*"` versus `supported_version="1.17.*"` discrepancy is not the reported six errors. |
| X-02 / P3 | 25 | TFR music compatibility: duplicate `maintheme`; missing faceplate/station-entry GUI; `has_stabilty` typo; unsupported imported ideology IDs; plus the localisation-collision summary. error.log 7,26–44,306–307 and later. `text.log` has two timestamped collision messages for `maintheme`. `music/00_tfr_music/tfr_songs.txt` and `localisation/tfr_music_l_english.yml` are absent here. Provider fix: correct spelling, translate ideology checks to this mod's actual IDs, repair/register station GUI, namespace conflicting keys. Isolate before deciding to retain this addon. |
| X-03 / P3 | 54 | Toolpack/country/resource GUI compatibility: missing ship-hull database objects (10), unknown `MAN` scopes/triggers (28 including parser follow-ups), invalid `coal` resource (16). error.log 57–106,143–150. Referenced Toolpack/cat/cpt/rmt source files are absent here. Adapt that provider to the total conversion's tags/resources/equipment or disable those tools for the test. Do not add a fake MAN country or coal resource to Legacy of Kattail just to satisfy an addon. |
| X-04 / P3 | 288 | Missing `VCR02_12` (146), `VCR02_16` (140), `VCR02_14` (2) fonts. error.log 160 onward; no references found in current mod interface/common/events. Likely external UI, provider unproven. Locate loaded GUI/font declarations and supply the intended font or an existing registered replacement. |
| X-05 / P3 | 2 | error.log 18–19: missing `loxian_infantry_diffuse.png` and `loxian_grenade.png`. No model declarations referencing these were found here. Identify the loaded model/addon and fix its texture paths/assets. |
| X-06 / P3 | 2 | error.log 301–302: missing `gfx//interface//topbar//musicplayer//musicplayer_head.dds`. Correlates with music/UI addon errors; exact owner unproven. Inspect the active music-player GUI and restore the correct provider asset/path. |
| X-07 / P2 | 32 | error.log 107–130: four references each to eight absent legacy technologies: `cavity_magnatron`, `phased_array`, `monopulse_radar`, `experimental_rockets`, `rocket_engines`, `improved_rocket_engines`, `advanced_rocket_engines`, `nuclear_reactor`. No active references found in mod common/events/history; installed vanilla contains some of these, including `common/scripted_triggers/00_scripted_triggers.txt:656,663,670,678` for phased array. Source provider/loaded path remains unresolved. Inspect inherited and addon triggers against replace paths, then adapt only the actual loaded callers to current custom techs. Do not recreate obsolete technology trees merely to suppress diagnostics. |
| A-01 / P3 | 10 | error.log 8–17: music sample-rate warnings (dongguan/redcloth/train/pokerface/ancient/suchmos/blacksunglasses/glimmer_of_chaos/hanpeople/rivers_of_babylon). Provider likely the music addon; convert its identified sources to the engine-requested 44.1 kHz, retaining channels/quality. |
| A-02 / P3 | 10 | error.log 8078 and later: `LOK_roqualian_infantry_attack_sound` sample-rate warning. [`sound/lok_misc_sounds.asset:25–26`](../../../sound/lok_misc_sounds.asset#L25) resolves the WAV. Re-export that existing sound at 44.1 kHz; listen for clipping and verify the warning disappears. |
| M-01 / P3 | 6 | error.log 20–25: province bounding boxes for 21455/21477–21481. `definition.csv` marks these as `meogartha`, continent 15; current state membership is [`1902-Jublio.txt`](../../../history/states/1902-Jublio.txt). Off-world geography may explain unusual extent; the log alone does not prove stray pixels. Inspect actual colour bounds/components, neighbours and intended topology before any bitmap edit. `graphics.log` separately lists 10 circular rivers and eight too-small rivers (all 18 exact coordinates retained below). After a deliberate map repair, run `python tools/validate_map.py` and inspect movement/supply/state selection. No map changes were made or map-wide validation claimed in this audit. |

`graphics.log` river coordinates, in logged order: circular (2304,2693),
(2370,2549), (335,2408); too small (2688,2195); circular (3348,2274),
(3762,2293), (1025,1990), (3602,1884), (3086,1757), (2095,1479),
(2133,2825); too small (3645,2642), (3647,2638), (2827,2564), (3159,2448),
(1155,2426), (3413,2100), (3406,2085). Pixel coordinates, not physical distances.

## Informational entries: do not patch blindly

| ID | Entries | Interpretation |
| --- | ---: | --- |
| I-01 | 2 | Save-load theatre/front repair notices (error.log 159 and later). Engine says it repaired inconsistencies; no source-specific failure established. Inspect save/front behavior only if a player-visible problem remains. |
| I-02 | 5 | AI invalid commands: `merge_navies` ×3, `add_mass_production_lines_command` ×1, `unlock_trait_command` ×1. No source path or causal stack. Preserve the timestamps; reproduce before attributing these to particular scripts. |
| I-03 | 2 | `16 errors.` and separator: parser summary lines, not two extra root causes. Other groups already catalogue the preceding failures. |

## Proposed implementation order and acceptance checks

1. **Restore Katzenursk rewards and nuclear tension:** K-02, K-03, K-01. Small,
   directly observed player-impact repairs. Extend the Kusnurk validator with
   meaningful variant initialization and state/country scope coverage; then
   actually exercise these focuses/strikes in game.
2. **Fix proven shared gameplay defects:** G-01 retirement, G-05 coring callers,
   G-04 partisan spawning, G-03 generic reward, G-06 PM database roles, G-07
   election scale, G-02 obsolete idea check. G-13 requires confirming the intended
   capital/territory before choosing a history change. Keep these separate from
   political ideology changes; the earlier approved ideology mapping is unchanged.
3. **Repair occupation context and idempotence:** reproduce K-04, G-08/G-09/G-11,
   then G-10 state eligibility. Exercise simultaneous events and delayed effects.
4. **Identify the icon/High Command origins:** V-01, G-12, G-14, V-02. Fix identified
   producers, not arbitrary fallback strings throughout the tree.
5. **Isolate external providers and polish assets/map:** X/A/V-03/V-04/M groups.
   Use the same save/steps where possible and a clean log for each test. A clean
   standalone startup distinguishes addon compatibility from repository defects.

No fix is implemented or engine-verified by this report. Source-only checks do
not establish focus reachability, actual production, correct event targets or
complete civil-war behavior. The user-deferred earlier F-2 Dominion design
question remains deferred; this session is not evidence to resolve it.

## Validation actually performed

- Snapshot/parse/group all 12,078 timestamped entries; sum of all 35 groups equals
  12,078; all 229 distinct exact messages appear once in the CSV. Continuation
  payloads retained in the raw snapshot.
- `python -B tools/validate_kusnurk.py`: **passed**, including earlier approved
  F-1/F-3/K-1/K-2/K-3/F-4/F-5/F-6 checks. Its passing result does not cover the
  new runtime failures above. These report IDs are local to this audit and should
  not be confused with the older K-1/K-2/K-3 findings.
- `python -B tools/validate_startup.py --game 'C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV'`:
  **failed**, `('foreign capital', 'KRO', '1044')`; corroborates G-13. The validator
  stops there, so subsequent checks were not established as passing.
- Parsed active focus blocks to inspect missing scalar icons; no missing KUS
  scalar icons found. This is a targeted inspection, not full GFX validation.
- Inspected current effect scopes, event-target setters/consumers, technology
  unlocks, actual undefined idea/template references, and DDS headers/payload sizes.
- Catalogue consistency and all report links: **passed**. Recorded SHA-256
  fingerprints for 31 linked current source files and the two installed engine
  documentation files. Source fingerprints describe this audit's checkout, not
  a guarantee that every file matches what the running game originally loaded.
- `git -c core.fsmonitor=false diff --check`: **passed**, with existing LF/CRLF
  conversion notices only. `git -c core.fsmonitor=false diff --stat` and the audit
  document diff were reviewed; the full dirty-worktree diff was retained in the
  temporary snapshot. Unrelated existing work was not modified by the audit.
- `python -X pycache_prefix=C:/Users/elowi/AppData/Local/Temp/lok-katzenursk-audit-20261203/pycache -m py_compile C:/Users/elowi/AppData/Local/Temp/lok-katzenursk-audit-20261203/catalogue.py`:
  **passed** for the temporary catalogue builder; no Python/game files were added
  to the repository by the audit.
- Did not launch the game, clear native logs, run CWTools, modify parser behavior,
  or edit gameplay/localisation/binary assets. No claim of testing fixes in game.

Exact files added/updated by this audit:

- `modding_documentation/agent_memory/katzenursk_log_audit_20261203/README.md`
- `modding_documentation/agent_memory/katzenursk_log_audit_20261203/catalogue.csv`
- `modding_documentation/agent_memory/katzenursk_log_audit_20261203/evidence.json`
- `modding_documentation/agent_memory/plans/katzenursk-playtest-log-audit.md`
- `modding_documentation/agent_memory/CURRENT_STATUS.md` (dated audit section)

No game IDs were added, renamed or removed. Catalogue IDs are report labels only.
