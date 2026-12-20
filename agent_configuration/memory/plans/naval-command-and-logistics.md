# Restoring naval command and logistics

Implemented 12 December 2026. **Both buildings require level 8 for new construction.** The proposed 4/5 thresholds are deferred. Pawmuda keeps its historical level 5 port and receives one unstaffed, DLC-gated HQ. Katlantropa Dam starts with a supply hub at its level 10 port. Verify the starting HQ is usable in the game before changing any port levels.

## Current implementation

- [Buildings](../../../common/buildings/00_buildings.txt) cost 8,000 for a supply hub and 10,000 plus 5,000 per controlled HQ. [Icon strip](../../../gfx/interface/buildings/building_icon_strip.dds) frames 36 and 37 are the installed game’s original supply and HQ artwork. The Naval Architect has both construction bonuses. Dam dismantling clears both buildings.
- [Fleet Auxiliaries and Fleet Replenishment](../../../common/special_projects/projects/lok_naval_logistics.txt) use their native expansion gates. The first requires Transport, the second Landing Craft. Both cost one naval breakthrough. [Fleet Tenders](../../../common/units/equipment/support_ships.txt) and [Repair Tenders](../../../common/units/equipment/repair_ships.txt) have fixed designs, no reactors, one unit of fuel use and zero dominance. The two prototype choices each offer three alternatives. Replenishment consumes convoys and its two technologies each reduce convoy cost by 10%.
- [Naval Support](../../../common/technologies/MTG_naval_Support.txt) shows both project rewards as locked technologies. Fleet Auxiliaries grants both first-tier tenders and branches to their upgrades. Fleet Replenishment leads to two logistics technologies. All three damage-control tiers descend from Naval Systems. [Navy](../../../common/technologies/naval.txt) grants the modern invasion increments in section 3. Other invasion modifiers from doctrines and species remain separate.
- The escort-carrier branch was removed. Its three spirit checks now use Broad Naval Support. Both support subdoctrines require the auxiliary project. No escort or submarine carrier has been added.
- [AI strategy](../../../common/ai_strategy/lok_naval_logistics.txt) gives the first HQ a port investment path for MER, SOB, ACR and NMI if an admiral is available and the navy is large enough. NAV can develop a forward hub in Bamsens Dock. FOD can rebuild the dam hub. Strike forces can request one tender of each type in their optimal composition. Neither is required to form the force. After Fleet Auxiliaries, the AI requests one dockyard per tender type while it has fewer than four auxiliaries, at least five dockyards and at least twenty screens.
- GAL’s 51 ships now operate from Bakecelona, province 1374. Air deployments are unchanged. IZW’s 13 ships and fleet file were removed. The landlocked country retains starting technology and standard ship designs. The [validator](../../../agent_tools/validate_naval_designer.py) checks home ownership and 1,537 ships across 40 orders of battle, including 57 reactor fits and 18 fixed starting ships.

The remaining design notes document the **pre-change** baseline and options. The decisions above supersede the alternatives below.

**Start with the coast.** Restore the native Naval Headquarters and Naval Supply Hub. Then reconnect support ships, damage control, replenishment and invasion planning. Keep escort carriers as a separate design decision. Preserve the [modular designer](navy-designer.md), its 28 combat hulls, the three fixed ships and the capital-only reactor rule.

## 1. Ports and headquarters

