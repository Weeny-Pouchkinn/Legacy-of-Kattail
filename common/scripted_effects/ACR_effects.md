# ACR_effects.txt

- `ACR_win_amphibian_war` (any scope): Amphibia annexes the Föderation and Nordkrabben, Enotita annexes Southern Enotita, the Reclamation Front dissolves, the reconstruction zone and its two-year mission start. KKN, FOD and TEM lose all their cores, so nobody can release them from a fallen Amphibia. Called by on_before_peace_conference_start, ACR_debug.1 and the debug decision.
- `ACR_create_reconstruction_zone` (scope ACR): NKR receives every owned state cored by KKN and becomes a puppet. States NKR had no core on get one plus the flag ACR_zone_state. Every KKN core state gets the flag ACR_former_nordkrabben, because KKN loses its cores right after.
- `ACR_end_reconstruction` (scope ACR): runs when the mission ACR_complete_reconstruction ends. The AI has a 50% chance of either outcome. A player survives with at least 70% stability (@ACR_SURVIVAL_STABILITY).
- `ACR_survive_reconstruction` (scope ACR): reintegrates the zone, gives 150 PP, replaces Kolikov with the Amphibian Kraksist Councils and fires ACR_event.10, which joins or founds the Socintern.
- `ACR_abandon_reconstruction_zone` (scope ACR): called first by ACR_dissolve_nation (LOK_scripted_effects.txt). NKR gets its normal name back and keeps the zone and its cores. Callers outside the mission must remove the mission themselves.
- `ACR_reintegrate_reconstruction_zone` (scope ACR): annexes NKR, removes the lent NKR cores and cores the ACR_former_nordkrabben states for ACR.

    ACR = { ACR_reintegrate_reconstruction_zone = yes }
