# Herzlands warlords: Ambivalent, Regionalist, Uniter

26 December 2026 (Claude). Stages 0 and 1 are implemented and untested in game, the rest is a plan. Design from the user's shared ChatGPT conversation, latest version of each rule, updated with their answers of the same day. Working IDs still need id_check.py.

## Rules

| | Ambivalent (start) | Regionalist | Uniter |
|---|---|---|---|
| Claims | Existing | Fixed state list per country or path | All Herzlands |
| Wins by | Cannot | End of Herzlandish Strife | Reunification, at peace |
| Blocks Regionalist victory while independent | Yes | No | Yes, until it reunifies |
| Can collapse from war support | No | No | Yes |

- **Commitment**: by focus, decision or event. Anyone still Ambivalent on day 1825 becomes Regionalist, except AUR and TAI, which stay Ambivalent until their content gives them a goal. Regionalist to Uniter only through explicit content. A Uniter proclamation is global news, once. Regionalist commitments are not, up to 26 countries commit on the same day.
- **Puppeted or defeated**: becomes Regionalist for good, limited to its own land. Capitulation alone changes nothing. Countries that start as puppets (CLE, PAW) are exempt until first freed.
- **Qualifying opponent**: an independent Ambivalent or Regionalist warlord. Puppets never count, whoever the overlord is. Factions are ignored.
- **Expectations of Victory**: a Uniter at war with at least one uncapitulated qualifying opponent loses 1% war support weekly. Never stacks.
- **Territory**: +0.3% for each state taken from a qualifying opponent, +0.3% again when that state is annexed, -0.3% for each state lost to one.
- **Regionalist victory**: no independent Ambivalent or active Uniter left, at least 80% of its ambitions owned by it or its subjects, at peace with all warlords, plus any objective its content adds. Ambitions are simply the Herzlands states it has a core or a claim on. Claims are never given up dynamically.
- **Collapse**: ideology change, nations released, peace with everyone, content ended, generic global news. The player is not removed and keeps playing the rump. The rump and every splinter become contentless Regionalists claiming only their own land.

## What the code check changed

1. **Collapse can be literal.** lok_defines.lua sets MIN_WAR_SUPPORT = -1.0, so war support really goes below zero. Collapse triggers below 0%, not at 0%.
2. **Declaring war costs 20%.** Vanilla WAR_SUPPORT_OFFNSIVE_WAR = -0.2 is not overridden (defensive is +0.2). A Uniter under 20% collapses right after attacking. PRL starts at 20%, AUR at 70%, MEW at 80%, SIL and TAI at 50%. The conversation's survival tables ignore this. The category text must warn about it and the AI must check it.
3. **Native claims are enough, no array needed.** Counting cores or claims means coring a claimed state changes nothing. The only script removing claims is a BSS event. Two consequences: any script giving a warlord a claim or core in the Herzlands also widens its goal, and the shared effects must strip old claims when a country is reset, collapses or goes from Uniter to Regionalist.
4. **Annexation can be detected without tracking campaigns.** Flag the state when it is captured from a qualifying opponent, clear the flag when it is lost. In on_peaceconference_ended, pay for flagged states now owned and clear them. Eligibility is therefore fixed at capture, before any puppeting. States an ally captured pay nothing.
5. **Restoring borders needs a new record.** previous_owner is overwritten on each ownership change. Store the starting owner of every state at startup.
6. **current_herzlands_state_count starts correctly**, contrary to the conversation: the Herzlands array is itself built from those starting states. It then follows control, not ownership.
7. **Scale**: 279 Herzlands states at start, reunification needs more than 209. SIL starts with 34, PRL 21, WPR 20, CAT 19, LIO and FRA 17, AUR and OST 15, TAI 13. A 35-state TAI holds an eighth of the Herzlands.
8. **AUR is excluded from the generic reunification decision.** Two of its focuses set KTZ_UNITED_AUR instead. Those become its Uniter victory.
9. **SIL already has the right hook.** Mission SIL_crush_all_rebels requires CLE, PAW, KTW, KVK and KKH to be gone and fires LOK_SIL.2.
10. **Existing weekly war support**: the PAW spirits reach +1% and AUR's Kaiser modifier up to +0.3%. herzlands_warlord_idea adds +0.2% to each of the weekly bombing, casualties and convoy effects. PRL_south_looks_to_roqualia is -10% weekly, which would collapse a Uniter PRL in weeks: check it cannot be active then.
11. **Non-core states already cost war support.** calculate_stab_ws_hit_from_noncore takes 1% war support and stability per owned non-core state, 0.5% if claimed. For a Uniter, annexing a state therefore gives 0.6% and costs 0.5% until cored. 60 uncored states cost 30%. This could collapse a winning Uniter, so an active Uniter is exempt from the war support half on Herzlands states.
12. **CLE and PAW start as SIL's puppets**, hence the exemption above.

## Regionalist claims

