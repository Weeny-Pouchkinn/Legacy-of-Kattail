# Noble houses leaving the Cat Kingdom

Steps of `lok_start_herzlands_collapse` when the collapsing Uniter is the Cat Kingdom (`forming_cat_kingdom`) and its houses hold land. Otherwise the generic collapse runs. Rules: `agent_configuration/memory/plans/herzlands-warlords.md`, stage 4.

| Effect | Scope | Does |
| --- | --- | --- |
| `lok_remember_noble_estates` | Uniter, must be ROOT | Before any transfer: stores the house of each state in `lok_estate_of_house`, because a transfer clears `substate_id`. Refreshes the influence. |
| `lok_pick_breakaway_houses` | Uniter, must be ROOT | Fills `lok_breakaway_houses` with the `max_houses` (8) most influential houses that still hold land. |
| `lok_break_away_noble_houses` | Uniter, must be ROOT | Creates their countries, adds them to `lok_collapse_sides` and removes them from the chamber. |
| `lok_create_noble_house` | Uniter, must be ROOT | Inputs `lok_next_house` (ID) and `lok_house_rank`. Dynamic country of TAI copied from BPT. Three houses return as a real nation if it is dead: the Knights (112) as LIO, the Trader Guilds (118) as PRL, the Logistics Clique (121) as OST. |
| `lok_set_up_noble_house` | the new country, ROOT the Uniter | Shared by both: land, cores, technology, capital, flags, cosmetic tag. Input temp `lok_new_house`. |
| `lok_receive_meorner` | LIO, ROOT the Uniter | Klatz von Meorner returns from the court and leads the Knights, unless he is dead or rules the kingdom. |
| `lok_receive_mewry` | House von Pawlissier, ROOT the Uniter | Mewry leads it, unless he is dead or rules the kingdom. |
| `lok_settle_new_noble_house` | house, must be ROOT | From `lok_herzlands.24` an hour later: claims on its historical states (`CKG_claiming_houses`, coring at 40%) and, if it has none, its head. |
| `lok_debug_annex_northern_herzlands`, `lok_debug_share_out_northern_herzlands` | TAI, must be ROOT | Debug: "Annex the Northern Herzlands for the Noble Houses", `lok_debug.34` and `.35`. |

The flag `lok_noble_house_splinter` makes a house a Herzlands warlord (`is_herzlands_warlord`). It is set after the country appears, and the engine may check `allowed` before that, so `allowed` of decisions for houses also accepts `original_tag = TAI` and `visible` does the rest. `unique_puppet_country` keeps houses from merging.

Crownland, unassigned land and the land of smaller houses stay with the kingdom. Its fall hands them over like any other collapse. Garrisons: `garrisons_per_house` spread over the land, at least one per state.

Flags, colours and names are `TAI_HOUSE_<ID>`, written by `python agent_tools/generate_house_flags.py`. Run it again after changing the name or colour of a house.

The heads have fixed names, `TAI_house_head_<ID>` in LOK_characters_l_english.yml. LIO, PRL and OST keep their own leaders, but the name, colour and flag of the house. PRL also keeps its government, because it has no neutral leader. While one of them still exists, its house is a dynamic country with the fixed name.

Example, in an event of the Uniter: `lok_start_herzlands_collapse = yes`
