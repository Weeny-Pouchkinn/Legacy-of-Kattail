# ROQ_scripted_effects.txt

Scope is Roqualia unless stated otherwise. None of them takes inputs.

- `ROQ_demand_freistaat`: sends `ROQ_event.20` to every nation that owns one of the four Freistaat states, unless it is ours or already at war with us. A refusal means war. Each holder gets the flag `ROQ_asked_for_freistaat` for 30 days, so a new holder can be asked at once.
- `ROQ_advance_delaparte`: weekly on ROQ only (`on_weekly_ROQ`). Asks for the takeover (`ROQ_event.23`) once the Freistaat is held, announces the ambitions at peace, and fires the Third Great War news (`ROQ_event.29`) once.
- `ROQ_delaparte_takes_power`: Delaparte leads, the party changes, the faction becomes the Anti-Kaiserist League, `ROQ_core_natural_borders` runs. Flag `ROQ_delaparte_in_power`.
- `ROQ_core_natural_borders`: any scope. Cores for ROQ on every state of `global.roq_natural_border_states_array` (filled on startup), whoever owns it. That is the land between the Solakatzen Channel and the Ongii, less than the targets of the campaign own. The rest is claimed.
- `ROQ_announce_ambitions`: flag `ROQ_announced_ambitions`, news, and the question to the leader of ZETO.
- `ROQ_claim_target`: scope is a target, ROOT is Roqualia. Claims its cores and marks future departments.
- `ROQ_launch_natural_border_campaign`, `ROQ_launch_southeast_solakea_campaign`, `ROQ_launch_plaveta_campaign`: guaranteed targets enter ZETO, then Roqualia declares war on all of them. The first sets `ROQ_launched_natural_borders`, which the other two decisions wait for (`ROQ_natural_borders_come_first`).

```
ROQ = { ROQ_delaparte_takes_power = yes }
```
