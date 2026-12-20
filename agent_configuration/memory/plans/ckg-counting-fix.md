# CKG counting, founding estates and UI follow-up — 2026-12-01

## Requested outcome

- Correct inflated house state counts after annexation / Kattensbach establishment.
- Split owned starting TAI land between Pawlissier and Chameownix at coronation;
  keep Tailsbaden (84) as Crown land. Current history: 13 TAI states, 12 eligible,
  so six per house. Subsequent regional house grants remain about one third.
- Revocation costs 50 PP, retains all-house -5 opinion and last-state protection.
  Grants remain free. Preserve state-local 30-day cooldown.
- Remove the vertical gap between house cards.
- Remove the experimental CKG focus background, its routes and dedicated assets.

## Evidence and milestones

- [x] Read current source, guide/memory and the user's new error log.
- [x] Diagnose loop-variable collision: `for_each_loop value = noble_house_id`
  creates a temporary variable, while tally/drift/seat loops write a normal variable
  of the same name. The log reports non-terminated/broken loops at all five sites.
  Native effects documentation describes `value` as temporary; local Data structures
  documentation describes its effect-block lifetime across scripted calls.
- [x] Separate iterator names and add a regression for the weekly refresh sequence.
- [x] Implement equal starting-region grants and the 50 PP revocation cost.
- [x] Tighten the card grid and remove the inlay/assets/generator.
- [x] Review changes, validate references/localisation/scripts and update memory.

Do not modify map/history ownership or unrelated existing work. No game run has
yet been performed by the assistant. The screenshot's inflated numbers are cached
tallies; actual state ownership must be distinguished from the display.


## Completed source changes

The weekly iterator is now `CKG_weekly_opinion_house`. The three tally loops use
bounded native `for_loop_effect` ranges [101,113), the drift loop uses its own
`CKG_drift_house` range, and seat allocation uses `TAI_seat_house` in [101,114).
No regular `noble_house_id` counter remains in those paths. The selected state's
estate ID is copied into `CKG_counted_estate` before writing country array entries.
This prevents scope-dependent indexing and the temporary/regular alias collision.

Coronation builds an owned-state list from TAI's verified original territory:
69, 78, 535–538 and 1452–1457. It splits that list into equal halves, six states
per founder at the current start date, and grants the complete halves. A transient
`CKG_founding_grants_active` flag bypasses the normal one-third grant for these two
families only, then clears. Foreign or later-annexed territory is not part of this
starting-region list. Tailsbaden 84 is excluded. If starting land was lost, other
owned land outside 84 can fill the existing two-state minimum. Odd remaining counts
split with at most one state's difference. The coronation requirement now counts
four Crown states outside Tailsbaden. Subsequent house grants retain one-third
regional grants, minimum two, and scaling land expectations remain unchanged.

`constant:ckg_estates.revocation_pp_cost = 50`; the reclaim branch requires at least
that much PP and charges once after its availability guard passes. Crown grants
have no PP charge. Last-state protection, all-house -5 opinion and the independent
30-day state cooldown remain. Requirement and action tooltips show 50 PP.

House grid rows now match the 100-pixel card texture, instead of 130 pixels. The
card container and four-line stats text bounds were tightened accordingly.

Removed the CKG inlay registration from CAT_KINGDOM_TREE, its GUI/GFX/definition,
nine dedicated DDS tiles and the dedicated generator. All 67 substantive focuses,
existing territory requirements and original (nonexperimental) art remain. No
replacement background or route lines were introduced.

## Files changed in this follow-up

- `common/national_focus/CAT_KINGDOM.txt`
- `common/national_focus/TAI.txt`
- `common/script_constants/CKG_estates_constants.txt`
- `common/scripted_effects/CKG_estates_effects.txt`
- `common/scripted_effects/LOK_scripted_effects.txt`
- `common/scripted_effects/TAI_estates_scripted_effects.txt`
- `common/scripted_triggers/CKG_estates_triggers.txt`
- `interface/TAI_estates.gui`
- `localisation/english/CKG_estates_l_english.yml`
- `agent_tools/validate_ckg.py`
- `agent_tools/test_ckg_estate_counting.py` (new focused replay regression)
- `agent_configuration/memory/CURRENT_STATUS.md`
- `agent_configuration/memory/DECISIONS.md`
- `agent_configuration/memory/plans/ckg-counting-fix.md`
- `agent_configuration/memory/plans/tai-ckg-estates-implementation.md`

