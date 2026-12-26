# FRU_effects.txt

The contest over eastern Oshia. The five nations are in `FRU_is_sway_target` (FOF, FOR, VPL, ANT, VAR). Saru reuses the sway effects.

| Effect | Scope | Purpose |
| --- | --- | --- |
| `FRU_expel_macaquians` | FRU | Removes minority 9 and 5% of the people from each owned state that has it, turns the country national mysticist, sets the global flag `FRU_first_empire` and founds the Pyroclastic Vanguard. The number of people goes to `FRU.FRU_expelled_macaquians_k` for `SAR_shelter_refugees`. |
| `FRU_begin_sway` | ROOT demander, FROM target | Shows the odds and takes both locks. Does nothing if either is taken. |
| `FRU_release_sway` | same | Frees the locks if ROOT holds them. |
| `FRU_finish_sway` | same | 66% if ROOT or its puppet borders the target, otherwise 50%. Asks the target, or starts the 30 day immunity. |
| `FRU_refuse_sway` | event: ROOT target, FROM demander | Wargoal for FROM and 30 days of immunity. |
| `FRU_become_puppet` | the new puppet | Leaves its faction, becomes a puppet and joins the Vanguard. |
| `FRU_give_infernal_tithe` | any nation | Adds the tithe to puppets of Calderitia after the proclamation. Also called by on_puppet, on_release_as_puppet and `lok_apply_release_style`. The spirit cancels itself when the nation is no longer a puppet. |
| `FRU_proclaim_saru_submission` | FRU | Tithe for every puppet, The Rising Flame for a year, news. Sets `FRU_proclaimed_submission`. |
| `FRU_sign_spheres_deal` | event: ROOT power, FROM FRU | Mutual guarantees, military, docking and air base access, a non-aggression pact, and the land of ROOT in Oshia for FROM. |
| `FRU_win_oshian_war` | any | Puppets Saru and the Front members at war with Calderitia. Later steps check who holds the land, not this effect. |

Locks: `FRU_is_swaying` on the demander, `FRU_is_being_swayed` and `FRU_swayed_by_@TAG` on the target. They expire after 62 days, two more than the decision takes. Only the demander named in the last flag gets a result, so two demanders acting on the same day cannot both win.

```
complete_effect = { FRU_begin_sway = yes }
remove_effect = { FRU_finish_sway = yes }
cancel_effect = { hidden_effect = { FRU_release_sway = yes } }
```
