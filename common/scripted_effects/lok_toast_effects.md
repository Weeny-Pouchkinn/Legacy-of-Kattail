# Corner popups (lok_toast)

Lower-right popups that copy the vanilla notifications: same place, size, background, sound and
3-day lifetime. The vanilla ones are filled by the engine and cannot be created from script.
Shown to human players only. Left click shows the state (or opens the space panel), right click dismisses.

## Showing one

Set the temps, then call `lok_toast_push = yes` in the scope of the receiving country.

| Type | Popup | Inputs |
|---|---|---|
| 1-5 | spy, GPS, relay, interceptor, solar tier completed | `t_toast_value` = new tier |
| 6 | colony founded | `t_toast_state` |
| 7 | colony upgraded | `t_toast_state`, `t_toast_value` = new level |
| 8 | orbital transport arrived | `t_toast_state` |
| 9 | states cored | fill `lok_toast_work_in`, call `lok_toast_push_cored` |
| 10 | weekly nuclear report | from `lok_strike_push_reports` only |
| 11, 12 | our Wonder finished a level, or one of a puppet, overlord or ally | `t_toast_state`, `t_toast_value` = new level, `t_toast_nation` = owner. From `lok_wonder_announce` |
| 13, 14 | we seized a Wonder in a war, or lost one. 15, 16: the same in any other transfer | `t_toast_state`, `t_toast_value`, `t_toast_nation` = the other country. From `lok_wonder_check_holder` |
| 17, 18 | a friend's Wonder starts to help us, or stops because the friendship ended | `t_toast_state`, `t_toast_value`, `t_toast_nation` = holder. From `lok_wonder_refresh` |

```
set_temp_variable = { t_toast_type = 8 }
set_temp_variable = { t_toast_state = lok_ott_target }
lok_toast_push = yes
```

For a new type add a number here, a title, a text and an icon trigger
(`lok_toast_scripted_loc.txt`, `LOK_toasts_l_english.yml`, `lok_toast_guis.txt`).

## How it works

- One popup is one index across the `lok_toast_*` country arrays. Lists name five states, then "N more".
- `lok_toast.1` runs every 12 hours while the country has a popup, 6 times for a full lifetime. It advances `lok_toast_clock`, shrinks the
  bars and closes the popups whose `lok_toast_ends` is reached. In debug mode it logs one line per step.
- All popups share that event, so one opened between two steps closes up to 12 hours early.
- `lok_strike_log_salvo` runs in `lok_register_nuclear_strike`, so every `fire_thermonuclear_salvo`
  counts. `launch_nuke` used directly by events or `nuke_state_fission` does not.
- `on_weekly` calls `lok_toast_push_cored` and `lok_strike_push_reports`.
- Lifetime: `@TOAST_DURATION_STEPS` and `@TOAST_STEP_HOURS` at the top of `lok_toast_effects.txt`.
- Stacking: `stack_base_y` and `stack_offset_y` in `common/script_constants/lok_toast_constants.txt`.
- `GFX_lok_toast_bar` is a strip made from the vanilla `deployment_entry_progressbar` textures.
- Test: debug decision "Test the Corner Popups" (`lok_debug.36`).
