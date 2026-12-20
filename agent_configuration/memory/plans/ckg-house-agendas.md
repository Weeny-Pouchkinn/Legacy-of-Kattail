# CKG house agendas and actual PM characters — 2026-12-01

Counting follow-up: user confirmed the revised count refresh works. Preserve the
unconditional cache rebuild, lowercase iterators and private loop-break variables.

## Accepted design

- Book icon in every house card; seven supplied agendas, neutral placeholder for
  other houses. Bullet-list tooltips. Weekly drift reasons read Agenda Fulfilled /
  Agenda Unfulfilled. One-off grants/research/monthly farm gains are separate bursts.
- Catburg: +5 opinion points per grant in Himezulte / Drakwald Jungle; -2 when such
  land goes to another noble house. User excludes returning land to the Crown.
- Kibbles: weekly +2/+1/-1/-2 for Free Trade / Export Focus / Limited Exports /
  Closed Economy respectively.
- Purrsen: user chose factory-weighted Crown power, not state share. <20% gives
  +1 weekly; >40% gives -1; equality and the interval between are neutral.
- Kattensbach: +2 weekly when no other house holds owned land in Meop, Tarrakis,
  Meowemberg, Pawmalay or Pawris; Crown land is allowed. Use bounded region-state arrays.
- Pawlissier: monthly +1 per net new hydroponics farm in owned states. Per-state
  owner/baseline tracking excludes existing farms acquired by occupation/annexation.
- Ludenclaw: +5 per completed excavation technology (nine current mineral extraction
  technologies); no historical starting-tech or repeated-week rewards.
- Chameownix: +1 per grant in Clermeowth, Punchiestadt, Tailsbaden, Elowia or Pawris.
- Actual PM characters transfer to TAI when appointed, receive a head_of_gov role
  and are hired atomically. Remove the six copies. Remove only the PM role on
  dismissal, leaving other roles intact. Hidden until appointed.
- Force the existing LOK_substates_map_mode to refresh after estate land changes.

## Milestones

- [x] Inspect engine/local examples, region names/IDs, extraction technologies,
  actual character definitions/recruitment, mapmode refresh and existing weekly path.
- [x] Implement agenda caches, burst/monthly/research hooks and the icon/tooltips.
- [x] Replace PM copies with actual-character transfer and dynamic advisor roles.
- [x] Validate rules, boundaries, scopes, references and preserve working counting.
- [ ] Verify UI, callbacks, transfers and mapmode refresh in a fresh game.

## Reference facts

Regions: Catburg 33/130; Chameownix 9/13/14/15/25; Kattensbach 3/4/5/9/10,
verified in localisation/english/strategic_region_names_l_english.yml and map files.
Research: excavation1–excavation9, common/technologies/industry.txt, each has
lok_mineral_resources_factor. Actual Pawllas is FRA_Pawllas (KTZ_pawllas is a legacy
name/localisation, not a live character). Native add_advisor_role supports
activate=yes; force_update_map_mode names LOK_substates_map_mode. Monthly_TAG is a
documented on-action. Technology on_research_complete is a country effect block.

## Implementation and source references

- `common/script_constants/CKG_agendas_constants.txt`: all agenda tuning.
- `common/scripted_effects/CKG_agendas_effects.txt`: region arrays, pure weekly
  calculation, grant bursts, owner-aware monthly farm snapshots, research bursts.
  Catburg has 7 matching states, Chameownix 33, Kattensbach 26. Membership uses any
  province overlap with the requested strategic regions, independently of owner.
- `common/on_actions/CKG_agendas_on_actions.txt`: only on_monthly_TAI; no new world
  pulse. Existing weekly power/drift path applies weekly agendas. The existing
  ownership-change path in `common/on_actions/LOK_on_actions.txt` snapshots farms.
- `common/technologies/industry.txt`: excavation1 through excavation9 call the
  resource burst with an established-Ludenclaw completion limit. Starting history
  technologies do not run the completion effect.
- `common/scripted_effects/LOK_scripted_effects.txt`: shared grant dispatch, agenda
  calculation before drift calculation, and actual-character PM dismissal.
- `common/scripted_effects/CKG_estates_effects.txt`: State Action grant dispatch,
  native mapmode refresh after grants/reclaims/establishment, founding farm baseline,
  cached opinion drift, and six literal actual-character appointments.
- `common/scripted_triggers/CKG_estates_triggers.txt`: six literal candidate checks;
  original country and kingdom scopes plus active-country fallback. No unsupported
  any_possible_country trigger. Appointment uses supported every_possible_country
  effect to locate the character, including inactive original countries.
- `common/decisions/CKG_decisions.txt` and `events/CKG_events.txt`: candidate checks
  and election eligibility. If nobody qualifies, retain the current PM.
- `interface/TAI_estates.gui`: existing GFX_decision_book in every house card.
  `common/scripted_localisation/CKG_estates_scripted_loc.txt` and
  `localisation/english/CKG_agendas_l_english.yml`: agenda lists, drift labels and
  state-button previews. `TAI_estates_l_english.yml` adds the agenda drift reason;
  `CKG_estates_l_english.yml` uses bullets for the existing reasons and grant preview.
- `history/countries/TAI - Tailsbaden.txt`: removes proxy recruitment.
  `common/characters/CKG_prime_ministers.txt`: deleted (six copied characters).
  The six original character files supply civilian large/small portraits; existing
  leader/general roles remain. PM names use the actual FRA_Pawllas ID in
  `common/scripted_localisation/LOK_scripted_localisation.txt`.

| PM | Actual character | Original country |
| --- | --- | --- |
| Eliaw Brawnner | TAI_Eliaw_Brawnner | TAI |
| Loris | FOD_Loris | FOD |
| Rex | CAT_Rex | CAT |
| Growlzi | MEO_Growlzi | MEO |
| Pawllas | FRA_Pawllas | FRA |
| Meorner | LIO_Meorner | LIO |

Each appointment transfers the actual character with set_nationality, records their
High Command location, creates their head_of_gov advisor role and activates it.
Only the selected PM has a visible dynamic role. Dismissal removes only that role;
other roles and nationality remain. Existing CKG_*_PM public tokens/traits retain
the bonuses. No runtime recruit_character or scripted-effect argument blocks:
this engine rejects the latter (see lok_khc_effects.txt); use literal = yes calls.
Dynamic advisor definitions omit the unsupported history-only allowed block.

## Validation and limits

`agent_tools/test_ckg_agendas.py`: nine source-driven model tests cover all seven agendas,
trade-law values, strict Crown-power boundaries, regional exclusivity, once-per-grant
bursts, owned-state farm growth excluding occupation/acquired farms, research hooks,
pure refreshes, actual region membership and UI/mapmode/hook connections.
`agent_tools/test_ckg_estate_counting.py`: four regression tests preserve the now-confirmed
count refresh. These model tests are not engine execution.

`agent_tools/validate_ckg.py` checks Parliament/estate contracts plus six actual PM roles,
candidate checks, no proxy recruitment/copies, portrait assets, election mission,
localisation and removed focus background. Python compile and git diff --check pass.

No post-change HOI4/CWTools run. Use a fresh campaign to validate the removal of
history-recruited PM copies, character transfers, role activation, book hover,
monthly/research callbacks and immediate substate colours. Old save migration is
not implemented. Farm rewards count positive monthly net growth per owned state;
demolition and rebuilding between samples can offset each other. Existing farms
acquired with land are baselined, including new ownership snapshots.
