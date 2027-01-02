# Decisions

## 2027-01-02 - Space Centers use oil, and shortages scale output - Claude

User decision. Space Centers use aluminium, oil and power, not rare earths, because too much already uses those. A shortage never stops them alone: output is scaled by the average share of the three resources that is met.

## 2027-01-02 - Betharian Power Plant, university moved to Meon - Claude

User decisions. New Wonder 45 in Ost-Meon (state 595, province 15572), level 2, +50 energy and +5% factory output a level. A state holds one Wonder, so the Südkatzelandisch Universität moved to Meon (state 593, province 7459), MEO's capital. The Great Shipyards of Auralia moved from Mewzley (116) to Auralia (state 1408, province 4970). Ids 26 to 44 stay the crossings.

## 2027-01-02 - Wonders panel texts and province icons - Claude

User decisions. The panel is 760 wide. Rows are three lines: name with the controller's flag, "Benefactors: flags" or "Unbuilt", "Level X of Y (Effective: N)". Names, relations, level reasons and the step per level are in tooltips, as are the contributors. Each bonus takes one line with the game's own modifier name. Order: Wonders, then crossings, both alphabetical, whoever holds them. Checkboxes Monuments and Infrastructure. Hovering the name shows the description. Crossings have a province icon too, in the province that ships pass (fourth column of map/adjacencies.csv), while they are open. The start button plays the megastructure start sound of Stellaris (lok_wonder_build_start). Overlords share with every subject too, whatever its autonomy type, one level lower. Players get a popup when a friend's Wonder starts to help them or stops because the friendship ended, and when a friend builds or upgrades one in any way. Gaining or losing a Wonder works and shows a popup in every transfer, not only in war. Unbuilt rows list the required states on the right. Every Wonder shows its icon in the province view, none has a map model (only the two dams keep their own).

## 2027-01-02 - All Wonders use levels - Claude

User decisions. Every Wonder is on the level system with at most three bonuses. The old system is shelved, not deleted. Controlling without owning costs a level, a non-core another one, and the capital is always +1. A captured Wonder keeps its level. Riesigerwerks: siegebreaker cost -10% a level. Auralian shipyards: refit speed +5%, frigate and destroyer cost -5%. Südkatzelandisch Universität: computing research +5%, not all research. Filters: Owned, Subjects, Allies and Unbuilt are on by default, Unavailable and Foreign are off. Foreign rows show who benefits and that an upgrade runs, without numbers.

## 2027-01-02 - Wonders get levels - Claude

User decision. They are called Wonders, not Monuments, in text and code. Wonders, bridges and canals are paid for in IC by a share of the civilian factories. Wonders have five levels, one less on a non-core (down to 0) and one more in the capital. Bridges and canals have one level. Blimp carriers are not part of this. Puppets, overlord and faction members can contribute without a reward and cannot be refused. Wonders of puppets and faction members help us too, at the holder's effective level minus 1. Holding a shore needs us, a subject or an ally, a guarantee is not enough. Levels work through hidden spirits, not dynamic modifiers. Plan: plans/wonders.md.

The High Command overview is open to every country (user decision). Its decision category still needs a member or a Herzlands nation.

## 2027-01-02 - Rail technologies follow the base game - Claude

User decision. The tree is the base game's: Diesel Train (root), War Austerity Train, Armored Train and Railway Gun, with the base game's IDs. The steam, gas turbine, fuel cell, nuclear and coilgun tiers are gone. The base game's Super-Heavy Railway Gun project is the Rail Missile System and keeps its IDs. The railway gun is weak on purpose (attack 10).

The two regular trains are civilian and keep their civilian paint in every nation, on the map and in icons. Only the armored train, railway gun and missile system wear the nation's vehicle camouflage.

## 2027-01-01 - Space Centers replace factory shares - Claude

User decision, replacing the OLC factory sliders, draws and modifiers of 2026-11-28 and 2026-11-29. A Space Center costs 25,000, provides 50 OLC a week and uses 10 aluminium, 10 rare earths and 10 power at full output. Only used OLC is produced and paid for. Satellites spend one Satellite Bus per OLC, colonies and upgrades one Habitat Module, troop transport nothing. Reusable Rocketry halves aluminium and rare earth usage and adds no OLC. Every center value has a flat and a percentage modifier. Satellite types get no icons of their own. Numbers and reasons: plans/space-centers.md.

## 2027-01-01 - Naval Support battery rows - Claude

User decision. Surface batteries, satlink cells (cruisers) and capital batteries (battleship railguns) are three separate research rows. Never unlock cruiser cells and heavy railguns with one technology.

## 2027-01-01 - West Flusion regional tags - Claude

User decision. The splinters are real regional tags (ORE, FKN, CHE, BLA, NDR, DHA, USR), plus NVO, which is only releasable. During the civil war they get a cosmetic name and flag and cores on all of West Flusion. Once beaten, by anyone, they return to their original name and cores so that the conqueror can release them. This replaces the dynamic countries and the full core removal of 2026-12-15. Their flags always have a blue band and circle, only the country shape changes colour.

## 2027-01-01 - Macaquian infantry - Claude

User decision. SAR, FMT and ELC use the Macaquian soldiers, on the normal infantry body with four eyes and a tail. The snout stays slim.

## 2027-01-01 - Arivoejo infantry - Claude

User decision. KAP and KPE use capybara, SMP platypus and MUL mole soldiers, on the base game's transports, clips and places without custom offsets. KPE follows its species (48), not a separate request. Their helmets sit back to show the face. KTN uses the Katzen soldiers.

## 2027-01-01 - Aviation

Keep separate vanilla aircraft component branches. The order and spacing of the columns are set by hand in countrytechtreeview.gui: never reset them. There is one Prekaiser Aviation technology above the medium column that opens the light, medium and heavy columns (user, 2027-01-01). Height is the research year on evenly spaced AKA rows, for components too, not the base game's height (user, 2027-01-01).

Prekaiser Aviation precedes independent airframe, engine and weapon research. Nuclear Ramjets require the 108 engine and fit Heavy frames only. The single Atomic family requires that project and any Advanced frame. It has every slot of the Nextgen large airframe and its limits on repeated parts (user). It is a tactical bomber or a heavy fighter and nothing else, and uses the Zvezda model (user, 2027-01-01). Chemical rocket engines and armour piercing bombs are removed from the air designer (user, 2027-01-01). Nations start only with designs for the planes in their air order of battle (user, 2027-01-01). It accepts one to four closed-cycle engines or the Cold Fusion Tokamak, never conventional engines or open-cycle Nuclear Ramjets (user). The liquid-metal, gas-core and salt-rocket engines were tried and removed (user, 2027-01-01). Closed-cycle engines burn no fuel and cost fissiles. There are no carrier airframes: the small airframe and its roles are carrier capable themselves (user, 2027-01-01). The tank Fusion Core and the tokamak cost 1 supertensiles instead (user). More closed-cycle engines lift more and cost range and agility at the same speed. Nextgen stays independent of both projects and uses the regular aircraft icons with a IV (user). The designer selector offers only our own aircraft icons and models, never the base game's (user). Transport years are 90/104/112. Anti-air missiles are one chain in one column: basic I, radar II, imaging III, and only radar unlocks the mini-missile turrets. Component icons stay in the shared blue steel: colour only marks a small detail such as a seeker or the radiation sign, never the whole part. Prekaiser Aviation also gives the recon pod, there is no reconnaissance technology. There is no Prekaiser heavy airframe, and the light and medium ones use the propeller icons and models of the game without the designer (user, 2027-01-01). Heavy fighters are called Interceptors in every text; script names stay heavy_fighter (user, 2027-01-01).

## 2026-12-30 - Party aircraft

Fixed-wing Party follows land Party nations and tank patch colours across upper and lower surfaces. Keep grey nose cones. Nuclear variants add only the trefoil.

## 2026-12-30 - Herzlands fixed-wing aircraft

Use Flanker v7 (blue) for Arivoejo aircraft and Light Grey for Herzlands and Katzen ones, except WAC, which retains Soviet (user, 2027-01-01). Keep ships, helicopters and land vehicles independent.

## 2026-12-30 - National aircraft palettes

Use Soviet camouflage for 4BO nations and Light Grey elsewhere. Keep grey noses, grey conventional undersides and blue-grey nuclear undersides with the trefoil. Prepare both designer choices for later without enabling the designer.

## 2026-12-30 - RPG movement

Run while attacking with one slight kick per rocket. Keep defence and support attack steady.

## 2026-12-30 - Infantry combat visuals

Snap the RPG crew back once on entering combat, with no rifle recoil. Keep the impact point independent of rig size. Use 80% scale for Kronk infantry and preserve escort clearance. Keep the heavy SPG stationary at idle.

## 2026-12-30 - 4BO vehicle defaults

ACR KRO NKR YIN WAC EUL DAW BAZ ENO use 4BO olive (84, 100, 65) with fine colour noise for vehicles and helicopters. DAW leaves desert. Keep soldier uniforms unchanged.

## 2026-12-30 - Fixed armor without No Step Back

Match NSB's four tank tiers and three sizes, with TD, SPG and SPAA subtechnologies. Walker Prototypes and the matching tank tier jointly unlock each fixed walker in either order. Tier IV is conventional Next-Generation equipment. Atomic vehicles stay in the separate Atomic Tank project. Use the same national vehicle art in both modes.

## 2026-12-29 - Kronk infantry

ACR, EUL, KRO and NKR use the refined blue eight-legged Kronk with claw-held weapons. Use forest by default, desert and snow for acclimatisation. Keep `lok_infantry_kronk_grey_entity` unassigned for later. Follow the existing non-humanoid coilgun fallback for power armor.

## 2026-12-29 - Tank designer role defaults - Codex

Until dedicated artwork exists, use the parent tank icon by size, tier and camouflage for every tank destroyer and for heavy and atomic SPAA. Retain the dedicated light and medium SPAA art.

## 2026-12-29 - Retire super-heavy tanks - Codex

Remove the inaccessible super-heavy tank, tank destroyer, SP artillery and SP anti-air family. Keep landcruisers separate and retain the shared 155 mm ETC gun and turrets. No bonus transfers.

## 2026-12-29 - Heavy and atomic SPGs - Claude Code

User decisions. Heavy SPG: open gun after the 2S7 Pion with a short, thick barrel and no travel lock. The turreted version was dropped. Atomic SPG: twin naval guns with the copper coils behind them and the tank's vents, without its purple lamps. Barrels and bolts wear the vehicle's camouflage. No parts from DLC guns.

## 2026-12-29 - Species infantry assignments - Codex

VAS LAU MER use Vasmar, NKC NMI FRU use Nekeox, NEK NAE use Solakatzen, AXO uses Axolin, PRC uses Procione and LTR uses Loutrien. These are explicit visual choices, independent of Painter demographics. Keep the standard transport sockets and use the giants' dedicated transport clips. The four humanoid models have fitted exoskeletons. Keep enclosed power armour shared.

## 2026-12-28 - Riesigerkatzenpanzer - Claude Code

User decisions. The Sturmer uses the nuclear bomb's sound but not its explosion, cracks and dirt spread from the middle of the tank, and the vehicle never bobs. More in plans/riesigerkatzenpanzer-model.md.

## 2026-12-28 - Unit model layout - Claude Code

User decision. Every unit model has its own folder named after its role in game, with credits.txt, and its own entity files. A colour is a texture on a shared mesh, never another mesh. Entity and mesh names stay, because scripts use them.

## 2026-12-28 - Atomic Tank, Atomic Mech and reactors - Claude Code

User decisions. IFVs and MBTs mount no reactors, and tier 4 tanks are conventional "Next-Generation" ones that need no Atomic Engines. Every Siegebreaker chassis takes the Repurposed Naval Reactor, not the modular one. modern_tank_chassis returns as the "Atomic Tank" with a walker, the "Atomic Mech": an expensive, specialised sidegrade that mounts any turret and gun but only atomic engines. A land special project unlocks both. It needs any tier 3 tank, armor_tech_3, engine_tech_3 and Atomic Engines. Never use models or art tagged NoAI.

## 2026-12-28 - Katzyusha previews - Codex

Bind rocket_artillery, rocket_artillery3, rocket_artillery6 and rocket_artillery9 to HIMARS I through IV. Preserve all five standalone upgrade icons. Use the same animated entity for the brigade and DLC research previews.

## 2026-12-27 - Naval model assignments - Codex

Use Type 055 for FF frigates (destroyer), Sovremenny for DD destroyers (light_cruiser), Kirov for CG cruisers (heavy_cruiser), Gerald R. Ford for carriers and Virginia for submarines. Each class shares its model across the four regular equipment tiers.

## 2026-12-27 - City styles - Claude

City models and ground follow the starting owner: PLR, HAR and KAR Paluush, tags in is_herzlands_warlord fortress, everyone else modern (user). Conquest does not change them. The installer owns cities.txt and the lok_cities files.

## 2026-12-27 - HIMARS - Codex

Use lok_himars for motorized_rocket_brigade only. Keep the two-shot launcher rig independent of the closed cab.

## 2026-12-27 - Freistaat demand - Claude

Roqualia can demand the Freistaat states whenever a nation it is not at war with owns them, also during another war and after Delaparte was asked (user decision).

## 2026-12-27 - No AI justification - Claude

The AI never justifies wargoals by hand, it only goes to war through script (user decision). common/wargoals/00_invasion.txt overrides the vanilla file: the three types open to justification need is_ai = no. Uniting the Katzens of eastern Solakea gives no claims on KUS.

## 2026-12-27 - Landcruiser art - Codex

One unnumbered profile per finish for the single Landcruiser chassis. Match the blue and gold livery to the Katzen infantry assignments, including FKN cosmetic tags. Other tags use woodland camouflage. Keep tag-specific designer pools and map aliases aligned.

## 2026-12-27 - Volunteers - Claude

In the regional wars, like-minded majors are very eager to send volunteers and minors only do so on their own continent (user decision). Lend-lease has no such limit. See lok_war_support.txt and WSF_rally_aid.

## 2026-12-27 - Herzlands regional identity and national paths - Claude

A Regionalist wins by its own decision at 80% of its ambitions and at peace. The strife ends once all independent Regionalists have taken it. Splinters follow the same rules. CLE and NEU without success stay Ambivalent until conquered. The FRA content is shelved, not deleted: set lok_fra_content_is_enabled to always = yes to bring it back. PAW is shelved the same way with lok_paw_content_is_enabled.

## 2026-12-27 - Mech rework - Claude Code

Mechs have no technologies. The Walker Prototypes special project is their only gate (user decision). Keep the tank_legged_locomotion_type category, since other leg types with different effects may follow.

