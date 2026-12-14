# Crossing effects

Call the finish effect from the country building the crossing, for example
`LOK_finish_laurnaise_viaduct = yes`. ROOT must be that country. Both normal
and debug construction use the same path. The decision handles requirements,
construction locks, PP and news. Finish effects assume the state belongs to WWW.

- `1904 = { LOK_open_crossing = yes }` transfers the given state to ROOT,
  grants its core and removes the WWW core. Each finish effect then names the
  state, builds a level 5 railway along an explicit province path and places
  any bridge spans. The island state 1905 stays with its existing owner.
- `1904 = { LOK_reset_crossing = yes }` is a debug operation. It removes
  the owner's core, restores the original name and gives the state and a core
  to WWW. The calling decision removes models. Railway tracks remain.
- Each span uses a native create_entity block. The engine rejected the former
  parameter blocks in the December 14 crash log. Keep the helper calls in
  explicit state scope and use yes for their value. X and Y are map offsets,
  rotation is in radians and scale is a multiplier. Entity IDs are stable.
- `LOK_place_starting_bridges = yes` places the four prebuilt spans and the
  three Solkatzia spans at startup or after a debug hide. Model placement
  requires no country-specific inputs and changes no ownership.

The map bypasses use the crossing controllers. All four diplomatic relations
permit shipping above the tunnels. The Northern Crabpsian Canal starts open.
