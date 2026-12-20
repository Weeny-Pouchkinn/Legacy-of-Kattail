"""Generate the mechanical part of agent_configuration/countries/<TAG>.md; dry run by default.

Usage (from anywhere):
    python agent_tools/country_overview.py KUS          # print the generated section
    python agent_tools/country_overview.py KUS --write  # create/refresh the doc
    python agent_tools/country_overview.py --all --write

Only the text between the GENERATED markers is replaced. Hand-written notes above
them are kept. Read-only except for the docs it writes.

Trees are assigned to the tags their country selectors name (filename prefix as a
fallback); files of other prefixes used by a tag's focuses are listed with it.
"""
from __future__ import annotations

import argparse
import re
import sys
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "legacy_of_kattail_painter/painter_data"))
from model import child, parse, read_text, scalar, walk  # noqa: E402

DOCS = ROOT / "agent_configuration" / "countries"
BEGIN = "<!-- GENERATED BEGIN: agent_tools/country_overview.py, do not edit by hand -->"
END = "<!-- GENERATED END -->"
SKIP_TREES = ("unused_", "generic", "empty_tree", "LOK_", "00_")
GOV_KEYS = ("has_democratic_gov_group", "has_neutrality_gov_group", "has_communist_gov_group",
            "has_fascist_gov_group", "has_government")
MIN_PREFIX_FOCUSES = 5


def negated(path):
    return "/NOT[" in path


def selector_tags(path):
    """Tags named (not negated) in the country = { } selectors of the file's focus trees."""
    text = read_text(path)
    tags = set()
    for tree in (n for n in lower_keys(parse(text)) if n.key == "focus_tree" and n.children):
        country = child(tree.children, "country")
        for wpath, n in walk(country.children if country else []):
            if n.key in ("tag", "original_tag") and n.children is None and not negated(wpath):
                tags.add(text[n.value_start:n.end].strip('"').upper())
    return tags


@lru_cache(maxsize=None)
def tree_owners():
    """Tag -> focus tree files. A file belongs to the tags its selectors name
    (CAT_KINGDOM.txt runs on TAI); a file whose selectors name no tag falls back
    to its filename prefix (TAK_BIRD.txt is loaded by event)."""
    owners = defaultdict(list)
    for p in sorted((ROOT / "common/national_focus").glob("*.txt")):
        if p.stem.startswith(SKIP_TREES):
            continue
        tags = selector_tags(p)
        if not tags:
            m = re.match(r"([A-Z]{3})(_|$)", p.stem)
            tags = {m.group(1)} if m else set()
        for tag in tags:
            owners[tag].append(p)
    return owners


def tree_files(tag):
    return tree_owners().get(tag, [])


def all_tags():
    return sorted(tree_owners())


def content_prefixes(tag, focuses):
    """The tag plus any other ID prefix used by at least MIN_PREFIX_FOCUSES of its
    focuses, so CKG_ files are listed with TAI. Prefixes owned by another tag's
    trees are left with that tag."""
    counts = defaultdict(int)
    for fid in focuses:
        m = re.match(r"([A-Z]{3,})_", fid)
        if m:
            counts[m.group(1)] += 1
    others = set(tree_owners()) - {tag}
    extra = sorted(p for p, c in counts.items()
                   if c >= MIN_PREFIX_FOCUSES and p != tag and p not in others)
    return [tag] + extra


def lower_keys(nodes):
    for n in nodes or ():
        n.key = n.key.lower()
        lower_keys(n.children)
    return nodes


def read_focuses(path):
    text = read_text(path)
    out = {}
    for tree in (n for n in lower_keys(parse(text)) if n.key == "focus_tree" and n.children):
        tree_id = scalar(text, tree.children, "id")
        for f in (n for n in tree.children if n.key == "focus" and n.children):
            fid = scalar(text, f.children, "id")
            prereqs = [[scalar(text, [a], "focus") for a in p.children if a.key == "focus"]
                       for p in f.children if p.key == "prerequisite" and p.children]
            gates = set()
            avail = child(f.children, "available")
            if avail:
                for wpath, n in walk(avail.children):
                    if n.children is None and not negated(wpath):
                        val = text[n.value_start:n.end].strip('"')
                        if n.key == "has_country_flag":
                            gates.add("flag:" + val)
                        elif n.key in GOV_KEYS and val != "no":
                            gates.add(n.key + ("" if val == "yes" else "=" + val))
            out[fid] = {
                "tree": tree_id, "file": path.name,
                "x": int(float(scalar(text, f.children, "x", "0"))),
                "y": int(float(scalar(text, f.children, "y", "0"))),
                "rel": scalar(text, f.children, "relative_position_id") or None,
                "prereqs": prereqs, "gates": gates,
            }
    return out


