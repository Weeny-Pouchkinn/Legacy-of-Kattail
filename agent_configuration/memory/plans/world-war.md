# Interconnected world war

Status: 2026-12-26, the user accepted all defaults in section 1. Stage 0 is implemented and the user confirmed it works. Stage 1 is implemented and the user confirmed it works. Stage 2 is implemented, with corrections after the first in-game test, which the user accepted as good enough. Stage 3 is implemented, corrected after its first in-game test, and waits for the next one. The FRU steps after beating Saru follow countries/FRU.md, not section Stage 3 below. Stage 5 must call ROQ_become_threatening_power when Delaparte takes power. Stage 4 is implemented and waits for its in-game test (KTN_*, NFS_* and lok_zeto files, validate_arivoejo.py). Stage 5 is implemented and waits for its in-game test (ROQ_*, MCF_* and lok_zeto files, validate_solakea.py). Stage 6 is implemented and waits for its in-game test (BSS_* files). Journal decisions stay visible before they can be taken (rules/script.md). No Copilot code is reused.
Merges the original proposal, the numbered answers, the later additions and the playtest corrections. Where they disagree, the latest message wins.

## 1. Decisions needed

Defaults are what gets built if the question is not answered.

| # | Question | Default |
|---|---|---|
| Q1 | "The AI always accepts" breaks Roqualia. If the holder of the four Freistaat states always accepts, there is no war, no Delaparte and no Third Great War. | The AI always refuses Roqualia's demand. A player holding the states may accept. |
| Q2 | If a player hands the four states over peacefully, does Delaparte still take power? | Yes, the same takeover event fires. |
| Q3 | FRU and "any Roqual-held lands in Oshia": who receives the land? | Roqualia gives its Oshian states to FRU. |
| Q4 | "KKN gains cores on all the states they annex" and "colonies only get cores on their lands". | KKN cores the red area and later all of TEM. Each colony cores only its own area. KKN gets no cores on colony land. |
| Q5 | FOD "cores on all of Amphibia": which states? | Every state in the five coloured areas of katzkolonies.png, on defeating ACR. Cores on any other KKN and TEM states follow if FOD beats them. |
| Q6 | "NRA" is not a name in the files. | WSF claimant 102, the fascist one (Order of West Flusion). |
| Q7 | "Pyriphi" is not a name in the files. | Invite EUL, UST (southern Zuspri) and PAN (Pangma) only. |
| Q8 | What does BSS get if it does not choose isolation? | The right to form or join the KW, nothing else. |
| Q9 | The message about BSS isolation stops at "and coastal". | -100% intel to others, plus level 4 coastal forts in every coastal province it owns. |

## 2. What the mod has today

| Area | Current state | Consequence |
|---|---|---|
| Volunteers | Seven of the ten ideologies have `can_send_volunteers = no`, including liberals, conservatives and neutrality. The engine also wants 30 divisions (`VOLUNTEERS_DIVISIONS_REQUIRED`). | AI eagerness alone does nothing. Rules and define change first. |
| ACR victory | The faction becomes "Socintern" on victory. KKN is reused as the reconstruction zone, then annexed 720 days later. | Rename moves to the end of reconstruction. NKR becomes the zone. |
| ACR victory code | Exists twice: `on_before_peace_conference_start` and `ACR_debug.1`. | One shared scripted effect. |
| FOD victory | FOD annexes ACR, TEM annexes ENO, EUL gets a white peace. DAW and BAZ keep fighting. | Already matches the playtest note. Add cores and the KKN dispute. |
| ACR kraksism | `ACR_influence_nation`, `ACR_integrate_nation`, ACR_event.1, .2, .4, one idea, one array. | All removed. |
| Reclamation | About 1,800 lines in two files, plus weekly loops over whole state arrays, a loop on each Roqualian state capture and startup arrays. `KUS.txt`, ideas, news and scripted loc also contain "reclamation" references. | Removed first, with every reference traced. The target state arrays are reused. |
| Roqualia's faction | Starts as "Fédération de Roqualie" with LMB, RQA and PER. | Renamed to the Anti-Kaiserist League after the coup. No second faction. |
| SSU | `MCF_form_SSU`, available from 102.6. Adds subjects of `MCR`, probably a typo for `MCF`. | Kept, typo fixed, member flag added. |
| ZETO | Led by KTN with SMP, MUL, LTR, PRC, KAP. The Novians are NFS and are not in it. | NFS added at start. |
| BDR | Has names and flags, but no entry in `cosmetic.txt`. | Entry added before federalisation. |
| WSF winners | `WSF_reunite` sets `WSF_reunified`, `WSF_claimant_id` 101 to 108 and a cosmetic tag. | The alignment decision reads the claimant ID. |
| WSF splinters | Decisions exist for NWG and PRO. The droogs share one decision. | Extended with the recovery and alignment gates. Kotijgrad (KOT) is added. |
| SAR and FMT | The war declaration is commented out in SAR's history. Peace already annexes FMT. | Restore the war. |
| FRU | Already starts as neutrality. Macaquians (species 9) are a minority in 1121, 1125, 1130 and 167. | Correction 10 is done. The event targets those four states. |
| BSS | Collapse decision comes 730 days in, about 102. | By 106 the outcome is known, so the check is simple. |
| Supervised state | The mod already has the vanilla autonomy with small changes. | Bondsmandaat copies it. |

