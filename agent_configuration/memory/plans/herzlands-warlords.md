# Herzlands warlords: Ambivalent, Regionalist, Uniter

26 December 2026, updated 27 December (Claude). Stages 0 to 3 are implemented, only partly tested in game, the rest is a plan. Design from the user's shared ChatGPT conversation, latest version of each rule, updated with their answers of the same day. Working IDs still need id_check.py.

## Rules

| | Ambivalent (start) | Regionalist | Uniter |
|---|---|---|---|
| Claims | Existing | Fixed state list per country or path | All Herzlands |
| Wins by | Cannot | End of Herzlandish Strife | Reunification, at peace |
| Keeps the strife going while independent | Yes | Until it realizes its regional identity | Yes, until it reunifies |
| Can collapse from war support | No | No | Yes |

- **Commitment**: by focus, decision or event. Anyone still Ambivalent on day 1825 becomes Regionalist, except AUR, TAI, CLE, HYP, NEU, MEW and PRL, which stay Ambivalent until their content gives them a goal. Regionalist to Uniter only through explicit content. A Uniter proclamation is global news, once. Regionalist commitments are not, up to 26 countries commit on the same day.
- **Puppeted or defeated**: becomes Regionalist for good, limited to its own land. Capitulation alone changes nothing. Countries that start as puppets (CLE, PAW) are exempt until first freed.
- **Qualifying opponent**: an independent Ambivalent or Regionalist warlord. Puppets never count, whoever the overlord is. Factions are ignored.
- **Expectations of Victory**: a Uniter at war with at least one uncapitulated qualifying opponent loses 1% war support weekly. Never stacks.
- **Territory**: +0.3% for each state taken from a qualifying opponent, +0.3% again when that state is annexed, -0.3% for each state lost to one.
- **End of the strife** (27 December, replaces the per-country Regionalist victory): checked weekly, once for everyone. No independent Ambivalent or active Uniter left, every independent Regionalist has taken its identity decision, which needs 80% of its ambitions (itself or through subjects), no warlords at war with each other, nobody has reunified the Herzlands. Global news, then every remaining warlord gets 10% stability, 150 political power, and loses its warlord spirit, its katzen_collapse spirit and herzlands_unification_cat. reunite_herzlands removes the katzen_collapse spirit of the Uniter too. Ambitions are the Herzlands states it has a core or a claim on. Claims are never given up dynamically.
- **Warlord spirits**: Herzlands Warlord State, Regionalist Herzlands Warlord or Uniter Herzlands Warlord, same modifiers. They cancel war support loss from offensive wars, casualties, bombing and convoys. Expectations of Victory still applies.
- **Collapse** (user, 27 December): the Uniter is wiped out. Every Herzlands nation with cores in its land returns as two rival sides of a civil war, both at war with the Uniter. See stage 4.

- **After the strife** (user, 27 December): either victory ends it for everyone. Every warlord swaps its spirit for herzlands_post_strife_settlement (180 days), then takes lok_herzlands_look_outwards: communists the Socintern, democrats ZETO, fascist Uniters except AUR the KW, neutral or rejected Uniters the Flusionian Treaty Organization (lok_fto.md). Others stay alone. The category stays open and Disarray of the Collapse is no longer removed for free.
- **Allies**: Uniters except AUR can turn on independent allies (herzlands_backstab_ally).

## What the code check changed

