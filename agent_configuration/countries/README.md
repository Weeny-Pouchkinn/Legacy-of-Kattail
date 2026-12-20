# Country overviews

See [file layout](../rules/file_layout.md) for shared national attributes and sprite paths.

One file per country with its own focus tree: `<TAG>.md`. Read it before working
on that country; it is far cheaper than opening the tree.

A tree file belongs to the tag its `country = { }` selector names, not its
filename: `CAT_KINGDOM.txt` runs on TAI, so the Cat Kingdom is in `TAI.md`.
Files whose selector names no tag (trees loaded by event, like `TAK_BIRD.txt`)
fall back to their filename prefix. Files of other ID prefixes used by at least
five of a tag's focuses are listed with it (`CKG_*` under TAI).

Each file has two parts:

- **Notes (hand-written)**: a short Story first (premise, leader, motive,
  paths; enough to answer "what is this country about" without the tree), then path logic, routing events, layout intent, gotchas
  and design decisions that the script does not make obvious. Any agent may add
  to it after real work on the country. Facts only, kept short.
- **Generated overview** (between the `GENERATED` markers): branches with
  absolute coordinates, country flags that gate focuses and where they are set,
  files, event namespaces, decision categories and validators. Never edit it by
  hand; refresh it with:

```
python agent_tools/country_overview.py KUS --write
python agent_tools/country_overview.py --all --write
```

Without `--write` the tool prints the section and changes nothing. Refresh a
country's file after adding or moving focuses, flags or files for it. A tag
without a file gets one created with an empty notes section.
