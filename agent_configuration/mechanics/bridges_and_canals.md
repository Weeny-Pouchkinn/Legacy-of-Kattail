# Bridges And Canals

Start with common/decisions/lok_general_decisions.txt. Compare the disabled
flag, construction flag, cost, duration, cancellation and completion effects.
Check map/adjacencies.csv and map/adjacency_rules.txt separately from visuals.

The Solakean Strait Bridge and the Grand Canal are also Wonders with one level. Players build the bridge in the
Wonders panel and only the AI uses its decision. See common/scripted_effects/lok_wonder_effects.md.

The startup hook in common/on_actions/LOK_on_actions.txt invokes bridge placement
in WSF scope. Entity offsets use province centres, map units and radians.
Inspect entity IDs, state, province and rotation independently of access rules.
Run agent_tools/validate_map.py for map changes. Static checks cannot confirm rendering.

<!-- sources: LOK_place_starting_bridges LOK_finish_solakean_strait_bridge LOK_construct_kattenburg_canal -->

## Source definitions

- [LOK_place_starting_bridges](../../common/scripted_effects/LOK_crossing_effects.txt#L2)
- [LOK_finish_solakean_strait_bridge](../../common/scripted_effects/LOK_crossing_effects.txt#L269)
- [LOK_construct_kattenburg_canal](../../common/decisions/lok_general_decisions.txt#L446)

## Province shapes

Reshaping provinces must not move a country border by a single pixel. State borders inside a country may move.

create_entity places dam and bridge models relative to the centre of their province. Any tool that reshapes provinces must leave these provinces, the crossing and canal provinces, their endpoints and the crossing railway provinces unchanged, and the moons too, which are exact circles (validate_moon_map.py). The Katlantropa dam is 10165, a strip that is thin on purpose.
