# lok_kw.txt

## lok_kw_join

- Purpose: the scoped nation asks to join the Katzimperium Wiederherstellung.
- Scope: the nation that wants to join, from any ROOT.
- Inputs: none. It must be free, outside any faction and not capitulated (`lok_can_enter_faction`).
- Flow: hidden event `lok_kw.100` on the nation. If a leader exists (`lok_is_kw_leader`), it answers in `lok_kw.1`. The AI always accepts.
  Otherwise the nation founds the faction from `faction_template_kw` and news `lok_kw.10` fires.
- Side effects: events `lok_kw.2` (accepted) and `lok_kw.3` (refused) to the nation.
- Call it only from the nations meant to join. Nothing else restricts who may found the faction.

```
NKR = { lok_kw_join = yes }
```
