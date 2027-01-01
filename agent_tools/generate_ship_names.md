# Ship namelists

Rerun after changing victory points, state owners, place names, people names or starting fleets:

```
python agent_tools/generate_ship_names.py            # report only
python agent_tools/generate_ship_names.py --write    # regenerate
python agent_tools/generate_ship_names.py --check    # exit 1 if out of date
```

Add `--tags SIL NAV` to limit it to some nations.

## Output

- `common/units/names_ships/00_TAG_ship_names.txt`, one per static tag. Never edit by hand.
  The `00_` keeps these ahead of hand-written lists such as `katzen_ship_name.txt`.
- Ship names in `history/units/TAG_1936_naval.txt`. Nothing else in those files changes,
  except that a comment trailing a renamed ship is removed with the old name.

Capitals list Regions, Cities, People. Screens list Cities, People, Regions. Submarines
list People, Cities, Regions. Starting ships take names from the first list of their type.
If a nation has no regions or no cities, its capitals and screens use the other kind of place.
The first group is meant to be the default for new ships. Confirm this in game.
Places come from what the nation owns at start, or its cores if it owns nothing.
Names get a roman numeral only once every plain name is used. Place names ending in a digit are skipped.

## Settings, in ship_names_config.json

- `prefixes`: ship prefix per tag. Omit a tag for none.
- `keep_fleets`: tags whose starting fleet file is never touched. Their lists still regenerate.
- `keep_ship_names`: exact starting ship names, prefix included, that must survive a rerun.
  Every other starting ship is renamed on each run.
- `people_from`: tag to borrow people names from when `common/names` has no list.
  Tags missing from both use `people_fallback`.
- `people_list_size`, `place_list_size`: list lengths. Place lists grow to cover the
  starting fleet plus `place_spare`.