## 3. Rules for all stages

1. **Content lives with its nation.** `<TAG>_*` files for decisions, events, effects, ideas and loc. Only shared factions get their own files: `lok_socintern`, `lok_kw`, `lok_zeto`. SSU content goes with MCF, the League with ROQ, the Arikhanate with NFS.
2. **All decisions go in `lok_journal_entries_cat`**, except "Stand with the SSU", which goes in `political_actions`. That category is hidden from nations with a custom focus tree, so its visibility is checked for every nation used here.
3. **No repeated firing.** Every decision sets its lock in `complete_effect`, not on completion. One-shot content uses `fire_only_once`. There are no new daily, weekly or monthly world loops. Faction collapse and victory checks hang on annexation, capitulation and peace events.
4. **Offers.** Demander decides, target receives an event, target accepts or refuses. Conditions are rechecked on delivery and on acceptance: both exist, target independent, no war between them, not already in a faction. A refused submission gives a wargoal. A refused invitation only informs the asker.
5. **Shared effects without parameters.** `lok_socintern_join`, `lok_kw_join`, `lok_zeto_join`, each run by the joining nation. They ask the leader if the faction exists and create it otherwise. Only nations listed below may create a faction. SOB and NEK get nothing.
6. **War declarations** go straight to the target. Joining a faction happens before the declaration, so allies are called in.
7. **Localisation** never shows bare tags. Generated lines carry the `!` comment. Decision descriptions stay empty unless supplied.
8. Dates, durations, odds and percentages go in one `script_constants` file per subsystem.

## 4. Stages

One stage at a time, each playable and committed before the next. That keeps a crash or lag traceable to one stage. Every stage adds debug decisions that jump to its trigger point.

### Stage 0: cleanup and foundations

- Remove the Reclamation system, the kraksism decisions and every remaining reference.
- Add the three shared faction files and their join effects.
- Enable volunteers for the democratic ideologies, authoritarian democracy and neutrality. Lower the division requirement to 10.
- Add AI strategies for volunteers and lend-lease. They apply to a small list of wars (WSF civil war, Amphibia, Oshia, Roqualia), not to every country pair.

Done, with these notes for later stages:

- Factions come from templates in `common/factions/templates/lok_<name>.txt`, and `has_faction_template` identifies them. No member flags.
- `ROQ_prepare_the_reclamation` stays as the build-up to Stage 5. The decision after it is gone, so Roqualia stays passive until then.
- Kept for Stage 5: the target state arrays, the Operation names in Roqualia's localisation and the existing `LOK_news` events about Delaparte (2, 3, 4, 14, 27 and 28 currently have no caller).
- `won_against_reclamation` was never set anywhere, so `DOM_backstab_ssu`, `DOM_finish_the_job` and `DOM_katzenify_roqualia` were already unreachable. Give them a condition in Stage 5.
- WSF claimants are dynamic countries. Their aid needs `add_ai_strategy` with a scope id in Stage 1.

