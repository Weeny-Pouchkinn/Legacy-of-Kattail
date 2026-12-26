# SAR_effects.txt

| Effect | Scope | Purpose |
| --- | --- | --- |
| `SAR_shelter_refugees` | SAR | Spreads `FRU.FRU_expelled_macaquians_k` evenly over the owned states, then clears it. The manpower pool stays the same. |
| `SAR_join_front` | the joining nation | Joins the Anti-Supremacist Front. Saru founds it with the first member. |
| `SAR_attack_calderitia` | SAR | Declares war and brings in every Front member. |
| `SAR_win_oshian_war` | any | Calderitia and its puppets among the five nations become puppets of Saru. |
| `SAR_proclaim_holy_oshian_empire` | SAR | Annexes the allied or subject nations among Calderitia and the five, takes and cores every core state of theirs that Saru, its puppets or its allies hold, ends the Front, sets the cosmetic tag `SAR_HOLY_OSHIA`. |

The sway effects are in `FRU_effects.txt`.

```
SAR = { SAR_attack_calderitia = yes }
```

`SAR_proclaim_grand_duchy` (scope SAR) cores the three East Macaquian states and sets the cosmetic tag `SAR_GRAND_DUCHY`.
