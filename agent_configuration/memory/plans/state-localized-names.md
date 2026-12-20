# Localized state and VP names in the painter: implementation plan

Status: **implemented 2026-12-05** (see the painter MODLOG for numbers). User answers: 1 reset to
default; 2 Basilisk pattern on space states too; 3/4 Petite Charles and Takicardien left alone
for now; 5 Unused kept; 6 one file per list. Not run in game. The Edit state dialog tab
(section 5) was not built.

## Goal

- **Name lists:** state and VP names have "name lists": Katzen, Roqualian, Estalai, Basilisk,
  Takicardien, Petite Charles, and new ones the user adds.
- **Editing:** names are viewed and edited in the painter's State setup sidebar under a
  **Localized names** checkbox.
- **Generated effects:** the rename effects are rebuilt from the loc automatically. Each one holds
  only names that really differ from the default, so calling `rename_state_katzen` on a state with
  no Katzen names does nothing.
- **Patterns:** Basilisk's numbering pattern covers every state and VP. Petite Charles becomes one
  more name list.

## What exists today (measured 2026-12-05)

**`common/scripted_effects/LOK_rename_state_effects.txt`** (30,947 lines, hand-written, mechanical):

| Effect | Called from | Branches | Loc suffix |
|---|---|---|---|
| `clear_state_rename_flags` | every rename effect, debug event lok_debug.18 | – | – |
| `rename_state_roqualian` | debug event | 1564 states, 1470 VPs | `_ROQ` |
| `rename_state_katzen` | KUS_katzenursk_decisions, debug | 1564 / 1470 | `_KTZ` |
| `rename_state_basilisk` | KUS_decisions (automation), debug | 1564 / 1470 | `_BASILISK` |
| `rename_state_kusnurk` | KUS_nationalist_decisions | 1564 / 1470 | `_KUS` |
| `create_petite_charles` | TAK_decisions (`TAK_build_petite_charles`) | **empty `{}`** | – |

- **Every effect lists every state 1–1564.** In each branch it clears the old flag, sets its own
  flag, then sets the state name and every VP name.

**The loc** is in `localisation/english/localized_state_names/` (UTF-8 BOM, CRLF). Each list has a
`state_names_<SUF>_l_english.yml` and a `victory_points_<SUF>_l_english.yml`, grouped by default
owner (comments like "Country: ACR", "State: 149"), plus `petite_charles_names_l_english.yml`.

| List | State keys | Differ from default | VP keys | Differ | States left after trimming |
|---|---|---|---|---|---|
| ROQ (Roqualian) | 1564 | 1211 | 1480 | 896 | 1332 |
| KTZ (Katzen) | 1564 | 1039 | 1480 | 606 | 1085 |
| KUS (Estalai) | 1564 | **35** | 1480 | **18** | **57** |
| BASILISK | 1564 | 973 | 1480 | 21 | 984 |
| TAK (Takicardien) | 1404 | 29 | 1468 | 9 | 34 (**no effect exists**) |
| Petite Charles | 695 (`PETITE_CHARLES_STATE_<id>`) | all | – | – | effect is empty |

**Findings:**
- **Same-as-default entries:** most entries just repeat the default name. For example, 1529 of
  1564 Estalai state names equal the default, so `rename_state_kusnurk` currently "renames" almost
  everything to what it already is.
- **Out-of-date effects:**
  - 8 current VPs are missing from the effects, and 5 VPs are listed under the wrong state (the
    VPs moved).
  - 2 VPs in the effects are no longer VPs, and 12 KTZ VP keys belong to provinces that are no
    longer VPs.
  - States 1565–1902 (337 XEN/MUN space states, plus ZZZ) are in no list.
- **Default name keys:** the default state name is the state file's `name =` key. It is not always
  `STATE_<id>`: 14 states use other keys (e.g. 1555 `Helo-Ouinie`). Default VP names are
  `VICTORY_POINTS_<prov>`, and 19 of them are still bare numbers.
- **Basilisk pattern:**
  - States: `Sector #<state id as 3 uppercase hex digits>`. All 973 non-default Basilisk state
    names follow it (state 149 → `Sector #095`).
  - VPs: `Torment Nexus #<province id as 4 hex digits>`. Only 10 VPs have it (9540 →
    `Torment Nexus #2544`). 11 other VPs have stray names (`Miauwenna`, `VP 6094`, …), and the
    591 states not yet converted show their default name.
- **Petite Charles pattern:** 692 of 695 names are "Petite Charles of " + the state's Estalai name
  (687 match the Takicardien name, 661 the default). Pairs 242/244 and 299/301 are swapped, and
  537 is out of date.
- **Restore event doesn't restore:** debug event lok_debug.18 ("Restore all state names") only
  clears flags; it never resets the names.

## Design