Test: start a new game, run to 101, read `error.log`, compare speed with the previous build. Check that ZETO shows its name and members. In the console, `event lok_socintern.100 SLR` then `event lok_socintern.100 NEK` must found the faction, then add the second nation.

### Stage 1: West Flusion

- `WSF_reunite` adds "Recovery from the West Flusionian Civil War" for 730 days: +50% repair speed, +10% construction speed, -20% war support, -10% division organisation, attack and defence.
- "Align Ourselves In the World", once the spirit is gone:

| Claimant | Result |
|---|---|
| 101 original government, 108 anarchists | Socintern |
| 104 democrats, 106 and 107 democratic katzens | ZETO |
| 105 Katzkolonie Oshie | KW |
| 102 fascists | Roqualia's faction, if Delaparte rules. Otherwise the decision waits. |
| 103 ordosocialists | Declares neutrality |

- The Norwegen, Propania and Kotijgrad decisions require the spirit gone and the alignment taken.

Done. The droog decision was not part of the request and keeps its old conditions. If ZETO has no leader, the democrats declare neutrality, so the splinter decisions cannot lock up. AI aid for each claimant is set when it appears and cancelled at reunification.

Test: with debug decisions shown, switch to a claimant with `tag` once all claimants exist. Take "Debug: Win the West Flusionian Civil War", then "Debug: End the Civil War Recovery", then align. Check the result and that the three splinter wars unlock.

### Stage 2: Amphibia

**ACR wins.** NKR is recreated on the KKN core states as the reconstruction zone and ACR's puppet. The Reclamation Front dissolves. When reconstruction ends, ACR annexes NKR and only then joins or creates the Socintern. If ACR later breaks up, its successors leave the Socintern. KRO may align with Roqualia if fascist.

**FOD and KKN win.** FOD gets its cores. DAW, BAZ and EUL take no part in any of these wars (user, 2026-12-26), so their states are in no area. KKN then gets "Settle the Amphibian Question" (moved from FOD on user request): it claims all FOD core states and attacks FOD together with TEM. On victory FOD and KKN swap "Twilight of the Imperium" for "Stabilization of Amphibia" for a year. The decision and FOD_event.1 only come once it has ended, then the AI acts at once.

- FOD wins: annexes and cores KKN and TEM.
- KKN wins: annexes FOD. "Establish Amphibian Colonization" then creates the three colonies as puppets, copied from the blank template so KKN keeps its cores. Each gets cores on its whole area but only the land KKN or TEM holds. KKN joins or creates the KW. Seven days later it declares war on TEM, then annexes and cores it, with global news.

**NKR holdouts.** State 1487 and the scattered positions go back to KKN at start, and NKR leaves ACR's starting faction. State setup is Painter-owned, so this goes through Painter.

States 71, 93, 1036, 1514, 1515, 1534, 1535 and 1536 start with KKN, belong to its area and go to the reconstruction zone. The colony borders below include the user's later changes to the image. TEM cores all ENO states.

Colony areas, read from the image by matching it to the current map (94% agreement):

| Area | States |
|---|---|
| Red, KKN | 71 76 93 105 120 128 166 202 611 1036 1037 1038 1042 1043 1044 1045 1046 1216 1218 1246 1251 1316 1476 1477 1478 1479 1484 1487 1488 1495 1496 1510 1511 1512 1513 1514 1515 1516 1517 1533 1534 1535 1536 1541 1542 1543 |
| Blue, Sudkronk | 183 200 1051 1052 1053 1322 1323 1489 1490 1522 1523 1524 1525 1526 1527 1528 1529 1544 1547 1548 |
| Green, Bundengrad | 149 1039 1041 1047 1049 1313 1319 1320 1480 1481 1482 1483 1485 1486 1508 1509 1518 1519 1539 1540 1546 1549 1550 |
| Cyan, Sudgrad | 152 176 201 203 216 226 227 266 1048 1054 1055 1321 1325 1326 1327 1491 1492 1493 1494 1520 1521 1530 1531 1532 1545 1551 |
| Yellow, TEM | 68 989 990 991 992 993 1035 1312 1315 1317 1318 |

1319, 1322, 1524, 1525 and 1527 matched weakly. All five border their own area by province adjacency.

