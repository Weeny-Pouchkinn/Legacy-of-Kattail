# Legacy of Kattail · Naval designer

Implementation · 12 December 2026 · comparison baseline · `new-muno-xenon` at `82766a1e6`

**13 December update.** Naval Systems connects the component rows in [Naval Support](../../../common/technologies/MTG_naval_Support.txt). The year headings run from 100 through 112 AKA. Naval Reactors still requires the nuclear power plant technology as well. Fleet Auxiliaries and Fleet Replenishment appear as project awards before their researchable upgrades.

**One cruiser line. No battlecruisers.** All ordinary warships use modular designs. Ballistic Submarines I–II and the Ultra-Heavy Battlecarrier are fixed, nuclear ships with no selectable equipment. Retiring two models leaves **28 modular models and three fixed models** across the five ship equipment files. Keep the 95 existing module IDs and add six reactor modules for **101 selectable components**.

**Agreed balance.** Use current complete ship prices as the conventional benchmarks. Railgun Battleship III costs **14,000 IC**, replacing 6,000. Preserve both fixed classes' prices and capabilities. Cruisers are capitals. Later cruiser missiles use heavy attack. Keep Navy and Naval Support as separate pages.

**Implemented with option 8A.** Battleships and regular carriers share Heavy Engine and Heavy Core. The 47 old Nuclear Cruisers became Fleet Cruiser variants with three cruiser batteries and Cruiser Core I, for 18 heavy attack each. No special stat compensation was added. The numbers and line references in the original migration notes below describe the pre-change baseline unless explicitly marked as implemented.

**Where to maintain this.** [Starting variants](../../../common/scripted_effects/LOK_starting_ship_variants.txt) run after technology grants and before the naval order of battle. Starter defaults use basic systems so new hulls work without advanced support research. The conventional benchmarks below use period equipment, with the early attack submarine II hull retaining two first-generation tubes. [AI targets](../../../common/ai_equipment/generic_naval.txt) have conventional alternatives at every tier. A reactor target requires 12 screens, less than 60% fuel, at least 10 spare chromium and 5, 10 or 15 spare fissiles for the Cruiser, Heavy or Titan family. These are first-pass AI thresholds.

**Verification.** Run `python agent_tools/validate_naval_designer.py` from the repository root. This checks definitions, starting module access, ships and design arithmetic. It does not simulate game engine rounding, automatic template selection, naval XP, or the designer UI. The six [blueprint layouts](../../../interface/equipmentdesigner/ships/) and [icon aliases](../../../interface/lok_naval_designer.gfx) reuse existing artwork. The [English component names](../../../localisation/english/replace/lok_naval_designer_l_english.yml) are maintained separately from national ship names.