1. **Collapse can be literal.** lok_defines.lua sets MIN_WAR_SUPPORT = -1.0, so war support really goes below zero. Collapse triggers below 0%, not at 0%.
2. **Declaring war costs 20%** in vanilla (WAR_SUPPORT_OFFNSIVE_WAR). Since 27 December the warlord spirits cancel it through the dynamic modifier lok_herzlands_warlord_war_support, so AI Uniters attack from 20% war support.
3. **Native claims are enough, no array needed.** Counting cores or claims means coring a claimed state changes nothing. The only script removing claims is a BSS event. Two consequences: any script giving a warlord a claim or core in the Herzlands also widens its goal, and the shared effects must strip old claims when a country is reset, collapses or goes from Uniter to Regionalist.
4. **Annexation can be detected without tracking campaigns.** Flag the state when it is captured from a qualifying opponent, clear the flag when it is lost. In on_peaceconference_ended, pay for flagged states now owned and clear them. Eligibility is therefore fixed at capture, before any puppeting. States an ally captured pay nothing.
5. **Restoring borders needs a new record.** previous_owner is overwritten on each ownership change. Store the starting owner of every state at startup.
6. **current_herzlands_state_count starts correctly**, contrary to the conversation: the Herzlands array is itself built from those starting states. It then follows control, not ownership.
7. **Scale**: 282 Herzlands states at start with Potkin, reunification needs more than 212 (75% rounded). SIL starts with 34, PRL 21, WPR 20, CAT 19, LIO and FRA 17, AUR and OST 15, TAI 13. A 35-state TAI holds an eighth of the Herzlands.
8. **AUR is excluded from the generic reunification decision.** Two of its focuses set KTZ_UNITED_AUR instead. Those become its Uniter victory.
9. **SIL already has the right hook.** Mission SIL_crush_all_rebels requires CLE, PAW, KTW, KVK and KKH to be gone and fires LOK_SIL.2.
10. **Existing weekly war support**: the PAW spirits reach +1% and AUR's Kaiser modifier up to +0.3%. herzlands_warlord_idea adds +0.2% to each of the weekly bombing, casualties and convoy effects. PRL_south_looks_to_roqualia is -10% weekly, which would collapse a Uniter PRL in weeks: check it cannot be active then.
11. **Non-core states already cost war support.** calculate_stab_ws_hit_from_noncore takes 1% war support and stability per owned non-core state, 0.5% if claimed. For a Uniter, annexing a state therefore gives 0.6% and costs 0.5% until cored. 60 uncored states cost 30%. This could collapse a winning Uniter, so an active Uniter is exempt from the war support half on Herzlands states.
12. **CLE and PAW start as SIL's puppets**, hence the exemption above.

## Regionalist claims

Each list is a fixed list of state IDs in script, granted on commitment. Own cores always count as well. The user specifies the other countries one by one. Until then a country only gets its own land.

| Country | Claims | Ambitions | Needed (80%) |
|---|---|---|---|
| CLE . Former lands of SIL | 66, owns 11 | 53 |
| PAW, KKH, KVK, KTV | Former lands of SIL, the 34 states it starts with: 13 19 21 23 27 29 30 31 34 36 38 39 42 43 44 45 47 50 57 282 375 and 653 to 665 | PAW 42, owns 8. The others 34 | 34 and 28 |
| AKR | 19 23 41 375 663 664 665 1458 | 9 | 8 |
| PMB | 15 25 600 601 663 1458 1465 1503 | 10 | 8 |
| BLM | None (user) | 3 | 3 |
| To specify | ELO HYP NEU FRA NKB OST WPR STR LIO CAT MEO HIM IMF PLI NAV MEC PTQ KPK KTW POT, late spawns, and the Regionalist paths of TAI, AUR, SIL, MEW and PRL | | |

The user paints the claims on the maps in agent_tools/output/herzlands_claim_maps (27 December, not for AUR and MEW, two versions for TAI). Read them with python agent_tools/herzlands_claim_maps.py read. export never overwrites a map.

- PAW's list includes 5 of its cores, held by SIL at start.
- Everyone who claims the former lands of SIL needs 80% of an overlapping list, so only one of them can win.
- These nations get their claims when they break away from SIL (lok_herzlands.31), CLE without the TAI part. The right to core at 40% still comes with the Regionalist type.

## War decisions

All in the existing herzlands_unification_cat, targeted, only at peace. One at a time: a 30-day preparation sets a flag that hides the others, and conditions are checked again before the war starts.

| Decision | Who | Target | War goal | AI uses it when |
|---|---|---|---|---|
| Unification war | Every Uniter except AUR and TAI while their content runs | Any Herzlands warlord outside its faction, in reach | Annex everything | War support above 20% |
| Claim war | Every committed Regionalist with content still running | Any country outside its faction holding one of its ambition states | Take claimed states | Below 80% |
| Break Alliance | Same | A faction member holding one of its ambition states | Take claimed states | Below 80%, and no claim war target exists |