Done. Debug decisions exist for all four victories, the end of reconstruction and TEM.

Test: force each victory, check owners, cores, puppet status, factions, then the KKN attack on TEM.

### Stage 3: Oshia

- SAR starts at war with FMT. SAR content unlocks after that war.
- From 101 FRU gets "Eliminate the Macaquians". It becomes the First Calderite Empire under fascism. The minority leaves states 1121, 1125, 1130 and 167, which lose 5% of their population. SAR's event spreads those people evenly over its states.
- Both sides get "Sway [nation] to Our Side" for FOF, FOR, VPL, ANT and VAR: 60 days, 50% odds, 66% if the target borders the demander or its puppet. The AI prefers neighbours.
  - The demander holds one lock, so only one attempt at a time.
  - The target holds another, so nobody can sway a nation already being swayed.
  - The target is immune to the same demander for 30 days afterwards.
- Swayed nations join SAR's Anti-Supremacist Front or become FRU's puppets. Refusal gives a wargoal.
- When all five are settled, SAR gets "End the Threat" and declares war on FRU.
- SAR wins: with all five and FRU in its faction or as puppets, "Proclaim the Holy Oshian Empire" annexes and cores them. From 105 it can seek a ZETO guarantee. From 110, or when fighting the same enemy as ZETO, it can seek membership.
- FRU wins: puppets SAR. Every FRU puppet gets the "Infernal Tithe" spirit, +25% civilian and military factories to the overlord. "Establish Spheres of Influence" asks to join a national mysticist Roqualia. After that, one attack at a time on the droogs, WSF and its splinters.

New cosmetic tags with placeholder flags: Holy Oshian Empire and First Calderite Empire.

Test: run both outcomes, and watch both AIs through ten sway attempts for overlap.

### Stage 4: ZETO and Arivoejo

- NFS starts in ZETO and leaves in 101 with global news. KTN chooses to fight or let go, and the AI does either half of the time.
- In 105 NFS creates the Holy Confederated Arikhanate and invites EUL, UST and PAN, one decision each. Nations already in a faction are skipped.
- **Bondsmandaat.** A new autonomy that copies the supervised state, named like the Peripheries: "Bondsmandaat [country name]". When a ZETO member releases a nation, the result is always the ZETO leader's puppet. If that Bondsmandaat already exists, members get "return land" instead. It gives no industry and gains autonomy like the vanilla supervised state until it is free. No scripted timer.
- **Federalize ZETO** in 107: KTN annexes and cores SMP, LTR, MUL, PRC and KAP, plus NFS if it is KTN's puppet. KTN takes the BDR tag. The faction stays, with all other members.

The cause of the old crash is unknown. To limit the risk, the target list is saved first and members are annexed one per event, a day apart. Cores come before annexation. The BDR tag is applied last. Nothing annexes a country inside a loop over faction members. A player-led member is asked first.

Test: federalise with no Bondsmandaat, with one, with NFS as a puppet and while playing SMP. This stage is tested alone.

### Stage 5: Roqualia, the SSU and Kusnurk

Changed 2026-12-26 at the user's request: Delaparte's takeover gives cores on every natural border state (59, `global.roq_natural_border_states_array`), and the other two campaigns wait for the natural borders.

Implemented 2026-12-26. Differences from the list below: the faction becomes the Anti-Kaiserist League at the coup, not at peace. The natural border targets also include FSR and RQA, which can be the Unionstaat. The nine older ROQ_wardec_* decisions were folded into the campaigns, Alkroa keeps its own. Southeast Solakea: SOF CRE VIX KHO MAJ IRT CER IZW TUN PAR FST. Plaveta: KEP PLA VLN VAS PLR HAR KAR. RST, MAG and RSA are in no campaign. ROQ_event.7 (Delaparte steps down) still has no caller.