[Propulsion](#propulsion) · [Starting fleets](#starting-fleets) · [Research](#naval-support) · [Focus rewards](#focus-rewards) · [AI](#naval-ai) · [Doctrines](#doctrines) · [Component names](#component-names) · [Layouts](#hull-layouts) · [Checks](#implementation-and-checks)

## Propulsion

| Class | Conventional option | Nuclear option | Where to enforce it |
|---|---|---|---|
| Frigate | Light drive | — | Light hull |
| Destroyer | Fleet drive | — | Screen cruiser hull |
| Cruiser | Fleet drive | Cruiser Core | Capital cruiser hull only |
| Battleship and carrier | Heavy Engine | Heavy Core | Same two categories on both |
| Super-heavy battleship and supercarrier | Titan Engine | Titan Core | Super-heavy hull and explicit supercarrier model overrides |
| Attack submarine | Sub drive | — | Attack hull only |
| Ballistic submarine and Ultra-Heavy Battlecarrier | — | Built in | No slots, modules, upgrades or refit path |

Require exactly one drive on every modular ship. Restrict by hull and model, including flexible slots. A [carrier](../../../common/units/carrier.txt) uses the `carrier` unit type at lines 7–12. A check for `capital_ship` alone would miss it. The [two cruiser parents](../../../common/units/equipment/ship_hull_cruiser.txt) share a conventional drive family. Change only the second parent's type and production category at lines 53–61 to match the [capital cruiser unit](../../../common/units/heavy_cruiser.txt) at 7–8.

### Engine costs

Reuse `heavy_ship_engine_1..4` unchanged for Heavy Engines. Repurpose the old `carrier_ship_engine_1..4` IDs and their category as Titan Engines. Rename the category, short text, refit labels and cost modifiers together. Regular carriers lose access to that category. Keep the existing engine icons. [Current drives](../../../common/units/equipment/modules/00_ship_modules.txt), lines 1480–1810, provide the baseline.

| Conventional drive | IC modifier I / II / III / IV | Speed modifier I / II / III / IV | Added fuel I / II / III / IV |
|---|---|---|---|
| Fleet | 15 / 17.5 / 20 / 22.5% | 20 / 30 / 35 / 40% | 12 / 16 / 20 / 24 |
| Heavy Engine | 17.5 / 20 / 22.5 / 25% | 20 / 35 / 45 / 55% | 20 / 25 / 30 / 35 |
| Titan Engine | 20 / 22.5 / 25 / 27.5% | 30 / 40 / 50 / 60% | 35 / 45 / 55 / 65 |

| Nuclear module | Module ID | IC modifier | Fissiles | Chromium | Speed | Added range |
|---|---|---:|---:|---:|---:|---:|
| Cruiser Core I | `lok_cruiser_core_1` | +40% | 1 | 1 | +25% | 8,000 |
| Cruiser Core II | `lok_cruiser_core_2` | +50% | 1 | 2 | +40% | 14,000 |
| Heavy Core I | `lok_heavy_core_1` | +45% | 1 | 2 | +30% | 8,000 |
| Heavy Core II | `lok_heavy_core_2` | +55% | 2 | 2 | +50% | 14,000 |
| Titan Core I | `lok_titan_core_1` | +50% | 2 | 2 | +35% | 8,000 |
| Titan Core II | `lok_titan_core_2` | +60% | 3 | 2 | +55% | 14,000 |

All six cores replace the conventional engine, set fuel use to zero and charge the listed construction resources. No ongoing fissile upkeep, combat bonus or extra aircraft capacity. Use the module ID without its final numeric suffix as the category. Give the player a reason to keep the cheaper generation after researching II. Conventional Heavy IV and Titan IV each have a five percentage point speed advantage over the corresponding Core II. Titan pricing reflects both super classes' larger fuel savings.

For a change of power source, prefer new construction. If restrictions on refitting cannot be enforced, target conversion charges of 2,500 / 5,000 / 10,000 IC for Cruiser / Heavy / Titan plus the equipment difference. Price I → II upgrades at half that conversion charge plus the difference. Verify bidirectional pricing and prevent free removal through an empty intermediate design.

### Estimated complete prices

Implemented reference fits, with all additive costs applied before summing percentage modifiers. These are static estimates rounded to the closest IC. Conventional values show the target, with integer bare hulls producing less than 1 IC of rounding error. The super classes use Titan Engine I then III. Core comparisons replace only the engine.

| Design | Conventional target | Core I | Core II |
|---|---:|---:|---:|
| Kaisertech Cruiser | 4,800 | 5,760 | 6,144 |
| Cruiser I | 5,500 | 6,434 | 6,849 |
| Cruiser II | 6,400 | 7,314 | 7,771 |
| Cruiser III | 7,400 | 8,278 | 8,780 |
| Kaisertech Battleship | 12,000 | 14,539 | 15,462 |
| Railgun Battleship I | 12,000 | 14,265 | 15,170 |
| Railgun Battleship II | 13,000 | 15,128 | 16,074 |
| Railgun Battleship III | 14,000 | 15,966 | 16,948 |
| Kaisertech Carrier | 7,000 | 8,638 | 9,233 |
| Carrier I | 8,000 | 9,667 | 10,334 |
| Carrier II | 10,000 | 11,836 | 12,653 |
| Carrier III | 11,000 | 12,760 | 13,640 |
| Supercarrier I | 14,000 | 17,501 | 18,667 |
| Supercarrier II | 20,000 | 24,000 | 25,600 |
| Super-heavy I | 20,000 | 24,138 | 25,517 |
| Super-heavy II | 25,000 | 29,167 | 30,834 |

The three-battery Fleet Cruiser costs an estimated 6,735 IC, with 330 strength, 9 armour, 27.26 speed and 11,000 range. The price above for a Kaisertech Cruiser with Core I assumes two batteries.

[Standard cruisers](../../../common/units/equipment/ship_hull_cruiser.txt), lines 264–421, [battleships](../../../common/units/equipment/ship_hull_heavy.txt), lines 174–445, and [carriers](../../../common/units/equipment/ship_hull_carrier.txt), lines 68–295, supply the listed hull benchmarks except for the agreed 14,000 IC correction at line 343. Recalculate bare hull costs and speeds after moving regular carriers to Heavy Engines. Preserve Carrier I–III's 8,000 / 10,000 / 11,000 IC and speeds 30 / 30 / 32. Keep the final battleship's 80 armour under review when fitting armour modules. Do not silently reduce it.

### Fixed designs

| Equipment | Retain | Isolation from the designer |
|---|---|---|
| `ballistic_submarine_1..2` | 2,000 / 3,000 IC, 20,000 range, zero fuel, 1 / 2 fissiles and existing project access | Put both on `ship_hull_ballistic_submarine`. II incorrectly points at the attack parent at [line 287](../../../common/units/equipment/ship_hull_submarine.txt). Remove inherited slots at 253 and 289 and legacy upgrade choices at 224–229. Keep the [unit requirement](../../../common/units/submarine.txt) at 20–29 and existing class-based scripts. |
| `hyper_carrier_1` | 100,000 IC, 100 capacity, 20,000 range, zero fuel, one unit of fissiles and existing bespoke stats | Isolate this [carrier child](../../../common/units/equipment/ship_hull_carrier.txt), lines 296–342, from the parent's slots, defaults and upgrades. Preserve the [exclusive unlock](../../../common/technologies/LOK_misc_techs.txt), lines 30–45. No Heavy or Titan parts and no conversion to or from a regular carrier. |

Try an explicit slot opt-out and empty upgrade list, following the [existing aircraft precedent](../../../common/units/equipment/x_plane_airframes.txt) at 130–145 and 1148. If the target build still inherits carrier editing, isolate the fixed model behind a non-modular equipment definition while preserving carrier unit behaviour, air wings, named rewards and build access. A scripted named copy is allowed only if it cannot be edited by the player. Only these three models keep fixed production.

## Starting fleets

| Current entries | Count | Proposed fit |
|---|---:|---|
| Ordinary ships | 1,475 | Valid conventional starting variants |
| Former Nuclear Cruiser I | 47 | Capital cruiser with Cruiser Core I and three early cruiser batteries |
| Super-heavy battleships and supercarriers | 8 + 2 | Titan Core I |
| Ballistic submarines and KTS Douclaw | 17 + 1 | Unchanged fixed ships |

**Fleet total.** Preserve all 1,550 ships in the 41 [naval histories](../../../history/units/). There are 1,532 modular ships including 57 fitted with a core, plus 18 fixed nuclear ships. All 16 owners of the 57 fitted ships have a direct Naval Reactors grant. Preserve names, creators, fleet placement, pride and carrier wings. No original fleet entry specified `version_name`. Create legal variants before referring to them in fleet files.

**The 47 conversions.** Change 27 unit definitions from `battle_cruiser` to `heavy_cruiser`. The other 20 already use the correct unit with the wrong equipment, distributed across CAT 1, CLE 2, NAV 16 and SIL 1. Change equipment on all 47. Compare [ACR lines 10–11](../../../history/units/ACR_1936_naval.txt) and [NAV lines 34–50](../../../history/units/NAV_1936_naval.txt). Every affected owner has `early_heavy_cruiser`. Use `heavy_cruiser_1` with one player-accessible third battery slot in exchange for an AA or scout slot. No exclusive cruiser model, extra technology or hidden stat bonus.

**Balance consequence.** Three [early batteries](../../../common/units/equipment/modules/00_ship_modules.txt), lines 423–457, yield 18 heavy attack, against the ordinary cruiser's 12 and the [retired ship's 28](../../../common/units/equipment/ship_hull_heavy.txt) at lines 446–487. The chosen conversion loses 470 raw heavy attack across all 47 entries, including 160 in NAV. The third battery also modifies strength and speed. The loss was accepted under option 8A. Do not grant late technologies to compensate. Recheck that this fit is worth building without making ordinary cruisers redundant.

