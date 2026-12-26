# Herzlands warlord types

A warlord is Ambivalent (no flag), Regionalist (`herzlands_warlord_regionalist`) or Uniter
(`herzlands_warlord_uniter`). Only these effects write the two flags, validate_herzlands.py checks it.
Plan and rules: `agent_configuration/memory/plans/herzlands-warlords.md`.

| Effect | Scope | Does |
| --- | --- | --- |
| `lok_become_herzlands_regionalist` | warlord, must be ROOT | Sets the type, grants the claims of its country, shows a tooltip. A former Uniter first loses its Herzlands claims. Repeating it does nothing. |
| `lok_become_herzlands_uniter` | warlord, must be ROOT | Sets the type, claims all the Herzlands, shows a tooltip, news `LOK_news.38` once. Repeating it does nothing, nor does using it after a reset. |
| `lok_reset_herzlands_regionalist` | warlord, any scope | Regionalist for good (`lok_herzlands_regionalist_locked`), all Herzlands claims removed, cores kept. |
| `lok_grant_herzlands_regionalist_claims` | warlord, must be ROOT | The fixed claim lists, one branch per country. No branch means no claims. |
| `lok_claim_herzlands_state` | state, ROOT the claimant | Claim, plus 20% lower coring compliance once per country and state. |
| `lok_strip_herzlands_claims` | country | Removes its claims on Herzlands states. |
| `lok_check_herzlands_type` | warlord, must be ROOT | Weekly. Commits late arrivals, resets warlords whose content ended. |
| `lok_herzlands_on_puppeted` | new puppet, must be ROOT | Resets it. CLE and PAW are exempt until `lok_herzlands_freed_once`. |
| `lok_collapse_herzlands_uniter` | country, must be ROOT | PROTOTYPE. Peace, leaves the faction, frees subjects, returns land to `lok_starting_owner`, new government, ends content, news `LOK_news.39`. |
| `lok_end_all_wars` | country | White peace with every enemy, one by one. |
| `lok_end_herzlands_content` | country | `nation_content_ended`, generic focus tree, reset. |

- `lok_starting_owner` is a state variable set at startup and never rewritten.
- AUR and TAI never get the five year event (`lok_waits_for_herzlands_content`).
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
