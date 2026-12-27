# Puppet colours

Status: 2026-12-27, stage 1 (engine test) built and untested, the rest not started. Previews in agent_tools/output/puppet_colors/ (local only, ignored by git).

## Goal

A subject shows a darker shade of its overlord's current colour. PLR subjects show the outer mayorland colour (255 243 183) instead. The shade follows the overlord's cosmetic tag and goes away on independence.

## Colours

- agent_tools/generate_puppet_colors.py writes `<KEY>_PUPPET` for each coloured tag and each cosmetic tag used by script. Effective colour: cosmetic.txt, then colors.txt, then common/countries/<TAG>.txt.
- Default: RGB x 0.75. If the brightest channel is under 80, lighten instead (TAK_BIG, FRA_counter_rev, TAI_PURRGUND, NEK, FKN_COM, FKN_COM_UNITED).
- Override table in the generator: PLR. ROQ keeps 139 82 170 (user decision).
- The engine reads only cosmetic.txt, so entries go in a marked generated block at its end. The manual ROQ_PUPPET entry moves into the block. PLR_OUTERMAYORLAND is replaced by PLR_PUPPET at its three uses (HAR, KAR, bss_collapse.30).
- No localisation and no flags for these keys. The mod already relies on that fallback (ROQ_PUPPET, PLR_OUTERMAYORLAND, WSF_DEM).

## Subjects that already have a cosmetic tag

A country holds one cosmetic tag, so a puppet tag would erase its special name and flag, and break has_cosmetic_tag checks (HRN, KOC, KUS_FEDERATION).

- Only subjects without a cosmetic tag of their own get the puppet tag.
- Names tied to one overlord get that overlord's puppet colour directly in cosmetic.txt: CLE_ELWIN and PAW_ELWIN (SIL), nine TAK_*_PUPPET (TAK), eight AUR_*_REGION (AUR), PTQ_ZUSPRI and IMF_ZUSPRI (TAI). They have no colour entry today.
- Any other named subject keeps its own colour.

## Excluded subjects

The country flag exclude_from_dynamic_puppet (user request) keeps a special puppet out of the system. lok_refresh_puppet_color never applies a colour to a flagged country and drops a generated one it already has. Its own cosmetic tag is left alone. Script that sets or clears the flag on an existing subject calls lok_refresh_puppet_color = yes right after. Document the flag in the effect's .md file.

## Script

- Generated scripted trigger lok_has_puppet_color: any generated tag. Generated trigger lok_has_own_cosmetic: any other cosmetic tag.
- Generated effect lok_apply_puppet_color (scope: subject): if / else_if chain on the overlord, cosmetic tags first, then original_tag. No meta_effect: the overlord's cosmetic tag cannot be read as text.
- lok_refresh_puppet_color (scope: any country): subject without own cosmetic and without exclude_from_dynamic_puppet -> apply. Not a subject, or flagged, and lok_has_puppet_color -> drop_cosmetic_tag.
- lok_refresh_subject_colors (scope: overlord): the above for every subject.
- Hooks: on_startup once, on_puppet, on_release_as_puppet, on_subject_autonomy_level_change, on_subject_free. No daily or weekly loop.
- Call lok_refresh_subject_colors after a set_cosmetic_tag or drop_cosmetic_tag on a possible overlord, and lok_refresh_puppet_color after a drop on a possible subject.
- Remove use_overlord_color from the autonomous states.

## Keeping it current

- generate_puppet_colors.py --check fails on a missing or stale entry. check.py runs it when colours, tags or a set_cosmetic_tag change.
- The Painter runs the generator's function in the same save as a new country or a colour change, with a test.
- Add the rule to agent_configuration/rules/script.md and the Painter RECIPES.md.

## Stages

1. Engine test: debug decision lok_debug_puppet_color_test, event lok_debug.24, hooks in common/on_actions/lok_puppet_color_test_on_actions.txt, colour PUF_PUPPET. Results in game.log under "puppet colour test". Remove the decision, its loc, the event and the hook file afterwards.
2. Generator, cosmetic block, triggers and effects, --check.
3. Hooks, use_overlord_color removal, refresh calls at existing cosmetic changes.
4. Painter integration, tests, agent rules.

## To test in game (stage 1)

- Does the cosmetic colour show once use_overlord_color is gone, with name and flag unchanged?
- Does set_autonomy fire on_puppet or on_subject_autonomy_level_change? If not, the refresh must be called next to the scripted set_autonomy calls.
- Does the map recolour at once?