def absolute(focuses):
    cache = {}

    def pos(fid, seen=()):
        if fid in cache:
            return cache[fid]
        f = focuses[fid]
        x, y = f["x"], f["y"]
        if f["rel"] in focuses and f["rel"] not in seen:
            rx, ry = pos(f["rel"], seen + (fid,))
            x, y = x + rx, y + ry
        cache[fid] = (x, y)
        return cache[fid]

    return {fid: pos(fid) for fid in focuses}


def branches(focuses, pos):
    children = defaultdict(set)
    for fid, f in focuses.items():
        for group in f["prereqs"]:
            for p in group:
                children[p].add(fid)
    rows = []
    for root in (fid for fid, f in focuses.items() if not f["prereqs"]):
        seen, todo = set(), [root]
        while todo:
            cur = todo.pop()
            if cur not in seen:
                seen.add(cur)
                todo.extend(children[cur])
        xs = [pos[s][0] for s in seen]
        ys = [pos[s][1] for s in seen]
        gate_count = defaultdict(int)
        for s in seen:
            for g in focuses[s]["gates"]:
                gate_count[g] += 1
        common = [g for g, c in sorted(gate_count.items(), key=lambda i: -i[1]) if c * 2 >= len(seen)]
        rows.append((min(xs), root, len(seen), (min(xs), max(xs)), (min(ys), max(ys)), common[:3]))
    return sorted(rows)


def flag_setters(flags):
    setters = defaultdict(list)
    wanted = set(flags)
    pattern = re.compile(r"set_country_flag\s*=\s*(?:\{\s*flag\s*=\s*)?([\w@.:]+)")
    for folder in ("events", "common"):
        for p in (ROOT / folder).rglob("*.txt"):
            if "backups" in p.parts:
                continue
            text = read_text(p)
            if "set_country_flag" not in text:
                continue
            last_id = None
            for line_no, line in enumerate(text.splitlines(), 1):
                m_id = re.match(r"\s*id\s*=\s*([\w.]+)", line)
                if m_id:
                    last_id = m_id.group(1)
                for m in pattern.finditer(line):
                    if m.group(1) in wanted:
                        where = f"{p.relative_to(ROOT).as_posix()}:{line_no}"
                        if last_id and folder == "events":
                            where += f" ({last_id})"
                        setters[m.group(1)].append(where)
    return setters


def files_for(tag, prefixes):
    def glob(folder, pattern):
        return sorted({p for pre in prefixes for p in (ROOT / folder).glob(pattern.format(pre))})

    groups = {
        "Focus trees": tree_files(tag),
        "Events": glob("events", "{}_*.txt"),
        "Decisions": glob("common/decisions", "{}_*.txt"),
        "Scripted effects": glob("common/scripted_effects", "{}_*"),
        "Scripted triggers": glob("common/scripted_triggers", "{}_*"),
        "Dynamic modifiers": glob("common/dynamic_modifiers", "{}_*"),
        "Ideas": sorted(p for p in (ROOT / "common/ideas").glob("*.txt")
                        if any(re.search(rf"(^|_){pre}(_|\.|$)", p.name) for pre in prefixes)),
        "Characters": glob("common/characters", "{}.txt"),
        "Localisation": glob("localisation/english/countries", "{}_*.yml"),
        "History": sorted((ROOT / "history/countries").glob(f"{tag} *.txt")) + sorted((ROOT / "history/countries").glob(f"{tag}-*.txt")),
    }
    return {k: v for k, v in groups.items() if v}


def namespaces(paths):
    out = []
    for p in paths:
        text = read_text(p)
        for ns in re.findall(r"add_namespace\s*=\s*(\w+)", text):
            count = len(re.findall(rf"\bid\s*=\s*{ns}\.\d+", text))
            out.append(f"`{ns}` ({count} events, {p.name})")
    return out


def categories(prefixes):
    path = ROOT / "common/decisions/categories/lok_general_decision_categories.txt"
    text = read_text(path)
    return [n.key for n in parse(text) if n.children is not None
            and n.key.startswith(tuple(pre + "_" for pre in prefixes))]


