# Bridges And Canals

Start with common/decisions/lok_general_decisions.txt. Compare the disabled
flag, construction flag, cost, duration, cancellation and completion effects.
Check map/adjacencies.csv and map/adjacency_rules.txt separately from visuals.

The startup hook in common/on_actions/LOK_on_actions.txt invokes bridge placement
in WSF scope. Entity offsets use province centres, map units and radians.
Inspect entity IDs, state, province and rotation independently of access rules.
Run agent_tools/validate_map.py for map changes. Static checks cannot confirm rendering.

<!-- sources: LOK_place_starting_bridges LOK_finish_solakean_strait_bridge LOK_construct_kattenburg_canal -->

## Source definitions

- [LOK_place_starting_bridges](../../common/scripted_effects/LOK_crossing_effects.txt#L2)
- [LOK_finish_solakean_strait_bridge](../../common/scripted_effects/LOK_crossing_effects.txt#L269)
- [LOK_construct_kattenburg_canal](../../common/decisions/lok_general_decisions.txt#L446)