1. Roqualia demands states 236, 254, 255 and 730 from their holders. Refusal means war.
2. When it controls all four, the Delaparte event fires. The AI accepts 80% of the time.
3. Once at peace, Delaparte announces his ambitions. The faction becomes the Anti-Kaiserist League. KTN is asked to guarantee Solakea and the AI accepts.
4. REMOVED 2026-12-26 at the user's request, it did not work in game: guaranteed nations share military access and docking rights with ZETO and each other. Airbase access has to be confirmed in the engine documentation. If it has no separate relation, it is covered by military access.
5. Three campaign decisions:
   - Natural Borders of Roqualia: SLR, TEN, MCF, KHA, NEK, KUS, DOM.
   - Southeast Solakea: every nation on Solakea east of KEP.
   - Plaveta: from KEP to PLR.
6. A target that ZETO guaranteed joins ZETO just before the declaration, unless it is national mysticist or already in a faction. Democratic targets already at war with Roqualia can use a decision to join. PLR can petition once in a defensive war.
7. The first war between ZETO and Roqualia fires the Third Great War news, once.
8. Roqualia annexed or puppeted by anyone: the SSU breaks up. SLR joins or creates the Socintern. The Unionstaat (DOM, FSR or RQA under that name) joins or creates the KW. KHA stays. Every other member has a 50% chance to leave.
9. Kusnurk: "Stand with the SSU Against Roqualia" needs KUS outside any faction and the SSU at war with Roqualia. The AI only takes it if KUS is also at war with Roqualia. When Roqualia is gone, KUS chooses to stay or leave.

`ROQ_proclaim_solakean_federation` currently renames the faction again. That rename is removed, the rest of the decision stays.

Test: accept and refuse the demand, run each campaign, then remove Roqualia with and without the SSU involved.

### Stage 6: Sudflusionien

Implemented 2026-12-26. From 106.1.1, `BSS_our_place_in_the_world` sends `BSS_event.1` if BSS held together. Isolation gives `BSS_closed_borders` and coastal forts, openness unlocks `BSS_join_the_kw`. The AI picks each half the time.

- By 106, if the collapse did not happen, BSS chooses between isolation and openness (Q8, Q9).

Test: both choices, plus a game where the collapse happened.

## 5. Events and proposed localisation

Each event has a bland placeholder text. News events are global. Names use the game's name functions, shown here in brackets.

### Socintern: `lok_socintern`

| ID | Title | Text | Options |
|---|---|---|---|
| .1 | [Nation] Asks to Join the Socintern | [Nation] has asked to join the Socintern. | Welcome them. / Refuse. |
| .2 | The Socintern Accepts | [Leader] has accepted us into the Socintern. | Good. |
| .3 | The Socintern Refuses | [Leader] has refused our request to join the Socintern. | Unfortunate. |
| .10 news | The Socintern Is Founded | [Nation] has founded the Socintern, an alliance of socialist nations. | Noted. |

### Katzimperium Wiederherstellung: `lok_kw`

| ID | Title | Text | Options |
|---|---|---|---|
| .1 | [Nation] Asks to Join the KW | [Nation] has asked to join the Katzimperium Wiederherstellung. | Welcome them. / Refuse. |
| .2 | The KW Accepts | [Leader] has accepted us into the Katzimperium Wiederherstellung. | Good. |
| .3 | The KW Refuses | [Leader] has refused our request to join the Katzimperium Wiederherstellung. | Unfortunate. |
| .10 news | The Katzimperium Wiederherstellung Is Founded | [Nation] has founded an alliance to restore the Katzimperium. | Noted. |

### ZETO: `lok_zeto`

| ID | Title | Text | Options |
|---|---|---|---|
| .1 | [Nation] Asks to Join ZETO | [Nation] has asked to join ZETO. | Welcome them. / Refuse. |
| .2 | ZETO Accepts | [Leader] has accepted us into ZETO. | Good. |
| .3 | ZETO Refuses | [Leader] has refused our request to join ZETO. | Unfortunate. |
| .4 | [Nation] Seeks a Guarantee | [Nation] has asked ZETO to guarantee its independence. | Guarantee them. / Refuse. |
| .5 | Guarantee Solakea? | Roqualia has announced its ambitions over Solakea. We can guarantee the nations it threatens. | Guarantee them all. / Stay out of it. |
| .6 | ZETO Guarantees Us | [Leader] has guaranteed our independence against Roqualia. | Good. |
| .7 | Bondsmandaat Established | [Member] has released [Nation]. It is now a Bondsmandaat under our supervision. | Noted. |

