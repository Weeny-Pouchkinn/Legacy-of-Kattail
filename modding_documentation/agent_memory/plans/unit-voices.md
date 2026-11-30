# Unit voice assignments (2026-11-29)

## Milestones

- [x] Inspect model assignments, existing voices, country tags and native assets.
- [x] Apply verified assignments using native sound pools and playback settings.
- [x] Check parsing, sample resolution, unique mod IDs and complete mappings; review diff.
- [x] Resolve NKO and West Flusion clarification: NKR Russian, WSF Polish.
- [x] Add the follow-up assignments and validate the complete set again.
- [x] Replace conflicting native FRA/PER/PRC definitions at their exact virtual paths.
- [x] Validate the mounted asset set and document the duplicate-registration fix.

## Scope and evidence

German: every tag whose infantry entity clones the Katzen model in
`gfx/entities/z_lok_units_infantry.asset` (32 tags).
French: PER, ROQ, LMB, TAK, ALK, CRE, KEP, LTR (Loutterie).
Chinese: SLR. Spanish: GAL. Russian: KRO, YIN, ACR, SOB, NKR, BAZ, DAW.
Polish: MER, WSF. British: KTN, SMP. Greek: KAP. Italian: PRC. Finnish: KUS.
Romanian: DRO, VAR, FRO, the species-26 tags in
`common/scripted_triggers/LOK_advisor_setup_tag_triggers.txt:502`.

User confirmed NKR (North Kronk) and chose Polish for WSF (West Flusion).
Follow-up: Russian BAZ (Bogdessa), DAW (Svitanok); British KTN and SMP
(Swamplands); Greek KAP (Kapybara); Italian PRC (Procione).
KAP is the specific Kapybara country in history/countries and has Greek names
in countries_l_english.yml; KPE is separately named Kapilan and is not changed.

Native source paths relative to the installed game:

- `integrated_dlc/dlc018_together_for_victory/sound/vo.asset`: GER/FRA/CHI/SPR/SOV.
- `integrated_dlc/dlc020_death_or_dishonor/sound/dd_vo.asset`: ROM.
- `dlc/dlc021_anniversary_pack/sound/vo_pol.asset`: POL.
- `dlc/dlc031_battle_for_the_bosporus/sound/botb_vo.asset`: GRE.
- The integrated Together for Victory file also supplies ENG and ITA.

Death or Dishonor is integrated for the declared 1.17 target; reuse its existing
sample definitions without copying audio or adding an ownership trigger to an
audio asset. ROM/POL/GRE have four native voice contexts; the other sets have five.
Greek samples require Battle for the Bosporus; the installed assets are present.
Preserve the native contexts and sample pools.

Existing ROQ/LMB French definitions remain. Change CRE's Italian pools to French
in its existing file. Add other country effects in `sound/z_lok_unit_voices.asset`.
FRA German and PRC Italian replace native entries in `sound/vo.asset`; PER French
replaces its native entries in `sound/goe_vo.asset`. The additive file no longer
contains these 15 effect definitions or their category registrations. Playback
requires a restart and remains unverified after this fix.

Developer description of tag-prefixed voice effects:
https://store.steampowered.com/news/posts/?appids=394360&enddate=1481128440

## Validation

Completed via `python -B -` (read-only checks using the repository's `model.parse`,
`scalar`, `child`): 59 registered countries, 288 effects,
945 distinct referenced sample definitions, all referenced WAV files present.
Follow-up adds 38 effects for eight countries; all 231 prior effects in the
combined asset were proven unchanged before writing.
All mapped effect fields (including ordered sample pools) equal the selected
native source; each native context exists exactly once per mapped country.
Mod soundeffect IDs are unique and each assigned effect belongs to Voices once.
Both edited audio assets parse; existing plain UTF-8/CRLF preserved.
Scoped `git -c core.fsmonitor=false diff --check -- sound/CRE_Italian.asset
modding_documentation/agent_memory/CURRENT_STATUS.md
modding_documentation/agent_memory/DECISIONS.md` passes; untracked asset checked
with `git -c core.fsmonitor=false diff --no-index --check -- NUL
sound/z_lok_unit_voices.asset`. Full diff check now reports unrelated concurrent
trailing whitespace in common/scripted_triggers/lok_species_trait_scripted_triggers.txt:28;
that file was not changed by this task. Diff/stat and representative new output
inspected. All generated effect blocks checked against native data.
No localisation, history, map, descriptor or compatibility version edits.
No game launch, playback test or CWTools diagnostics performed. FRA/PER/PRC native
override precedence and cosmetic-tag behavior remain engine checks.

## Files and identifiers