## 2026-12-27 - SP artillery - Codex

Keep the six-wheeled PLL-05 intact for light SP artillery and use the tracked 2S3 Akatsiya for medium. Heavy artillery stays separate.

## 2026-12-27 - Chassis artwork - Codex

Use flat tanks and angled walkers for finished designs. Keep research and undesigned tank chassis turretless, including tier zero.

## 2026-12-27 - Equipment profiles - Codex

Use tiered model renders for IFVs, medium and heavy tanks, and the three regular walker types. Untiered and tier-zero entries use I. Keep specialist role icons separate.

## 2026-12-27 - Herzlands collapse without civil wars - Claude

A collapse never creates dynamic tags, except the up to 8 noble houses of the Cat Kingdom. Living nations get their cores back, dead ones return with their original tag in a connected block of 1 to 4 cores around their capital. Land outside the Herzlands goes back to its original owner, a dead one is released there in peace. A collapsing Uniter that surrenders gets no peace conference, other Uniters get a normal one: in a collapse enemies own what they control, neighbouring splinters or victors get the rest. AUR only falls through its own two timers, into the same collapse (flag exempt_from_warlord_collapse_mechanics). Paired civil wars were built and removed: too complex and too many dynamic tags.

## 2026-12-27 - End of the Herzlandish Strife - Claude

No single Regionalist ends the strife. A weekly check ends it once for every warlord. Warlords lose no war support from war itself, only a Uniter's Expectations of Victory drains it. POT is a Herzlands warlord.

## 2026-12-26 - Herzlands warlord types - Claude

Three types only: Ambivalent, Regionalist, Uniter. The flags are written only by lok_herzlands_effects.txt. AUR and TAI commit only through their own content. Regionalist claims are native claims from fixed lists the user gives per country. Uniters lose no war support over uncored Herzlands states (user decisions).

## 2026-12-26 - Peace leftovers - Claude

AI losers left with one or two states after a conference lose them to a winner a day later, a winning player is asked first (user approved). Player losers, subjects and scripted endings are left alone.

## 2026-12-26 - Mech divisions - Claude

AI mechs fight in dedicated divisions (role mechs), never mixed with tanks, because better terrain mobility is the point of mechs (user decision). validate_land_ai.py enforces it.

## 2026-12-26 - Decision categories - Claude

Conquered land decisions belong to foreign_influence. lok_peace_decisions_cat is gone. National journal decisions are shown before they can be taken (user request).

## 2026-12-26 - World war factions - Claude

Shared factions (Socintern, KW, ZETO) are faction templates identified with has_faction_template, each with its own lok_<name> files. Nations join only through lok_<name>_join. Everything else stays in the content of its own nation. No recurring world loops.

## 2026-12-24 - Credits window - Codex

Root CREDITS.txt supplies the category index, full scroll view and per-section views at build time. Keep LOK_tutorial.10 as the hidden entry point. Close and Escape return to the welcome event.

## 2026-12-24 - Walker joints and quadruped - Codex

Use Jungle Jim’s quadruped for the heavy walker only. Preserve the separate super-heavy and heavy tank models.

## 2026-12-24 - Battle Walker - Codex

Use Lagst's Light Assault Mech for medium_mech only. Keep the existing counter and equipment icons.

## 2026-12-24 - Woodland Leopard - Codex

The woodland Leopard replaces the previous medium tank at the existing scale. The Atomic Tank decision of 2026-12-28 replaced the rule against a modern tank branch.

## 2026-12-24 - Siegebreaker - Codex

Use Tom Zimmermann’s Futuristic Tank for the heavy tank line including the starting Kaisertech variant. Keep the medium Leopard separate.

## 2026-12-23 - Vehicle assignments - Codex

MiG-31 for interceptors, F-111F for tactical bombers and scouts, B-1 for heavy airframes, C-17 for transports. The F-15C and B-52 are unused and stay installed in reserve, the B-52 for a later superheavy airframe (user, 2027-01-01). Use dedicated entities to preserve transports and tier-zero fighters. Bradley is the light tank IFV, Apache attack helicopter and ChME3 the diesel locomotive across train types. Keep Ural and M113 shelved and use the original country-specific motorized and mechanized entities.

## 2026-12-23 - Modern vehicle models - Codex

Use dedicated sprites and model pools for the medium tank and small airframe branches. The tech preview uses medium_armor_entity directly. Share the Leopard through the generic medium tank mesh and animation paths, including other users of this fallback. Keep the dedicated map entity for scale and effects. Retain gfx/models/units/modern/CREDITS.md with the assets, including the F-16 noncommercial share-alike terms.

## 2026-12-21 - Lunar disks - Codex

Use 10,200 km Flusion diameter, 316/620 px disks at (1588,368)/(2356,368), 50% inverse Van der Grinten I and circular Mollweide blend. MON states 707-710 occupy a true 64 px circle around 708. MUN 1724 and XEN 1900 hold impassable 5 px rims. Keep spare states under the metal separator with ZZZ and consolidate resource totals on the same moon. The November rectangular exporter is historical.

## 2026-12-21 - Painter substates and PLR - Codex

Reserve 1-99 for procedural definitions and one 100-ID block per named family. Resolve control after cleanup and let acquisition override it. Scripted plans require explicit activation. Keep estate allocations external.

## 2026-12-21 - Kingdom claims and focus views - Codex

Count claims across all houses, including alternative recruits. Keep 94 states in each claim tier. Debug views override only regional allow_branch checks, preserve progress and leave investment-only TAI visible.

## 2026-12-20 - Kingdom estates - Codex

Reserve house IDs 104 and 115. Keep 113 for Crownland. Integration options hide accepted houses. Fixed starting packages round half demand up. Growlzi follows the Southern Trader Guilds after Glong retired. Automatic grants leave initial opinion at 50%.

## 2026-12-20 - Geography lists - Codex

Use paired geography files with stable list suffixes and automatic default copies.
Patterns and overrides take precedence. Keep only actual differences in the effects.
Use misc_and_generated for KHC registry and MACHINE localisation.

## 2026-12-20 - National attributes and file ownership - Codex

Use one country content file and one character definition file per tag.
Sort names including cosmetics by key in the common country-name file.
Character names, character traits and parties each have a separate national_attributes file.
Keep shared traits and ideology definitions in global. Group sprites by type.
Painter and check.py share file_layout.py. See rules/file_layout.md.

## 2026-12-20 - Repository layout - Codex

Keep shared guidance, memory and references in agent_configuration and development scripts in agent_tools. Keep the Painter separate and root entry points short.

## 2026-12-19 - Mewtail recovery - Codex

Keep Mewtail recruited without roles in TAI history. Add his absolutism role on recovery or bypass and change the government only at coronation.

## 2026-12-19 - Royal commissions and Zuspri - Codex

Snapshot support at focus start. All orders get one research use plus one per 150 power. Use fixed aircraft, separate 75% ship lines and acceptance-only IMF transfers.

## 2026-12-19 - Royal Army - Codex

The army doctrine choice gives XP only, leaving the engine doctrine unchanged. Snapshot participating houses and effective weights once per focus. Each procurement gives one 100% research use per full 150 supporting weight. Plain house names in event prose and labels, colored names in tooltips.

## 2026-12-18 - Cat Kingdom Estates General - Codex

Never use trigger inside random_list entries. The game parsed it as an effect and let unrecruited houses petition. Use modifier with factor zero for exclusions and recheck targets before dispatch.

Never use parameterized scripted calls anywhere in the mod. Keep Mewry callbacks inline. HOI4 1.20.2 parsed HOUSE as an unknown effect and rejected on_remove immediately before the 19:55 access violation. Set alwaystransparent on the inlay icons only.

Choose the eligible petition type uniformly before drawing houses. Keep PP options unrestricted. Apply influence before weight normalization. Only cabinet appointments affect opinion and influence. Use the existing vanilla royal lineage sprite for affiliation traits.

Keep investment amounts in CKG_invest_state. CKGInvestment supplies only the colored recipient name so reward previews follow balance changes.

Use 282 distinct states across the Herzlands and POT. Greater Katown uses all of strategic region 2. Conquest bypasses on full ownership or a missing single-country target. Avoid per-bypass layout refreshes after reported tree resets. Keep ordinary completion and map-change updates. One coordinate per region, three successive stages except integrated TAI. Use the master DDS for editing and tools/ckg_inlay.py --split-only to export six 1008 x 1010 tiles. The export masks symbols and nameplates while preserving the original art. Only allocated land votes. Support uses weights before visual seat rounding. Mission and treelet sources remain in Git at f20d19d3e.

## 2026-12-15 - Consolidated province IDs - Codex

Land eligibility starts at 48 S and 45 N with northern LAU priority. Exclude continent 5, ALK, KEP, FST, SLR and state 388. Northern naval enlargement starts at 60 N including coasts. Preserve actual VP locations and state borders. 65,536 is a suspected rendering threshold. validate_map.py reports the physical border count including the wrap seam and checks port adjacency.

modding_documentation/province_consolidation.csv maps affected IDs from 765c5e1b4 to current IDs by pixel overlap. A row is an overlap, not necessarily a whole replacement. Unlisted IDs are unchanged. IDs above 21384 were compacted into vacant slots, including Moon units and bridge IDs. Norweskian is now 20057, Arlenisk 20035, Western Kastran 20032. naval_province_overlap.csv now maps the original pre-split ocean tiles to this layout. Do not rerun historical migration scripts against this map.

## 2026-12-15 - Sea province boundaries - Codex

Use Feline Gulf median area (2,122 pixels). Keep tiles up to 3,200 pixels and water_space intact. Redraw within region and terrain boundaries. Keep fleet land IDs, map port exits by original shore contact and protect Duuhr crossing corridors. tools/split_naval_provinces.py targets the pre-split map at 0f817a2fa only. modding_documentation/naval_province_overlap.csv records many-to-many pixel overlaps for redrawn tiles.

## 2026-12-15 - West Flusion victory names and cores

Only the eight civil war participants enter global.WSF_claimants. Reunification removes all losing participant cores, including those of annexed countries, while preserving peaceful breakaway cores. The Ordosocialist League becomes the Union on victory. Standard infantry changes are regional.

## 2026-12-15 - Mod lookup and validation - Codex

Cache literal references locally under tools/.lok-cache using file metadata.
Keep uncertain scope, reachability and asset findings advisory. Tree aliases
and explicit loads aid discovery without changing selector ownership.
Generate repetitive script once and keep it hand-editable.

## 2026-12-14 - Crown Authority - Codex

Authority is uncapped and worth 5% PP per point even when unused. Herzlands Crownland immediately cores. A permanent state flag and separate capacity counter survive lost land. The old crown_land_states counts unassigned estates in legacy code and must not control capacity.

## 2026-12-14 - Restore forced estate redraws - Codex

Keep immediate substate redraws while paused. The repeated continent lookups cover all sea-containing regions during redraw. No map data changes warranted.

## 2026-12-14 - Estate redraws and cooldowns - Codex

House milestones now replace PP penalties at 5%, 10% and 15%. Both assignment types share one 180-day house cooldown after resolution or refusal. Use daily substate redraws to avoid forced per-grant refreshes.

## 2026-12-14 - TAI nobles - Codex

House milestones replace their own PP penalty at 10/20/30 states. Draw a house before choosing a mission to avoid favoring houses with more content. Reserve while the offer is open. Count positive daily siege inventory changes including fielded units. Clatz uses historical KVK cores. Mewtail retains the throne.

## 2026-12-14 - Roquijgrad and the West Flusion claimants

Use the existing KOT for the peaceful eight-state breakaway. It keeps both species ideas and a Katzen leader. No reclamation decision. Claimant IDs select deployments and victory news independently of cosmetics or party changes.

## 2026-12-14 - West Flusion collapse

Eight claimants contest all starting WSF cores. Norwegen and Propania secede peacefully and stay outside the victory check. A full week separates the last Roqualian uprising from the first Katzen uprising. The victor retains its name, moves to Crngrad and may reclaim both secessions or demand Droogian submission. The old Droogian intervention is retired.

## 2026-12-14 - Noble house missions

Draw at most one eligible house per month with equal weights. Cap at three
active houses and start each 180-day cooldown at resolution. No rerolls or
refusal. Grant-time farm baselines exclude existing farms. Count national
fissile production before trade. Only Elated/Outraged moods change on resolution.

## 2026-12-14 - Flusion crossings

Use WWW crossing states and level 5 paths across explicit province chains.
Either friendly shore reveals a project, both are needed throughout. LAU's
Driftwood Isles (1905, Mercurian, no culture) must also be friendly and stay
separate from the six Laurnaise spans. Tunnel bypasses always allow shipping.
Western Kastra uses 17320 to 7534 and starts NKS-owned. Arlenisk starts WSF-owned.

## 2026-12-13 - Amphibian pockets - Codex

Supersedes the clean November line. NKR needs an owned capital, so use its marked core Shranglien and restore KKN control of the three unmarked provinces there. 1312 and 1317 return to TEM ownership with ENO advances. Locked units get seven days of extra supply grace through country-targeted state modifiers. Prioritize regular coverage of the continuous ACR-FOD line over internal pocket perimeters.

## 2026-12-13 - Amphibian front - Codex

Use c6af924b control across the former ACR footprint, including FOD control of all 42 restored states. ACR cores all of FOD and none of KKN due to colonization. Preserve WAC, ENO and DAW borders. KKN has no enemy frontier and deploys alongside FOD.

## 2026-12-13 - Canal construction

Use Solakean bridge allied control for all states in each canal rule. Both cost
50 PP and 365 days. Kattenburg uses 50 civs and pays 100 PP, Felindaltenkat
100 civs and 150 PP. No tolls or gameplay sabotage. Defer visual placement.

## 2026-12-13 - Cat Kingdom houses

Claims follow starting ownership, with CLE cores in SIL specifically included for
Chameownix. Swap founding grants 78 and 1453 so the five Chameownix development
states cannot be locked behind Pawlissier. Territorial focuses require the house
grant plus Kingdom ownership and control. The eight-seat cap defers invitations.
Summons use the decision cost alone. Ski rewards survive ownership changes as
a once-paid state flag. Apply wonder upgrades during controller recalculation.

## 2026-12-13 - Militarist Resistance

Weekly war support stays at -0.20% until resistance is removed. No weekly
accumulator. Each success restores 2% factory output and 2% PP gain.
Factory output and PP share a single penalty variable. Resolving resistance
before the Cat Kingdom tree switch keeps the final focus accessible.

