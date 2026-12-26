# LOK_peace_remnant_effects.txt

A loser can keep a state or two because the winners ran out of peace conference points. Two defines
in lok_defines.lua make that rare, these effects clean up the rest. Nothing runs outside conferences.

- `lok_record_peace_conference` (ROOT a winner, FROM a loser): last in on_before_peace_conference_start. Stores on the loser its winners (`lok_peace_winners`), states (`lok_peace_states_before`) and ideology, and on its states the controller (`lok_peace_controller`).
- `lok_schedule_peace_remnant_check` (same scopes): in on_peaceconference_ended. Fires the hidden event lok_peace.2 for the loser a day later.
- `lok_resolve_peace_remnant` (scope and ROOT the loser): used by lok_peace.2. Hands over the land if fewer than three states are left. Left alone: players, subjects, nations at war, nations that lost nothing in the deal or got another government.
- `lok_pick_remnant_heir` (state): sets `lok_peace_heir` to the winner that controlled the state, else one that borders it, else the one with the most states. Subjects never inherit.
- `lok_number_ruling_ideology` (country): writes temp `lok_ruling_ideology`.

AI heirs take the state at once. A player gets lok_peace.3 and can let the remnant live. Wars ended by
scripted effects are not touched, because their land is gone before the record is made.

    ROOT = { lok_record_peace_conference = yes }