**Existing named variants.** Populate all nine empty definitions in [NAV](<../../../history/countries/NAV - Navy Remnants.txt>) lines 96–119, [ROQ](<../../../history/countries/ROQ - Roqualia.txt>) lines 7–15 and [SLR](<../../../history/countries/SLR - Solaria.txt>) lines 6–14. Grant the required starting parts before the variant is created. Keep these separate from KTS Douclaw, which stays fixed.

## Naval Support

Use [Navy](../../../common/technologies/naval.txt) for hulls, basic drives, transports and project-gated ship classes. Use **Naval Support** (`mtgnavalsupportfolder`) for systems and upgrades. Keep `mtgnavalfolder` hidden. Its [old hull tree](../../../common/technologies/MTG_naval.txt) references 28 equipment IDs absent from the five mod hull files. There is no separate static ship route.

The [current folders](../../../common/technology_tags/00_technology.txt), lines 190–201, disable both MTG pages. Both active naval pages should require `is_paluush_state = no`. The [tab layout](../../../interface/countrytechtreeview.gui), lines 4887–4968, puts Support and Air at x=467. Keep Navy at 378, Support at 467 and move Air, Electronics and Industry to 556, 645 and 734 respectively, including highlights. Keep the hidden BBA tab aligned with Air. Check for clipping. Reuse `GFX_naval_support_tab`.

### Proposed research layout

The [campaign](../../../common/defines/lok_defines.lua) spans 100–120. Treat inherited 1922 start dates on retained starter nodes as year 97. Use 100 / 104 / 108 for most upgrades. Keep equipment ordering separate from technology dates. Each cell below represents one proposed research bundle unless marked as an existing prerequisite. Leave empty cells empty. Use existing research IDs where possible.

| Support line | Starter | 100 | 104 | 108 |
|---|---|---|---|---|
| Surface batteries | All four basic batteries and first secondaries | Light and destroyer II, secondaries II | Light and destroyer III | Light and destroyer IV |
| Satlink cells | Shared starter above | Strike Cells | Smart Cells | Satlink Cells |
| Capital batteries | Shared starter above | Heavy Railgun | Twin Heavy Railgun | Triple Heavy Railgun |
| Air defence | Gun CIWS, DP I | Missile CIWS, DP II | Hybrid CIWS, DP III | Laser CIWS, DP IV and DP Twin Railguns |
| Fire control | Digital FCS | Linked FCS | Fusion FCS | Predictive FCS |
| Torpedoes | Both tube families I | Both II | Both III | Both IV |
| ASW | ASW Mortar and Hull Sonar | ASW Rockets | ASW Missiles and Towed Array | ASW Drones |
| Protection | Cruiser, light and heavy plating I | Cruiser II | Cruiser III and both capital II | Cruiser IV and both capital III |
| Reconnaissance | — | Scout Helo | Scout Drones | — |
| Mine warfare | — | Mine Rails and Sweep Drones | Mine Bay | — |
| Submarine endurance | — | Low-Profile Mast and Reserve Tanks | Stealth Mast | — |
| Titan propulsion | — | Engine I with first super hull | Engine II | Engine III, then IV in 112 |
| Nuclear propulsion | Naval Reactors in 98 | — | — | Advanced Naval Reactors |