## 2026-12-13 - Tailsbaden hearings

Keep the existing party shares for the late coronation thresholds. Only
Elliaw's ideology and the starting government change. The two promises
determine the route regardless of popularity or hearing order. Two pledges
resolve at the Captain focus. Use two dynamic countries with three bilateral
civil-war links so that each side fights both rivals. Split forces and
stockpiles roughly equally and give the rebels the generic tree.

## 2026-12-13 - Naval startup repairs

Require Blast Plate through a dedicated armour category on the single mandatory
super-heavy slot. Normal battleships retain their six armour options. AI tender
production uses a one-dockyard minimum for each hull archetype while the old
fleet-size conditions hold. Keep the parked KUS missions and CKG focus inactive.

## 2026-12-13 - Naval Support research

Use Kaisertech for first-generation ship hulls and their starting variants. Naval
Systems is the shared root. Naval Reactors requires both Naval Systems and
nuclear power plant research because multiple paths alone would accept either.
Only the two project rewards are automatic. The tender and logistics upgrades
still cost research. Preserve the original technology dates.


## 2026-12-13 - Railgun Emplacement

Use the vanilla land project chain independently of No Step Back railway guns.
Set the fixed emplacement's base range to 1,200 km, twice vanilla, with the
existing barrage stats. Range balance awaits playtesting.

## 2026-12-12 — Naval command and logistics

Keep level 8 for new supply hubs and headquarters until port balance is revisited.
Give NAV a starting HQ at Pawmuda without raising its port. Give FOD a supply hub at
Katlantropa Dam. Use fixed conventional fleet and repair tenders. Drop the escort
carrier doctrine branch, leave submarine carriers out and use modern transport
planning caps. Rebase GAL at Bakecelona and remove IZW’s starting naval force.
[Details](plans/naval-command-and-logistics.md).

## 2026-12-12 — Naval designer scope

Elowiny chose one capital cruiser line, no battlecruisers, missiles represented
by heavy attack and a dedicated Naval Support tab. Regular battleships and
carriers share Heavy propulsion, super-heavies and supercarriers share Titan.
Nuclear propulsion is an optional engine on eligible capitals. Ballistic
submarines stay nuclear and fixed. The Ultra-Heavy Battlecarrier stays bespoke
with no components. Preserve existing conventional price targets except
Railgun Battleship III at 14,000 IC. Cover AI, focus rewards and doctrines.
This supersedes the November naval module freeze and static fallback proposal.
Option 8A converts all 47 old Nuclear Cruisers to heavy_cruiser_1 with
Cruiser Core I and three early cruiser batteries. Accept 18 heavy attack
instead of 28. No hidden bonus or extra research to offset the loss.
[Design and costs](plans/navy-designer.md).

## 2026-12-07: Space AI by tiers; Orbital Rocketry granted in history

AI countries get a space tier from their civilian factory pool (25 / 60 / 120 civs; a colony
keeps tier 1): peace civilian share 10 / 20 / 30%, colonies at once 1 / 2 / 3, upgrades 1 / 1 / 2,
satellite tiers at once 1 / 1 / 2; tier 0 spends nothing. Military share stays 0. Stable war
halves the share and starts no colonies; losing (surrender progress > 0.1 or an owned core
occupied) spends and starts nothing. Satellites by need score, colonies by resource score;
never race a faction member, overlord/subject or co-belligerent. AI orbital troop transport
is out of scope. Orbital Rocketry is granted in `history/countries` (every file except PLR,
HAR, KAR, MUN, XEN) so no popup shows at start; MUN/XEN no longer get it.
Plan: `plans/ai-space-program.md`.

## 2026-12-07: Resource bonuses use vanilla per-resource modifiers

**Decision:** no scripted resource-bonus system. Percentage resource bonuses use the
vanilla `local_resources_<res>_factor` (country) or `state_resources_<res>_factor` (state),
which also work for mod resources (food, fissiles, supertensiles, energy). A "mineral"
bonus means oil, aluminium, tungsten, steel, chromium, fissiles and supertensiles.

## 2026-12-07: Sudflusionien collapse regions are defined by successor cores

**Decision:** the BSS breakup has no state lists in script. Each successor (WHA, EHA, KIP,
FEN, PEN, JAA, ULA) has cores on its future states from game start, and the collapse
effects hand over every BSS/FEN-owned state the successor cores. United Harania is the
cosmetic tag HRN on WHA or EHA (mod formables use cosmetic tags). Successor war
decisions are open to players at once; the AI waits on the age of global flag
`bss_timeline_started`. Plan: `plans/bss-collapse.md`.

## 2026-12-07: Releases are decision-only, dynamic, and merge by nation

**Decision:** supersedes 2026-11-04. Nations are released only through `decide_fate_of_nation`,
as `BPT`-copied dynamic countries, except that the first release of a nation that does not exist
brings back the real tag (content ended, `generic_focus`) unless `cannot_release_as_real_nation`
(ROQ, KUS, AUR, TAK, TAI: too much content to bleed out). Also allowed while a rump of the nation survives (not our own
nation, not our subject). Each releaser keeps `lok_released_nations`; the return decision targets
it and uses the puppet's cores plus its `lok_release_homeland_states`. Special releases are
branches of `lok_apply_release_style`. Vanilla release is closed: game rule
`allow_release_nations` defaults to BLOCKED, peace-conference puppet/liberate cost x100 and the
AI never bids on them. Monthly merges (on_monthly_ZZZ, approved world pass): overlord absorbs an
AI subject of its own nation; two subjects of one nation under one overlord merge; two free
countries of one nation merge when one is a released puppet, both at peace, same gov group, not
in rival factions. "Release everything" option deferred by the user.
**Rationale:** dynamic puppets keep country content from leaking out and let several occupiers
release the same nation; merges stop duplicate administrations piling up.
**Consequence:** content gated on `original_tag = X` must also check `nation_content_ended`
(`tools/release_leak_audit.py`). FREE/PEACE_ONLY remain selectable game-rule options.

## 2026-12-07: State productivity regen comes from a constant plus modifiers

Weekly regen = (`constant:lok_productivity.weekly_regen` + country
`lok_country_weekly_productivity_regen`) x (1 + state `lok_state_weekly_productivity_regen`),
never past base, none in a week with new infrastructure damage. The base rate is a constant, not
the hidden `LOK_base_modifier_definitions` idea, because dynamic and later-created countries do
not have that idea. Regen still only raises productivity towards base (user: keep the drift and
the resource effect as they are; infra damage stays 1% per newly damaged level).
Productivity scales every state resource by a per-type factor except food, because lower food
output would starve the population and lower productivity further (a death loop).

## 2026-12-07: AI nuclear retaliation pays back the hits it took

User decisions: the AI owes `hits x warhead weight x lok_nuclear_retaliation_factor` (weights
kept: fission 1, fusion 3, cobalt 3, Mondkanone 2, Sturmer 2), at least 1 per retaliation cycle
even when every warhead was intercepted. It aims for that score in *expected* hits after
Superweapon Defense; the extra warheads to get through defense are not scaled by the factor.
One salvo of one type at one state per week; the debt drops by the actual hits, so shortfalls are
topped up. AI retaliation salvos create no debt (no AI-vs-AI chains). Allies of the attacker are
targets only as a fallback. The AI fires Sturmers. The debt is dropped once the AI is no longer at
war with anyone who nuked it. Bookkeeping moved from `on_nuke_drop` to `lok_register_nuclear_strike`
(once per salvo). Details: `common/scripted_effects/LOK_nuclear_retaliation_effects.md`.

## 2026-12-07: Superweapon Defense comes from state modifiers

Buildings put Superweapon Defense on the state through `state_modifiers`:
`lok_state_superweapon_defense` (flat; AA +2, Anti-ICBM Network +20 per level) and
`lok_state_superweapon_defense_factor` (Autonomous Fortification Network +25%).
`lok_calculate_superweapon_defense` = (state flat + controller's
`lok_country_superweapon_defense`) x (1 + state factor). The factor multiplies the whole
state defense, constellation included. The building values are the tuning point (the old
`defense_per_*_level` constants are gone). Whatever the engine does with damaged levels'
modifiers is accepted; AA no longer reads `non_damaged_building_level`.

## 2026-12-06: Cat Kingdom is built around noble houses

User decisions (plans/ckg-noble-houses-rework.md, section 8): the Estates General is
replaced. Houses arrive by event (accept / send away, summon later for PP); at most 10 at
once, each in one of ten focus-tree slots taken in acceptance order. Only states granted to
a house can be cored (60%, 40% if the house claims it); grants are permanent. Tiers at
10/20/30 states complete automatically and are permanent. House bonuses that are modifiers
go into the shared `CKG_nobles_provide` dynamic modifier; tiers/Ascendant are spirits.
Expansion is six Königplans reusing the old conquest focuses. Old systems are disconnected
first and deleted in a later cleanup phase.

## 2026-12-06: Constellation tiers, unlocks and modifier stacking

User decisions (plans/solar-constellation.md): every constellation has 10 tiers with today's
per-tier values (tier 10 doubles the old maximum). Tiers unlock through a per-type base constant
plus the `lok_<type>_sat_max_tier` modifier granted by techs, so gating a constellation later
needs only constants and tech lines. Type and all-constellation modifiers add together
(vanilla-like); efficiency scales the base per-tier value. Tier cost follows the current
modifiers every update, also for the tier in progress. Flat OLC (`lok_olc_flat`) is free and is
used before factory OLC. Solar is tan; Colony Upgrades keep orange.

## 2026-12-05: Require nudger naval-base placements on every coastal land province

Fresh country-load crash logs explicitly warn for 21519/21520, introduced by the
December 3 Jublio filler split without corresponding building positions. A province
need not have a built naval base or be passable to require its nudger position.
Validate all coastal land, retaining the existing built-port check as well. Add
bitmap-verified positions and paired naval_base_spawn rows using the nearby map
pattern. Do not mask the error by falsifying coastal flags or reverting the valid
province split. Consequence: map validation now catches this pre-game defect;
engine confirmation still requires a successful country load. See
plans/country-load-crash-20261205.md for evidence and untested behavior.


## 2026-12-03: Playtest repairs retain authored mechanics and country-local state

Katzenursk gets a fixed-stat ballistic-submarine prototype via
create_equipment_variant/allow_without_tech before both existing production lines;
do not gate/delay its branch on the naval project. Preserve per-hit threat values
and apply them in launcher ROOT. Native character retirement replaces the nested
token loop. Reuse MEW's authored six-infantry garrison for failed partisan spawns.
Generic Secret Weapons restores its commented authored research bonus.

Occupation interactions persist lok_pending_release_country on the occupier and
clear it on either outcome; keep the existing serialization flag and avoid a
global pending-country pointer. Actual CKG PM characters carry gated database
roles, activated on appointment and deactivated (not deleted) on dismissal.
High Command retains last-known/death data for unavailable owners. Generator
inputs adopt the existing human labels/layout so regeneration does not overwrite
them; scrolling extent includes the actual last card height.

KRO uses owned Magnitokronsk (1045), the highest individual authored VP (20),
without territorial transfer. Split six Jublio fillers inside the existing state
and strategic region; keep their footprint/owner/impassability and use appended
province IDs 21516-21521. Record exact river pixel and map hashes.

Installed addons cannot be written in this workspace. Supply hash-locked,
reviewable source patches and a backup-preserving installer, tested on copies;
do not vendor complete addons or claim installation. Seven external catalogue
groups remain pending that local installation. V-01 attribution still requires
an engine run; missing focus icons are repaired without masking arbitrary names.
Prior ideology mapping and deferred F-2 remain unchanged. Full implementation and
validation: katzenursk_log_audit_20261203/FIXES.md.

## 2026-12-01: Kusnurk unitary social conservative; technocrat authdem

Latest user instruction replaces both earlier mapping choices. Unitary/nationalist
politics, leaders, support shares, drift, availability and branding use social
conservative/conservatism. Technocrats use authdem/technocracy, including Roko and
the dormant recruited Basilisk role; preserve the later explicit gestalt event.
Merge Jon's existing 20 conservative + 10 old-nationalist-authdem support into 30,
retaining all popularity totals and unrelated shares. Global ideology definitions
and base country-history popularity values stay unchanged.
Reuse existing Unitary State/ERL labels for SC and Technocratic State/UDR-Technocrat
labels for authdem. Rotate existing flags to their corresponding paths. Neutrality
recovers its authored Kingdom of Kusnurk name and pre-Roko flag, using a generic
ideology party label until an actual kingdom is designed. No royal lore/gameplay.
Only automatic unitary cosmetic ideology localisation keys are renamed to SC;
public script IDs/audit repairs are retained. Decision cancellation uses OR for
government change or loss of control. Details: plans/kusnurk-final-ideology-mapping.md.

## 2026-11-30: Country-coloured invasion icon samples and explicit layer order

Generate silhouettes from actual owned land provinces at the selected bookmark,
keeping all disconnected territories, lakes and relative positions. Read map RGB
from countries/colors.txt before falling back to the tag's country definition.
Use uniform scaling, bounded rotation near north-up, and fourfold supersampling.
User explicitly requires country tint and layer order country -> TOP LAYER
SHADING -> GRIME MASK. Extend overlays across the country and clip them to it;
soften the blue cutoff layer's alpha to keep the complete country stack behind
the guns. Retain exact supplied template copies in-repository and output PNG plus
lossless uncompressed RGBA DDS samples with provenance/overwrite protection.
Keep sprite/focus assignments outside this art-sampling pass. Actual runtime
appearance and event-driven ownership are not inferred from static generation.
Implementation, outputs and validation: plans/invasion-focus-icons.md.

## 2026-11-30: Neutrality for Kusnurk technocrats; authdem for nationalists

Superseded by the 2026-12-01 mapping: unitary social conservative,
technocrat authdem, future kingdom neutrality. See the latest decision above.

User explicitly supersedes the 2026-11-29 authdem choice. Move all coup government,
support, drift and focus gates to neutrality, with KUS Roko/provisional roles
using its existing technoautocracy subtype. Do not move the global technocracy
subtype from authdem or change other countries. Keep the later gestalt Basilisk
transition. Clear prior cosmetics at the coup so its name/flag can take effect.
Move the existing Technocratic State and UDR-Technocrats name/party text to
neutrality; reuse authored Unitary State / ERL text for authdem. Retain all
neutrality flag bytes and restore authdem's pre-overwrite assets at all sizes
from 3fcb9da6e^. No invented nationalist names, new public IDs or mechanical
changes to the unitary events/approved audit repairs. F-2 stays deferred.
Exact files, source asset hashes and engine-check limits: plans/kusnurk-neutrality.md.