Each list is a fixed list of state IDs in script, granted on commitment. Own cores always count as well. The user specifies the other countries one by one. Until then a country only gets its own land.

| Country | Claims | Ambitions | Needed (80%) |
|---|---|---|---|
| CLE | TAI: 69 78 84 535 536 537 538 1452 1453 1454 1455 1456 1457. PAW: 42 43 50 62 474 479 645 646 647 648 655 656 1464 | 41, owns 11 | 33 |
| PAW | SIL's starting cores: 13 19 21 23 27 29 30 31 38 39 42 43 47 50 57 282 375 653 654 655 656 657 658 659 660 661 662 663 664 665 | 38, owns 8 | 31 |
| To specify | ELO HYP NEU FRA NKB OST WPR STR LIO CAT MEO HIM IMF PLI NAV MEC PTQ KPK KTW, late spawns, and the Regionalist paths of TAI, AUR, SIL, MEW and PRL | | |

- PAW's list uses all 13 of its cores, 5 of them held by SIL at start.
- CLE and PAW share 17 ambition states. Together they need 64 of the 62 states involved, so they cannot both win unless one is the other's subject.
- SIL also owns 34, 36, 44 and 45, which are not its cores, so PAW does not claim them.

## War decisions

All in the existing herzlands_unification_cat, targeted, only at peace. One at a time: a 30-day preparation sets a flag that hides the others, and conditions are checked again before the war starts.

| Decision | Who | Target | War goal | AI uses it when |
|---|---|---|---|---|
| Unification war | Uniters without content: SIL, MEW, PRL | A neighbouring Herzlands warlord outside its faction | Annex everything | War support stays safely above 0% after the 20% offensive cost |
| Claim war | Every committed Regionalist with content still running | Any country outside its faction holding one of its ambition states | Take claimed states | Below 80% |
| Break Alliance | Same | A faction member holding one of its ambition states | Take claimed states | Below 80%, and no claim war target exists |

- If the holder is a puppet, the decision targets its overlord. The country's own subjects are never targets, their land already counts.
- Break Alliance first leaves the faction, or expels the target if the country leads it.
- The 80% limits apply to the AI. A player may use the decisions above 80%.
- lok_journal_entries.txt already has scripted wars such as CLE_fight_PAW (annex everything, from 105.6.1). List them in stage 3 and retire those the generic decisions replace.
- Uniters have no Break Alliance: a Uniter whose only neighbours are allies has no target. TAI and AUR keep their own content wars.

## Stages

Each stage passes check.py and can be played before the next.

**0. Collapse prototype. DONE, waiting for the user's test.** Debug decision lok_debug_collapse_uniter or console "event lok_herzlands.2 TAG". lok_herzlands.3 writes "collapse check" lines to game.log the next day. A debug event that collapses a chosen country in a multi-front faction war. The user tests that white_peace ends every war, land is released correctly and the player can continue as the rump. This is the only part that could force a redesign.

**1. Types. DONE**, with the claims highlight (a second on_map_area in herzlands_unification_cat, next to the existing one), the war support exemption, the CLE and PAW claim lists and the reset when puppeted. validate_herzlands.py exists already.
- New lok_herzlands_effects.txt with its .md, lok_herzlands_triggers.txt. Script constants come with the first numbers, in stage 2.
- Parameterless effects: lok_become_herzlands_regionalist, lok_become_herzlands_uniter, lok_reset_herzlands_regionalist. All safe to repeat.
- Remove the five-type block in LOK_on_actions.txt (from about 8122). Retire the Hegemon, Independentist and Stabilizer flags, their scripted localisation and their use in SIL_decisions.txt, FRA.txt and CKG_nobles_effects.txt.
- Rework lok_herzlands.1 into the day-1825 commitment. Its two coring reductions stay, granted once per country on commitment.
- Late spawns (KKH, KVK, BLM and others): Ambivalent before the deadline, Regionalist after it or if released without content.

**2. Victories.**
- Fulfilment is counted from native cores and claims within global.herzlands_states_array, refreshed weekly and when land changes hands, and stored in one variable for display and AI.
- Claim lists for the other countries, one branch each in lok_grant_herzlands_regionalist_claims.
- Decision End of Herzlandish Strife, with a shared trigger that focuses can reuse.
- Uniter victory reuses the existing reunite_herzlands decision (user), no second one. It requires an independent Uniter at peace. State 509 and the 75% threshold stay. A Uniter that has reunified is immune to collapse and stops blocking the others.
- Category text: type, progress, and the names of the countries still blocking.

**3. War support and war decisions.**
- Expectations of Victory spirit, reusing an existing sprite.
- Capture and loss in the existing on_state_control_changed, only between countries at war. Annexation as in point 4.
- Daily check through on_daily_ZZZ looping over an array of active Uniters. No daily or weekly loop over all countries. Assignment effects also refresh at once, so a new Uniter immediately relieves the Uniters fighting it.
- The three war decisions.
- Warnings at 30%, 15% and 5%, once per drop.