- **Research cost.** Start at 1.0 for each ordinary upgrade bundle, including satlink cells and capital batteries since their split on 2027-01-01. Keep the existing 2.5 cost on Naval Reactors. Propose 2.5 for Advanced Naval Reactors. A navy can specialise in a line without researching every previous hull class. Review the [47 legacy support definitions](../../../common/technologies/MTG_naval_Support.txt) individually. Avoid duplicate transport research, redundant passive bonuses and stale AI references. Preserve any unrelated air mine unlocks when separating branches.
- **No dead-end hulls.** Grant the relevant starter bundles alongside each country's starting hull technologies and on first hull research for newcomers. Give ships a legal basic design using researched parts even when later components are missing. Grant higher starting research only for parts actually used by starting designs. List shared engine unlocks explicitly and avoid accidental second routes for unrelated upgrades.
- **Reactors.** [Naval Reactors](../../../common/technologies/electronic_mechanical_engineering.txt), lines 2441–2482, stays linked to electronics and its tank unlock. Show it on Naval Support as a shared technology and grant all three I cores. The proposed `lok_advanced_naval_reactors` requires it and grants all three II cores. No reactor unlocks a hull. There are 131 direct starting grants of Naval Reactors.
- **Conventional drives.** Either the matching carrier or battleship technology can unlock a shared Heavy Engine tier. An eligible super hull always grants Titan Engine I, including history grants that bypass a project. Require either super class before researching Titan Engine II–IV via `lok_titan_propulsion_2..4` at 1.0 cost each. Keep II–IV sequential. Do not grant the late engine automatically with Supercarrier II. Move all old carrier-engine unlocks off the normal carrier line. Count 20 conventional drives, four hull-specific components, four radar modules, 67 other support parts and six cores.
- **Other sources.** Keep radar I–IV on existing [electronics research](../../../common/technologies/electronic_mechanical_engineering.txt), lines 152–337, in 103/105/107/109. Use the carrier hull line for Hangar Bay and Armoured Deck. Keep Siege Railgun and Blast Plate on the super-heavy project path. Remove the early Siege Railgun reference at [line 565](../../../common/technologies/MTG_naval_Support.txt). The current 12 missing explicit module references are AA, radar and fire control. All three get deliberate unlocks.

## Focus rewards

| Source | Migration rule |
|---|---|
| [Generic focuses](../../../common/national_focus/generic.txt), 915–922 and 990–1000 | Replace `bc_tech` with `ca_tech` in `capital_ships_effort`, retaining one shared use with `bb_tech` and `cv_tech`. Keep `cruiser_effort` as its own existing bonus. Extend no grant to extra research uses. |
| [Prototype rewards](../../../common/special_projects/prototype_rewards/generic_naval_prototype_rewards.txt), 636–638, 678–680 and 720–722 | Change all three `bc_tech` entries to `ca_tech`. Preserve the existing module and battleship categories and one-use limits. Keep support technologies eligible for `ship_modules_tech` where appropriate. |
| [KUS equipment ideas](../../../common/ideas/lok_KUS_ideas.txt), 611–727 | Remove only the retired hull's −10%, −10% and −20% clauses at 624, 644 and 703. Keep Plan Colossus and Expand Naval Yards discounts on both battleship sizes. Squadron Flagships and Harpie already cover cruisers. Do not copy the retired discounts there. Correct the two broad [tooltips](../../../localisation/english/KUS_l_english.yml) at 186 and 195 to say battleships and super-heavies. Keep Fleet Colossus' [actual capital attack bonus](../../../common/national_focus/KUS.txt) at 2352–2356, including cruisers. |
| [KUS Pythagoras](../../../common/national_focus/KUS.txt), 1617–1653 | Replace the obsolete four upgrade fields with a complete named super-heavy fit using Titan Engine I. Preserve one order at 10% and five dockyards. The focus has no project gate. Preserve its one-off prototype before the project, without granting hull or module research globally. Check pre-project module access in the target build. |
| [KUS Gegenschlag](../../../common/national_focus/KUS.txt), 6562–6604 | Keep the fixed pre-project prototype, two separate 50% orders of five dockyards each and the `heavy_submarine_tech` bonus. Keep the existing submarine-specific bonus at 2633–2637 too. |
| [AUR](../../../common/national_focus/AUR.txt), 84–155 and 1087–1119 | Give Gilges, Koko, Seesteiner and Stammeow legal modular fits for the 10 + 10 + 5 + 1 ship reward. Keep the 95% battlecarrier order at ten dockyards fixed. Preserve the opposite cost incentives on [AUR dockyard ideas](../../../common/ideas/lok_AUR_ideas.txt) at 658–721. Check fixed carrier pricing separately. |
| [TAK](../../../common/national_focus/TAK.txt), 258–315 | Keep the battleship and super-heavy research bonuses and the project gate. Give the 95% order at ten dockyards a valid conventional Titan Engine I design. TAK lacks starting reactor research. |

