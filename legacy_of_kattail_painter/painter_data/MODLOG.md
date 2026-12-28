# MODLOG — Legacy of Kattail painter

## 2026-12-20 - Alternate geography names

Save maintains paired state and VP files, including inherited defaults, while
preserving pattern names, overrides and unused names. Tested save/reload,
new states and VPs, disabled lists and collisions. Real data resynced cleanly.

## 2026-12-20 - Country files and shared localisation

Both character creation routes use the home tag. Save sorts definitions and
localisation sections, refreshes country headers and routes icons by type.
See agent_configuration/rules/file_layout.md. All 338 Painter tests passed.

## 2026-11-27 - Flat EaW filenames and own spirit-icon imports

Replaced hash/country-subfolder runtime paths with eaw/<filename>. Keep original
source identity in the existing human-readable credits; recover by texture and
spirit ID after reload. Same-byte imports reuse files; different art uses _2/_3.
Migrated two saved textures and every active path literal/credit destination,
backed up old bytes/references, removed obsolete files and empty directories.
Both images are byte-identical; second audit has no changes. Original credit
source paths and source library are retained. New layout supersedes the earlier
content-directory decision.

Spirit editor and gallery now offer Import icon for own images. Fit to transparent
60x68 DDS without stretching, store readable custom/<filename> paths, register a
reusable Mod icon, preview and apply normally. Own imports, aliases and spirit
edits share grouped Undo/Redo, Cancel, Save, conflict guards and backups.

Validation: 230 tests pass, six Python files compile. Flat migration and import
fixtures cover provenance without a library, collisions, exact bytes, guarded
writes, idempotence, alpha/aspect, UI/filter activation and Save/reload. Real
native spirit/gallery custom imports and Cancel pass, Save forbidden, zero
callbacks and 4,226 native hashes unchanged. No game launch. Full evidence/files:
agent_configuration/memory/eaw_flat_paths/README.md.

## 2026-11-27 - Owner-core audit, transfers and Cores/Claims view

Added 167 missing owner cores in 38 countries, preserving the four SIL/KTW
Katown exceptions (34/36/44/45) byte-for-byte. Audit is additive and retains
third-party cores, claims, dated setup and other state content. Exact non-owner-
core token/comment equality, guarded hashes, backups and readback checked; second
pass changes nothing.

Owners now has Ownership / Cores/Claims categories. Transfer Cores defaults on
and applies to owner brushes, state editing, inspector and native source/field
owner changes; removes only the previous owner's core, adds the new owner's.
Disabled leaves core/claim sets intact. Cores/Claims lists every registered tag,
including landless nations. Green cores, yellow claims, blue ownership stripes;
core color takes precedence when both memberships exist. Left/right add/remove
cores; Shift-left/right add/remove claims. Middle-drag pans. Undo/Redo, Save,
overlay country snapshots, viewport cropping and PNG export remain integrated.
Defined nominal capitals outside ownership may be saved, as explicitly requested;
invalid capital IDs remain blocked. No automatic capital/ownership migration.

Validation: 224 tests pass, 10 Python files compile, map checks pass before/after;
real native UI/Undo with landless AAA passes, Save forbidden, zero callbacks and
4,225 native hashes unchanged. All repair/exception hashes rechecked. No game
launch. Full files and evidence: agent_configuration/memory/core_audit/README.md.

## 2026-11-27 - EaW spirit assets, attribution, source filters and credits

National-spirit catalog recursively reads DDS/TGA files from assets/eaw_ideas.
Both search dropdown and gallery share the minister exclusion rules. Gallery has
Mod / Vanilla / EaW checkboxes; choices persist for the session and synchronize
back to the dropdown. A copy of the user's sun badge appears in a separate
lower-left preview margin. It never modifies source or exported texture pixels.

Applying an EaW icon stages an exact native gfx/interface/ideas/eaw/<hash>/<path>
copy and sprite registration. Origin and original relative path survive reload.
Append asset filename, original gfx\interface\ideas\<path>, national-spirit
ID/name and destination to credits/EaW Credits.txt. Credits share atomic Apply,
Undo/Redo, enclosing Cancel, guarded Save and backups. Repeated identical uses
are deduplicated; existing human notes/encoding/newlines remain. Missing sources
and conflicting destinations fail atomically. Installer retains library, badge
and credits hierarchy. The credits file starts with a header and no fake uses.

Validation: 217 tests pass, four Python files compile, all 3,398 DDS/TGA source
images decode (five PSD working files are excluded). Native catalog has 2,219
selectable EaW assets and 4,420 total choices. Native Tk filter/search/select/
preview/Cancel passed with Save forbidden, no callback errors and 4,226 native
hashes unchanged. Diff checks pass; game not launched. Exact files, proof and
limits: agent_configuration/memory/eaw_spirit_assets/README.md.

## 2026-11-27 - Exclude minister portraits from national-spirit icon pickers

Both the sprite dropdown and Browse all icons gallery now use a filtered
spirit-icon catalog. Exclude dedicated minister/leader/portrait directories,
portrait and generic-political-advisor filenames, and the existing standard
65x67 small / 156x210 large portrait dimensions. This also excludes plain-named
old vanilla minister images and texture aliases. Case/slash differences are
normalized. Read image headers only and cache sizes per texture/draft version.
Full registration/preview/validation catalogs retain existing assignments.

Native audit: 3,617 registered entries -> 2,201 picker entries, 1,416 excluded;
KVK/KTZ minister pictures and vanilla Hjalmar Schacht/generic advisor entries
excluded, MCF_Grand_Airforce and german_advisors spirit art retained. No native
sources/drafts changed. Regression exercises mod/vanilla aliases, plain-named
portraits, real Tk dropdown/gallery/search/Apply, existing icon preservation,
image-draft invalidation and Undo. All 212 tests pass; three Python files compile;
git diff --check passes. No game assets changed; game not launched.
Exact files, classification limits and sources:
agent_configuration/memory/spirit_icon_picker.md.

## 2026-11-26 - Native script layout audit and existing-output repair

Audited 41 painter Python sources and direct CLI exporters. Shared Save now
formats changed structured containers after all span-based edits: actual tabs
per brace depth, multiline complex definitions/modifiers/bonuses, readable short
inline parameters/lists. Field insertion uses syntax depth. CLI migration,
character refactor and Koppen reapply include layout before output/audit hashes.
Non-Clausewitz/line-oriented formats keep their own writers. Exact token streams
including comments, quoted strings, values and order are invariant.

Repaired 180 proven painter-output files with guarded backups and independent
structure checks; second dry run proposes zero changes. Unresolved historical
records are not used to claim ownership. No semantic content changed. All 211
tests pass; 11 Python files compile; map validation passes before/after. Existing
and new spirit native UI Apply/Undo probes pass with Save forbidden and 4,325
native hashes unchanged. Game/CWTools not run. Global whitespace check still
reports inherited untouched portrait carriage returns. Exact paths, backup and
validation: agent_configuration/memory/painter_script_formatting/README.md.
## 2026-11-26 - National-spirit research and equipment bonus editors

Spirit editor now has separate Modifiers, Research bonuses and Equipment bonuses
tabs. Search research categories, equipment IDs/types and equipment stats; add,
update or remove values. Equipment instant/default setting loads existing flags,
defaults to immediate for new targets, and preserves explicit user choices.
Native documentation says default/no affects newly created equipment variants.

Catalogs follow effective mod/vanilla file overlays, including empty overrides
and replace_path. Current installation: 139 research categories, 393 equipment
IDs/types and 57 equipment stats, including module stats; metadata fields are
excluded. Existing unsupported/variable values remain unchanged unless edited.
Source writer patches only changed scalar leaves, including repeated bonus
blocks, and preserves other fields/comments/nested data. Older API calls leave
both bonus families untouched. Native writes share spirit Apply/Undo/Save.

Validation: seven focused regressions and all 204 painter tests pass; four Python
files compile. Real mapped AUR spirit UI loading/search/Add/Apply/Undo/Cancel
passed with live Save forbidden, no callback errors and 4,324 native sources
unchanged. No live spirits or game objects seeded. Game/CWTools untested.
Details/paths/sources: agent_configuration/memory/
spirit_research_equipment_bonuses/README.md and verification.json.

## 2026-11-26 - Complete vanilla modifier catalog and spirit filtering

Fixed national spirits hiding/rejecting army/air/production modifiers: engine
modifier categories are tooltip filters, not country-idea scope permissions.
army_core_defence_factor now appears as Division Defense on core territory and
can be applied. Synthetic military trait skill/stat-weight fields stay separate.

Catalog parser now expands all supplied parameterized Modified types entries,
isolates each documentation section's categories, preserves uppercase IDs and
merges duplicate templates. Carries display precision and Boolean metadata;
spirits accept documented yes/no as well as numeric game units. Custom mod and
vanilla definition overlays remain, including nested vanilla definition files.
All shared consumers receive the complete catalog; wonder help says categories.

Independent installed-documentation audit: all 4,528 vanilla IDs present in both
catalog and spirit picker (722 fixed + 3,806 generated from 42 template sections).
Total 4,581 with custom definitions and 12 military stat fields; spirit list
4,569. No built-in game definitions or live content were written. Detailed
coverage, files, primary sources and actual checks:
agent_configuration/memory/vanilla_modifier_catalog/README.md.

## 2026-11-26 - Symbol picker with small checkerboard background

Fixed the Flag library error "x1 must be greater than or equal to x0" when
opening symbol/background selection over Small checkerboard. The picker validated
the current background by rendering at 1x1; its supersampled 4px width could not
represent eight checkerboard columns. Validation now uses the existing 144x92
thumbnail dimensions, retaining validation before the modal window opens.

Changed country_ui.py and test_countries.py in legacy_of_kattail_painter/painter_data, plus
this MODLOG and memory/CURRENT_STATUS.md under agent_configuration.
No identifiers or game data changed. The mapped Tk regression opens and accepts
both galleries over both checkerboards with two symbols, preserving the green
second symbol's 2x horizontal stretch and the first symbol, and releases grabs.
Validation: python -B -m unittest discover -s legacy_of_kattail_painter/painter_data -p
'test_countries.py' passes all 31 tests; both changed Python files compile;
all 56 backgrounds render at the picker validation size. Scoped diff/whitespace
checks pass. No game test; this is a painter UI fix.

## 2026-11-26 - Imperium shared colors

Imperium elements can share a color, including unassigned gray. Removed Apply
and Save color uniqueness checks; IDs, state assignments and tooltips stay
independent. Dialog label is Map color. Ten focused tests pass, including
duplicate/gray Save/reload; three changed Python files compile. No native data
was changed or game test performed.

## 2026-11-26 - Generic Portrait Groups, species allocation and country picker

Added CHARACTERS > Generic Portrait Groups for all 101 reserved species slots,
plus Amphibian/Roqualian. Species names dynamically label IDs, including Altarian
61. Edit political ideology/gender and army/navy/operative/scientist gender pools;
add/replace uploads automatically create large and Ministermaker small TGAs.
Shared art updates countries; pool membership edits preserve unrelated per-tag
fields. Placeholders are never overwritten. Vacant pools persist in a small
draft-managed template catalog; native country blocks remain authoritative.

Species creation allocates its same-ID slot in the same Undo/Save operation.
Beyond 100, missing sprites register existing placeholder files. Defaults do
not depend on editable Species_0 art/pools. Country Setup now chooses a portrait
group, suggests the national species for new countries, and supports deliberate
override or native default. Apply adds the tag to its group, removing prior
country pools across portrait files without duplicate tag definitions.

Fixed 1,120 special-group portrait references: amphibian_species/roqualian_species
were reversed relative to the existing species_amphibian/species_roqualian sprite
registrations. Verified all 38 large sprites and matching small textures. Only
those prefixes changed in the live portrait file; 151 country blocks and all
original bytes otherwise retained. Existing Altarian placeholders/group retained;
no live country selection or new species was invented.

Validation: 192 tests pass (10 new), nine Python files compile; actual mapped
native Characters/group/country forms and generated previews/Cancel passed with
Save forbidden, no callbacks and 4,328 native sources unchanged by the probe.
Scoped code whitespace is clean. Global Git whitespace check flags the portrait
file's inherited CRCRLF endings on changed lines; exact byte comparison proves
the original line endings were retained. No game/CWTools test. Full files, IDs,
backup and audit: agent_configuration/memory/generic_portrait_groups/.

## 2026-11-25 - Katzenartig Imperium reusable elements and state mapmode

Added States > Katzenartig Imperium with the same reusable definition workflow
as cultures/species. New/Edit defines stable ID, name, unique RGB, and manually
authored immediate/delayed tooltips. Left-drag assigns whole states, right-drag
erases, Shift-click picks; Undo/Redo/Cancel/guarded Save preserve unrelated history.
Both definition databases expose the objects. Editing a definition updates all
assigned states. Hover previews substitute [FROM.GetName] and reveal long text
after 650 ms. State names, saved overlays and PNG export reuse existing controls.

Native mapmode, English localization and two scripted-localization dispatchers
are installed; assignments use lok_katzenartig_imperium_element in base state
history. No runtime world scan or inferred ownership/borders. Initial definitions
and assignments stay empty; the user's Schutzone Pegasien example is not seeded.

Validation: 169 painter tests pass, eight Python files compile, map validator
passes. Real mapped Tk New/Edit/paint/erase/Undo/shared-edit/timed-hover probe
passes with Save forbidden, no callback errors and 4,321 native hashes unchanged.
Scoped whitespace clean; global pre-existing data whitespace remains. No engine
or CWTools test. Exact paths, identifiers and audit: memory/
katzenartig_imperium/README.md under agent_configuration.

## 2026-11-24 - Trait database and commander randomizers

Added CHARACTERS / Trait database, grouped into Generals, Admirals, Political
advisors and Other unit traits. Reads installed vanilla plus mod unit/country
leader folders; shows source/status and optional overridden vanilla definitions.
Exact relative-path replacements and empty mod files shadow vanilla. No vanilla
files are written. Vanilla definitions are inspected or cloned under a unique
ID; clones resolve file-local constants. Existing mod definitions edit in place.
New definitions go into the family's existing lok_traits.txt, sorted by ID.
Their two English strings go into the distinct relative path
localisation/english/painter/traits_l_english.yml, sorted with UTF-8 BOM. The
character localizer leaves those trait strings in their own file, including
IDs sharing a character prefix. No production traits or lore were invented.

The trait editor supports named/ID modifier search, localized labels, categories,
numeric/yes-no values, add/update/remove, native modifier contexts and advanced
body editing. Uses installed modifiers_documentation.md and native/mod custom
modifier definitions. Handles both MODIFIER_ and MODIFIERS_ localisation keys,
tooltip aliases and known commander-size aliases; unresolved labels are derived
from their IDs. Nested conditions/effects and other authored fields survive edits.

Military role dialogs now offer level-based skill rolls and a count/mode control
for random vanilla traits. Skill rolls read active tables, bounds and level-up
defines; current vanilla policy is four starting base points plus three per
level above one (level 1–9, stats 1–10). Admiral maneuvering/coordination replace
land planning/logistics. The current level stays unchanged; trait stat bonuses
are not baked into the base roll. Literal mod define overrides and draft/Undo
changes are honored; unsupported Lua expressions fail rather than guess.

Random trait rolls use vanilla IDs present in the effective setup, generic
personality/earned traits, role/rank checks and explicit incompatibilities
(including zero-weight has_trait exclusions). Parent/conditional/country-
restricted, status and unavailable traits are excluded from the pool. Replace
mode replaces only eligible generic vanilla traits; Add preserves them. Custom,
injury/status and scripted traits remain. Field marshals can carry general
traits: 25 current mod examples include Pawtton with infantry_expert and
skilled_staffer. Rolls remain dialog-local until Apply; Cancel/Undo/Save are
coordinated with character/trait/localisation drafts and backup/conflict guards.

