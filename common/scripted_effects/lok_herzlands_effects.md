# Herzlands warlord types

A warlord is Ambivalent (no flag), Regionalist (`herzlands_warlord_regionalist`) or Uniter
(`herzlands_warlord_uniter`). Only these effects write the two flags, validate_herzlands.py checks it.
Plan and rules: `agent_configuration/memory/plans/herzlands-warlords.md`.

| Effect | Scope | Does |
| --- | --- | --- |
| `lok_become_herzlands_regionalist` | warlord, must be ROOT | Sets the type, grants the claims of its country, shows a tooltip. A former Uniter first loses its Herzlands claims. Repeating it does nothing. |
| `lok_become_herzlands_uniter` | warlord, must be ROOT | Sets the type, claims all the Herzlands, shows a tooltip, news `LOK_news.38` once. Repeating it does nothing, nor does using it after a reset. |
| `lok_proclaim_herzlands_uniter` | country | For decisions and event options: tooltip, then `lok_become_herzlands_uniter` through the hidden event `lok_herzlands.22`, which keeps its state loop out of the tooltip. |
| `lok_realize_regional_identity` | Regionalist | Its victory, from `herzlands_realize_regional_identity`: stability, political power, regional name, flag `lok_herzlands_identity_realized`. No more claim wars, no way to become a Uniter. A reset clears the flag. |
| `lok_take_regional_name`, `lok_take_united_herzlands_name` | country | Cosmetic tags, one branch per country. A new united name also goes into `lok_whole_once_more`. |
| `lok_free_from_elwins_grasp` | CLE or PAW | The one-year spirit, once. From `LOK_SIL.1` and `on_subject_free`. |
| `lok_declare_march_to_katown` | HYP, must be ROOT | War on every owner (or its overlord) of a starting core of BLM, KVK, KTV or KTW. |
| `lok_reset_herzlands_regionalist` | warlord, any scope | Regionalist for good (`lok_herzlands_regionalist_locked`), all Herzlands claims removed, cores kept. |
| `lok_grant_herzlands_regionalist_claims` | warlord, must be ROOT | The fixed claim lists, one branch per country. No branch means no claims. |
| `lok_claim_herzlands_state` | state, ROOT the claimant | Claim, plus 20% lower coring compliance once per country and state. |
| `lok_strip_herzlands_claims` | country | Removes its claims on Herzlands states. |
| `lok_check_herzlands_type` | warlord, must be ROOT | Weekly. Commits late arrivals, resets warlords whose content ended, refreshes the counts and war targets below. |
| `lok_stop_being_herzlands_uniter` | country | Removes everything a Uniter carries except its claims. Internal. |
| `lok_mark_herzlands_reunified` | country | The Uniter victory: no collapse, no pressure, blocks nobody. Used by `reunite_herzlands` and two AUR focuses. |
| `lok_count_herzlands_ambitions` | Regionalist, must be ROOT | Sets `lok_herzlands_ambitions`, `_held`, `_needed` and the arrays `lok_herzlands_claim_targets` and `lok_herzlands_ambition_states` (map button). |
| `lok_find_herzlands_unification_targets` | Uniter, must be ROOT | Fills the array of that name with neighbouring warlords, plus MEC and NAV if it holds a coast facing them. Every Uniter except AUR and TAI while their content runs. |
| `lok_update_herzlands_blockers` | any | Refills `global.lok_herzlands_blockers`, the countries that keep the strife going (`lok_is_herzlands_blocker`). |
| `lok_check_herzlandish_strife` | any | Weekly from `on_weekly_ZZZ`. Once `lok_herzlandish_strife_is_over`: global flag `lok_herzlandish_strife_ended`, news `LOK_news.40`, event `lok_herzlands.7` to every warlord. |
| `lok_accept_herzlandish_borders` | country | Option of `lok_herzlands.7`: loses its warlord spirit and any `katzen_collapse` spirit. |
| `lok_remove_katzen_collapse` | country | Removes whichever `katzen_collapse` spirit it has. Also in `reunite_herzlands`. |
| `lok_update_herzlands_warlord_spirit` | warlord | Swaps `herzlands_warlord_idea` for `herzlands_warlord_regionalist_idea` or `herzlands_warlord_uniter_idea`. No spirit after the strife. |
| `lok_remove_herzlands_warlord_spirit` | country | Removes whichever of the three it has. |
| `lok_debug_assign_herzlands_type` | warlord, must be ROOT | DEBUG, from `lok_debug.23`. AUR and MEW Uniters, the others Regionalists with their default claims. |
| `lok_update_herzlands_pressure_of_all` | any | Daily from `on_daily_ZZZ`, loops over `global.lok_herzlands_uniters`. Gives or takes Expectations of Victory (`lok_herzlands.5` on entering, `.6` on leaving) and sends the warnings (`.4`). |
| `lok_herzlands_state_changed_hands` | `on_state_control_changed` | War support for states taken from or lost to a qualifying opponent. Marks prizes with the state flag `lok_herzlands_prize_@TAG`. |
| `lok_herzlands_peace_signed` | winner, must be ROOT | Pays for annexed prizes once, recounts a Regionalist. |
| `lok_prepare_herzlands_war`, `lok_declare_herzlands_claim_war` | ROOT attacker, FROM target | Used by the war decisions of `herzlands_unification_cat`. |
| `lok_prepare_herzlands_unification_war` | ROOT Uniter, FROM target | Blocks other preparations for 60 days and warns the target (lok_herzlands.15). |
| `lok_show_herzlands_demand` | ROOT Regionalist, FROM target | Tooltip only: the states demanded if the claims do not cover the whole target. |
| `lok_accept_herzlands_demand` | ROOT target, FROM Regionalist | Hands over the claimed states, also those of subjects, and calls off the war. |
| `lok_herzlands_on_puppeted` | new puppet, must be ROOT | Resets it. CLE and PAW are exempt until `lok_herzlands_freed_once`. |
| `lok_end_all_wars` | country | White peace with every enemy, one by one. |
| `lok_end_herzlands_content` | country | `nation_content_ended`, generic focus tree, reset. |

- Triggers are in lok_herzlands_triggers.txt. `lok_is_within_herzlands_war_reach` (scope target, ROOT attacker)
  holds the border rule of all war decisions, with the coast lists for MEC and NAV.
- The three spirits have the same modifiers. The 20% war support cost of an offensive war is cancelled by the
  dynamic modifier `lok_herzlands_warlord_war_support`, given to every warlord tag at startup and on only while
  it has one of the spirits. It follows a declaration of war within a day.
- The war support steps are @ constants at the top of the file, the 80% share is in
  common/script_constants/lok_herzlands_constants.txt.
- `lok_starting_owner` is a state variable set at startup and never rewritten.
- AUR, TAI, CLE, HYP, NEU, communist MEW and democratic PRL never get the five year event
  (`lok_waits_for_herzlands_content`). Their decisions are in lok_herzlands_country_decisions.txt.
- `lok_has_own_herzlands_wars` (AUR, TAI) switches off the generic unification wars.
- An active Uniter loses no war support over uncored Herzlands states, only stability
  (`calculate_stab_ws_hit_from_noncore`).
- Ambitions are the Herzlands states a country has a core or claim on. The category button
  "Highlight our Regionalist Claims" shows them.

Example, in a focus of the country itself:

```
completion_reward = {
	lok_become_herzlands_regionalist = yes
}
```
