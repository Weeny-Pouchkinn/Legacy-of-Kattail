"""Everything about a focus without opening its tree; read-only.

    python agent_tools/focus_info.py KUS_the_landing [MORE_IDS]
    python agent_tools/focus_info.py --find landing     # IDs or English names containing the text
    python agent_tools/focus_info.py KUS_the_landing --full   # whole blocks, not one-line summaries

Prints file:line, tree, absolute and relative position, cost, prerequisites,
mutually exclusive focuses, focuses it leads to, available/bypass/reward, English
name and description, and whether the icon sprite and its texture exist.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "agent_tools"))
import country_overview as co  # noqa: E402
from model import child, parse, read_text, scalar  # noqa: E402

VANILLA = Path("C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV")
SUMMARY_CHARS = 400
DAYS_PER_COST = 7


def focus_files():
    return sorted((ROOT / "common/national_focus").glob("*.txt"))


def find_focus(fid):
    pattern = re.compile(rf"^\s*id\s*=\s*{re.escape(fid)}\s*(#.*)?$", re.M)
    for p in focus_files():
        text = read_text(p)
        m = pattern.search(text)
        if m:
            return p, text, text.count("\n", 0, m.start()) + 1
    return None, None, None


def focus_node(text, fid):
    for tree in (n for n in co.lower_keys(parse(text)) if n.key in ("focus_tree", "shared_focus") and n.children):
        nodes = tree.children if tree.key == "focus_tree" else [tree]
        for f in nodes:
            if f.key in ("focus", "shared_focus") and f.children and scalar(text, f.children, "id") == fid:
                return f, (scalar(text, tree.children, "id") if tree.key == "focus_tree" else "shared")
    return None, None


def squash(text, full):
    if full:
        return "\n      " + text.strip().replace("\n", "\n      ")
    s = re.sub(r"\s+", " ", re.sub(r"#[^\n]*", "", text)).strip()
    return s if len(s) <= SUMMARY_CHARS else s[:SUMMARY_CHARS] + " ..."


def block(text, nodes, key, full):
    found = [n for n in nodes if n.key == key]
    if not found:
        return "-"
    return " | ".join(squash(text[n.value_start:n.end], full) for n in found)


def loc_values(keys):
    wanted, out = set(keys), {}
    pattern = re.compile(r'^[ \t]*([\w.\-]+):\d*[ \t]*"(.*)"[ \t\r]*(?:#[^\n]*)?$', re.M)
    for p in sorted((ROOT / "localisation/english").rglob("*.yml")):
        for m in pattern.finditer(read_text(p)):
            if m.group(1) in wanted and m.group(1) not in out:
                out[m.group(1)] = m.group(2)
    return out


def sprite(name):
    """(where the sprite is defined, texture path, texture exists) or None."""
    pattern = re.compile(rf'name\s*=\s*"?{re.escape(name)}"?\s', re.I)
    for base, label in ((ROOT, "mod"), (VANILLA, "vanilla")):
        for g in sorted((base / "interface").rglob("*.gfx")) if (base / "interface").is_dir() else ():
            text = read_text(g)
            m = pattern.search(text)
            if not m:
                continue
            tex = re.search(r'texturefile\s*=\s*"([^"]+)"', text[m.end():m.end() + 600], re.I)
            path = tex.group(1) if tex else "?"
            exists = any((b / path).is_file() for b in (ROOT, VANILLA)) if tex else False
            return f"{label} {g.name}", path, exists
    return None


def describe(fid, full):
    path, text, line = find_focus(fid)
    if not path:
        return f"{fid}: not found in common/national_focus (try --find)"
    node, tree = focus_node(text, fid)
    if node is None:
        return f"{fid}: id found at {path.name}:{line} but not inside a focus block"
    focuses = co.read_focuses(path)
    pos = co.absolute(focuses)
    f = focuses.get(fid, {})
    nodes = node.children
    rel = f.get("rel")
    leads = sorted(k for k, v in focuses.items() if any(fid in g for g in v["prereqs"]))
    mutex = [scalar(text, [a], "focus") for m in nodes if m.key == "mutually_exclusive" and m.children
             for a in m.children if a.key == "focus"]
    cost = scalar(text, nodes, "cost", "10")
    try:
        cost_txt = f"{cost} ({round(float(cost) * DAYS_PER_COST)} days)"
    except ValueError:
        cost_txt = cost
    loc = loc_values([fid, fid + "_desc"])
    icon = scalar(text, nodes, "icon")
    if icon:
        found = sprite(icon) or sprite("GFX_" + icon) if not icon.startswith("GFX_") else sprite(icon)
        icon_txt = (f"{icon} -> {found[1]} ({'ok' if found[2] else 'TEXTURE MISSING'}, {found[0]})"
                    if found else f"{icon} (SPRITE NOT FOUND)")
    else:
        icon_txt = block(text, nodes, "icon", full)
    x, y = pos.get(fid, (f.get("x"), f.get("y")))
    rel_txt = f" (rel {rel} {f['x']:+d},{f['y']:+d})" if rel else ""
    prereq = " & ".join(" / ".join(g) for g in f.get("prereqs", [])) or "-"
    desc = loc.get(fid + "_desc")
    lines = [
        f'{fid} "{loc.get(fid, "NO NAME LOC")}"  [{path.relative_to(ROOT).as_posix()}:{line}, {tree}]',
        f"  pos {x},{y}{rel_txt} | cost {cost_txt}",
        f"  prereq: {prereq} | mutex: {', '.join(mutex) or '-'} | leads to: {', '.join(leads) or '-'}",
        f"  available: {block(text, nodes, 'available', full)}",
        f"  bypass: {block(text, nodes, 'bypass', full)}",
        f"  reward: {block(text, nodes, 'completion_reward', full)}",
        f"  desc: {'NO DESC LOC' if desc is None else repr(desc if full or len(desc) < 200 else desc[:200] + '...')}",
        f"  icon: {icon_txt}",
    ]
    if child(nodes, "allow_branch"):
        lines.insert(4, f"  allow_branch: {block(text, nodes, 'allow_branch', full)}")
    return "\n".join(lines)


def find(text):
    needle = text.lower()
    ids = {}
    for p in focus_files():
        for m in re.finditer(r"^\s*id\s*=\s*([\w.\-]+)", read_text(p), re.M):
            ids.setdefault(m.group(1), p.name)
    names = loc_values(ids)
    hits = [(i, f) for i, f in sorted(ids.items())
            if needle in i.lower() or needle in names.get(i, "").lower()]
    for i, f in hits[:40]:
        print(f'{i} "{names.get(i, "")}" ({f})')
    if len(hits) > 40:
        print(f"... {len(hits) - 40} more")
    if not hits:
        print("no match")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("ids", nargs="*")
    parser.add_argument("--find", help="list focuses whose ID or English name contains this")
    parser.add_argument("--full", action="store_true", help="print whole blocks")
    args = parser.parse_args()
    if args.find:
        find(args.find)
    for fid in args.ids:
        print(describe(fid, args.full))
    if not args.find and not args.ids:
        parser.error("give focus IDs or --find")


if __name__ == "__main__":
    main()
