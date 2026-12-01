# Kusnurk ideology mapping — 2026-12-01

Current user instruction supersedes the earlier mappings: nationalist/unitary
content belongs to social_conservative; technocrats return to authdem; neutrality
is reserved for a possible future kingdom. Preserve existing audit repairs,
new nationalist mechanics and concurrent focus-icon work.

## Milestones

- [x] Trace current nationalist focus/decision/modifier additions, event support
  splits, leader types, country/party names and historical flags.
- [x] Reclassify technocrats as authdem/technocracy and nationalists as social
  conservative/conservatism; redirect drift and guard branch availability.
- [x] Reassign names/party labels and flags; restore neutral placeholder identity
  without adding kingdom gameplay. Merge duplicate popularity shares safely.
- [x] Update regressions, inspect task diffs, validate encoding/identifiers and
  record the new mapping as superseding previous durable notes.

## Scope decisions

- Keep the later gestalt Basilisk transition, all game object IDs and starting
  country-history popularity values. Global ideology definitions are unchanged.
- Move the dormant recruited Basilisk's technocrat role with the technocrat
  party; its actual awakening still creates the existing gestalt leader.
- Reuse existing conservatism and technocracy subtypes; invent no new ideology.
- Social conservative receives the existing unitary name/ERL labels and current
  authdem flag. Authdem receives the current technocrat name/party/neutral flag.
- Neutrality regains the authored Kingdom of Kusnurk name, pre-Roko flag
  (`1685d2a7d^`, identical to the current conservative flag), and a generic
  `$neutrality$` party label. No royal lore, leader or gameplay is invented.
- Unitary cosmetic ideology localisation variants move to social conservative.
- Merge Jon's existing 20 conservative + 10 former-authdem nationalist support
  into 30 conservative; preserve all event popularity totals and other shares.

## Implemented behavior

| Path | Government | Leader subtype | Country / party |
| --- | --- | --- | --- |
| Nationalist / unitary | social_conservative | conservatism | Estalai Unitary State / ERL |
| Technocrat coup | authoritarian_democratic | technocracy | Estalai Technocratic State / UDR - Technocrats |
| Future kingdom placeholder | neutrality | none added | Kingdom of Kusnurk / generic ideology label |

- Both peaceful and rebel unitary outcomes, their party assignments and leader
  creation use social conservative. All five civil-war popularity distributions
  total 100 with unique keys; Jon's old 20 + 10 shares merge to 30 conservative.
- All 21 dedicated unitary focuses and three nationalist decisions now require
  social conservative. The category is hidden outside that government; an
  ongoing decision cancels on either government change or loss of control.
- One People, One Government now supplies social_conservative_drift, and its
  displayed tooltip uses the same modifier localisation.
- All 28 technocrat focus gates, coup/popularity/propaganda and Roko/provisional/
  restored leaders use authdem/technocracy. The dormant recruited Basilisk's
  technocrat role follows that party; the actual later gestalt event is retained.
- Names, party labels and all three flag sizes follow the new mapping. The
  generic unitary cosmetic name stays, and its three ideology-specific keys move
  from authoritarian_democratic to social_conservative.
- Neutrality uses the old Kingdom of Kusnurk name and pre-Roko flag. Its party
  uses the existing $neutrality$ label until kingdom design supplies actual text.
  No monarch, history change, focus or kingdom mechanic was added.
- Prior audit repairs, focus icons/layout and other nationalist mechanics are
  preserved. Existing starting country-history popularity values are retained.

## Exact files changed in this revision

- `common/national_focus/KUS.txt`
- `common/characters/KUS - Kusnurk.txt`
- `common/ideas/lok_KUS_ideas.txt`
- `common/dynamic_modifiers/KUS_dynamic_modifiers.txt`
- `common/decisions/KUS_nationalist_decisions.txt`
- `common/decisions/categories/lok_general_decision_categories.txt`
- `events/KUS_events.txt`
- `events/KUS_katzenursk_events.txt`
- `localisation/english/countries_l_english.yml`
- `localisation/english/parties_l_english.yml`
- `localisation/english/KUS_l_english.yml` (drift token and nationalist colour only)
- `tools/validate_kusnurk.py`
- `gfx/flags/KUS_social_conservative.tga`
- `gfx/flags/KUS_authoritarian_democratic.tga`
- `gfx/flags/KUS_neutrality.tga`
- `gfx/flags/medium/KUS_social_conservative.tga`
- `gfx/flags/medium/KUS_authoritarian_democratic.tga`
- `gfx/flags/medium/KUS_neutrality.tga`
- `gfx/flags/small/KUS_social_conservative.tga`
- `gfx/flags/small/KUS_authoritarian_democratic.tga`
- `gfx/flags/small/KUS_neutrality.tga`
- `modding_documentation/agent_memory/plans/kusnurk-final-ideology-mapping.md`
- `modding_documentation/agent_memory/plans/kusnurk-neutrality.md`
- `modding_documentation/agent_memory/plans/kusnurk-coup-and-audit.md`
- `modding_documentation/agent_memory/CURRENT_STATUS.md`
- `modding_documentation/agent_memory/DECISIONS.md`

