# Aircraft paint and icons

Status 2026-12-28: approved and installed with agent_tools/install_aircraft.py, not yet seen in game. Tool: agent_tools/aircraft_paint.md.
Sheets in agent_tools/output/aircraft_paint: current_aircraft.png, proposal_planes_normal.png, proposal_planes_nuclear.png, proposal_helicopters.png.

User decisions: planes carry no national camouflage, helicopters do. Emblems are removed.
Normal planes are a grey between two-tone and slate on the map, and a lighter grey (`light`) in icons. Nuclear planes use the same models in blue-grey with a nuclear marking on the tail fin.
CAS icons are as wide as fighter icons. The blimp carrier components icon is drawn from its model (installed).

| Model | Used by | Emblems to remove |
| --- | --- | --- |
| F-16 | light airframes I to IV, carrier planes, nuclear fighters | roundels, WA 080, refuelling marks |
| A-10 | land-based CAS | ET, red checkers, roundels, red nose dot |
| F-15C | heavy fighters | texture is a photograph: roundels, refuelling marks |
| S-3 Viking (new) | naval bombers | NAVY, roundel, tail checkers, squadron code |
| B-1B | tactical bombers | EL, tail stripe, roundels, nose art |
| B-52 | strategic bombers, maritime patrol | LA, red tail tip, crests, roundel, USAF |
| AH-64 | attack helicopters | none |
| CH-47 (new) | transport helicopters and the helicopter support companies | none, orange door arrow |

The armoured blimp carrier stays as it is.

## Installed

- Scout planes fly the B-1B and transport planes the B-52. Tier 0 keeps the base game's propeller models, including the early bomber.
- Nuclear equipment (jet_*) uses the blue-grey models and icons.
- Every helicopter company uses the CH-47. AH-64 and CH-47 follow NATIONS in install_camo.py.
- fighter1 and fighter2 unlock scout planes, strategic_bomber1 unlocks transport planes. The scout technologies are gone.
- Super-heavy fighter technologies are shelved: no folder, allow = no, window parts commented out.
- The golden nuclear square reaches the strategic bombers.

## Later

- Nuclear CAS and naval bombers are painted, and wait for the air designer.
- The Saturation Platform and Transport Gunship have their own icon art, but the Saturation Platform flies as an AH-64.
