"""Focus tree layout helper in absolute coordinates; read-only.

    python agent_tools/focus_layout.py KUS --overlaps
    python agent_tools/focus_layout.py KUS --grid 10..22,0..12          # ASCII map of a window
    python agent_tools/focus_layout.py KUS --grid 10..22,0..12 --ids    # plus the focuses in it
    python agent_tools/focus_layout.py KUS --free-near 15,9 [--count 8]
    python agent_tools/focus_layout.py KUS --place 15,10 --relative-to KUS_third_leap

Add --tree ID when the tag has several trees. Grid: '#' focus, '.' free, '*' two or
more focuses on one slot. Focuses hidden by allow_branch may share slots on purpose.
"""
from __future__ import annotations

import argparse
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "agent_tools"))
import country_overview as co  # noqa: E402


def load(tag, tree):
    focuses = {}
    for p in co.tree_files(tag):
        focuses.update(co.read_focuses(p))
    if not focuses:
        sys.exit(f"no focus tree runs on {tag}")
    pos = co.absolute(focuses)
    trees = sorted({f["tree"] for f in focuses.values()})
    if tree is None:
        tree = max(trees, key=lambda t: sum(f["tree"] == t for f in focuses.values()))
        if len(trees) > 1:
            print(f"{tag} has trees {', '.join(trees)}; using {tree} (--tree to choose)")
    elif tree not in trees:
        sys.exit(f"{tree} not among {', '.join(trees)}")
    keep = {k: v for k, v in focuses.items() if v["tree"] == tree}
    return keep, {k: pos[k] for k in keep}


def slots(pos):
    occupied = defaultdict(list)
    for fid, xy in pos.items():
        occupied[xy].append(fid)
    return occupied


def window(text):
    xs, ys = text.split(",")
    x0, x1 = map(int, xs.split(".."))
    y0, y1 = map(int, ys.split(".."))
    return x0, x1, y0, y1


def point(text):
    x, y = text.split(",")
    return int(x), int(y)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("tag")
    parser.add_argument("--tree")
    parser.add_argument("--overlaps", action="store_true")
    parser.add_argument("--grid", help="X0..X1,Y0..Y1")
    parser.add_argument("--ids", action="store_true", help="with --grid: list the focuses in the window")
    parser.add_argument("--free-near", help="X,Y")
    parser.add_argument("--count", type=int, default=8)
    parser.add_argument("--place", help="absolute X,Y for a new focus")
    parser.add_argument("--relative-to", help="with --place: the relative_position_id to use")
    args = parser.parse_args()
    focuses, pos = load(args.tag.upper(), args.tree)
    occupied = slots(pos)
    done = False

    if args.overlaps:
        done = True
        clashes = {xy: ids for xy, ids in occupied.items() if len(ids) > 1}
        for (x, y), ids in sorted(clashes.items(), key=lambda i: (i[0][1], i[0][0])):
            gates = {i: ",".join(sorted(focuses[i]["gates"])) or "-" for i in ids}
            print(f"{x},{y}: " + "; ".join(f"{i} [{gates[i]}]" for i in ids))
        print(f"{len(clashes)} shared slots" if clashes else "no overlaps")

    if args.grid:
        done = True
        x0, x1, y0, y1 = window(args.grid)
        print("     " + "".join(str(abs(x) % 10) for x in range(x0, x1 + 1)) + f"   (x {x0}..{x1})")
        for y in range(y0, y1 + 1):
            row = "".join("." if not occupied.get((x, y)) else "#" if len(occupied[(x, y)]) == 1 else "*"
                          for x in range(x0, x1 + 1))
            print(f"{y:>4} {row}")
        if args.ids:
            inside = sorted((xy, i) for xy, ids in occupied.items() for i in ids
                            if x0 <= xy[0] <= x1 and y0 <= xy[1] <= y1)
            for (x, y), i in sorted(inside, key=lambda r: (r[0][1], r[0][0])):
                print(f"  {x},{y} {i}")

    if args.free_near:
        done = True
        cx, cy = point(args.free_near)
        radius, free = 1, []
        while len(free) < args.count and radius < 40:
            free = sorted(((abs(x - cx) + abs(y - cy), y, x)
                           for x in range(cx - radius, cx + radius + 1)
                           for y in range(max(0, cy - radius), cy + radius + 1)
                           if (x, y) not in occupied), key=lambda r: r)
            radius += 1
        print("free slots nearest first: " + ", ".join(f"{x},{y}" for _, y, x in free[:args.count]))

    if args.place:
        done = True
        tx, ty = point(args.place)
        taken = occupied.get((tx, ty))
        print(f"{tx},{ty} is " + (f"TAKEN by {', '.join(taken)}" if taken else "free"))
        if args.relative_to:
            if args.relative_to not in pos:
                sys.exit(f"{args.relative_to} not in this tree")
            rx, ry = pos[args.relative_to]
            print(f"relative_position_id = {args.relative_to}\nx = {tx - rx}\ny = {ty - ry}")

    if not done:
        parser.error("give --overlaps, --grid, --free-near or --place")


if __name__ == "__main__":
    main()