Campaigns of Uniters take 60 days and warn the target at the start (lok_herzlands.15). AI Uniters only attack a player when no AI target is in reach. A Regionalist whose claims do not cover the whole target first demands the claimed states (lok_herzlands.16). AI targets refuse, or accept half of the time when their army is less than a quarter as strong. Without an agreement the war comes after the usual 30 days.

MEC (user, 27 December): a Uniter first demands that it submits (lok_herzlands.28). An AI MEC accepts an AI and refuses a player, and is annexed if it accepts. AI Uniters only turn to MEC when nobody else outside their faction is in reach.

A new Uniter annexes its Herzlander puppets by event (lok_herzlands.26) and gets 40% compliance in their states, except PRL and AUR for now.

- **Reach** (user, 27 December): all three only against a country that borders us, itself or through a subject. Unreachable targets stay visible but greyed out for Regionalists and are hidden for Uniters. MEC can also be attacked by whoever controls a starting coastal state of ELO, CLE or AUR, NAV by whoever controls one of FRA or PTQ (lok_controls_coast_facing_MEC and _NAV).
- If the holder is a puppet, the decision targets its overlord. The country's own subjects are never targets, their land already counts.
- Break Alliance first leaves the faction, or expels the target if the country leads it.
- The 80% limits apply to the AI. A player may use the decisions above 80%.
- The scripted CLE and PAW wars were removed on 27 December, including CLE_demand_land_from_TAI.
- Uniters have no Break Alliance: a Uniter whose only neighbours are allies has no target. TAI and AUR keep their own content wars.

## Stages

Each stage passes check.py and can be played before the next.

**0. Collapse prototype. Replaced by stage 4 and removed.**

**1. Types. DONE**, with the claims highlight (a second on_map_area in herzlands_unification_cat, next to the existing one), the war support exemption, the CLE and PAW claim lists and the reset when puppeted. validate_herzlands.py exists already.
- New lok_herzlands_effects.txt with its .md, lok_herzlands_triggers.txt. Script constants come with the first numbers, in stage 2.
- Parameterless effects: lok_become_herzlands_regionalist, lok_become_herzlands_uniter, lok_reset_herzlands_regionalist. All safe to repeat.
- Remove the five-type block in LOK_on_actions.txt (from about 8122). Retire the Hegemon, Independentist and Stabilizer flags, their scripted localisation and their use in SIL_decisions.txt, FRA.txt and CKG_nobles_effects.txt.
- Rework lok_herzlands.1 into the day-1825 commitment. Its two coring reductions stay, granted once per country on commitment.
- Late spawns (KKH, KVK, BLM and others): Ambivalent before the deadline, Regionalist after it or if released without content.

**2. Victories. DONE**, reworked on 27 December: the strife ends weekly for everyone at once, there is no decision any more. Counts are refreshed weekly, after peace conferences and on commitment, not on every occupied state, since only ownership counts.
- Fulfilment is counted from native cores and claims within global.herzlands_states_array, refreshed weekly and when land changes hands, and stored in one variable for display and AI.
- Claim lists for the other countries, one branch each in lok_grant_herzlands_regionalist_claims.
- Weekly check lok_check_herzlandish_strife with the trigger lok_herzlandish_strife_is_over.
- Uniter victory reuses the existing reunite_herzlands decision (user), no second one. It requires an independent Uniter at peace. Since 27 December it needs the capital in state 509 and no other independent warlord, not a number of states. A Uniter that has reunified is immune to collapse and stops blocking the others.
- Category text: type, progress, and the names of the countries still blocking.

**3. War support and war decisions. DONE.** A Uniter below 0% collapses (stage 4). Debug decisions "Become a Uniter" and "Become a Regionalist" allow testing before stage 5.
- Expectations of Victory spirit, reusing an existing sprite.
- Capture and loss in the existing on_state_control_changed, only between countries at war. Annexation as in point 4.
- Daily check through on_daily_ZZZ looping over an array of active Uniters. No daily or weekly loop over all countries. Assignment effects also refresh at once, so a new Uniter immediately relieves the Uniters fighting it.
- The three war decisions.
- Warnings at 30%, 15% and 5%, once per drop.

