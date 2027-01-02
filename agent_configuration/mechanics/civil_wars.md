# Civil Wars

The WSF splinter events run on ZZZ. Splinters are real tags with cores from the start
(user decision), never create_dynamic_country: dynamic tags lost their characters and
crashed the AI. They gain a cosmetic tag and all cores while they fight, and
WSF_return_to_region takes both away on defeat.
Reuse the parameterless setup for shared work. Write literal party,
popularity, cosmetic tag and capital values in events/WSF_events.txt.
Parameter substitution previously caused skipped events despite balanced braces.

LOK_WSF.17 runs on the newcomer. Check ROOT through the opponent loop.
For countries requiring a specific focus tree, explicitly load the
tree and specify the completed-focus source where needed. Run agent_tools/validate_wsf.py.

<!-- sources: WSF_set_up_claimant WSF_return_to_region WSF_enter_war -->

## Source definitions

- [WSF_set_up_claimant](../../common/scripted_effects/WSF_effects.txt#L9)
- [WSF_return_to_region](../../common/scripted_effects/WSF_effects.txt#L23)
- [WSF_enter_war](../../common/scripted_effects/WSF_effects.txt#L45)