### West Flusion: `LOK_WSF`

| ID | Title | Text | Options |
|---|---|---|---|
| .40 | [Nation] Seeks Alignment | [Nation] has asked to join our alliance after its civil war. Used by the League only. | Welcome them. / Refuse. |
| .41 | Our Request Is Refused | [Leader] has refused our request. | Unfortunate. |
| .110 news | West Flusion Declares Neutrality | [Nation] has announced that it will not join any alliance. | Noted. |

### Amphibia: `ACR_event`, `FOD_event`, `KKN_event`

| ID | Title | Text | Options |
|---|---|---|---|
| ACR_event.10 | Reconstruction Is Complete | The reconstruction zone has been reintegrated. We can now turn to the wider world. | Good. |
| ACR_event.11 | [Nation] Offers an Alliance | Sent to Roqualia by a fascist Kronk. [Nation] wants to join our alliance. | Welcome them. / Refuse. |
| ACR_news.3 | Amphibian States Leave the Socintern | Amphibia has collapsed. Its successor states have left the Socintern. | Noted. |
| KKN_event.3 | The Amphibian Question | Amphibia is defeated. We want to restore the Imperium, but [Föderation] wants to leave it behind. | We will settle this. |
| KKN_event.12 news | War Between the Katzen of Amphibia | [Nordkrabben] has declared war on [Föderation] over the future of Amphibia. | Noted. |
| FOD_event.11 news | The Föderation Unites Amphibia | [Föderation] has defeated its former allies and annexed their lands. | Noted. |
| KKN_event.10 news | Amphibia Is Divided | [Nordkrabben] has divided Amphibia into Katzkolonies. | Noted. |
| KKN_event.11 news | Nordkrabben Attacks Southern Enotita | [Nordkrabben] has declared war on its former ally [Southern Enotita]. | Noted. |

### Oshia: `FRU_event`, `SAR_event`

| ID | Title | Text | Options |
|---|---|---|---|
| FRU_event.1 | Calderitia Seeks Our Submission | [Calderitia] demands that we become its puppet. | Accept. / Refuse. |
| FRU_event.2 | [Nation] Refuses | [Nation] has refused to submit. We now have a wargoal against it. | They will regret it. |
| FRU_event.3 | Our Efforts Failed | [Nation] was not swayed to our side. | Unfortunate. |
| FRU_event.4 | Calderitia Proposes Spheres of Influence | Sent to Roqualia. [Calderitia] wants to join our alliance in exchange for our lands in Oshia. | Accept. / Refuse. |
| FRU_event.5 | Roqualia's Answer | [Roqualia] has answered our proposal. | Noted. |
| FRU_event.10 news | The First Calderite Empire | [Calderitia] has expelled its Macaquian population and proclaimed the First Calderite Empire. | Noted. |
| FRU_event.11 news | Calderitia Dominates Eastern Oshia | [Calderitia] has defeated [Saru] and made it a puppet. | Noted. |
| SAR_event.1 | Macaquian Refugees Arrive | Macaquians expelled from [Calderitia] have settled across our states. | We will shelter them. |
| SAR_event.2 | Saru Seeks Our Support | [Saru] asks us to join the Anti-Supremacist Front. | Join. / Refuse. |
| SAR_event.3 | [Nation] Refuses | [Nation] has refused to join us. We now have a wargoal against it. | Noted. |
| SAR_event.4 | Our Efforts Failed | [Nation] was not swayed to our side. | Unfortunate. |
| SAR_event.10 news | Saru Moves Against Calderitia | [Saru] and its allies have declared war on [Calderitia]. | Noted. |
| SAR_event.11 news | The Holy Oshian Empire | [Saru] has united its allies and proclaimed the Holy Oshian Empire. | Noted. |

### Arivoejo: `KTN_event`, `NFS_event`