A supply hub gives a fleet another origin for operational range. An HQ gives nearby task forces the assigned admiral’s benefits and gives the admiral experience. Ordinary ports keep their existing role. These are separate from the existing naval research facility. See [Paradox’s naval feature diary](https://store.steampowered.com/news/posts/?appids=394360&enddate=1764770419&feed=steam_community_announcements), sections “Naval Supply Hub”, “Naval Headquarters” and “Support Ships”.

The installed game defines both buildings in `common/buildings/00_buildings.txt`, lines 357 and 377. The [mod’s same-name file](../../../common/buildings/00_buildings.txt) omits them. Its naval base costs 5,000 construction points plus 1,000 per existing level. Going from a level 5 port to level 8 costs 33,000 before paying for either new building. The construction requirement is a province check. Two level 4 ports in one state cannot substitute for a level 8 port.

**Static map audit.** I matched the province-level naval bases in [state history](../../../history/states/) to [coastal flags](../../../map/definition.csv), [province neighbours](../../province_adjacencies.csv) and the owners of the [41 starting naval orders of battle](../../../history/units/). This counts the owners who can build somewhere on day one, irrespective of their actual fleet location, before startup effects. Of 720 port entries, 307 have level zero and 413 are active.

| Minimum port level | Eligible provinces | Owners | Owners with a starting fleet | Ships those owners have |
|---|---:|---:|---:|---:|
| 8 | 5 | 3 | 1 | 30 |
| 6 | 15 | 6 | 2 | 54 |
| 5 | 28 | 12 | 6 | 481 |
| 4 | 53 | 18 | 8 | 558 |
| 3 | 106 | 31 | 15 | 882 |

At level 8, KTN has three eligible ports and LTR and FOD have one each. Only FOD has a starting fleet. [NAV](../../../history/units/NAV_1936_naval.txt) has 317 ships and tops out at level 5. [MER](../../../history/units/MER_1936_naval.txt) has 178 and tops out at 3. [ROQ](../../../history/units/ROQ_1936_naval.txt) has 66 and tops out at 2. Lowering the building prerequisites preserves the existing distribution of port supply throughput.

| Native building | Required port | Proposed construction cost | Access |
|---|---:|---:|---|
| Naval Supply Hub | 4 | 8,000 flat, down from 12,500 | Base game |
| Naval Headquarters | 5 | 10,000 plus 5,000 per controlled HQ, unchanged | No Compromise, No Surrender |

Retain the native one-per-province limit for each building, coastal placement, DMZ exclusion and infrastructure scaling. Allow both to coexist at an eligible base. Keep the native limit of three **staffed** HQs and two sea-region steps. The first and second adjacent steps receive 50% and 25% of HQ dominance respectively. The falloff applies to dominance. Do not apply a second scripted falloff to every admiral bonus. The installed `common/defines/00_defines.lua` lines 1559, 1560, 2253 and 2254 are the reference.

### Starting placements

| Proposal | Site | Reason |
|---|---|---|
| One unstaffed HQ, DLC only | [NAV, Pawmuda](../../../history/states/60-State_60.txt), province 12651, port 5 | Home base in the Outer Feline Sea. NAV has eight [navy leader definitions](<../../../common/characters/NAV - Navy Remnants.txt>). Leave the assignment to player or AI. |
| One forward supply hub | [FOD, Katlantropa Dam](<../../../history/states/1324-Katlantropa Dam.txt>), 10165, port 10 | Central Crabspian Sea, distinct from [FOD’s home port](../../../history/units/FOD_1936_naval.txt) at 4435 on the Upper Crabspian Sea. Use as the first range test. |
| Buildable, no free HQ | [SOB, Pawscow](../../../history/states/485-State_485.txt), 5077 and [NMI, Kobalt](../../../history/states/608-Kobalt.txt), 2943 | Both already have level 5 home ports. Giving free command buildings to every eligible power would heavily favour rich coasts. |
| First AI port investment | [MER, Rowninalesna](../../../history/states/1290-Rowninalesna.txt), 10768 | Improve from 3 to 4, then 5 if the fleet warrants an HQ. Keep the starting port economy intact. |

Do not place a free supply hub in a fleet’s only home port. Compare actual mission reach before finalising the FOD site. If it adds no meaningful coverage, leave it buildable. NAV already has the largest fleet. A stricter start would leave both buildings for players to construct.

### Two basing decisions

- [GAL, line 4](../../../history/units/GAL_1936_naval.txt) bases 51 ships at 10166 in [XIR’s Xeirko](../../../history/states/890-Xeirko.txt). Recommend moving the fleet base and task force location together to GAL’s [Bakecelona](../../../history/states/1184-Bakecelona.txt) port 1374 unless the foreign deployment is intentional. That moves the fleet from sea region 139 to 189. Review [the air deployment](../../../history/units/GAL_1936_air.txt) separately before changing the story.
- IZW’s former order of battle (line 4) bases 13 ships at 8352 in [PAR’s Paraneum](../../../history/states/975-Paraneum.txt). No sea neighbour was found for IZW’s five owned states. Recommend an explicit basing arrangement with PAR if this fleet is intentional. Verify that the game permits the arrangement as a home base and that losing access has a valid outcome. Otherwise put the ships under PAR. Avoid silently creating a new coastline or giving IZW a free hub.

These are initial ownership mismatches. They do not prove that the engine rejects the fleets.

### Integration work

- Add the two native building definitions with their exact flags, `naval_buildings_tag`, the level dependency and the HQ’s `naval_leader_module`. Restore the tag on ports and dockyards. Leave `naval_facility` and its fog-of-war workaround intact. Reuse the installed building roster, map icons and naval views. Check [construction](../../../interface/countryconstructionsview.gui) and [unit details](../../../interface/unitview.gui) for missing controls before overriding any further UI.
- [Food silo and hydroponics](../../../common/buildings/lok_buildings.txt) already occupy frames 28 and 29. Append the two existing vanilla frames to the mod’s 35-frame [building strip](../../../gfx/interface/buildings/building_icon_strip.dds) as 36 and 37. Update [the frame count](../../../interface/countrystateview.gfx) at line 169 and any other consumers. Check state, construction and map views. Replace the vanilla English level-8 wording with the actual requirements.
- Restore the existing [Naval Architect](../../../common/country_leader/LOK_generic_traits.txt) +10% construction bonuses at lines 24–25. Guard HQ effects and scripted grants for DLC availability. Check building cleanup wherever a port is removed, including [the existing cleanup effect](../../../common/scripted_effects/LOK_scripted_effects.txt) around line 3088.
- AI proposal for the first pass — one HQ after 20 surface ships and a spare admiral, a second only for a separate theatre. Prioritise supply hubs at forward ports outside current coverage. Use curated province targets where reach or staffing cannot be queried. The installed `common/ai_strategy/USA.txt`, line 2450, demonstrates province-specific building priorities. Avoid spending construction on an unusable HQ or delaying basic ship production.

## 2. Fleet support and naval research

[The project list](../../../common/special_projects/projects/lok_projects.txt) currently enables ballistic submarines, supercarriers and super-heavy battleships. The [old naval projects](../../../common/special_projects/projects/naval_projects.txt) are commented out. The mod replaces both special projects and technologies. Vanilla support and repair unit files can still load, but an inherited equipment definition alone does not give a country a production unlock.

### Fleet auxiliaries

With No Compromise, No Surrender, restore `sp_naval_support_ships` behind the existing `transport` technology. All 41 starting navy owners have it. Keep the installed project’s one naval breakthrough and six steel. Use the existing general support and repair mechanics. Reuse the native auxiliary types as fixed attachments outside the combat designer, conventional only. If every new ship must be modular, make that a separate scope decision before adding these four variants.

| Proposed name | Unlock | Dockyard IC | Support value | Range |
|---|---|---:|---:|---:|
| Fleet Tender I | Project | 500 | 100 general | 3,500 |
| Repair Tender I | Project | 500 | 100 repair | 3,500 |
| Fleet Tender II | Year 104 after project | 650 | 150 general | 5,000 |
| Repair Tender II | Year 104 after project | 650 | 150 repair | 5,000 |

Use the installed `common/units/equipment/support_ships.txt` and `repair_ships.txt` figures as the starting point. Keep both types at zero dominance. Verify that shorter auxiliary range does not unexpectedly strand reactor fleets. Check inherited foreign idea restrictions, model years, [equipment enums](../../../common/script_enums.txt) at lines 112 and 154, names and production categories. Restore only relevant prototype outcomes and their hidden technologies. An initial AI trial should target one of each for a substantial strike force, then compare actual support saturation and screen production. Keep them out of minimum compositions and small patrols.

### Naval Support tab

Use [the existing page](../../../interface/countrytechtreeview.gui) at line 2388 and [support research](../../../common/technologies/MTG_naval_Support.txt). Retain the Paluush restriction. Hide unavailable branches and prevent invisible prerequisites. Keep transport and all hull unlocks on Navy.

| Line | Year 100 | Year 104 | Year 108 |
|---|---|---|---|
| Damage control | Fire Teams | Hull Isolation | Auto Damage Control |
| Fleet auxiliaries | Project after Transport | Fleet Tender II and Repair Tender II, independent | — |
| Replenishment | — | Project after Landing Craft, then Fleet Logistics | Smart Resupply |

For damage control, use the three existing vanilla `damage_control_1..3` technologies. Start with −5% critical hit chance per tier and −5% critical damage effects on the last two tiers, pending stacking checks. Keep this line available without either expansion.

With Götterdämmerung, restore `sp_naval_underway_replenishment` and its native convoy-consuming rule. Gate it behind `landing_craft` in year 104 and one naval breakthrough for this mod. The installed template requires two breakthroughs and references doctrine IDs that should not be assumed valid here. Preserve the native 40% base range setting for the first test. Let upgrades reduce convoy cost by 10% each, with no additional range multipliers. Keep the existing six reactor modules unchanged until comparative range tests are available. The feature must still require convoys. A tender, a hub and a nuclear engine should never independently grant this rule.

Installed references are `common/special_projects/projects/naval_projects.txt` lines 3351 and 3607, `common/technologies/MTG_naval_Support.txt` lines 1185, 2253, 2334 and 2368, and `common/defines/00_defines.lua` line 1775.

## 3. Repair the existing connections

- **Doctrine rewards.** [Screen Support](../../../common/doctrines/subdoctrines/sea/navy_screen_doctrines.txt) at 277 and [Broad Naval Support](../../../common/doctrines/subdoctrines/sea/navy_carrier_doctrines.txt) at 171 have commented project checks. Require the support project for support-specific choices. Review the [capital repair reward](../../../common/doctrines/subdoctrines/sea/navy_capital_subdoctrines.txt) at 292 and preserve [naval spirit references](../../../common/ideas/navy_spirits.txt) at 299, 699 and 715. Keep existing AI priorities for patrols, escorts, mines, blockade and dominance.
- **Escort carrier choice.** The current escort branch at line 101 targets the entire carrier archetype, including a 10% cost cut. Recommend a dedicated modular Light Carrier with the native escort hull, the existing escort project behind `basic_carrier`, a Fleet drive, no reactor, 4 aircraft capacity units and a 4,500 IC complete target. Restrict its deck and class discounts to that hull. Test carrier classification, air wing handling, doctrine stacking and AI convoy duty. If deferred, keep the branch available as a carrier escort doctrine with escort mission bonuses and remove blanket hull discounts. Do not introduce an unavailable prerequisite.
- **Invasion planning.** [Transport research](../../../common/technologies/naval.txt) lines 888, 917 and 964 still uses legacy capacity gains of 10, 20 and 100. Floating harbours are already unlocked. [Special forces doctrine](../../../common/doctrines/subdoctrines/special_forces/special_forces_subdoctrines.txt) already uses modern plan and division modifiers. Compare the installed modular transport increments below. Test the old capacity check separately before retiring it. Keep existing amphibious combat effects and remove overlapping preparation modifiers only after checking the effective totals.
- **Existing mechanics to audit.** Automatic home-base selection, carrier stances, mission UI, blockades, dominance, mines and ship recovery need runtime checks. The mod already has [blockade and dominance objectives](../../../common/ai_navy/goals/goals_generic.txt). Do not build parallel scripted replacements. Leave submarine carriers, nuclear attack submarines and battlecruisers outside this proposal.

| Existing tech | Extra simultaneous plans | Extra divisions per plan | Preparation days |
|---|---:|---:|---:|
| Transport, 97 | +1 | +2 | −10 |
| Landing Craft, 104 | +3 | +4 | −10 |
| Advanced Landing Craft, 108 | +4 | +5 | −10 |

The installed base defines are one plan, four divisions and 60 days. With only these increments the end target is nine plans, 15 divisions per plan and 30 days. Treat this as a separate balance change. It may affect the campaign more than the two port buildings.

## 4. Original options and runtime checks

1. Confirm thresholds and placement. Recommend level 4 hubs and level 5 HQs with Pawmuda and Katlantropa as the only free sites.
2. Resolve the foreign home ports. Recommend domestic basing for GAL and documented access for IZW if feasible.
3. Approve fixed noncombat auxiliaries and decide whether to add the modular Light Carrier. Recommend both.
4. Decide whether to adopt the modular invasion limits now or compare the current caps first. Recommend a separate comparison before changing them.

For implementation, extend the [naval validator](../../../agent_tools/validate_naval_designer.py) to check buildings, province ownership and access exceptions, icon frame bounds, DLC paths, support project outputs, AI targets and doctrine prerequisites. Keep the original fleet counts unless a basing decision explicitly transfers ownership. Compare NAV, MER, FOD, GAL and IZW with the relevant expansions enabled and disabled separately. Verify HQ assignment and reassignment, range previews, damage and capture, port loss, support attachment, project rewards, AI construction and invasion limits. No in-game testing has been performed.
