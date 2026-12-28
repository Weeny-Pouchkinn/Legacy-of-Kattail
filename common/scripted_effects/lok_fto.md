# lok_fto.txt

## lok_fto_join

- Purpose: the scoped nation asks to join the Flusionian Treaty Organization.
- Scope: the nation that wants to join, from any ROOT.
- Inputs: none. It must be free, outside any faction and not capitulated (`lok_can_enter_faction`).
- Flow: hidden event `lok_fto.100` on the nation. If a leader exists (`lok_is_fto_leader`), it answers in `lok_fto.1`. The AI always accepts.
  Otherwise the nation founds the faction from `faction_template_fto` and news `lok_fto.10` fires.
- Side effects: events `lok_fto.2` (accepted) and `lok_fto.3` (refused) to the nation.
- Call it only from the nations meant to join. Nothing else restricts who may found the faction.

```
PRL = { lok_fto_join = yes }
```