**Correct a related category leak.** Both [supercarrier technologies](../../../common/technologies/naval.txt) currently use `shbb_tech` at 1241 and 1289. Use `cv_tech` and the carrier industrial organisation category. Keep `shbb_tech` for actual super-heavy battleships. Align the bespoke battlecarrier's tags with carriers and the ballistic models' industrial tags with submarines. Preserve all [project outputs](../../../common/special_projects/projects/lok_projects.txt), lines 71–148. In particular, the carrier project still grants both tiers. No ordinary research bonus overrides a project requirement.

## Naval AI

1. **Production priorities.** In [default strategy](../../../common/ai_strategy/default.txt), lines 172–194 and 221–318, consolidate the two legacy role blocks into one active modular block. Drop `naval_capital_bc` (−20). Retain `naval_cruiser_heavy` at +20, `naval_capital_bb` at −80 and `naval_carrier` at −70 for the first comparison. These are weights. Adding the removed negative weight to cruisers would cancel their priority. Preserve the 40 screen / 10 capital base unit weights and convoy and mine threat adjustments at 488–559.
2. **Task forces.** In the [fleet template](../../../common/ai_navy/fleet/generic_fleet_templates.txt), lines 1–12, replace two CA patrols plus one BC patrol with three CA patrols. Keep the existing optional CA patrol. Delete the duplicate BC template in [task forces](../../../common/ai_navy/taskforce/generic_taskforce_templates.txt), lines 54–100. The retained target is three cruisers and twelve frigates per patrol. Change the surface-raider minimum and optimum at 123–142 to one and two cruisers. Keep the separate strike-force composition intact.
3. **Design choices.** Rebuild the [commented naval design templates](../../../common/ai_equipment/generic_naval.txt) because the [descriptor](../../../descriptor.mod) replaces that directory. Supply affordable conventional designs, a cruiser with two batteries, a three-battery alternative, both sizes of battleship and carrier and specialist escorts. No BC role, obsolete carrier-only drive, design for either fixed class or unrestricted reactor fallback. Give conventional designs priority when resources or screens are short. Prefer cores for long-range fleets when fuel is scarce and the required construction resources are available. Never require reactor research to build an available capital hull.
4. **Research choices.** Replace the eleven stale hull-tech tests in [support research](../../../common/technologies/MTG_naval_Support.txt), lines 57–59, 108, 218, 316, 365, 452, 580, 621 and 657. Map vanilla light → frigate, cruiser → destroyer or cruiser as appropriate, heavy → battleship. Give Titan upgrades zero AI weight until a super hull is available. Prefer an affordable basic design before a more advanced drive.
5. **Doctrine and threat modifiers.** Preserve [doctrine AI](../../../common/ai_strategy/doctrines.txt) at 391–443, including the +5 capital, +200 submarine and +40 carrier adjustments for the three paths. Check the inherited grand doctrine IDs against the target installation. Verify the fixed ballistic class does not displace cheap attack submarines in AI production. Compare assembled patrols and actual dockyard queues after conversion.

## Doctrines

The [capital branches](../../../common/doctrines/subdoctrines/sea/navy_capital_subdoctrines.txt) have **15 direct unit blocks** for the retired class. [Screen doctrines](../../../common/doctrines/subdoctrines/sea/navy_screen_doctrines.txt) have one more. Transfer unique effects once. When a reward already covers both ships, keep one cruiser entry. Separate rewards may still stack as designed.

| Existing branch | Proposed result |
|---|---|
| Line of Battle, 41–66 | Apply −10% supply use to cruisers in Blue Water Logistics. Retain one +5 cruiser organisation reward in Modernized Line of Battle. |
| Battlecruiser Supremacy, 71–141 | Display **Cruiser Supremacy**. Keep the internal doctrine ID and sprite for compatibility with the four [naval spirit checks](../../../common/ideas/navy_spirits.txt) at 298, 531, 752 and 767. Preserve 100 XP and existing AI weight. Cruiser rewards in order give +10 organisation, +10% heavy and +5% light attack, +10% surface detection, +5% speed and +5 organisation. Keep battleship bonuses. |
| Armored Raiders, 165–203 | Transfer reconnaissance and officer training to cruisers. Capital Raiders gives cruisers one +5 organisation, +15% raiding coordination and +15% detection. |
| Naval Gunfire Support, 309–348 | Drop duplicate blocks. Retain the existing cruiser +15% AA and −10% visibility once each. |
| Battleship Anti-Air Screen, 376–419 | Transfer the three former BC effects to super-heavy battleships alongside regular battleships, keeping this branch distinct from Cruiser Supremacy. Keep the last hull-specific reward as written. |
| Jeune École, 389–395 | Move Autonomous Cruisers to `heavy_cruiser`. Keep its four +10% modifiers once each. Check the interaction with Cruiser Supremacy on fast cruisers. |

Keep the existing doctrine key `battlecruiser_supremacy` as an internal compatibility name only. Replace the visible title, description and any reward text referring to the removed class. Reuse `GFX_doctrine_battlecruiser_supremacy_medium`. For [seven support-tech effects](../../../common/technologies/MTG_naval_Support.txt) at 152, 261, 686, 727, 1350, 1394 and 1434, remove duplicate cruiser effects, direct heavy-shell effects toward both battleship sizes and recheck all passive fire-control bonuses against fitted modules. Do not enable old passive bonuses wholesale.