| ID | Title | Text | Options |
|---|---|---|---|
| NFS_event.1 news | The Novians Leave ZETO | [Novians] have left ZETO after an incident with [Katteneiland]. | Noted. |
| NFS_event.2 | The Arikhanate Invites Us | [Novians] have invited us to join the Holy Confederated Arikhanate. | Join. / Refuse. |
| NFS_event.3 news | The Holy Confederated Arikhanate | [Novians] have founded a new alliance. | Noted. |
| KTN_event.1 | The Novian Departure | The Novians have left ZETO. We can force them back or let them go. | Let them go. / To war. |
| KTN_event.2 | Federalisation of ZETO | [Katteneiland] proposes to merge the Arivoejan members of ZETO into one state. Sent to player-led members. | Accept. / Refuse. |
| KTN_event.3 hidden | None | Annexes one member, then schedules the next. | None |
| KTN_event.10 news | ZETO Federalises | The Arivoejan members of ZETO have merged into [Arivoejan state]. | Noted. |

### Roqualia: `ROQ_event`

| ID | Title | Text | Options |
|---|---|---|---|
| .20 | Roqualia Demands the Freistaat | [Roqualia] demands the lands of the former Freistaat Roqualien that we hold. | Refuse. / Hand them over. |
| .21 | Our Demand Is Refused | [Nation] has refused to hand over the lands. We are at war. | To war. |
| .22 | Our Demand Is Accepted | [Nation] has handed over the lands. | Good. |
| .23 | Delaparte Seeks Power | We hold the lands of the Freistaat. Delaparte now asks for full power. | Let Delaparte take over. / Refuse. |
| .24 news | Delaparte Takes Power | Delaparte has taken control of [Roqualia]. | Noted. |
| .25 news | Delaparte Announces His Ambitions | [Roqualia] has founded the Anti-Kaiserist League and announced its claims over Solakea. | Noted. |
| .26 news | Roqualia Marches on Its Natural Borders | [Roqualia] has declared war on the nations up to the Ongii river. | Noted. |
| .27 news | Roqualia Invades Southeast Solakea | [Roqualia] has declared war on the nations east of [Quepler]. | Noted. |
| .28 news | Roqualia Invades Plaveta | [Roqualia] has declared war on the nations of Plaveta. | Noted. |
| .29 news | The Third Great War | ZETO and [Roqualia] are at war. The Third Great War has begun. | Noted. |

### Steel Steppes Union and Kusnurk: `MCF_event`, `KUS_event`

| ID | Title | Text | Options |
|---|---|---|---|
| MCF_event.1 | Kusnurk Wants to Join Us | [Kusnurk] asks to join the Steel Steppes Union against [Roqualia]. | Welcome them. / Refuse. |
| MCF_event.2 news | The Steel Steppes Union Breaks Up | [Roqualia] is no longer a threat. Members of the Steel Steppes Union have left. | Noted. |
| KUS_event, next free ID | The Steel Steppes Union Answers | The Steel Steppes Union has answered our request. | Noted. |
| KUS_event, next free ID | Leave the Steel Steppes Union? | [Roqualia] is no longer a threat. We can leave the Steel Steppes Union or remain in it. | Leave. / Remain. |

### Sudflusionien: `BSS_event`

| ID | Title | Text | Options |
|---|---|---|---|
| .1 | Our Place in the World | Our state has survived. We can close our borders or open up to the world. | Remain isolated. / Open up. |
| .2 news | Sudflusionien Closes Its Borders | [Sudflusionien] has fortified its coast and closed itself to the world. | Noted. |

All IDs are checked with `agent_tools/id_check.py` before use. `ROQ_event`, `KUS_event` and `LOK_WSF` already exist, so their numbers may shift.

## 6. Feedback on scope

- Stage 5 is the largest and riskiest, and it depends on ZETO and the KW. It should not move earlier.
- Large puppet blocs snowball. The Infernal Tithe on up to six puppets and a KKN with three colonies need a look in observer games.
- The Third Great War needs ZETO still standing. Federalisation in 107 gives KTN one large army instead of six, which helps the AI.
- AI Roqualia may start its campaigns while the SSU war still runs. Each campaign therefore requires peace.
- If the schedule gets long, Stage 6 and the Holy Oshian Empire's ZETO steps are the easiest to postpone.

## 7. Checks for every stage

`check.py` on the changed files, `id_check.py`, `validate_wsf.py` for Stage 1, `validate_kusnurk.py` for Stage 5, `validate_map.py` if state files change, then the country overview update for each nation touched. The user runs the in-game test listed under each stage.
