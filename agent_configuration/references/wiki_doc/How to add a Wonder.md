## Description

Wonders are state-bound "features" that provide a buff to the nation controlling them, alongside a little bit of lore. Their effects are doubled if the state is the owner's capital, and halved if it is not a core of the controller.

## Adding your own Wonder

The current, maintained guide is `common/dynamic_modifiers/wonders_documentation.md`. It lists every wonder ID, every modifier index and the localisation format. This page only summarises it.

The older system described on the GitHub wiki (`wonder_[ID]_modifier_[N]` variables, `add_to_array` with one entry per modifier, and per-wonder `var_wonder_desc` variables) no longer exists. Following it produces a broken wonder.

How it works now:

- Each state with a wonder has a `wonder` variable (its ID) and an array `wonder_modifiers_values` with one slot per entry of `lok_wonder_modifier` in `common/dynamic_modifiers/LOK_dynamic_modifiers.txt` (47 slots, indices 0-46).
- `apply_wonder_effects` (country scope, run on the controller) multiplies each non-zero slot by 2 for a capital, 0.5 for a non-core and by 1 + the country's `lok_wonder_output_mult` modifier. It then sums the results into the controller's own `wonder_modifiers_values`, which `lok_wonder_modifier` reads. The per-state results are kept in `wonder_modifiers_values_real` for the state tooltip.

Steps:

1. **Pick the modifiers.** Find the index of each modifier you need in the "List of Modifiers" table of `wonders_documentation.md`. To use a modifier that is not listed yet, add a line `modifier_name = wonder_modifiers_values^N` to `lok_wonder_modifier`, raise `@wonder_modifier_count` in `common/scripted_effects/LOK_scripted_effects.txt`, and add a `wonder_modifiers_N` loc line.
2. **Define the wonder at game start** in the wonder block of `on_startup` in `common/on_actions/LOK_on_actions.txt`:

```
509 = {
	set_variable = { wonder = 1 }
	setup_wonder_array = yes
	set_variable = { wonder_modifiers_values^1 = 0.15 }
	set_variable = { wonder_modifiers_values^2 = 0.10 }
	controller = { apply_wonder_effects = yes }
}
```

3. **Add the picture and the loc.** Register `GFX_wonder_[ID]` in `interface/wonder_icon.gfx` and add the name and description keys in `localisation/english/wonders_l_english.yml`, as described in `wonders_documentation.md`.

To change, add or remove a wonder during the game, see the "Adding new/Updating Modifiers Midgame" and "Removing Wonders and Modifiers" sections of `wonders_documentation.md`. Always finish with `controller = { apply_wonder_effects = yes }` on the wonder state.

You can check the `wonder` variable elsewhere. For example, the Katown Pyramid (ID 1) makes its state immune to nuclear casualties and radiation.
