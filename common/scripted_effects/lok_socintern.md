# lok_socintern.txt

## lok_socintern_join

- Purpose: the scoped nation asks to join the Socintern.
- Scope: the nation that wants to join, from any ROOT.
- Inputs: none. It must be free, outside any faction and not capitulated (`lok_can_enter_faction`).
- Flow: hidden event `lok_socintern.100` on the nation. If a leader exists (`lok_is_socintern_leader`), it answers in `lok_socintern.1`. The AI always accepts.
  Otherwise the nation founds the faction from `faction_template_socintern` and news `lok_socintern.10` fires.
- Side effects: events `lok_socintern.2` (accepted) and `lok_socintern.3` (refused) to the nation.
- Call it only from the nations meant to join. Nothing else restricts who may found the faction.

```
NKR = { lok_socintern_join = yes }
```
