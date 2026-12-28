# Painter focus tree prototypes

Approved and implemented 2026-12-28. User check of the real window pending.

Purpose: plan a focus tree visually, then hand an agent one file that says what goes
where. The prototype editor never changes focus trees, localisation or Painter drafts.

## 1. Where it lives

- The Focus Trees tab gets two subtabs. Focus Tree Editing is the current
  FocusWorkspace, unchanged. Prototyping Trees is new.
- New files in painter_data: focus_prototype_model.py (data, import, links, export, no Tk),
  focus_prototype_ui.py (canvas, cards, menus, icon picker) and test_focus_prototype.py.
- painter.py changes: a nested notebook around focus_panel, a refresh call for the new
  panel and an unsaved-prototype prompt in Painter.close.
- Import uses focus_tree_model.Graph for positions and links. It reads world.docs and
  never calls replace, stage_bytes or save.

## 2. Starting and reopening

- New blank: name, country tag, optional tree ID.
- New from existing tree: pick a tree. The prototype copies each focus (ID, position,
  links, icon, title, description, days) and keeps the original values as a baseline.
- Open: lists saved prototypes with source tree, date and number of changes.
- Save, Save as, Undo, Redo. The prototype has its own undo history and unsaved marker,
  separate from Painter Save.

## 3. Canvas and cards

- Each focus is its icon at its grid position with a text box below: title, description,
  length in days, effects. Imported focuses start with "Effects unchanged".
- Game spacing (96 by 130 px) has no room for text. The canvas keeps the same grid
  coordinates but stretches the spacing. A Compact toggle returns to game spacing with
  titles only. Cards narrow when a neighbour is one column away.
- Text is drawn on the canvas, and clicking a box opens real fields in place. Only the
  active card has live widgets, so KUS (218 focuses) stays fast and zoom keeps working.
- Border colours: new, changed, moved, unchanged. Removed focuses stay as crossed-out
  ghosts until restored, so a removal is always explicit.
- Pan, zoom, Fit, Locate, rubber-band and Ctrl selection work as in the editing tab. The
  allow_branch filter is kept, needed for CAT_KINGDOM (29 shared grid slots).

## 4. Controls

| Input | Result |
|---|---|
| Drag icon | Move, snapped to the grid. Shift moves descendants too. Warns on overlap. |
| Click icon | Icon picker with search and previews |
| Click text box | Edit title, description, days, effects |
| Double-click or right-click empty space | Add focus here |
| Right-click focus | Add/Remove Mandatory Prereq, Add/Remove Optional Prereq, Add/Remove Mutually Exclusive, Add child, Duplicate, Change ID (new focuses only), Reset to original, Remove/Restore |

- Link commands enter a picking mode: a banner says what to click, valid targets are
  highlighted, Escape cancels. Right-click C, Add Mandatory Prereq, click P means C needs P.
- Remove commands highlight only the focuses currently linked that way.
- Self links, duplicates and cycles are refused. Adding a mandatory link to an optional
  prereq converts it, and the reverse.
- Mandatory links are solid, optional links dashed gold, exclusions red.
- Mandatory prereqs are separate prerequisite blocks. All optional prereqs of a focus form
  one block. No current tree has a focus with two optional groups. The model stores groups
  as lists, so such a focus would still import and export intact.

## 5. Icons and IDs

- The existing IconPicker only lists GFX_idea_ national spirits. Reuse its search and lazy
  loading for a focus icon grid, filtered by Mod and Vanilla. Store the sprite ID.
  Vanilla needs its own lazy scan with character_model.scan_sprite_files, because the current
  one (CountryStore._scan_icons) only reads GFX_idea_ sprites.
- An optional icon note covers art that does not exist yet ("needs a fox with a crown").
- New focus IDs are suggested from the tag and title, stay editable and are checked against
  every tree. Links use an internal key, so changing an ID never breaks one. Existing
  focuses cannot be renamed.

## 6. Saved file

painter_data/focus_prototypes/NAME.json, versioned, written atomically and tracked by git.
It holds tree identity, source path, a fingerprint of the source tree, and per focus the
current values, the baseline, the state and the notes. A general notes field covers the
whole tree. This matches the existing exception in RULES.md for painter-owned files.

On reopening, a changed source tree raises a notice. Update from tree refreshes every field
the user has not edited, adds focuses that are new in the source and lists conflicts. It
never overwrites prototype edits silently.

## 7. Agent export

painter_data/focus_prototypes/exports/NAME.md. Generated, never read back. A Copy prompt
button copies a one-line instruction with the file path.

Sections, in this order:

1. Header: tree ID, script file, tag, source fingerprint, counts per action.
2. Instructions for the agent: the typed text is intent to implement, focuses not listed as
   actions stay untouched, blank or unclear entries are questions rather than guesses.
3. General notes.
4. Actions, parents before children: NEW, CHANGE, REMOVE. Changes list only changed fields.
5. Position-only edits.
6. Untouched focuses, one line each with absolute position.
7. Open points found by validation.

Example action:

```
### NEW KUS_arm_the_etujoukko
position: absolute 12,5 | relative_position_id = KUS_third_leap, x = 2, y = 1
requires ALL of: KUS_third_leap
requires ANY ONE of: KUS_path_a, KUS_path_b
mutually exclusive with: KUS_disband_the_etujoukko
script: prerequisite = { focus = KUS_third_leap }
        prerequisite = { focus = KUS_path_a focus = KUS_path_b }
length: 35 days (cost = 5)
icon: GFX_goal_generic_army_doctrines
title: Arm the Etujoukko
description: (none given, leave empty)
effects (user's words):
> 5% army attack and three divisions in the capital
```

- Relative values are computed, never left to the agent. A focus keeps its current anchor
  while that still exists, otherwise it takes the nearest prerequisite as Graph.layout does.
- If an anchor moves or is removed, unmoved children need new script values to stay in
  place. Those appear under position-only edits.
- offset and allow_branch are not editable here. Affected focuses are marked so the agent
  preserves them.

## 8. Validation before export

- Refuse: missing or duplicate IDs, cycles, invalid days. Links to removed focuses are dropped
  from the export and listed as open points.
- List as open points: overlaps, empty title or effects on new focuses, a single optional
  prereq (same as mandatory), missing icon, a child placed above its prerequisite, a focus
  removed while other mod files still mention it.
- Prototypes read the tree on disk. Warn when the source tree has unsaved Painter drafts or has changed since import, because
  the agent would see a different file.

## 9. Check after implementation

agent_tools/focus_prototype.py check NAME compares the real tree with the prototype: IDs,
absolute positions, prerequisite groups, exclusions, cost, icon, title and description. It
prints mismatches and lists effects for manual review. The export tells the agent to run it.

## 10. Build order

1. Model: import, links, baseline comparison, save/load, undo. Tests on fixtures.
2. Subtabs, canvas, cards, dragging, in-place editing.
3. Context menu, picking mode, icon picker.
4. Export, validation, check tool.
5. Update from tree, manual, agent docs, MODLOG, RULES exception, lookup entry.

Acceptance: import every current tree (13 with focuses, 849 focuses) and reproduce its
positions and links. An unedited import exports zero actions. Save and reload is identical.
Every session leaves world.docs.changed empty. Moving an anchor keeps its children in place.
AND plus OR groups round-trip on KUS, FRA, ELO, PAW and TAK. Hidden-window UI checks and the
full Painter suite pass. The user checks readability and feel in the real window.
