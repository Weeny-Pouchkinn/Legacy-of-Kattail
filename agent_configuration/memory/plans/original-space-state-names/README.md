# Original space-state names restored

Applied on 2026-11-29 at the user's request, replacing the geographic/directional
naming scheme. All 407 space land states now use their original STATE_<id> name
keys, including former planets and Doughland. Existing localisation text is reused.

394 state files needed a name change; 13 were already correct. Only the name
scalar changed. Ownership, cores, culture, population, resources, buildings and
all other history data were preserved. The generated 101-entry directional
localisation file was removed after checking it matched the generated original
and proving no game references remained.

The current map geometry, Muno Sharp texture and country colours were not changed.
No projection matching or directional additions apply to the restored names.

Source: the initial map-migration backup, then the pre-geographic-name backup for
native lunar states. Exact state paths, restored keys, resolved names, input/output
hashes and backup path are in manifest.json. Tool:
agent_tools/restore_original_space_state_names.py (dry run by default, --apply commits).

Validation: all 407 name keys resolve uniquely in existing English localisation;
all 394 changed files differ only in name values; the other 13 files are unchanged;
no MUN/XEN placeholder or LOK_MOON_STATE_* name references remain in state files.
Python compilation and scoped Git whitespace checks passed. Map validator passed:
21,515 provinces, 20,926 state-assigned provinces, 413 regions, no X crossings.
No new game launch is claimed.