**4. Collapse**, in this order: mark as collapsing and stop rewards, white peace with every enemy, leave the faction, free subjects, return each state to its starting owner (released if dead, by cores if that fails), new ideology, end content with the existing nation_content_ended and generic_focus pattern, set every Herzlands country involved to Regionalist and strip its other claims, news.

**5. Countries.**

| Country | Becomes Uniter |
|---|---|
| AUR | Automatically, on AUR_chew_slowly or AUR_i_need_it_all |
| MEW | Decision at peace, controlling 121 (STR), 1428 (WPR), 481 (PTQ) and 1469 (LIO) |
| PRL | Decision at peace, after usf_formed with Growlzi |
| SIL | Automatically, on LOK_SIL.2 |
| TAI | Cat Kingdom at the size threshold. CKG_nobles_setup no longer assigns it at coronation |

- CKG_clear_kingdom_coring claims the whole Herzlands at coronation. Check that the conquest focuses and house claims work before moving those claims to the proclamation.
- Both SIL "dial back" decisions already lead to Regionalist, so merge or differentiate them.
- FRA's internationalist charter makes it Regionalist (done).
- List the Regionalist commitment focuses of TAI, ELO, FRA, PAW and AUR for the user's approval before writing them.

**AUR focus weights** (part of stage 5, independent of the other stages, so it can be done first)

Cause: the ordered list in common/ai_strategy_plans/AUR.txt ends at AUR_swallow_the_free_sun, the only one of 162 focuses with ai_will_do. Afterwards every available focus weighs the same, and the army, air, navy and Wunderwaffe branches outnumber the main path.

- Give every AUR focus an ai_will_do in three tiers: main path very high, economy medium, military and optional low. An available main path focus must always win.
- Extend the ordered list with the main path. The two endings exclude each other, so both can be listed.
  - Shared: they_wont_blunt_our_advance, going_for_the_throat, remove_the_blight, an_ultimatum, bomb_the_heart, victory_parades, looting_their_corpse, then chew_slowly or i_need_it_all, re_establish_the_katzregion, re_mint_the_katzmark.
  - Chew Slowly: put_out_the_fire through declaration_of_intent, the pawns and promises, a_small_foothold, the western flank, restructure_the_imperium, grand_reorganization, his_domain_will_be_ready.
  - I need it all: blood_sweat_and_blood, military_police, katzkommissars, look_to_his_domain through storm_the_pyramid, unto_the_breach, his_domain_is_ready and every prerequisite of it.
- Low, optional: faustian_offer, a_quick_detour, airdrop_cannon_fodder, and the three storm_the_pyramid follow-ups not needed by the ending.
- Weights cannot help when no main focus is available. Then the AI takes a filler focus of 35 to 140 days. Fillers of 70 days or more get the lowest weight.
- Gates to check, since they can leave the AI stuck for good: AUR_re_mint_the_katzmark needs over 150 civilian factories and blocks all of Chew Slowly after put_out_the_fire. Several focuses need peace, control of exact states or nuclear weapons. Any AI-only relaxation goes to the user first.
- Uniter timing: AUR stays Ambivalent until its focus, whatever the date.
- Check: a script walks both endings and fails if a main path focus is missing from the list or weighs less than a side focus.

**6. AI and balance.** Uniter AI avoids new wars against qualifying opponents when war support, minus the 20% offensive cost, is low. Regionalist AI wars only through the claim decisions and its own content. New validate_herzlands.py: exactly one type per country, no retired flags, no direct flag writes outside the shared effects. Then user playtests and tuning, starting with the weekly 1%.

## Known weak points

- Until stage 5 nobody can become a Uniter. SIL, MEW and PRL become Regionalists with their own land on day 1825, and nobody claims the whole Herzlands.
- An AUR or TAI that never reaches its goal stays Ambivalent and blocks every Regionalist while independent.
- The collapse returns land but no divisions, so revived nations start without an army.
- A Uniter can delay proclaiming (MEW and PRL by decision) and conquer first without pressure. Accepted for now, content can force it later.
- At 80%, overlapping claims rarely force a fight. Paths that need a specific region must list it as an extra objective.
- A peace deal that puppets instead of annexing gives only the capture reward.
- A late Uniter reopens the struggle for Regionalists that have not won yet. Past victories stay.

## Settled by the user

- The player is not removed on collapse.
- Regionalist claims are specified country by country, as native claims from fixed state lists.
- FRA's charter gives Regionalist.
- TAI proclaims at 35 owned states, checked only at peace.
- Claude drafts all texts as bland placeholder sentences saying what happens, without the ! mark.

- AUR and TAI never get the day-1825 event.
- An active Uniter loses no war support over non-core Herzlands states. The stability loss stays.
- Regionalists get a map button showing their claims.
- reunite_herzlands is reused.

## Open

- Claim lists of every country except CLE and PAW.
- Ideology after a collapse. The prototype uses neutrality, or authoritarian_democratic if already neutral.
