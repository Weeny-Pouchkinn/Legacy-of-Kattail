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

## lok_become_bondsmandaat

- Purpose: turns a nation released by a member of ZETO into a Bondsmandaat of the leader.
- Scope: the released nation. ROOT: the releaser. Called by `lok_apply_release_style` when `lok_releases_bondsmandaats` holds.
- Effects: autonomy `autonomy_bondsmandaat` (no industry for the overlord), membership of ZETO, event `lok_zeto.7` to the leader if it was not the releaser. The nation is added to `lok_released_nations` of every member, so they get `return_occupied_cores_to_puppet` for it.
- The autonomy level copies the vanilla supervised state, so it gains autonomy until it is free. Nothing is scripted.

```
lok_become_bondsmandaat = yes
```

## lok_zeto_guarantee_solakea

- Scope: the ZETO leader, from event `lok_zeto.20`. Guarantees every free nation with its capital on Solakea, except Roqualia, its allies and its subjects (`lok_zeto_can_guarantee`).
- Sets the lasting flag `lok_zeto_guaranteed` on each. ZETO and the guaranteed nations give each other military, docking and air base access.

## lok_open_access_to_prev

- Scope: the nation that gives access. PREV receives it. Military, docking and air base access, one way.

## lok_zeto_shelter

- Scope: a nation about to be attacked by Roqualia. It enters ZETO at once if it was guaranteed, is in no faction and is not national mysticist.