def country_name(tag):
    path = ROOT / "localisation/english/national_attributes/LOK_countries_l_english.yml"
    text = read_text(path)
    for key in (tag, tag + "_neutrality", tag + "_DEF"):
        m = re.search(rf'^\s*{key}:\d*\s*"([^"]*)"', text, re.M)
        if m:
            return m.group(1)
    return tag


def validators(tag, prefixes):
    names = [f"national_focus/{p.name}" for p in tree_files(tag)] + [f'"{pre}"' for pre in prefixes]
    return [p.name for p in sorted((ROOT / "agent_tools").glob("validate_*.py"))
            if any(n in read_text(p) for n in names)]


@lru_cache(maxsize=1)
def tree_routes():
    """Keep content aliases and load sites separate from actual selectors."""
    routes = defaultdict(list)
    loads = defaultdict(list)
    for folder in ("events", "common/scripted_effects", "common/national_focus",
                   "common/on_actions", "history/countries", "common/decisions"):
        for path in sorted((ROOT / folder).rglob("*.txt")):
            text = read_text(path)
            if "load_focus_tree" not in text:
                continue

            def visit(nodes, dynamic=False):
                for n in nodes:
                    if n.key == "load_focus_tree":
                        name = (scalar(text, n.children, "tree") if n.children is not None
                                else text[n.value_start:n.end].strip('"'))
                        line = text.count("\n", 0, n.start) + 1
                        loads[name].append((path, line, dynamic))
                    if n.children:
                        visit(n.children, dynamic or n.key == "create_dynamic_country")
            visit(parse(text))
    for path in sorted((ROOT / "common/national_focus").glob("*.txt")):
        text = read_text(path)
        for tree in lower_keys(parse(text)):
            if tree.key != "focus_tree" or not tree.children:
                continue
            name = scalar(text, tree.children, "id")
            if path.stem.startswith(SKIP_TREES) and name not in loads:
                continue
            country = child(tree.children, "country")
            tags = {text[n.value_start:n.end].strip('"').upper()
                    for key, n in walk(country.children if country else [])
                    if n.key in ("tag", "original_tag") and not negated(key)}
            counts = defaultdict(int)
            for focus in tree.children:
                if focus.key == "focus" and focus.children:
                    counts[scalar(text, focus.children, "id").partition("_")[0]] += 1
            related = tags | {k for k, v in counts.items() if v >= MIN_PREFIX_FOCUSES}
            sites = loads[name]
            related.update(p.stem[:3] for p, _, _ in sites if re.match(r"[A-Z]{3}[_ -]", p.stem))
            if not tags and re.match(r"[A-Z]{3}(_|$)", path.stem):
                related.add(path.stem.partition("_")[0])
            for key in related:
                routes[key].append((path, name, tags, sites, counts))
    return routes


