# Space Centers and space equipment: plan

Status: **implemented 2027-01-01 (Claude), static checks only.** Replaces the factory sliders of
`olc-space-logistics.md` and the 2026-11-28 decision to have no Space Center.

Differences from the plan below:

- Unlocks: the hidden technology `lok_space_center_tech`, given by `lok_olc_init_country`, for the
  building and both equipments.
- Resources drawn are rounded up, so OLC is never free.
- Space states may hold centers, because MON and KTZ have their capital on Muno.
- AI tier one keeps one factory on buses and one on modules (2 in total, not 1). With one factory
  shared, either satellites or colonies would never advance.
- The satellite icon leaves out the dishes.
- User change, 2027-01-02: centers use **oil instead of rare earths**, modifiers and Reusable Rocketry
  included, because too much already used rare earths. A shortage scales the output by the **average**
  share of the three resources, shown as "% met" in the panel, not by the scarcest one.
- The map model is the Buran Energia launchpad, built by `agent_tools/build_space_center.py`.

## User's design

- No civilian or military factory allocation.
- Space Center building, **25,000 IC** ("quite a big project"). Only OLC in use is produced.
- Used OLC costs aluminium, rare earths and power, shown in the space national spirit.
- Satellites use blank satellites, 1 per OLC. Colonies and upgrades use colony equipment.
- Troop transport needs OLC only.
- **Reusable Rocketry halves aluminium and rare earth usage** and no longer raises OLC.
- **Percentage and flat modifiers** for Space Center aluminium, rare earth and power usage and for
  Space Center OLC production.
- **Panel**: satellite count above the constellations, module count above colonisation. Industrial
  Allocation shows centers, OLC they can provide, OLC provided and resources drawn.
- **50 OLC per center**. No icons for the separate satellite types.

## Numbers

In `common/script_constants/lok_olc_constants.txt`, except building and equipment costs.

| Value | Number | Source |
|---|---|---|
| Space Center cost | 25,000 IC, one slot, at most 3 per state | user (slot and cap proposed) |
| OLC per center per week | 50 | user |
| Usage of a center at full output | 10 aluminium, 10 rare earths, 10 power | proposed (2 per 10 OLC) |
| Satellite Bus | 4 IC, per factory 2 aluminium + 1 rare earths | proposed |
| Habitat Module | 6 IC, per factory 2 steel + 1 aluminium + 1 tungsten | proposed |
| Equipment per OLC | 1 | user |
| Transport per battalion | 5 OLC, as now | proposed |

Satellite, colony and upgrade OLC costs stay as they are.

- `BASE_FACTORY_SPEED` 4 a day gives 420 IC a week for 15 civilian factories: a center takes about 60
  weeks before construction bonuses.
- `BASE_FACTORY_SPEED_MIL` 3.5 a day at 75% efficiency gives about 18 IC a week per military factory. At
  50 OLC a center launches what about 11 factories on buses, or 17 on modules, can build. Equipment went from
  5 and 8 IC to 4 and 6 so that a center is not out of reach of a middling industry.
- Ten military factories make about 45 buses or 30 modules a week. First satellite tier: 6.5 weeks, the minimum.
  New colony: 33 weeks, or 22 next to an own colony.
- Transport: one center moves 10 battalions a week.
- One colony at full speed asks for 77 OLC a week, so a second center matters once projects run side by side.

## Modifiers

In `lok_olc_modifier_definitions.txt`, with localisation and a line each in `synchronized_dynamic_tokens.txt`.
All eight IDs are free.

| Name on screen | Flat | Percentage |
|---|---|---|
| Space Center OLC Production | `lok_olc_center_output` | `lok_olc_center_output_factor` |
| Space Center Aluminium Usage | `lok_olc_center_aluminium` | `lok_olc_center_aluminium_factor` |
| Space Center Rare Earth Usage | `lok_olc_center_chromium` | `lok_olc_center_chromium_factor` |
| Space Center Power Usage | `lok_olc_center_energy` | `lok_olc_center_energy_factor` |

- Flat values are per center. Value per center = (base + flat) x (1 + percentage), never below 0.
- Production modifiers are good when positive, usage modifiers good when negative (`color_type = bad`).
- `lok_olc_flat` stays: OLC without any center or usage, used first.
- Deleted: `lok_olc_per_civ`, `lok_olc_per_mil`, `lok_olc_from_civs_factor`, `lok_olc_from_mils_factor`,
  `lok_olc_factor` (replaced by the production percentage) and `lok_olc_factory_draw`.

| Source | Now | New |
|---|---|---|
| Reusable Rocketry | +0.25 per civ, +0.125 per mil | **-50% aluminium and rare earth usage** (user) |
| Atomic Rocketry | the same | +25% production (proposed) |
| AUR focus | +20% from military factories | +20% production (proposed) |
| `OST_Stron_trait` | +25% OLC | +25% production |

## Rules

- Centers count by controller and undamaged level, so bombing or losing one cuts OLC.
- OLC available = centers x production per center + `lok_olc_flat`.
- Resources drawn = usage per center x centers x (center OLC used / center OLC available), rounded.
- Shortage: center OLC is multiplied by the coverage of the scarcest resource. Coverage adds our own draw
  back to the surplus (`resource@X`) before comparing, otherwise it would swing weekly.
