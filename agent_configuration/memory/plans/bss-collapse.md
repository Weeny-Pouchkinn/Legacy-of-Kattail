# Sudflusionien (BSS) collapse - implementation plan

Status: implemented 2026-12-07 (Claude Code). Not run in game. Sections below describe what was built.
Source map: `Downloads/map-view.png` (1024x768 = provinces.bmp / 4), sampled per
province. All 45 BSS states are covered, none is split between colours.

"X years in" = from game start (100.1.1) unless said otherwise.

## Regions

| Colour | Phase 1 owner | Phase 2 owner | States |
| --- | --- | --- | --- |
| Red (11) | WHA Republic of West Harania | - | 853 854(BSS capital) 855 856 857 858 859 860 861 862 863 |
| Blue (6) | EHA Kingdom of East Harania | - | 429 443 447 864 865 867 |
| Green (1) | KIP Free Katzen Republic of Kipu | - | 434 |
| Yellow (11) | FEN Ice Kingdom of Antarctica | PEN Penguin Communities | 440 442 455 456 508 866 870 871 872 877 878 |
| Magenta (9) | FEN | JAA Jaatunud Protocracy | 445 448 450 451 454 873 874 875 876 |
| Cyan (7) | FEN | ULA Ultravisionary Loxian Authority | 446 449 452 453 868 869 879 |

Regions are defined by the new tags' cores, not state lists: script uses
`is_core_of = WHA`, `WHA = { all_core_state = ... }` etc.

## New tags (all free per `id_check.py`)

| Tag | Ruling party | National species ideas | Start cores | Colour |
| --- | --- | --- | --- | --- |
| WHA | social_conservative | Haranian (21) | red | #7F0000 |
| EHA | neutrality | Haranian (21) | blue | #001AAF |
| KIP | authoritarian_democratic, leader Kattman | Katzen (1) | green | #007F7F |
| FEN | neutrality | Loxian (12) + Penguin (23) | yellow + magenta + cyan | #9FD3E6 (my pick) |
| PEN | socialism | Penguin (23) | yellow | #6AE2AB |
| JAA | authoritarian_democratic | Loxian (12) | magenta | #AC00FC |
| ULA | fascism (= National Mysticist) | Loxian (12) | cyan | #5230FC |

