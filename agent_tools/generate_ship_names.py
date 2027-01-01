"""Generate every nation's ship namelists and name the starting fleets.

    python agent_tools/generate_ship_names.py            # report what would change
    python agent_tools/generate_ship_names.py --write    # regenerate everything
    python agent_tools/generate_ship_names.py --write --tags SIL NAV
    python agent_tools/generate_ship_names.py --check    # exit 1 if anything is out of date

Sources: victory points and states owned at start (cores for landless tags), their
default localisation, and common/names. Settings: agent_tools/ship_names_config.json.
Output: common/units/names_ships/00_<TAG>_ship_names.txt and ship names in
history/units/<TAG>_1936_naval.txt. Never edit the generated lists by hand.

Repeated names get a roman numeral. Runs are repeatable: names are ordered by a hash,
so the same inputs always give the same output and a small input edit moves few names.
See agent_tools/generate_ship_names.md.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = Path(__file__).with_name("ship_names_config.json")
OUT = ROOT / "common/units/names_ships"
OUT_GLOB = "00_???_ship_names.txt"

SCREENS = "destroyer ship_hull_light light_cruiser ship_hull_light_cruiser"
SUBMARINES = "submarine ship_hull_submarine ballistic_submarine ship_hull_ballistic_submarine"
CAPITALS = (
    "heavy_cruiser ship_hull_heavy_cruiser battleship battleship_hull "
    "super_heavy_battleship super_heavy_battleship_hull carrier ship_hull_carrier"
)
ROLES = {d: role for role, types in (("capital", CAPITALS), ("screen", SCREENS), ("submarine", SUBMARINES))
         for d in types.split()}

COMMENT = re.compile(r'("[^"\n]*")|#[^\n]*')
TOKEN = re.compile(r'"([^"]*)"|([^\s{}="]+)')
SHIP = re.compile(r"\bship\s*=\s*\{")


def read(path):
    return path.read_bytes().decode("utf-8-sig")


def strip_comments(text):
    """Blank comments out without moving any offset."""
    return COMMENT.sub(lambda m: m[1] or " " * len(m[0]), text)


def block_end(text, start):
    """Index of the brace closing the one at start. Quoted braces do not occur here."""
    depth = 0
    for i in range(start, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if not depth:
                return i
    raise ValueError("unbalanced braces")


def sub_block(text, key):
    m = re.search(r"\b%s\s*=\s*\{" % key, text)
    return text[m.end():block_end(text, m.end() - 1)] if m else ""


def words(text):
    return [n for n in (a or b for a, b in TOKEN.findall(text)) if n.strip() and "REPLACE_ME" not in n]


def unique(items):
    return list(dict.fromkeys(items))


def roman(n):
    out = ""
    for value, digit in ((100, "C"), (90, "XC"), (50, "L"), (40, "XL"), (10, "X"),
                         (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        out += digit * (n // value)
        n %= value
    return out


def numbered(names, size):
    """names, then the same names with II, III ... until there are at least size."""
    out, n = list(names), 2
    while names and len(out) < size:
        out += [f"{name} {roman(n)}" for name in names]
        n += 1
    return unique(out)[:max(size, len(names))]


def first_free(name, used):
    """name, or name II, III ... if it is already taken. Records the result."""
    result, n = name, 2
    while result in used:
        result, n = f"{name} {roman(n)}", n + 1
    used.add(result)
    return result


# --- sources ---------------------------------------------------------------

def load_localisation():
    loc = {}
    for path in sorted((ROOT / "localisation/english").rglob("*.yml")):
        for m in re.finditer(r'^[ \t]*([\w.\-]+):\d*[ \t]*"(.*)"', read(path), re.M):
            loc[m[1]] = m[2]
    return loc


def place_name(loc, key):
    """Default name of a state or victory point, or None if it is unfit for a ship."""
    name = loc.get(key, "")
    for _ in range(5):
        name = re.sub(r"\$([\w.\-]+)\$", lambda m: loc.get(m[1], m[0]), name)
    name = name.strip()
    if not name or re.search(r'[\[\]$§£"{}#\\]|\d$', name):
        return None
    return name


def load_places(loc):
    owned, cored = defaultdict(list), defaultdict(list)
    for path in (ROOT / "history/states").glob("*.txt"):
        text = strip_comments(read(path))
        sid = re.search(r"\bid\s*=\s*(\d+)", text)
        owner = re.search(r"\bowner\s*=\s*(\w{3})\b", text)
        if not sid:
            continue
        vps = [(float(m[2]), int(m[1])) for m in
               re.finditer(r"victory_points\s*=\s*\{\s*(\d+)\s+([\d.]+)", text)]
        entry = (int(sid[1]), vps)
        if owner:
            owned[owner[1]].append(entry)
        for tag in set(re.findall(r"add_core_of\s*=\s*(\w{3})\b", text)):
            cored[tag].append(entry)

    def names(tag):
        states = sorted(owned.get(tag) or cored.get(tag) or [])
        vps = sorted((-value, prov) for _, v in states for value, prov in v)
        # States rank by their best victory point, so notable regions come first.
        ranked = sorted(states, key=lambda s: (-max([v for v, _ in s[1]], default=0), s[0]))
        cities = [place_name(loc, f"VICTORY_POINTS_{prov}") for _, prov in vps]
        regions = [place_name(loc, f"STATE_{sid}") for sid, _ in ranked]
        return unique(filter(None, cities)), unique(filter(None, regions))

    return names


def load_people():
    """tag -> [(first names, surnames)], one entry per gender plus ungendered names."""
    people = {}
    for path in sorted((ROOT / "common/names").glob("*.txt")):
        text = strip_comments(read(path))
        for m in re.finditer(r"^(\w+)\s*=\s*\{", text, re.M):
            body = text[m.end():block_end(text, m.end() - 1)]
            rest, genders = body, []
            for key in ("male", "female"):
                part = sub_block(body, key)
                if part:
                    rest = rest.replace(part, "")
                    genders.append((words(sub_block(part, "names")), words(sub_block(part, "surnames"))))
            shared = words(sub_block(rest, "surnames"))
            genders.append((words(sub_block(rest, "names")), []))
            people[m[1]] = [(first, own or shared) for first, own in genders if first]
    return people


def people_names(tag, source, size):
    full = unique(f"{f} {s}" if s else f for first, last in source for f in first for s in (last or [""]))
    full.sort(key=lambda n: hashlib.sha256(f"{tag}|{n}".encode()).digest())
    return numbered(full, size)[:size]


def static_tags():
    tags = []
    for path in sorted((ROOT / "common/country_tags").glob("*.txt")):
        text = strip_comments(read(path))
        if not re.search(r"dynamic_tags\s*=\s*yes", text):
            tags += re.findall(r"^\s*(\w{3})\s*=", text, re.M)
    return unique(tags)


# --- output ----------------------------------------------------------------

def group(tag, key, theme, types, prefix, names, fallback):
    lines = [f"{tag}_SHIPS_{key} = {{", f"\tname = {theme}", "", f"\tfor_countries = {{ {tag} }}", "",
             "\ttype = ship", f"\tship_types = {{ {types} }}", ""]
    if prefix:
        lines.append(f'\tprefix = "{prefix} "')
    lines += [f'\tfallback_name = "{fallback}"', "", "\tunique = {"]
    for i in range(0, len(names), 8):
        lines.append("\t\t" + " ".join(f'"{n}"' for n in names[i:i + 8]))
    return lines + ["\t}", "}", ""]


def namelist_text(tag, cfg, people, cities, regions, size):
    """The first valid group is the intended default, so order is per ship role."""
    prefix, fallback = cfg["prefixes"].get(tag, ""), cfg["fallback_name"]
    everything = f"{SCREENS} {SUBMARINES} {CAPITALS}"
    cities, regions = numbered(cities, size), numbered(regions, size)
    lines = ["# Generated by agent_tools/generate_ship_names.py. Do not edit by hand.", ""]
    for key, theme, types, names in (
        ("REGIONS_CAPITAL", "NAME_THEME_REGIONS", CAPITALS, regions),
        ("PEOPLE_SUBMARINE", "NAME_THEME_LOK_PEOPLE", SUBMARINES, people),
        ("CITIES", "NAME_THEME_CITIES", everything, cities),
        ("PEOPLE", "NAME_THEME_LOK_PEOPLE", f"{SCREENS} {CAPITALS}", people),
        ("REGIONS", "NAME_THEME_REGIONS", f"{SCREENS} {SUBMARINES}", regions),
    ):
        if names:
            lines += group(tag, key, theme, types, prefix, names, fallback)
    return "\r\n".join(lines)


def fleet_ships(text):
    """(start, end, name match or None, definition) of each ship block, comments ignored."""
    plain = strip_comments(text)
    ships = []
    for m in SHIP.finditer(plain):
        end = block_end(plain, m.end() - 1)
        body = plain[m.end():end]
        definition = re.search(r"\bdefinition\s*=\s*(\w+)", body)[1]
        if definition not in ROLES:
            raise ValueError(f"unknown ship definition {definition}")
        name = re.search(r'(?<!\w)name\s*=\s*"([^"]*)"', body)
        ships.append((m.end(), end, name, definition))
    return ships


def rename_fleet(tag, text, cfg, people, cities, regions):
    """Capitals take regions, screens cities and submarines people. Repeats are numbered."""
    prefix = cfg["prefixes"].get(tag, "")
    prefix = prefix + " " if prefix else ""
    ships, used, new = fleet_ships(text), set(), {}
    for i, ship in enumerate(ships):
        if ship[2] and ship[2][1] in cfg["keep_ship_names"]:
            new[i] = first_free(ship[2][1], used)
    # Capitals choose first. A numeral appears only once every plain name is in use.
    for role, pool in (("capital", regions or cities or people),
                       ("screen", cities or regions or people), ("submarine", people)):
        todo = [i for i, s in enumerate(ships) if i not in new and ROLES[s[3]] == role]
        free = (prefix + n for n in numbered(pool, len(pool) + len(ships)))
        new.update(zip(todo, [n for n in free if n not in used]))
        used.update(new.values())

    for i in reversed(range(len(ships))):
        start, end, name, _ = ships[i]
        if name and name[1] == new[i]:
            continue
        # A trailing comment explains the old name, so it goes with it.
        tail = re.compile(r"\}[ \t]*#[^\r\n]*").match(text, end)
        if tail:
            text = text[:end + 1] + text[tail.end():]
        if name:
            text = text[:start + name.start(1)] + new[i] + text[start + name.end(1):]
        else:
            text = text[:start] + f' name = "{new[i]}"' + text[start:]
    return text


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--write", action="store_true", help="save the result")
    ap.add_argument("--check", action="store_true", help="exit 1 if the output is out of date")
    ap.add_argument("--tags", nargs="+", metavar="TAG", help="only these nations")
    args = ap.parse_args()

    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    places, sources = load_places(load_localisation()), load_people()
    tags = static_tags()
    unknown = set(args.tags or []) - set(tags)
    if unknown:
        ap.error(f"unknown tags: {' '.join(sorted(unknown))}")

    pending, notes = {}, defaultdict(list)
    for tag in args.tags or tags:
        source_tag = tag if sources.get(tag) else cfg["people_from"].get(tag)
        if source_tag and not sources.get(source_tag):
            ap.error(f"people_from {tag}: {source_tag} has no list in common/names")
        if not source_tag:
            source_tag = cfg["people_fallback"]
            notes[f"people from the {source_tag} list, override in people_from"].append(tag)
        cities, regions = places(tag)
        if not cities:
            notes["no cities"].append(tag)
        if not regions:
            notes["no regions"].append(tag)
        fleet = ROOT / f"history/units/{tag}_1936_naval.txt"
        text = read(fleet) if fleet.exists() else None
        # Lists outlast the starting fleet, so new ships still find a free name.
        ships = len(fleet_ships(text)) if text else 0
        size = max(cfg["place_list_size"], ships + cfg["place_spare"])
        people = people_names(tag, sources[source_tag], cfg["people_list_size"])
        pending[OUT / f"00_{tag}_ship_names.txt"] = namelist_text(tag, cfg, people, cities, regions, size).encode("utf-8")
        if text and tag not in cfg["keep_fleets"]:
            bom = b"\xef\xbb\xbf" if fleet.read_bytes().startswith(b"\xef\xbb\xbf") else b""
            pending[fleet] = bom + rename_fleet(tag, text, cfg, people, cities, regions).encode("utf-8")

    changed = [p for p, data in pending.items() if not p.exists() or p.read_bytes() != data]
    stale = [] if args.tags else [p for p in OUT.glob(OUT_GLOB) if p not in pending]
    for note, where in notes.items():
        print(f"{note}: {' '.join(where)}")
    if args.write:
        for path in changed:
            path.write_bytes(pending[path])
        for path in stale:
            path.unlink()
    verb = "written" if args.write else "out of date"
    print(f"{len(pending)} files, {len(changed)} {verb}, {len(stale)} obsolete lists{' removed' if args.write else ''}")
    return 1 if args.check and (changed or stale) else 0


if __name__ == "__main__":
    sys.exit(main())