### 1. Sources of truth
- **Names:** the loc files themselves (hand edits keep working).
- **List settings:** a small registry, `legacy_of_kattail_painter/painter_data/state_name_lists.json`. Per list:
  `id`, `label` (e.g. "Estalai"), loc `suffix` (`KUS`), `effect` (`rename_state_kusnurk`), `flag`
  (`state_name_kusnurk`), `vps` (true/false), and optional `pattern` (`state`, `vp`).
- **Effects file:** fully generated from those two by the painter, with a header comment saying so.
  The existing effect and flag names are kept, because decisions and events call them.

### 2. Effect semantics (generated)
```
clear_state_rename_flags = {            # one clr_state_flag per list flag
	clr_state_flag = state_name_roqualian
	...
}
rename_state_katzen = {
	if = {
		limit = { state = 5 }
		clear_state_rename_flags = yes
		set_state_flag = state_name_katzen
		set_state_name = STATE_5_KTZ
		set_province_name = { id = 11535 name = VICTORY_POINTS_11535_KTZ }
		reset_province_name = 2414      # this VP has no Katzen name (see question 1)
	}
	else_if = { ... only states with at least one Katzen name that differs ... }
}
```
- **Uncovered state:** a state with no differing names in the list has no branch, so the effect
  does nothing: no name change and no flag change.
- **Covered state:** a state with at least one differing name ends up showing exactly that list's
  names. Names the list doesn't have go back to the default (`reset_state_name = yes` /
  `reset_province_name = <id>`), so leftovers from an earlier rename don't stay.
- **New restore effect:** `reset_state_names` resets the names and VPs of every state any list
  covers and clears the flags. Debug event lok_debug.18 would call it, which fixes its "restore"
  that doesn't restore.

