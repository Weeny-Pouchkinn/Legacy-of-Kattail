# LOK_release_effects.txt

Releasing conquered nations after a war, returning land to them, and merging
countries of the same nation. Triggers live in
`common/scripted_triggers/lok_peace_triggers.txt`, tuning in
`common/script_constants/lok_release_constants.txt`.

## Flow

1. `decide_fate_of_nation` (`common/decisions/lok_general_decisions.txt`), ROOT =
   occupier, FROM = the nation (existing or not). Visible while we hold its
   releasable land (`lok_is_releasable_conquest`) and no nation we released of it
   is still held by us. Stores `lok_pending_release_country` and the state array
   `lok_pending_occupation_puppet_states`, then fires `lok_peace.1`, for the AI too.
   Sets `decided_fate_of_@FROM` for good: each occupier decides once per nation. Targets come from `lok_fate_candidates`, refilled weekly.
   Nations without content (`nation_content_ended`) can release too. A player warlord can release any
   conquered non-core state of the Herzlands, also a claimed one. An AI Uniter never does, an AI Regionalist
   keeps its claims.
2. `lok_peace.1`: release, or keep the occupation. `ai_chance` makes the AI release. The flag `deciding_nation_fate` keeps the
   other choices closed for at most 14 days and has a visible tooltip. Land released by a
   ZETO member becomes a Bondsmandaat of the leader, see lok_zeto.md.
3. `return_occupied_cores_to_puppet`: targets our `lok_released_nations` array and
   hands over `lok_is_returnable_to_released_nation` states.
4. `lok_check_dynamic_puppet_reunifications`, monthly from `on_monthly_ZZZ`.

Vanilla releases are closed: game rule `allow_release_nations` defaults to
BLOCKED, peace-conference puppet/liberate costs are x100
(`common/defines/lok_defines.lua`) and the AI never bids on them
(`common/peace_conference/ai_peace/00_misc.txt`).

## Effects

### lok_create_blank_occupation_puppet
- Scope and ROOT: the releaser.
- Inputs: `lok_pending_release_country`, array `lok_pending_occupation_puppet_states`.
- If ROOT already holds a released nation of the same original tag (another member of ZETO released
  it while the choice was open), the land goes to it through `lok_add_to_existing_release`.
- Otherwise, if the nation does not exist and is not `cannot_release_as_real_nation` (ROQ, KUS, AUR,
  TAK, TAI), calls `lok_release_real_occupation_puppet`; otherwise
  `lok_release_dynamic_occupation_puppet`. Clears the state array.

### lok_release_real_occupation_puppet

The engine release removes the cores of the releaser from every core state of the nation. The effect
stores those states in `lok_release_own_cores` first and gives the cores back at the end.
- Scope and ROOT: the releaser. Engine `release_puppet` (`release` for federal Kusnurk) of the
  real tag, then trims its land to the pending states, flags it `nation_content_ended` +
  `lok_released_nation`, loads `generic_focus`, applies `lok_apply_release_style` and adds it to
  `lok_released_nations`. Falls back to the dynamic path if the tag did not come back.

### lok_release_dynamic_occupation_puppet
- Scope and ROOT: the releaser.
- Creates `create_dynamic_country { original_tag = X copy_tag = BPT }` (no content),
  flags it `nation_content_ended` + `dynamic_puppet_country` + `lok_released_nation`, sets
  `dynamic_puppet_original_country`, fills its array
  `lok_release_homeland_states` with every core state of X, gives it cores and
  land on the pending states, applies `lok_apply_release_style`, and adds it to
  ROOT's `lok_released_nations`.
- If no dynamic tag is free nothing is created and a line is written to `game.log`.

### lok_apply_release_style
- Scope: the new nation. ROOT: the releaser.
- Federal Kusnurk (`lok_releases_union_members`): independent union member;
  ROQ: `autonomy_roqualian_puppet` ("Periphery of ..."); confederal PRL: `autonomy_felinean_state`
  (PRL_effects.md, it may also release land it only claims); otherwise `autonomy_puppet`.
- Add a special release as one more `else_if` branch on ROOT.

### lok_prune_released_nations
- Scope and ROOT: the releaser. Keeps only entries of `lok_released_nations`
  that pass `lok_is_bound_released_nation`. Called on every release.

### lok_check_dynamic_puppet_reunifications
- Scope: ZZZ (on_monthly_ZZZ). At most one merge per rule per month.
- `lok_save_merge_source_tag` saves the real tag of the nation, which the rules compare with
  `original_tag`. `any_country_with_original_tag` needs a fixed `original_tag_to_check`.
- Rule 1: an AI subject (`lok_is_mergeable_release`) whose overlord has the same
  original tag is annexed by the overlord; event `lok_puppet_management.4`.
- Rule 2: two subjects of one nation under one overlord merge; lower autonomy
  (`lok_set_dynamic_puppet_autonomy_rank`) survives; event `.2` to the overlord.
- Rule 3: two free countries of one nation merge if at least one is a released
  nation (`lok_released_nation`), both are at peace, share a government group
  (`lok_same_gov_group_as_prev`) and are not in different factions
  (`lok_is_free_merge_partner_of_prev`); more controlled states survives; news `.1`.
- Survivor bonuses (`lok_pick_dynamic_puppet_merge_survivor`): the player, then
  the real (non-dynamic) tag.

### lok_merge_selected_dynamic_puppets
- Uses global event targets `lok_dynamic_puppet_merge_survivor` / `_loser`.
- Copies the loser's cores and homeland array to the survivor, puts the survivor
  in every `lok_released_nations` array that held the loser, moves a human
  player off the loser, then annexes it with its troops.

### lok_update_release_candidates
- Scope and ROOT: the owner. Called in `on_weekly` for playable countries. Searches the owned states once and refills
  `lok_fate_candidates` and `lok_return_candidates`, the `target_array` of the two release decisions. Both decisions
  remove their target when taken, so nothing reappears before the next week.
- Ends with `lok_pick_smallest_fate_candidate`.

### lok_pick_smallest_fate_candidate
- Scope and ROOT: the occupier. Input: `lok_fate_candidates`. Output: the variable `lok_smallest_fate_candidate`,
  cleared when nothing can be released.
- Picks the nation with the fewest core states, counted over the whole nation and not only our land. `ai_will_do` of
  `decide_fate_of_nation` is 0 for every other target, so splinters come before the nation they belong to, without
  naming tags. Players may release in any order.
- Runs weekly and after each answer to `lok_peace.1`. Example: `lok_pick_smallest_fate_candidate = yes`.
- Skips nations the decision cannot take (`lok_can_be_fate_target`, `lok_fate_is_undecided`) or without land left. Add
  new target conditions to those triggers, not to the decision, or a pick the AI cannot take blocks the rest.

## Example

A new special release for TAG:

```
else_if = {
	limit = { ROOT = { original_tag = TAG } }
	ROOT = { set_autonomy = { target = PREV autonomy_state = autonomy_my_style } }
}
```
