# Custom focus bypass audit and implementation proposal

2026-12-03. **Proposal only; this audit changes no gameplay scripts.**

23 straightforward candidates and 1 conditional candidate were identified after
screening 780 custom definitions plus the 56-focus modified generic tree. This
includes existing focuses whose bypass needs extending, not only new bypass blocks.
A separate table flags existing bypasses that discard secondary effects.

## Scope and evidence

Audited the current `new-muno-xenon` checkout, HEAD `e788fa5e2`, not the branch
named in AGENTS.md. Other work changed source files during the audit; the final
source snapshot is pinned by SHA-256 in [evidence.json](evidence.json). Line numbers
refer to that snapshot. Only the documentation artifacts listed below were written
by this audit. Preserve all concurrently edited gameplay and painter files.

All 18 `.txt` files under `common/national_focus/` were scanned with a quote/comment
aware source reader. It includes 836 uncommented authored focus blocks, no duplicate IDs, 54 existing bypass blocks, and mixed-case UMR definitions.
No authored shared/joint focuses were found. Fully commented unused ROQ/PLI trees
and blank trees are not counted. Definitions are source inventory, **not proof that
the engine successfully loads or reaches them**.

| Source file | Authored focus definitions | Existing bypasses | No/empty completion reward |
| --- | ---: | ---: | ---: |
| `common/national_focus/AUR.txt` | 162 | 3 | 1 |
| `common/national_focus/CAT_KINGDOM.txt` | 67 | 6 | 0 |
| `common/national_focus/ELO.txt` | 31 | 0 | 25 |
| `common/national_focus/FRA.txt` | 83 | 1 | 9 |
| `common/national_focus/generic.txt` | 56 | 9 | 0 |
| `common/national_focus/KUS.txt` | 237 | 28 | 0 |
| `common/national_focus/MEW.txt` | 19 | 0 | 0 |
| `common/national_focus/PAW.txt` | 79 | 0 | 62 |
| `common/national_focus/TAI.txt` | 14 | 0 | 0 |
| `common/national_focus/TAK.txt` | 84 | 7 | 0 |
| `common/national_focus/TAK_BIRD.txt` | 1 | 0 | 0 |
| `common/national_focus/UMR.txt` | 3 | 0 | 1 |

The full [inventory.csv](inventory.csv) accounts for every definition; the compact
[candidates.csv](candidates.csv) lists the 24 proposed/conditional cases. Empty
completion rewards are retained, not offered as free bypasses. This particularly
affects 62 PAW and 25 ELO definitions. A name mentioning a country or an empty
reward does not establish a completed objective.