## 2026-11-30: Approved Kusnurk audit fixes and research enrollment

User chooses OR prerequisites (True Union / National Defence Protocols) for all
three final focuses, full NEK annexation and all cores owned for post-conquest
rewards, original_tag for the KUS nuclear flag, ownership-checked civil-war
transfers, actual 1.5x factory tests, faction exit before pressure acceptance,
and independence before the integration-refusal war. F-2 is explicitly deferred.
Use ROOT for ownership so dynamic original-KUS Katzenursk also qualifies. Prefer
an owned Krrama, then Kikol or Tarva for the affected capitals; do not take foreign
territory to supply them. Factory thresholds use native temporary-variable
triggers, with exact equality allowed and no persistent cached totals.
Research enrollment is a country-scoped idempotent effect, called by the initial
focus, existing faction sync and native offer/join hooks (FROM/ROOT respectively).
Existing membership prevents duplicate informational events. No new recurring
pulse/world pass; the existing sync also covers script invitations, reformed
neighbors and federal occupation puppets. Refusers leave KUS's faction as well as
becoming independent; unrelated wars remain. Exact behavior and engine-check
limits: plans/kusnurk-audit-fixes.md; helper contract beside its script file.

## 2026-11-29: Restore all original space names by state ID

The user's new instruction replaces geographic reassignment and cardinal names.
Restore all 407 original STATE_<id> keys from the pre-migration/pre-renaming
backups. Reuse existing authored localisation; remove the generated directional
keys after verifying they have no remaining game references. Preserve all other
state data and the independently requested Muno texture/colour improvements.
Details: plans/original-space-state-names/README.md.

## 2026-11-29: Shared death cross and registry-derived roster scroll extent

The user replaces the initial grayscale death treatment: dead members retain the
original portrait and use one inherited GFX_red_cross_small overlay, with no
per-member dead portrait GFX/assets. Remove verified generated grayscale outputs;
keep persistent death/location bookkeeping. Following user-confirmed roster loading
and a missing-scrollbar report, generate the GUI's complete content height from
registry count and the template's actual column/row dimensions. The native scroll
container then sees overflow; show its scrollbar explicitly. Keep grouped layout
in tools/templates/lok_khc.gui.in; generator writes the marked production GUI.
Rationale: additions require metadata/regeneration only, no duplicate portrait art
or manual scroll-range changes. Latest engine scrolling/cross test remains pending.


## 2026-11-29: Kusnurk technocracy and the revised Nekastonian settlement

Superseded classification: the 2026-11-30 instruction moves the technocrats to
neutrality; see `plans/kusnurk-neutrality.md`. The settlement decisions remain.

User requests authdem for the entire technocrat coup branch because Roko is
already technocratic. Use authoritarian_democratic government/support/drift and
technocracy for provisional/restored Roko; preserve the intentional later gestalt
Basilisk outcome. Copy existing neutrality flag bytes to authdem at all sizes.
Interpret "Evla Jarvalin and Kikol" as three verified states (715/218/231).
NEK must control Northern Akiba 229 and Krrama 225 and receives both in peace.
Preserve progression without subsidizing foreign Krrama: own/control checks and
cancellation for state decisions, owned-core fallback for its two factory rewards.
Subdue Jarvalin clears the capital DMZ; rebel suppression restores other states.
Audit requests produce sourced findings; do not silently redesign the federal,
confederal, unitary or Katzenursk continuations. No game IDs renamed/new recurring
loops. Details: plans/kusnurk-coup-and-audit.md and kusnurk-nontechnocrat-audit.md.

## 2026-11-29: Native unit voice pools and verified country mappings

Map unit voice effects by registered country tag. German assignments follow the
32 actual Katzen infantry model clones, not inferred species or geography.
Use existing native sample definitions/pools/playback settings, including their
four-context ROM/POL sets; do not copy WAVs or invent movement samples. DoD audio
is integrated for the declared 1.17 target, so no ownership gate is necessary.
Keep existing ROQ/LMB effects; change CRE pools in place. FRA German and PER French
require exact-path sound/vo.asset replacement for FRA; PER uses sound/goe_vo.asset.
PRC Italian uses the same vo.asset replacement. User-reported Chinese playback
and error.log duplicate-registration entries disprove the earlier late-file
overwrite assumption. Remove all 15 duplicate additive definitions/registrations;
preserve all other native blocks and sample paths. These necessary native snapshots
must be rebased if their source assets change. See plan for source hashes and
GoE-disabled limitation; no post-fix playback validation yet.
User follow-up confirms NKR (Russian), WSF (Polish), BAZ/DAW (Russian),
KTN/SMP (British), KAP (Greek), PRC (Italian). PRC also overrides native Chinese
voices. KAP is the specific Kapybara country with Greek names; KPE is separate
Kapilan and remains unchanged. Greek uses installed Battle for the Bosporus
samples without redistributing audio. Loutteria resolves to LTR from localisation.
Exact implementation and evidence: plans/unit-voices.md.

## 2026-11-29: Array-driven Katzen High Command dossiers

The user approved revision 2: native scrolling roster without a legend or fixed
member limit, one grouped GUI entry per stable numeric dossier ID, same eligibility
as the original category, screen icon above Space Program. Maintain one authoring
registry and generate native metadata/registration bindings and grayscale portrait
sprites. Membership survives death, retirement and missing character scopes;
persist confirmed death and last-known country outside the live character.
Country-level location follows existing data; ZZZ is unknown. Event-driven updates
visit only the registry and subscribed viewers; no new recurring country scan.
Keep fate-event choices and existing IDs/text. Empty old category is hidden.
Rationale: expansion requires one metadata record and regeneration, no copied GUI
cards; stable dossier IDs retain dead/missing entries and safe fallback labels.
Consequence: validate registry generation and the native scroll/refresh behaviour
in game. Exact implementation and engine-check gaps: plans/katzen-high-command-tab.md.


## 2026-11-29: Interceptor constellations and starting Space Programs

The user approved the interceptor proposal with doubled tier costs and +2 defence
per tier. Use five tiers (400/700/1100/1600/2200 OLC), no efficiency multiplier or
upkeep, and an additive `lok_country_superweapon_defense` modifier. State defence
reads the current controller's modifier; this covers occupied and offworld states
without copying permanent bonuses onto states. Reuse the existing OLC allocator
and defence/control-change hooks. Interceptors use red, colony establishment purple.
Every existing starting country except PLR/HAR/KAR receives Orbital Rocketry;
remove the old colony-owner grant so it cannot bypass these exclusions. Retain the
separate Offworld Settlement gate and existing colony-owner settlement grants.
Implementation/validation: `plans/interceptor-constellation.md`; game checks pending.

## 2026-11-29: WMD defense, casualty fixes and audit decisions

The user answered the five decisions of
plans/mechanics-audit-radiation-wmd-casualties-food-wonders.md:

1. Approved R-2 and C-3: radiation deaths use the country casualties modifier
   directly (base 1, so 1x instead of 2x); combat deaths are spread over
   controlled states by population share of the summed controlled population,
   not by max_manpower_k.
2. Replace the 18%-per-level anti-WMD interception with a Superweapon
   Attack/Defense system. Each warhead type has an attack value; each state's
   defense = AA level x small constant + anti-WMD level x large constant. A salvo
   is walked in launch order with cumulative attack A: A <= D is intercepted;
   D < A <= 2D passes with chance (A - D) / D; A > 2D always passes. D = 0 lets
   everything through. The salvo button tooltip shows the salvo's attack and the
   target state's defense. Tuning lives in common/script_constants/lok_wmd_constants.txt.
   AI retaliation now fires each warhead type as one salvo at one target, so
   defenses apply to AI salvos the same way.
3. Conventional strategic bombing counts toward "From Bombing" casualties:
   weekly newly damaged factory/infrastructure levels in the existing weekly
   controlled-state pass kill a tunable number of people per level.
4. Vanilla nukes are disabled in this mod: W-7 needs no work. on_nuke_drop is
   reached only through launch_nuke in scripted salvos; it keeps only the
   retaliation bookkeeping.
5. No AI nuke stockpile cap.

Global weekly simulation stays on on_weekly_ZZZ, which requires ZZZ to exist.
ZZZ owns off-map states 966/967; do not transfer them. Radiation work iterates
only global.lok_irradiated_states (states join through lok_mark_state_irradiated);
the radiation state modifier exists only on those states.

## 2026-11-29: Reproject old moon names while preserving existing colonies

Use true Van der Grinten I to equirectangular resampling of the frozen original
moon masks before location matching. Move uncolonized proper names one-to-one;
retain nation-owned names (owner other than MUN/XEN) at their current states.
The user explicitly selected relocation rather than duplicate historical names,
then exempted nation-owned states. Cardinal names use immediate straight-ray
neighbours, with historical/protected names taking priority; competing cardinal
claims use closest anchor and stable state-ID tie breaking. Reuse old name keys
and add only requested directional derivatives; do not author geographic lore.

Use Muno Color Sharp.png as the exact contrast source for Muno alone in all four
DDS colour maps; retain alpha and every external pixel. Set MUN map grey to
80/80/80 while leaving its UI swatch at 128/128/128. Reloaded-game visual result
is unverified. Details: plans/moon-state-names/README.md.

## 2026-11-28: Native metal frame models and strict map bounds

The texture-only dividers did not render as metal in the user's successful
campaign test. Reuse the installed native blank bottom-frame mesh, preserving
its UV/index/material data and native map_border textures. Bake dimensions into
two mesh derivatives, transform normals/tangents and bounds consistently, then
place instances at scale 1. The 128-pixel global-seam bar is split into two
64-pixel visible halves; interior bars use the same full model. The 288-pixel
blank horizontal frame occupies image rows 736-1024; the separate HOI4 logo moves
to the top native frame. Do not use the labelled frame in the middle.

The second log reports metal boxes equal to width/8 as TOO LARGE BOX. Enforce
strictly smaller extents, rather than the first validator's inclusive limit.
Reuse existing lower metal ID 20971 for a ninth horizontal segment; preserve
all land IDs and Flusion pixels. Place changed unit stacks close to the actual
pixel centroid, because missing types generated by the engine use that centre;
maximum-clearance endpoints caused distance warnings on long projected cells.

## 2026-11-27: Source-backed Land OOB with private shared-file edits

Read country oob/set_oob/load_oob declarations and retain source/date/conditional
context. Primary undated OOBs drive global totals; explicitly selected variants
remain editable without pretending to simulate DLC/event execution. Shared OOBs
must clone privately and rewrite only the selected country's reference before
editing; never mutate every country through a shared placeholder or empty OOB.

Store template short names in native comments, avoiding unsupported fields. New
division names use per-country/template ordinal, current state label and short
name; existing names stay unchanged. Manual name overrides remove ordered-name
blocks. Preserve extra template/unit fields, cell attributes/comments and other
OOB roots. Validate native designer bounds/groups and assigned-land placements;
retain normal Documents/Save conflict protection and tab formatting.

User explicitly retired the old placeholder family. Its 19 histories/two files
and generator special case were changed with guarded 22-file backup; do not
recreate an army automatically. Exact paths and validation: land_oob_editor.md.

## 2026-11-27: Optimize changed dependencies rather than skip validation

Reuse parsed state/region sources and incrementally extract state/Imperium
records, retaining all membership/reference checks. Cache element/catalog
dependencies strongly, not just disposable object IDs. Restrict idea-sprite
discovery before parsing unrelated native files; inspect DDS/TGA dimensions from
headers and enumerate EaW files using directory metadata without following
escaping links. Limit preview images to 256 and normalized selector strings to
32768; preserve exact fuzzy matches using safe upper-bound pruning. Native
equipment/research files are immutable per-session caches; mod drafts/Undo stay
live. Do not relax Save conflicts or introduce native content changes for speed.
Measure using no-Save native UI benchmarks; disclose profiler/cache/data changes.
Actual timings and nine new regression checks: painter_optimization.md.

## 2026-11-27: Edit starting diplomacy at original declaration sources

Use source-aware country/general-history and startup discovery, with explicit
country direction, date/condition context and reachable shared-effect visibility.
Never flatten conditional declarations or claim to simulate the engine. Shared
functions/dynamic targets require source editing; known faction-loop instances
can be isolated by tag guards inside their original loop, preserving other
members and ROOT/PREV. Missing literal targets remain visible and repairable.

New subjects belong at the beginning of their own history, before politics,
using explicit overlord scope and preserving wars/subjects. Faction creation
precedes memberships. Native catalogs respect replace_path; keep create_faction
for the mod's existing compatibility syntax despite newer installed-game API.
Country-dialog Cancel and normal Documents Undo/Save govern all diplomacy edits.
No automatic migration of geopolitical setup. See country_diplomacy_editor.md.

## 2026-11-27: Atomic whole-province state boundaries and conserved estimates

Boundary strokes snapshot all affected profiles and apply once at release, with
one grouped Undo and exception rollback. Rebuild state membership/index/caches
from staged history so new states and Undo/Redo work through the existing save
path. Assigned province IDs are invariant; donors retain land, lake memberships
survive, and each affected state is wholly in one strategic region. Province
VP/building payload follows its province at base/direct dated history scopes.
New states inherit politics/category/infrastructure/demographics/Imperium; no
speculative rewrite of events/focus/state references is made.

Population/resources default on; industry off. Largest-remainder apportionment
conserves source totals, with integer population/buildings and existing resource
precision. Population uses pixel area/terrain plus 10 × mean province area × VP;
resources area; shared-slot industry province count plus 2 × VP, coastal-only
receivers where required. These are editor heuristics, not empirical estimates.

User explicitly requires a valid airbase placement, not level one. Preserve
airbase history levels and create no artificial airbase. Generate affected model
slots from effective show_on_map/spawn_points and real province/height geometry;
ports need adjacent ocean, manual landmarks remain physical. Static correctness
is verified; proprietary Nudge behavior and engine appearance are unverified.
See state_boundary_editor.md for exact paths, formulas and validation.

## 2026-11-26: Nonempty country lists in AI-template entries

The live engine misread the nine introduced empty blocked_for lists as tag-token
streams continuing through the subsequent role/upgrade_prio fields. Use the
verified, already-ineligible Paluush tags PLR/HAR/KAR as explicit nonempty
exclusions. Keep this rule scoped to AI-template country filters; do not assume
all Clausewitz empty blocks or the separate equipment-design loader are broken.

