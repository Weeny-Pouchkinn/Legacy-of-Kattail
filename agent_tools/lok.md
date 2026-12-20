# Legacy of Kattail lookup and editing

Use python agent_tools/lok.py paths TAI for country files and python agent_tools/lok.py sprites decision for the destination of an icon type. See agent_configuration/rules/file_layout.md.

Run from the repo root with the usual Painter Python environment. Use -B to avoid changing tracked bytecode.

## Lookup

```powershell
python -B agent_tools/lok.py find CKG_dispatch_mission
python -B agent_tools/lok.py refs CKG_dispatch_mission
python -B agent_tools/lok.py trace CKG_dispatch_mission --depth 2 --limit 15
python -B agent_tools/lok.py variable CKG_crown_authority
python -B agent_tools/lok.py flag forming_cat_kingdom
python -B agent_tools/lok.py focus CKG_at_the_heart_of_the_herzlands --reward
python -B agent_tools/lok.py decision CKG_debug_dispatch --part complete_effect
python -B agent_tools/lok.py event LOK_WSF.6 --option a
python -B agent_tools/lok.py character TAI_Maximilian_von_Pawlissier
python -B agent_tools/lok.py state 145
python -B agent_tools/lok.py show CKG_increase_crown_authority
```

Find returns definitions and literal mentions. Refs omits definitions.
Trace follows outgoing mentions of defined identifiers, including prerequisites
and conditions. These are possible dependencies, not execution order. Variable
and flag write labels use same-line patterns. Verify multiline assignments in
source. Option letters prefer the name suffix, then position. Use --available,
--reward or --part KEY for a unique direct child. Default limit is 60 lines.

The ignored agent_tools/cache/index.sqlite stores per-file timestamps, sizes,
block owners, reference excerpts and line numbers. It refreshes on each call.
Remove the database while idle to force a rebuild after a timestamp-preserving
restore. Only local common, events, history, interface and English localisation
files are indexed. Scripts with parser errors retain text references. Look up
generated names, dynamic targets, single-character names, numeric references
and vanilla content manually. Always run id_check.py for new IDs.

## Drafting existing script

In Python with tools on sys.path, use the same selectors as show. Replacement
takes a whole assignment. Append takes one or more assignments inside a block.

```python
from lok_edit import Draft

draft = Draft("common/national_focus/CAT_KINGDOM.txt")
draft.edit("CKG_at_the_heart_of_the_herzlands", "add_stability = 0.01",
           part="completion_reward", append=True)
print(draft.diff())
# Call draft.save() only after reviewing the diff.
```

Draft uses the Painter parser for spans. It checks for stale source on save,
preserves UTF-8 BOM and untouched bytes, and adopts the file's line endings
for insertions. Replacing a whole block also replaces comments inside it.
Use only for hand-maintained UTF-8 script. Keep Painter and registry files
in their own workflows.

## One-shot generation

```python
from lok_edit import generate

def mission_costs(rows):
    return generate("$id = {\n\tcost = $cost\n}", rows)

# Supply mappings with id and cost fields. Inspect the returned CRLF text.
```

Use a template for an entire repeated event, decision, reward or modifier.
Double literal dollar signs in templates. IDs must be unique within the batch.
Check IDs against the repo separately. The output is editable script and has no
runtime dependency on Python. The generator never writes game files.

## Checks and documentation

- python -B agent_tools/check.py checks new literal event calls in known mod namespaces
  and duplicate definitions in changed script. It retains existing country validators,
  including validate_ckg.py for the Herzlands focus map, house recruitment and Estates General.
- python -B agent_tools/check.py --audit adds advisory checks. Pass script paths to focus
  the output. With no changed script it reviews the entire index. Use -v for all.
  It flags missing literal event callers, flag/variable writes, unresolved pictures
  and icons, suspicious direct scopes, and parameterised government setup. Dynamic
  names, vanilla/DLC assets, localisation and indirect effects can cause false positives.
  A literal caller does not prove reachability. Sprite checks resolve names against
  the mod and loose installed interface files, not texture data.
- python -B agent_tools/country_overview.py CKG TAI TAK --write refreshes those overviews.
  Selectors determine ownership. Repeated ID prefixes and explicit tree load sites
  provide extra navigation, including direct create_dynamic_country blocks.
- python -B agent_tools/mechanic_sources.py checks source links in agent_configuration/mechanics.
  Add space-separated identifiers in the sources comment. Everything after that
  marker is generated. Pass --write to refresh line numbers.
- python -B agent_tools/test_lok.py runs isolated regression fixtures.
- python -B agent_tools/benchmark_lok.py measures five fixed lookups. The baseline uses
  up to 30 lines either side of the indexed definition, clipped at file boundaries.
  Exact lookup includes the source header. The 2026-12-15 run returned 1,828 bytes
  versus 7,254 bytes of context. State 145 was slightly larger with the header.
  This measures returned text only. It excludes tool prompts, reasoning, and billing.
