# Painter focus tree editor

Proposed 2026-12-24. Awaiting design decisions before implementation.

## 1. Read-only browser and canvas

Add a Focus Trees workspace beside the existing Painter tools. Put the tree list on the left, a pannable and zoomable Tk canvas in the centre and a collapsible inspector on the right. Keep viewport, selection and visible layers per tree. Double-click a search result to centre it.

- Build a FocusTreeStore over current world.docs drafts using model.parse. Index every top-level focus_tree by path and block identity, with id as a searchable label. Show file, country selector summary, count and pending AI tasks. Keep empty trees. Flag duplicate IDs. Re-index after edits, external draft changes and undo.
- Baseline from Painter parsing common/national_focus on 2026-12-24 is 15 trees and 847 direct focus blocks. TAK.txt lines 3 and 2448 must produce separate entries. Do not count prerequisite references as definitions.
- Resolve relative_position_id recursively with cycle and missing-anchor diagnostics. Draw absolute grid positions at 96 px horizontally and 130 px vertically at 100%, consistent with agent_tools/ckg_inlay.py lines 100-102. Use native sprites, title bars and readable labels. Cache visible icons by sprite and zoom. Borrow GFX workspace resolution and assignment. Show missing sprites explicitly.
- Draw separate prerequisite groups as AND, alternatives within a group as OR, and mutual exclusions with distinct markers. Highlight incoming and outgoing links on selection. Show placement anchors only on demand.
- Provide a layer selector for allow_branch conditions, a stack chooser for coincident nodes, and base/conditional offset previews. Preserve arbitrary conditions. Never claim to simulate the current campaign. Test CAT_KINGDOM, KUS and ELO. Check framing, connector placement and icon sizes against a user screenshot at known zoom and UI scale.

## 2. Layout and graph editing

- Drag a selection with grid snapping, ghost nodes, live links and collision warnings. A normal drag moves only selected nodes. Offer Move branch with a preview of included descendants and shared joins. Escape cancels. Release commits one grouped undo step.
- Snapshot absolute positions first. Choose among direct prerequisites by minimum squared screen distance (96 dx)^2 + (130 dy)^2, then smaller absolute x, then source order. Write relative_position_id and integer child-minus-parent offsets. Roots use absolute coordinates. Preserve negative coordinates. Never infer a prerequisite from a placement anchor.
- Re-evaluate moved nodes and children whose candidate parents moved or changed. Compensate dependants of moved anchors so stationary nodes stay fixed, including non-prerequisite anchors. Reparse and compare all expected positions before accepting. Keep unrelated legacy placements untouched. Offer a separate Normalise tree anchors command with a diff preview. Block ambiguous cycles or unresolved dependencies in affected edits.
- Create a root or child, connect or remove links, edit AND/OR groups and pair exclusions. Preview broken references before deletion. Leave cross-file renaming out of the first release. Check new IDs for collisions. Provide valid defaults including ai_will_do.

## 3. Inspector and effect editing

- General edits title, description, existing icon and duration. Show cost and days together (cost 5 gives 35 days). Preserve existing precision and warn on rounding. Resolve existing localisation keys and overrides. Warn on shared keys and offer a separate local key. Keep human text unless explicitly edited.
- Start, Completion and Bypass each have ordered effect rows, tooltip controls, source preview and a For AI Implementation field. Map them to select_effect, completion_reward and bypass_effect. Put bypass conditions in a separate trigger editor. Expose available and allow_branch as source initially.
- Start effects prevent manual cancellation and have no automatic preview (agent_configuration/references/wiki_doc/National Focus Modding.md lines 432 and 455-457). Warn before adding one. Offer labelled informational start and bypass previews through the visible reward tooltip, with custom_effect_tooltip or effect_tooltip as appropriate. Never execute effects twice. Keep visible native completion lines by default. Allow an explicit replacement tooltip with hidden effects. Preserve ordering, existing tooltip blocks and conditions. Check presentation in game before declaring parity.
- Keep unrecognised blocks in place as editable source rows. Convert only patterns that can round-trip safely. Validate braces, scope and references before applying. Use select_ui.ChoiceBox with ID and localised name for every catalogue including effect types, focuses, ideas, research categories, doctrines, states, buildings, modifiers and stats. Save IDs only.
- Save free-text AI notes in a tracked Painter JSON file keyed by tree ID, focus ID and phase. Include source path and a source fingerprint to flag stale tasks. Provide a pending list and jump to focus. Never emit notes into game files, execute them automatically or erase them on a script change.

## 4. Effect templates

- Start with political power, stability, war support, add/remove idea, technology bonus, doctrine cost reduction, construction and dynamic modifier changes. Each template owns recognition, typed fields, validation, script formatting and preview. Follow existing AUR and generic examples. Use native effects or parameterless scripted calls only.
- Construction supports explicit states by search or map selection. Suspend the inspector, use Painter.pick in selection-only mode, highlight chosen states and return to the same draft on confirm or cancel. For runtime random selection expose count, ownership, control, cores, coastal requirement, capacity and exclusions. Distinguish number of states from levels per state. Ensure distinct picks and define shortfall behaviour (apply to as many as qualify). Preview eligibility against starting data only.
- For Modify dynamic modifier, select a modifier and add signed stat rows. Resolve actual variable bindings from common/dynamic_modifiers. Show effective units and current scope. Warn if activation is uncertain. Restrict automated changes to verified bindings. Adding a new binding affects every user and needs a separate explicit edit with initialisation and impact review.
- Regression example from common/national_focus/AUR.txt lines 47-60 and localisation/english/countries/AUR_l_english.yml line 84. AUR_building_better_imperium adjusts military factory construction by +5% and civilian factory construction by -5%. Generate the hidden variable deltas +0.05 and -0.05 and the visible Modify tooltip from the same rows. Respect inverse colours and flat units. Flag divergences in existing manual text for review.

## 5. Save and acceptance

Use parser spans, world.docs.grouped(), existing file routing and guarded Save with backups, conflict detection and rollback. Reparse between edits. Preserve comments, unsupported fields, BOM and line endings. No write on opening or browsing. Keep the two trees in TAK.txt byte-independent.

Use disposable unittest fixtures for tree indexing, graph cycles, equal-distance ties, stable descendants, stacked stages, conditionals, effect order, map cancellation, random targets, shared localisation, AI notes, undo and save/reopen. Run read-only baseline scan, Painter suite, python agent_tools/check.py on owned files and git diff --stat. Update Painter manual, agent docs and MODLOG. User checks in-game visual scale, automatic bypass, cancellation and tooltip visibility.

## Decisions for review

Confirm closest by rendered distance versus horizontal distance, selected-only drag versus automatic branch movement, and whether to normalise all existing anchors on explicit command only. Proposed defaults above.