## Identifiers and asset provenance

No event, focus, decision, character, modifier or persistent flag/variable IDs
are renamed. `KUS_one_people_one_government` retains `KUS_opop_drift` with its
modifier field reassigned. `KUS_event.22/24/42`, `KUS_katzenursk.1/3` and the
existing recruited leader IDs remain. Existing unitary cosmetic localisation
variants `KUS_UNITARY_STATE_authoritarian_democratic`, `_DEF` and `_ADJ` move
to the corresponding `KUS_UNITARY_STATE_social_conservative` keys. These are
implicit engine lookups, with no remaining active references to the old keys.

Flags are exact copies from the starting task snapshot: old authdem -> social
conservative; old neutrality -> authdem; old social conservative -> neutrality.
All restored neutral sizes also match `1685d2a7d^`, before the Roko flag change.
No generated art or TGA format conversion.

| Asset | SHA-256 |
| --- | --- |
| `gfx/flags/KUS_social_conservative.tga` | 8daf7ea112a1dfdde510d135f1a30dfe2a7b590f9532e228550c990ca181d2e6 |
| `gfx/flags/KUS_authoritarian_democratic.tga` | f03d39af6af454309f4a68e4aad89753a9273705241b93c30272326627507a1c |
| `gfx/flags/KUS_neutrality.tga` | 213fa03bc8e98d6e5e44acdd430bebc6749bdae582098b77084bc722c1f59c37 |
| `gfx/flags/medium/KUS_social_conservative.tga` | 74fc16d7b8feb19aa0c85689d416c584044be0c33c01e5732b7bb080fa2c15fe |
| `gfx/flags/medium/KUS_authoritarian_democratic.tga` | 954d80d87448ce9d6019d109b7d1f120089e1cd49990bf3423af0ebf30c16b82 |
| `gfx/flags/medium/KUS_neutrality.tga` | 9ed5d184e8e77421ee3d474f681ade9840d3098216bdb3675aa17bf3f8947e1e |
| `gfx/flags/small/KUS_social_conservative.tga` | 442c365e4b0f7a37bea737df2b6cbd7d19088dc8801b46fd9fd3b74401019091 |
| `gfx/flags/small/KUS_authoritarian_democratic.tga` | d57d796251eede9b75725c6de85dd69fc5dd167f30e6a4e33a3d4e8fe1c12ea5 |
| `gfx/flags/small/KUS_neutrality.tga` | 24257eca7b8780003f87df4d2952d0bab39af70b8243053b0610beb716027670 |

## Validation actually performed

- `python -B tools/validate_kusnurk.py`: passed, including 28 authdem gates,
  21 conservative unitary gates, both social-conservative unitary leaders,
  technocrat leaders and support/drift, the three decision government/cancel
  guards, all five unique-key popularity totals, name/party mapping and distinct
  flags. All eight prior approved audit regressions pass too.
- `python -X pycache_prefix=C:/Users/elowi/AppData/Local/Temp/lok_kus_pycache
  -m py_compile tools/validate_kusnurk.py`: passed, cache output outside repository.
- `loc_analyzer.py` ran via its actual main (runpy), redirecting only its output
  file to temporary storage. Current whole-repository snapshot: 2,283 missing /
  8,049 potentially unused keys. Earlier totals predate additional nationalist
  and icon work; these counts are not reported as a clean localisation result.
  Direct changed-key/BOM/header/duplicate checks pass.
- Snapshot comparisons: all 9 flag files match their exact intended source
  bytes; neutral flags also match historical pre-Roko bytes. Original BOM and
  newline conventions are retained in every edited text file.
- Exactly 49 focus blocks changed from this task's starting snapshot (28
  technocrat gates / 21 unitary gates); focus IDs/icons/layout/other branches
  remain. All 218 KUS focus IDs and prerequisite/relative-position links resolve.
- Only KUS_event.22/24/42 and KUS_katzenursk.1/3 changed among their event files;
  all later gestalt, diplomacy, refusal and other audit-fix events are preserved.
- `git -c core.fsmonitor=false diff --check`, `git diff --stat` and full task
  diffs reviewed. No unrelated icon/painter edits included in this task.

No game launch or CWTools run. No map/history data changed. The earlier startup
validator limitation (KRO foreign capital 1044) was not rerun for this correction.
Next: fresh peaceful/rebel unitary outcomes, nationalist decisions/drift, coup
and restored Roko outcomes, names/flags under cosmetics, and later gestalt
transition. Neutrality's kingdom gameplay remains future work; F-2 is deferred.