Validator must reject empty/ambiguous filters even when generic parsing succeeds,
validate tag atoms/role presence and exercise the real pre-fix source. Loader
contracts cannot be inferred from balanced braces alone. Keep template balance
and public IDs intact during this repair. Require the missing construction pin
widget in startup regression checks. Source fixes and passing static checks do
not establish fresh-run engine clearance; document and inspect the next log.

## 2026-11-26: Land AI implementation and economic force development

User authorized land implementation, ordinary frontage at 1.5x vanilla, removing
regular mechanized AT equipment, foot-based generic infantry and capacity-based
armor/mobile forces; aircraft explicitly deferred. This supersedes the earlier
reconnaissance-only restriction for land content.

Use native template succession and strategy enable/abort reevaluation. Keep
country eligibility/technology/readiness predicates shared; avoid flags or new
global pulses. Use file-local @ constants for undocumented legacy AI numeric
fields rather than assuming script_constants support. Ordinary terrain uses
1.5x both frontage fields; custom terrain with no vanilla baseline is preserved.

Choose conventional small (<10 military factories), regional (10-29), industrial
(30+) and large industrial (70+) behavior. Regional armor specialization follows
doctrine, inherited forces or medium technology/20+ factories, with native
strength-aware 2/4 division objectives. Recruitment demand stays stable while
queues consume equipment; readiness guards apply to field conversion. Reserve
production floors exceed conversion thresholds to prevent bootstrap deadlock.
Tank XP eligibility preserves inherited armor development for small countries.

Preserve original role/target IDs, add mobile and assault role owners, and keep
vanilla modern armor excluded. Existing air/naval effects in mixed strategy
files remain equivalent. Static checks establish references/selection boundaries,
not gameplay competence or exact queue caps. Implementation details, evidence and
remaining engine acceptance: `plans/land-ai-implementation.md`.

## 2026-11-26: AI proposal scope and evidence boundary

Historical scope, superseded for land by the implementation decision above.

User request is reconnaissance/proposal, including online template research;
no AI implementation is authorized by this task. Exclude the vanilla modern
tank family. Preserve the existing light/medium/heavy families, whose authored
labels include IFV/MBT/Siegebreaker; do not silently rename them to reconcile
the terminology. Proposed profiles connect research, production, equipment,
templates, field upgrades and native Force Concentration. Values are untested
balancing candidates. Fixed-aircraft improvements can precede designer work;
modular AI fits depend on the separate designer feasibility proof. Do not import
Expert AI as an overhaul-compatible dependency or introduce world-scan pulses.
Evidence, proposed milestones and acceptance gates: `plans/ai-competence-proposal.md`.

## 2026-11-26: Air/naval designer planning scope

User constraint: investigate restoration using existing components through
renaming/reskinning; do not implement during reconnaissance. Freeze the mod's
86 aircraft and 95 naval module IDs rather than importing the installed game's
larger catalogue. Keep descriptor and compatibility declarations unchanged.

The plan recommends a fighter/frigate feasibility proof before broader wiring,
with current equipment IDs preferred. This is a proposal, not an implemented
architecture. Preserve existing special vessels/aircraft as fixed exceptions
until equivalent modular behavior is proven. Nuclear endurance and the conflicting
cruiser screen/capital definitions must not be silently invented or normalized.
Evidence and alternatives: `plans/air-navy-designer-restoration.md`.

## 2026-11-25: Discrete arithmetic variation and native text-color discovery
**Decision:** Precision range is a percentage around a nonnegative integer
operand, sampled uniformly from ceil(lower)..floor(upper), clipping lower at zero.
Zero percent consumes no randomness and uses the exact operand. Sample once per
target per stroke across resources, population and state/province buildings;
right-click uses the same distribution for subtraction/division. Round arithmetic
results half-up to integers, including resources, while retaining decimal precise
resource entry. Reject zero division without resampling. Reuse native building
validators instead of bypassing level/placement/coast rules for bulk arithmetic.
**Rationale:** the user requested integer random amounts and multipliers plus the
same arithmetic editor for both building scopes. Existing ordinary +/-1 gestures
remain available when disabled. Precision is session UI state only.

**Decision:** obtain all global text colors from effective native/mod interface
GFX sources, with case-sensitive codes, native file replacement and draft-aware
caching. Use source comments for names, exclude font-local RGB overrides from the
global catalog, and keep custom unknown authored codes visibly unknown. Shared
picker colors rows and previews the actual edited name plus swatch, including on
paste. Persist only the normal localization color code; no new catalog data file.
**Consequence:** new native colors require no hardcoded UI list update; actual
in-game font overrides may differ from the global-table preview.

Railway editing remains deferred. The requested proposal in painter PLAN.md uses
source-preserving native routes, active bitmap adjacency and staged verification;
no automatic editing of existing railway defects was authorized in this task.

## 2026-11-25: Native starting-setup checks and live session overlays
**Decision:** derive category colors/capacity, resource amounts/types, population,
country totals and climate identity from native definitions and current drafts.
Create categories inside an existing category file and reuse native localization
owners, falling back to existing lok_misc_l_english.yml for new category names.
Count only state buildings with shares_slots=yes. Static capacity includes
category/state factors and direct starting extra slots, capped by numeric native
MAX_SHARED_SLOTS; exclude runtime country/research/conditional effects and label
this limitation. Full and over-capacity warnings are view styling, not paint caps.
**Rationale:** the painter edits starting files; it is not a game script runtime.
Native data remains authoritative, with no persistent painter-only metadata.
**Consequences:** scalar edits validate finite nonnegative amounts, clamp
subtraction, reject zero division, round resource arithmetic to six decimals and
population half-up to whole people. Resource-type warning is strict count > X,
counting distinct positive entries. Country reports sum owned starting states.
Koppen identity requires exact canonical weather matches to the editor's profiles;
custom weather stays gray. North/South and class are reconstructed after reload.

**Decision:** freeze one MapConfig for a session overlay and render both layers
through the same current-camera raster pipeline, including borders and labels.
Snapshot settings, not data or camera; keep input on the active map. Global
Display numbers can hide numeric annotations on both layers, retaining VP names
and N/S markers. Reuse bounded in-memory label tiles/icons for fast redraws.
**Consequences:** live edits and Undo are visible in overlays; overlays disappear
on restart. No UI/session configuration sidecar is written. The installer includes
the shared map_render.py module. README/MODLOG contain palette attribution.

## 2026-11-24: Native trait registries and bounded commander rolls
**Decision:** read both native/mod unit and country-leader trait databases,
honor relative-path replacements including empty files, expose overridden
vanilla for inspection and clone only under unique IDs. Resolve file constants
when cloning; existing mod edits stay in their source. New traits sort into
the family's lok_traits.txt; English names/descriptions sort into
localisation/english/painter/traits_l_english.yml with BOM. This distinct path
keeps the requested basename separate from the installed vanilla file.
Character localisation collection excludes that trait-owned file.
**Rationale:** military/country traits use different native structures; mod
overrides and file-local constants must survive tool editing. Shared localized
selectors show names/IDs while retaining exact native identifiers.
**Consequences:** cached modifier catalog derives from official installed docs
and custom modifier definitions, with native/plural/tooltip aliases and fallback
ID-derived labels. Categories are displayed, not treated as a full scope checker.
Roll base stats using active table bounds and literal level-up defines; retain
level and exclude trait bonuses from the base budget. This is editor generation,
not a full HOI4 VM. Roll generic available vanilla traits with exclusions/rank
checks; preserve custom/status/scripted traits. Explicit and zero-weight
has_trait incompatibilities are respected; conditional/parent-dependent traits
are excluded conservatively. Fresh traits default to manual assignment; clones
retain source generation rules. All changes are guarded drafts with nested
Cancel/Undo. Existing portrait/character saves are retained; the original
migration audit is historical and no longer matches three authored data files.

## 2026-11-24: Cache character data by affected files; separate labels from IDs
**Decision:** keep file inventories/parsed files and derived character catalogs
in memory, invalidate by actual draft category and rebuild only changed files.
Track Undo/Redo/Cancel/reset/create/delete, retain bounded image caches keyed by
source bytes/frame/size, batch role fields and skip unchanged identity updates.
Use direct longest-prefix lookup for related localization keys.
**Rationale:** measured whole-database prefix scans and global cache clears
dominated normal character edits; image reloads were unrelated to stat changes.
**Consequence:** no disk caches or source rewrite needed. External edits remain
subject to reload and guarded Save; benchmark_characters.py uses unsaved drafts.
ChoiceBox separates the displayed localized `Name (ID)` from the bound native
code. Alphabetical lists match names and codes, with typo fallback and explicit
selection for ambiguous names. TraitChoices stores a list of native IDs while
displaying localized entries. Native English names supplement mod localisation
only for display; no game identifiers or strings are renamed or generated.
See legacy_of_kattail_painter/painter_data/MODLOG.md for measurements and validation.

## 2026-11-24: Native characters with an independent portrait registry
**Decision:** keep native character IDs, repeated role blocks and undated
country-history recruitments authoritative. Edit their localisation dynamically
in tag/neutral-name sections, ordered by displayed character name. Multi-country
characters retain all memberships when unchanged and group under the first tag;
dated/conditional effects are preserved rather than simulated. Store unsupported
editor-only credits, arbitrary portrait tags, notes and additional variant links
in versioned characters_painter_data.json. Native civilian/army/navy slots refer
to independent large/small sprite pairs. No public IDs are renamed for tag edits.
**Rationale:** roles/recruitment must work in the game while a character can have
several reusable portrait variants and credit metadata has no native field.
**Consequences:** English BOM/authored values and existing animated sprite fields
are preserved; gallery uses an animation's first frame. Importing static art
explicitly replaces animation. All portrait asset moves are audited by original
hash; missing art is reported without invented replacements. New image imports
fit native 156x210/65x67 canvases. Ministermaker generation uses the supplied main
script's exact 37x51 resize, 5-degree rotation and border at (8,1), with its own
bundled original border, not the mod's different border or Test/ variant.
Save coordinates text/new files/binary assets/deletions, preflights original
bytes, backs up and rolls back; Cancel/Undo restore absence for new files.
See plans/character-workspace.md and legacy_of_kattail_painter/painter_data/MODLOG.md.

## 2026-11-24: One authoritative history per state
**Decision:** remove redundant second ZZZ histories while keeping each primary
history exactly. Merge same-owner non-ZZZ histories to retain unique VPs, cores,
claims and provincial/state buildings; keep the later value for overlapping
building settings. Do not change unrelated duplicated resources or scalar fields.
**Rationale:** explicit duplicate-history cleanup; ZZZ shadows are obsolete, while
same-owner blocks sometimes contain distinct, necessary province setup.
**Consequence:** all 1,902 states have one history. Map validator and EU4 importer
reject duplicate/missing histories. Historical import hashes are not a current
validation baseline after this cleanup. See state_history_audit/README.md.

## 2026-11-24: Import EU4 nations within existing ZZZ states
**Decision:** transfer whole states by EU4 default-bookmark ownership pixels,
excluding seas/lakes/impassable terrain and retaining uncolonised land as a vote.
Preserve all existing state/province boundaries and exclude Meogartha, as explicitly
confirmed by the user. Reuse LRN -> LAK and NOV -> NFS and existing dormant tags.
**Rationale:** respect HOI4 ownership granularity and established identity without
worldwide border changes. Keeping uncolonised pixels prevents incidental frontier
slivers from claiming whole states.
**Consequences:** 39 countries/320 states; 84 stay ZZZ. WMD's only imported state
331 is its capital because the source capital does not overlap eligible territory.
Existing country history/localisation wins over conflicting EU4 text. Missing
histories use documented starter values; unrelated OOBs are replaced by an empty
OOB rather than inventing armies. Exact provenance is in eu4_zzz_import/audit.json.

## 2026-11-24: Species invariant and geographic brush scopes
**Decision:** when majority equals minority, keep the majority and clear minority
to 1000, including Diverse (0). Enforce through the shared demographic setter,
normalised load, raw-edit handling and World document pre-save hook. Reject
1000 as a majority ID. Repair three existing equal pairs with guarded backups.
**Rationale:** explicitly requested rule, without changing other demographic data
or introducing game-time polling. Existing runtime identifiers remain intact.
**Consequence:** invalid loaded data appears repaired and is staged for Save;
undo cannot reintroduce an equal pair into the active demographic model.

**Decision:** boundaries are independent display overlays at 1/2/3 screen pixels;
State/Strategic region is a separate paint scope. Region painting changes whole
member states as one undo group and refuses split states before editing.
**Rationale:** culture/species/ownership are state-level data; silently painting
outside a selected region would violate its boundary. The current map has no
split states, but future edits must not assume that remains true.
**Consequence:** all four brushes share region membership and rollback logic;
region membership and boundary geometry are snapshots loaded on painter startup.

## 2026-11-24: State histories own initial demographics
**Decision:** initialise `state_cultures`, `species` and `minority` inside each
state's native history effect block and remove the old startup assignment lists.
Retain these runtime names, culture-group catalogs, country species ideas and
later gameplay conversions. Use the delimited demographic block for editor writes.
**Rationale:** the user requested persistent painting and state-local definitions;
existing map modes, tooltips, focus rewards and scripted effects consume these
containers. Removing the runtime containers would break those consumers.
**Consequence:** new source state is independent of initial owner. Existing
initial values are preserved, but their earlier availability requires a fresh
campaign check. The migration is not intended to preserve existing saves.

## 2026-11-24: Palette colours and persistent saves
**Decision:** derive culture/species RGB directly from the mod's map-mode scripts,
blend multiple culture colours arithmetically, and draw minority species in solid
diagonal bands over the majority. Never hash demographic IDs into arbitrary hues.
Undefined culture 102 remains selectable with a labelled neutral fallback.
**Rationale:** the user requested actual defined colours and visible minorities;
the game shader's grey contribution/alpha are not appropriate editor swatches.
**Consequence:** preview colours express definitions, not exact shader output.
Majority/minority brushes change one field at a time. Save preserves source
encoding/newlines, rejects external changes, backs up originals, atomically
replaces each file and rolls back written files on exceptions. This does not
guarantee a multi-file transaction across power loss. Flags remain session-only.

## 2026-11-24: Share the EU4 painter's native desktop styling
**Decision:** use platform-default ttk controls, compact top tools and a left
sidebar instead of the HOI4 prototype's custom dark theme and banner. Keep
source/state sidebar tabs and map/source/flag workspace tabs for HOI4's existing
controls. Match the EU4 map backdrop (`#1e1e1e`).
**Rationale:** the user requested the EU4 painter's UI style; its `_build_ui` uses
native ttk controls, an 8-pixel padded sidebar and Segoe UI section titles.
**Consequence:** appearance follows the platform theme (verified `vista` here).
The application remains memory-only; state forms scroll and flag previews resize
to accommodate the wider sidebar without changing underlying flag sizes.