Built with painter code (`CountryStore.apply(create=True)`, one-off script, backup
`painter_data/backups/save_20261207_164054_379295`): tag registration,
`common/countries`, history, names, placeholder flags (solid tag colour, to be redone).
Every successor spawns with 2 "Basic Garrison" divisions (4 infantry) per state
(`constant:bss_collapse.garrisons_per_state`). Starting tech: copy of BSS's
list. No OOB of their own (they get a share of BSS's army). Capital = highest-VP
state of the region (WHA: 854 Teho).

**HRN "Harania"** is a cosmetic tag (the mod's formables all use
`set_cosmetic_tag`), colour `#FDF38B` in `common/countries/cosmetic.txt`, names:
democratic and communist gov groups "Republic of Harania", neutrality gov group
(neutrality, authdem) and fascism "Restored Haranian Kingdom". Placeholder flag: solid #FDF38B. United Harania is checked with `has_cosmetic_tag = HRN`.

## Game start (history)

- Yellow/magenta/cyan states: remove `add_core_of = BSS` (868 has it twice),
  add `set_demilitarized_zone = yes`.
- New tags' cores per the table.
- Demographics (painter block, via `demographics.set_local_draft`): yellow
  species 23 / minority 1, magenta and cyan species 12 / minority 1. Cultures
  untouched. Red/blue/green unchanged.
- `on_startup` (`common/on_actions/BSS_collapse_on_actions.txt`): global flag
  `bss_timeline_started` (AI date gates read its `days >`), schedules `bss_collapse.1`.

## Kattman Pawburg (`BSS_Kattman_Pawburg`)

- New character in `common/characters/BSS - Bundesstaat Sudflusionien.txt`,
  portrait imported from the user's PNG through `CharacterStore.edit_portrait`
  (large + generated small, `GFX_portrait_BSS_Kattman_Pawburg`).
- Roles: political_advisor (trait `BSS_Kattman_trait`), corps_commander (skill 2
  placeholder), country_leader authoritarian_democratic (oligarchic_democracy).
- Trait: reuse `BSS_Kattman_trait` (`common/country_leader/KTZ_traits.txt`, loc
  already "Esoteric Researcher"; only other user is the commented-out
  KTZ_Kattman). Modifiers replaced with `special_project_speed_factor = 0.15`.
- BSS history: `recruit_character`, `activate_advisor`, promoted as authdem party
  leader. Dietrich stays BSS leader (neutrality).

## Katzen High Command

Registry `agent_tools/data/katzen_high_command_members.json`, then generator
(`--dry-run`, `--write`, `--check`) and `test_khc.py`:
- id 12 `BSS_Dietrich`, BSS, "Intelligence Head", initial.
- id 13 `BSS_Kattman_Pawburg`, BSS, "Esoteric Researcher", initial.
BSS becomes KHC-eligible (it owns members). On collapse: Dietrich snapshot then
`retire` without `leader_is_dead` -> Missing. Kattman: snapshot after
`set_nationality = KIP`, then `lok_khc_notify`.

## Event tree (`events/BSS_collapse_events.txt`, namespace `bss_collapse`)

```
on_startup ── after @BSS_COLLAPSE_DELAY (730 d) ──> .1
.1  BSS "The future of Sudflusionien"
 ├ a) Stabilize (AI 33) ── FEN-cored BSS states: BSS core, remilitarize ──> news .2
 └ b) Collapse  (AI 66)
     ├ AI BSS: bss_collapse_split ──> news .3
     └ player BSS ──> .4 pick (WHA / EHA / KIP / FEN)
                        └ split, chosen tag first, change_tag_from ──> news .3
bss_collapse_split ── FEN: after @BSS_FEN_COLLAPSE_DELAY (730 d) ──> .10
.10 FEN (hidden, unavoidable): bss_collapse_fen_split ──> news .11
     └ player FEN ──> .4 pick (PEN / JAA / ULA), same pattern

Decisions (Journal Entries, lok_journal_entries_cat)
 bss_form_harania (WHA or EHA, owns/controls all WHA+EHA cores) ── cores + HRN cosmetic
 bss_eha_harania_war "Make the Haranian Crown Whole Again" (EHA) ── war on WHA ──> news .20
   on_capitulation_immediate: WHA capitulates ──> news .21 (East wins, reunification)
                              EHA capitulates ──> news .22 (West wins, reunification)
 bss_pen_paluush_integration (PEN, 365 d after independence) ──> .30 to PLR
   .30 PLR "Penguin integration request"
    ├ a) Accept (AI 100) ── PEN outer mayorland puppet ──> news .32
    └ b) Refuse ──> .31 to PEN (refused notice)
 bss_ula_loxian_war (ULA) ── war on JAA ──> news .40
   on_capitulation_immediate: JAA capitulates ──> news .41 (ULA wins)
                              ULA capitulates ──> news .42 (JAA wins)
 bss_hrn_haranian_birthright (HRN) ── war on JAA and/or ULA,
   all their owned states into potential_cores_array ──> news .50
```

## Events to write later (all loc is one-line placeholder now)

| Event | Kind | Who sees it | About |
| --- | --- | --- | --- |
| bss_collapse.1 | country | BSS | stabilize or collapse choice |
| bss_collapse.2 | news | all | Sudflusionien stabilizes |
| bss_collapse.3 | news | all | Sudflusionien collapses into four states |
| bss_collapse.4 | country | player of BSS/FEN | pick a successor |
| bss_collapse.11 | news | all | Ice Kingdom of Antarctica collapses into three |
| bss_collapse.20 | news | all | East Harania attacks West Harania |
| bss_collapse.21 | news | all | East Harania wins, Harania reunified |
| bss_collapse.22 | news | all | West Harania wins, Harania reunified |
| bss_collapse.30 | country | PLR | Penguins ask for integration |
| bss_collapse.31 | country | PEN | Paluush refused |
| bss_collapse.32 | news | all | Penguins join the Paluush Realms |
| bss_collapse.40 | news | all | Loxian Authority attacks the Protocracy |
| bss_collapse.41 | news | all | Loxian Authority wins |
| bss_collapse.42 | news | all | Protocracy wins |
| bss_collapse.50 | news | all | Harania attacks the Loxian states (Birthright) |

Hidden (no text): .10. Pick-event options are `.4.o1`..`.4.o7`. Decision descs are
empty: Reunite Harania (formable), Make the Haranian Crown Whole Again, Penguin
integration (placeholder name), Loxian war (placeholder name "Unite the Loxians"),
Restore Haranian Birthright. No news for the formable.

## Decisions (`common/decisions/BSS_collapse_decisions.txt`)

All sit in the existing Journal Entries category (`lok_journal_entries_cat`); no new category.

- **bss_form_harania** "Reunite Harania": one decision, `tag = WHA` or `EHA`, not
  already HRN. Available: controls every WHA- and EHA-core state. Effect: own core
  on all of them, `set_cosmetic_tag = HRN`. AI takes it at once.
- **bss_eha_harania_war** "Make the Haranian Crown Whole Again": EHA, WHA exists, not at war with it,
  neither is HRN. `declare_war_on = { target = WHA type = annex_everything }`,
  global flag `bss_harania_war`, news .20.
- **bss_pen_paluush_integration**: PEN, PLR exists, no timed flag
  `bss_pen_independence_cooldown` (set for 365 d when PEN is created, so the
  wait applies to player and AI). Fires .30. Accept: `PLR = { puppet = PEN
  set_autonomy = { target = PEN autonomy_state = autonomy_outer_mayorland } }`,
  `PLR_OUTERMAYORLAND` cosmetic NOT applied: it has no name loc (HAR/KAR use it).
- **bss_ula_loxian_war**: ULA, JAA exists, not at war. War `annex_everything`,
  flag `bss_loxian_war`, news .40.
- **bss_hrn_haranian_birthright** "Restore Haranian Birthright": HRN, JAA or ULA
  exists. Declares war on each that exists; ROOT gets cores on every state they own.
- **bss_hrn_reclaim_kipu** "Reclaim Kipu": HRN, KIP exists. Cores on KIP's core
  states, war `annex_everything`. No AI date (AI takes it once Harania is united).

War decisions: always available to the player; `ai_will_do` is 0 until
`has_global_flag = { flag = bss_timeline_started days > @X }`
(EHA war 5 y = 1825 d, Loxian war 6 y = 2190 d, Birthright 8 y = 2920 d).
Outcome news: `on_capitulation_immediate` hook checks the war flag and the
capitulating tag, fires the news and clears the flag. A war ending without a
capitulation gives no news.

## Scripted effects (`common/scripted_effects/BSS_collapse_effects.txt` + `.md`)

See `common/scripted_effects/BSS_collapse_effects.md`. Order: KIP first, then
characters to KIP (unit transfers also move generals), then the player's pick +
`change_tag_from`, then WHA, EHA, FEN; each successor gets `region / remaining`
of the army and stockpile and its garrisons; BSS cores removed; FEN `.10` scheduled.
Before any state moves: heartland states (not FEN/KIP-cored) become Haranian with a
Katzen minority, Kipu becomes Katzen with no minority, BSS's blimp carrier divisions
are deleted and rebuilt for KIP in its capital (with the blimp flag). KIP gets level 4
land forts, coastal forts and anti-air (`constant:bss_collapse.kipu_fort_level`).
BSS has claims on the 27 southern states from game start (blocks releasing them);
stabilizing turns them into cores.

`bss_collapse_fen_split` (FEN scope): army split by state count, then PEN, JAA,
ULA get their cored owned states (player's pick first), PEN cooldown flag.
Only owned states move; occupied ones change owner and keep their controller.

## Tuning

`common/script_constants/lok_bss_collapse_constants.txt`: AI weights, army
shares, coring threshold. Day counts are file-scoped `@` constants in the event
and decision files (`days =` and `days >` do not take variables or constants).

## Loc

New `localisation/english/BSS_l_english.yml` (BOM, CRLF): events, news,
decisions, category, tooltips. One plain sentence each, marked
`#AI-Generated Placeholder, change later!`. Country and HRN names in
`countries_l_english.yml`, Kattman in `characters_l_english.yml` (painter).

## Edge cases (default handling)

- BSS gone before the date: nothing fires. FEN gone before phase 2: nothing.
- BSS at war: breakaways start at peace; the war ends with BSS.
- FEN holding extra land at phase 2: keeps it and survives as a rump.
- Formable needs control, not ownership, of the other half (vanilla style).

## Validation

check.py on changed files, generator `--check`, test_khc.py, id_check for every
new ID, painter test suite if painter code is touched. Not run in game.
