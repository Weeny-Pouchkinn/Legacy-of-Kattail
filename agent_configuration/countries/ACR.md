# ACR: Amphibia

## Notes (hand-written)

Land vehicles and helicopters default to fine-grained 4BO olive in agent_tools/install_camo.py. Fixed-wing jets use the matching Soviet camouflage via install_aircraft.py.

Uses the eight-legged Kronk soldier via `SPECIES` in `agent_tools/install_camo.py`. Forest is the default uniform with desert and snow acclimatisation variants.

ACR cores all FOD states. DAW, BAZ and EUL are neutral and EUL is independent. Only ENO is in the Reclamation Front. 102 FOD provinces start under ACR control, including 54 isolated partisan positions. NKR no longer exists at start. On victory (ACR_win_amphibian_war) it returns as the reconstruction zone, a puppet, for one two-year mission ("Kolikov's Reconstruction Mandate"). At its end ACR either survives (annexes the zone, the Kraksist Councils replace Kolikov, ACR joins or founds the Socintern) or collapses, and the zone becomes independent NKR. Players need 70% stability, the AI flips a coin. No second term follows. KKN, FOD and TEM lose their cores when beaten. Use province controllers for deployments.

<!-- GENERATED BEGIN: agent_tools/country_overview.py, do not edit by hand -->

## Generated overview

No local focus definitions found. Check explicit loads above.

### Files

- Events: `events/ACR_events.txt`
- Decisions: `common/decisions/ACR_decisions.txt`
- Scripted effects: `common/scripted_effects/ACR_effects.md`, `common/scripted_effects/ACR_effects.txt`
- Ideas: `common/ideas/lok_ACR_ideas.txt`
- Characters: `common/characters/ACR.txt`
- Localisation: `localisation/english/countries/ACR_l_english.yml`
- History: `history/countries/ACR - Amphibious Confederal Republic.txt`
- Event namespaces: `ACR_event` (3 events, ACR_events.txt), `ACR_news` (2 events, ACR_events.txt), `ACR_debug` (2 events, ACR_events.txt)

<!-- GENERATED END -->
