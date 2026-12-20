"""List events whose title, description or option loc is missing, empty or a placeholder.

Read-only except for --write. Scans events/*.txt, skips hidden events, and resolves
keys against the mod's English loc with the installed game's English loc as fallback.

    python agent_tools/event_loc_todo.py            # print the list
    python agent_tools/event_loc_todo.py --write    # write agent_configuration/event_loc_todo.md
"""
from __future__ import annotations

import argparse
from bisect import bisect_right
from collections import defaultdict
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "legacy_of_kattail_painter/painter_data"))
from model import parse, read_text, scalar  # noqa: E402

GAME = Path("C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV")
OUT = ROOT / "agent_configuration/event_loc_todo.md"
SKIP = ROOT / "agent_tools/data/event_loc_todo_skip.txt"  # event IDs left out on purpose
EVENTS = {"country_event", "news_event", "state_event", "unit_leader_event",
          "operative_leader_event"}
LOC = re.compile(r'^\s*([^\s:#]+):\d*\s*"(.*)"\s*(#.*)?$')
AI_MARK = re.compile(r"#\s*(ai-generated|todo)", re.I)
# Whole-value placeholders (case-insensitive) and words that mark unfinished text.
FILLER = {"", "...", "-", "title", "desc", "description", "text", "option", "tbd", "todo",
          "wip", "placeholder", "lorem ipsum"}
WORDS = re.compile(r"\b(placeholder|todo|tbd|lorem ipsum|write (this )?later|fill (this )?in)\b",
                   re.I)


def load_loc(folder: Path):
    """key -> (value, file, line, ai_marked); later files win, like the game's load order."""
    out = {}
    if not folder.is_dir():
        return out
    for path in sorted(folder.rglob("*_l_english.yml")):
        for no, text in enumerate(read_text(path).splitlines(), 1):
            m = LOC.match(text)
            if m:
                out[m[1]] = (m[2], path, no, bool(AI_MARK.match(m[3] or "")))
    return out


def problem(key, mod, vanilla):
    """Return (status, current text) or None when the key is fine."""
    if key.startswith("[") or " " in key:
        return None  # inline scripted text, not a key
    if key not in mod:
        return None if key in vanilla else ("missing", "")
    value, _, _, ai = mod[key]
    v = value.strip()
    if v.lower() in FILLER:
        return "empty" if not v else "placeholder", v
    if ai:
        return "AI placeholder", v
    if v == key or WORDS.search(v):
        return "placeholder", v
    return None


def texts(source, node, field):
    """Keys of `field = key` and `field = { text = key ... }` inside an event."""
    keys = []
    for n in node.children:
        if n.key != field:
            continue
        if n.children is None:
            keys.append(source[n.value_start:n.end].strip('"'))
        else:
            keys.extend(source[c.value_start:c.end].strip('"')
                        for c in n.children if c.key == "text" and c.children is None)
    return keys


def scan():
    mod = load_loc(ROOT / "localisation/english")
    vanilla = load_loc(GAME / "localisation/english")
    skip = {line.split("#")[0].strip() for line in SKIP.read_text(encoding="utf-8").splitlines()}
    rows = defaultdict(list)  # file -> [(line, id, [(part, key, status, text)])]
    errors = []
    for path in sorted((ROOT / "events").glob("*.txt")):
        source = read_text(path)
        try:
            nodes = parse(source)
        except ValueError as error:
            errors.append(f"{path.name}: {error}")
            continue
        newlines = [-1] + [m.start() for m in re.finditer("\n", source)]
        for node in nodes:
            if node.key not in EVENTS or node.children is None:
                continue
            if scalar(source, node.children, "hidden") == "yes":
                continue
            ident = scalar(source, node.children, "id")
            if ident in skip or "debug" in ident.lower() or "debug" in path.name.lower():
                continue
            parts = [("title", k) for k in texts(source, node, "title") or [f"{ident}.t"]]
            parts += [("desc", k) for k in texts(source, node, "desc") or [f"{ident}.d"]]
            options = [n for n in node.children if n.key == "option" and n.children is not None]
            for i, opt in enumerate(options):
                name = scalar(source, opt.children, "name")
                parts.append((f"option {i + 1}", name or f"{ident}.{chr(97 + i)}"))
            found = []
            for part, key in parts:
                bad = problem(key, mod, vanilla)
                if bad:
                    found.append((part, key, *bad))
            if found:
                line = bisect_right(newlines, node.start)
                rows[path.name].append((line, ident, found))
    return rows, errors


def render(rows, errors):
    order = ("missing", "empty", "placeholder", "AI placeholder")
    total = sum(len(v) for v in rows.values())
    out = ["# Events with missing or placeholder loc", "",
           "Generated by `python agent_tools/event_loc_todo.py --write`; rerun it to refresh. "
           "Hidden and debug events, and the IDs in `agent_tools/data/event_loc_todo_skip.txt` "
           "(diplomatic demand/offer events and their accepted/refused replies), are skipped; keys that only vanilla loc defines count as fine. "
           "**missing** = no loc key; **empty** = `\"\"`; **placeholder** = `PLACEHOLDER`, `...`, "
           "TODO/TBD or the key itself; **AI placeholder** = marked `#AI-Generated...` or `#TODO` "
           "in the loc file.", "",
           f"**{total} events** in {len(rows)} files.", "",
           "| File | Events | " + " | ".join(order) + " |",
           "|---|---|" + "---|" * len(order)]
    for name, events in rows.items():
        counts = {s: 0 for s in order}
        for _, _, found in events:
            for status in {f[2] for f in found}:
                counts[status] += 1
        out.append(f"| [{name}](#{name.lower().replace('.', '')}) | {len(events)} | "
                   + " | ".join(str(counts[s] or "") for s in order) + " |")
    out.append("")
    for name, events in rows.items():
        out += [f"## {name}", ""]
        for line, ident, found in events:
            bits = []
            for status in order:
                parts = [f for f in found if f[2] == status]
                if not parts:
                    continue
                if status in ("missing", "empty"):
                    shown = ", ".join(f"`{key}`" if key else f"{part} (blank key)"
                                      for part, key, _, _ in parts)
                else:
                    shown = ", ".join(part for part, _, _, _ in parts)
                bits.append(f"{status}: {shown}")
            out.append(f"- [ ] [{ident}](../events/{name}#L{line}) - " + "; ".join(bits))
        out.append("")
    if errors:
        out += ["## Files that could not be parsed", ""] + [f"- {e}" for e in errors] + [""]
    return "\r\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true", help=f"write {OUT.relative_to(ROOT)}")
    args = ap.parse_args()
    text = render(*scan())
    if args.write:
        OUT.write_bytes(text.encode("utf-8"))
        print(f"wrote {OUT.relative_to(ROOT)}")
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        print(text)


if __name__ == "__main__":
    main()
