# Kusnurk non-technocrat audit — 2026-11-29

Audit of the current `new-muno-xenon` working tree. This is a static audit, not an
engine playthrough. The coup/peace changes are implemented separately; the
original findings below describe the pre-repair snapshot. Existing uncommitted character/history changes were
preserved. No new narrative or alternative political outcomes were invented.

## Status update — 2026-11-30

The user approved eight repairs, now implemented with static regression checks:
F-1, F-3, K-1, K-2, K-3, F-4, F-5 and F-6. F-2 is explicitly deferred;
P-1/P-2/L-1 and the runtime-sensitive questions remain open. No engine test yet.
Current implementation, exact files/IDs and actual validation:
[approved repair record](kusnurk-audit-fixes.md).

The findings and source-line references below are the original 2026-11-29 audit
snapshot, not a claim that all twelve findings remain unresolved today.

## Highest-priority findings

| ID | Severity | Finding and consequence | Evidence | Smallest repair direction |
| --- | --- | --- | --- | --- |
| F-1 | Blocker | The federal route cannot reach Associates, the Solakean Strait, or Safeguard Solakea. All require `KUS_true_union`, directly or through Associates. True Union requires the confederal flag and the confederal-only United Flusiobalkans focus. The normal federal settlement sets only the federal flag. | [common/national_focus/KUS.txt:4847](../../../common/national_focus/KUS.txt#L4847); [common/national_focus/KUS.txt:4881](../../../common/national_focus/KUS.txt#L4881); [common/national_focus/KUS.txt:4934](../../../common/national_focus/KUS.txt#L4934); [common/national_focus/KUS.txt:5002](../../../common/national_focus/KUS.txt#L5002); [common/national_focus/KUS.txt:5025](../../../common/national_focus/KUS.txt#L5025); [events/KUS_events.txt:978](../../../events/KUS_events.txt#L978) | Give the shared late focuses a prerequisite reachable from each branch, retaining the distinct federal and confederal rewards. |
| F-2 | High | Dominion acceptance uses `autonomous_state`, whereas the current engine contract uses `autonomy_state`. The actual event says `autonomy_puppet`; both the narrative and notification preview say Dominion. The acceptance and tooltip are inconsistent independently of the malformed key. | [events/KUS_events.txt:648](../../../events/KUS_events.txt#L648); [events/KUS_events.txt:685](../../../events/KUS_events.txt#L685); [localisation/english/KUS_l_english.yml:661](../../../localisation/english/KUS_l_english.yml#L661) | Correct both keys and align the implemented autonomy tier with the intended Dominion text. Current installed engine documentation: `documentation/effects_documentation.md`, `set_autonomy`, lines 6587–6604. |
| F-3 | High | Joint Technology Board only adds the focus-taking country to `flusiobalkan_research`. No other repository script enrolls members. Its `available` trigger restricts eligibility, but supplies no explicit enrollment operation. The promised shared research has no normal multi-member enrollment path. | [common/national_focus/KUS.txt:4619](../../../common/national_focus/KUS.txt#L4619); [common/technology_sharing/lok_tech_sharing_groups.txt:3](../../../common/technology_sharing/lok_tech_sharing_groups.txt#L3) | Explicitly enroll current and future members; `is_faction_sharing` only restricts sharing to faction peers and does not enroll them. Confirm live bonuses in game. |
| K-1 | High | Taking The East Is Feline Too grants a wargoal, but the subsequent conquest/reward chain does not require conquest. Dig Into Their Stockpiles grants **100 fission warheads** immediately; Their Arrays Will Serve Us builds rocket sites throughout NEK cores and changes the wonder at state 275, even if NEK still owns them. We Can Learn From Them similarly changes compliance/resistance/productivity across NEK cores without an ownership/control limit. | [common/national_focus/KUS.txt:6169](../../../common/national_focus/KUS.txt#L6169); [common/national_focus/KUS.txt:6190](../../../common/national_focus/KUS.txt#L6190); [common/national_focus/KUS.txt:6278](../../../common/national_focus/KUS.txt#L6278); [common/national_focus/KUS.txt:6308](../../../common/national_focus/KUS.txt#L6308) | Gate the post-conquest focuses on the intended captured territory and bound their state effects to the acting country's holdings. |
| K-2 | Blocker in one playable outcome | Playing Jon's side creates Katzenursk as a dynamic country. Its later resettlement decisions require `KUS_nuked_state`; the only setter explicitly requires the attacker to have `tag = KUS`. Dynamic Katzenursk has `original_tag = KUS`, but a different current tag, so its own strikes cannot unlock those decisions. | [events/KUS_katzenursk_events.txt:58](../../../events/KUS_katzenursk_events.txt#L58); [common/scripted_effects/LOK_scripted_effects.txt:2578](../../../common/scripted_effects/LOK_scripted_effects.txt#L2578); [common/decisions/KUS_katzenursk_decisions.txt:84](../../../common/decisions/KUS_katzenursk_decisions.txt#L84) | Recognize the Katzenursk path/original tag in the strike hook, and verify both playable civil-war choices. |
| K-3 | High; interacts with the revised peace | Katzenursk and unitary rebel creation transfer Krrama (225), Kikol (231), and Tarva (716) directly, without checking Kusnurk ownership. Following an earlier Nekastonian victory, these events can take Krrama back from NEK without war. The coup changes do not alter these unrelated civil-war events. | [events/KUS_katzenursk_events.txt:32](../../../events/KUS_katzenursk_events.txt#L32); [events/KUS_katzenursk_events.txt:236](../../../events/KUS_katzenursk_events.txt#L236) | Split only territory owned by the parent, with a valid owned fallback rebel capital and minimum viable starting territory. |

## Additional confirmed gaps and mismatches

| ID | Finding | Evidence / repair direction |
| --- | --- | --- |
| F-4 | Full Integration displays **1.5×** civilian and military factory requirements, but the script checks only strictly more factories than the target. Only the army check actually uses 1.5. | [common/decisions/KUS_decisions.txt:1564](../../../common/decisions/KUS_decisions.txt#L1564); [localisation/english/KUS_l_english.yml:849](../../../localisation/english/KUS_l_english.yml#L849); [localisation/english/KUS_l_english.yml:850](../../../localisation/english/KUS_l_english.yml#L850). Apply the displayed multiplier to the factory comparison or revise the approved requirement text. |
| F-5 | The pressure decision permits targets already in another faction, but acceptance only calls `add_to_faction`; it does not leave the old faction. This is an incomplete cross-faction transition in the script. Exact engine rejection/transition behavior needs a live check. | [common/decisions/KUS_decisions.txt:1695](../../../common/decisions/KUS_decisions.txt#L1695); [events/KUS_events.txt:813](../../../events/KUS_events.txt#L813). Explicitly resolve old faction membership before joining, retaining the existing faction-leader exclusion. |
| F-6 | Refusal of full integration schedules an annexation war against a country that is still a Kusnurk subject; no independence transition is scripted before the declaration. Whether the forced war executes requires engine testing. | [events/KUS_events.txt:723](../../../events/KUS_events.txt#L723); [events/KUS_events.txt:791](../../../events/KUS_events.txt#L791). Establish the intended refusal/independence sequence before declaring the war. |
| P-1 | The unitary outcome becomes authdem, while the shared political/diplomatic continuation uses `has_democratic_gov_group`, which excludes authdem. `KUS_unitary_state_path` is only set, never consumed by downstream content. This is an unfinished continuation unless a deliberate dead-end is intended. | [events/KUS_katzenursk_events.txt:184](../../../events/KUS_katzenursk_events.txt#L184); [common/national_focus/KUS.txt:4150](../../../common/national_focus/KUS.txt#L4150); [common/scripted_triggers/lok_scripted_triggers.txt:284](../../../common/scripted_triggers/lok_scripted_triggers.txt#L284). Decide whether the unitary state should share a continuation or have its own endpoint; do not silently extend it. |
| P-2 | Starting Kusnurk disables elections. Normal federal/confederal settlement events do not enable them. Thus the script does not enact an electoral transition on those routes. This may be intentional council government, so it is a design question rather than a proven bug. | [history/countries/KUS - Kusnurk.txt:95](../../../history/countries/KUS - Kusnurk.txt#L95); [events/KUS_events.txt:978](../../../events/KUS_events.txt#L978); [events/KUS_events.txt:1004](../../../events/KUS_events.txt#L1004). Confirm intended election rules before changing them. |
| L-1 | `KUS_crown_new_government_desc` is missing. All 197 focus names exist and this is the only missing focus description found by direct parsed-focus lookup. The generic localisation analyser also emits false positives for nested event IDs/province IDs. | [common/national_focus/KUS.txt:4150](../../../common/national_focus/KUS.txt#L4150); [localisation/english/KUS_l_english.yml:894](../../../localisation/english/KUS_l_english.yml#L894). Add an empty description if no approved text is available. |

## Runtime-sensitive concerns

- **Civil-war resolution:** the capitulation handler grants victory based on
  persistent side flags and the other country's existence; it does not check
  the current victor or clear the side flags. Check third-party involvement,
  peace outcomes, and subsequent capitulations before asserting that its victory
  handling is reliable. Source: [common/on_actions/LOK_on_actions.txt:6197](../../../common/on_actions/LOK_on_actions.txt#L6197).
- **Dynamic-country continuity:** play both civil-war options and verify focus
  completion inheritance, advisor recruitment, army transfer and the copied
  tree. The tree's initial country selector is the literal KUS tag; static
  parsing does not establish how the cloned runtime country retains it.
- **Submarine reward:** Ensure We Can Strike Back adds two
  `ballistic_submarine_1` production lines without an explicit technology check.
  Verify this equipment's unlock and production behavior in the affected
  campaign: [common/national_focus/KUS.txt:6527](../../../common/national_focus/KUS.txt#L6527).
- **Reformed neighbors:** the 365-day idea removal waits for both dynamic
  republics' completion flags. If one ceases to exist before the other finishes,
  the independence event cannot meet both existence conditions. Confirm the
  intended surviving-state fallback: [common/ideas/lok_KUS_ideas.txt:1270](../../../common/ideas/lok_KUS_ideas.txt#L1270).

Technology-sharing semantics: [local reference, lines 447-457](../../../agent_configuration/references/wiki_doc/Technology%20modding%20-%20Hearts%20of%20Iron%204%20Wiki.md#L447), especially the enrollment and `available` paragraphs; [upstream wiki](https://hoi4.paradoxwikis.com/Technology_modding#Technology_sharing_groups). The live wiki fetch returned HTTP 401; the supplied local reference was readable.

## Checks that passed

- Parsed all **197** Kusnurk focuses: no missing focus prerequisites/relative
  references, duplicate Kusnurk focus IDs across trees, or exact position overlaps.
- No duplicate `KUS_` / `LOK_NEK` event definitions found across active events.
- All 197 focus icons resolve against mod plus installed base-game interface
  definitions; an initial mod-only scan was correctly treated as incomplete.
- Reformed-neighbor release/independence events, associate effects, bilingualism,
  cultural-unification decisions, and their localisations exist; these systems
  are not merely empty focus stubs. Their runtime behavior remains untested.
- Shared integration variables are copied into the dynamic modifier; explicit
  invitation acceptances call the synchronization effect. A weekly refresh
  already exists; this task added no recurring loop.

## Repair order

1. Resolve F-1/F-2 and K-1/K-2/K-3 before describing these branches as playable.
2. Repair sharing and displayed threshold mismatches (F-3/F-4), then the two
   diplomacy transition cases (F-5/F-6).
3. Decide the unitary/election design questions, fill the missing description,
   then play through federal, confederal and both Katzenursk civil-war choices.

The original coup request did not repair these findings. The subsequent user-approved repairs and their remaining engine checks are tracked above.