## Component names

All **95** existing module IDs, grouped by suffix. Read each row left to right in numeric order. The four columns suggest roughly the 2010s, 2020s, 2030s and 2040s–2050s. These are setting cues only. Shorter families have their own progression. The displayed generation of a part is independent of the hull's Roman numeral.

Use these labels in the designer, research unlocks, refit tooltips and design-cost modifiers. Retain national ship names and coordinate revisions of obsolete prose with the author. Keep existing icons, including the heavy battery, radar, aircraft facility and deck sprites. The names below describe game roles. No new combat simulation is proposed.

### Batteries and air defence

[Module definitions](../../../common/units/equipment/modules/00_ship_modules.txt) · lines 13–1073. DP means dual-purpose, VLS means vertical launch system and CIWS means close-in weapon system.

| Existing ID | First | Second | Third | Fourth |
|---|---|---|---|---|
| `ship_light_battery_1..4` | Deck Gun | Autocannon | Smart Gun | Light Railgun |
| `dp_light_battery_1..4` | DP Deck Gun | DP Autocannon | DP Smart Gun | DP Railgun |
| `ship_light_medium_battery_1..4` | Destroyer Guns | Twin Autoguns | Guided Guns | Twin Railguns |
| `dp_ship_medium_1` | DP Twin Railguns | — | — | — |
| `ship_medium_battery_1..4` | Cruiser Guns | Strike VLS | Smart VLS | Satlink VLS |
| `ship_heavy_battery_1..4` | Heavy Guns | Railgun I | Railgun II | Railgun III |
| `ship_super_heavy_battery_1` | Siege Railgun | — | — | — |
| `ship_secondaries_1..2` | Aux Guns | Aux Autoguns | — | — |
| `dp_ship_secondaries_1..4` | DP Aux Guns | DP Aux Autoguns | DP Smart Mounts | DP Rail Mounts |
| `ship_anti_air_1..4` | Gun CIWS | Missile CIWS | Hybrid CIWS | Laser CIWS |

Later cruiser batteries represent missiles through heavy attack, including the existing gun accuracy and piercing rules. The dual-purpose destroyer mount belongs with the screen batteries despite its internal name. The CIWS line adds air attack only, even when the name suggests a missile or laser system.

### Sensors, aviation and mission equipment

[Module definitions](../../../common/units/equipment/modules/00_ship_modules.txt) · lines 1074–1257 and 1822–2334. ASW means anti-submarine warfare and FCS means fire-control system. The fire-control series starts at zero.

| Existing ID | First | Second | Third | Fourth |
|---|---|---|---|---|
| `ship_fire_control_system_0..3` | Digital FCS | Linked FCS | Fusion FCS | Predictive FCS |
| `ship_radar_1..4` | Search Radar | Array Radar | AESA Radar | Photonic Radar |
| `ship_sonar_1..2` | Hull Sonar | Towed Array | — | — |
| `ship_torpedo_1..4` | Deck Tubes I | Deck Tubes II | Smart Tubes I | Smart Tubes II |
| `ship_torpedo_sub_1..4` | Sub Tubes I | Sub Tubes II | Heavy Tubes I | Heavy Tubes II |
| `ship_depth_charge_1..4` | ASW Mortar | ASW Rockets | ASW Missiles | ASW Drones |
| `ship_mine_layer_1` | Mine Rails | — | — | — |
| `ship_mine_layer_sub` | Mine Bay | — | — | — |
| `ship_mine_sweeper_1` | Sweep Drones | — | — | — |
| `ship_sub_snorkel_1..2` | Low-Profile Mast | Stealth Mast | — | — |
| `ship_airplane_launcher_1..2` | Scout Helo | Scout Drones | — | — |
| `ship_deck_space` | Hangar Bay | — | — | — |
| `ship_extra_fuel_tank` | Reserve Tanks | — | — | — |

Scout Helo and Scout Drones add detection. Hangar Bay adds carrier capacity. Neither scout module creates an air wing. Satlink and drone labels assume no extra orbital or aircraft resource checks.

### Propulsion and protection

[Module definitions](../../../common/units/equipment/modules/00_ship_modules.txt) · lines 1258–1821 and 2335–end. Engine categories stay distinct in the picker. Electric drives still consume fuel.

| Existing ID | First | Second | Third | Fourth |
|---|---|---|---|---|
| `light_ship_engine_1..4` | Light Diesel | Light Turbine | Light Hybrid | Light Electric |
| `cruiser_ship_engine_1..4` | Fleet Diesel | Fleet Turbine | Fleet Hybrid | Fleet Electric |
| `heavy_ship_engine_1..4` | Heavy Engine I | Heavy Engine II | Heavy Engine III | Heavy Engine IV |
| `carrier_ship_engine_1..4` | Titan Engine I | Titan Engine II | Titan Engine III | Titan Engine IV |
| `sub_ship_engine_1..4` | Diesel-Electric | Fuel Cell | Hybrid Drive | Pump-Jet |
| `ship_armor_cruiser_1..4` | Spall Liner | Alloy Belt | Composite Belt | Ceramic Belt |
| `lok_light_plating_1..3` | Light Plating | Light Composite | Light Laminate | — |
| `ship_armor_bb_1..3` | Heavy Plating | Heavy Composite | Heavy Laminate | — |
| `ship_armor_shbb` | Blast Plate | — | — | — |
| `ship_armor_carrier_deck` | Armoured Deck | — | — | — |

