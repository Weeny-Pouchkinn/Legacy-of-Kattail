# TAI: Tailsbaden

## Notes (hand-written)

Fixed-wing jets use Flanker v7 from install_aircraft.py.

TAI applies PURRSIA to FRA. Its names sort under P in national_attributes/LOK_countries_l_english.yml.

- Coronation initializes five fixed stances per house. The Army position (0,7)
  starts with CKG_military_reborn, then CKG_procurement_1 through _4. Each
  requires a majority to start, takes ten weeks and cannot be cancelled.
- Air (2,7) and Navy (4,7) each offer one doctrine and four commissions.
  Check fixed aircraft models and individual 75% ship lines in game, especially
  nuclear submarines before their special project. Naval bombers enter stock.
- The Zuspri Question (26,3) requires the nine starting IMF states. Check
  integration during negotiations and after refusal. Acceptance transfers
  only those nine states after ZUS joins the faction.
- CKG_army.1 chooses a procurement doctrine and grants Army XP only on completion.
  No doctrine switch or cost reduction. CKG_army.2 through .5 cover Mobile
  Warfare, Grand Battleplan, Superior Firepower and Mass Assault respectively.
  The selection event snapshots weights, members, quantities and equipment tiers.
  Four repeatable orders each have a separate research bonus name.
- Test after a fresh coronation. Compare an option with the active focus tooltip
  and eventual stockpile delta. Check NSB chassis variants, tech bonus uses,
  a majority lost during progress and save/load with an active order.

When the crowned kingdom collapses as a Uniter, its 8 most influential houses become countries, see common/scripted_effects/lok_noble_house_effects.md. After changing the name or colour of a house run agent_tools/generate_house_flags.py.

Mewry uses inline advisor callbacks scoped to TAI. Petition event names use plain house keys. Petition selection reads CKG_candidates and returns the temporary CKG_pick. Use parameterless calls only.

Each grant at or above demand permanently increases that demand by one. The Estates Petition the Crown repeats every 30 days. Debug dispatch respects pending audiences and cooldowns. Only Mewry has an affiliation at coronation. His Army Chief appointment grants Pawlissier +10% relative weight and five opinion points. Dismissal costs five after a one-hour eligibility check.

Investment focuses display each state’s effects directly. The entrustment line identifies the receiving house.

Elliaw Brawnner starts in Tailsbaden (84) under authoritarian democracy.
Her character token remains `TAI_Eliaw_Brawnner`. The nobles and the military
cliques are competing for control of the countryside.

- The State of Tailsbaden fires `TAI_opening.1` (WS, stability or PP only).
  Hear both delegations in either order. The Captain Steers Her Nation waits
  for both replies. In monarchist / militarist order (`TAI_opening.2` / `.3`),
  A/B opens A Return to the Old, B/A opens A Strongman and B/B opens Stay the
  Course. The latter two currently end there.
- Captain confirmation events .5/.6/.7 correspond to monarchists, militarists
  and neither. .5 marks the eight clique states and starts resistance. After
  A Return to the Old, a 30-day operation leads to .8 (clear) or .9 (back
  down and retry, or revolt). The lock lasts through the response.
- Take Down Militarists is parallel to Filtering the Heirs and required for
  the tree-changing coronation. A prior revolt bypasses it. Otherwise it
  resolves remaining cliques by war or awards 150 PP for peaceful success.
- A/A fires `TAI_opening.4` on Captain completion. Its sole response starts a
  three-way civil war. Elliaw keeps 84. Mewry (`TAI_Maximilian_von_Pawlissier`)
  takes 78, 1452, 1453, 69 and 536 for the Monarchist Front. The Purrgundian
  State takes all other owned states. Neither rebel inherits the hearings.
- A Return to the Old leads to `TAI_local_heir` (Purrgundian house) or
  `TAI_the_legitimate_heir` (Mewtail VI, great-grandson of Mewtail III).
  `CKG_pretree.2` sets `doing_cat_kingdom_path_mewtail` / `_local`. Titles,
  guard and monarchists lead to crowning Mewtail or a new dynasty.
- Only TAI can recover Mewtail. He starts recruited with no roles. Check
  CKG_pretree.34 at focus selection and .35 on the controller of Meo (29).
  War plus partial control unlocks the cheap rescue. Control by TAI bypasses
  the focus for free. Bypass and day 70 both promote him to absolutist party
  leader. Only coronation changes the ruling party.
