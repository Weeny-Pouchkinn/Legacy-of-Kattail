# Purrlin: the league and the Felinean States

Triggers are in lok_PRL_triggers.txt, events in PRL_events.txt, the autonomy state in lok_felinean_state.txt.

| Effect | Scope | Does |
| --- | --- | --- |
| `lok_PRL_found_confederation` | PRL, must be ROOT | Option of PRL_event.8. Uniter, flags `PRL_south_ascended` and `PRL_confederal_path`, subjects become Felinean States, independent members get PRL_event.2. |
| `lok_PRL_start_growlzis_gambit` | PRL, must be ROOT | Option of PRL_event.8. Uniter, flags `PRL_south_ascended` and `PRL_federal_path`, Growlzi leads, name USF, members and subjects get PRL_event.3. |
| `lok_PRL_list_league` | PRL | Fills `lok_PRL_league` with faction members and subjects. Also `global.sfl_members_array` (LOK_ELO.1). |
| `lok_PRL_promote_growlzi` | PRL | Moves MEO_Growlzi to PRL as leader of its ruling party. |
| `lok_PRL_join_confederation` | member or subject | It and its subjects become Felinean States and are listed as released nations of PRL, so conquered cores go back to them. |
| `lok_PRL_become_felinean_state` | nation | Marks its leader, sets the autonomy, joins the faction, PRL_event.9 a day later. Also from `lok_apply_release_style`. |
| `lok_PRL_keep_leader` | Felinean State | The marked leader gets a role in the party that rules now. From PRL_event.9 and `on_ruling_party_change`. One ideology per party. |
| `lok_PRL_join_federation` | member, must be ROOT | PRL annexes it and its subjects and gets cores on all their states. |
| `lok_PRL_refuse_union` | member, must be ROOT | Leaves PRL and the faction. PRL_event.10 declares the war six hours later. |
| `lok_PRL_relocate_to_katown` | confederal PRL, must be ROOT | From PRL_event.11 (decision PRL_relocate_to_katown). Takes and cores Greater Katown, moves the capital, name and flag PRL_CENTRAL. It keeps them when it reunifies the Herzlands, and gets them then without the move (`lok_take_united_herzlands_name`). |
| `lok_PRL_release_homeland` | PRL, must be ROOT | Its starting cores except 173, 192, 512 and 514 become a dynamic PRL nation and Felinean State, and PRL loses its cores there. The flag `unique_puppet_country` keeps the monthly merge away. |

Debug: "Debug: Southern League" (lok_debug.25, only as PRL) has every step, "Debug: Log War Reach" works for any warlord. Results are "southern league" and "herzlands war reach" lines in game.log.

- The faction is called United States of Felinea as a confederation, Felinean Treaty Organization with Growlzi.
- A Felinean State can use `decide_fate_of_nation` on its non-core land. The nation becomes another Felinean State under PRL, never under the releaser (`lok_is_felinean_state`). It cannot release PRL. Land that is not its core still goes to PRL after a peace conference (`on_peaceconference_ended`).
- A Felinean State gives 20% of its factories, gains no autonomy and has no other autonomy level.
- Land it conquers outside its cores goes to PRL after the peace conference (`on_peaceconference_ended`).
- `lok_check_dynamic_puppet_reunifications` merges Felinean States of the same nation once a month.

Example, in an event option of the member:

```
option = {
	name = PRL_event.2.a
	lok_PRL_join_confederation = yes
}
```

## Supervised states of the league, and leaders

- Before The South Ascendant, every nation PRL or a member of its league releases becomes a supervised state of PRL (`lok_PRL_become_league_mandate`, flag `lok_league_mandate`). All members share it, so land goes back to it and duplicates merge. Without Man the Guns it is a normal puppet.
- At the union it is not asked, also if it became free: a confederation makes it a Felinean State, a federation annexes it (PRL_event.13). It escapes only by joining another faction, becoming the subject of someone else or being at war with PRL.
- `lok_PRL_become_felinean_state` keeps the leader of a democratic or authoritarian democratic government only. `lok_PRL_retire_undemocratic_leader` removes others who also hold a role in another ideology.