- `sound/z_lok_unit_voices.asset`: 258 added `<TAG>_infantry_<context>` definitions
  for 53 countries, plus their Voices category registrations.
- `sound/vo.asset`: native snapshot with FRA German and PRC Italian (10 effects).
- `sound/goe_vo.asset`: native snapshot with PER French (5 effects).
  Follow-up IDs: `NKR_infantry_*`, `BAZ_infantry_*`, `DAW_infantry_*`,
  `WSF_infantry_*`, `KTN_infantry_*`, `SMP_infantry_*`, `KAP_infantry_*`,
  `PRC_infantry_*`.
- `sound/CRE_Italian.asset`: five existing `CRE_infantry_*` pools changed to French;
  existing filename and playback settings retained.
- This plan, `CURRENT_STATUS.md`, `DECISIONS.md`: task state and choices.
- `sound/ROQ_French.asset`: unchanged; its ten existing effects were validated.

German tags: AUR, BSS, CAT, CLE, DOM, ELO, FOD, FRA, FSR, HIM, HYP, IMF, KKH,
KKN, KPK, KVK, LIO, MEC, MEO, MEW, NAV, NEU, NKB, OST, PAW, PRL, PTQ, RQA,
SIL, STR, TAI, WPR.

## Remaining work

No mapping clarification remains. Launch the mod and check selection, movement,
combat and retreat, especially FRA, PER (with GoE), PRC and KAP (with Battle for
the Bosporus). Check cosmetic tags. The native-overwrite correction below is
implemented but has not yet been exercised in game.

## Native overwrite correction (user-reported PRC Chinese playback)

Previous static checks validated mod-only uniqueness; they did not establish that
native declarations were overwritten. The user reported PRC still speaks Chinese.
The current external `../../logs/error.log:7-36` confirms that all 15 FRA/PER/PRC
effect IDs were already added and their category registrations also collided.
The late additive file was therefore insufficient. Those earlier overwrite
assumptions are superseded by this observed engine evidence.

Use same-virtual-path native file replacements, preserving other native content.
This task explicitly requests an overwrite; a full native audio-file snapshot is
necessary to preserve all declarations sharing that indivisible virtual file.
No descriptor replace_path changes and no copied audio binaries. Only the 15
mapped effect blocks differ semantically; trailing whitespace was trimmed in the
new snapshots so their diffs are clean. The other 1,156 blocks in vo.asset and
501 in goe_vo.asset match the native source after trailing-space normalization.
All 254 remaining additive effects are unchanged.

Snapshot source SHA256:

- Integrated TfV vo.asset:
  `4cbfa03f8ccb3bb99a9f387c966ed3d61b2bd7a006398854b1554604244b6080`.
- GoE goe_vo.asset:
  `448787ab563280254a1b9fd81a659d39582525bad7ded756ba3cd2945db9307e`.

Validation via `python -B -`: constructed the mounted sound path table (native,
integrated DLC, installed DLC, mod overrides); exactly one effect definition and
one Voices registration for each of the 284 mapped contexts across 58 countries;
all 876 referenced samples resolve to existing audio. All pools and playback
fields match the intended native languages; PRC has only Italian samples. Verified
unchanged native blocks as above. This is a static mounted-file check, not an
engine test. Snapshots need rebasing when their native source files change.
GoE-disabled behavior is untested: inherited GoE definitions still reference its
native sample files, just as in the installed source snapshot.

`git -c core.fsmonitor=false diff --check` still finds only unrelated existing
species-trigger whitespace at line 28. Scoped tracked-file checks and
`git -c core.fsmonitor=false diff --no-index --check -- NUL <asset>` pass for all
three audio assets. Native-relative diff/stat reviewed; no new game launch.

## 2026-11-30: KUS Finnish voices

Added KUS_infantry_idle, KUS_infantry_neutral_combat,
KUS_infantry_positive_combat and KUS_infantry_retreat to the additive asset and
its Voices category. Uses the four native FIN contexts from integrated TfV,
already preserved in sound/vo.asset, including all 69 samples and playback fields.
No native move_out context exists; none invented. Repository/native searches
found no existing KUS audio definitions (the similar model/focus IDs are unrelated).
No exact-path override is needed. All 254 prior additive effects are unchanged.

Validation: `python -B -` mounted-file regression passes for 59 countries,
288 mapped effects, 945 samples with actual audio, unique effect/category entries,
source-native settings/contexts, parse and UTF-8/CRLF checks. Reviewed
`git -c core.fsmonitor=false diff -- sound/z_lok_unit_voices.asset` and scoped
`diff --check` / `diff --stat`. No game launch; next: restart and hear KUS selection,
combat and retreat. The older 58/284/876 counts below the native-overwrite heading
are historical results before this addition.