Removed:

- `common/focus_inlay_windows/CKG_focus_background.txt`
- `interface/CKG_focus_background.gui`
- `interface/CKG_focus_background.gfx`
- `agent_tools/generate_ckg_focus_background.py`
- `gfx/interface/TAI_estates/CKG_focus_herzlands.dds`
- `gfx/interface/TAI_estates/CKG_focus_herzlands_1_0.dds`
- `gfx/interface/TAI_estates/CKG_focus_herzlands_2_0.dds`
- `gfx/interface/TAI_estates/CKG_focus_herzlands_0_1.dds`
- `gfx/interface/TAI_estates/CKG_focus_herzlands_1_1.dds`
- `gfx/interface/TAI_estates/CKG_focus_herzlands_2_1.dds`
- `gfx/interface/TAI_estates/CKG_focus_herzlands_0_2.dds`
- `gfx/interface/TAI_estates/CKG_focus_herzlands_1_2.dds`
- `gfx/interface/TAI_estates/CKG_focus_herzlands_2_2.dds`

## Validation performed

- `python -B agent_tools/validate_ckg.py`: passes Parliament/cabinet/estate contracts,
  history-derived 12-state founding list, five bounded loops, one-third subsequent
  grants, 50 PP availability/payment, preserved tyranny/last-state/cooldown rules,
  compact row geometry, removal of the inlay/assets, localisation/BOM/references.
- `python -B agent_tools/test_ckg_estate_counting.py`: 2 tests pass. Replays the actual
  tally-prefix and weekly-iterator source against current TAI/SIL history fixtures,
  starting with a deliberately corrupted cache of 999. Ten weekly pulses before
  a Kattensbach-sized regional allocation and 33 after it keep founder counts at
  6/6, count each owned state once and preserve state metadata. The other test
  reproduces nontermination when a temporary value shadows a normal while-counter.
  This narrow arithmetic/scope model is not a HOI4 engine emulator; region selection
  is a fixture, not an execution of the national focus or grant helper in game.
- `python -m py_compile agent_tools/validate_ckg.py agent_tools/test_ckg_estate_counting.py`: passes.
- `python agent_tools/validate_map.py`: passes (21515 provinces, 20926 state-assigned,
  413 strategic regions, no X crossings); no map/history ownership file was edited.
- Existing `loc_analyzer.py` helpers used read-only: BOM/header preserved, tokens
  resolve. Searched active common/events/history/interface source: no remaining
  references to the removed experimental CKG inlay or its textures.
- Reviewed the complete 534-line follow-up source diff against pre-follow-up copies,
  plus the new test/validator changes. Existing unrelated dirty work retained.
- `git -c core.fsmonitor=false diff --check` and `git -c core.fsmonitor=false diff --stat`:
  pass, with existing newline notices only. No generated caches/backups retained in
  the source patch.

## Remaining / unverified

No assistant-run game or CWTools validation. Reload the scripts by restarting;
verify the new founding split in a fresh TAI campaign / fresh coronation. The
corrected tally can recalculate actual estate metadata on the next refresh, but
this patch does not attempt migration or redistribution in an already-established
kingdom. Test SIL annexation + Kattensbach, repeated weeks, card row spacing, 49/50
PP revocation boundary, unchanged free grants and absence of the focus background.

The new user log also contains a separate Purrsen-puppet leader-role failure
(`CKG_estates_effects.txt:555` in the previous source, missing character), alongside
previous unrelated map/model/history/Toolpack findings. Those were not changed by
this counting/layout/background follow-up; they require their own reproduction.

## Sources inspected

- User screenshot and current `Documents/Paradox Interactive/Hearts of Iron IV/logs/error.log`:
  0100.01.06–0100.01.13 reports nonterminated/broken loops at previous source lines
  LOK_scripted_effects 3471/3504/3545, CKG_estates_effects 617 and
  TAI_estates_scripted_effects 62.
- Installed `documentation/effects_documentation.md`, sections `for_each_loop`
  (value is temporary) and `for_loop_effect` (bounded range, end exclusive by default).
- `agent_configuration/references/wiki_doc/Data structures - Hearts of Iron 4 Wiki.md`,
  Variable types and array/loop sections (temporary lifetime across effect calls).
- Current `history/countries/TAI - Tailsbaden.txt` capital 84 and state owner data;
  `localisation/english/state_names_l_english.yml:87` resolves STATE_84 as
  Tailsbaden. Actual roster texture is 260×100.
