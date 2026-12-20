# The Cat Kingdom · Estates General and Herzlands focus map

Implemented 18 December 2026. In-game placement and pacing still need playtesting.

[![Regional focus positions](ckg-herzlands-overview.png)](ckg-herzlands-preview.png)

## Map and navigation

The transparent inlay uses a simple outline traced from the province mask and dashed links. Rebuild with python agent_tools/ckg_inlay.py. It has no internal borders. Dashed routes are artwork. They trace state adjacency and explicit crossings. MEC instead connects to the two regions containing its five eligible approach states. The labeled circles are placement guides. Export the final inlay without those markers. Use the existing KTZ focus inlay pattern, gated to CAT_KINGDOM_TREE, and start the camera at TAI.

Each territory has one position. Conquest, integration and investment occupy exactly the same x and y. After completion or bypass, hide the old stage and show its successor. Keep the final investment visible as completed. Use explicit visibility and availability checks plus a layout refresh. Avoid native prerequisite lines. Check the transition after a bypass, a save reload and a change of ownership. Test a two-region prototype before expanding to the whole map.

The preview uses 96 px per x and 130 px per y from nationalfocusview.gui, lines 718–721. Coordinates in the accompanying CSV are grid positions relative to the preview's upper left. Multiply x by 96 and y by 130 to obtain each circle center. Register the inlay against actual focus centers in game. The game window may have an additional origin offset. The preview does not verify label clearance at all zoom levels.

The 27 positions include Potkin. WAC, SOB, NMI and ZUS are yellow outlines only. The three SIL-area groups are Western SIL (12 states), Greater Katown (all 11 states in strategic region 2) and Eastern SIL (12 states). Western SIL offers Kattensbach and Greater Katown offers Clatz. Fixed membership avoids double investments.

## Regional progression

| Stage | Time | Rules |
|---|---:|---|
| Conquest | 35 days | Retain historical conquest focuses, adjacency checks and diplomacy. Bypass on ownership of the full region or disappearance of a single-country target. The two SIL sectors and Greater Katown require full ownership for bypass. |
| Integration | 70 days | Require every regional state to be owned and controlled. On completion open administration and offer the associated house if new. |
| Investment | 70 days | Require continued ownership and control plus allocation of every state. Cores are optional. Resolve each state using its administrator on completion. |

Start TAI integrated, with state 84 as Crownland, five states each for Pawlissier and Chameownix and two unassigned. TAI displays investment immediately. Its two remaining states must be allocated before starting that focus. With 27 positions, the map has 79 regional focuses, 4,620 focus days before bypasses. Keep the one-time constitution choice at coronation if the central opening focus is removed.

Shelve the six Königplans, noble treelets, milestones and penalties, house count and size caps, missions and their dispatcher, timed moods and wonder upgrades. Preserve existing recruitment writing, head transfers and paid summons. Cover all 16 houses with at least one route, reusing existing events and brief placeholders where needed. Assign one primary recruitment region per house, with no repeat offers. Move Alice's marriage chain to her acceptance, including later summons, once only. Preserve exile and the no-abdication rule.

## Land, demands and approval

Use the existing state action. Integration must precede any new assignment. No unallocated land cores automatically. House grants use 60% compliance or 40% for claims. Crownland uses 40% and costs 50 banked PP. Keep existing cores on transfer. Recalculate pending thresholds without duplicating coring entries. Apply a 30-day cooldown per state. Direct transfers to nobles are free. All transfers involving Crownland refresh local bonuses, capacity, seats and support.

All houses start at 75% approval. Purrssen demands 10 states and every other house five. Store individual demands for future event increases. A shortage of any size costs one approval point weekly. Otherwise there is no passive drift. Clamp to 0–100%. Granting a state adds one point. Revoking an ordinary state costs five. Revoking an Entrusted state costs its holder ten instead and each other house one. The recipient also gets the normal grant point. Clear the Entrusted relationship permanently on transfer. Founding grants initialize holdings without moving approval above 75%.