## 2026-11-04: Jublio system map layout
**Decision:** add 512 rows on top, for 4096x3072. Old rows 376.. keep their content at rows 888..
**Rationale:** the wiki caps map area at about 13,238,272 px, so this is the tallest multiple of
256 at this width. z counts from the south, so existing coordinates stay valid.
**Consequence:** no further height is available at this width. Old saves are incompatible.

## 2026-11-04: Province density in space
**Decision:** about 879 land px per province, from Muno, Xenon and Merries at chart size. Minimum
6 per body; Glaka at half density.
**Rationale:** the user asked for density matching those three bodies.
**Consequence:** body province counts differ from the EU4 mod, so province IDs do not map 1:1.

## 2026-11-04: Planet ownership
**Decision:** each new body has an NPC tag (`J??`) that owns its surface and a rim state as capital.
**Rationale:** follows MUN, XEN and MRI, including MRI's capital on wasteland state 968.
**Consequence:** new tags must be added wherever MRI is listed.

## 2026-11-04: Doughland is not a space state
**Decision:** continent `jublio_doughland` is left out of `is_space_state`.
**Rationale:** it is inhabited by 18 nations, so ordinary state behaviour fits.
**Consequence:** space state views and colonisation logic do not apply there.

## 2026-11-04: Merries continent
**Decision:** Merries' 23 interior provinces moved from continent 1 to continent 16.
**Rationale:** continent 16 was declared for them, and `is_space_state` tests it.
**Consequence:** `is_space_state` is now true on Merries for the first time, which affects every
script using it. Edge provinces on all three moons stay on continent 1.

## 2026-11-04: Releasing puppets from conquered land
**Decision:** `lok_is_releasable_conquest` defines releasable land everywhere. A nation can only be
released once it no longer exists. If the occupier already has a puppet of that nation, land goes
back to it instead; `unique_puppet_country` puppets do not count. Puppets get cores only on land
they receive. Superseded 2026-12-26 at the user's request: each occupier settles the fate of a nation once, for good.
**Rationale:** several occupiers of one nation must each be able to release a puppet without
duplicating a puppet they already have or gaining cores on each other's land.
**Consequence:** a surviving rump nation can only regain land through peace deals. Puppets of one
nation under different overlords share a name.


## 2026-11-24: Render painter viewports before coloring

Decision: follow the EU4 painter's viewport/lookup-table pattern. Sample immutable
province IDs at display coordinates before applying current per-state colors;
retain a bounded viewport/halo cache, static palettes and source-sensitive native
color/parse caches. Use Pillow 1-D coordinate resizing to preserve nearest-neighbor
tie behavior exactly. Borders retain display-pixel thickness across crop edges.

Apply every brush edit synchronously, and throttle only rendering, inspection and
status feedback to a 25 ms frame queue. Release flushes the frame. Do not debounce
away paint events, postpone source validation or change existing Undo grouping.
All caches are session memory, with no new painter/source files. Native source
validation remains more expensive for wonders because their startup file is large.


## 2026-11-24: Native country authoring and authoritative history species

Use normal tag/country/history/ideological-localization/TGA/idea/GFX/character
files for country edits, with no country/flag/spirit JSON or custom data sidecars.
New Python modules are implementation, not generated mod data. Current country
quick-add does not touch the legacy character metadata file. Flag recipes remain
session controls; baked flags and imported native DDS masks survive restarts.

Country species and national attributes are native ideas in country history.
Game-consumed history flags make the existing startup defaults respect explicit
choices. Guard attribute tech bonuses as well as ideas, then clone the existing
bonus template into a scoped tag block for the chosen attribute. This avoids
retaining nuclear/computing bonuses from the old default. Untouched countries
keep their existing setup; no automatic global history migration or recurring
loops. New country files use TAG.txt; existing filenames are preserved.

Preserve relative technology/equipment-variant order, unrelated history and
conditional/dated branches. Country forms are transactions including nested
leader/spirit/emblem dialogs. Apply groups all actions; Cancel/Undo restore native
indexes too. All selectors use existing localized name/ID search controls.


## 2026-11-24: Visual flag choice windows

Flag background/emblem arrows open modal thumbnail galleries rather than the
text suggestion popup; typing remains supported in entries. Use the current
palette/tint/size to show actual flag previews. Keep picker candidates local until
acceptance, restore the owning modal grab on close, and leave native writers alone.
Use a virtual canvas and small rendering batches, with bounded window-local image
and mask caches. Do not generate thumbnail caches or new painter game-data files.

## 2026-11-24: Native geography authoring

State edits patch native root/history fields and existing localization owners;
IDs/province lists are fixed. State, region and nested VP dialogs share the
existing draft transaction/guarded Save. Supply nodes use map/supply_nodes.txt,
not invented history fields; railways and spawn placement generation are excluded.
Building scopes, caps/coastal requirements and facility restrictions come from
native definitions and existing map positions. Preserve unchanged authored values
and dated/conditional/unknown script scopes.

Move entire states between strategic regions. Removal needs a destination, with
global checks against empty regions and split/unassigned states. Keep independent
sea provinces in place and synchronize map/paint/boundary indices after draft
changes/Undo. Naval terrain is valid for sea provinces inside mixed regions, as
demonstrated by existing mod files; do not require sea-only regions.

Weather import copies vanilla period weather, not geography. Thirty climate
classes with six-month hemisphere variants are Köppen-inspired editor profiles;
their values are approximations, not observations or an implementation of the
published classification algorithm. Permit native phenomenon weights above one.

VPs are direct starting state-history province/value pairs. On VP Apply,
consolidate exact base localization keys into existing victory_points_l_english,
sort by displayed place name with numeric province-ID ties, preserve versions and
inline comments, and reject conflicting base names atomically. Country-suffixed
variants stay in their files. Keep authored names when removing a VP. Cache only
in-memory province representative pixels, and cull zoomed labels to the viewport.
No painter-specific game-data or disk cache files.

## 2026-11-25: Country popularity allocation

Treat blank/zero popularity as remaining ideologies; preserve entered positive
values and randomly divide only the unallocated part of 100. Reject overfull
totals or a positive remainder without eligible entries, with guidance to
normalize/clear a value. Normalize rescales nonnegative weights (including those
above 100) proportionally; all-zero weights become equal shares. Use exact
fractions and largest remainders at six decimal places or existing finer input
precision, so generated percentages total 100 without float drift. Update form
fields in one batch and redraw the pie once. Keep the native Apply/Save flow.

## 2026-11-25: Multi-symbol flags and country-create source reuse

Keep up to eight symbol layers in the country form, with independent live colors,
mask/size/position/stretch/rotation and procedural mask-dilation outlines. Hit-test
the transformed masks from top to bottom when dragging. Native flag images stay
flattened; do not add persistent layer/design data files. Cache bounded decoded
masks and transformed/outline alpha planes in memory. Debounce typing, throttle
drag updates, and disable Use for invalid inputs. Galleries use the complete stack
and change only their background or active symbol candidate.

Country-create source collisions raise a typed preflight exception with native
paths, before mutations. Ask once with No as default; approval explicitly permits
form-owned setup replacement, reusing the existing history filename and preserving
unknown/dated script and definition fields. Declining leaves the form and drafts
intact. Keep ordinary guarded Save/backups; reject ambiguous multiple histories
rather than deleting or silently choosing a source. Registered tags continue to
be edited through the existing country editor.

## 2026-11-25: Building map paint scopes and country preview readback

State building mode includes every native state-scope type, not only shared-slot
types. Province mode includes province buildings and supply nodes, excluding
railway routes. Use the native state writer and supply file, with existing caps,
coast/placement/exclusivity/group validation. Left adds one, right removes one,
one change per entity per stroke; middle pans. Gray represents zero, and numeric
labels exist only for positive counts. Use cached native building indices and
representative actual province pixels for viewport-cropped state/province labels.
State shapes remain immutable; strategic-region painting only moves whole states.

Read country colors from Documents drafts even before files exist on disk; include
tag/path identity in color cache signatures. Patch all existing native overrides
and UI colors for the edited tag to match the form's single color. Apply writes
the form's popularity block explicitly, then reloads applied values for the pie
and color preview. Display exact decimal percentages and fit the chart legend;
the installed effects_documentation.md set_popularities example uses 54.5/45.5,
so do not impose integer-only values to address a preview issue.

## 2026-11-25: Paint complete native climate profiles per region

Decision: Paint Köppen uses the existing strategic-region native weather profiles,
colored preset palette and exact-weather matching. The South checkbox shifts the
seasonal profile six months; unchecked means North. Replace complete weather
when painting (including custom weather fields), retain every other region field,
and support sea-only regions. Shift-pick takes both profile and hemisphere; no
metadata persists. Keep each region as an ordinary reversible native-file edit.

Rationale: the requested climate brush must set all weather values coherently,
recognize its own results after Save/reload and leave geography untouched. Existing
profiles already include all nine weather fields, including explicit zeros, so
retain the established approximations and enforce completeness with regressions.
Consequences: custom weather is replaced only on painted regions; unpainted
regions and preset tuning are unchanged. See painter MODLOG for validation.

## 2026-11-25: Railway province brushes edit a native link graph

Decision: model railway levels as native undirected province links. Clicking a
province sets/increments/decrements all touching links; its displayed level is
the maximum touching level. Deduplicate edges per stroke. Existing-only blocks
new edges as well as new vertices. New routes use adjacent painted anchors and
neighboring existing railways; no paths cross unpainted land, per user clarification.

Save compacts equal-level chains into simple native paths while retaining every
link/level. Collapse overlapping native links to their maximum level, retain
comments/BOM/newlines and preserve known original invalid links separately.
Use actual orthogonal bitmap/wrap adjacency and native impassable border/state
rules; update rules for drafts/Undo while retaining immutable geometry. Level cap
is NSupply.MAX_RAILWAY_LEVEL, not the generic rail_way building cap. No railway
metadata, singleton routes, global pathfinder or implicit hub creation.

Rationale: engine data describes links, so independent province-level numbers
cannot be saved faithfully at mixed-level junctions. Link-based gestures and
explicit maximum labels provide native roundtrips. Deterministic chain compaction
is an exact graph serialization, not a supply-flow optimization claim.
Consequences: neighboring endpoint displays can change; an isolated first click
is a temporary anchor. Existing known bad links remain visible red; new ones
are refused. Supply hub overlay reuses GFX_supply_hub_icon_strip first frame and
native supply_nodes.txt, with no new art or gameplay scripts.

## 2026-11-25: Preserve both authored starting supply-hub sources

Decision: merge positive direct state-history provincial supply_node entries and
native map/supply_nodes.txt entries for painter inspection/counts/overlay. Read all
undated history/buildings blocks; do not infer hubs from VPs or execute dates/
conditions. Deduplicate by province, using positive maximum where both exist.
Current data has no conflicting levels. Keep VP setup independent.

Rationale: 1,146 existing history-only hubs were invisible in the map-only reader.
Consequences: the current authored union is 1,192 hubs. Update existing sources
in place when editing/removing, synchronize dual declarations, preserve zeros/
comments/dated setup and use the map file only for genuinely new declarations.
No migration or wholesale rewrite of state histories; no hub resurrection.

## 2026-11-25: Import terrain inside an exact mask without province reshaping

Status: height/normal/color blending and province classification below are
superseded by the later native-style refinement decision. Exact mask/topology
preservation and the first-import audit remain valid.

Decision: use the supplied exact black mask and identity-aligned EU4 rasters.
Translate graphical indices semantically and gameplay types by native EU4
province terrain overrides. Only majority-covered compatible land provinces can
change gameplay terrain; keep IDs, RGB, coast/type/continent and membership fixed.
Preserve target water plus EU4-inland-water/HOI4-land disagreements, all exterior
pixels and city-light alpha. Source summer RGB and source normals accompany land
height, with a four-pixel inward seam blend and a preserved coastal rim. Keep the
native indexed BMP palettes and single-mip uncompressed DDS header/layout.

Rationale: source/target inland lake geometry differs inside the selection, while
the user explicitly forbids reshaping provinces. Reclassification/flooding those
land pixels would contradict that constraint. The existing rivers already match
source in the selection, so retain them byte-for-byte.
Consequences: 363 province terrain classifications and four raster assets changed;
3,507 incompatible inland-water pixels remain native HOI4 land. A dry run, exact
staged-hash application, original-file backups and 2,321 protected-file hashes
make this reviewable and reversible. Audit and exact selection are durable under
masked_eu4_terrain_import; engine appearance/movement remains untested.

## 2026-11-25: Native-style masked relief, trees and graphical terrain authority

Decision: supersede the earlier four-pixel feather/source-normal/color copying
and EU4 province override classification. Match surrounding native relief scale,
correct low-frequency boundary offsets harmonically, and feather inward 48
pixels. Regenerate native-convention normals and match native biome colormap
colors. Preserve coast/water mismatches, exterior, alpha and all topology.
Audit every mask-touched land province using dominant native graphical terrain
across the complete province, retaining a tied existing type. Generate trees
only on matching woodland graphics with existing native models/densities;
require entire low-resolution tree footprints to fit the compatible selection.
Rationale: the first import visibly differed from native relief and sometimes
assigned mountain gameplay to forest graphics. Consequences: 160 additional
CSV corrections, native-style relief/colors and 2,647 selected woodland cells
with trees; no shape, river or topology changes. See terrain_refinement audit.

## 2026-11-25: Province edit categories and gameplay-only terrain brush

Decision: expose VP/Railways as Provinces subcategories and add gameplay Terrain
beside Inspect/Buildings. Route gestures and render config through the effective
subcategory; retain dialogs, labels, overlays, level protection and supply hubs.
Terrain drafts patch only definition.csv field 6 and synchronize the cached
world/palette after edits/Undo. Native terrain definitions supply types/colors.
Rationale: align entity-level workflows with the existing state category design.
Consequences: no graphical painting in this brush and no new game identifiers.

## 2026-11-25: Popularity uses exact native precision; Gestalt stays manual

Decision: canonicalize country Apply and Normalize/random remainder output using
largest-remainder apportionment on the 0.001% grid, totaling exactly 100. Reject
invalid totals before Apply. Random filling excludes Gestalt; manual positive
Gestalt survives. All-zero normalization distributes among non-Gestalt entries.
Rationale: user's live log rejects six painter-authored six-decimal blocks;
truncation yields sub-100 native totals despite exact Python sums. Installed
set_popularities docs explicitly allow decimals, so whole-percent rounding is
unnecessary. Consequences: legal fractional shares remain; UI reads canonical
saved values; MAJ/ANS/KHO/PAR/SPT/CER repaired by numeric-span edits only. Engine
reload remains untested; see popularity_precision_repair/audit.json.

