# Custom tooltip line breaks: audit and proposal

Status: **applied and verified in game (2026-12-05)**: the KUS Isle of Nyan decision now lays out correctly.
- The test (`lok_debug.99` and its loc file) ran and has been removed; result and rule below.
- `agent_tools/fix_custom_tooltip_newlines.py --write` brought 508 entries in 30 English loc files to the
  convention. It also removed the `LOK_change_state_manpower_tooltip` spacer (its call in
  `LOK_scripted_effects.txt` and its loc line). Originals are in
  `legacy_of_kattail_painter/painter_data/backups/tooltip_newlines_20261205_215347`.
- Deliberately left alone: the 26 technology advice tooltips, and `state_core_threshold_set_100`
  (it is also embedded via `$...$` in `LOK_journal_entries_l_english.yml`).
- Step 5, keeping it fixed: run `python agent_tools/fix_custom_tooltip_newlines.py --check` (exit 1 if any
  custom tooltip breaks the rule). It is not yet wired into the painter's Validation tab.

The sections below are the original audit and proposal, kept for the reasoning.

## The screenshot (KUS nationalist decision, "Effects when removed")

```
Isle of Nyan:
  Local Population: +75000.            <- add_manpower (game line)
  Compliance: +20.0%.                  <- add_compliance (game line)
  Productivity: +10.00%                <- increase_state_productivity: custom tooltip, no \n
The state's cultural makeup is hybridized with Estalai culture.   Changes name to Miausari.
^ add_state_culture: custom tooltip "\nThe state's ..."         ^ rename_state_kusnurk: set_state_name (game line)
  Katzentop is renamed to Kisapala.    <- set_province_name (game line)
  State is now a core of ...           <- add_core_of (game line)
```

The engine writes each tooltip line as *indentation + text*.

- **Certain from the screenshot:** a custom tooltip that starts with `\n` loses its indentation.
  - The engine puts the indent first and then the text. So the indent lands at the end of the line
    above, and the custom line starts at column 0.
  - `Productivity` is also a custom tooltip, but it has no `\n`, and it is indented correctly.
- **Very likely:** no line break follows a custom line that starts with `\n`.
  - The next effect (`set_state_name`) is glued on. The 3-space gap before "Changes name to" is that
    line's own indentation.
  - The mod's habit of starting tooltips with `\n` probably comes from this: authors pushed text
    onto a new line from the front instead of ending their lines.
- **Not settled without a game test:** whether the engine adds a break after a custom line with
  *no* `\n`.
  - Vanilla's 3,598 custom tooltips with no `\n` display fine in vanilla, which says yes.
  - The glued line above says no break follows a leading-`\n` one.
  - One test event decides the convention; see step 1 of the proposal.

## Audit (mod vs vanilla)

| | custom_effect_tooltip keys with English loc | starts with `\n` | ends with `\n` | `\n` inside | no `\n` |
|---|---|---|---|---|---|
| Vanilla | 5,405 | 334 (6%) | 1,081 | 876 | 3,598 (67%) |
| Mod | 552 (622 keys used) | 32 (6%) | 11 | 151 | 368 |

**The ones with the most reach.** These are shared scripted effects, so one loc fix repairs every
decision, focus and event that uses them. "Uses" counts direct calls plus calls of the wrapping
effect.

| Uses | Key | Effect | Problem |
|---|---|---|---|
| 27 | `smart_remove_buildings_tt1`, `_tt2` | `smart_remove_buildings` | starts with `\n` |
| 14 | `add_state_culture_tt` | `add_state_culture` | starts with `\n` (the screenshot) |
| 4 / 4 | `set_state_culture_tt`, `remove_state_culture_tt` | culture effects | starts with `\n` |
| 9 | `reset_base_state_population_tt` | `reset_base_state_population` | `\n` at both ends |
| 6 | `LOK_change_state_manpower_tooltip` | `LOK_change_state_manpower` | the whole text is `\n` (a spacer that papers over the same problem) |
| 3 | `kill_all_state_population_tt` | `kill_all_state_population` | `\n` at both ends |
| 3 | `increase_base_state_productivity_tt` | `increase_base_state_productivity` | starts with `\n`; its sibling `increase_state_productivity_tt` has none |
| 8 | `dismantle_wonder_tt` | `remove_wonder` | starts with `:\n` (a stray colon) |
| 8 | `FRA_tooltip_extra_focuses` | FRA focuses | starts with `\n` |