**Slot labels** — Main Battery, Secondaries, Air Defence, Torpedoes, Hangar, Fire Control, Sensors, Drive, Armour. Use Bow, Midships and Stern for flexible positions. Use the propulsion-neutral versions of the existing [class names](../../../localisation/english/replace/lok_equip_naval_l_english.yml) at lines 4–26 and 30–117. The first heavy battery belongs to the Kaisertech ship. Railgun I arrives with the first postwar battleship.

## Hull layouts

Before migration the five hull files contain **nine archetypes and 33 models**. None defines a slot block or default fit. Some children already say `module_slots = inherit`. Give the parent real slots and use the [equipment schema](../../../common/units/equipment/_documentation.info), lines 41–107, to specify inheritance, limits and defaults. Keep the surviving IDs. Exclude all three fixed models from slot inheritance.

Start with these six families, four generations each. Restrict each gunship’s mandatory main slot to batteries compatible with its class. Other than that, the table lists suggested standard fits and the number of flexible slots to try first. A player can remove optional equipment to cut costs.

| Player class | Equipment ID | Standard fit and tradeoff |
|---|---|---|
| [Frigate](../../../common/units/equipment/ship_hull_light.txt) | `destroyer_1..4` | Light drive and one light or DP battery required. AA, fire control, sensors and torpedoes have dedicated positions. Two flexible positions take ASW, mines, AA or extra torpedoes. Allow mine gear in the torpedo position too. |
| [Destroyer](../../../common/units/equipment/ship_hull_cruiser.txt) | `light_cruiser_1..4` | Fleet drive and one destroyer battery required. A second battery, AA, torpedoes and scout facilities compete for three flexible positions. Allow light cruiser armour and sonar. Keep capital batteries out. |
| [Cruiser](../../../common/units/equipment/ship_hull_cruiser.txt) | `heavy_cruiser_1..4` | Fleet drive or Cruiser Core and one cruiser battery required. Default to two cruiser batteries plus secondaries. Allow one further cruiser battery instead of AA or scouting, capped at three main batteries overall. Restrict cruiser armour to one scheme. |
| [Battleship](../../../common/units/equipment/ship_hull_heavy.txt) | `battleship_1..4` | Heavy Engine or Heavy Core and one heavy battery required. Default to two main batteries. Give the player a light or heavy armour choice and three flexible positions for secondaries, AA or scouting. Reserve Siege Railgun and Blast Plate for super-heavies. |
| [Carrier](../../../common/units/equipment/ship_hull_carrier.txt) | `carrier_1..4` | Heavy Engine or Heavy Core required. Most flight capacity comes from the hull. Two positions compete for extra hangars, deck protection or AA. Keep one hangar in the standard fit and cap deck armour at one. |
| [Super-heavy battleship](../../../common/units/equipment/ship_hull_heavy.txt) | `SH_battleship_1..2` | Titan Engine or Titan Core. Two Siege Railguns give 54 heavy attack. Require Blast Plate, retain remaining hull protection for armour 102 / 200 and allow AA, secondary and scout refits. Target conventional range 4,000 / 6,000 and fuel 120 / 140. |
| [Supercarrier](../../../common/units/equipment/ship_hull_carrier.txt) | `super_carrier_1..2` | Titan Engine or Titan Core. Base capacity 18 / 38 plus one replaceable Hangar Bay for 20 / 40. A second competes with protection. Target conventional range 5,000 / 6,000 and fuel 130 / 160. |
| [Attack submarine](../../../common/units/equipment/ship_hull_submarine.txt) | `submarine_1..4` | Sub drive and one sub tube module required. Two flexible positions take more tubes, a mast, mine bay or reserve tanks. Limit tube modules to two in total. |

Keep dedicated sensor positions on modular surface hulls. Use the capital production category for cruisers. All seven heavy armour schemes share one category, so exclude Blast Plate by module ID on ordinary ships. Cap radar, sonar, fire control and propulsion at one each. Reuse existing ship blueprint sprites. The installed light, submarine and carrier GUI names match. Bind both cruiser hulls and the two surviving battleship hulls explicitly. Check child overrides on the shared carrier parent. Check slot names against each blueprint and verify that the [replaced graphics database](../../../descriptor.mod), line 59, still leaves a usable ship image.

Remove zero fuel, 20,000 range and propulsion fissile costs from both modular super classes before fitting engines. Rebase their bare stats to reach the listed complete-fit targets. Leave fixed ship statistics unchanged. The [first attack submarine](../../../common/units/equipment/ship_hull_submarine.txt) uses 1 fuel at line 92 but its [first drive](../../../common/units/equipment/modules/00_ship_modules.txt) adds 7 at 1375. I propose drive fuel of 1 / 1 / 2 / 2 on conventional attack boats only.

### Three numerical checks before rollout