def generate(tag):
    routes = tree_routes()[tag]
    paths = list(tree_files(tag))
    for path, name, tags, sites, counts in routes:
        if path not in paths and (counts.get(tag, 0) >= MIN_PREFIX_FOCUSES or tag in tags):
            paths.append(path)
    focuses = {}
    relevant = {name for _, name, _, _, _ in routes}
    for p in paths:
        focuses.update({fid: f for fid, f in read_focuses(p).items() if f["tree"] in relevant})
    pos = absolute(focuses)
    lines = [BEGIN, "", "## Generated overview", ""]
    for path, name, tags, sites, counts in routes:
        selector = "selector tags " + ", ".join(sorted(tags)) if tags else "no literal selector tag"
        lines.append(f"- `{name}` in `{path.name}` has {selector}."
                     + (f" Includes {counts[tag]} {tag}_ focuses." if tag in counts else ""))
        for site, line, dynamic in sites:
            if path not in paths and not site.stem.startswith(tag):
                continue
            lines.append(f"  - Loaded at `{site.relative_to(ROOT).as_posix()}:{line}`"
                         + (" inside create_dynamic_country" if dynamic else ""))
    if routes:
        lines.append("")
    if focuses:
        trees = sorted({f["tree"] for f in focuses.values()})
        lines += [f"Focus trees: {', '.join('`' + t + '`' for t in trees)}, {len(focuses)} focuses. "
                  "Coordinates are absolute (relative chains resolved).", "",
                  "### Branches (root focus, size, x range, y range, gate shared by most of it)", "",
                  "| root | focuses | x | y | gate |", "|---|---|---|---|---|"]
        loose = []
        for _, root, size, xr, yr, gates in branches(focuses, pos):
            if size == 1:
                loose.append(root)
                continue
            lines.append(f"| `{root}` | {size} | {xr[0]}..{xr[1]} | {yr[0]}..{yr[1]} | {', '.join(gates) or '-'} |")
        if loose:
            lines += ["", f"Standalone focuses (no prerequisite, nothing follows): {len(loose)}, e.g. "
                      + ", ".join(f"`{f}`" for f in loose[:6])]
        flags = defaultdict(list)
        for fid, f in focuses.items():
            for g in f["gates"]:
                if g.startswith("flag:"):
                    flags[g[5:]].append(fid)
        if flags:
            setters = flag_setters(flags)
            lines += ["", "### Country flags gating focuses (count, x range, where set)", ""]
            for flag in sorted(flags, key=lambda k: -len(flags[k])):
                xs = [pos[f][0] for f in flags[flag]]
                where = "set in " + "; ".join(setters[flag][:4]) if setters.get(flag) else "never set by script"
                more = len(setters.get(flag, [])) - 4
                lines.append(f"- `{flag}`: {len(flags[flag])} focuses, x {min(xs)}..{max(xs)}; {where}"
                             + (f" (+{more} more)" if more > 0 else ""))
    else:
        lines.append("No local focus definitions found. Check explicit loads above.")
    prefixes = content_prefixes(tag, focuses)
    for route_path, _, _, _, counts in routes:
        if route_path not in paths:
            continue
        for prefix, total in counts.items():
            if total >= MIN_PREFIX_FOCUSES and re.fullmatch("[A-Z]{3}", prefix) and prefix not in prefixes:
                prefixes.append(prefix)
    files = files_for(tag, prefixes)
    if paths:
        files["Focus trees"] = paths
    lines += ["", "### Files", ""]
    if len(prefixes) > 1:
        lines.append("- Content prefixes: " + ", ".join(f"`{p}_`" for p in prefixes))
    for label, paths in files.items():
        lines.append(f"- {label}: " + ", ".join(f"`{p.relative_to(ROOT).as_posix()}`" for p in paths))
    ns = namespaces(files.get("Events", []))
    if ns:
        lines.append("- Event namespaces: " + ", ".join(ns))
    cats = categories(prefixes)
    if cats:
        lines.append("- Decision categories (in lok_general_decision_categories.txt): "
                     + ", ".join(f"`{c}`" for c in cats))
    vals = validators(tag, prefixes)
    if vals:
        lines.append("- Validators: " + ", ".join(f"`agent_tools/{v}`" for v in vals))
    lines += ["", END, ""]
    return "\n".join(lines)


def write(tag, section):
    DOCS.mkdir(parents=True, exist_ok=True)
    path = DOCS / f"{tag}.md"
    if path.exists():
        text = path.read_text(encoding="utf-8")
        if BEGIN in text and END in text:
            text = text[:text.index(BEGIN)] + section.rstrip("\n") + text[text.index(END) + len(END):]
        else:
            text = text.rstrip("\n") + "\n\n" + section
    else:
        text = (f"# {tag}: {country_name(tag)}\n\n## Notes (hand-written)\n\n"
                "_None yet. Add path logic, gotchas and design decisions here._\n\n" + section)
    path.write_text(text.rstrip("\n") + "\n", encoding="utf-8", newline="\r\n")
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("tags", nargs="*", help="country tags, e.g. KUS")
    parser.add_argument("--all", action="store_true", help="every tag a focus tree runs on")
    parser.add_argument("--write", action="store_true", help="write agent_configuration/countries/<TAG>.md")
    args = parser.parse_args()
    if args.all:
        aliases = {t for t in tree_routes() if re.fullmatch("[A-Z]{3}", t) and (DOCS / f"{t}.md").exists()}
        tags = sorted(set(all_tags()) | aliases)
    else:
        tags = [t.upper() for t in args.tags]
    if not tags:
        parser.error("give tags or --all")
    for tag in tags:
        section = generate(tag)
        if args.write:
            print("wrote", write(tag, section).relative_to(ROOT).as_posix())
        else:
            print(section)


if __name__ == "__main__":
    main()