Authority: repository focus documentation, [National Focus Modding.md:432](../../../agent_configuration/references/wiki_doc/National%20Focus%20Modding.md#L432),
explains that bypass marks a focus complete without executing its completion
reward. Reward/lifecycle fields, nested effects, events and downstream focus checks
were inspected for shortlisted and rejected near misses. Repository-wide tracked
text search produced 349 references for the shortlist and related response flags;
its gameplay consumers were reviewed. A broader scan covered 46,745 repository text
files, including untracked text; exact candidate references are recorded in evidence.json. No external wiki mirror was used as engine
syntax authority; the live Paradox Wiki page could not be retrieved.

## 1. Straightforward candidates (23)

For the 16 fixed-target pure war/wargoal focuses, recommend `target absent OR
already at war with target`. Do not substitute capitulation, occupation, being in
the same faction, being a subject or an unrelated existing wargoal. Those are
separate situations. Preserve the existing self-tag exceptions for FRA and WPR.

| Focus / source | Target | Proposed bypass |
| --- | --- | --- |
| [AUR_start_unification](../../../common/national_focus/AUR.txt#L1498) (AUR.txt:1498) | ELO | ELO does not exist OR ROOT is already at war with ELO |
| [CKG_crush_silly_mechanists](../../../common/national_focus/CAT_KINGDOM.txt#L105) (CAT_KINGDOM.txt:105) | HYP | HYP does not exist OR ROOT is already at war with HYP |
| [CKG_crush_the_mad_herald](../../../common/national_focus/CAT_KINGDOM.txt#L820) (CAT_KINGDOM.txt:820) | AUR | AUR does not exist OR ROOT is already at war with AUR |
| [CKG_down_south_in_capitalism_land](../../../common/national_focus/CAT_KINGDOM.txt#L961) (CAT_KINGDOM.txt:961) | PRL | PRL does not exist OR ROOT is already at war with PRL |
| [CKG_southern_breadbasket](../../../common/national_focus/CAT_KINGDOM.txt#L1166) (CAT_KINGDOM.txt:1166) | CAT | CAT does not exist OR ROOT is already at war with CAT |
| [CKG_towards_the_frontier](../../../common/national_focus/CAT_KINGDOM.txt#L1310) (CAT_KINGDOM.txt:1310) | MEO | MEO does not exist OR ROOT is already at war with MEO |
| [CKG_stamp_out_communism](../../../common/national_focus/CAT_KINGDOM.txt#L1621) (CAT_KINGDOM.txt:1621) | MEW | MEW does not exist OR ROOT is already at war with MEW |
| [CKG_our_lifeblood](../../../common/national_focus/CAT_KINGDOM.txt#L1802) (CAT_KINGDOM.txt:1802) | PTQ | PTQ does not exist OR ROOT is already at war with PTQ |
| [CKG_the_zuspri_march](../../../common/national_focus/CAT_KINGDOM.txt#L1974) (CAT_KINGDOM.txt:1974) | ZUS | ZUS does not exist OR ROOT is already at war with ZUS |
| [CKG_liberate_katzens_of_wacegia](../../../common/national_focus/CAT_KINGDOM.txt#L2124) (CAT_KINGDOM.txt:2124) | WAC | WAC does not exist OR ROOT is already at war with WAC |
| [CKG_onto_the_mountains](../../../common/national_focus/CAT_KINGDOM.txt#L2155) (CAT_KINGDOM.txt:2155) | WPR | WPR does not exist OR ROOT is already at war with WPR |
| [CKG_march_to_purrsia](../../../common/national_focus/CAT_KINGDOM.txt#L2370) (CAT_KINGDOM.txt:2370) | NKB | NKB does not exist OR ROOT is already at war with NKB |
| [CKG_strike_at_frankfurr](../../../common/national_focus/CAT_KINGDOM.txt#L2650) (CAT_KINGDOM.txt:2650) | FRA | FRA does not exist OR ROOT is already at war with FRA |
| [KUS_the_east_is_feline_too](../../../common/national_focus/KUS.txt#L6216) (KUS.txt:6216) | NEK | NEK does not exist OR ROOT is already at war with NEK |
| [KUS_unite_the_loxians](../../../common/national_focus/KUS.txt#L7483) (KUS.txt:7483) | VIX | VIX does not exist OR ROOT is already at war with VIX |
| [PAW_strike_against_elwin](../../../common/national_focus/PAW.txt#L170) (PAW.txt:170) | SIL | SIL does not exist OR ROOT is already at war with SIL |
| [CKG_the_heart_of_the_herzlands](../../../common/national_focus/CAT_KINGDOM.txt#L280) (CAT_KINGDOM.txt:280) | owner of state 509 | ROOT owns state 509 OR ROOT is already at war with its current foreign owner |
| [PAW_restore_territorial_Integrity](../../../common/national_focus/PAW.txt#L46) (PAW.txt:46) | states 43, 656, 655 | ROOT owns ALL THREE states |
| [FRA_ally_integration](../../../common/national_focus/FRA.txt#L1439) (FRA.txt:1439) | NAV | NAV does not exist |
| [FRA_ally_integrationer](../../../common/national_focus/FRA.txt#L1467) (FRA.txt:1467) | NAV | NAV does not exist |
| [FRA_ally_integrationest](../../../common/national_focus/FRA.txt#L1496) (FRA.txt:1496) | NAV | NAV does not exist |
| [TAK_officially_open_up](../../../common/national_focus/TAK.txt#L977) (TAK.txt:977) | civilian_economy | ROOT already has civilian_economy |
| [AUR_obliterate_the_encroachers](../../../common/national_focus/AUR.txt#L3690) (AUR.txt:3690) | SOB, ZUS, NMI, NKC, WAC | For EACH of the five targets: absent OR already at war with ROOT |

CKG has **13** rows above: 12 fixed-tag declarations and one declaration against
509's current owner. Its other war focuses mostly grant compliance/coring benefits
and are deliberately excluded below. `CKG_southern_breadbasket` also gates the Rex
PM decision; bypass still preserves its completed-focus gate ([CKG_decisions.txt:370](../../../common/decisions/CKG_decisions.txt#L370)).

The KUS war focuses must retain the Katzenursk/unitary path flag in their new
bypass predicate so an eliminated target does not pre-complete an unrelated
political branch. Do not add a generic `bypass_if_unavailable = yes` anywhere.

For FRA's three NAV stages, the proposed test is deliberately **absence only**.
Skipping based on an existing puppet relationship needs an explicit autonomy-tier
policy and a separate review; do not assume any subject relationship is equivalent.
For TAK, `civilian_economy` is an exact-law test, not a law-strength comparison.
The inspected law has no `on_add` callback ([economic laws:84](../../../common/ideas/_economic.txt#L84)).

## 2. Conditional candidate (1)

| Focus / source | Target | Proposed bypass |
| --- | --- | --- |
| [KUS_a_lesson_well_taught](../../../common/national_focus/KUS.txt#L6706) (KUS.txt:6706) | LMB/RQA core territory + 293; ROQ peace | Katzenursk path; ROOT owns 293 and EVERY LMB/RQA core state; ROOT is NOT at war with ROQ |

### A Lesson Well-Taught: ownership AND peace

Current reward transfers player-controlled LMB/RQA core states plus state 293,
then makes white peace with ROQ if still at war. It does not merely check a
geographical phrase such as east of Lutécie. State 320 is an availability requirement,
not an additional transferred state.

The conservative bypass would require all of the following:

- The Katzenursk path is active.
- ROOT owns state 293.
- Every LMB core and every RQA core is owned by ROOT.
- ROOT is not at war with ROQ.

Use the existing core-set semantics, rather than a new hardcoded geographic list.
At audit time the immediate state-history core lists are LMB = 256, 260, 272, 299, 301, 605, 740, 744, 1425, 1426, 1555;
RQA = 238, 245, 1556. State 293 is additional. These lists
are evidence of the current data, not a proposed permanent list or map edit.

State-history source lines: LMB: [256](../../../history/states/256-State_256.txt#L8), [260](../../../history/states/260-State_260.txt#L30), [272](../../../history/states/272-State_272.txt#L19), [299](../../../history/states/299-State_299.txt#L19), [301](../../../history/states/301-State_301.txt#L19), [605](../../../history/states/605-Helo-Ouinie.txt#L8), [740](../../../history/states/740-Jeulie.txt#L8), [744](../../../history/states/744-Saumme.txt#L37), [1425](../../../history/states/1425-STATE_1425.txt#L8), [1426](../../../history/states/1426-STATE_1426.txt#L9), [1555](../../../history/states/1555-Helo-Ouinie.txt#L8); RQA: [238](../../../history/states/238-State_238.txt#L30), [245](../../../history/states/245-State_245.txt#L37), [1556](../../../history/states/1556-Baritagne.txt#L8).
Require the whole set to avoid a vacuous pass when no foreign cores happen to be
controlled. Ownership without control can satisfy the bypass: no occupation is
converted into ownership, and no control is granted by skipping the focus.

**If still at war with ROQ, do not bypass, even if every state is owned.** The
white-peace reward remains meaningful. Do not move white peace into `bypass_effect`
to get around the user's secondary-effect constraint. Normal completion and its
existing availability conditions remain unchanged in this proposal.

### AUR multi-target declaration: all five targets

The five-country declaration in the straightforward table is pure, but all five
targets must be resolved. Use an AND of five `(absent OR already at war)` checks.
One missing target must not bypass wars against the four remaining targets.

## 3. Excluded and already-covered near misses

The following focuses were inspected specifically because their names/rewards
suggested a bypass. No new bypass is proposed for them under the strict policy.
A secondary cost counts too: bypass must not become a way to avoid an authored
stability, sanity, equipment or political-power cost.

| Focus / source | Why not add a bypass |
| --- | --- |
| [CKG_a_deal_with_fritz](../../../common/national_focus/CAT_KINGDOM.txt#L185) (CAT_KINGDOM.txt:185) | War plus persistent compliance-coring threshold reductions on target cores; the states remain relevant after the country disappears. |
| [CKG_utilize_the_bunkers](../../../common/national_focus/CAT_KINGDOM.txt#L347) (CAT_KINGDOM.txt:347) | War plus persistent compliance-coring threshold reductions on target cores; the states remain relevant after the country disappears. |
| [CKG_integrate_the_rattish](../../../common/national_focus/CAT_KINGDOM.txt#L563) (CAT_KINGDOM.txt:563) | War plus persistent compliance-coring threshold reductions on target cores; the states remain relevant after the country disappears. |
| [CKG_northern_purrgundy](../../../common/national_focus/CAT_KINGDOM.txt#L634) (CAT_KINGDOM.txt:634) | War plus persistent compliance-coring threshold reductions on target cores; the states remain relevant after the country disappears. |
| [CKG_restore_order_to_the_east](../../../common/national_focus/CAT_KINGDOM.txt#L1699) (CAT_KINGDOM.txt:1699) | War plus persistent compliance-coring threshold reductions on target cores; the states remain relevant after the country disappears. |
| [CKG_cross_high_sea](../../../common/national_focus/CAT_KINGDOM.txt#L2461) (CAT_KINGDOM.txt:2461) | War plus persistent compliance-coring threshold reductions on target cores; the states remain relevant after the country disappears. |
| [CKG_crush_northern_racism](../../../common/national_focus/CAT_KINGDOM.txt#L2514) (CAT_KINGDOM.txt:2514) | War plus persistent compliance-coring threshold reductions on target cores; the states remain relevant after the country disappears. |
| [CKG_destroy_the_katzenvolk](../../../common/national_focus/CAT_KINGDOM.txt#L406) (CAT_KINGDOM.txt:406) | War plus -10% communism popularity and coring-threshold reductions. |
| [CKG_stamp_out_elwins_influence](../../../common/national_focus/CAT_KINGDOM.txt#L449) (CAT_KINGDOM.txt:449) | War plus coring-threshold reductions on states 659, 658, 657, 38 and 39. |
| [CKG_eastern_purrgundy](../../../common/national_focus/CAT_KINGDOM.txt#L767) (CAT_KINGDOM.txt:767) | War plus coring-threshold reductions and +10 compliance on controlled ELO core states. |
| [CKG_a_deal_with_alice](../../../common/national_focus/CAT_KINGDOM.txt#L227) (CAT_KINGDOM.txt:227) | Missing target has an explicit house-establishment fallback, plus coring/character/other rewards. Do not bypass when it is absent. |
| [CKG_royal_logistics_clique](../../../common/national_focus/CAT_KINGDOM.txt#L2237) (CAT_KINGDOM.txt:2237) | Missing target has an explicit house-establishment fallback, plus coring/character/other rewards. Do not bypass when it is absent. |
| [CKG_our_loyal_fleet](../../../common/national_focus/CAT_KINGDOM.txt#L2602) (CAT_KINGDOM.txt:2602) | NAV demand event plus coring-threshold reductions on NAV cores. |
| [CKG_reclaim_the_frontier](../../../common/national_focus/CAT_KINGDOM.txt#L1901) (CAT_KINGDOM.txt:1901) | If IMF is absent, releases and configures a puppet, cosmetic tag, ZUS cores and autonomy. Absence activates a reward. |
| [CKG_an_alliance_with_the_zuspri](../../../common/national_focus/CAT_KINGDOM.txt#L1770) (CAT_KINGDOM.txt:1770) | Creates faction, grants 250 PP, reduces threat and sends diplomatic event. Not a pure invitation. |
| [CKG_strike_at_himezulte](../../../common/national_focus/CAT_KINGDOM.txt#L1223) (CAT_KINGDOM.txt:1223) | Event-only demand chain CKG_demands.13/.14 has response flags, surrender/annexation and war branches. Conservative exclusion under the no-secondary-effects rule; do not infer safety from its one-line event call. |
| [CKG_the_staunch_defenders_of_katzenkind](../../../common/national_focus/CAT_KINGDOM.txt#L1363) (CAT_KINGDOM.txt:1363) | Event-only CKG_demands.7/.8 sets response flags, can puppet LIO, change its cosmetic tag or grant a wargoal. Preserve existing self-LIO exception; no new blanket bypass. |
| [FRA_left_consolidate_the_north](../../../common/national_focus/FRA.txt#L1137) (FRA.txt:1137) | select_effect schedules three events that complete political/military focuses. No-enemy completion reward does not mean the focus has no other effects. |
| [FRA_elwin_first_war](../../../common/national_focus/FRA.txt#L1516) (FRA.txt:1516) | Also grants a core (543 or 604). Owning the state does not establish that the core has been granted. No new ownership-only bypass. |
| [FRA_elwin_neukat_war](../../../common/national_focus/FRA.txt#L1554) (FRA.txt:1554) | Also grants a core (543 or 604). Owning the state does not establish that the core has been granted. No new ownership-only bypass. |
| [FRA_elwin_second_war](../../../common/national_focus/FRA.txt#L1534) (FRA.txt:1534) | Also grants core 646 and claims 474, 645, 648, 647 and 43. |
| [FRA_left_induct_the_sobakis](../../../common/national_focus/FRA.txt#L1190) (FRA.txt:1190) | Creates a faction/template and other setup in addition to the invitation. Target absence is insufficient. |
| [FRA_elwin_faction](../../../common/national_focus/FRA.txt#L1411) (FRA.txt:1411) | Creates a faction/template and other setup in addition to the invitation. Target absence is insufficient. |
| [KUS_our_feline_brethren](../../../common/national_focus/KUS.txt#L6079) (KUS.txt:6079) | Grants ROOT cores on RQA/DOM/FSR territory and sets global country target; missing countries can redirect war rewards to controllers. |
| [KUS_safeguard_solakea_from_tyranny](../../../common/national_focus/KUS.txt#L4995) (KUS.txt:4995) | When no fascist Solakean target exists, deliberately grants +10% stability and 150 PP to KUS/faction members. |
| [KUS_secure_sun_sea_entrepreneurship](../../../common/national_focus/KUS.txt#L8052) (KUS.txt:8052) | Also grants two +100% landing/marine research bonuses; existing missing-RST bypass can discard them. |
| [KUS_operation_nekastoni_freedom](../../../common/national_focus/KUS.txt#L4259) (KUS.txt:4259) | Grants claims on ALL target core states before annexation/wargoal. Existing missing-target bypass can lose claims even after a third party annexes the target. |
| [KUS_operation_riesieger_down](../../../common/national_focus/KUS.txt#L4314) (KUS.txt:4314) | Grants claims on ALL target core states before annexation/wargoal. Existing missing-target bypass can lose claims even after a third party annexes the target. |
| [KUS_operation_unified_freistaat](../../../common/national_focus/KUS.txt#L4369) (KUS.txt:4369) | Grants claims on ALL target core states before annexation/wargoal. Existing missing-target bypass can lose claims even after a third party annexes the target. |
| [KUS_appease_roqualian_titan](../../../common/national_focus/KUS.txt#L4579) (KUS.txt:4579) | KUS_event.53 acceptance gives reciprocal opinion, KUS_roqualian_gratitude and a guarantee in addition to land transfer. Ownership alone cannot bypass it; conservative exclusion rather than adding an event-chain bypass. |
| [KUS_wrestle_the_solakean_strait](../../../common/national_focus/KUS.txt#L4941) (KUS.txt:4941) | KUS_demand_solakean_strait calls finalization that releases/configures RSA, transfers states and changes autonomy/faction relations. Owning both strait states activates setup rather than making it redundant. |
| [KUS_split_nekaston_with_our_brethren](../../../common/national_focus/KUS.txt#L7129) (KUS.txt:7129) | VIX absence deliberately invokes KUS_create_solakatzen_maritime_puppet. Do not skip its alternate result. |
| [KUS_for_loxians_everywhere](../../../common/national_focus/KUS.txt#L7344) (KUS.txt:7344) | Faction creation plus negotiation event; VIX relations alone are insufficient. |
| [KUS_dealings_with_the_northern_bankers](../../../common/national_focus/KUS.txt#L7711) (KUS.txt:7711) | Already bypasses only when BOTH BAS and PRL are absent. Do not weaken to either target missing; no new change recommended. |
| [KUS_snuff_out_hostile_ideologies](../../../common/national_focus/KUS.txt#L8085) (KUS.txt:8085) | Already has the missing-NEK bypass appropriate to its sole wargoal reward. Do not add a duplicate. |
| [AUR_swallow_the_free_sun](../../../common/national_focus/AUR.txt#L1635) (AUR.txt:1635) | Also +10% war support and pact-partner/news events; two targets disappearing does not erase the other reward. |
| [AUR_a_quick_detour](../../../common/national_focus/AUR.txt#L1856) (AUR.txt:1856) | Also costs 5% stability and 5% war support. Bypassing avoids authored costs. |
| [AUR_a_small_foothold](../../../common/national_focus/AUR.txt#L2585) (AUR.txt:2585) | War also changes Herald sanity (-3 or -10) and can refresh sanity spirits/trigger a further event. For AUR_a_small_foothold, the existing missing-MEC bypass skips the sanity change. |
| [AUR_secure_the_western_flank](../../../common/national_focus/AUR.txt#L2699) (AUR.txt:2699) | War also changes Herald sanity (-3 or -10) and can refresh sanity spirits/trigger a further event. For AUR_a_small_foothold, the existing missing-MEC bypass skips the sanity change. |
| [AUR_crack_mountains](../../../common/national_focus/AUR.txt#L2984) (AUR.txt:2984) | War plus TAI core claims and 25 fission warheads. |
| [AUR_smash_the_pretenders](../../../common/national_focus/AUR.txt#L3078) (AUR.txt:3078) | War plus claims on core states. Country/controller/owner disappearance is not enough. |
| [AUR_crush_the_spartans](../../../common/national_focus/AUR.txt#L3120) (AUR.txt:3120) | War plus claims on core states. Country/controller/owner disappearance is not enough. |
| [AUR_the_path_to_katown](../../../common/national_focus/AUR.txt#L3182) (AUR.txt:3182) | War plus claims on core states. Country/controller/owner disappearance is not enough. |
| [AUR_unto_the_breach](../../../common/national_focus/AUR.txt#L3508) (AUR.txt:3508) | Wars plus claims on Herzlands states and AUR_event.79. |
| [AUR_cooperate_with_old](../../../common/national_focus/AUR.txt#L229) (AUR.txt:229) | Also grants a +20% naval research bonus. Existing missing-NAV bypass loses it. |
| [AUR_last_preparations](../../../common/national_focus/AUR.txt#L1583) (AUR.txt:1583) | The apparent law-only reward references tot_economic_mobilisation, whose on_add changes Herald sanity by -5 when active. Do not recommend bypass without proving repeated same-law application cannot run that callback. |
| [AUR_turn_to_the_nmi](../../../common/national_focus/AUR.txt#L1364) (AUR.txt:1364) | Bilateral opinion only; low-priority possible missing-NMI bypass, but retained rather than expanding the first implementation batch to persistent diplomatic modifiers. |
| [AUR_appease_felinean_rival](../../../common/national_focus/AUR.txt#L1321) (AUR.txt:1321) | Also saves global regency_partner used by the next focus. Missing CSS cannot safely be treated as a finished negotiation. |
| [AUR_herzlands_compromise](../../../common/national_focus/AUR.txt#L1389) (AUR.txt:1389) | Conditional -15% stability cost and follow-up event chain; no blanket absent-partner bypass. |
| [AUR_meolowtof_ribbawtrop](../../../common/national_focus/AUR.txt#L1411) (AUR.txt:1411) | Conditional -15% stability cost and follow-up event chain; no blanket absent-partner bypass. |
| [TAK_roqualia_wargoal](../../../common/national_focus/TAK.txt#L1418) (TAK.txt:1418) | Also registers Roqualian splinters for war/independence support and ROQ core infiltration states. ROQ absence alone is insufficient. |
| [TAK_alkroa_wargoal](../../../common/national_focus/TAK.txt#L1310) (TAK.txt:1310) | Not just wargoals: records controlled-state claims and core infiltration/target arrays. Do not broaden current bypasses without proving each remaining reward redundant; Quepler also targets PLA. |
| [TAK_corelie_wargoal](../../../common/national_focus/TAK.txt#L1336) (TAK.txt:1336) | Not just wargoals: records controlled-state claims and core infiltration/target arrays. Do not broaden current bypasses without proving each remaining reward redundant; Quepler also targets PLA. |
| [TAK_quepler_wargoal](../../../common/national_focus/TAK.txt#L1362) (TAK.txt:1362) | Not just wargoals: records controlled-state claims and core infiltration/target arrays. Do not broaden current bypasses without proving each remaining reward redundant; Quepler also targets PLA. |
| [TAK_solaria_wargoal](../../../common/national_focus/TAK.txt#L1392) (TAK.txt:1392) | Not just wargoals: records controlled-state claims and core infiltration/target arrays. Do not broaden current bypasses without proving each remaining reward redundant; Quepler also targets PLA. |
| [TAK_katzen_wargoal](../../../common/national_focus/TAK.txt#L1696) (TAK.txt:1696) | Not just wargoals: records controlled-state claims and core infiltration/target arrays. Do not broaden current bypasses without proving each remaining reward redundant; Quepler also targets PLA. |
| [TAK_rustalia_wargoal](../../../common/national_focus/TAK.txt#L1755) (TAK.txt:1755) | Not just wargoals: records controlled-state claims and core infiltration/target arrays. Do not broaden current bypasses without proving each remaining reward redundant; Quepler also targets PLA. |
| [TAK_remodel_the_dam](../../../common/national_focus/TAK.txt#L2168) (TAK.txt:2168) | Also grants dockyards, building slots and 50,000 population in EACH of 805 and 1018; existing destroyed-dam bypass loses these. |
| [TAK_a_royal_voyage](../../../common/national_focus/TAK.txt#L993) (TAK.txt:993) | select_effect sends TAK_event.16 to other Roqualian countries; completion tooltip alone hides its real effects. |
| [MEW_strike_at_struken](../../../common/national_focus/MEW.txt#L111) (MEW.txt:111) | Also sends news LOK_news.12. Event has no mechanical option rewards, but it is a secondary presentation effect: leave out of strict batch. Optional later exception would skip a now-false war announcement only. |
| [MEW_contact_sobakiland](../../../common/national_focus/MEW.txt#L44) (MEW.txt:44) | Each contact also grants 100 PP even when the recipient is gone. |
| [MEW_contact_krokatzia](../../../common/national_focus/MEW.txt#L58) (MEW.txt:58) | Each contact also grants 100 PP even when the recipient is gone. |
| [MEW_contact_amphibia](../../../common/national_focus/MEW.txt#L72) (MEW.txt:72) | Each contact also grants 100 PP even when the recipient is gone. |

Other industrial, military, cultural and political rewards remain in the full
inventory with no new world-state bypass proposed. In particular, infrastructure,
forts and reactors are not redundant merely because the player already owns their
state or researched a technology. Research discounts, factory slots, units, spirits,
variables and decision unlocks can remain useful independently.

## 4. Existing bypasses to review before adding more

These are proposals to repair existing behavior, **not fixes applied by this audit**.

| Existing bypass / source | Risk and proposed handling |
| --- | --- |
| [KUS_secure_sun_sea_entrepreneurship](../../../common/national_focus/KUS.txt#L8052) (KUS.txt:8052) | Missing RST currently skips the two research bonuses. Remove this bypass if applying the strict rule; guard only the target-dependent wargoal. |
| [AUR_cooperate_with_old](../../../common/national_focus/AUR.txt#L229) (AUR.txt:229) | Missing NAV currently skips the naval research bonus. Keep the focus completable for that reward; guard only the event call. |
| [FRA_elwin_first_war](../../../common/national_focus/FRA.txt#L1516) (FRA.txt:1516) | Owning 543 currently skips its core. Retain the focus/core; guard the wargoal against self-targeting. A new owns+is_core bypass would be a separate already-satisfied-rewards policy. |
| [TAK_quepler_wargoal](../../../common/national_focus/TAK.txt#L1362) (TAK.txt:1362) | Bypass tests only KEP; PLA can still exist and receive claims/target registration. At minimum both targets must be resolved, and core infiltration setup must not be discarded. |
| [AUR_a_small_foothold](../../../common/national_focus/AUR.txt#L2585) (AUR.txt:2585) | Missing MEC currently skips Herald sanity -3. Strict policy suggests guarding the declaration only. |
| [TAK_remodel_the_dam](../../../common/national_focus/TAK.txt#L2168) (TAK.txt:2168) | Destroyed-dam bypass currently skips the two dockyard/population packages. Keep secondary rewards accessible. |
| [KUS_redoubt_in_the_freistaat](../../../common/national_focus/KUS.txt#L6457) (KUS.txt:6457) | Already at war with ROQ currently skips border forts, even if valid border states remain. This is not a pattern to copy for other fortification focuses. |
| [KUS_operation_nekastoni_freedom](../../../common/national_focus/KUS.txt#L4259) (KUS.txt:4259) | Missing target currently skips core-state claims. Do not assume a dead tag has no core states; keep claim reward accessible under the strict rule. |
| [KUS_operation_riesieger_down](../../../common/national_focus/KUS.txt#L4314) (KUS.txt:4314) | Missing target currently skips core-state claims. Do not assume a dead tag has no core states; keep claim reward accessible under the strict rule. |
| [KUS_operation_unified_freistaat](../../../common/national_focus/KUS.txt#L4369) (KUS.txt:4369) | Missing target currently skips core-state claims. Do not assume a dead tag has no core states; keep claim reward accessible under the strict rule. |

The other TAK target-registration bypasses also deserve the same secondary-effect
review: a dead tag can retain cores used by infiltration arrays. Do not automatically
change them to an existence test that simply covers more tags.

Keep authored political-choice bypasses separate from this objective-redundancy
pass. Examples are KUS's reciprocal democratic-policy branches, CKG's self-heir
exceptions and AUR's `remove_the_blight` alternative with its explicit
`bypass_effect`. Those encode a choice/alternate outcome; do not remove or extend
them just because they skip a reward on purpose.

## 5. Implementation plan

1. **Freeze and recheck source.** Compare current files to `evidence.json`; rerun
   identifier/reference and lifecycle checks for any drift. Preserve unrelated
   changes. Confirm active branch and engine version; do not change descriptor
   fields or replace paths. The current descriptor declares `supported_version="1.17.*"`
   alongside the existing `version="1.15.*"` inconsistency.
2. **Patch the 23 straightforward cases.** Limit changes to `bypass` blocks in
   AUR.txt, CAT_KINGDOM.txt, KUS.txt, PAW.txt, FRA.txt and TAK.txt. Preserve existing
   bypass alternatives with OR; add appropriate KUS path guards. The two CKG
   existing self-tag bypasses need extending, not duplicate bypass fields.
   Do not change rewards, focus IDs, prerequisites, mutual exclusions, timing,
   localisation or AI weights. Use tabs and preserve bytes/newlines outside edits.
3. **Handle the conditional case.** Add KUS's strict ownership-plus-peace test.
   Verify the exact current core set and ROQ peace condition; ownership alone
   must not skip the secondary white-peace effect.
4. **Review current reward-losing bypasses as their own patch.** Start with the
   research bonuses, core 543 and the KEP/PLA mismatch. Under the strict rule keep
   secondary rewards completable and guard the now-invalid target-dependent action.
   This may mean removing an existing bypass, not adding one. If availability
   requires a now-extinct target's owned border state, separately adapt that gate
   to allow the retained territorial/secondary reward under appropriate ownership
   or control conditions. Merely removing a bypass can otherwise leave it locked.
   Recheck all TAK
   infiltration arrays before changing those focuses. Do not duplicate normal
   rewards into `bypass_effect` to bypass the constraint.
5. **Validate the changed predicates and reachable paths.** Inspect every edited
   focus, brace balance, unique IDs, references and full diff. Run `git -c
   core.fsmonitor=false diff --check`, `git ... diff --stat` and `git ... diff`;
   run `python -B agent_tools/validate_kusnurk.py` and `python -B agent_tools/validate_ckg.py`
   after reading their current source/interface. Use CWTools if available. Add a
   narrow state/target matrix for the new conditions; no broad unrelated test suite.
6. **Fresh-game acceptance.** Start with a separate/archived log, load affected
   trees, exercise missing-target and already-war paths, inspect bypass icons and
   downstream focuses/decisions, and check new relevant errors. Report engine
   validation separately from source validation. Update this plan and durable status.

### Required acceptance matrix

| Scenario | Expected result |
| --- | --- |
| Pure war target alive and at peace | Focus remains available under its original gates; no bypass. |
| Pure war target absent | Focus bypasses; descendants keep working. |
| Pure war target alive and already at war | Pure declaration/wargoal focus bypasses; no extra rewards lost. |
| Target merely capitulated, allied or a subject | No new bypass from those facts alone. |
| CKG 509 owned by ROOT | Heart of the Herzlands bypasses; no self-war attempted. |
| CKG 509 only occupied by ROOT, foreign owner alive, at peace | Ownership condition remains false. |
| PAW owns two of 43/656/655 | Territorial Integrity does not bypass. |
| PAW owns all three, including an enemy-occupied one | Ownership test passes; bypass does not alter controllers. |
| KUS owns all LMB/RQA cores + 293, at peace with ROQ | Lesson bypasses on the Katzenursk path. |
| Same KUS territory, still at war with ROQ | Lesson does not bypass; retain white-peace reward. |
| KUS only controls the required territory | Lesson does not bypass. |
| KUS territory incomplete, ROQ annexed by third party | Lesson does not bypass on target absence alone. |
| AUR one of five targets resolved, another still alive/at peace | Multi-target focus does not bypass. |
| NAV absent for each FRA integration stage | Each stage can bypass when reached. |
| NAV exists as any puppet | No blanket absence bypass; normal stage conditions/reward retained. |
| TAK already has civilian_economy / has a different law | Bypass / no bypass respectively. |
| CKG mixed war focus, target gone but cores persist | Retain coring/compliance rewards; no new bypass. |
| RST or NAV gone for the mixed research focuses | Research rewards remain obtainable after repair. |
| FRA owns 543 but it is not a core | Core reward must remain obtainable after repair; no self-wargoal. |
| KEP gone, PLA alive | Quepler focus must not discard the PLA action after repair. |
| Target disappears while a focus is running | Check automatic bypass/cancellation and absence of target errors in game. |
| Wrong KUS political path, relevant target absent | No unintended cross-path completion/unlock. |

## 6. Validation performed and limitations

- Source inventory: 836 definitions / 780 custom / 56 generic; 54 existing bypasses;
  zero duplicate IDs in the inventory. 23 candidate and 1 conditional
  rows are tied to exact source blocks and hashes.
- Screened inventoried reward/lifecycle blocks; manually traced borderline
  rewards, KUS territorial/strait effects, CKG demand responses, FRA's scheduled
  focus-completion events, MEW news and economic-law callbacks. Tracked repository
  text search checked shortlisted identifiers and related event flags.
- All 18 focus source files pass quote/comment-aware brace balance. An independent
  brace scan agrees with the final source reader; all inventoried focuses are
  inside their source trees. These source checks still do not prove engine load
  or that each authored focus is reachable.
- Source links, inventory/candidate counts, target/core references, hashes and
  documentation diffs are checked as recorded in the accompanying plan/status.
  A read-only core lookup verified current LMB/RQA history membership; no map was edited.
- `git -c core.fsmonitor=false diff --check -- agent_configuration/memory/CURRENT_STATUS.md` passed.
  Whole-worktree `git -c core.fsmonitor=false diff --check` failed on unrelated
  concurrent trailing whitespace at `agent_tools/templates/lok_khc.gui.in:133` (`format = left `).
  It was not changed by this documentation audit. `git ... diff --stat` and the full
  `git ... diff` were run; the audit artifacts and status insertion were reviewed.
- No gameplay scripts, localisation or images changed by this audit. No game launch, fresh
  error.log, CWTools or gameplay validator run is claimed for this documentation
  audit. The proposed bypass predicates still need implementation and engine tests.

Files created: this README, `inventory.csv`, `candidates.csv`, `evidence.json`.
Memory updated: `../CURRENT_STATUS.md` and `../plans/custom-focus-bypass-audit.md`.
No gameplay identifiers were added, removed or renamed.
