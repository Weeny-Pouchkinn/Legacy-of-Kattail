"""One-off: move the state/VP name lists to the painter's Localized names system.

* registry legacy_of_kattail_painter/painter_data/state_name_lists.json with Katzen (KTZ), Roqualian (ROQ),
  Estalai (KUS) and Basilisk (BASILISK, patterns "Sector #{hex3}" / "Torment Nexus #{hex4}");
* the old state_names_<S>_l_english.yml + victory_points_<S>_l_english.yml become one
  names_<S>_l_english.yml per list, sorted by state, only names that differ from the default
  (Basilisk: the pattern for every state and VP, space states included; the old hand names that
  did not follow it are replaced); VP names of provinces that are no longer VPs go to "Unused";
* common/scripted_effects/LOK_rename_state_effects.txt is regenerated (create_petite_charles
  and anything else not generated is kept); debug event lok_debug.18 calls reset_state_names.
Takicardien (state_names_TAK) and Petite Charles files are not touched.

    python agent_tools/migrate_localized_state_names.py           # report only (nothing written)
    python agent_tools/migrate_localized_state_names.py --write   # stage and save (backups in the painter)
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "legacy_of_kattail_painter/painter_data"))

from model import World  # noqa: E402
from character_model import CharacterStore  # noqa: E402
from demographics import MapCatalogStore  # noqa: E402
from geography_model import GeographyStore  # noqa: E402
import state_names_model as snm  # noqa: E402

LISTS = [
    snm.NameList("KTZ", "Katzen", "rename_state_katzen", "state_name_katzen"),
    snm.NameList("ROQ", "Roqualian", "rename_state_roqualian", "state_name_roqualian"),
    snm.NameList("KUS", "Estalai", "rename_state_kusnurk", "state_name_kusnurk"),
    snm.NameList("BASILISK", "Basilisk", "rename_state_basilisk", "state_name_basilisk",
                 state_pattern="Sector #{hex3}", vp_pattern="Torment Nexus #{hex4}"),
]
DEBUG_EVENTS = "events/lok_debug_events.txt"
OLD_RESTORE = "\t\t\tclear_state_rename_flags = yes # changed from \"restore_state_name\" cos it was generating an error - Eve"
NEW_RESTORE = "\t\t\treset_state_names = yes # resets names and VPs, clears the rename flags (generated effect)"


def old_files(suffix):
    return [f"{snm.LIST_DIR}/state_names_{suffix}_l_english.yml", f"{snm.LIST_DIR}/victory_points_{suffix}_l_english.yml"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--write", action="store_true", help="save the result (default: report only)")
    args = ap.parse_args()
    world = World(ROOT)
    characters = CharacterStore(world)
    geography = GeographyStore(world, characters, MapCatalogStore(world, characters))
    names = snm.StateNames(world, characters, geography)
    docs = world.docs
    if docs.text(snm.REGISTRY).strip():
        sys.exit("Already migrated: " + snm.REGISTRY + " exists.")

    entries = {}
    for lst in LISTS:
        found = {}
        for path in old_files(lst.id):
            found.update(snm.read_entries(docs.text(path))[0])
        entries[lst.id] = {} if lst.state_pattern else found
        print(f"{lst.label}: {len(found)} names in the old files")

    with docs.grouped():
        names.save_lists(LISTS)
        for lst in LISTS:
            for path in old_files(lst.id):
                docs.stage_bytes(path, None)
        changed = names.sync(entries)
        text = docs.text(DEBUG_EVENTS)
        if OLD_RESTORE in text.replace("\r\n", "\n"):
            nl = "\r\n" if "\r\n" in text else "\n"
            docs.replace(DEBUG_EVENTS, text.replace(OLD_RESTORE.replace("\n", nl), NEW_RESTORE))
        else:
            print("Note: lok_debug.18 line not found; left as it is.")

    facts = names.facts()
    for lst in LISTS:
        resolved = names.resolve(lst, None, facts)
        states = sum(1 for k in resolved if k.startswith("STATE_"))
        vps = len(resolved) - states
        unused = sum(len(snm.read_entries(docs.text(path).partition("# Unused:")[2])[0]) for path in lst.paths)
        print(f"  {lst.label}: {states} state names, {vps} VP names now; {unused} unused kept; "
              f"{sum(len(docs.text(path).splitlines()) for path in lst.paths)} lines")
    effects = docs.text(snm.EFFECTS)
    print(f"Effects file: {len(effects.splitlines())} lines (was {len(docs.originals[snm.EFFECTS].splitlines())})")
    loc = names.raw_loc()
    missing = sorted({k for k in re.findall(r"(?:set_state_name =|name =) (\w+_(?:KTZ|ROQ|KUS|BASILISK))\b", effects)
                      if k not in loc})
    print("Keys used by the effects but not defined:", missing or "none")
    for effect in ["clear_state_rename_flags", "reset_state_names", "create_petite_charles"] + [l.effect for l in LISTS]:
        if not re.search(rf"^{effect} = \{{", effects, re.M):
            print("MISSING effect:", effect)
    print("Changed:", sorted(set(changed) | {snm.REGISTRY, DEBUG_EVENTS}), "deleted:",
          sorted(p for p, v in docs.drafts.items() if v is None))
    if args.write:
        count, backup = docs.save()
        print(f"Saved {count} files; backup {backup}")
    else:
        print("Report only; run with --write to save.")


if __name__ == "__main__":
    main()