## 2026-11-25: Resolve two impossible island railway jumps

Decision: after explicit user request, remove only the level-3 19461-20841 and
20839-20841 links. Current bitmap gives 20841 no land neighbor and no continuous
land route exists; preserve geography and every other railway link/level rather
than invent a cross-water railway. Cached province_adjacencies.csv is stale for
these endpoints, so current bitmap/rules are authoritative. Consequences: map
validator now passes. Previous notes preserving these two jumps are superseded.
Recovery/verification: railway_jump_repair/README.md and audit.json.

## 2026-11-25: Names per entity family and camera-faithful export

Decision: independent session name choices for states/regions/VPs, initially
false/false/true, shared across each family's subcategories. Names are immutable
in saved overlay configs and independent of the global number switch. Hide only
VP names when requested, retaining value/dot controls. Draw optional equator
after compositing; export freshly rendered visible bounds without overscan/UI.
Rationale: user wants readable optional localized names and a faithful viewport
PNG. Consequences: no native map or identifier changes for display/export.

## 2026-11-25: Geographic hemisphere replaces manual controls

Decision: remove North/South selectors everywhere in Koppen painting/preset forms.
Always phase from exact area-weighted land centroid (sea area for sea-only) on the
main planet's bottom-aligned 2:1 projection, not the complete solar-system map.
At current 4096x3072, planet top=1024, bottom=3072, equator=2048. Source EU4
JUBLIO_SYSTEM_README.md:3-6 verifies original 4096x2048 extent and top extension.
Reject off-world auto latitude; keep native weather editing there.

Account for latitude starts enabled, and controls only cubic temperature-season
smoothing inside +/-10 degrees. Preserve annually invariant/even-harmonic terms,
Koppen class and chosen wet/dry structure; recalculate phase/freezing weather
weights. The 10-degree width is an editor approximation. NASA energy-budget
seasonality and NOAA ITCZ evidence justify reducing thermal contrast without
flattening rainfall or claiming a local climate simulation. Exact generated
profiles remain detectable after native Save/reload, without metadata.

Consequences: on explicit user request, re-evaluated 276 recognized main-planet
profiles and changed 29 weather blocks, including nine hemisphere corrections;
custom and off-world profiles preserved. Guarded backup/readback complete.
Sources, IDs, audit and limitations: map_labels_latitude_export/README.md.

## 2026-11-25: Literal-only native demographic colors and deterministic outputs

Decision: write only culture add_to_temp_variable RGB literals and species
set_temp_variable RGB literals; preserve arithmetic references and patch every
matching branch. Use nearest 0.001 fractions, which roundtrip all 256 channel
values. Restore culture 103 divisors, remove gray seed from averages, retain
explicit uncultured gray. Initialize species RGB/alpha: transparent unmatched
minority and opaque neutral unmatched majority. Keep selected Altarian hue.
Rationale: broad variable-name edits corrupted divisors and produced over-range
white; duplicate minority branches could override writes. Unset top-layer output
is unsafe but not yet proven to explain Altarian's white rendering. Consequences:
matching palette/math tests, source-backed repair and an explicit pending engine
check. No shader/art, IDs, assignments or colors redesigned.

## 2026-11-25: Culture group is optional

Decision: represent No group as None in the model and empty code in the picker.
No startup membership/trigger is generated for it; removing an existing group
removes those references. Changing group controls the generated full-description
group clause; leave authored full text intact for unchanged ungrouped cultures.
Rationale: valid existing cultures lack groups and the editor wrongly required
an integer group. Consequences: create/edit/reassign/ungroup survives native
Save/reload/Undo without invented group IDs or None references.

## 2026-11-25: Reusable historical Imperium elements, native state assignments

Decision: one optional Katzenartig Imperium element per state, independent of
owner. Stable numeric IDs (zero unassigned) are saved in the base history variable
lok_katzenartig_imperium_element. Native state-color branches are the definition
catalog; English localization owns each name and both manually authored texts.
Two scripted-localization dispatchers select text in the hovered state context,
following the existing [FROM.GetName] convention. Names/colors/text are shared
objects exposed alongside cultures/species; assigned states retain only the ID.

Rationale: historical organization is authored geography, not current politics.
Native files avoid parallel metadata and runtime world scans. Unique byte RGBs
use three-decimal native fractions; unassigned gray is reserved. Source edits
target direct undated history assignments, preserving dates/other fields. The
painter previews immediate and 650 ms delayed tooltips. Arbitrary game dynamic
functions remain literal in its plain-text preview; engine is authoritative.

Consequences: guarded Save writes definitions/localization/state pointers together;
editing a shared object updates all its states. No deletion or ID renumbering is
introduced. Initial elements/territory remain empty; Schutzone Pegasien/MCF was
an example rather than a historical assignment instruction. Game check pending;
tests/native Tk probe passed. See katzenartig_imperium/README.md for paths/audit.

## 2026-11-25: Conservative startup repairs and editor preflight

Decision: retain current borders and accepted neutral/friendly deployments;
relocate only the 64 logged enemy deployments. Choose owned capitals using
existing VP then population. Use basic infantry for the existing startup army
generator when its motorized/support technology requirements are unmet; grant
no new tech and keep division/battalion counts. Give the 21 overfilled states
53 explicit local shared slots rather than deleting factories or changing a
category globally. Reuse authored generic names and existing scientist art as
native default fallbacks instead of inventing national lore.

Canonical VP localisation remains in victory_points files; current Jublio
state/region names remain in the Jublio file. Preserve all shadowed authored
alternatives verbatim as comments and keep intentional replace-layer overrides.
Write 32-bit RGBA flags with unchanged RGB. Detect horizontal-wrap X crossings;
resolve the two observed junctions with two existing-color pixels.

Painter Save now rejects newly foreign capitals for active countries and new
cross-file localisation collisions, while retaining dormant capitals, grouped
edits/Undo, BOM/header safeguards and intentional replace-layer semantics.
Port only missing current-version GUI blocks and their sprite dependencies,
including the core.gfx circle sprite. No descriptor/replace_path changes.

Rationale: errors came from mismatched ownership, equipment availability,
incomplete inherited GUI contracts and missing fallbacks, not a need for new
territory or content. Consequences and evidence: error_log_repair_20261125/
README.md, verification.json and files.txt. The external Workshop warnings are
not mod-owned errors and are not repaired by modifying this repository.

## 2026-11-26: Generic portrait group identity and vacant templates

Decision: use existing LOK_portraits Species_<ID> and special section headers as
group IDs, preserving all reserved 0..100 slots and dynamically labeling numeric
IDs from species localization. Native country blocks are authoritative. A sparse,
draft-managed generic_portrait_groups.json retains pool templates for groups with
no country, avoiding fake tags or unknown native schema. Existing canonical
role/gender defaults are fixed independently of editable Species_0 pools/art.

Species creation allocates the same ID in the same grouped draft transaction.
Missing registrations beyond 100 reference verified existing placeholder files.
Imports create separate TGAs, large 156x210 and small 65x67 using the existing
Ministermaker routine; existing sprites are updated in place, new ones use a
dedicated generic upload GFX file. Never overwrite a shared placeholder texture.

Country Setup stores the selected group by moving that tag's native portrait
block into the chosen section, removing prior definitions across portrait files.
New-country UI suggests its national species until overridden. Existing choices
and external/native pools are preserved unless explicitly changed; None in the
model preserves them, empty string deliberately clears country-specific pools.
Pool membership edits target that role/gender in each country, retaining other
fields/comments. No runtime iteration, game localization or species/tag migration.

Coupled repair: native special groups used inverted sprite prefixes. Change only
the 1,120 bad references to the already registered names, with exact guarded
backup and existing large/small texture verification. Preserve inherited CRCRLF
bytes despite Git whitespace diagnostics. Native UI and tests passed; game
rendering remains untested. See generic_portrait_groups/README.md and audits.

## 2026-11-26: Engine modifier categories are tooltip groups, not scope gates

Decision: build the shared modifier catalog from complete installed engine
documentation, expanding each parameterized heading using its Modified types.
Keep exact case, isolate category metadata per section and union repeated
template entries. Retain vanilla/custom modifier-definition overlays, localized
labels with readable fallback, and display precision/Boolean type metadata.
Do not write redundant game definitions for built-in engine modifiers.

Remove the category=country whitelist from spirit selection and save validation.
The installed modifier-definition documentation explicitly describes category
filtering as tooltip behavior; actual vanilla country ideas use army-tagged
army_core_defence_factor. Exclude only synthetic military trait stat bonuses and
weights from the spirit chooser, maintaining their proper trait context. Allow
documented yes/no values; numeric values remain finite native game units.

Consequences: all 4,528 documented vanilla IDs and custom definitions are visible
to shared editors, including parameterized building/equipment/resource families.
Catalog presence does not prove a particular modifier has an effect in every
script context. Full coverage/native UI audit in vanilla_modifier_catalog/;
no live idea/trait or game definition was changed, and no engine test claimed.

## 2026-11-26: Native spirit bonus families and targeted leaf edits

Decision: expose research_bonus and equipment_bonus separately from ordinary
modifier fields, using actual technology_categories, active equipment IDs/type
tokens and equipment/module stat definitions. Respect same-file overrides, empty
mod files and replace_path when building catalogs. Do not offer MIO-only group
IDs as equipment targets without proof of support in this idea field.

Read all repeated base bonus blocks for the form. On Apply, patch only changed
scalar values across matching duplicates; removals delete only owned leaves.
Retain comments, unrelated/nested content and unchanged variables, leaving valid
empty containers when necessary. API None preserves a bonus family entirely.
Use native fractional game units with finite-number validation, no implicit
percentage conversion or invented research/equipment/stat IDs.

Instant is per equipment target: new targets default yes; existing yes/no/omitted
flags are preserved until edited. Native default/no applies on new equipment
variant creation, while yes applies immediately (installed effect docs).
Consequences: source-preserving national-spirit authoring with existing guarded
Apply/Cancel/Undo/Save semantics; no live data migration. Tests/native mapped UI
passed; in-game effects untested. See spirit_research_equipment_bonuses/README.md.

## 2026-11-26: Painter layout at final write boundaries and proven-output repair

Decision: format changed structured script containers centrally at Documents.save
and direct CLI generation boundaries. Never format between primitive span-based
patches: their parsed offsets still refer to earlier text. Inserting a missing
field uses real syntax depth even when the parent begins halfway along a line.
Complex objects/bodies expand; short native parameter blocks and lists can stay
inline. Unedited containers are excluded. Lexer tokens including comments must
remain byte-identical strings in the same order, with a successful parse.

Exclude line-oriented map records, CSV, JSON, Lua, localisation and binary assets.
Their formats use their own writers. Preserve BOM/encoding and newline family.
Do not globally reformat handwritten sources. Existing-output repair selects
scopes from hash-proven Save before/after records, then checks both exact tokens
and independent ordered structure and uses guarded backups. Missing provenance
is reported, never inferred. Existing malformed carriage returns outside selected
scopes remain. Full evidence: painter_script_formatting/README.md.

## 2026-11-27: EaW assets stay source-separated; imports and credits are atomic

Use relative-path external catalog IDs eaw:<path> for the user-supplied DDS/TGA
library, keeping duplicate basenames distinct. Apply copies only selected art
into gfx/interface/ideas/eaw/<content hash>/<original relative path>; preserve
original bytes/format/dimensions. Never replace a conflicting existing image.
The destination preserves source identity and origin without an extra metadata
catalog or a dependency on the library after Save.

Draw the user's sun in a separate UI preview margin. Badge pixels never enter
asset import or engine textures. Keep source filters as session view preferences.
Use normal grouped draft edits for the import, sprite/idea/localisation and
plain-text credit record. Apply records actual use; browsing or cancelling a
selection does not create false credits. Stage credits as encoded bytes because
they are prose, not Clausewitz script; retain human notes/BOM/newlines. Deduplicate
identical asset/use/destination records, retaining history of distinct uses.
The source library is scanned once per painter store/session; restart to discover
new source files. Full validation and engine limits: eaw_spirit_assets/README.md.

## 2026-11-27: Base-history cores/claims, explicit owner transfer and nominal capitals

Read immediate state-history add/remove core/claim operations in source order,
without applying dated history. Target edits clear only that tag's immediate
operations and insert the requested membership once; comments and dated blocks
remain. Default owner reassignment removes only the previous owner's core and
adds the new owner's, retaining third-party cores and all claims. The shared
Transfer Cores flag disables that behavior across all normal and raw ownership
editor paths. Explicit state core-list edits occur before transfer reconciliation
when both owner and memberships are edited together.

Same-owner assignment is a no-op, so broad owner strokes preserve deliberate
non-core ownership, including the four Katown exceptions.

The one-time audit only adds missing owner cores and preserves SIL-owned DMZ
states 34/36/44/45 exactly. It does not impose that exception on future deliberate
painting. Prove all other script tokens/comments/order unchanged and exactly one
owner membership added; use guarded backups. Do not remove competing cores to
satisfy an owner-core invariant.

Store selected country in immutable MapConfig for Cores/Claims so overlays and
exports retain the selected tag. Core green takes priority over claim yellow;
blue map-space stripes indicate ownership independently of either membership.
All registered tags are selectable, including those without states/history.

The user's explicit nominal-capital request replaces the older ownership guard.
Only newly edited capital IDs must exist; foreign nominal capitals are allowed
whether a country is landless or owns other states. Never move capitals or assign
territory implicitly. Engine handling remains untested. Proof: core_audit/README.md.

## 2026-11-27: Readable flat EaW paths and intentional own-icon imports

The user's explicit filename request supersedes the earlier hash/subpath policy.
Use gfx/interface/ideas/eaw/<source filename>, preserving image bytes. Reuse
identical art and use readable _2/_3 suffixes for different contents, never silently
overwriting other spirits' art. Keep catalog IDs source-relative; recover original
source paths from the existing per-texture/per-spirit EaW Credits records. This
retains attribution after reload and after removing the source library without
introducing another metadata file. Unknown source provenance is not fabricated.

Migration changes only active texture path literals and credit Mod texture lines;
original EaW source paths and human notes remain. Stage exact copies/references
before deleting old files with guarded rollback/backups. Remove only empty
superseded native directories. Historical backups remain unchanged.

