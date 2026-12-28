# Coring

Use the existing weekly loop in common/on_actions/LOK_on_actions.txt (search
`array = potential_cores_array`). The array belongs to the gaining country.
The compliance flag belongs to the target state. Match compliance_XX_@ROOT to
the state_core_threshold_set_XX tooltip, with XX in tens from 0 to 100.
Confirm ROOT before reusing an example in a different caller.

Herzlands warlords get no coring rights at startup. A Uniter gets the whole Herzlands at 80%, a Regionalist its
claims at 40%, see lok_herzlands_effects.md. Threshold reductions on a Herzlands state the warlord cannot core yet
are saved in lok_saved_coring_reductions_@TAG and applied when it can.

Put tag-specific completion effects beside the weekly core grant. Check
ownership and array removal there before adding a second completion hook.
Crownland uses immediate coring and bypasses this waiting period.

<!-- sources: KUS_add_state_to_coring_array -->

## Source definitions

- [KUS_add_state_to_coring_array](../../common/scripted_effects/KUS_nationalist_effects.txt#L5)
