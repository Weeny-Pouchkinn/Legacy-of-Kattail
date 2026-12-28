"""Audit every division template against the unit definitions. Read only.

    python agent_tools/audit_division_templates.py           print the findings
    python agent_tools/audit_division_templates.py --write   also write agent_tools/output/division_templates.md

Covers division_template blocks in common, events and history, plus the target
templates in common/ai_templates. Rules come from common/units (mod files hide
base game files of the same name) and the base game NDefines limits.
"""
import collections
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GAME = Path(os.environ.get("HOI4_ROOT", "C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV"))
WIDTH, HEIGHT, SUPPORT_HEIGHT, REGIMENTAL_MIN = 5, 5, 5, 3
TOKEN = re.compile(r'#[^\n]*|"(?:\\.|[^"\\])*"|[{}=<>]|[^\s{}=<>#"]+')


def read(path):
    return path.read_text(encoding="utf-8-sig", errors="replace")


def parse(text):
    """Return nested lists of (key, value, line). Value is a string, a list or None for bare words."""
    tokens, line, last = [], 1, 0
    for m in TOKEN.finditer(text):
        line += text.count("\n", last, m.start())
        last = m.start()
        if not m[0].startswith("#"):
            tokens.append((m[0], line))
    pos = 0

    def block():
        nonlocal pos
        out = []
        while pos < len(tokens):
            tok, at = tokens[pos]
            pos += 1
            if tok == "}":
                break
            if tok == "{":
                out.append(("", block(), at))
            elif pos < len(tokens) and tokens[pos][0] in "=<>":
                pos += 1
                if pos >= len(tokens):
                    break
                value = tokens[pos][0]
                pos += 1
                out.append((tok, block() if value == "{" else value, at))
            else:
                out.append((tok, None, at))
        return out

    return block()


def get(items, key, default=None):
    return next((v for k, v, _ in items if k == key), default)


def walk(items, key):
    for k, v, at in items:
        if k == key and isinstance(v, list):
            yield v, at
        elif isinstance(v, list):
            yield from walk(v, key)


def load_units():
    paths = {p.name: p for p in (GAME / "common/units").glob("*.txt")}
    paths.update({p.name: p for p in (ROOT / "common/units").glob("*.txt")})
    units = {}
    for path in paths.values():
        for block, _ in walk(parse(read(path)), "sub_units"):
            for name, body, _ in block:
                if isinstance(body, list):
                    units[name] = {
                        "group": get(body, "group"),
                        "regimental": get(body, "regimental"),
                        "allowed": [k for k, _, _ in get(body, "allowed_battalion_groups", [])],
                        "same": {v for k, v, _ in body if k == "same_support_type"},
                        "hq": get(body, "allow_in_non_army_hq") == "no",
                    }
    return units


def cells(items):
    for name, body, at in items or []:
        if isinstance(body, list):
            yield name, int(get(body, "x", -1)), int(get(body, "y", -1)), at


def check_supports(names, units):
    for name in sorted({n for n in names if names.count(n) > 1}):
        yield "duplicate support", f"{name} x{names.count(name)}"
    kinds = collections.defaultdict(set)
    for name in names:
        for kind in units.get(name, {}).get("same", ()):
            kinds[kind].add(name)
    for kind, members in sorted(kinds.items()):
        if len(members) > 1:
            yield "exclusive supports", f"{' + '.join(sorted(members))} (both {kind})"


