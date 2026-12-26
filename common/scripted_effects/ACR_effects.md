# ACR_effects.txt

- `ACR_win_amphibian_war` (any scope): Amphibia annexes the Föderation and Nordkrabben, Enotita annexes Southern Enotita, the Reclamation Front dissolves, the reconstruction zone and its 720-day mission start. Called by on_before_peace_conference_start, ACR_debug.1 and the debug decision.
- `ACR_create_reconstruction_zone` (scope ACR): NKR receives every owned state cored by KKN and becomes a puppet. States NKR had no core on get one plus the flag ACR_zone_state.
- `ACR_reintegrate_reconstruction_zone` (scope ACR): annexes NKR, removes the flagged cores and cores the land for ACR.

    ACR = { ACR_reintegrate_reconstruction_zone = yes }