**4. Collapse. DONE, the parts after 4a are untested in game.** Design by the user on 27 December, replaces the prototype and its surviving rump. **Civil wars were removed the same day (too complex, too many dynamic tags): no rivals, no dynamic tags, only original tags.** Lines marked (default) are Claude's proposals.

*Day 0, war support below 0%*
1. News, and the Uniter gets the spirit To The Bitter End: it only surrenders once everything has fallen, cannot train divisions or build ships, and has -50% army attack, defence and organisation. Its subjects go free and it leaves its faction, or dissolves it if it leads.
2. Everyone at war with it is informed.
   - Regionalists get white peace and their cores back. They choose whether to keep the other states they occupy, the AI always does. The occupied states are flagged first, since white peace hands them back.
   - Other Uniters stay at war and choose whether to declare war on every splinter, the AI always does.
   - Ambivalent warlords and foreign countries are treated like Regionalists (default).
   - Living nations at peace with it, freed subjects included, get their cores back, with an event.
   - Land outside the Herzlands (owned by no warlord at the start) goes back to its original owner. A dead one is released without fighting, on its original cores, with 2 infantry and 2 motorized divisions per state. Land the original owner cannot take stays until the fall.
3. Every other Herzlands nation with a core in its land returns, breakaways of Elwin included. The Uniter's own nation does not, and its player is out of the game.
   - It gets its original capital, or its most populated core state if that is taken, a random ideology and its original tag.
   - Nations with the fewest free cores choose first, since SIL's cores overlap with those of eight others. Those without a free capital choose last (default).
   - Once all have their capital, each grows to one connected block of 1 to 4 of its free cores, at random.
4. Each side gets 6 infantry and 6 motorized divisions per state it owns at the start, some fuel, and a share of the army, air force and navy, and is at war with the Uniter. Sides are not at war with each other (default). Ships only go to sides with a port (default).

*Until the Uniter falls*
5. Half of its forces are handed out on day 0, the rest in equal weekly parts over five weeks (default), so it ends without an army.
6. After 180 days it falls in any case (default), in case nobody can reach an island.

*The Uniter falls*
7. No peace conference. A Uniter that surrenders without collapsing gets a normal one. Every enemy owns what it controls. The rest goes to neighbouring splinters, or to neighbouring victors without splinters. Subjects go free.
8. Each side gets cores and claims on its own land. Its other old cores in the collapsed area are removed (default), so borders really change.
9. All sides are Regionalists without national content. They never keep the strife going.

*Engine findings*
- No peace conference for the Uniter: on_capitulation_immediate runs before it. Handing over the land there is not enough, a conference still opened in the test. The wars must end there first (untested). Same function for the 180-day limit.
- Surrender needs 80% by default (BASE_SURRENDER_LIMIT). The surrender_limit modifier raises it, whether to exactly 100% must be tested. States without victory points may still be uncaptured then, step 7 covers them.
- Reusable: the unit share and garrison code of the BSS collapse, change_tag_from for players.

*Order of work*
- 4a. BUILT, partly tested: lok_herzlands_collapse_effects.txt, started by the debug decisions "Collapse Elwin into Civil Wars" and "Collapse this Warlord". "Fell Collapsing Uniters Now" skips the fighting. Results are the "collapse test" lines in game.log. Questions: do the paired civil wars start and survive the fall, does the Uniter vanish without a peace conference or a crash, does it surrender only after losing everything. First test (2026-12-27): the start works, 4 civil wars, 10 sides, all at war with the Uniter, half of the forces handed over. The crash on the next day was the old AI navy crash, see CURRENT_STATUS. Second test: no crash, the fall works without a peace conference, all land is handed over and the civil wars go on. Civil wars are gone since.
- 4b to 4e. BUILT (27 December), untested: ships only for sides with a port, the events for enemies, other Uniters, living warlords and the Uniter, cores and claims at the fall, all sides as Regionalists, the trigger below 0% war support. The prototype is removed.
- The Uniter keeps only its starting cores in the lost land, so its nation can return in a later collapse (default).
- An occupied state that is a core of another living warlord goes to that one, unless it is also a core of the occupier (default).