- **Other leading-`\n` tooltips:** 7 in decisions, 1 in focuses, 1 in events (e.g. the
  `FRA_remnant_alliance_tt*` family).
- **Fine as they are:**
  - The 11 naval tech "advice" tooltips start with `\n\n`; they are paragraphs in technology
    descriptions.
  - The 80 "Modify X by:" tooltips follow vanilla's own layout (vanilla's 270 don't indent their
    continuation lines either).
  - The 4 `attache_*_tt` lines in events/Generic.txt end with `\n` in front of a list, as vanilla
    does.

## Test result (lok_debug.99, 2026-12-05, user screenshots of options 1–5)

| Option | Seen in game |
|---|---|
| 1 no `\n` | custom line indented, but **Compliance +2 glued onto it** |
| 2 leading `\n` | blank line, custom line **not indented**, Compliance +2 glued and pushed to the next line by wrapping |
| 3 trailing `\n` | **correct**: own line, indented, Compliance +2 on its own line |
| 4 both | blank line, custom line not indented, Compliance +2 fine |
| 5 two plain lines | both on one line, the next game line wrapped |

**Rule (fits every case):**
- A game effect line is written as *indent + text + line break*.
- A custom tooltip line is written as *indent + text* with **no** line break.
- So:
  - a custom line without a trailing `\n` swallows whatever comes next;
  - a leading `\n` leaves the indent dangling on the previous line, which gives a blank line and
    an unindented custom line;
  - a line too wide for the tooltip wraps to column 0.

Options 6–8 were not needed. `set_state_name` behaves like any game line; the original glue came from
the custom culture line before it.

**Convention:** every custom effect tooltip *ends* with `\n` and never *starts* with one. A
multi-line tooltip ends with `\n` too; its continuation lines start at column 0, as in vanilla. A
deliberate blank line before a header is a separate spacer line ending in `\n`. This is the
"fallback" below; the "expected" option is ruled out (option 1).

## Proposal

1. **Settle the engine rule with one test (5 minutes).**
   - Add debug event `lok_debug.99`, "Tooltip line test". Each option shows a tooltip through
     `effect_tooltip = { ... }`, so nothing is executed. Inside `capital_scope`, each option puts
     the same pattern between two `add_compliance` lines:
     - a custom line with no `\n`;
     - one starting with `\n`;
     - one ending with `\n`;
     - two custom lines in a row;
     - a custom line followed by `set_state_name`;
     - a two-line custom tooltip.
   - Open it from the console with `event lok_debug.99` and take one screenshot of the hovered
     options.
2. **One convention, picked from the result.**
   - **Expected:** a single-line custom tooltip has no `\n` at either end. The engine then gives it
     its line and indentation like any other effect. A deliberate blank line before a header is a
     separate spacer tooltip, as vanilla's `generic_skip_one_line_tt` is.
   - **Fallback**, if the test shows custom lines never break by themselves: every custom line
     *ends* with `\n` and never starts with one. That keeps the indentation and stops the next
     effect gluing on. The cost is one possible blank line at the very end of a tooltip.
3. **Fix the shared effects first** (the table above). Remove `LOK_change_state_manpower_tooltip`'s
   bare `\n` and the stray `:` in `dismantle_wonder_tt`. That covers most of what players see,
   including this decision.
4. **Then the rest, by script.**
   - Rewrite the other leading/trailing `\n` tooltips to the convention.
   - Keep the UTF-8 BOM, CRLF, the first line and the `#AI-Generated Placeholder` comments.
   - Leave the tech advice and "Modify X by:" groups alone.
   - The script lists every change for review before writing.
5. **Keep it fixed.** A check (in `agent_tools/` and the painter's Validation) flags new custom tooltips
   that start with `\n`, consist only of `\n`, or have trailing spaces after a `\n`.
6. **Rename effects** (generated by the painter): no change needed once custom lines end properly.
   If the test shows `set_state_name` never starts its own line, the generator can place it first
   in each branch instead.

## Open question

- Expected convention (no `\n` at the ends) vs fallback: decided by the test in step 1, not by
  taste.