- Equipment is spent as progress is credited in `lok_olc_accrue`. The plan caps the satellite group and the
  colony group at their stock for the coming week, inside the existing priority loop. Fractions are kept in
  a reserve variable so only whole units leave the stockpile.
- Cost modifiers lower OLC and equipment together, since the ratio is 1 to 1.
- Losing a colony race returns half of the Habitat Modules spent. Cancelling returns nothing.

## Panel (`interface/LOK_ui_olc.gui`)

```
INDUSTRIAL ALLOCATION
[center] Space Centers 3    OLC Available 150    OLC Provided 74
Drawing: [aluminium] 15  [rare earths] 15  [power] 15          Limited by: Satellite Buses

[bus] 212 Satellite Buses                         -31 weekly
SATELLITE CONSTELLATIONS                                   Priority
Spy Constellation ...           (five rows, as now)

[module] 140 Habitat Modules                      -43 weekly
COLONIZATION                         UPGRADING COLONIES
```

- Industrial Allocation (y 80): header and two rows replace both sliders and the summary, about 80 px less.
  That makes room for the two stock strips, so the window stays 756 px tall and fits a 768 px screen.
- Stock strips: icon, stock, weekly use. Red when the stock is what limits the projects. They sit directly
  above `lok_olc_satellites_group` and `lok_olc_colonies_group`.
- "Limited by" names one cause: Space Centers, aluminium, rare earths, power, Satellite Buses, Habitat
  Modules, or projects.
- Tooltips: centers show production per center with its modifiers, each resource shows usage per center with
  its modifiers and what we have left, each strip shows which projects use the stock.
- Resource icons come from `GFX_lok_olc_resources_strip`, already in the panel.
- Project tooltips and progress rows say that they use buses or modules. Transport says OLC only.

## Art

- **Space Center icon: done** (`space_center()` in `building_icons.py`, frame 38 of the building strip). The
  building uses `icon_frame = 38`. On the map it reuses an existing building model.
- The five constellations get no icons of their own (user): factories only build Satellite Buses, and the
  Space Centers refit them.
- To make: equipment icons for the Satellite Bus and the Habitat Module, and small bus, module and center icons
  for text. Reuse existing sprites until the models are in.

Models, checked on 2027-01-01 with `model_scout.py`: CC Attribution, downloadable, no AI, game-rip or licence
warning in the tags or description. Seen as thumbnails only. Read each page before downloading. GLB files go
into `agent_tools/data`, with entries in `icon_models.py` and CREDITS.txt.

| Use | Model | Author | Faces | Comment |
|---|---|---|---|---|
| Satellite Bus | [SATRIA-1](https://sketchfab.com/3d-models/satria-1-satellite-indonesia-3d-model-db633e227294400cbc5a837c015cd989) | Astroregal | 18,379 | Leave out the dishes, keep the panels if the body alone is unclear |
| Habitat Module | [Habitat Lander Pod](https://sketchfab.com/3d-models/habitat-lander-pod-9a55af34f7654097bd72f0642d83ccce) | jmleach1987 | 43,404 | First choice, clear outline |
| Habitat Module, spare | [Zarya](https://sketchfab.com/3d-models/zarya-ee69f4a506cd4826a216017da6c9b7dd) | zdw930 | 23,478 | Station cylinder |

## Start and AI

- ROQ, GAL, KTN, MON and KTZ own colonies at the start. Each gets a center and 250 of each equipment. ROQ
  gets 500 of each, because it has 84 civilian but only 4 military factories.
- AI tiers (25 / 60 / 120 civs) stay. Targets by tier: 1 / 2 / 3 centers, 1 / 3 / 8 military factories on space
  equipment. Both stop when losing a war or when stock covers the running projects.

## Steps

1. Building: definition (`icon_frame = 38`), localisation, unlock with Orbital Rocketry, `space` state category.
2. Equipment: `satellite_bus_equipment`, `habitat_module_equipment`, icons, unlock.
3. Modifiers, constants and bonuses. Project, focus and trait tooltips.
4. `lok_olc_effects.txt`: center count, usage, shortage, stock caps, spending. Remove pools, sliders and draw.
5. Spirit: `country_resource_cost_*` lines in `lok_space_exploitation`, attached while OLC is used too.
6. Panel: layout, scripted GUI, scripted localisation, tooltips.
7. AI strategies and start setup.
8. Bus and module icons, once the user has downloaded the models or approved the downloads.
9. Extend `validate_olc_ai.py` and `validate_interceptor_constellation.py`, update
   `mechanics/space_logistics.md` and DECISIONS.md, run `check.py`.

## To verify in game first

- `country_resource_cost_energy`. The mod only uses `country_resource_cost_food`, and energy is the
  engine's special energy resource. Fallback: a negative `country_resource_energy`.
- Equipment and building unlocks when Orbital Rocketry is granted in country history. Fallback: a hidden
  technology granted beside it.
- Whether the AI builds equipment no division uses. Fallback: script gives the AI equipment and takes
  military factory output for it.
- Equipment category. Nuclear weapons use `infantry`, which the AI boosts and infantry bonuses affect.
  Prefer another category if the engine accepts one.

## Open, with the default used if the user does not object

1. Usage of 2 aluminium, 2 rare earths and 2 power per 10 OLC.
2. Names: Satellite Bus and Habitat Module.
3. A resource shortage cuts OLC.
4. Half the modules come back after a lost colony race.
5. Atomic Rocketry gives +25% production.