**Coring rights and the east** (user, 27 December, DONE, untested in game)
- Coring array of the whole Herzlands only for Uniters, at 80%, AUR included. Never for confederal PRL. Regionalists get their claims at 40%.
- STR and PTQ start as Regionalists. STR claims the starting cores of MEW, PTQ the 21 states of its painted map.
- AI Regionalists take no claim war or Break Alliance before 105.
- The wars of MEW against STR, PTQ, WPR and IMF core every state the target owns. MEW_form_eastern_communes needs Struken (121). MEW_form_CSS asks WAC (LOK_MEW.2), the name comes either way. KTZ_unite_east_felinea is gone.
- Every Uniter proclamation needs peace.

**4b. Noble houses of the Cat Kingdom. DONE, untested in game** (user, 27 December). When a crowned TAI collapses, its 8 most influential houses that hold land become dynamic countries with all their states instead of the dead nations. Crownland and the land of smaller houses stay with TAI until it falls. Houses are neutral, absolutist Regionalists with cores on their land and claims on their historical states. Mewry leads House von Pawlissier, the other named heads do not move yet (user), except Meorner, since the Knights reuse LIO. The Logistics Clique reuses OST and the Trader Guilds PRL when those are dead. All other heads have fixed names (user). See common/scripted_effects/lok_noble_house_effects.md. Test with "Debug: Annex the Northern Herzlands for the Noble Houses", wait two days, then "Debug: Collapse this Warlord".

**5. Countries.** Requested by the user on 27 December. 5a to 5e are DONE and untested in game, with SIL and PRL of 5f. Open: AUR, TAI, the claim lists and the AUR focus weights. Lines marked (default) are Claude's proposals. CLE, HYP, NEU, MEW (while communist) and PRL (while democratic) are never assigned Regionalist on day 1825: holding their own cores they would realize their identity at once and lose the Uniter path.

**5a. Realize Our Regional Identity**

- New decision herzlands_realize_regional_identity for every Regionalist: independent, at peace, 80% of the ambitions held (existing count: owned by itself or its subjects).
- Gives 10% stability, 150 political power, the country's regional name if it has one, and the flag lok_herzlands_identity_realized. The reward leaves lok_accept_herzlandish_borders. Removing the warlord spirit and the collapse spirits stays in the final event (default).
- Afterwards the category and the claims button stay. Claim war, Break Alliance and becoming a Uniter are gone. A war already in preparation is cancelled.
- lok_is_seeking_herzlands_identity replaces lok_is_unsatisfied_herzlands_regionalist. Losing land later does not undo it (default). Being puppeted does, through lok_reset_herzlands_regionalist.
- Splinters and other warlords without national content take part like everybody else.
- The AI takes it as soon as it can.
- Regional names: PAW Nordherzlands Ordenstaat. Everyone else keeps its name until the user gives one.

**5b. The Elwin collapse (LOK_SIL.1, day 365)**

| Country | Content |
|---|---|
| CLE, PAW | "Freed from Elwin's Grasp" for 365 days: political power +25%, military factory construction +20%, recruitable population factor +20%. Given once, from LOK_SIL.1 and from any earlier or other release |
| CLE | When the spirit is gone: decision to attack PAW (30 days of preparation, at peace, annex). It needs its own decision, because the claim war is for Regionalists only and CLE is no longer assigned that type |
| CLE | "Proclaim Itch's Ambitions": controls both Pawris states (62 and 1464) and CLE_Itch leads the country. Uniter |
| KTW | On KTW_event.3 (periphery secured): "Repair of Katown" for 365 days, factory repair +50%, productivity regrowth doubled (lok_country_weekly_productivity_regen equal to the base 0.0005) |
| KTW | When the spirit is gone: decision, name United North-Felinean States, Uniter. A KTW that failed the periphery never gets it |
| HYP | "March to Katown" from the rebellion on: 360 days with division training 50% faster (training time -33%) and factory output +25%. At the end war on every holder of a starting core of BLM, KVK, KTV or KTW: 23 29 31 34 36 44 45 509 661 662 663 664 665. Puppet holders count as their overlord, own subjects and faction members are skipped (default) |
| HYP | Controls 509 after the march: decision, name Greater Hypurrborean Mekhanate, Uniter |
| NEU | "Become Uniter" when it controls 509. NEU_meo_blitz and NEU_seize_the_north stay, the second one attacks KTW |

