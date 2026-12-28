"""Compare an implemented focus tree with its Painter prototype; read-only.

    python -B agent_tools/focus_prototype.py list
    python -B agent_tools/focus_prototype.py check "KUS war rework"

Prototypes come from the Painter tab Focus Trees > Prototyping Trees. check compares IDs,
absolute positions, prerequisites, exclusions, length, icon, title and description, and
lists the effects to review by hand. Exit code 1 means differences.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "legacy_of_kattail_painter/painter_data"))
from focus_prototype_model import (  # noqa: E402
    Prototype, UNCHANGED, disk_localisations, load_tree, names, quoted)


def check(name, root=ROOT, store=None):
    prototype = Prototype.load(name, store)
    data = prototype.data
    graph = load_tree(root, data["path"], data["tree"])
    differences = prototype.compare(graph, disk_localisations(root))
    print(f'{data["tree"]} in {data["path"]}: {len(graph.nodes)} focuses, {len(differences)} differences')
    for line in differences:
        print("  " + line)
    review = [k for k in prototype.ordered(prototype.focuses)
              if prototype.live(k) and prototype.focuses[k]["effects"].strip() not in ("", UNCHANGED)]
    if review:
        print("Effects to compare by hand:")
    for k in review:
        print("  " + prototype.id(k))
        for line in quoted(prototype.focuses[k]["effects"]):
            print("    " + line)
    return not differences


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list")
    commands.add_parser("check").add_argument("name")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    if args.command == "list":
        print("\n".join(names()) or "no prototypes")
        return
    try:
        ok = check(args.name)
    except (ValueError, OSError) as exc:
        sys.exit(f"error: {exc}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
