# Naval models

Installed on 28 December 2026 with agent_tools/install_ships.py. Not seen in game. All picks are listed as CC Attribution on Sketchfab.

One hull covers all four battleship tiers, with no separate Kaisertech model (user decision). Previews are proposal_ships.png, proposal_fleet.png and proposal_icons.png in agent_tools/output/naval_models, made by agent_tools/ship_models.py.

| Class | Pick | Note |
| --- | --- | --- |
| Battleship, all tiers (battleship_1 to 4) | [U.S.S. Missouri FBX](https://sketchfab.com/3d-models/uss-missouri-fbx-cb0bbf441e8346f38ec196e6c84add2c) by Planetrix23, 69,464 faces | Modernised Iowa with railgun turrets |
| Super-Heavy Railgun Battleship I, II | [USS New Hampshire 2041 Modernization Package](https://sketchfab.com/3d-models/uss-new-hampshire-2041-modernization-package-ae4896012d7946b1b68b39bb710c07b0) by Planetrix23, 111,168 faces | 83,000 ton stealth battleship |
| Supercarrier I, II | [Project 23000 Shtorm Aircraft Carrier](https://sketchfab.com/3d-models/project-23000-shtorm-aircraft-carrier-265c993b80bb47bf92057ddd08053333) by Uxxman, 4,853 faces | Two islands. Same author as the installed Ford |
| Ultra-Heavy Battlecarrier (hyper_carrier_1) | [USS George Washington CVGN-90](https://sketchfab.com/3d-models/uss-george-washington-cvgn-90-ce47ed1708f24530948d058bb3eb7820) by Planetrix23, 233,490 faces | Battleship and carrier hybrid. Only a small preview seen |
| Nuclear Ballistic Submarine I, II | [Submarine TK-17 Arhangelsk](https://sketchfab.com/3d-models/submarine-tk-17-arhangelsk-49662f50729245cf8855e5bdee906924) by vodiva83, 21,582 faces | Typhoon, much wider than the Virginia |

All ten classes get new icons with one shared border. Capital ships keep the base game's blue mark, which the installed carrier and cruiser icons had lost (user decision).

Alternatives

- battleships: [USS Massachusetts "Silent Hunter" Refit Package](https://sketchfab.com/3d-models/uss-massachusetts-silent-hunter-refit-package-3bde619744974dd195bbb93085b613d9) by Planetrix23, 36,062 faces
- super-heavy: [USS Theodore Roosevelt BBNG-67](https://sketchfab.com/3d-models/uss-theodore-roosevelt-bbng-67-d67e719cba6349fe82bf37061325aee8) by Planetrix23, 1,259,918 faces
- ballistic submarine: [Ohio Class Submarine SSBN](https://sketchfab.com/3d-models/ohio-class-submarine-ssbn-c9adff3a72d7462f8f82a35459a582d2) by waelXcm, 14,244 faces
- ballistic submarine: [Typhoon-class submarines](https://sketchfab.com/3d-models/typhoon-class-submarines-13ba69c1bf8a48dd83ce7ae6bf545762) by shivrajprajapat878, 12,708 faces

Rejected

- MirzaArrafiERV_45: the Type 004 page advertises the Modern Warships game, so the model may come from it.
- lxyun_2: about 100 separate materials per ship and possible game parts. Origin unconfirmed.
- Armada Class by ObsidianFrames: non-commercial licence.

Findings before the install

- SH_battleship and ballistic_submarine sprites have no matching entity in the mod or the base game. Starting fleets hold 8 and 17 of them.
- Battleships use the base game's generic_battleship_mesh. Supercarriers and the battlecarrier share the ordinary carrier model.
- The five installed hulls match in style (grey, red below the waterline, 2,800 to 8,000 faces). Their normal and specular maps are flat, and the submarine texture is 1024 instead of 2048.
- Supercarrier, battlecarrier and ballistic submarine icons are older artwork in other sizes. The mod has no battleship icons of its own.