- "Control Katown" means state 509 (default).
- Proclaiming needs control and independence, not peace (default). A proclaimed name is replaced when the Herzlands are united.
- CLE and NEU join lok_waits_for_herzlands_content, so the day-1825 event skips them. Generic unification wars are gated by the new lok_has_own_herzlands_wars (AUR, TAI) instead.
- The new decisions sit in herzlands_unification_cat. KTW_katown_struggle disappears when the struggle ends.

**5c. Names of a united Herzlands**, set by reunite_herzlands. If the condition fails the country gets KTZ_UNITED as today.

| Country | Name | Condition |
|---|---|---|
| CLE | Grossitchischesreich (written with a sharp s) | CLE_Itch leads |
| MEW | Confederated Socialist States of Felinea | has_communist_gov_group |
| NEU | Neu-Katzenartig Imperium | |
| SIL | Vereinigter Katzenstaatreich | SIL_Elwin leads |
| KTW | United Felinean States | |
| HYP | Grand Mekhanate of Felinea | |

- One name for all ideologies per tag. SIL gets a new tag, SIL_AFFIRMED has the name for fascism only and is unused.
- LOK_achievements.txt checks KTZ_UNITED by name, so the new tags are added there.
- No new flags. Without a flag file the tag keeps the country's own flag, like MEW_CSS and SIL_REFORMED.

**5d. Meownich**

- Remove MEW_up_the_seaboard (OST) with its texts. MEW_invade_struken, MEW_trigger_quarries_civil_war (PTQ) and MEW_attack_WPR stay. MEW_liberation_of_zuspri (IMF) was not mentioned and stays.
- Uniter by decision, at peace, controlling 121 (STR), 1428 (WPR), 481 (PTQ) and 1469 (LIO).

**5e. Shelve Frankfurr**

- One scripted trigger, lok_fra_content_is_enabled = { always = no }, is the switch. Setting it to yes brings everything back, no file is removed or commented out.
- It gates the selection of FRA_TREE (FRA then falls back to generic_focus), FRA_idea_start_strikes in the history file, the categories FRA_remnant_alliance and FRA_three_civil_war, and FRA_report.3 and .4. FRA_report.4 would otherwise fire at the Elwin collapse and complete FRA focuses without the tree.
- FRA keeps the shared spirits: warlord spirit, collapse spirit, conscription and economy.
- FRA is not marked nation_content_ended, that would hide the Herzlands decisions. Its charter focus is out of reach, so it becomes a Regionalist on day 1825.

**5e2. Shelve Pawris** (user, 27 December), like Frankfurr: lok_paw_content_is_enabled gates PAW_TREE and its three starting spirits. Its only event is fired by the tree and its decisions were already commented out.

**5f. Other countries, unchanged from before**

| Country | Becomes Uniter |
|---|---|
| AUR | Automatically, on AUR_chew_slowly or AUR_i_need_it_all |
| PRL | PRL_event.8 from PRL_the_south_ascendant: confederation of Felinean States, or annexation with Growlzi (see countries/PRL.md) |
| SIL | Automatically, on LOK_SIL.2 |
| TAI | At the coronation (user, 27 December, DONE), without coring rights: it cores through noble houses |

**Order:** 5a, 5b with 5c, 5d and 5e, then 5f with the claim lists from the painted maps and the AUR focus weights.

**Checks:** validate_herzlands.py gets: every proclamation goes through lok_become_herzlands_uniter, every united name has its texts and achievement entry, each timed spirit unlocks its decision, no FRA content runs while the switch is off. Then check.py, id_check.py and validate_performance.py. The user tests the Elwin collapse in game.

**Answers of the user (27 December)**

