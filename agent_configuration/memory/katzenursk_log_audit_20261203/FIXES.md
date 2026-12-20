# Katzenursk playtest repairs - 2026-12-03

User authorized all catalogue fixes. Repository source/asset repairs are applied.
The seven addon-related groups have a prepared installer, tested on temporary
copies; **installed Workshop files remain unchanged** because those locations are
outside the agent's writable workspace. No game launch or CWTools run is claimed.

The original [audit](README.md), [message catalogue](catalogue.csv) and input
hashes remain the historical pre-repair evidence. This document and
`repair_status.json` record the follow-up, starting at HEAD `e788fa5e2` on
`new-muno-xenon`. Concurrent painter/localisation/focus-audit work is preserved.

## Applied behavior changes

- Katzenursk creates its locally owned ballistic-submarine prototype before
  opening the two half-finished production lines. Existing technology is not a
  prerequisite for the prototype. Both NEK integration alternatives guard their
  compliance/resistance changes; eligible productivity/coring benefits remain.
  [KUS.txt](../../../common/national_focus/KUS.txt#L6605).
- All five nuclear warhead branches attribute their per-hit threat to the
  launcher. Character retirement uses native character-scoped `retire = yes`
  once per character, eliminating the nested accumulating token loop.
  [LOK_scripted_effects.txt](../../../common/scripted_effects/LOK_scripted_effects.txt#L2502).
- Occupation decisions save the selected nation in the occupier's persistent
  `lok_pending_release_country` variable. Event eligibility, puppet creation and
  displayed names use that pointer. Both resolutions clear it. Existing
  `deciding_nation_fate` serializes interactions per occupier, with no global
  target shared between countries. [decision](../../../common/decisions/lok_general_decisions.txt),
  [event](../../../events/LOK_events.txt#L650),
  [localisation](../../../localisation/english/LOK_decisions_l_english.yml).
- Six CKG PM roles are defined on the actual characters in the character database.
  Appointment transfers/activates the actual character; dismissal deactivates
  the role and clears its visibility flag, retaining the reusable definition.
  [appointments](../../../common/scripted_effects/CKG_estates_effects.txt).
- MEW spawns its existing six-infantry `Meownichian Garrison` template with engine
  generated unit names, replacing the undefined partisan template/name payload.
  NEU/PAW coring reductions iterate the targeted country's owned states.
  [journal](../../../common/decisions/lok_journal_entries.txt).
- Scripted CLE/NEU/ROQ war effects recheck existence, current war/faction and subject
  relationships at execution. AUR treaty effects skip existing agreements.
  AUR resistance/compliance rewards guard only those effects, preserving the
  accompanying equipment/manpower/resource rewards.
- Generic Secret Weapons restores its authored four 50% research bonuses using
  existing electronics/nuclear/rocketry categories. The inherited `secret_bonus`
  label exists in installed `localisation/english/focus_l_english.yml:1038`.
  The obsolete Totaler Krieg idea check is removed; elections compare stability
  to 0.6. [generic reward](../../../common/national_focus/generic.txt#L1886).
- High Command checks owner existence before using owner scope, retaining last
  known location and confirmed-death data for unavailable characters. The
  generator preserves the authored labels/card layout; its source template is
  synchronized, its scrollbar restored and content extent includes the last card.
  [owner handling](../../../common/scripted_effects/lok_khc_effects.txt#L21),
  [generator](../../../agent_tools/generate_khc_registry.py).
- Ultra-heavy small texticon and the inherited rescue-raid button sprite are
  registered. Missing PAW/UMR focus icons now have existing registered icons.
  The latter repairs are candidates for the `_small` spam; its runtime origin
  is still unproven and needs a fresh log.
- Both event-picture DDS files have no mip chain and retain exactly the same
  decoded RGBA pixels. The Loxian mesh's embedded material paths now reference
  full DDS paths; the new DDS files reproduce the existing PNG pixels exactly.
  Roqualian attack audio is 44.1 kHz stereo, with duration retained within one
  sample. No new art or narrative was generated.
- KRO's capital is owned Magnitokronsk (1045), its highest authored individual-VP
  city (20 VP). Ownership was not changed. Six oversized impassable Jublio filler
  provinces were subdivided with IDs 21516-21521. State 1902 and strategic region
  413 retain their exact footprint, ownership and impassability. Definitions,
  coastal flags, adjacency cache and unit-stack positions are synchronized.
  Thirty-eight river pixels remove loops/orphan source and correct join/split
  markers. [Exact map edits and hashes](map_repairs.json).

## Outcome for every catalogue group

“Applied” means a source/asset repair is present and statically checked; fresh
engine confirmation is still required. The table accounts for all 35 groups.

| ID | Entries | Outcome |
| --- | ---: | --- |
| K-01 | 2 | Applied: eligible NEK compliance/resistance effects. |
| K-02 | 2 | Applied: submarine prototype exists before either production line. |
| K-03 | 124 | Applied: launcher-scoped threat for all five warhead types. |
| K-04 | 874 | Applied: country-local pending pointer, persistent text and cleanup; event behavior needs engine confirmation. |
| G-01 | 4,465 | Applied: one-pass native character retirement. |
| G-02 | 543 | Applied: obsolete mobilisation idea removed. |
| G-03 | 79 | Applied: authored generic research reward restored. |
| G-04 | 192 | Applied: real MEW garrison template and valid unnamed spawn payload. |
| G-05 | 80 | Applied: NEU and matching PAW reductions in state scope. |
| G-06 | 24 | Applied: six reusable database PM roles. |
| G-07 | 4 | Applied: 60% threshold uses 0.6. |
| G-08 | 4 | Applied: existing-war guards for Roqualian splinters. |
| G-09 | 6 | Applied: execution-time guards for CLE/NEU conquest effects. |
| G-10 | 32 | Applied: eligibility guards on AUR resistance/compliance changes. |
| G-11 | 2 | Applied: treaty-existence guards. |
| G-12 | 1 | Applied: guarded High Command owner lookups, including generated predicates; attribution still requires engine confirmation. |
| G-13 | 1 | Applied: owned capital 1045; startup validation passes. |
| G-14 | 1 | Applied: USF news references its forming country PRL. |
| V-01 | 5,082 | Candidate repairs applied: PAW/UMR missing focus icons. Actual spam origin still needs a fresh game log. |
| V-02 | 110 | Applied: ultra-heavy armour small texticon. |
| V-03 | 2 | Applied: lossless pixel-preserving event DDS export without mipmaps. |
| V-04 | 4 | Applied: restore current native rescue-raid sprite in the overridden core file. |
| X-01 | 6 | Prepared, not installed: valid version masks in six launcher/Workshop descriptor pairs. |
| X-02 | 25 | Prepared, not installed: TFR typo/ideologies, namespaced main theme and missing secret-station GUI. |
| X-03 | 54 | Prepared, not installed: Toolpack custom hulls, absent MAN conditions and unsupported coal controls/effects. |
| X-04 | 288 | Prepared, not installed: use existing native font in the TFR GUI. |
| X-05 | 2 | Applied: full Loxian DDS material paths and exact-image texture exports. |
| X-06 | 2 | Prepared, not installed: point music-player header to the addon asset's actual directory. |
| X-07 | 32 | Prepared, not installed: Toolpack BST radar/reactor IDs; hide the legacy rocket-tech helper because custom rocket sites use project progression. |
| A-01 | 10 | Prepared, not installed: ten actual Vorbis sources convert to 44.1 kHz; conversions validated. |
| A-02 | 10 | Applied: Roqualian attack sound resampled. |
| M-01 | 6 | Applied: six filler subdivisions plus river corrections; map validation passes. |
| I-01 | 2 | No speculative change: engine-repaired save theatre/front notices. |
| I-02 | 5 | No attributable script change: engine AI-command notices have no causal stack. |
| I-03 | 2 | No change: parser-summary lines are not additional defects. |

## Installing the prepared addon fixes

The source providers are installed Toolpack+ (`2735339350`) and TFR music
(`3350892196`), plus the six descriptor pairs listed in the original log.
Their locations under Steam Workshop and the parent user mod directory are
outside the agent's writable roots. No automatic-approval rejection occurred;
the agent did not attempt to bypass that restriction.

The bundle contains [review.patch](addon_fixes/review.patch) and
[manifest.json](addon_fixes/manifest.json): 39 source/GUI/metadata files and ten
music tracks. [The installer](../../../agent_tools/apply_playtest_addon_fixes.py)
defaults to preview, checks original hashes before writing, retains backups,
and treats repeat application as a no-op. It uses the locally available FFmpeg
from `imageio_ffmpeg` (or an explicit `--ffmpeg` executable) for music conversion.
It does not download tools or alter the active playset.

From the repository directory, run locally:

```powershell
python agent_tools/apply_playtest_addon_fixes.py --apply
```

The exact installer was applied to temporary copies: all 49 repairs succeeded,
then the second run applied zero repairs with 49 already repaired. Forty-eight
existing installed input hashes remained unchanged; the new GUI was not created
in the installed addon. The transcript is in the temporary audit snapshot's
`external-tests/apply-1.log` and `apply-2.log`. This is a staged-copy test, not a
claim of installation or engine compatibility certification.

## Validation performed

| Command/check | Outcome |
| --- | --- |
| `python -B agent_tools/validate_playtest_repairs.py` | Passed: prototype order/design owner, nuclear scopes/values, retirement, pending-pointer cleanup, war guards, real template, state coring, image pixels/paths, DDS mip metadata, sound rate, sprite definitions and exact map hashes. |
| `python -B agent_tools/validate_kusnurk.py` | Passed: ideology/coup/peace and the earlier eight approved repairs. |
| `python -B agent_tools/validate_ckg.py` | Passed: estates, Parliament, actual PM characters/database roles and references/assets. |
| `python -B agent_tools/test_ckg_agendas.py` | Nine tests passed. |
| `python -B agent_tools/test_ckg_estate_counting.py` | Four tests passed. |
| `python -B agent_tools/test_khc.py` | Fifteen tests passed, including unavailable-owner notification/location preservation. |
| `python -B agent_tools/generate_khc_registry.py --check` | Zero outputs differ; generator inputs retain authored labels/layout. |
| `python -B agent_tools/test_validate_map.py` | Twelve tests passed, including river connectivity/source preservation and indexed/RGB BMP header/palette/padding retention. |
| `python -B agent_tools/validate_map.py` | Passed: maximum ID 21521, 20932 state-assigned provinces, 413 regions, no X crossings. |
| `python -B agent_tools/repair_katzenursk_playtest_map.py` | Safe repeat: recorded output hashes match; no writes. |
| `python -B agent_tools/validate_startup.py --game 'C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV'` | Passed: 57199 localisation keys/layers and startup contracts; equipment coverage 129 modern/83 basic contexts. Missing-buildings states now correctly count as zero in the validator. |
| `python -B agent_tools/apply_playtest_addon_fixes.py --validate-audio` | All original hashes checked; all ten temporary conversions verified at 44.1 kHz. Installed files unchanged. |
| Installer `--apply` on a substituted temporary-copy manifest, twice | 49 repairs applied; second run changed zero. No installed-file mutations. |
| `python -X pycache_prefix=C:/Users/elowi/AppData/Local/Temp/lok-katzenursk-audit-20261203/pycache -m py_compile` with the eight changed/new Python files | Passed. |
| Brace/parse inspection of all 30 changed HOI4 text/UI blocks | Passed. |
| Changed English localisation BOM/header/duplicate checks; unique PM role tokens | Passed. |
| `loc_analyzer.py` via `runpy`, redirecting only its report write to temporary storage | Ran successfully; 2286 global missing-key candidates/8053 potentially unused keys. These are repository-wide heuristic findings, not a clean localisation result or defects newly introduced by this repair. Inherited vanilla keys such as `secret_bonus` exist; no new visible localisation keys were invented. |
| `git -c core.fsmonitor=false diff --check`, `diff --stat`, source diff review | Passed whitespace check; existing LF/CRLF notices only. Concurrent unrelated work preserved. |

Important IDs: existing focus/event/character/PM/sprite IDs retained;
`lok_pending_release_country` is the new country-local pointer, cleared by both
`lok_peace.1` outcomes. Added sprite `GFX_unit_ultra_heavy_armor_icon_small`;
restored inherited `GFX_leader_rescue_raid_button`. Added provinces 21516-21521.
Prepared external main-theme identifier: `tfr_lok_main_theme`, with references
and existing translated text updated together. No recurring world scans added.

Remaining work: install the prepared external changes locally and run the game
with fresh logs. Exercise both civil-war choices, submarine reward, nuclear
types, occupation options, PM appointments/dismissals, High Command and the map.
Confirm whether V-01 spam is eliminated; if it persists, its producer still needs
runtime identification. The earlier explicitly deferred F-2 Dominion design
question remains deferred. No engine test result is implied by passing scripts.

## Exact files changed by this repair

The machine-readable file list and per-group status are in
[repair_status.json](repair_status.json). It excludes concurrent unrelated work.