- All civil-war unit transfers keep every commander in the sending country.
  Only Mewry explicitly changes nationality in the three-way split. Each
  splinter recruits three new generals. The two-way revolt leaves Mewry in TAI.
- Coronation initializes the Estates General, offers the constitution and loads
  CAT_KINGDOM_TREE. The 27 coordinates each show one stage. TAI begins integrated.
  Conquest takes 35 days, integration and investment each take 70 days.
  Conquest bypasses on full ownership or disappearance of a single-country target.
  The three composite SIL regions check ownership only. CKG_event.9 refreshes
  the stacked stage one game hour after normal completion only. Bypasses schedule no refresh.
  See events/CKG_integration.txt for the 25 regional choices and fixed grants.
  Potkin is on the map. WAC, SOB, NMI and ZUS are yellow peripheral outlines only.
  Conquests use control of bordering states. MEC uses 283, 577, 90, 584 or 1447.
  Coronation makes TAI a Uniter (lok_herzlands.22, without coring rights), claims the global Herzlands
  list and removes those entries from pending coring. Other coring projects survive.
- Tailsbaden (84) starts as Crownland. Pawlissier receives 535, 536 and 1453. Chameownix receives 78, 1452 and 1454.
  Other local states remain unallocated. Founders start at 50% opinion and later recruits at 65%. Integration offers the other houses once. Debug events use
  CKG_nobles.<house ID> for 101 through 132, except 104, 113 and 115. Summons cost 150 PP.
- Manage a delegation by decision, then transfer integrated land by state action.
  All grants core immediately. Crownland costs 50 PP. Claims double the recipient gain to two points and rival claimants lose one.
  Herzlandish Feudalism sets 40% expected private sector and penalizes non-core factories and manpower by 100%.
  Noble Estate scales factories, manpower and non-food resources with house approval. Authority starts at one. Absolute monarchy and exile add one each.
  Across all 29 houses the 282 states split evenly between zero, one and two claims.
  Console events CKG_event.901, CKG_event.902 and CKG_event.903 show integration, conquest and industry respectively. Repeat to clear the override.
  Investment pays each holder and entrusts noble land until reassigned.
- Starting a focus or changing laws requires more than half of total weight in support.
  A house above half the weight triggers the Overmighty spirit and costs each other
  house one opinion point weekly. Crownland is exempt.
- PP and stability use weighted approval. The chart rounds separately to 300 seats.
  Manage and seat tooltips share CKG_delegate_<ID>. The center shows CKG_support.
  The line below shows the dominant delegation or reports no majority.
  A hidden idea offsets the 50% coronation stability anchor and standard +2 PP.
  Estates General displays the full approval fraction and three times that in PP.
  After editing the master DDS, run python agent_tools/ckg_inlay.py --split-only to update
  the six game textures without rebuilding the art from province data.
  See common/scripted_effects/CKG_nobles_effects.md for the weekly update.

<!-- GENERATED BEGIN: agent_tools/country_overview.py, do not edit by hand -->

## Generated overview

- `CAT_KINGDOM_TREE` in `CAT_KINGDOM.txt` has selector tags TAI.
  - Loaded at `common/scripted_effects/lok_noble_house_effects.txt:363`
  - Loaded at `common/national_focus/TAI.txt:468`
- `generic_focus` in `generic.txt` has no literal selector tag.
  - Loaded at `events/TAI_opening_events.txt:159` inside create_dynamic_country
  - Loaded at `common/scripted_effects/TAI_resistance.txt:90`
- `TAI_TREE` in `TAI.txt` has selector tags TAI. Includes 18 TAI_ focuses.

Focus trees: `CAT_KINGDOM_TREE`, `TAI_TREE`, 113 focuses. Coordinates are absolute (relative chains resolved).

### Branches (root focus, size, x range, y range, gate shared by most of it)

| root | focuses | x | y | gate |
|---|---|---|---|---|
| `TAI_state_of_tailsbaden` | 18 | 8..14 | 0..9 | - |

Standalone focuses (no prerequisite, nothing follows): 95, e.g. `CKG_military_reborn`, `CKG_procurement_1`, `CKG_procurement_2`, `CKG_procurement_3`, `CKG_procurement_4`, `CKG_air_order_1`

### Country flags gating focuses (count, x range, where set)