Caching avoids re-reading catalogs or redrawing an unchanged trait view, including
ordinary character stat edits. Measured hidden Tk: unchanged trait views
0.0001–0.0002 s, trait dialog 0.125/0.157 s, warm military role 0.110 s, skill
roll 0.024 s, trait roll 0.0044 s. One-time native catalog reads remain per launch.
There is no game runtime iteration or on_action added.

Files changed for this task (relative to mod root):

- legacy_of_kattail_painter/painter_data/trait_model.py (new)
- legacy_of_kattail_painter/painter_data/trait_ui.py (new)
- legacy_of_kattail_painter/painter_data/test_traits.py (new)
- legacy_of_kattail_painter/painter_data/character_model.py
- legacy_of_kattail_painter/painter_data/character_ui.py
- legacy_of_kattail_painter/painter_data/install.py
- legacy_of_kattail_painter/painter_data/README.md and MODLOG.md
- agent_configuration/memory/CURRENT_STATUS.md and DECISIONS.md
- agent_configuration/memory/plans/trait-database-randomizers.md

No live common/history/localisation/GFX files were written by this task. The
managed trait/localisation files are generated when the user creates and saves
a trait. Existing character/portrait edits from save_20261124_172934_590513 are
preserved. Fixed the field patcher to avoid producing new trailing whitespace
when appending to an inline block; no existing source file was reformatted.

Identifiers: new Python TraitStore, Trait, TraitWorkspace, TraitDialog and role
randomize_skills/randomize_traits controls; no new game IDs. Future trait IDs
are user-supplied, globally checked against vanilla/mod traits and localisation.
No public IDs renamed. New localisation keys are the trait ID and <ID>_desc.

Validation performed:

- `python -B -m unittest discover -s legacy_of_kattail_painter/painter_data -p 'test*.py'`:
  61 tests; ten trait tests cover overlays/empty files, role filtering, hundreds
  of seeded skill/trait rolls, caps/budgets, mod define drafts/Undo, incompatible
  traits, sorted writes/BOM/tokens, constant-safe clone, duplicate IDs, cache
  reuse, modifier UI, Apply/Cancel/Undo and fixture Save/reload.
- Hidden Tk on current data: all four trait categories, both origins and
  overridden filter, read-only vanilla inspection, modifier name/ID search,
  custom-tag/role behavior, skill/trait rolls, 1050x680 workspace and zero
  callback errors. 3,960 definitions, 1,695 active; category counts 84 generals,
  68 admirals, 1,543 political and 22 other unit entries (shared traits overlap).
  Catalog has 775 modifiers. No live save invoked.
- `python -B legacy_of_kattail_painter/painter_data/verify_real.py --mod . --output
  '<temporary diagnostics directory>'`: passed read-only source/map/draft/
  Undo/Redo/flags/field checks; all 10,864 source hashes unchanged. All 1,026
  mask renders pass. Four existing EUL/GAL/KKN/KTZ OOB brace errors remain.
- `python -B legacy_of_kattail_painter/painter_data/verify_characters.py`: historical snapshot
  check fails, as expected after the existing character save. Mismatches are
  interface/LOK_named_leader_portraits.gfx, characters_painter_data.json and
  characters_l_english.yml. The audit snapshot was not rewritten to hide this.
- Python compilation and new-file/scoped whitespace checks pass. Whole
  `git diff --check` still flags existing trailing whitespace in
  common/characters/LOK_eu4_import_characters.txt:35; left intact. Full diff/stat
  reviewed with existing unrelated state/character work preserved.

