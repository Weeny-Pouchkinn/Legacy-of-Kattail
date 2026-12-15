## Focus trees

- Positions are relative (`relative_position_id`); work from absolute x/y (the
  country overview has them) and keep trees tight without overlap.
- `cost` 1 = 7 days (35 days = 5). Every focus has `ai_will_do`.
- Gate path focuses on the path's country flag, not a gov group, plus
  `has_civil_war = no` where relevant; faction focuses use `cancel_if_invalid`.
- `complete_national_focus` ignores `mutually_exclusive`: block the other side
  with flags. `unlock_national_focus` completes a focus without its effects.
- `create_dynamic_country` countries do not match a `tag =` tree trigger: give
  them `load_focus_tree = { tree = X copy_completed_from = ROOT }`.