def check_template(body, units):
    regiments = list(cells(get(body, "regiments")))
    supports = list(cells(get(body, "support")))
    regimental = list(cells(get(body, "regimental_support")))
    hq = get(body, "is_army_hq") == "yes" or get(body, "army_hq") == "yes"
    if not regiments:
        yield "no line battalions", ""
    for label, part in (("regiments", regiments), ("support", supports), ("regimental_support", regimental)):
        seen = {}
        for name, x, y, at in part:
            where = f"{name} at {label} x{x} y{y}, line {at}"
            if (x, y) in seen:
                yield "slot used twice", f"{where}, already {seen[x, y]}"
            seen[x, y] = name
            if name not in units:
                yield "unknown unit", where
                continue
            unit = units[name]
            if unit["hq"] and not hq:
                yield "army HQ unit", where
            if label == "regiments":
                if unit["group"] == "support":
                    yield "support unit in line slot", where
                if not (0 <= x < WIDTH and 0 <= y < HEIGHT):
                    yield "outside grid", where
            else:
                if unit["group"] != "support":
                    yield "line unit in support slot", where
                elif label == "support" and unit["regimental"] != "no":
                    yield "regimental unit in division support", where
                elif label == "regimental_support" and unit["regimental"] == "no":
                    yield "division support in regimental slot", where
                if label == "support" and not (x == 0 and 0 <= y < SUPPORT_HEIGHT):
                    yield "outside grid", where
                if label == "regimental_support" and not (0 <= x < WIDTH and y == 0):
                    yield "outside grid", where
        columns = collections.defaultdict(list)
        for name, x, y, _ in part:
            columns[x].append((y, name))
        if label == "regimental_support":
            continue
        for x, column in sorted(columns.items()):
            column.sort()
            rows = [y for y, _ in column]
            if sorted(set(rows)) != list(range(len(set(rows)))):
                yield "gap in column", f"{label} x{x} uses rows {rows}"
            if label == "regiments":
                groups = list(dict.fromkeys(units[n]["group"] for _, n in column if n in units))
                if len(groups) > 1:
                    yield "mixed regiment", f"x{x}: " + ", ".join(
                        f"{n} ({units.get(n, {}).get('group')})" for _, n in column)
        if label == "regiments" and sorted(columns) != list(range(len(columns))):
            yield "empty column between regiments", f"columns {sorted(columns)}"
    for name, x, _, at in regimental:
        column = [n for n, cx, _, _ in regiments if cx == x]
        if len(column) < REGIMENTAL_MIN:
            yield "regiment too small for its support", f"{name} at x{x}, line {at}"
        allowed = units.get(name, {}).get("allowed")
        group = units.get(column[0], {}).get("group") if column else None
        if allowed and group not in allowed:
            yield "regimental support on wrong group", f"{name} at x{x} on {group}, line {at}"
    yield from check_supports([n for n, *_ in supports], units)


def check_target(body, units):
    supports = get(body, "support", [])
    for name, _, at in supports:
        if name not in units:
            yield "unknown unit", f"{name}, line {at}"
        elif units[name]["group"] != "support":
            yield "line unit in support slot", f"{name}, line {at}"
        elif units[name]["regimental"] != "no":
            yield "regimental unit in division support", f"{name}, line {at}"
    if len(supports) > SUPPORT_HEIGHT:
        yield "too many supports", str(len(supports))
    yield from check_supports([n for n, _, _ in supports], units)
    columns = collections.Counter()
    for name, count, at in get(body, "regiments", []):
        if name not in units:
            yield "unknown unit", f"{name}, line {at}"
        elif units[name]["group"] == "support":
            yield "support unit in line slot", f"{name}, line {at}"
        else:
            columns[units[name]["group"]] += int(float(count))
    needed = sum(-(-n // HEIGHT) for n in columns.values())
    if needed > WIDTH:
        yield "does not fit five regiments", f"needs {needed}: {dict(columns)}"


def main():
    units = load_units()
    findings, total = [], 0
    for folder in ("common", "events", "history"):
        for path in sorted((ROOT / folder).rglob("*.txt")):
            text = read(path)
            ai = path.parent.name == "ai_templates"
            if not ai and "division_template" not in text:
                continue
            rel = path.relative_to(ROOT).as_posix()
            tree = parse(text)
            if ai:
                jobs = [(name, get(body, "target_template"), at, check_target)
                        for _, role, _ in tree if isinstance(role, list)
                        for name, body, at in role if isinstance(body, list) and get(body, "target_template")]
            else:
                jobs = [(str(get(b, "name", "unnamed")).strip('"'), b, at, check_template)
                        for b, at in walk(tree, "division_template")
                        if get(b, "regiments") is not None or get(b, "support") is not None]
            for name, body, at, check in jobs:
                total += 1
                findings += [(kind, rel, at, name, detail) for kind, detail in check(body, units)]
    groups = collections.defaultdict(list)
    for finding in findings:
        groups[finding[0]].append(finding)
    bad = {f[1:4] for f in findings}
    out = ["# Division template audit", "",
           f"{total} templates checked, {len(bad)} with problems, {len(findings)} findings.", ""]
    for kind, rows in sorted(groups.items(), key=lambda g: -len(g[1])):
        out += [f"## {kind} ({len(rows)})", ""]
        out += [f"- {rel}:{at} **{name}**: {detail}" for _, rel, at, name, detail in rows] + [""]
    report = "\n".join(out)
    sys.stdout.reconfigure(encoding="utf-8")
    print(report)
    if "--write" in sys.argv:
        target = ROOT / "agent_tools/output/division_templates.md"
        target.parent.mkdir(exist_ok=True)
        target.write_text(report, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
