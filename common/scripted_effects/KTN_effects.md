# KTN_effects.txt

| Effect | Scope | What it does |
|---|---|---|
| `KTN_federalize` | KTN | Saves every `KTN_is_federal_member` in the array `KTN_federal_members`, then starts the hidden `KTN_event.3`. |
| `KTN_absorb_member` | member | Cores its homeland for KTN, then KTN annexes it with its troops. |

`KTN_event.3` handles one member per day, so nothing annexes inside a country loop. A player-led member gets `KTN_event.2` and may refuse. `KTN_event.4` runs a day after the last member and sets the cosmetic tag `BDR` with the news `KTN_event.10`.

All parameterless. Example: `KTN = { KTN_federalize = yes }`.