### 3. Patterns (Basilisk, Petite Charles)
- **Placeholders:** a list may have a state pattern and/or a VP pattern with `{id}` (state or
  province id), `{hex3}`/`{hex4}` (uppercase hex, zero-padded), `{name}` (the default name) and
  `{name:KUS}` (that list's name, falling back to the default).
- **Filling:** the painter fills pattern names for every state/VP that has no hand-written name in
  that list. That covers states and VPs added later: the fill runs before every Save, so new ones
  get their Basilisk names without anyone asking.
- **Overrides:** a hand-written name that differs from the pattern counts as an override and is
  kept. Clearing it in the panel brings the pattern back.
- **Basilisk:**
  - states: `Sector #{hex3}`;
  - VPs: `Torment Nexus #{hex4}`.
- **Petite Charles:**
  - state pattern: `Petite Charles of {name:KUS}` (see question 3);
  - VPs: none;
  - keys renamed to `STATE_<id>_PETITE_CHARLES`, so the list works like the others;
  - effect `create_petite_charles`, keeping the name `TAK_build_petite_charles` already calls;
  - flag `state_name_petite_charles`.
  - The five swapped or out-of-date names become pattern names.
  - **Behaviour change:** building a Petite Charles will actually rename the state, which today
    does nothing.

### 4. Loc file layout (proposal)
One file per list, holding states and VPs together, sorted by state ID:
```
localisation/english/localized_state_names/
	names_ROQ_l_english.yml          Roqualian
	names_KTZ_l_english.yml          Katzen
	names_KUS_l_english.yml          Estalai
	names_BASILISK_l_english.yml     Basilisk
	names_TAK_l_english.yml          Takicardien
	names_PETITE_CHARLES_l_english.yml
```
```
l_english:
# Katzen names: generated by the painter (State setup > Localized names); hand edits are kept.
# Only names that differ from the default are listed.
 # 5 - New Iantrus
 STATE_5_KTZ:0 "Neu-Iantren"
 VICTORY_POINTS_11535_KTZ:0 "Neu-Iantren"
 # 7 - Kopawchagen
 VICTORY_POINTS_11757_KTZ:0 "Kopawchagen"
...
# Unused: provinces that are no longer victory points (kept, not in the effect)
 VICTORY_POINTS_1234_KTZ:0 "..."
```
**Why this layout:**
- One file per list makes adding or deleting a list a single file.
- States and VPs together mirror the panel and the effect branches.
- State-ID order is stable when owners change, so regenerating gives small diffs. The current
  owner grouping goes stale whenever states change hands.
- The `# <id> - <default name>` comments keep the file readable by hand.

**Encoding:** UTF-8 BOM and CRLF stay; first line `l_english:`. Same-as-default lines are dropped,
which shrinks the files from 29.9k lines to roughly 12k: about 7.6k names once Basilisk covers
every state, plus one comment per state. The 10 old files plus the Petite Charles
file become these 6.

**Default names:** they stay where they are (`state_names_l_english.yml`,
`victory_points_l_english.yml`, the 14 custom state keys). The painter already owns VP sorting
there.

### 5. Painter UI
**State setup sidebar**, under the state title: a **Localized names** checkbox.
- While it is on, a plain map click selects a state instead of painting (Shift-click still works
  as now).
- The panel shows a **Default** box first: the state name and each VP (`VP 11535 · value 10`),
  editable. These edits write the normal default keys.
- Below it comes one box per list, in registry order (Katzen, Roqualian, Estalai, …), each with
  the same rows.
- An empty row means "same as default", and the default is shown greyed. Pattern names are shown
  greyed with "pattern"; typing overrides them, and ↺ clears an override.
- **Apply names** stages one Undo step: the changed loc files plus the regenerated effects file.
  Save writes them, with backups.

**Name lists… dialog:**
- A table of the lists.
- **New list:** label; suffix (A–Z, 0–9 and `_`, unique); effect and flag names, defaulted to
  `rename_state_<label>` / `state_name_<label>` and checked to be unique; VPs yes/no; optional
  patterns.
- It creates the loc file and adds the effect on Apply.
- Rename the label, reorder, or delete. Deleting warns when decisions, events or focuses still call
  the effect.

**States / regions / VPs → Edit state:** gets the same panel as a "Localized names" tab (cheap
once the panel exists).

### 6. Code
- **`state_names_model.py`** (no Tk, reuses `Documents`, `parse`, `World.localisation` and the
  geography store's VP records):
  - `NameList`, and loading and saving the registry;
  - `state_names(sid)` → default and per-list rows;
  - `set_names(sid, list_id, {key: text})`;
  - pattern evaluation, `fill_patterns()`, `render_list_file(list)`, `render_effects()`,
    `sync()` (stages only the files that changed).
- **`state_names_ui.py`:** `LocalizedNamesPanel` and `NameListsDialog`.
- **`painter.py`:** the checkbox and click mode, `inspect_state` → `panel.show(sid)`, and
  `fill_patterns()` hooked into the `prepare_save` path.
- **`agent_tools/migrate_localized_state_names.py`:** a one-off that runs through the model.
  - It reads the 11 old files and builds the registry.
  - It drops same-as-default lines and moves the 12+2 orphan VP keys to "Unused".
  - It renames the Petite Charles keys, applies the patterns and writes the 6 new files.
  - It regenerates the effects, deletes the old files, wires lok_debug.18 to `reset_state_names`,
    and prints a report.
  - Backups go to `legacy_of_kattail_painter/painter_data/backups/`.
- **`test_state_names.py`:**
  - trimming;
  - effect generation (no branch for an uncovered state; resets in a covered one);
  - pattern fill and overrides;
  - the Petite Charles key move;
  - a new list end to end;
  - BOM/CRLF and `l_english:` kept;
  - no duplicate keys;
  - every key the effects reference exists.

### 7. Checks before handing over
- All painter tests pass.
- The migration report:
  - per-list counts before and after;
  - every effect name used in `common/`/`events/` still exists;
  - every `set_state_name`/`set_province_name` key is defined;
  - the effects file parses.
- A Tk smoke run (hidden window, nothing saved): toggle the panel, edit a Katzen VP and see the
  effect branch change, create a list, add a state and see the Basilisk name appear.
- In game, for the user to run with the debug events: Katzen, Roqualian, Basilisk, then restore;
  a KUS nationalist rename on a state with no Estalai names (nothing should happen); building a
  Petite Charles.
- No game run by the agent.

## Risks and pushback
- **Changes for players mid-game.** Trimming means a list renames fewer things. A state that was
  Katzen and then gets the Estalai rename keeps its Katzen names when Estalai has none for it.
  That is what was asked ("does nothing"), but it differs from today, where every rename
  overwrote everything.
- **Hand edits to the effects file are lost.** It becomes generated. Today it holds nothing but
  these effects; the header will say so.
- **Effect size.** Basilisk with full coverage means about 1900 branches (`if`/`else_if` chain
  on a state id). Today's effects are already 1564 branches each, so it's no worse. Trimming makes
  KUS (57) and TAK (34) tiny.
- **`reset_state_name` / `reset_province_name`** are standard HOI4 effects. Validator and game
  checks still apply.
- **Space states** (XEN/MUN) were never in any list; see question 2.

## Questions (defaults in bold)
1. When a list renames a covered state, names it lacks: **reset to default** (no leftovers from a
   previous list), or leave whatever the state shows now?
2. Basilisk pattern for "all added states and VPs": **every non-space state and its VPs
   (1564 + new ones), overwriting the 11 stray Basilisk VP names**, or space states (XEN/MUN) too?
3. Petite Charles base name: **`{name:KUS}`** (matches 692 of 695 today) or the Takicardien name
   (687; it's a Takicardie mechanic)? Should it rename the state's VPs too (**no**)?
4. Takicardien (TAK) list: it has 34 differing states but no effect. **Add `rename_state_takicardien`**,
   or leave it effect-less?
5. Orphan VP keys (provinces no longer VPs): **keep in an "Unused" section**, or delete?
6. Loc layout in section 4 (**one file per list, state-ID order**), or keep separate state/VP files?
