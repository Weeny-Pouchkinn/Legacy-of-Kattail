# lok_zeto.txt

## lok_zeto_join

- Purpose: the scoped nation asks to join ZETO.
- Scope: the nation that wants to join, from any ROOT.
- Inputs: none. It must be free, outside any faction and not capitulated (`lok_can_enter_faction`).
- Flow: hidden event `lok_zeto.100` on the nation. If a leader exists (`lok_is_zeto_leader`), it answers in `lok_zeto.1`. The AI always accepts.
  If there is no leader nothing happens, so gate callers on one existing.
- Side effects: events `lok_zeto.2` (accepted) and `lok_zeto.3` (refused) to the nation.
- Call it only from the nations meant to join. Nothing else restricts who may found the faction.

```
NKR = { lok_zeto_join = yes }
```