Own images get a transparent 60x68 DDS canvas with aspect-preserving fitting and
readable custom/<filename> paths. Register reusable GFX_idea_lok_custom_icon_<stem>
Mod sprites; spirit aliases retain their existing naming convention. Deliberate
custom imports bypass generic minister filename/dimension heuristics. Group the
asset/registration/idea changes for Undo/Cancel/Save. No EaW attribution is assigned
to own-image imports. Known EaW library files selected through the file chooser
retain their EaW identity and use the corresponding source filter/credit path.
Proof and untested engine behavior: eaw_flat_paths/README.md.

## 2026-11-28: Moon map planning constraints (proposal pending review)

Audit space land from actual pixels plus definitions, not continent alone:
six space land IDs currently use continent 1. Keep all 419 land IDs and exclude
metal-divider land. The proposed 210/209 allocation is not yet user-approved.
Preserve existing moon IDs, colonial states and runtime classification/flags.
Recycled IDs must not implicitly import removed worlds' politics or population.

For a local rectangular globe, split disconnected longitude-seam fragments
into different province IDs and derive bypass pairs from matching edge rows.
Spherical nearest-site cells sampled to plate-carree provide the requested
polar distortion. Keep the whole map canvas and Flusion geometry unchanged.
Do not count native global wrapping as either moon's local wrapping.

Before a full export, verify a minimal engine bypass with acceptable movement
and a selectively hidden graphic. The suggested reserved-divider-patch shader
mask is unverified; do not present it as working. Do not globally suppress
Flusion strait lines. See `plans/muno-xenon-map/README.md` and `audit.json`.

Revision 2 follows the user's explicit correction: preserve MON's actual native
circle-and-three-sector raster structure (708 centre; 709/707/710 outer sectors),
not four Voronoi quarters. Jitter the other sites and warp the sphere query
domain at several scales to create more natural, wobbly shared borders. Keep
the special MON masks out of that warping and assert their exact resampling
and core-to-sector adjacency. These constraints are user-directed; production
export, bypass technique and overall layout remain proposals pending review.

Revision 3 follows the user's request to double the combined four-province MON
surface area and increase uneven/wriggly borders. Multiply revision 2's MON
linear scale by sqrt(2), retain the native masks, and measure both raster and
latitude-weighted sphere area against the reference. Do not double width and
height, which would quadruple area. Stronger site jitter/four distortion scales
vary the other borders; absorb tiny raster scraps before allocating the fixed
IDs and reject disconnected or sub-64-pixel provinces. Production map remains
unchanged; these are still proposal artifacts awaiting review.

## 2026-11-28: Approved moon export and engine-size constraints

The user approved revision 3 and specified the two external moon colour PNGs;
use those textures and reuse the native star/nebula artwork. Keep 419 space land
IDs and existing moon flags, colonial ownership and MON's enlarged native masks.
Reuse state IDs and neutral NPC setup; retire other worlds' starts and retain
only original nominal capitals plus zero research slots to satisfy engine history
registration. Existing localisation is retained; generic states use MUN/XEN keys.

The first engine run exposed map-bound constraints absent from the visual plan.
Use province boxes no wider than map width/8 and no taller than map height/8;
split polar cells and release the exact needed IDs via small NPC-cell merges.
Retile metal with existing IDs, permitting necessary old-divider edits while
preserving all Flusion pixels. Validate global-seam topology without assigning
one pixel to a province at the opposite edge. Preserve the native building-file
EOF convention and DDS one-mip metadata. Add bounding-box regression coverage.

Restore the repository's existing blank-Type / Through=-1 wrap format; explicit
land/-1 was not engine verified. Hide only the parked graphic patch, not all
straits. Static validation is not engine proof: after one user-reported crash,
the repaired build still requires a fresh launch and movement/rendering checks.
Do not claim the exact crash cause was isolated from several corrected errors.

## 2026-11-28: Orbital Logistics Capacity replaces the rocket space system

**Decision:** space operations run on OLC produced by slider shares of available civilian
factories (1 OLC each) and all military factories (0.5 each), drawn through a dynamic modifier
(`civilian_factory_use`, negative `military_factory_donations`). OLC no project can use is not
produced. Five priority weights split it; Space Centers (+15 throughput each) cap it. Surveys,
upkeep, colony decay, rockets and the whole space tech folder are gone; a lost colony race
loses all progress; colonising next to an own colony costs 33% less.
**Rationale:** user design (plans/olc-space-logistics.md, "User decisions").
**Consequence:** per-country colonisation data lives on states as `_@TAG` targeted variables.
Every effect expects ROOT to be the acting country. Tuning is in
common/script_constants/lok_olc_constants.txt. Countries with start-date colonies get the
programme and a Space Center at startup. `rocket_site` is no longer gated by any tech.

## 2026-11-28: OLC per week; no throughput cap for now

**Decision:** all OLC rates are per week (constants `days_per_week`, `min_weeks_*`). The
throughput cap and the Space Center building are removed for now.
**Rationale:** user request.
**Consequence:** OLC on offer equals the theoretical OLC; the only limit is project demand.
Costs were not rescaled, so projects complete about 4.3x faster than under monthly rates.

## 2026-11-29: OLC military factory draw is an output cut (overrides D1)

**Decision:** military factories drawn for OLC reduce military factory output
(`industrial_capacity_factory`) by exactly their share, instead of negative
`military_factory_donations`.
**Rationale:** negative donations are unsupported (in this mod positive donations add off-map
factories) and made the allocation fluctuate in play.
**Consequence:** the military factory count is untouched; the modifier tooltip shows a factory
output penalty rather than fewer military factories.

## 2026-11-30: Kusnurk nationalist path design choices

**Decision:** "Original Kusnurk states", "coreable states" (FSR/DOM cores plus the
Nekaston strategic region: 233 240 241 243 248 287 746) and the Vixenoid half of
Nekaston (1563 239 270 275 286 745) are fixed state lists in
KUS_nationalist_triggers.txt. Speak Estalai! uncores original states with
Chalsacian (20) or Sudherzlander (2) culture. "Prod" means the mod's state
productivity (`increase_state_productivity`). Etujoukko Step I sets the minority
species to Loxian (12). Step II costs 50 PP + 75k manpower (user listed only the
manpower). Focuses 15/16 are gated by event flags, not mutually_exclusive, so the
angry compact refusal can complete Estalai Rule Over the Channel.
**Rationale:** user plan and answers (2026-11-30); user asked for simple code with
one reusable decision per action, so values stay literal like the rest of KUS.txt.
**Consequence:** population moves change productivity through the mod's
population-linked productivity. States under 150k population are skipped by
Enshrine Jarvalin's Primacy.

## 2026-11-30: Focus Icon Generator lives in the painter, renderer without scipy

**Decision:** the generator is a painter workspace over `focus_icon_model.py`;
the renderer uses Pillow + numpy only; outputs are staged drafts written by Save;
flag templates are imported once into `flag_templates/` (PSD warp data reproduced).
Commented-out `add_core_of` lines are not cores.
**Rationale:** user plan (2026-11-30); keeps the painter's two dependencies and its
Undo/backup guarantees.
**Consequence:** `tools/generate_invasion_focus_icons.py` is a thin wrapper; tags whose
only "cores" were comments (IOS, NGE, NRW, PRO) no longer get shape icons.

## 2026-12-01: Kusnurk free market path design choices

**Decision:** focus 1 sets the `free_trade` trade law, focus 2 `lok_free_market_economy`;
both are locked by flags in the other laws' `available` (not via
LOK_has_special_economy_lock, which would make Free Market Economy "incompatible").
Wargoal justification is limited by `set_rule can_only_justify_war_on_threat_country`
plus +1000% justify time in SFTZ until Eradicate Red Meddling. Market Appeal decisions
live in one reusable category for both sides. Tussle tie goes to the target. Focus 13
checks communist/socialist/social democratic governments among `is_solakean_tag` and
SOB. `is_felinean_tag` (capital on the felinea continent) was added on request and is
not used yet. ROQ keeps its claims on 514/512/191; only the loc changed.
**Rationale:** user answers (2026-12-01).
**Consequence:** Promise Peace blocks raising conscription until the tussle ends;
the yearly advisor turnover removes every KUS political advisor role.


## 2026-12-01: CKG estates, parliamentary permission and royal cabinet

Earlier tuning below is superseded by the runtime follow-up decision at the end.

Decision: Mewtail is Crown land. Two starting families receive estates only at
coronation; every establishment grants at least two owned Crown states. The four
regional settlements offer a demanding estate versus an ordinary autonomy_puppet
subject. Demanding holdings expect initial land +3, min 6; 60% initial opinion,
double shortage decay. State Actions grants/reclaims use one command and a local
30-day flag; revocation costs 10 opinion points, not PP. Other-house dominance
uses the same >50%/>75% penalties as Crown dominance. Pure power refresh and weekly
opinion advancement are separate.

The 50% inclusive permission predicate extends existing diplomacy/law checks and
policy focuses without replacing their prior restrictions. Royal PM public IDs
become cabinet-only representatives in head_of_gov, preserving all six bonus sets
without taking existing generals/rulers out of other countries. Constitutional
turnover is a visible annual mission.

The experimental focus inlay reads the exact starting-owner unification set and
actual territorial requirements. Routes are visual; the user's explicit answer
forbids adding completion prerequisites. It uses native inlays instead of a global
focus GUI override. Map data and the 67 substantive focuses are preserved.
Rationale: user instructions/clarifications in this task. Consequences, exact paths,
tuning and untested engine behaviour: plans/tai-ckg-estates-implementation.md.


## 2026-12-01: CKG runtime follow-up supersedes initial estate tuning

User decisions: initial regional grant about one third of available owned Crown
states, minimum two. Ordinary ongoing demand is owned kingdom states/(N+1), rounded,
minimum two; demanding settlements multiply share by 1.5, Purrsen by 2 (+100%).
Revocation costs all established houses 5 opinion points; protect the final state
with a live ownership count. Puppet releases also leave established noble land.
Use one cached calculation for actual weekly opinion and concise reason tooltips.
Remove SELECTED and keep the managing-house readout.

User explicitly requested renaming the character ID to
TAI_Maximilian_von_Pawlissier and making him Pawlissier's head. Existing portrait
asset IDs/files stay stable. User then supplied Goridolf head Benoibot von Goridolf,
male Macaquian, blank art: TAI_Benoibot_von_Goridolf uses GFX_leader_unknown.

Observed engine failures require PM recruitment in country history, with chosen
PM flags and character hiring checks instead of invalid spirit queries. Focus
inlay art uses <=1024-axis tiles to avoid the logged texture-size limit while
retaining canvas scale and route alignment. These are source fixes, not a claim of
fresh engine validation. See plans/tai-ckg-estates-implementation.md for exact
files, checks, log evidence and remaining map/model/history/external errors.


## 2026-12-01: CKG count refresh, equal founding land and removal of inlay

Supersedes earlier founding grant / free revocation / inlay decisions. Explicit
user requests: split TAI's starting land equally between Pawlissier and Chameownix,
except Tailsbaden; charge 50 PP (correcting the immediately preceding 100 PP request)
for taking a noble state, retain the shared -5 opinion and last-state protections;
remove row gaps and remove the experimental focus background entirely. At current
history this is 6/6 states, capital 84 stays Crown land. Other houses retain one-third
regional grants and the previously agreed scaling demands.

New engine-log evidence exposed the shared temporary/regular noble_house_id loop
counter collision. Use separate bounded native for_loop_effect indices for tally,
drift and seats; a distinct weekly iterator and explicit state-ID copy for tally
writes. This prevents inherited temporaries from blocking regular counter advances.
No additional world pulse or ownership migration. Full source/validation report:
plans/ckg-counting-fix.md. Game confirmation remains pending.


## 2026-12-01: CKG agendas, actual PM characters and live substate colours

User confirmed counting works; preserve the unconditional tally-cache rebuild.
Use user-selected factory-weighted Crown power for Purrsen's strict 20%/40%
thresholds. Catburg's -2 burst applies only to grants to other houses, excluding
Crown returns (existing all-house tyranny remains separate). Weekly agendas add to
the existing weekly drift calculation; grant/research/monthly-farm bursts run only
at their respective callbacks. Monthly farms use per-state owner baselines and
owned-state scans to exclude occupied or acquired existing farms. No new world pulse.

Book icons and bullet-list rules use existing artwork; weekly hover reasons use
Agenda Fulfilled/Agenda Unfulfilled. Other houses retain a No agenda placeholder.
Pawlissier's farm criterion is kingdom-owned states, not only Pawlissier estate land.

User requires actual PM people, no copies. Transfer nationality, record High Command
location, add and activate the head_of_gov role on hire; remove only that role on
dismissal. Keep original leader/general roles and original CKG PM trait bonuses.
No runtime recruit_character or scripted-effect argument blocks; use six literal
native effects/triggers. Dynamic advisors omit history-only allowed blocks. Old
proxy history recruitment is removed; old saves have no migration.

Force-update LOK_substates_map_mode after State Actions and house establishment.
Source validation/model tests pass; fresh-game UI/engine checks remain pending.
Full implementation and limitations: plans/ckg-house-agendas.md.


## 2026-12-03: Classify localisation audit evidence by exposure mechanism

Use parsed script contexts and English mod/vanilla key indexes for raw-key audits.
Keep missing object labels/explicit text separate from optional descriptions,
hidden/debug references, engine-populated GUI templates, scripted sprite/data
returns, parameter substitutions and generated lookup branches. Definition absence
proves a source gap; runtime exposure additionally needs a reachable calling path.
Do not bulk-add thousands of generated keys, empty visible labels or invented lore.

The read-only tools/audit_bare_localisation.py writes evidence only when explicitly
passed --output-dir. Preserve existing loc_analyzer.py and diagnostic snapshots;
its broad extraction functions remain usable without calling its file-writing main.
Installed vanilla 1.20.1 is comparison evidence, not proof of supported 1.17 syntax
or fallback availability. Exact findings and repair acceptance checks are in
bare_localisation_audit_20261203/README.md. No gameplay identifiers were changed.

## 2026-12-24 - Focus tree storage

Keep focus data in native script and localisation files. Store pending AI instructions as phase-labelled focus comments. Resolve base coordinates before converting anchors, preferring nearest direct prerequisites by rendered distance then leftmost. Do not rewrite trees on browse.

## 2027-01-01 - Amphibious tanks

There is no standalone amphibious tank. Any light, medium or heavy tank becomes amphibious through the Amphibious Drive special project. Without No Step Back the project and the tank technologies grant hidden technologies, as for the walkers: whichever finishes last unlocks the battalion and its tank.
