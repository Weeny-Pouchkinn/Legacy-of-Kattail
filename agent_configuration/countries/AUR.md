# AUR: Auralia

## Notes (hand-written)

Fixed-wing jets use Flanker v7 from install_aircraft.py.

Meorwin retains the heavy tank speed and breakthrough bonuses. They do not extend to landcruisers.

**Story** (drafted by Claude from focus/event text 2026-12-06; correct freely).
The Imperial Regency (capital 1408) holds half of the Auralian megalopolis and
its shipyards in the northern Herzlands. Ruled by the Herald of the Kaiser
(fascism 51%), the fanatic who stayed loyal when Kaiser Kattail vanished and the
Imperium collapsed. Motive: rebuild His domain so it is ready when He returns;
hatred of "Unterflusionians", above all Roqualians. Written as a descent into
madness: descriptions turn all-caps and "I- HE" slips.

- `AUR_dreijahrige`: three-year forced industrialisation, slave labour,
  controlled thought, navy, air (Flopparnold big planes XOR Sogga swarms), army,
  Wunderwaffen ending in Continue Mondkanone.
- `AUR_the_wait_for_him`: purges, Elowia (A Dark Night), the south (Swallow the
  Free Sun, Purrlin-Lionsburg), optional Kusnurk detour, pact to split the south.
- After the south: Chew Slowly (constitution, Cult of the Return, pawns, capital
  to Katown, His Domain Shall Be Ready) XOR I- HE NEEDS IT ALL (Bend or Break,
  Katzkommissars, storm the Katown Pyramid, raze Meownich, His Domain Is Ready).
- Killing Roqualians or not sets `AUR_killed_roqualians` /
  `AUR_did_not_kill_roqualians` (events `AUR_event.20`, `.291`).

- Uniter from AUR_chew_slowly or AUR_i_need_it_all on. Only then can it core the Herzlands (80%). Threshold reductions of earlier focuses are saved until then. Exception: AUR_a_dark_night opens the cores of ELO at 20% at once.
- AI allies: `AUR_ai_seeks_nmi_pact` (33 to 66, on_startup) picks one of two AI strategy plans. Without it the AI asks the NMI only after June 104, if it could attack the south and has no pact with MEW. AUR_swallow_the_free_sun waits for one alliance focus until 105 and is not in the plans, because a plan ignores ai_will_do (lok_AUR_triggers.txt).
- The four named fleet rewards use complete modular variants. The Ultra-Heavy Battlecarrier remains fixed.

<!-- GENERATED BEGIN: agent_tools/country_overview.py, do not edit by hand -->

## Generated overview

- `AUR_REGENCY_TREE` in `AUR.txt` has selector tags AUR. Includes 162 AUR_ focuses.
- `EMPTY_TREE` in `empty_tree.txt` has no literal selector tag.
  - Loaded at `events/AUR_events.txt:1150`
  - Loaded at `events/AUR_events.txt:1173`

Focus trees: `AUR_REGENCY_TREE`, 162 focuses. Coordinates are absolute (relative chains resolved).

### Branches (root focus, size, x range, y range, gate shared by most of it)

| root | focuses | x | y | gate |
|---|---|---|---|---|
| `AUR_dreijahrige` | 140 | -6..23 | 0..30 | - |
| `AUR_the_wait_for_him` | 123 | -2..23 | -1..30 | - |

### Country flags gating focuses (count, x range, where set)

- `AUR_did_not_kill_roqualians`: 2 focuses, x -5..13; set in events/AUR_events.txt:844 (AUR_event.291); common/national_focus/AUR.txt:1891
- `AUR_killed_roqualians`: 2 focuses, x -3..19; set in events/AUR_events.txt:612 (AUR_event.20); events/AUR_events.txt:836 (AUR_event.291); common/national_focus/AUR.txt:1897
- `formed_css`: 1 focuses, x 18..18; set in events/LOK_journal_events.txt:924 (LOK_MEW.2); events/LOK_journal_events.txt:941 (LOK_MEW.2); common/decisions/lok_journal_entries.txt:860
- `AUR_kpk_agreed_autohubs`: 1 focuses, x -2..-2; set in events/AUR_events.txt:1279 (AUR_event.51)

### Files

- Focus trees: `common/national_focus/AUR.txt`
- Events: `events/AUR_events.txt`
- Decisions: `common/decisions/AUR_decisions.txt`
- Scripted effects: `common/scripted_effects/AUR_scripted_effects.txt`
- Ideas: `common/ideas/lok_AUR_ideas.txt`
- Characters: `common/characters/AUR.txt`
- Localisation: `localisation/english/countries/AUR_l_english.yml`
- History: `history/countries/AUR - Imperial Regency.txt`
- Event namespaces: `AUR_industry` (6 events, AUR_events.txt), `AUR_event` (98 events, AUR_events.txt)
- Decision categories (in lok_general_decision_categories.txt): `AUR_industrialization_cat`, `AUR_commissars_cat`, `AUR_chew_slowly_cat`
- Validators: `agent_tools/validate_herzlands.py`, `agent_tools/validate_naval_designer.py`

<!-- GENERATED END -->