| Benchmark | What the existing modules reproduce | Action |
|---|---|---|
| [Frigate I](../../../common/units/equipment/ship_hull_light.txt), lines 93–135 | Autocannon gives 1.5 light attack, Deck Tubes II give 24 torpedo attack, Missile CIWS gives 3.5 AA and ASW Rockets give 12 sub attack. The hull's existing 1 gives **13**. | Prototype this first with Light Turbine and Digital FCS. Remove the corresponding baked-in stats. Reconcile detection, fuel, speed 30, range 1,800 and cost 1,100 IC separately. Those five modules cost 530 IC before the hull and percentage modifiers. The [drive](../../../common/units/equipment/modules/00_ship_modules.txt) at 1282–1300 alone adds 8 fuel and 15% cost. |
| [Cruiser](../../../common/units/equipment/ship_hull_cruiser.txt), lines 264–421, and [Battleship](../../../common/units/equipment/ship_hull_heavy.txt), lines 174–351 | Two matching cruiser batteries give **12, 16, 20, 24** heavy attack. Two matching battleship batteries give **28, 36, 44, 52**. Both match all four current generations. | Make the second battery a real choice. Do not retain the old heavy attack on the bare hull. Check strength multipliers, averaged piercing and conversion costs separately. |
| [Carrier III](../../../common/units/equipment/ship_hull_carrier.txt), lines 185–220 | A [Hangar Bay](../../../common/units/equipment/modules/00_ship_modules.txt), lines 2256–2280, adds 2 capacity for 1,500 IC and 500 crew. Eight would cost **12,000 IC** before a hull, above the entire current ship's **11,000 IC**. | Give the four hulls base capacities **6, 8, 12, 14**. One standard bay restores **8, 10, 14, 16**. A second buys two extra points at the expense of protection. Treat these as game capacity units. |

## Implementation and checks

1. **Remove every playable route.** Retire `battle_cruiser`, `battle_cruiser_hull`, `battle_cruiser_1..2`, `early_battlecruiser`, `basic_battlecruiser` and `bc_tech`. Keep a blank same-name [unit override](../../../common/units/battlecruiser.txt) so deleting the mod file cannot expose the installed vanilla file. Remove the [heavy equipment blocks](../../../common/units/equipment/ship_hull_heavy.txt) at 117–173 and 446–539, [research paths and nodes](../../../common/technologies/naval.txt) at 405, 501, 543–631 and 727, [category](../../../common/technology_tags/00_technology.txt) at 48 and remaining [old tree](../../../common/technologies/MTG_naval.txt) tags. Use the three `lok_light_plating_*` modules as lighter battleship armour. They have no unit dependency.
2. **Update all consumers.** Remove 134 [country grants](../../../history/countries/) without adding research. Those same files already grant `early_heavy_cruiser`. Remove the [debug resets](../../../events/lok_debug_events.txt) at 230–231, the BC [ship transfer branch](../../../common/scripted_effects/LOK_scripted_effects.txt) at 1181–1182 and the obsolete [fjord modifier](../../../common/terrain/00_terrain.txt) at 218–225. There is already one cruiser transfer branch. A duplicate would bias the draw. Review [script enums](../../../common/script_enums.txt), [unit names](../../../common/units/names/00_names.txt) and [ship names](../../../common/units/names_ships/katzen_ship_name.txt). Regenerate tool-owned lists at their source where applicable.
3. **Repair the interface.** Remove the [research subtitle and grid](../../../interface/countrytechtreeview.gui) at 2012–2024 and 2136–2142. Close the gap and check both Navy pages. Align [unit names](../../../localisation/english/replace/lok_equipment_l_english.yml) at 509–524, [hull names](../../../localisation/english/replace/lok_equip_naval_l_english.yml) at 10–26 and 81–86, [research labels](../../../localisation/english/replace/lok_research_l_english.yml) and [project labels](../../../localisation/english/replace/LOK_special_projects_l_english.yml) at 99–100 and 150–154. Drop nuclear wording for supercarriers only. Keep the nuclear ballistic labels. Preserve human-authored ship and country names.
4. **Prototype the difficult cases first.** Prove that a carrier accepts only Heavy drives, its supercarrier child only Titan drives and its battlecarrier child no modules at all. Verify the two fixed submarine tiers, their project and the pre-project named reward. Check that regular carriers cannot refit into a supercarrier without its project. Then convert the remaining hulls, research, starting fleets, rewards and AI together.
5. **Static acceptance.** Count 28 modular and three fixed models. Check all 101 modules against slot restrictions, unlocks, refit paths, costs, defaults and GUI labels. Check every starting design and queue, 1,550 ships, 47 conversions and zero playable BC references. Exempt the retained doctrine key, sprites, legacy armour IDs and historical text from an automated removal scan. Run repository checks, update affected country overviews and review the diff.
6. **In-game checks for Elowiny.** Verify no BC production or research, no editor or legacy upgrades on either fixed class, correct carrier and supercarrier propulsion, no fuel on nuclear designs, proper conventional baselines, doctrine bonuses counted once, viable AI fleets, project access and all named focus rewards. Verify Paluush restrictions and fleet strength in NAV, SLR and SOB. Rebalance only after comparing their migrated designs.

The [descriptor](../../../descriptor.mod) remains unchanged. Its declared 1.17 target and the installed 1.20.2.0 reference differ. Child opt-outs, refit restrictions and AI choices need runtime verification.