## Investment

Show a live preview and settle once at completion. Every noble-held state becomes Entrusted, even if its house currently has no economic reward. Crownland stays transferable. Permanent investment rewards remain after transfers.

| Administrator | Per-state reward |
|---|---|
| Crown | 50 PP |
| Pawlissier | 1 food per complete 100,000 inhabitants |
| Catburg | 2 building slots |
| Chameownix | 1 percentage point permanent national stability |
| Kattensbach | 10% state productivity |
| Purrssen | 1 military factory |
| Knights of the Feline Frontier | 2 land fort levels per land province and 3 state AA levels |
| All other houses | No additional reward yet, including Ludenclaw |

## Estates General

Restore the historical 300-seat semicircle above management decisions. For each allocated state count civilian factories, military factories, dockyards and fractional millions of inhabitants. Unallocated land has no influence. Use the largest-remainder method for the displayed seats. Keep house fill colors. Place Crownland and supporters first with green outlines, then opponents with red outlines. Calculate actual support from unrounded influence, including full Crown support. Show a seat tooltip with held, demanded and Entrusted states, influence breakdown, support and projected weekly change.

The two-line management decision uses Manage or Stop Managing followed by the house name colored to match its substate, lightened where necessary for contrast. The second line reads owned/wanted – opinion (weekly change) [opinion icon] / influence [power icon] / weighted contribution [approval icon]. Hover lists active weekly changes. Display the contribution as a share of the entire parliament. At 50% approval and 50% influence, display 25%. At 57% approval and 50% influence, display 28.5%. Round only for display. Hover highlights claims.

Laws and new focuses require strictly more than 50% weighted support. A noble house above 50% influence activates CKG_overmighty_house and costs other houses one opinion point weekly. Crownland never triggers dominance.

Daily base PP is three times the overall support fraction. Base stability is the support percentage. Preserve permanent stability changes separately, including investments, and audit event and focus rewards to avoid overwriting them or double counting. Keep other PP costs and modifiers. If no estate has positive weight, avoid division by zero and show a vacant chamber until recalculation.

Authority starts at one, with one additional point for absolute monarchy and one for exiling Alice and Fritz. Remove the direct PP bonus. Capacity is the floor of (authority + flat capacity) × (1 + capacity factor), minimum zero. Define both custom modifiers and leave specific advisors for later. Each Crownland retains 25% extra local factories and manpower. Each excess state imposes −10% PP gain, −10 points stability, −10 points war support and −1 approval point weekly for every house. Recalculate on transfers and capacity changes. Charge weekly losses only once per week.

## Delivery and checks

1. Freeze region membership and recruitment mapping, then prototype stacked visibility, dashed art and map registration.
2. Replace the old estate logic. Test starting holdings, grants, revocations, cooldowns, demand drift, PP costs, support and the 300-seat total.
3. Restore the chart and decisions. Check long colored names, fractions, tooltips and supplied icons.
4. Implement regional stages, integration, recruitment and shared investment effects. Verify unique focus IDs and prevent duplicate rewards.
5. Check every route with all houses available, no mission hooks, mixed ownership, multiple simultaneous shortages and excess Crownland. Run project validators and review in-game layout separately.

## References

- [Historical tree](https://github.com/Weeny-Pouchkinn/Legacy-of-Kattail/blob/1821cf4821b7b3f48f3e84559a5c73b2ad156ac1/common/national_focus/CAT_KINGDOM.txt)
- [Historical parliamentary layout](https://github.com/Weeny-Pouchkinn/Legacy-of-Kattail/blob/1821cf4821b7b3f48f3e84559a5c73b2ad156ac1/interface/TAI_estates.gui#L15)
- [Warlord list](../../../common/scripted_triggers/lok_scripted_triggers.txt#L152), [KTZ inlay](../../../common/focus_inlay_windows/ktz_focus_tree_map.txt), [regional coordinates](ckg-herzlands-grid.csv).
