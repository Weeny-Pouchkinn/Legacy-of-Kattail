
# Painter substate effects

Use Painter to edit the adjacent generated script. All calls are parameterless. The only state variable written is substate_id.

- lok_painter_start_substates runs once from state 1 after fixed startup assignments. The state supplies the scope required by the engine. All destinations are explicit. It applies country rules to controlled states then explicit overrides.
- lok_painter_control_substates runs on the affected state after any ownership cleanup. It checks the current controller.
- lok_painter_expand_substates runs on the affected state when the control handler detects a new owner. Matching owner rules override control results.
- lok_painter_apply_substate_plan runs on a state when explicitly invoked. It matches the owner and applies that country's scripted rules and painted borders. A country decision can use `every_owned_state = { lok_painter_apply_substate_plan = yes }` after annexation.

Unmatched rules leave the incoming ID unchanged. Zero forces direct administration. Estate grants must use the country mechanics.