- CLE and NEU that never reach their goal stay Ambivalent until somebody conquers them. No fallback.
- HYP's march opens when the rebellion starts.
- MEW keeps 1469 (LIO): with the pact (signed_regency_pakt) it joins Auralia's attack on LIO and MEO. Without it, MEW_strike_at_the_south from 106.1.1 attacks both.
- The other Regionalists keep their names until the user gives new ones.
- CLE needs Itch in power for the proclamation and for the united name.
- KTW_assault_pyramid moved to herzlands_unification_cat, so the neighbours of a sealed Katown finally see it. The country, its subjects or its faction members must control the whole ring around 509: 34, 36, 44 and 45 (user, 2027-01-01).
- A dead KTW never returns in the collapse of a Uniter, only from LOK_SIL.1 (user, 2027-01-01). Its land goes to the neighbouring heirs at the fall.
- LOK_SIL.1 gives KTW cores on all 11 states of Greater Katown at once, after the state transfer, which goes by cores.
- Splinters are ordinary Regionalists: same category, claim wars and identity decision. After the fall of the Uniter they hold all of their cores, so they decide as soon as they are at peace.

- CKG_clear_kingdom_coring claims the whole Herzlands at coronation. Check that the conquest focuses and house claims work before moving those claims to the proclamation.
- Both SIL "dial back" decisions already lead to Regionalist, so merge or differentiate them.
- FRA's internationalist charter makes it Regionalist (done, out of reach while FRA is shelved, see 5e).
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

**6. AI and balance.** Uniter AI avoids new wars against qualifying opponents when war support is low. Regionalist AI wars only through the claim decisions and its own content. New validate_herzlands.py: exactly one type per country, no retired flags, no direct flag writes outside the shared effects. Then user playtests and tuning, starting with the weekly 1%.

## Known weak points

- A TAI that takes no coronation never becomes a Uniter and has no coring rights in the Herzlands. AUR becomes one with AUR_chew_slowly or AUR_i_need_it_all (27 December).
- An AUR or TAI that never reaches its goal stays Ambivalent and blocks every Regionalist while independent.
- A large collapse creates dozens of countries at once.
- A Uniter can delay proclaiming (MEW by decision, PRL through The South Ascendant) and conquer first without pressure. Accepted for now, content can force it later.
- At 80%, overlapping claims rarely force a fight. Paths that need a specific region must list it as an extra objective.
- The strife can last forever if a Regionalist cannot reach 80%, or CLE, HYP or NEU survive without proclaiming, and nobody finishes them off.
- A peace deal that puppets instead of annexing gives only the capture reward.
- Nobody can commit to a type any more once the strife has ended.

- Attacking the overlord of a puppet that holds our claims gives a war goal without states of its own. The peace conference has to do the rest.

## Older scripted wars between warlords

They ignore types, peace and the one war at a time rule. The CLE and PAW ones are gone, the user decides on the rest.

| Decision | War | From |
|---|---|---|
| NEU_meo_blitz | NEU against AKR BLM PMB SIL | 106.6.1 |
| NEU_seize_the_north | NEU against KVK KKH KTV SIL KTW | 107.1.1 |
| MEW_invade_struken, MEW_attack_WPR, MEW_liberation_of_zuspri, MEW_strike_at_the_south | MEW against STR, WPR, IMF, LIO and MEO | 101.1.1 to 106.1.1 |
| PTQ_invade_struken | PTQ against STR | |
| PRL_safeguard_WPR (the wars against CLE, NEU and PAW are shelved) | PRL against WPR | 103.6.1 |
| alice_destroy_silbershirts | KVK against SIL | 106.1.1 |

## Settled by the user

- The collapsing Uniter is always wiped out (27 December, replaces "the player is not removed"). Its player loses the game.
- Regionalist claims are specified country by country, as native claims from fixed state lists.
- FRA's charter gives Regionalist.
- TAI becomes a Uniter at the coronation, whatever its size (replaces the 35 states).
- Claude drafts all texts as bland placeholder sentences saying what happens, without the ! mark.

- AUR and TAI never get the day-1825 event.
- AUR has the country flag exempt_from_warlord_collapse_mechanics: no war support pressure, never turned Regionalist while its content runs. Its own two collapses (sanity 0, out of time) start the shared collapse.
- An active Uniter loses no war support over non-core Herzlands states. The stability loss stays.
- Regionalists get a map button showing their claims.
- reunite_herzlands is reused.

## Open

- Claim lists of every country except CLE and PAW.