- `TAI_declined_monarchists`: 3 focuses, x 12..14; set in events/TAI_opening_events.txt:57 (TAI_opening.2)
- `TAI_pledged_monarchists`: 3 focuses, x 8..12; set in events/TAI_opening_events.txt:43 (TAI_opening.2)
- `TAI_declined_militarists`: 3 focuses, x 10..12; set in events/TAI_opening_events.txt:94 (TAI_opening.3)
- `TAI_pledged_militarists`: 2 focuses, x 12..14; set in events/TAI_opening_events.txt:80 (TAI_opening.3)
- `TAI_crackdown_busy`: 1 focuses, x 8..8; set in common/decisions/TAI_resistance.txt:36
- `doing_cat_kingdom_path_local`: 1 focuses, x 9..9; set in events/CKG_events.txt:483 (CKG_pretree.2)
- `doing_cat_kingdom_path_mewtail`: 1 focuses, x 11..11; set in events/CKG_events.txt:478 (CKG_pretree.2)

### Files

- Content prefixes: `TAI_`, `CKG_`
- Focus trees: `common/national_focus/CAT_KINGDOM.txt`, `common/national_focus/TAI.txt`
- Events: `events/CKG_air.txt`, `events/CKG_army.txt`, `events/CKG_events.txt`, `events/CKG_integration.txt`, `events/CKG_navy.txt`, `events/CKG_nobles_events.txt`, `events/CKG_petitions.txt`, `events/CKG_zuspri.txt`, `events/TAI_opening_events.txt`
- Decisions: `common/decisions/CKG_decisions.txt`, `common/decisions/TAI_estates_decisions.txt`, `common/decisions/TAI_resistance.txt`
- Scripted effects: `common/scripted_effects/CKG_air.md`, `common/scripted_effects/CKG_air.txt`, `common/scripted_effects/CKG_army.md`, `common/scripted_effects/CKG_army.txt`, `common/scripted_effects/CKG_estates_effects.txt`, `common/scripted_effects/CKG_integration.txt`, `common/scripted_effects/CKG_navy.md`, `common/scripted_effects/CKG_navy.txt`, `common/scripted_effects/CKG_nobles_effects.md`, `common/scripted_effects/CKG_nobles_effects.txt`, `common/scripted_effects/CKG_petitions.txt`, `common/scripted_effects/CKG_zuspri.md`, `common/scripted_effects/CKG_zuspri.txt`, `common/scripted_effects/TAI_estates_scripted_effects.txt`, `common/scripted_effects/TAI_resistance.md`, `common/scripted_effects/TAI_resistance.txt`
- Scripted triggers: `common/scripted_triggers/CKG_air.txt`, `common/scripted_triggers/CKG_army.txt`, `common/scripted_triggers/CKG_estates_triggers.txt`, `common/scripted_triggers/CKG_navy.txt`, `common/scripted_triggers/CKG_nobles_triggers.txt`, `common/scripted_triggers/CKG_zuspri.txt`
- Dynamic modifiers: `common/dynamic_modifiers/CKG_dynamic_modifiers.txt`
- Ideas: `common/ideas/lok_CKG_ideas.txt`, `common/ideas/lok_CKG_nobles_ideas.txt`, `common/ideas/lok_TAI_ideas.txt`
- Characters: `common/characters/TAI.txt`
- Localisation: `localisation/english/countries/CKG_l_english.yml`, `localisation/english/countries/TAI_l_english.yml`
- History: `history/countries/TAI - Tailsbaden.txt`
- Event namespaces: `CKG_air` (4 events, CKG_air.txt), `CKG_army` (5 events, CKG_army.txt), `CKG_event` (13 events, CKG_events.txt), `CKG_demands` (26 events, CKG_events.txt), `CKG_pretree` (11 events, CKG_events.txt), `CKG_integration` (25 events, CKG_integration.txt), `CKG_navy` (4 events, CKG_navy.txt), `CKG_nobles` (30 events, CKG_nobles_events.txt), `CKG_petition` (6 events, CKG_petitions.txt), `CKG_zuspri` (1 events, CKG_zuspri.txt), `TAI_opening` (9 events, TAI_opening_events.txt)
- Decision categories (in lok_general_decision_categories.txt): `TAI_crackdown_cat`, `CKG_politics_cat`
- Validators: `agent_tools/validate_ckg.py`, `agent_tools/validate_herzlands.py`

<!-- GENERATED END -->
