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

## Stacked stages and background maps

- Exercise normal completion and bypass independently, including a missing target
  and an already-owned region. Avoid forcing a tree reload or a layout refresh on
  every bypass. Repeated refreshes were reported to reset the view. Verify both
  stage visibility and preservation of progress and scroll position in game.
- For map inlays use separate horizontal and vertical focus spacing and check the
  origin at game zoom. Keep artwork behind controls, clear of icons and labels.
  Split oversized textures into tiles when required by the texture limit.
  Apply alwaystransparent to iconType children only. The 2026-12-18 log rejected
  it on containerWindowType. Verify clicks and hover behavior over the background.

## Choices at focus start

- Use select_effect for a choice that must open immediately. Check the majority
  at selection and preserve progress when support changes. For an irrevocable
  choice use cancelable = no and cancel_if_invalid = no. See National Focus
  Modding.md in wiki_doc, lines 455 and 609.
- For deferred rewards, snapshot the inputs and eligible participants once on
  selection. Reuse the same parameterless delivery effect inside effect_tooltip
  and in completion_reward. Keep previews free of periodic polling. Test that
  later changes to holdings, research and personnel cannot alter the delivery.
- Guard against an event with no selectable option. Test exact, just-below and
  just-above thresholds. For whole uses, subtract the remainder before dividing
  to avoid rounding across a threshold (effects_documentation.md, modulo_temp_variable).
