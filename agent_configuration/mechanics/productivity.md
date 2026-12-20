# Productivity

Set temporary state_prod_change in state scope. A value of 0.10 adds ten
percentage points. The ordinary increase updates lok_state_productivity_value
and state_prod_change_from_misc. The base variant changes
lok_state_productivity_value_base. Both refresh the modifier.

Choose the source deliberately so recomputation keeps the contribution.
State manpower is population. Inspect state_population_k and any simultaneous
population changes before adding a separate productivity adjustment.

<!-- sources: increase_state_productivity increase_base_state_productivity update_state_productivity_modifier -->

## Source definitions

- [increase_state_productivity](../../common/scripted_effects/LOK_scripted_effects.txt#L411)
- [increase_base_state_productivity](../../common/scripted_effects/LOK_scripted_effects.txt#L420)
- [update_state_productivity_modifier](../../common/scripted_effects/LOK_scripted_effects.txt#L584)