Sources: installed common/unit_leader/00_traits.txt:1–58 (native trait schema),
common/defines/00_defines.lua:1159–1163 (level-up count/weights), installed
common/unit_leader/*skills*.txt (bounds), modifiers_documentation.md:1797 and
4413 plus other modifier headings/categories; mod
common/modifier_definitions/lok_modifier_definitions.txt, local
vanilla_folders/vanilla_common/unit_leader/00_traits.txt and
how_to_add_a_dynamic_modifier.md. Live official wiki access returned HTTP 401;
no third-party engine rules were used.

Limits: this is a bounded editor roll, not full country/trigger/DLC simulation.
Modifier categories are displayed; raw body validation checks structure rather
than all engine scopes. No in-game/CWTools/screenshot validation. Restart the
painter; native trait/tooltip verification in a fresh game remains the next check.

## 2026-11-24 - Character performance and searchable localized selectors

Profiled native source operations without saving drafts. The main bottleneck
was character-localization collection: 87.6 million character-prefix comparisons
in the measured sequence. Replaced that scan with longest-prefix lookup.
File inventories, parsed files, localization per file, recruitment and native
trait/ideology catalogs are cached. Derived caches invalidate by changed source
category, including Undo/Redo, Cancel, discard, creation and deletion. Role fields
are patched together and unchanged character identity is skipped. Bounded image
caches retain decoded art and Tk images across unrelated stat/credit edits.

Same cProfile instrumentation on this workstation (seconds, single runs;
profiling overhead included, not a guarantee for other machines):

| Operation | Before | After |
|---|---:|---:|
| Apply character identity | 53.463 | 0.519 |
| Prepare character save | 29.209 | 0.199 |

Actual hidden-Tk measurements, without cProfile: existing-character open 0.338 s,
warm open 0.190 s, unchanged identity 0.0012 s, first role open 1.078 s (native
translation/catalog load), warm role open 0.131 s, apply military stats 0.0256 s,
refresh after edit 0.0338 s, portrait dialog 0.0904 s, small preview 0.0053 s.
An earlier synthetic role benchmark used role zero and is not presented as a
native military-role comparison; benchmark_characters.py now selects the actual
military role. All benchmark changes remain memory-only drafts.

Added shared ChoiceIndex/ChoiceBox/TraitChoices controls. All application
dropdowns now accept typing and show localized `Name (ID)` when available, sorted
alphabetically by displayed name with ID tie-breaks. Search checks both fields,
ignores case/accents, offers fuzzy matches, and highlights the closest/exact ID
without reordering the list. Popup lists retain typing focus and support mouse,
arrow keys, Enter, Tab and Escape. All choices remain scrollable. Names that
collide require selecting their distinct IDs. Trait selection is localized
multi-select. Selected labels never become game script IDs. Country/portrait/tag
filters, roles, ideologies, gender, slots, map modes, state species/cultures,
owners and flag targets use the same control. Source/palette/emblem lists also
search both names and IDs; typing in a list transfers into its search field.
Native trait translations are read from installed English localisation only
as a fallback to mod strings. Missing localisation retains the code. No game
localisation, sprites, portraits, character IDs or map data changed in this task.

Files changed (relative to mod root):

- `legacy_of_kattail_painter/painter_data/model.py`, `character_model.py`, `character_ui.py`,
  `painter.py`, `install.py`, new `select_ui.py`, `test_selectors.py` and
  `benchmark_characters.py`.
- `legacy_of_kattail_painter/painter_data/README.md`, `MODLOG.md`.
- `agent_configuration/memory/CURRENT_STATUS.md`, `DECISIONS.md` and
  `plans/character-performance-selectors.md`.

Identifiers: no game IDs changed. New Python controls are Choice, ChoiceIndex,
ChoiceBox and TraitChoices. Stored values retain native IDs such as `LAU` and
`harsh_leader`; visible labels are `Laurandar (LAU)` and
`Harsh Leader (harsh_leader)`. No `trait_` prefix is invented for native IDs.

Validation:

- `python -B -m unittest discover -s legacy_of_kattail_painter/painter_data -p 'test*.py'`:
  51 tests, including typing/code mapping, fuzzy/diacritic matching, duplicate-name
  grouping, popup keyboard/cancel, nested drafts and targeted cache invalidation.
- `python -B legacy_of_kattail_painter/painter_data/benchmark_characters.py --profile`:
  memory-only timings and 2,795 loaded source snapshots unchanged.
- `python -B legacy_of_kattail_painter/painter_data/verify_characters.py`: original migration
  audit still passes (2,869 paths, 1,408 original asset hashes, 51,295 authored
  English values, 284 characters, 2,565 portrait pairs).
- `python -B legacy_of_kattail_painter/painter_data/verify_real.py --mod . --output
  '<temporary diagnostics directory>'`: map/state draft, Undo/Redo, flags and
  source fields pass; all 10,863 source hashes unchanged. Existing four OOB brace
  errors remain. All 1,026 emblem/size renders pass.
- Actual native Tk: country name/ID typing and nation/unrecruited filters,
  localized Harsh Leader suggestions, stat edits, parent Cancel, portrait/tag
  selection, small generation, map palette/owner/source searches, 1050x680 layout;
  no callback exceptions and no source writes.
- Python compilation of all eight changed/new Python files; Git diff/check/stat
  and new-file whitespace review. No source-data migration required.

Limits: initial native catalogs still require one read per launch. External
source changes require reload and remain guarded at Save. No in-game or screenshot
validation. Existing missing portrait references and game diagnostics are unchanged.

## 2026-11-24 - Character workspace and Ministermaker

Added MAP/CHARACTERS main tabs. Characters has a full-width, virtualised large
portrait gallery sorted by localised names, nation grouping/filter and a section
for the 12 characters without undated starting recruitment (284 total).
Character drafts edit identity/name/description/credits, starting recruitment,
repeated native roles, traits/stats and advanced role fields. Dated/conditional
history and unknown fields are preserved. Portrait definitions are independent
large/small pairs with three-character tags, credits/notes and multiple linked
variants; native civilian/army/navy slots can choose separate pairs. New portrait
pairs can be created and assigned from the character dialog. Cancel/Undo apply
to nested edits; Save guards text, new files, image imports and deletions together.

Generate small portrait reproduces the supplied external Ministermaker main
`ministermaker.py`: 37x51 resize, 5-degree rotation, centred transparent 65x67
canvas, original border at (8,1). Its exact border is bundled, SHA256
`6a505780b8c3cd758416393c4eb0d56195d697d6a877c3a8358f47f6d9dec0f2`.
Verified output pixels against the supplied script using a deterministic image;
the external directory was not modified. The separate Test/ bulk variant and
the mod's different root minister_border.png are not used by the new generator.
The preview stages on Apply; Save writes a TGA with backups.

Applied the reviewed migration: 726 large/source assets and 682 small assets
moved to leaders/large_portraits and leaders/small_portraits, respectively.
All 1,408 original byte hashes match. Grouped LOK_named_leader_portraits.gfx by tag,
preserved animation fields, updated all moved-path references, created 42
derived small images and reused two authored small images. Consolidated native
character strings into alphabetic tag/neutral-name sections with localised-name
ordering and an UNASSIGNED section. All 51,295 English key/value pairs remain
exactly preserved, including authored descriptions/tokens. UTF-8 BOM retained.

Identifiers: no character IDs renamed or recruitment/roles changed. Fixed the
conflicting CAT Elwin small sprite by using its expected `_Small` ID. Added
large aliases `GFX_portrait_PLR_Lenagahn` and `GFX_portrait_PLR_Vesbuncchi`,
preserving legacy spellings. New authored characters use zz_painter_characters;
portrait notes/credits/tags/variant links use characters_painter_data.json v1.
No state, province, region or binary map topology edits belong to this task.

Backups: initial migration `backups/save_20261124_155821_493637/`; final derived
images `backups/save_20261124_161345_640711/`. Post-move checking caught an initial
thumbnail overwrite of two authored small files (KTZ_Kaiser_Kattail_Neither and
PLR_Vesbuncci). Both were restored byte-for-byte from backups. The refactor now
reuses existing small art before deriving, refuses original-asset hash changes,
and allocates a different destination rather than overwriting unrelated files.
This is covered by regression tests. Restore provenance is in the audit.

Files: exact source paths and before/after hashes are in
`agent_configuration/memory/plans/character-refactor-audit.json`;
`character-workspace-files.txt` in that directory adds implementation/docs paths.
The two older root portrait tools received canonical-path updates only.
Concurrent state-history/importer/validator work was preserved separately.

Validation actually performed:

- `python -B -m unittest discover -s legacy_of_kattail_painter/painter_data -p 'test*.py'`:
  42 tests pass, including lossless grouping, repeated roles, variants, recruitment,
  exact Ministermaker pixels, Save/reload, binary rollback and absent-file Undo.
- `python -B legacy_of_kattail_painter/painter_data/verify_characters.py`: passed all 2,869
  migration output paths/backups, 1,408 original hashes, 51,295 exact English
  values, 284 identities/recruitments/roles, 2,565 pairs and Save idempotence.
- `py_compile.compile(..., doraise=True)` for all 12 changed Python files:
  passed, bytecode redirected outside the workspace.
- `verify_real.py` after migration: 1,902 states, 198 histories, 4,191 scripts;
  342 flat masks/1,026 renders; 10,863 source hashes unchanged by testing.
- Actual `loc_analyzer.main()` baseline/post-migration runs with report-only
  output redirected to temporary files: identical 2,285 missing-key sets, no
  new missing keys. Root diagnostic file was not rewritten.
- Hidden native Tk: both main tabs, 284-character gallery, name/nation sorting,
  12 unrecruited, Pawtton editor, 2,565-pair gallery/tag filter, widths at 1500x900
  and 1050x680, Generate button/previews, Apply/Save/reload and Cancel passed.
- Git diff/check/stat review and per-file review; no relevant whitespace errors.
- Searched 4,231 active native script files: no stale moved-asset references.
  All 44 generated/alias sprite IDs are globally unique. Applying a character
  without changing its primary country preserves multiple native recruitments.
- `python -B agent_tools/validate_map.py`: only the two previously documented railway
  non-neighbor links at lines 893-894. No map inputs changed by this task.

Removed trailing whitespace outside two regrouped localisation strings so the
complete diff check passes; quoted values/BOM/newline style are unchanged.
Backup: `backups/localisation_whitespace_20261124_161919_026487/`.

Uncertainties: five generic large textures and ten character large sprite
references were already unresolved in the available indexes (listed in audit).
No replacement art or lore invented. Four pre-existing EUL/GAL/KKN/KTZ OOB brace
errors remain. No game or CWTools validation, no screenshot inspection. Restart
the painter to load the new tabs. Next validation is an in-game portrait/role
check; there is no remaining editor implementation blocker.

## 2026-11-24 — Species invariant, boundaries and region scopes

Equal majority/minority species automatically clears the minority to 1000.
This includes Diverse (0), direct state forms, paint brushes, loaded source,
raw source edits and pre-save validation. Majority 1000 is rejected because
it represents None. Existing identical pairs in states 447, 888 and 1040 were
corrected with byte-preserving backups at
`backups/save_20261124_104605_259819/`; only the three minority values changed.
Runtime variables and game identifiers were retained; no new game IDs added.

Added independent boundary checkboxes for Province (1 px), State (2 px) and
Strategic region (3 px). Width is measured after zoom, not in source-map pixels.
Boundaries are display-only, cached for the current zoom and off by default.
Added State/Strategic region scope for culture, majority, minority and owner
brushes. Scope uses the clicked province's actual region. Region changes group
as one undo action, deduplicate a drag, and roll back on partial edit failure.
Split states refuse regional painting before any edits; no spillover is allowed.
The current 413 strategic regions have no split states or duplicate memberships.

Validation commands from the repository root:

```powershell
python -B -m unittest discover -s legacy_of_kattail_painter/painter_data -p test_painter.py -v
# All 24 tests passed. New coverage: duplicate species (including 0), raw-source
# save repair, region membership/ownership/demographics, one-action undo/reload,
# drag exclusions, split states, batch rollback and exact 1/2/3-pixel boundaries.

python -m py_compile legacy_of_kattail_painter/painter_data/model.py legacy_of_kattail_painter/painter_data/painter.py legacy_of_kattail_painter/painter_data/demographics.py legacy_of_kattail_painter/painter_data/test_painter.py
# Passed; PYTHONPYCACHEPREFIX redirected bytecode outside the repository.

python -B legacy_of_kattail_painter/painter_data/verify_real.py --mod . --output C:\Users\elowi\AppData\Local\Temp\lok-painter-boundaries-verification
# Passed hidden Tk controls/undo/redo/fields/flags; all 1,026 mask-size renders
# succeeded and 10,786 source hashes stayed identical during these UI-only tests.
# Same four pre-existing OOB brace errors: EUL/GAL/KKN/KTZ.

python -B agent_tools/validate_map.py
# Before and after: same non-neighbor railway errors at lines 893 and 894
# (20839/20841 and 20841/19461). Map inputs were not changed.

git -c core.fsmonitor=false diff --check
git -c core.fsmonitor=false diff --stat
git -c core.fsmonitor=false diff
# Whitespace passed; complete diff reviewed, including minority-only state edits.
```

Additional actual-data Tk checks passed all independent toggles and combinations,
all eight map views, 1500x900 and 1050x680 layouts, region 1 painting exactly its
five member states, grouped undo/redo, and raw source auto-repair. Test painting
was not saved to the live mod. Loaded state records all satisfy the invariant.
Scope/boundary membership is a startup snapshot: restart after topology edits.
No game launch or screenshot inspection is claimed.

Exact changed/new repository paths for this task:

```text
history/states/447-State_447.txt
history/states/888-Mount Lisejr.txt
history/states/1040-Timothia.txt
legacy_of_kattail_painter/painter_data/demographics.py
legacy_of_kattail_painter/painter_data/model.py
legacy_of_kattail_painter/painter_data/painter.py
legacy_of_kattail_painter/painter_data/test_painter.py
legacy_of_kattail_painter/painter_data/README.md
legacy_of_kattail_painter/painter_data/MODLOG.md
agent_configuration/memory/CURRENT_STATUS.md
agent_configuration/memory/DECISIONS.md
agent_configuration/memory/plans/painter-boundaries.md
```

## 2026-11-24 — Persistent painting and applied state migration

Implemented Save/Ctrl+S for edited text sources, byte-level external-edit guards,
backups, atomic per-file replacement and rollback for write failures. Installed
source_io.py and updated the optional installer. Save includes arbitrary source
drafts; flags remain session-only. A painter .gitignore excludes backups/bytecode.

The Paint sidebar now lists named cultures/species/countries with RGB swatches.
Culture supports Set/Add/Remove; species has Majority/Minority selection plus
No minority (1000). Click/drag changes entire states. Shift-click picks without
painting the rest of the gesture. Inspection no longer replaces the paint palette
during a stroke. State parsing is cached to avoid reparsing all state histories
for every preview refresh.

Colours come from LOK_culture_map_mode.txt and LOK_species_map_mode.txt. Species
minorities render as diagonal bands; majority/minority edits preserve the other
field. Multiple cultures blend their defined colours. Culture 102 has no source
colour and is labelled with neutral grey. Current choices: 102 cultures, 61
majority species, 62 minority choices including None. All assigned IDs have RGB.

Applied 1,655 initial startup statements to 1,902 state histories. Removed those
startup statements; preserved culture-group arrays, country species ideas,
runtime containers, derived-modifier setup, later gameplay effects and all
unrelated statements. Initial demographics including ordered three-culture
states 894-897 match the pre-migration baseline exactly.

Original 1,903 sources are backed up under
`backups/migration_20261124_101441_420939/`. The delimited blocks preserve state
text outside the insertion, existing closing-line indentation, BOM and newlines.
An additional formatting backup is under `backups/save_20261124_101603_545214/`.

Commands/results from the mod root:

```powershell
python -B -m unittest discover -s legacy_of_kattail_painter/painter_data -p test_painter.py -v
# Passed all 16 tests: existing parser/isolation/migration/flag checks plus
# persistent save/reload, stale-source rejection, rollback, applied migration,
# source BOM/newlines and exact defined-colour/stripe pixels.

python -m py_compile legacy_of_kattail_painter/painter_data/painter.py legacy_of_kattail_painter/painter_data/model.py legacy_of_kattail_painter/painter_data/demographics.py legacy_of_kattail_painter/painter_data/source_io.py legacy_of_kattail_painter/painter_data/migrate_state_setup.py legacy_of_kattail_painter/painter_data/install.py legacy_of_kattail_painter/painter_data/test_painter.py
# Passed; PYTHONPYCACHEPREFIX redirected bytecode to temporary storage.

python -B legacy_of_kattail_painter/painter_data/migrate_state_setup.py --mod . --output C:\Users\elowi\AppData\Local\Temp\lok-painter-migration-20261124
# Dry run staged 1,903 files. Reviewed all state insertions mechanically and
# compared surviving startup AST/effect ordering against the originals.
python -B legacy_of_kattail_painter/painter_data/migrate_state_setup.py --mod . --output C:\Users\elowi\AppData\Local\Temp\lok-painter-migration-20261124 --apply
# Applied after all source/stage hash checks. Subsequent canonical block
# formatting preserved all original state text outside the demographic section.

python -B legacy_of_kattail_painter/painter_data/verify_real.py --mod . --output C:\Users\elowi\AppData\Local\Temp\lok-painter-editing-verification
# Passed actual-data demographics, undo/redo, source filters and flag controls;
# 1,026 mask-size renders and 10,786 unchanged hashes during unsaved UI tests.
# Reported the same 4 pre-existing OOB parser errors (EUL/GAL/KKN/KTZ).

python -B agent_tools/validate_map.py
# Before and after: same 2 failures, railways.txt:893 (20839/20841) and
# :894 (20841/19461), both non-neighbor jumps. No map inputs changed.

git diff --check
git diff --stat
git diff
# Whitespace check passed; complete source/metadata diff reviewed. All 1,902
# state insertions checked against original bytes and baseline demographics.
```

Additional inline Python/Tk checks passed: palette-backed culture painting,
independent majority/minority brushes, minority clearing, Shift-pick drag
suppression, Save/reload in disposable fixtures, actual province painting and
undo/redo in real data without saving, all eight views, all workspace tabs and
scrollable forms at 1500x900 and 1050x680. All migrated state definitions were
checked for unique complete blocks and valid assigned colour IDs. No
map/localisation/graphics files changed. Exact paths: project memory's
plans/painter-editing-files.txt.

No usable CWTools executable or screenshot helper was available. State-history
syntax follows the local State modding reference (History section) and native
271-ethiopia.txt variable effects. Live wiki access failed. No in-game validation
is claimed; earlier initialisation timing needs a fresh-campaign check.

## 2026-11-24 — EU4 interface styling

Replaced the forced dark `clam` theme and banner with native ttk controls,
compact Undo/Redo/Discard, Paint/View and zoom tools. Matched the EU4 painter's
left sidebar, section typography, spacing and `#1e1e1e` map canvas. Sources and
scrollable state setup share sidebar tabs; map, source fields and flags retain
their workspace tabs. Map inspection opens state setup automatically. Flag
previews fit narrow panes while preserving aspect ratio and native image sizes.
The application still keeps all drafts in memory. No game identifiers changed.

Validation commands:

- `python -m py_compile legacy_of_kattail_painter/painter_data/painter.py` — passed; bytecode
  redirected outside the repository using `PYTHONPYCACHEPREFIX`.
- `python -B -m unittest discover -s legacy_of_kattail_painter/painter_data -p test_painter.py -v`
  — all 11 tests passed.
- `python -B legacy_of_kattail_painter/painter_data/verify_real.py --mod . --output "$env:TEMP/lok-painter-ui-verification"`
  — passed real-data UI/drafts/undo/redo/filter/flag checks, all 1,023 mask-size
  renders, and 10,786 unchanged game-source hashes. Four existing OOB brace
  errors remain, as documented below.
- Additional Python/Tk checks exercised all three workspace tabs, state/source
  navigation, all eight map views, state-form scrolling and flag-preview sizing
  at 1500x900 and 1050x680. Native `vista` theme remained selected. Preview sizes
  were 492x312 and 391x248 respectively.
- `python -B agent_tools/validate_map.py` — failed on the two previously documented
  railway non-neighbor links at lines 893-894; map inputs were not changed.
- `git diff --check`, `git diff --stat`, `git diff` and `git diff --no-index
  --check -- /dev/null legacy_of_kattail_painter/painter_data/painter.py` — reviewed; no
  whitespace errors. The painter directory was already untracked, so ordinary
  Git diff omits its files; the full painter source was separately reviewed.

Desktop screenshot inspection was unavailable (`CODEX_CLI_PATH` helper error).
Tk controls/layout were checked programmatically; no screenshot or in-game
validation is claimed. Restart the painter to load the updated interface.

## 2026-11-24

Requested: first read-only HOI4 painter, fields for mod-specific content, a flag
maker using tintable white Stellaris masks and a single-colour background, all
under `legacy_of_kattail_painter/painter_data` in the mod root. User additionally authorised
experimental migration of state culture/species into state files and noted Git
version control.

Route: standalone Python/Tk with Pillow/numpy, reading source data. No source
writers in the application. A separate staging generator and hash-checked
installer handle the authorised migration experiment. No game assets bundled.

Observed source: 1,902 states, 181 country histories, 4,154 script files, 341 flat
Stellaris/Gigastructures mask choices. Dimensions from native mod TGA flags:
82×52, 41×26, 10×7. EU4's loader is not imported because it writes lazy caches.

The mod's state demographics were not native database keys: cultures use
`state_cultures`, majority species uses `species`, and minority uses `minority`
with sentinel 1000. Country species ideas are distinct and remain untouched.
Four freeport states (894–897) have cultures [17, 67, 2]; preserve all three.

Migration stage moves 1,655 initial startup statements to 1,902 state files;
1,903 source files affected including the original startup file. Runtime
variables/arrays remain compatible with consumers. No live source files edited.
Original hash checks prevent applying a stale stage. The complete diff and
per-state initial snapshot are included in `migration_patch/`.

Validation: 11 fixture tests pass, covering ordered cultures/conditions/minorities,
read-only isolation, undo/redo, arbitrary fields, repeated edits, path confinement,
unknown-effect rejection, migration preservation and tintable flat masks. Real
data verification is recorded separately in `verification/verification.json`.
Hidden Tk checks passed; all 1,023 mask/size renders succeeded and 10,786 source
file hashes remained identical. Four existing OOB files have excess closing
braces; they stay accessible through raw source. No OOB repair was attempted.
Independent staged-file checks preserve all original state content outside the
new sections and match the original evaluated demographics. Disposable install
checks verified all 1,903 backups and installed bytes, and rejected stale input
before writes. The installer uses Python because local PowerShell execution
policy rejected .ps1 execution; no policy or registry setting was changed.

Limitations: staged values use undated initial ownership/core history and observed
startup expressions, not a full HOI4 VM. Other startup files/scripted effect calls
and changed initialisation timing require engine validation. No modded launch,
game input takeover, commit, PR or publishing performed. The live mod path is
outside writable roots, so direct installation was unavailable in this session.

Next action: install the folder; optionally apply the reviewed migration using
the installer; run the painter. Validate the migration in a fresh offline game
and inspect relevant logs before accepting it.


## 2026-11-24: Painting performance

User request: optimize painting, consulting the EU4 painter. Profiled native
state brushes, inspection and redraw separately. Writes/inspection were roughly
1-2 ms for normal brushes; full-resolution map reconstruction dominated latency.
The wonder view also called its catalog lookup per province, repeatedly checking
the filesystem. No game definitions/maps were changed by this task.

Implementation files:
- legacy_of_kattail_painter/painter_data/model.py: optional display-size/viewport map rendering,
  cached sampled province IDs, per-state palettes, bounded deterministic color
  cache, static-layer palettes and source-sensitive country-color cache. Reuse
  validated parses for catalog editing; identical replacements skip validation.
  Viewport boundaries carry a three-pixel incoming halo to preserve thickness.
- legacy_of_kattail_painter/painter_data/painter.py: render visible canvas plus 128 px margin,
  reuse Tk map image/item, refresh when panning/scrolling/resizing leaves that
  margin, and cache/cull wonder icons. Paint events apply immediately, skip
  repeated states, and coalesce only rendering/inspection into a 25 ms frame;
  mouse release flushes pending feedback. Existing Undo grouping is preserved.
- legacy_of_kattail_painter/painter_data/demographics.py: check required native file existence
  once per session, reuse validated draft parses, and calculate the startup
  insertion offset from edits rather than reparsing the entire file to find it.
- legacy_of_kattail_painter/painter_data/test_painter.py: six regression tests for exact layer/
  stripe/zoom/crop pixels, boundary halos, color/owner/demographic cache changes,
  complete drag application and release flush, validated-parse invalidation,
  and batched wonder placement preserving unrelated state/startup scopes.
- Documentation: README.md, PLAN.md, and existing CURRENT_STATUS.md/DECISIONS.md.

Reference inspected read-only:
C:/Users/elowi/Documents/Paradox Interactive/Europa Universalis IV/mod/LegacyOfKattailEU4/tools/culture_painter/culture_painter.py
Methods schedule_tree_refresh (10669), schedule_render (11003), render (11009),
visible_box, view_moved, province_colour_lut and map_rgb. Its useful
patterns are viewport sampling before coloring, delayed refresh and reuse of the
Tk image. The EU4 module was not imported or modified (it can write caches).

Same-process warm redraw comparison, native Tk mapped at alpha zero, 25% zoom,
4096x3072 source, four repeats with the first discarded. The comparison loads
the prior full-map map_image/country_colours implementations from Git into a
scratch Python namespace; it includes the existing wonder branch. Both versions
use the now-cached native catalog existence checks, so the wonder comparison is
conservative; the old repeated filesystem-check penalty is excluded. No profiler
was active in this comparison. Median full-map -> viewport redraw:

| View | Before ms | After ms | Ratio |
| --- | ---: | ---: | ---: |
| Culture | 170.44 | 17.75 | 9.6x |
| Species | 281.82 | 26.27 | 10.7x |
| Owners | 251.32 | 25.75 | 9.8x |
| Wonder | 211.37 | 15.64 | 13.5x |

Separate native edit/inspect/render warm medians (ms): culture .86/.40/14.87,
species .87/.37/23.28, owners .79/.41/23.12, wonders 37.17/.33/15.86.
Wonder placement still validates the large native startup source; rendering is
batched but source validation is retained. Measurements depend on hardware,
viewport size and cache warmth and do not include the queued frame delay.

Validation actually performed:
- python -B -m unittest discover -s legacy_of_kattail_painter/painter_data -p 'test_*.py':
  67 passed (8.975 s on the final run).
- python -m py_compile for model.py, painter.py, demographics.py and
  test_painter.py, with PYTHONPYCACHEPREFIX in Temp: passed.
- Native readonly Python/Tk probe: all nine views at zoom 1.6, panning, all three
  boundaries separately covered by fixtures and jointly in native UI, with exact
  comparisons against full-resolution NEAREST resize/crop. Actual UI paint,
  queued feedback, release, Undo/Redo, discard/reset and fit passed. Tk Save was
  disabled; all 14,521 tracked native script/localisation/map/DDS/TGA SHA-256
  hashes remained unchanged. First attempted probe had an overly strict test
  assumption that requesting the same pan position must queue a redraw; fixed
  the probe to move the viewport, then completed the checks. No UI defect was
  attributed to that assertion.
- The fixture caught Pillow nearest-neighbor ties at a noninteger ratio; sampling
  now resizes 1-D coordinate ramps with Pillow to match its RGB sampling exactly.
- git -c core.fsmonitor=false diff --check for the four Python files: passed.
  Full relevant diffs reviewed, including preserved earlier catalog-editor work.
- python -B agent_tools/validate_map.py: the same two existing railway errors at
  lines 893-894 (20839/20841 and 20841/19461). Map sources were untouched.

No identifiers, game variables, sprites or runtime scripts were added/renamed by
this optimization. No new files, disk caches, native data writes, game launch,
CWTools run or screenshot-based appearance review. This rendering/painting
validation does not complete the separate catalog-authoring Save/reload milestone.


## 2026-11-24: Native country authoring

User request: working country create/edit, ideology popularities/pie, native
ideological names and flags with bulk actions/DEF helpers, linked party leaders,
starting technologies/spirits, capital map selection, stability/war support,
laws, national attribute/species, recolorable common flag patterns and reusable
imported emblems. Follow-up: country species belongs in country history when
possible. Implemented on the existing Painter-Test branch without committing or
changing live game data. Earlier unrelated working-tree changes are preserved.

Tool files changed:
- legacy_of_kattail_painter/painter_data/country_model.py (new implementation module): native
  country/ideology/technology/idea catalogs, source-preserving writers, exact
  popularity validation, flag patterns/TGA exports, native reusable emblem import,
  leader recruitment/promotion and country history/startup coordination.
- legacy_of_kattail_painter/painter_data/country_ui.py (new implementation module): COUNTRIES
  workspace, seven country tabs, live popularity pie, name/flag bulk actions,
  17 flag patterns, leader quick-add, native spirit/modifier editor and virtual
  vanilla/mod icon browser. All selectors use shared name/ID search controls.
- legacy_of_kattail_painter/painter_data/test_countries.py (new tests): 13 country authoring
  regressions over disposable native-schema fixtures.
- legacy_of_kattail_painter/painter_data/painter.py: workspace integration, Owner palette and
  source-library entry points, capital map handoff/Escape, live country/name/
  picker refresh and a route from the older session flag sketches.
- legacy_of_kattail_painter/painter_data/model.py: refresh registration/history/file indexes
  from native drafts after create/Apply/Cancel/Undo/Redo; detect duplicate tags
  and duplicate country history sources instead of silently choosing one.
- legacy_of_kattail_painter/painter_data/install.py: include the new tool modules/tests.
- Existing README.md, PLAN.md, agent_configuration/memory/CURRENT_STATUS.md
  and agent_configuration/memory/DECISIONS.md document the workflow.

Game write destinations (on user Save only):
- Existing common/country_tags/00_countries.txt for new tag registrations.
- Existing registered common/countries/<file>.txt and country history filename;
  new countries use common/countries/TAG.txt and history/countries/TAG.txt.
  Existing colors.txt overrides are updated where present.
- Existing localization owners for each name/DEF key; newly introduced country
  keys go in localisation/english/countries/KUS_l_english.yml. Names retain normal
  TAG_ideology and TAG_ideology_DEF keys plus the base TAG/TAG_DEF fallbacks.
- Native gfx/flags[/medium|/small]/TAG[_ideology].tga, RGB, 82x52/41x26/10x7.
- Existing common/ideas/lok_misc_ideas.txt, localisation/english/global/LOK_ideas_l_english.yml
  and interface/LOK_idea_icons.gfx for new user spirits; existing spirits edit their
  current definition/localization owners. Icon selection preserves the old sprite
  when unchanged; changed/new icons get a native GFX_idea_<idea_ID> registration,
  reusing the chosen game texture and frame count.
- Native common/characters/TAG - characters.txt and existing English character
  localization for quick-created leaders. Existing characters gain only the
  necessary country_leader role; other roles/portrait slots remain. Country
  history receives recruit_character and explicit subtype-aware promote_character.
- Native gfx/interface/flags/emblems/lok_flag_emblem_<user_stem>.dds and existing
  interface/LOK_miscellaneous_icons.gfx for reusable masks (GFX_lok_flag_emblem_<user_stem>).
  DDS is uncompressed RGBA, not claimed to be DXT-compressed. EU4 emblem_sources
  PNGs and existing Stellaris masks are read directly without importing EU4 code.
- Existing common/on_actions/LOK_on_actions.txt receives native guards respecting
  history choices. Species ideas and attribute ideas are written in country
  history with lok_country_species_defined_in_history and
  lok_country_attribute_defined_in_history flags. These are game-consumed flags,
  not metadata files. The guards preserve the existing defaults for untouched
  countries; they do not migrate every country's old setup automatically.
  Existing attribute add_tech_bonus bodies are guarded and copied verbatim to
  scoped tag blocks when applicable, avoiding a stale nuclear/computing bonus
  after changing attribute. No new recurring or world-wide loops are introduced.

No country, flag, emblem or spirit painter JSON/override/cache files are generated.
There are three new Python tool/test modules, not new game-data sidecars. The
country quick-add flow does not write the legacy character metadata JSON. The
separate full character editor remains its existing feature/workflow.

Important behavior and preservation:
- Popularities must be finite, nonnegative and total exactly 100 (Decimal).
- New countries default to volunteer_only/civilian_economy and a native base flag
  in the selected map color unless a flag is supplied. Three-character uppercase
  alphanumeric tags must start with a letter; collisions/orphan histories reject
  before writing. No states are automatically transferred by choosing a capital.
- Bulk undefined names preserve intentional empty authored strings; name and DEF
  are filled independently. Missing names can inherit base values. Existing
  intentional blank base names (e.g. placeholder countries) remain editable.
- Bulk undefined flags preserves explicit ideology flags; new/imported/generated
  flags always write all three sizes. Patterns/emblem colors are editable session
  parameters; saved flags are flattened TGA files, without recipe metadata.
- New techs enter the first unconditional block and existing techs keep their
  positions relative to equipment variants. Dated/DLC branches and unrelated
  history/election fields remain. Conditional setup is not simulated in the UI.
- Spirit edits preserve on_add/conditions, nested modifier blocks and unchanged
  nonnumeric custom_modifier_tooltip fields. New numeric effects must support
  country scope. Reused vanilla icons have their own native sprite alias when
  needed, so an overridden vanilla alternative can still be selected.
- Accepted country forms flatten nested draft actions into one Undo. Cancel and
  failed multi-file writes restore the draft set; native indexes refresh too.

Primary local references inspected:
- Installed game documentation/effects_documentation.md: add_country_leader_role
  (line 986), promote_character (5150; subtype required for multiple roles),
  recruit_character (5697), set_popularities (7542; exactly 100), set_technology
  (7807). Installed path: C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV.
- history/countries/LAU - EU4 import.txt and KTN - Katteneiland.txt for undated
  country setup, repeated tech blocks and equipment-variant ordering.
- common/ideas/_manpower.txt, _economic.txt, 00_lok_economy_laws.txt,
  lok_attributes_ideas.txt (specialty category, line 2), lok_species_ideas.txt,
  lok_misc_ideas.txt, interface/LOK_idea_icons.gfx and countries_l_english.yml.
- Existing LOK_on_actions.txt country attribute setup (1556 onward) and country
  species setup (1611 onward); native trigger definitions for initial classifiers.
- EU4 agent_tools/culture_painter/culture_painter.py background renderer around 4102
  and CountryDialog pattern list around 7909. Read-only comparison; no EU4 imports
  or writes. Existing IZW_emblem.png, ROQ_emblem.png and TAK_emblem.png verified.

Validation performed:
- python -B -m unittest discover -s legacy_of_kattail_painter/painter_data -p 'test_*.py':
  80 tests passed in 9.332 s on the final run.
- python -m py_compile country_model.py, country_ui.py, test_countries.py,
  painter.py, model.py and install.py, with PYTHONPYCACHEPREFIX in Temp: passed.
- All 198 existing country histories read without errors; 273 native tags indexed.
- Native mapped Tk (alpha zero), with live Save disabled: country list, all seven
  tabs, popularity/name/DEF/undefined copying, native flag import/all/undefined,
  17-pattern design/tint/reusable emblem, map capital pick and Escape, new leader
  recruitment/promotion, spirit authoring, 3,608 vanilla/mod icon entries and lazy
  visible thumbnails. Whole-country Apply, one-step Undo/Redo, new-country Cancel
  and Owner-brush selection passed. Country edits staged 43 native paths in the
  combined UI probe; no JSON/editor-data path. All 14,521 checked native source/
  localization/map/TGA/DDS hashes stayed unchanged. A first-display blank country
  list was discovered and fixed with a Map/idle refresh; final check shows all
  273 rows, and 274 after a temporary new country draft.
- Follow-up native guard probe: changing LAU's attribute/species left all other
  197 country law setups unchanged in the initial-setup evaluator. Verified the
  generated scoped native attribute bonus and preservation of PTQ's authored
  nonnumeric spirit tooltip/icon. No live Save.
- Full disposable Save/reload through the same prepare_save/backup path: 20 native
  files, complete ideological names/DEFs, all flag sizes, leader and portrait,
  spirit/icon, techs, popularity, laws and capital verified after a fresh World.
  UTF-8 BOM retained; no legacy character metadata file created. This complements
  fixture tests for rollback/collision guards, source preservation and native
  species/attribute startup handling.
- Scoped git diff --check passed for tracked code; new modules/tests were checked
  explicitly for trailing whitespace. Relevant diffs reviewed; package manifest
  includes the new modules. No new user/lore data was installed in the live mod.
- python -B agent_tools/validate_map.py still reports only the existing two railway
  jumps on lines 893-894 (20839/20841, 20841/19461). Map files were untouched.

No game launch, CWTools run or screenshot-based visual review. Static/Tk checks
are not proof of all campaign scripts/conditional history outcomes. Existing
separate catalog-authoring follow-up from the preceding task remains separate.


## 2026-11-24: Visual flag background and emblem selectors

Replaced the flag designer's text-only arrow actions with modal image galleries,
following the EU4 painter's FlagLibraryDialog (culture_painter.py around lines
7476-7645; browse_flag_library around 8046). EU4 was inspected read-only, not
imported. Existing picker entries still support typing; arrows, entry double-click
and explicit Browse buttons open image windows.

Changed files for this task:
- legacy_of_kattail_painter/painter_data/country_ui.py: FlagDesigner.browse and new
  FlagLibraryPicker. Virtual scrolling thumbnail grid, large full-flag preview,
  current palette/tint/size, name/code/fuzzy search, emblem source filters,
  selected highlighting, keyboard movement, double-click/Enter/Use acceptance,
  Cancel/Escape and restored parent modal grab. Long captions are shortened; the
  full selected name/code is shown beside the preview (EU4 files show filenames).
- legacy_of_kattail_painter/painter_data/test_countries.py: three Tk gallery regression tests.
- Existing README.md, PLAN.md, CURRENT_STATUS.md and DECISIONS.md updated.

Thumbnails use render_flag and existing mask readers. Only visible rows plus a
small margin render, six images per scheduled batch. Window-local LRU bounds:
128 Tk thumbnails and 96 resized masks (maximum 384x384). Searches/scrolls cancel
stale queued renders; closing cancels pending callbacks. Missing images show an
unavailable tile and cannot be accepted. No game IDs, flags, source formats,
assets, writer behavior, cache files or metadata files were added or changed.
Selection is read-only until the user accepts; accepting updates designer controls
and the preview, not the country flag draft until Use design is pressed.

Validation:
- python -B -m unittest discover -s legacy_of_kattail_painter/painter_data -p 'test_*.py':
  83 tests passed. Three new tests exercise a 1,004-choice library, lazy/bounded
  rendering, thumbnails/tint, source/name/code search, arrow-opened modal windows,
  Apply versus Cancel, No emblem, keyboard selection, missing-image recovery,
  grab restoration and no premature flag application.
- Python compilation for country_ui.py and test_countries.py with bytecode in
  Temp passed. Scoped whitespace checks passed.
- Native alpha-zero mapped Tk probe, live Save disabled: 346 emblem choices,
  35 visible photos with no failed assets; all 17 backgrounds rendered; name/code
  search, real arrow callbacks, acceptance/cancellation and parent grab restoration
  passed. Large preview fits at 1100x760 and 800x560. Country drafts remained
  unchanged, as did hashes of startup, miscellaneous GFX, country localisation
  and legacy character metadata. An initial probe exposed missing grab restoration
  when the picker was instantiated directly; the picker now restores its owner
  on close as well as the caller doing so, and the probe passed on rerun.

No live game-data write, external publication or screenshot-based visual review.
This is a native editor UI change; no campaign behavior or map topology changed.

## 2026-11-24 — Native state/region authoring and victory-point map

Completed on Painter-Test. New MAP database, sidebar buttons, States library
double-click and Inspect/map double-click open transactional native editors.
State forms cover localized names, population/category/slot factor/local supplies/
impassability, resources, owner/controller/cores/claims, demographics, VPs and
shared/nonshared/province buildings. Building validation uses native definitions:
levels and scopes, coasts, exclusive types, per-state facility groups and existing
facility/dam spawn placements. Supply-node levels use map/supply_nodes.txt;
railway routes and spawn placements are outside this editor.

Region forms edit localized names, naval terrain and period weather, and transfer
whole states between existing regions. Every state's provinces must all belong
to exactly one region; empty regions are rejected. Regions may retain sea-only
provinces after their last state is moved. Indices and boundary overlays refresh
after Apply/Undo/Cancel. Native mixed land/sea regions already use naval terrain;
it applies to their sea provinces and is preserved during editing.

Weather import reads installed vanilla regions without importing IDs, names or
membership. Optional six-month shifting preserves whole calendar months. Thirty
Köppen-inspired classes have North/South profiles, each with 12 editable monthly
periods. Classification reference: https://doi.org/10.1038/s41597-023-02549-6 and
the authors' https://www.gloh2o.org/koppen/ project. Temperature/phenomenon weights
are our game-editor approximations, not the paper's dataset or measured climate.
Weather fields are nonnegative weights (not probabilities), with finite ordered
temperature bounds and native zero-based day.month dates. Unknown period and
weather fields/comments remain when editing existing values.

VPs is a new view/brush: click a land province to create/edit its name and positive
integer value, or remove an existing point. Province colors use a blue/red
gradient; marker labels show names/values at zoom >= 0.65. Province representative
pixels are computed once in memory and labels are culled to the viewport.
Base VICTORY_POINTS_<numeric ID> localizations consolidate on VP Apply into the
existing victory_points_l_english.yml, alphabetically by localized name, then
numeric ID. Existing version markers, inline notes and BOM survive. Suffixed
country-specific variants remain untouched; conflicting base names roll back the
operation. VP removal retains authored localization. Direct starting history is
edited; dated/conditional setup and unknown fields are preserved.

Files changed:
- legacy_of_kattail_painter/painter_data/geography_model.py — native writers, validation,
  import/presets, VP localization, geometry and synchronization.
- legacy_of_kattail_painter/painter_data/geography_ui.py — database and three modal forms.
- legacy_of_kattail_painter/painter_data/painter.py — entry points, map handoff, layers/labels,
  save and synchronization integration; capital picking retains precedence.
- legacy_of_kattail_painter/painter_data/model.py — atomic native region-index reload with
  source paths and region/VP map palettes, including sea-region colors.
- legacy_of_kattail_painter/painter_data/install.py — package the new modules/tests.
- legacy_of_kattail_painter/painter_data/test_geography.py — 15 new model/form checks.
- legacy_of_kattail_painter/painter_data/test_painter.py — existing drag fixture includes the
  new map state; its behavior assertions remain unchanged.
- legacy_of_kattail_painter/painter_data/README.md and PLAN.md; project memory
  agent_configuration/memory/{CURRENT_STATUS,DECISIONS}.md.

No game IDs, state/province geometry, default authored setup or painter-specific
game-data files were created. Names/values refer to existing native name keys,
state history building/resource fields, strategic_region/weather/period and
VICTORY_POINTS_<ID>. Desired changes stage as drafts and use existing guarded
Save/backups. The implementation itself did not save native data to the live mod.

Validation actually performed:
- python -B -m unittest discover -s legacy_of_kattail_painter/painter_data -p 'test_*.py':
  98 passed (83 existing + 15 new). Disposable fixtures cover Save/reload, BOM,
  preserved dates/unknown scopes, building scope/caps/coasts/facility groups,
  supply-file updates, whole-state transfer/Undo, split/unassigned/empty rejection,
  all 30 climates in both hemispheres, vanilla month shifting, VP pairs/gradient/
  consolidation/versions/comments/variants/conflicts, nested VP Apply/state Cancel,
  region form Apply/Undo and country capital selection while the VP brush is set.
- py_compile.compile(..., doraise=True), bytecode output in Temp, passed for
  painter.py, model.py, install.py, geography_model.py, geography_ui.py,
  test_geography.py and test_painter.py. Tracked bytecode generated by initial
  checks was restored; no cache changes are part of this patch.
- Native read-only audit loaded 1,902 states, 413 regions, 1,552 VPs, 31 building
  types and 4,791 weather periods; all period values/dates validated.
- Native alpha-zero mapped Tk probe, Save disabled: state/region/VP forms opened;
  map pick withdrew/restored the parent and grab; minimum 1030x730 region layout
  kept Update period and Apply region reachable; South preset generated 12 months;
  VP zoom drew 252 viewport canvas items; database showed all 1,902 states. No Tk
  callback errors or remaining drafts. All state, region and English-localization
  source hashes were unchanged. Initial probes found a Tk method-name collision
  in the state form and the incorrect sea-only terrain restriction; both were
  fixed before the passing probe.
- python -B agent_tools/validate_map.py: only two established unrelated errors remain,
  railways.txt:893 (20839–20841) and :894 (20841–19461).
- Scoped Git whitespace/diff review passed. No game launch, CWTools validation,
  live Save or screenshot-based visual review is claimed.

Remaining: user-selected edits and their in-game checks after Save. Presets are
editable approximations. State reshaping and railway/spawn generation remain
outside the requested scope.

## 2026-11-25 — Country popularity allocation buttons

COUNTRIES > Parties & popularity adds Assign random weights to remaining
ideologies and Normalize to 100. Random allocation preserves positive entries,
filling blank/zero entries from the remainder. Normalize rescales all nonnegative
weights proportionally, accepting weights above 100; all-zero inputs become equal
shares. Invalid/overfull random inputs or a remainder without eligible entries
show guidance and leave fields unchanged. Exact rational apportionment with
largest remainders totals precisely 100; six decimal places are used unless
existing finer inputs require more. Traces are suspended during bulk updates so
the pie and total redraw once. Apply/Save/Cancel retain their existing behavior.

Changed: legacy_of_kattail_painter/painter_data/country_model.py (distribute_popularities),
country_ui.py (buttons and batched chart refresh), test_countries.py (four checks),
README.md, MODLOG.md and project CURRENT_STATUS.md/DECISIONS.md. No game keys,
country data, localization or painter-specific data files were created/changed.

Validation: python -B -m unittest discover -s legacy_of_kattail_painter/painter_data -p
'test_countries.py': 20 passed. Tests cover proportional/equal normalization,
exact decimal totals, seeded random allocation preserving inputs, invalid values,
exhausted remainder, and invoking both real Tk buttons with chart/total refresh
and error rollback. py_compile.compile(..., doraise=True) with output in Temp
passed for all three changed Python files. A native alpha-zero Tk politics-panel
probe loaded the mod's ten ideologies: both buttons were reachable at 1000x600,
preserved the entered 35% share, refreshed the pie and returned exact 100% totals;
no drafts were created. Scoped git diff --check passed.
No live Save or game launch; these are editor-only form actions.

## 2026-11-25 — Live colors, eight symbol layers, backgrounds and overwrite choice

COUNTRIES > Flags now has live RGB swatches beside background, symbol and outline
entries. Variable traces handle typing, paste and programmatic changes; invalid
input clears the usable preview until corrected. Sliders and numeric inputs stay
synchronized. Color chooser recovers from invalid text. Typed updates debounce;
drag updates throttle, with immediate release rendering. A scrollable control area
keeps the flag preview and Use button reachable at small country-window sizes.

Add symbol creates up to eight tabs. Each owns its reusable mask, tint, size,
position (centered by default), horizontal/vertical stretch, clockwise tilt and
optional colored/thickness outline. Visible-pixel hit testing selects the topmost
symbol for dragging. Later tabs composite above earlier ones. Removing a tab
renumbers the remaining tabs; removing the last symbol clears its shape. Gallery
previews use the full stack, replacing only the active candidate/background.

Outlines use dilation of the transformed alpha mask, generated on demand. No
outline artwork or per-symbol outline files are created. Silhouettes are computed
at bounded resolution, with two 64-entry transform/outline caches and a 16-entry
designer mask cache; gallery mask/photo caches retain their earlier bounds.
Applied images remain normal flattened RGB flags written at 82x52, 41x26 and
10x7. Layer parameters are editable in the open form and are not recoverable from
the saved image; no painter design metadata or sidecars were introduced.

The procedural background library grew from 17 to 56 patterns: additional band
counts/proportions, diagonal bands/tricolors/stripes, plain/bordered crosses and
saltires, chevrons/triangles, lozenges/diamonds, checkerboards, canton stripes,
union cross, sunburst, pall, serrated hoist, ring/double border and gradients.
Background and symbol colors remain independent.

Creating an unused tag with existing native definition/history sources now raises
CountrySourceExists before modifying drafts. The UI asks Yes/No with No as the
default, including for empty files. No keeps the form open; Yes explicitly permits
the form-owned setup update. Existing filenames, definition fields and unknown/
dated history survive. Ordinary native Save performs guarded writes/backups.
Multiple histories remain an ambiguity error; registered tags use Edit country.

Files: legacy_of_kattail_painter/painter_data/flag_designer.py (new reusable controls),
country_model.py (procedural backgrounds/transforms/outlines, source preflight),
country_ui.py (layer-aware galleries, confirmation and designer integration),
install.py (package the module), test_countries.py (five additional checks),
README.md, MODLOG.md, PLAN.md; agent_configuration/memory/CURRENT_STATUS.md
and DECISIONS.md. No game IDs, native authoring defaults, assets or source data
were changed directly by this implementation.

Validation actually run:
- python -B -m unittest discover -s legacy_of_kattail_painter/painter_data -p 'test_*.py':
  107 passed. Five additions cover actual pasted-color events/swatch/error
  recovery; eight tabs, sliders/input, dragging and layered galleries; outline,
  transform and layer-order pixels; collision guard/approval/Undo/Save; and real
  country-form confirmation decline/accept with an empty existing history file.
  Existing tests continue checking all native sizes, lazy galleries, tint,
  callbacks/grab restoration and country writer behavior.
- Native alpha-zero mapped UI probe: eight actual Stellaris masks, all 56
  backgrounds, layered background gallery and Use/Cancel passed. At country
  size 1000x730 the designer was 530x582 with a 340px control viewport; preview
  and Use stayed reachable. Initial/cached eight-outlined-symbol previews measured
  163/91 ms locally, not guaranteed frame rates. Both alpha caches held 16 entries.
  No callback errors or remaining drafts; all country history/definition/tag and
  flag source hashes stayed unchanged. No live country Save.
- py_compile.compile(..., doraise=True), outputs in Temp: country_model.py,
  country_ui.py, flag_designer.py, install.py and test_countries.py passed.
- Scoped git diff --check and diff review passed, including the new module.

No in-game launch or screenshot review. Native flag export uses the existing
writer. No implementation follow-up remains; reopening the painter loads the UI.

## 2026-11-25 — Country preview/save refresh and building map painting

User clarified the country color/popularity symptom is in painter maps/previews.
Country color loading skipped definitions until they existed on disk, then could
retain the incomplete cached result after Save. It now reads native Documents
drafts and includes tag/path identity in the cache signature. Existing duplicate
native color overrides and UI-color fields for the edited country update together.
Country Apply explicitly writes popularities and reads applied values back into
the form. The pie legend no longer rounds to six significant digits and adapts
to fit all entries. Decimal percentages remain supported: installed game
documentation/effects_documentation.md, set_popularities section (7542–7559),
explicitly demonstrates 54.5/45.5.

MAP Paint/View now offers States, Provinces and Strategic regions as editing
modes. States > Buildings lists all state-scope types (shared and nonshared).
Provinces > Buildings lists province buildings and native supply nodes, excluding
railway routes. Selecting a building shows a pale-to-dark count heatmap with gray
zeroes. Numeric labels exist only for positive counts, at cached pixels inside
the state/province. Left adds one, right removes one, dragging changes each entity
once per stroke, and counts stop at zero. Defined caps/coasts/facility placements/
groups/exclusivity checks remain active. Errors use the status bar. Middle-drag
pans; right-drag pans outside building mode. Appropriate borders enable on entry
and remain user-toggleable. The unrelated generic paint-scope selector disables.

State and region forms open directly from their edit modes, including sea
regions. Region Assign states uses a destination palette and moves whole states
on click/drag; Shift picks a region. Empty regions and split/unassigned states
remain rejected. No reshaping or railway generation. Native state histories,
map/supply_nodes.txt and strategic-region files are used; no data sidecars.

Files changed for this work:
- legacy_of_kattail_painter/painter_data/model.py — draft-aware country colors and building
  heatmaps; country_model.py — color/UI override synchronization and explicit
  popularity writes; country_ui.py — applied-value readback and exact pie legend.
- legacy_of_kattail_painter/painter_data/geography_model.py — scoped choices/count caches,
  validated add/remove, whole-state assignment and cached label locations.
- legacy_of_kattail_painter/painter_data/painter.py — mode controls/palettes, map clicks,
  add/remove gestures, positive labels, boundaries and pan handling.
- legacy_of_kattail_painter/painter_data/test_countries.py and test_geography.py — six new
  regression/model/map-interaction tests.
- README.md, PLAN.md, MODLOG.md and project CURRENT_STATUS.md/DECISIONS.md.

Validation actually performed:
- python -B -m unittest discover -s legacy_of_kattail_painter/painter_data -p 'test_*.py':
  113 passed. New checks cover draft/new-country colors before/after Save, repeated
  color/UI overrides, country Apply/Save/reopen with exact fractional values,
  building counts/limits/coasts/supply nodes, once-per-stroke changes, heatmap
  pixels, no zero labels and whole-state assignment.
- python -B -m unittest discover -s legacy_of_kattail_painter/painter_data -p
  'test_countries.py': 28 passed again after adding an owner-map pixel assertion
  to the save/reopen regression.
- Native mapped alpha-zero UI probe (Save forbidden): country Apply showed
  #123abc and exact 12.345678/87.654322 percentages; Cancel restored drafts.
  State/province modes exposed 20/10 building choices; click dispatch increased
  once per stroke and right-click decreased. No zero label text. All checked
  state/region/country/color/on-action/English-loc source hashes stayed unchanged.
- Final native control probe after border integration passed with matching
  boundaries, disabled irrelevant paint scope and no callback errors/drafts.
  State/province redraws measured 50.0/52.3 ms locally; positive text-item counts
  were 2082/1158 (two items per shadowed label). These are local timings only.
- py_compile.compile(..., doraise=True), outputs in Temp, passed for all seven
  changed Python files. Scoped whitespace checks and diff review passed.
- python -B agent_tools/validate_map.py: only the known unrelated railway jumps at
  893–894 remain (20839–20841 and 20841–19461).

No live mod Save, new game IDs/data sidecars, game launch or screenshot review.
Existing user edits were preserved. Restart the painter to load the controls.

## 2026-11-25 - Categories, resources/population, overlays, summaries and climates

Completed native category creation/editing/painting, shared-slot capacity checks,
resource/population gradients and precise/arithmetic state painting, the resource
type-count highlight, country Summary reports, shared numeric visibility,
configuration overlays and the strategic-region climate display.

Category palettes use the native category RGB; existing definitions remain in
their original file, new definitions append to a selected existing category file,
and new names use existing lok_misc_l_english.yml. State history category painting
preserves other native fields. Extra category script is editable. Shared-slot
usage excludes nonshared state and province buildings. Capacity is the static
category slots times state/category factors, plus direct starting extra slots,
capped by the installed numeric MAX_SHARED_SLOTS (25 in the installed game).
Runtime country/research/conditional bonuses are excluded and labeled in the UI.
Over capacity is red-striped; exactly full is faint yellow; labels are used/total.
Native audit found 13 categories and 1,902 states: 1,358 free, 519 full, 25 over.

Resources use the requested nine colors (plus selectable additional native types)
and population uses purple. Precise entry edits only native resources/manpower.
Arithmetic left-click adds/multiplies and right-click subtracts/divides, once per
state per stroke. No negatives, nonfinite input or division by zero. Whole-person
population rounds half-up; resource arithmetic rounds to six decimals. Positive
resource types are distinct keys with positive last-defined scalar values.
Highlighting uses strict > X, refreshes on threshold edits and live data changes,
and becomes part of the saved overlay configuration.

MapConfig is immutable and session-only. Both base and saved overlay use the same
current camera and live draft data through MapRenderer; alpha 0/0.5/1 blends are
verified. Borders, selected building/resource, threshold and number setting are
captured, without recursively capturing an existing overlay. Input always acts on
the active map. Numeric visibility covers all numeric map annotations; VP dots/
names and hemisphere letters remain. Labels use bounded in-memory raster tiles
(4096 entries/16 MiB), with a separate bounded icon cache. No disk cache/metadata.

Country Summary is read-only and recomputes from currently owned starting-state
drafts: population, civilian/military factories, dockyards and resources. Runtime
modifiers, occupation and foreign control are not simulated. Koppen colors/N/S are
inferred by exact canonical matching of native weather to the 30x2 generated
profiles. Custom and unknown weather fields are gray; comments/numeric formatting
are ignored. Existing native region 171 matches Cfb South. No climate metadata.
Profiles remain editor approximations, not measured classification data.

Palette attribution: Hylke Beck, KoppenGeiger.m RGB table, source lines 20-51
(https://gist.github.com/pwolfram/376311e23acdc2e1f9159646051ce3f6#file-koppengeiger-m-L20-L51).
Project/legend and attribution: https://www.gloh2o.org/koppen/ . Classification:
Beck et al. (2023), https://doi.org/10.1038/s41597-023-02549-6 . Colors are display
conventions; the published raster dataset was not imported into the mod.
Static capacity reference: installed common/defines/00_defines.lua MAX_SHARED_SLOTS,
native common/state_category/*.txt, and local wiki_doc/State modding - Hearts of
Iron 4 Wiki.md, General attributes section (category and state slot factor).

Files changed:
- legacy_of_kattail_painter/painter_data/geography_model.py and geography_ui.py: native
  categories, arithmetic, counts/capacity, climate matching and category forms.
- legacy_of_kattail_painter/painter_data/model.py: category/scalar/climate palettes and stripes.
- legacy_of_kattail_painter/painter_data/map_render.py (new Python module): immutable session
  configuration, viewport annotations/compositing and bounded label/icon caches.
- legacy_of_kattail_painter/painter_data/painter.py: controls, palette, map gestures and overlays.
- legacy_of_kattail_painter/painter_data/country_model.py and country_ui.py: Summary report.
- legacy_of_kattail_painter/painter_data/install.py: include map_render.py.
- legacy_of_kattail_painter/painter_data/test_geography.py and test_countries.py: seven new
  behavioral/UI regressions; existing annotation tests now use the shared renderer.
- README.md, PLAN.md, MODLOG.md and project CURRENT_STATUS.md/DECISIONS.md.
No game IDs, production native data or painter data files were added by this work.

Validation actually performed:
- python -B -m unittest discover -s legacy_of_kattail_painter/painter_data -p 'test_*.py':
  120 passed. Coverage includes native category create/edit/paint and BOM,
  capacity warning pixels, scalar arithmetic/clamping/divide-zero rejection,
  strict resource-type thresholds, per-state stroke deduplication, precise input,
  immutable overlay settings/live data/alpha pixels, numeric visibility,
  climate matching/custom gray/Save-reload, category transactions and Summary.
- Native mapped alpha-zero Tk probe, with live Save forbidden: all 13 categories,
  20 state buildings and 10 resources listed; overlay snapshot held resource/
  threshold settings across view/zoom/pan changes; climate 171 displayed S;
  category Undo/Cancel and scalar divide-zero rejection worked. Country ANS
  Summary showed population 8,000,000 and 10 resource rows. No callback errors,
  no remaining drafts, and all 3,229 checked native source hashes stayed unchanged.
- Warm native redraw averages (three draws, current viewport/labels): category
  36.8 ms, population 28.9 ms, state buildings 35.9 ms, resources 18.4 ms.
  Text tile cache used 2,959,548 bytes. Local measurements, not universal bounds.
- py_compile.compile(..., doraise=True) passed for all ten changed Python
  files with output in Temp. Scoped tracked/new-module whitespace checks passed;
  implementation and fixture diff review completed.
- python -B agent_tools/validate_map.py still reports only the two known unrelated
  railway jumps at lines 893-894: 20839-20841 and 20841-19461.

No live mod Save, game launch, CWTools run or screenshot review. Restart the
painter to load the new controls. Existing user-authored edits remain intact.

## 2026-11-25 - Arithmetic precision/buildings, complete text colors and railway proposal

Added Precision range (%) independently to Resources, Population, State buildings
and Province buildings. Zero uses the exact entered nonnegative integer operand.
Other values sample uniformly from integer points inside amount +/- percentage,
clipping the lower endpoint at zero. Example: 50 with 10% samples 45..55 inclusive.
Each state/province is sampled once per stroke; right-click subtracts/divides using
the same distribution. Subtraction clamps at zero, zero division leaves the value
unchanged, and arithmetic results round half-up to whole numbers. Resource
arithmetic now returns integers too; precise resource entry still accepts decimals.

Building arithmetic uses the existing native state writer and validators for
scope, native level caps, coast, map placements, exclusive/group facilities and
supply nodes. Failed targets remain unchanged. Arithmetic disabled retains +1/-1
building gestures. Shared-slot capacity remains a separate visible warning, not
an additional hard brush limit. Existing Undo/Redo and guarded Save remain intact.
No random settings or sampled results are stored outside normal native values.

All existing text-color selectors (cultures, culture groups, species) now derive
choices from effective global bitmapfonts/textcolors in installed/mod interface
GFX. Same-path mod replacements, case-sensitive B/b etc, source comment names and
draft invalidation are respected; font-local overrides do not replace global RGB.
Current native table: 37 codes, including the eleven gradient codes and fourteen
mod additions. Source: interface/core.gfx, global textcolors block; installed
interface/core.gfx supplies the vanilla baseline. Choices sort/search names and
codes, color each row, and show an RGB swatch plus the actual edited name in that
color. Typing/pasting codes updates preview immediately. Contrasting backgrounds
make black/white legible. None retains default formatting; unknown authored codes
stay preserved and visibly unknown. Saved localization still uses native codes.
Actual game fonts can override global RGB, so this is a global-table preview.

Recorded a deferred railway-editor proposal in PLAN.md, with read-only route/
supply-node layer, overlapping-route inspection, waypoint drawing/path suggestions,
route edits and native source-preserving writes. Proposed verification reuses
active bitmap adjacency (including wrap), native IDs and level bounds, validates
counts/consecutive edges and preserves unrelated baseline defects. No railway
editor implementation, native route changes or topology edits in this task.

Files changed for this work:
- legacy_of_kattail_painter/painter_data/geography_model.py: arithmetic_operand sampler,
  change_building_amount writer and integer resource arithmetic.
- legacy_of_kattail_painter/painter_data/painter.py: four arithmetic control sets/gestures,
  text-color selector integration and commit.
- legacy_of_kattail_painter/painter_data/demographics.py: text_colors source catalog.
- legacy_of_kattail_painter/painter_data/select_ui.py: TextColorPicker/TextColorChoiceBox.
- legacy_of_kattail_painter/painter_data/test_geography.py and test_selectors.py: sampling,
  gestures, native limits/save/reload, catalog replacement/case/scope and preview.
- README.md, PLAN.md, MODLOG.md and project CURRENT_STATUS.md/DECISIONS.md.
No native game IDs, GFX/localization definitions or painter data files added.

Validation actually performed:
- python -B -m unittest discover -s legacy_of_kattail_painter/painter_data -p 'test_geography.py':
  27 passed. Precision zero consumes no RNG; inclusive integer endpoints, narrow
  ranges, >100% clipping, zero/invalid input, varied deterministic samples,
  once-per-state/province gestures, division, native caps/coast, Undo and disposable
  Save/reload are covered. Source replacement/font scope and color-cache Undo too.
- python -B -m unittest discover -s legacy_of_kattail_painter/painter_data -p 'test_selectors.py':
  10 passed, including actual Tk paste/case-sensitive selection, live RGB/name
  preview, colored popup rows, None/unknown and widget cleanup.
- python -B -m unittest discover -s legacy_of_kattail_painter/painter_data -p 'test_*.py':
  124 passed after all code changes (16.922 seconds locally).
- Native mapped alpha-zero UI probe with live Save forbidden: precision controls
  visible and arithmetic gestures applied in all four modes. All three Name color
  forms exposed 37 codes plus None; h/b/B/M previews matched native RGB and name
  editing updated the sample. Group color Apply/Undo used the native localization
  code. No callback errors/drafts remained; 2,097 native source hashes unchanged.
- py_compile.compile(..., doraise=True), outputs in Temp: six modified Python files
  passed. Scoped git diff --check and implementation/fixture diff review passed.
- python -B agent_tools/validate_map.py: only the pre-existing non-neighbor railway jumps
  at lines 893-894 remain (20839-20841 and 20841-19461). No game launch or CWTools.

Restart the painter to load the new controls. Native files were changed only in
Temp test fixtures; user-authored mod changes were preserved.

## 2026-11-25: Paint Koppen presets on strategic regions

MAP > Strategic regions now has Paint Köppen. Checking it enables the existing
preset map colors and region boundaries, replaces the left list with all 30
searchable colored climate classes and exposes Southern hemisphere (off = North).
Checked uses South; unchecked uses North. The existing profiles shift South
seasons by six months. Left-click/drag replaces each touched region's complete
weather once per stroke. Shift-click picks both the exact preset and hemisphere;
custom weather reports its status without changing the brush. Middle/right drag
pan. Unchecking restores the normal region list and edit/assignment modes.
Edit selected opens the most recently painted region; Database opens regions.

The writer changes only weather inside the existing strategic-region file,
preserving the rest of the region and source BOM/newlines. Custom fields/comments
inside replaced weather are intentionally replaced with the complete preset.
Sea-only regions work without a state. Repeating the same generated preset is a
no-op. Undo/Redo and guarded Save remain native; no game identifiers, climate
metadata, topology or existing regional weather were changed by this task.

All profiles already supplied nine fields; their weights were retained. Every
one of 60 North/South profiles is now checked for 12 complete calendar periods,
all WEATHER_FIELDS, nonnegative values and six-month hemisphere equivalence.
The fields are no_phenomenon, rain_light, rain_heavy, snow, blizzard, arctic_water,
mud, sandstorm and min_snow_level. Desert/steppe storms, wet-climate rain/mud and
cold-climate snow/blizzards/freezing are checked. Explicit zero values are valid,
e.g. rainforest snow and sandstorms. These remain editable game approximations.
Native field reference: map/strategicregions/1-Flusion.txt, weather/period blocks.

Files changed in this task:
- legacy_of_kattail_painter/painter_data/painter.py
- legacy_of_kattail_painter/painter_data/geography_model.py
- legacy_of_kattail_painter/painter_data/test_geography.py
- legacy_of_kattail_painter/painter_data/README.md
- legacy_of_kattail_painter/painter_data/PLAN.md
- legacy_of_kattail_painter/painter_data/MODLOG.md
- agent_configuration/memory/CURRENT_STATUS.md
- agent_configuration/memory/DECISIONS.md
Identifiers: reused Koppen presets map layer, CLIMATES, KOPPEN_COLORS and
WEATHER_FIELDS; added only Python methods/UI state, including paint_climate,
koppen_paint, koppen_south, koppen_paint_changed and koppen_help. No native IDs.

Validation actually performed:
- python -B -m unittest discover -s legacy_of_kattail_painter/painter_data -p test_geography.py:
  31 passed, including actual Tk controls/canvas gestures, searchable palette,
  field coverage, full-weather replacement, source preservation, no-op/invalid
  values, sea-only painting, Shift-pick/custom behavior, Undo/Redo and fixture
  Save/reload. The existing strategic-region gesture fixture gained the new
  default-false checkbox variable.
- python -B -m unittest discover -s legacy_of_kattail_painter/painter_data -p 'test_*.py':
  128 passed in 24.081 seconds locally.
- python -m py_compile legacy_of_kattail_painter/painter_data/painter.py
  legacy_of_kattail_painter/painter_data/geography_model.py
  legacy_of_kattail_painter/painter_data/test_geography.py: passed with PYTHONPYCACHEPREFIX
  in Temp. Direct py_compile.compile(..., doraise=True) also passed.
- Native mapped alpha-zero Tk probe: 30 colored/filterable presets, North/South,
  painting, Shift-pick, Undo/Redo, sea-only region 101 and restoration of normal
  region mode passed. No callback errors or unsaved changes remained; all 4,224
  checked native source hashes stayed unchanged. Live Save was forbidden; Save
  was exercised only in disposable fixtures. One paint plus refresh took 452.7 ms.
- git diff --check: existing trailing whitespace in unrelated state-history
  changes prevents a clean global check. Scoped check of all task files passed.
  git diff --stat and implementation/test diff were inspected; earlier user work
  was retained. No native files were written by this task.
- python -B agent_tools/validate_map.py: only the previously documented railway jumps
  at lines 893-894 remain (20839-20841 and 20841-19461).

No game launch or CWTools diagnostics. Restart the painter to load these controls;
the remaining verification is in-game weather behavior after an intentional Save.

## 2026-11-25: Railway province painting, native compaction and supply hubs

MAP adds Paint/View Railways with a colored 0–5 palette, individual province
heatmap, colored route lines and optional zoomed level numbers. The native cap
comes from game/mod NSupply.MAX_RAILWAY_LEVEL, not rail_way/province_max=1.
Paint level sets incident links with left and erases with right. Add/remove levels
uses Number of levels to change, clamps at 0/native max and changes each link
once per stroke. Do not add new railways prevents all new links, including new
connections between existing railway provinces. Shift-click picks, middle pans.

Native levels belong to links; the province display is the highest touching
level. Clicking a junction changes all touching links and may change neighboring
provinces' displayed maximum. Start a new isolated route with two neighboring
painted provinces; the first is a temporary anchor, with no unsupported singleton
native route. Drag sampling includes provinces between cursor events. New links
use bitmap orthogonal land adjacency/wrap, excluding explicit impassable borders
and impassable state drafts. Rule caches follow state edits and Undo without
rebuilding the bitmap graph. The user explicitly rejected routing across
unpainted land; there is no global pathfinder or automatic hub connection.

Preview and Save use deterministic maximal same-level chain compaction, splitting
at branches and cycles into simple native paths. The graph and levels are exactly
preserved; overlapping routes collapse to their maximum link level. Comments are
retained as comment lines, including original inline comments; BOM/newlines use
normal guarded Documents Save. This is compact route serialization, not a claim
of globally optimal supply flow or minimum construction costs. Pre-existing bad
links remain represented separately, without allowing new invalid links. No new
native game IDs, railway metadata, graph caches, supply hubs or map topology.

Display supply hubs uses the existing GFX_supply_hub_icon_strip first frame,
26x26 maximum, at representative province pixels from native supply_nodes. It
works with all map modes and overlay snapshots, independently of Display numbers.
The installed supply.gfx resolves gfx/interface/mapicons/supply/
supply_hub_icon_strip.dds. No graphic copies/placeholders were created.

Files changed for this task:
- legacy_of_kattail_painter/painter_data/railway_model.py (new)
- legacy_of_kattail_painter/painter_data/test_railways.py (new)
- legacy_of_kattail_painter/painter_data/painter.py
- legacy_of_kattail_painter/painter_data/model.py
- legacy_of_kattail_painter/painter_data/map_render.py
- legacy_of_kattail_painter/painter_data/install.py
- legacy_of_kattail_painter/painter_data/README.md
- legacy_of_kattail_painter/painter_data/PLAN.md
- legacy_of_kattail_painter/painter_data/MODLOG.md
- agent_configuration/memory/CURRENT_STATUS.md
- agent_configuration/memory/DECISIONS.md
- agent_configuration/memory/plans/railway-painting.md (new)
Identifiers: Python RailwayStore, compact_routes, Railways palette/map layer,
railway_operation/amount/existing_only, display_supply_hubs and MapConfig.supply_hubs.
Reuses native NSupply.MAX_RAILWAY_LEVEL and GFX_supply_hub_icon_strip. No game IDs.

Validation actually performed:
- python -B -m unittest discover -s legacy_of_kattail_painter/painter_data -p test_railways.py:
  13 passed. Native cap vs generic cap, exact/increment/decrement/saturation,
  per-link stroke deduplication, existing-only edges/vertices, route anchors,
  no unpainted/diagonal/sea links, wrap model/rendering, impassable borders and
  state-draft invalidation/Undo, chain/branch/cycle compaction, overlap maximums,
  native counts/IDs, BOM/CRLF/comments, fixture Save/reload/idempotence, external
  conflict rejection, baseline invalid preservation, actual Tk controls/gestures,
  drag interpolation, native logo frame, overlays and viewport crops are covered.
- python -B -m unittest discover -s legacy_of_kattail_painter/painter_data -p 'test_*.py':
  141 passed in 25.640 seconds after all implementation changes.
- python -m py_compile on painter.py, model.py, map_render.py, railway_model.py,
  install.py and test_railways.py: passed with PYTHONPYCACHEPREFIX in Temp.
- Native mapped alpha-zero UI probe, live Save forbidden: 5,595 railway links,
  5,259 railway provinces, cap 5 and all 46 native hub logos. Existing-only upgrade,
  graph-preserving Save preparation, Undo/Redo and overlay rendering passed; no
  callback errors or unsaved changes remained. All 4,224 checked native hashes
  stayed unchanged. Paint plus refresh 130.6 ms; warm redraws 39.9/44.7/40.8 ms.
  Final native model probe after rule-cache changes retained the same graph and
  four baseline invalid links; edit/compaction took 29.6 ms, with no live writes.
  Saved preview inspected for route colors/province borders/native hub rendering.
- python -B agent_tools/validate_map.py: existing non-neighbor jumps remain only at
  railways.txt:893 (20839–20841) and :894 (20841–19461). Native files were unchanged.
  The new railway layer additionally identifies existing links 12662–12701 and
  13081–13092 across explicit impassable entries in map/adjacencies.csv:39 and :32.
  These four links are displayed red and preserved, not silently repaired.
- Full git diff --check reports pre-existing whitespace in unrelated state-history
  changes. Scoped task-file checks and new-file whitespace checks passed. Reviewed
  task-baseline implementation diff, new modules/tests and final diff/stat.

Sources inspected: active map railways/definitions/bitmaps/adjacencies, native
state histories/strategic regions/supply/buildings and local province adjacency
reference; installed common/defines/00_defines.lua:4280 (MAX_RAILWAY_LEVEL=5),
installed interface/supply.gfx:10–13 (hub sprite/5-frame strip), installed
map/railways.txt and effects_documentation.md/build_railway. Public wiki access
was denied; implementation uses installed/repository native sources.

Unverified: no game launch or CWTools diagnostics. The native graph compiler is
covered by fixtures and a current-data probe, but engine supply/movement should
be checked after an intentional Save. Restart the painter to load the layer.

## 2026-11-25: Read state-history supply hubs at VP provinces

Found and fixed the missing hub source: the overlay/building count read only 46
map/supply_nodes.txt entries. State history has 1,166 positive native provincial
supply_node definitions; 20 overlap the map file, so the distinct union is 1,192.
The old overlay missed 1,146 hubs, of which 1,137 share a province with a VP.
Example: province 44 / state 651 / Stronak, history/states/651-Stronberg.txt,
second direct history/buildings block. VP presence itself never creates a hub.

The shared reader now merges both native sources, reads all direct undated
history/buildings scopes and excludes zero/delayed/conditional definitions. Native
sources have no conflicting levels. Duplicate presence uses the positive maximum
and one icon; a VP without a hub stays a VP only. State source text participates
in the cache signature, including drafts/Undo/Redo. Building counts and the hub
map overlay consume the same result.

Hub edits patch existing history fields and map entries together when both exist.
History-only removal writes zero to the existing history field and does not
create a new map entry. New hubs without an existing source still use supply_nodes.
This prevents removed hubs from resurrecting on reopen. Preserve VPs, native
building comments, map comments/newlines, later dated setup and other buildings.
No live native history/supply/VP file was changed to fix the reader.

Files: legacy_of_kattail_painter/painter_data/geography_model.py, test_geography.py,
test_railways.py, README.md and MODLOG.md; project CURRENT_STATUS.md/DECISIONS.md.
No new native IDs; existing supply_node and VP keys remain unchanged.

Validation actually performed:
- python -B -m unittest discover -s legacy_of_kattail_painter/painter_data -p test_geography.py:
  34 passed; mixed map/history, multiple VP/building blocks, zero/date exclusions,
  no VP inference, source-preserving removal/re-enable, dual-source synchronization,
  comment/CRLF preservation, grouped Undo and disposable Save/reload.
- python -B -m unittest discover -s legacy_of_kattail_painter/painter_data -p test_railways.py:
  14 passed, including actual VP-layer icons from history hubs and removal while
  keeping the VP visible.
- python -B -m unittest discover -s legacy_of_kattail_painter/painter_data -p 'test_*.py':
  145 passed in 25.072 seconds after the complete code patch.
- python -m py_compile geography_model.py test_geography.py test_railways.py:
  passed with PYTHONPYCACHEPREFIX in Temp (paths under legacy_of_kattail_painter/painter_data).
- Native read-only probe: 1,192 hubs, 1,192 logo annotations. Province 44 reads
  correctly; removing/Undo restores its hub without changing any VPs. No drafts
  remained and all 4,224 native hashes stayed unchanged; live Save was forbidden.
- git diff --check/stat and implementation/test diff review passed. Map validator
  still reports only the two known railway jumps, now lines 1308–1309 following
  the user's railway Save. No game launch or CWTools diagnostics.

The later, separately requested masked EU4 terrain import did write five map
assets; it did not change native supply nodes, state history or VP data. Its exact
changes, mask, tests and recovery are in memory/masked_eu4_terrain_import.
Restart the painter to load the corrected hub reader.

## 2026-11-25: Province subcategories, native terrain blend/trees and popularity

VPs and Railways moved into Provinces, retaining prior features. Added Provinces
Terrain: native colored land-type palette, click/drag gameplay terrain, Shift
pick, Undo/Redo and guarded CSV-only Save. Graphical terrain stays separate.

Country Apply and random/Normalize helpers now apportion exactly 100% with at
most three decimals, preventing fixed-point truncation deficits. Random fills
exclude Gestalt; manual positive Gestalt remains supported. MAJ/ANS/KHO plus
PAR/SPT/CER had matching set_popularities errors in the live log; numeric-only
history fixes are applied. Pie readback shows the canonical saved percentages.

Also refined the requested masked native map: matched height gain/harmonic
boundary/48-pixel inward feather, matching normals and native biome colors;
trees restricted to woodland with native forest/beech models. Audited all 580
mask-touched land provinces against actual complete graphical terrain; corrected
160 additional gameplay terrain fields. Selected tree cells: forest 2,107,
jungle 540. Geometry, rivers, graphical terrain and existing railways unchanged.

Validation: geography 36, railways 14, countries 30; complete painter suite 148
passed (26.042 s); masked importer/refinement tests 11 passed. Modified Python
compilation and git diff --check pass. Native map verification: zero exterior
pixel changes; BMP/DDS headers/palettes/alpha preserved; 2,323 protected hashes
unchanged. Actual mapped Tk checks: province VP/Railways/Terrain, terrain draft/
Undo/Redo and MAJ/ANS/KHO politics pies/random; no callback errors or drafts,
4,214 native hashes unchanged, live Save forbidden, all 1,192 hubs retained.
Map validator retains only known railway jumps at lines 1308-1309. No engine
launch/CWTools check; fresh campaign visual/popularity validation remains.

Exact files, identifiers, commands, source locations, preview, audits/backups:
agent_configuration/memory/terrain_refinement/README.md. Popularity values:
agent_configuration/memory/popularity_precision_repair/audit.json.

## 2026-11-25: Resolve the two non-neighbor railway jumps

Explicit follow-up: removed only the two level-3 routes 19461-20841 and
20839-20841. Current province 20841 has no shared land border, so there is no
valid replacement land route. Every other link/level and the mainland connection
remain intact; province shapes and other native files unchanged. Exact expected
two-line deletion checked against backup; native graph probe confirms no new
edges and all remaining levels preserved. python -B agent_tools/validate_map.py now
passes (21,515 provinces, 20,926 state-assigned, 413 regions, no X crossings).
git diff --check/stat and railway diff reviewed. No game launch. Audit/recovery:
agent_configuration/memory/railway_jump_repair/README.md and audit.json.

## 2026-11-25: Names, geographic Koppen seasons, equator and viewport PNG

Added Display names beside Display numbers, with separate state/region/VP
session settings, initially off/off/on. State/region heatmap categories inherit
family settings; overlays retain their captured names. VP dots and values remain
independent of names. Removed manual hemisphere selection from both Koppen
painting and the region preset form. Always use geographic hemisphere from exact
main-planet area; Account for latitude starts enabled and adds a smooth +/-10
 degree thermal transition, preserving climate-led wet/dry seasons. Main planet
is rows 1024..3071, equator y=2048, excluding the solar chart; source geometry and
NASA/NOAA reasoning are documented in the feature report. Other bodies retain
direct native weather editing rather than a made-up main-world latitude.

Added global Display equator (off initially), stable across pan/zoom and drawn
after overlays; Export current view as image saves current visible bounds as PNG,
with labels/borders/hubs/overlay/reference line, no toolbars or overscan.

Reapplied existing main-world Koppen classes: 276 evaluated, 29 weather files
updated, including nine hemisphere corrections; custom/unrecognized profiles
and the one recognized off-world preset unchanged. Exact guarded backup and
hash/readback audit retained. Only weather blocks changed; 4,185 protected
sources unchanged. Native fields/IDs/geometry/memberships preserved.

Validation: geography 42, full painter 154 tests passed (29.055 s); six modified
Python files compile. Native mapped Tk control/form/PNG checks passed; exported
1055x733 image matched fresh viewport pixels and was inspected visually. No
callback errors/drafts; live UI Save forbidden; 4,213 native hashes unchanged.
All 29 native changes verified weather-only with BOM/newline style retained.
python -B agent_tools/validate_map.py passes; git diff checks/stat and changed diffs
reviewed. No game launch/CWTools. Exact files/region paths, commands, sources,
audits, preview and remaining engine check:
agent_configuration/memory/map_labels_latitude_export/README.md.

## 2026-11-25: Native map colors and optional culture groups

Fixed color writer corrupting culture divide operands and editing only the first
species/minority duplicate. Only literal RGB definitions change now; every
matching branch updates at 0.001 native precision. Restored culture 103's three
num_cultures divisors; removed the gray seed from culture averages while keeping
uncultured gray. Added deterministic species RGBA defaults (no minority = alpha0)
and normalized Altarian 61 to .616/1/1, retaining selected #9DFFFF in both layers.

Culture groups are optional: No group works for creation/editing, removes group
array/trigger membership and never writes a fictitious None group. Existing
ungrouped full descriptions are preserved unless group assignment changes.

Six new regressions pass (all 256 channel values, native math/duplicates/new
branches, optional groups, Save/reload/Undo and real Tk Apply). Full suite 160
passed (23.998s); after final tooltip separator tweak the six focused tests and
four-file compilation passed. Native-operation probe checked 62 majority, 62
minority and 102 culture paths against painter palettes. Real Altarian and native
ungrouped culture 8 UI Apply/Undo passed with live Save forbidden, no callbacks/
drafts and 4,213 source hashes unchanged. Map validation passes. Scoped diff
checks pass; global whitespace in retained/user data is pre-existing. Native
staged repair backed up through source_io. No game/CWTools check: whether the
undefined overlay caused Altarian's reported white appearance is not proven.
Full files, source locations, audit, recovery and limits:
agent_configuration/memory/demographic_map_colors/README.md.

## 2026-11-25: Startup-error repairs and painter safeguards

Country/flag Save and the EU4 importer now export 32-bit RGBA TGA, preserving
pixels/dimensions. Owner/source/country edits cannot save a newly foreign capital
for an active country; dormant nominal capitals remain supported. The actual
Painter prepare_save callback invokes the same World guard. Cross-file English
localisation checks honor replace-layer overrides, fresh external edits and
Undo of file creation; BOM and the first-line header are protected.

The malformed armored OOB opening was fixed in generate_oobs.py and the four
affected generated files. Native game repairs cover old GUI contracts and
sprite dependencies, two wrap-seam crossings, enemy deployments/capitals,
startup equipment availability, fallback names/portraits, shared slots,
localisation collisions and orphaned optional music. Existing culture/species/
Imperium assignments and authored text remain intact.

Thirteen focused save/format regressions accompany the existing suite. Full
verification, engine-log evidence, exact paths/IDs and recovery manifests:
../agent_configuration/memory/error_log_repair_20261125/README.md.

## 2026-11-30: GFX tab and Focus Icon Generator

Added `focus_icon_model.py` (no Tk), `focus_icon_ui.py`, `psd_import.py`,
`test_focus_icons.py`, `flag_templates/` (four imported templates),
`focus_icon_assets/` (default background, grime, shading), a GFX workspace and a
multi-state map picker in `painter.py`. `agent_tools/generate_invasion_focus_icons.py`
now wraps the model (scipy no longer needed).

Validation: 16 new tests and 258 existing painter tests pass (test_performance
not run). Real-data Tk smoke run (hidden window, nothing saved): tab load 0.8 s,
default batch 162 tags (SNO, BSS elongated), bespoke fixed-flag + picked-states
icon and a 3-tag batch staged as drafts, one Undo removed the batch, setup save
and load round trip, no callback errors. Real-file sprite merge keeps all 332
existing sprites and CRLF. Port matches the earlier scipy output within 0.4/255.
No game launch.

Found while porting: state 447 and others hold commented-out `add_core_of`
lines; the old CLI counted comments, so `invade_1` icons for IOS, NGE, NRW and
PRO came from commented-out cores. The model reads real cores only.

## 2026-11-30: Focus Icon Generator tweaks

Include-tags list (bypasses the filters, not the excludes); Flag Waving no longer
shows grey cloth slivers (the flag is extended a few pixels into uncovered cloth,
never from the hoist edge); image-editor style handles (select by click, move,
corner resize anchored at the opposite corner, rotation knob with Shift snapping,
shape radius handle) and an Angle field for image/flag layers; the state picker
stripes picked states red instead of recolouring the map, picks whole strategic
regions on demand and has Clear selection; **Generate outside mod…** writes to
`generated_icons/<name>/` in the mod's layout with its own `.gfx`.

Validation: 20 focus-icon tests and 258 existing painter tests pass. Real-data
smoke run (hidden window, nothing saved): include brings back SNO; handle moves,
anchored resize, 90° rotation and snapping, radius handle and click-to-select
behave; a strategic-region click adds its 5 states, a state click removes one,
Clear empties; outside bespoke and 2-tag batch wrote TGAs and a CRLF `.gfx`
without touching mod drafts; no callback errors.

## 2026-11-30: Configurable outlines

Outline width (icon px) and strength (scales edge and drop shadow) on every layer
kind; country shapes (also flag-filled) can now switch their outline off. The
outline grows with a near-round footprint. Default 1 px / strength 1 matches the
earlier look (invade_1 SLR within 0.6/255). 20 focus-icon tests pass; Tk check:
the three controls update shape, flag and image layers, no callback errors.

## 2026-11-30: "Only these tags"

The include field is now a whitelist: when it lists tags, the batch is exactly
those tags (filters skipped, excludes still win, unknown tags reported); empty
means every tag. Tag fields update the count while typing (debounced). Tk check
with 11 listed tags + SNO + one unknown: 12 icons, 1 unknown; cleared back to 162.

## 2026-11-30: Duplicate, flag-from fills, saved shapes

Duplicate layer (dynamic copies become fixed to the previewed tag); flag fills
take their flag from the shape's country, any tag, or the batch tag (a batch-tag
fill makes the composition a batch and counts for the "no flag" filter); shape
layers can be saved to `saved_shapes/` and added back. 22 focus-icon tests pass.
Tk check: duplicate, KUS/SAR in AUR's flag, fixed AUR shape in KUS/SAR/DOM flags
as a 3-tag batch, save + re-add of a shape; no callback errors.

## 2026-12-01: Library, masks, zoom and pan

`focus_icon_library/` (backgrounds, images) with pixel-level duplicate detection
on import, an optional save-and-name step and a thumbnail picker; `.pdn` files
import through the full-size flattened image Paint.NET stores in the header.
Seeded with the 23 frames from the icon repo, the invade background and the 18
distinct pictures used by the 14 saved setups. Layer masks (icon-space, base64
PNG in the layer, painted in the preview) with "outline the cut edge" and soft
or sharp cut; wheel zoom about the cursor, drag/middle-drag pan, Fit. Setup
saving no longer stacks hash suffixes on asset names.

Validation: 26 focus-icon tests and 96 painter tests pass. Tk smoke run: picker
shows the 28 backgrounds; re-importing a frame reuses it without a question; a
new picture is asked once, saved, then reused (test file removed); mask paint,
reveal, invert, clear; wheel zoom keeps the cursor point; empty-space drag pans;
no callback errors.

## 2026-12-01: Reused names replace instead of duplicating

Generating with an existing sprite name now replaces it everywhere: names match
case-insensitively, definitions in other `.gfx` files are removed, icon files
left unused are staged for deletion (backed up on Save), and regenerating a
group can drop the group's sprites for tags no longer in the batch. Generate
outside mod empties its folder first. One confirmation lists replacements,
removals and deletions; it is all one Undo step.

Validation: 27 focus-icon tests pass. Real-mod drafts (nothing saved): same
name, other case, a batch icon's name, a name from LOK_focus_icons.gfx
and invade_1 regenerated with 3 tags all left each name defined once; the
orphaned TGAs (invade_1/LOK_invade_1_SLR, KUS/KUS_proclaim_greater_kusnurk, the
163 dropped invade_1 icons) were staged for deletion; no callback errors.

## 2026-12-01: Output folders; one sprite file

Generated icons go to a chosen folder inside `gfx/interface/goals/` (list of
existing folders plus New folder…; batches add their group folder inside it);
the composition/setup stores it, the CLI takes `--folder`. All sprites now go to
`interface/LOK_focus_icons.gfx`: the 446 sprites of
`lok_national_focus_country_targets_icons.gfx` were merged into it (2218 unique
sprites, CRLF kept) and that file was removed. Regenerating an icon into another
folder moves it (old TGA staged for deletion). 28 focus-icon tests pass; Tk run:
bespoke into KUS, batch into a new folder, move from country_targets to KUS, no
callback errors.

## 2026-12-03: Icon types (focus, national spirit, decision, decision category)

An Icon type dropdown sets canvas size (100×88 / 60×68 / 33×32 / 52×40),
background pool and output: ideas go under `gfx/interface/ideas` with
`GFX_idea_<name>` sprites in `interface/LOK_idea_icons.gfx`; decisions and
categories go under `gfx/interface/decisions` with `GFX_decision_<name>` /
`GFX_decision_category_<name>` sprites in the new `interface/LOK_decision_icons.gfx`;
no `_shine` for those three. Empty background is offered for every type; the
output folder list starts with `(root)`. Images are shared; each type has its own
background pool (idea_backgrounds seeded with the 32 National Spirit
Backgrounds, decision_category_backgrounds with "Decision Category Icon",
decision_backgrounds empty). Setups and the CLI keep the type.

Validation: 297 painter tests pass (30 focus-icon). Tk run, nothing saved:
bespoke spirit staged `gfx/interface/ideas/KUS_smoketest_spirit.tga` +
`GFX_idea_KUS_smoketest_spirit` (no shine, CRLF); decision with Empty
background created `interface/LOK_decision_icons.gfx`; a 3-tag category batch staged
`gfx/interface/decisions/smoketest_cats/`; switching back to Focus restored
100×88 and country_targets; no callback errors. Not seen in game.

## 2026-12-03: Flag Sideways pole stays bare

The flag tinted the pole where the hoist meets it (mesh coverage plus the cloth
gap filler grew onto it). Templates can now list "bare" segments
(`{"from", "to", "width"}` in template pixels) the flag never covers; Flag Sideways
has one along its pole (width 2.6). Works mirrored. New regression test; 31
focus-icon tests pass (without the fix the pole got a 0.34 red cast).

## 2026-12-05: Assign a generated icon to an existing focus / idea / decision / category

Bespoke Generate now opens a dialog: sprite name, an "Also assign it to an existing
<thing>" box (off by default) and a searchable ChoiceBox of every focus, idea,
decision or decision category in the mod (loc name + code; it shows the file and
current icon). On OK the thing's `icon =` / `picture =` is rewritten in place
(missing: added after `id =` or at the block top; extra or dynamic assignments
folded into one), staged with the icon as one Undo step. Old sprites/icon files
are never removed by this. Ideas/decisions/categories get the name without
GFX_idea_ / GFX_decision_ / GFX_decision_category_.

Validation: 303 painter tests pass (5 new assignment tests). Tk run, nothing saved,
all four types: dialog off by default, picker shows "Proclaim the New Kusnurk
(KUS_proclaim_new_kusnurk)" etc.; each script diff was exactly the one icon/picture
line (KUS.txt, lok_KUS_ideas.txt, KUS_decisions.txt,
lok_general_decision_categories.txt); no deletions; Undo restored everything;
no callback errors. Not seen in game.

## 2026-12-05: Localized state and VP names (name lists)

New `state_names_model.py` / `state_names_ui.py`: State setup > **Localized names**
checkbox (a plain click selects a state), default names plus one box per list, Apply
names (one Undo step), **Name lists…** dialog (new / edit / reorder / delete). Every
Save re-syncs pattern names and the effects.

Migration (`agent_tools/migrate_localized_state_names.py --write`, backup
`backups/save_20261205_204857_769713`): the 8 `state_names_<S>` / `victory_points_<S>`
files of KTZ/ROQ/KUS/BASILISK became 4 `names_<S>_l_english.yml` (only differing names:
Katzen 1041 states + 598 VPs, Roqualian 1212 + 885, Estalai 39 + 9, Basilisk 1902 + 1476
from its pattern, space states included; 12 orphan VP names per list kept as Unused).
`LOK_rename_state_effects.txt` regenerated (branches only for states with names;
missing names reset to default; new `reset_state_names`), lok_debug.18 now calls
`reset_state_names`. TAK and Petite Charles untouched by request. User decisions:
reset to default, Basilisk on space states, Unused kept, one file per list.

Left as found (to review): 9 KTZ / 9 ROQ / 8 KUS VP names that are placeholders
("VP 6094", "17003"), and state names equal to another state's default (KTZ 17, ROQ 4,
KUS 21, e.g. 242/244 and 299/301 look swapped).

Validation: 310 painter tests pass (7 new); re-sync after Save is a no-op (generated
layout survives the script formatter); every key the effects use is defined; no
duplicate list keys. Tk run (nothing saved): click selects state 5, Estalai name and a
cleared Katzen VP name rewrote both branches (set_state_name / reset_province_name),
Undo restored, a new list "Old Kattish" got its file and effect. Not run in game.

## 2026-12-06: painter_data folder, agent documentation, launcher and icon

Moved every painter file into legacy_of_kattail_painter/painter_data/ (plain move, git not
touched; backups/ moved with it). Mod-relative constants, backup paths, mod-root lookups
(parents[2]), tests, 25 tools in agent_tools/, docs and the generated rename-effects header now
point there. New legacy_of_kattail_painter/agent_documentation/ (README, RULES, ARCHITECTURE,
MODULES, RECIPES, TESTING, PITFALLS), agent-neutral; the mod AGENTS.md points to it.
Launcher "Legacy of Kattail Painter.lnk" (pythonw, no console) next to the two folders,
rebuilt by make_shortcut.py; icon from "Kattail Painter Flat.png" as assets/painter_icon.ico
and .png. painter.py sets its own AppUserModelID and window/taskbar icon.

Validation: 310 tests pass before and after the move; tooltip --check and
country_overview run from agent_tools/; hidden Tk root accepts the icon (root and Toplevel).
The window itself was not opened. Not run in game.

## 2026-12-06: Portrait maker, relative layer masks, aligned portrait sprites

GFX maker: new icon type Portrait (156x210, `portrait_backgrounds` library, default background
`focus_icon_assets/PORTRAIT BACKGROUND.png`, the user's grey gradient). No batches: dynamic
layers and batch flag fills are refused and made fixed on switching; output folder and batch
panels are hidden. Generate asks new pair or replace (PortraitTargetDialog), then opens
character_ui.PortraitDialog with the rendered image (new `large_image`, `art_source` arguments),
credit "Elowiny Kitbash", generated small portrait; edit_portrait does the rest. Outside the mod:
both TGAs plus a .gfx via write_outside. IconType gained `background` and `batch`; switching
type now falls back to the type's default background instead of always Empty.

Masks: Layer.mask_relative (default True) stores the mask in the layer's unrotated box plus
25% margin and warps it onto the canvas from Renderer.geometry, so it follows move, resize,
rotation and mirror. "Mask follows: the layer / the background" converts in place
(set_mask_relative). Saved setups and shapes without the field keep fixed masks
(layer_from_dict).

LOK_named_leader_portraits.gfx: organise_gfx pads with spaces so name, texturefile and `}` line up
over the whole file; script_format.OWN_LAYOUT keeps the Save formatter off that file (it would
collapse the padding). The real file was re-laid out through Documents.save (backup
save_20261206_114243_270430): tokens identical to HEAD, 603 sprites, a second pass changes nothing.
The generic scientist portraits have the longest names/paths and set the column widths.

Validation: 315 painter tests pass (new: portrait type, relative mask follow/convert/legacy,
renderer hole moves with the image, aligned gfx survives Save; the gfx test fails with the
formatter exemption removed). Hidden-window smoke run on the character fixture: portrait type
hides folder/batch panels, mask painted/converted/inverted through the UI methods, replace and
new-pair generation staged both TGAs and aligned sprites, no Tk callback errors. The painter
window was not opened by hand. Not run in game.

## 2026-12-06: GFX maker cast shadow, hue/tint, import fit, typed setup list, speed

Layer: cast shadow (shadow, shadow_x/y, shadow_blur, shadow_opacity, shadow_color; off by
default, drawn under layer and outline, parts just off the icon still cast for unmasked
image/flag layers), hue shift (HSV, degrees) and tint (colour + strength, lightness kept),
applied to the layer's own pixels for all layer kinds. New layers: outline 0.5 / 0.5 (saved
setups keep their values). + Image / + Flag shrink to fit the icon and centre (fit_inside);
Replace image keeps the centre. Load setup lists only setups of the current icon type
(setup_names(kind); old setups count as focus).

Speed (bench on real setups, ms per redraw, before -> after): masked image layer 185 -> 6
(22 while dragging), new image scale/rotation 149 -> 40, shape drag 124 -> 29 steady (fit
search cached per circle sub-pixel offset and parity, exact vs the full search over 300 random
positions), cold shape setup 137 -> 35. How: blur() runs wide blurs at half resolution
(_blur_exact keeps the old one), the outline's 1 px shadow is blurred at icon size, outlined()
traces the edge supersampled but composites the layer unresampled (slightly crisper; real setups
differ by 0.3-3/255 on average), dilation uses in-place numpy slices, the clean-cut outline of a
masked layer is cached, mask levels are cached. UI: redraws are throttled (15 ms) instead of
debounced, so dragging updates continuously; the checkerboard is numpy-built and cached; only
the visible part of the zoomed preview (plus 25% margin) is enlarged and sent to Tk; the mask
tint is applied at icon size.

Validation: 323 painter tests pass (new: typed setup list, outline defaults, cast shadow incl.
off-icon parts, hue/tint, fit_inside, fast blur vs exact, cached fit vs full search).
Hidden-window smoke run on the character fixture: import fit, colour and shadow rows, filtered
Load setup, zoom-24 cropped preview (~29 ms per drag frame), no Tk callback errors. Old vs new
renders of 7 real setups compared side by side. The painter window was not used by hand. Not run
in game.

## 2026-12-06: New culture map colours go before the grey fallback

The culture mapmode's colour block ends with "no culture -> grey 0.5". set_map_color appended
new culture branches after it, so in game each new culture added its colour on top of 0.5 grey
and saturated toward white (Entomologic, Puffilander, Urscydian; Kotijgradian and Tactile
Roqualian only looked paler). New branches now go right after the last id branch. In the mod
file the fallback was moved back to the end, below cultures 104-113 (colour values unchanged).

Validation: 324 painter tests pass; the new test evaluates the saved arithmetic (alone, mixed,
no culture) and fails without the fix. Not run in game.

## 2026-12-06: Technology icons (64x64) and folder-driven image libraries

New icon type Technology (64x64, `gfx/interface/technologies`, sprites in
`interface/LOK_technology_icons.gfx`, named GFX_<name>_medium; IconType gained `suffix`). No
batches yet. The game looks tech icons up by name, so "apply to an existing technology" names
the sprite after it (fim.NAMED_TARGETS): BespokeDialog lists every technology with its current
icon file (`sprite_textures`) and fills the name; plan_replacement then removes the same-named
sprite from other .gfx files (old file deleted only if unused, after confirmation). The zz_ file
name sorts after Technologies.gfx and the z1960 files, which already rely on later files winning.

Libraries are now the sub-folders of focus_icon_library (`library_kinds`), read each time the
picker opens; the built-in ones are created if missing. Entries can be any readable image type.
The picker gained New library…, Open folder and Refresh, and reopens on the library last used
for the same button.

Validation: 328 painter tests pass (tech naming/defaults, tech targets with current icons,
replacing a tech's old sprite, folder libraries). Hidden-window smoke run: type switch, the
apply-to-tech dialog, Generate naming, New library and remembered library. Replacement plans
previewed read-only on the real mod. Not run in game.

## 2026-12-14: Country flag shapes and personal emblems

Open emblem folder and Browse symbols support personal alpha masks and four
basic geometric shapes. Personal files stay outside game drafts and Git.
All 35 test_countries tests passed, including hidden Tk tests. No manual UI
check or game launch.

## 2026-12-14: Editable flag setups and symbol order

Country flag tabs move forward/backward. Named JSON setups embed masks and restore
all layer settings and selection. All 36 test_countries tests passed, including
hidden Tk reorder, pixel comparison without source reads and invalid setup
handling. No manual UI check or game launch.

## 2026-12-15: National spirit editor responsiveness

The National spirits tab scans vanilla and EaW icons in Tk slices. New spirit
defers icon choices until needed. Picker inserts 200 rows per batch and cancels
stale work on search or close. Adding existing spirits skips catalog rebuilds.
65 tests passed across test_performance, test_countries, test_spirit_bonuses,
test_eaw_icons and test_spirit_icon_import. Hidden real-mod no-Save timing with
ideas and mod localisation loaded: first form 4.03 to 0.92 s, remaining scan
2.34 s and first icon field 0.61 s. No manual UI check or game launch.

## 2026-12-21: Superregion painting and definitions

Added a state brush, startup preview, restore and unassign options, and editing for names and map colours. Verified 342 existing Painter tests and two new fixture tests. Checked repeated saves on temporary copies and previewed the real data in memory. No live UI or game launched.

## 2026-12-21: Superregions in States

Moved the brush and layer into States alongside Katzenartig Imperium. Retained both paint scopes. 32 focused tests passed. No live UI or game launched.

## 2026-12-21: Substates

Added family, type and assignment editors, protected estate inspection, acquisition and control preview, and scripted plans. Tested 14 cases with test_substates, test_superregions and test_script_format. Rendered all five layers on the real map in memory. No interactive UI or game launch.

## 2026-12-21: Independent country borders

Added optional country borders and removed national tinting from Substates. Static fixture coverage checks palette isolation and border updates after ownership edits and undo. No interactive UI or game launch.

## 2026-12-21: Startup assignment scope

Run the Painter startup effect once from state 1. Added a regression check for the scoped call and isolated miniature fixtures from painted territories. Seven substate tests passed. Verified 28 LAU assignments across 11 IDs in memory. No game or UI launch.

## 2026-12-21: Substate map colour precision

Aligned creation and recolouring with Superregions. Checked all 33 Laurnaise channels for lossless 8-bit readback. No game or UI launch.

## 2026-12-24: Focus Trees

Native script and localisation editing, phase comments, map targeting and relative layout. 355 tests passed. Hidden Tk checks opened 15 definitions, applied unchanged inspectors and exercised AUR localisation and dynamic modifier drafts. Base positions of 849 focuses survived in-memory conversion and formatting. No live save, visible desktop or game test.

## 2026-12-26: Generate Batch from Stellaris

Added a window under Generic Portrait Groups that rebuilds Stellaris portraits, applies one crop, outline, shadow and background, and adds the ticked variants to the role, ideology and gender pools as one Undo step. `GenericPortraitStore` gained `set_pools` and `put_new_sprites`, which edit each file once. Full suite: 370 tests passed, then 16 Stellaris and 10 generic portrait tests again after the last changes. Rendered one portrait of 401 base-game models (`shroud1` has no drawable layers) and sampled up to 12 portraits from each of 24 installed mods. Exercised the window hidden on real data, without Save. No game launched.

## 2026-12-26: Stellaris batches, poses and save location

Added Randomize pose and Shuffle poses. Look and pose changes redraw every picture on the open tab. Generic art, batches and uploads alike, now goes to the existing generic folders, takes over placeholder sprites and keeps the layout of the GFX file, which is exempt from the Save formatter. Moved the 48 Novian files there and renumbered them, contents verified byte for byte. Faster texture reading, small thumbnails, stored species pictures. Tests cover all of it. Checked the hidden window on real data. No game launched.

## 2026-12-26: Role backgrounds and female elf

Fixed the face of `humanoid_05_female_01` (tied bind pose vote) and the hidden pupils of `human_legacy_female_02`. Scientists and spies get the backgrounds from Hearts of Iron IV `tools/art`, on by default, and spies come out without choosing clothes first. Recovered colour, outfit, crop and pose of the scientists of Species 13, 22, 30, 31, 32, 34 and 49 from the saved pictures, redrew all 41 on the new background and added 41 spies in the operative pools. Other roles were not touched. Tests cover the vote, backgrounds and spies. No game launched.

## 2026-12-27: Icon generator layer editing

Multi-selection with group move, resize, stretch and rotation, side handles for stretching, text and freedraw layers (`layer_art.py`), a scrollbar on the layer list, and an Undo/Redo history for the icon. The generator's Undo and Redo buttons no longer act on mod drafts; the main window's do. Layers gained `stretch_x`, `stretch_y` and `skew`; old setups load unchanged. New suite `test_layer_editing.py` (16 tests), full suite: 392 passed. Checked the panel in a hidden window with stand-in data. No game launched.

## 2026-12-28: Prototyping Trees

Focus Trees now has two subtabs. Focus Tree Editing is the old editor, unchanged. Prototyping Trees plans new or changed trees and exports them as Markdown for an agent (`focus_prototype_model.py`, `focus_prototype_ui.py`, `agent_tools/focus_prototype.py`). It reads the mod from disk and writes only `focus_prototypes/`. Closing the Painter asks about an unsaved prototype. New suite `test_focus_prototype.py` (12 tests), full suite: 404 passed. All 849 focuses of the 13 trees import with the same positions and links and export no actions. Built the real Painter hidden, and checked pictures of the canvas, text box, link picking and icon grid rendered off-screen. The user has not tried it yet. No game launched.

## 2026-12-28: Opening existing trees in Prototyping Trees

The list beside Open only held saved prototypes, so an existing tree seemed impossible to open. It now lists every tree as well. Names are optional, typed text that matches one entry is accepted, and an unreadable tree file no longer hides the others. Opened all 13 trees through the list in the real Painter, hidden. Full suite: 405 passed. No game launched.
