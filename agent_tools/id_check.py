"""Is an ID free? Shows where each ID is defined and used; read-only.

    python agent_tools/id_check.py KUS_new_focus KUS_some_flag KUS_event.120 GFX_my_icon

Definitions recognised: focus, event, event namespace, loc key, sprite (mod, then
vanilla interface), country/state/global flag set, and any `ID = {` block under
common/<folder> (scripted effect, decision, idea, character, ...). Everything else
is counted as a use.
"""
from __future__ import annotations

import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VANILLA = Path("C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV")
SEARCH_DIRS = ("common", "events", "history", "interface", "localisation", "map", "gfx")
SHOW_USES = 3


TEXT_SUFFIXES = (".txt", ".yml", ".gfx", ".gui", ".asset", ".csv", ".lua")


def text_files(base, dirs):
    for d in dirs:
        if (base / d).is_dir():
            for p in (base / d).rglob("*"):
                if p.suffix.lower() in TEXT_SUFFIXES and p.is_file():
                    yield p


def read(p):
    data = p.read_bytes()
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252", "replace")


_cache = {}


def corpus(base, dirs):
    key = (base, dirs)
    if key not in _cache:
        _cache[key] = [(p.relative_to(base).as_posix(), read(p)) for p in text_files(base, dirs)]
    return _cache[key]


def matches(ident, base, dirs):
    """(path, line, text) for whole-word matches; TAK_event does not match TAK_event.12."""
    pattern = re.compile(rf"(?<!\w){re.escape(ident)}(?!\w|\.\w)")
    for path, text in corpus(base, dirs):
        if ident not in text:
            continue
        for m in pattern.finditer(text):
            start = text.rfind("\n", 0, m.start()) + 1
            end = text.find("\n", m.end())
            yield path, text.count("\n", 0, m.start()) + 1, text[start:end if end != -1 else None]


def kind(ident, path, text):
    e = re.escape(ident)
    if path.startswith("common/national_focus/") and re.match(rf"\s*id\s*=\s*{e}\b", text):
        return "focus"
    if path.startswith("events/") and re.match(rf"\s*id\s*=\s*{e}\b", text):
        return "event"
    if re.search(rf"add_namespace\s*=\s*{e}\b", text):
        return "event namespace"
    if path.startswith("localisation/") and re.match(rf"\s*{e}:\d*\s", text):
        return "loc key"
    if path.endswith(".gfx") and re.search(rf'name\s*=\s*"?{e}"?(\s|$)', text):
        return "sprite"
    m = re.search(rf"set_(country|state|global|character|unit_leader)_flag\s*=\s*(\{{\s*flag\s*=\s*)?{e}\b", text)
    if m:
        return f"{m.group(1)} flag (set)"
    if path.startswith("common/") and re.match(rf"\s*{e}\s*=\s*\{{", text):
        return path.split("/")[1].replace("_", " ")
    return None


def check(ident):
    defs, uses = [], defaultdict(list)
    for path, no, text in matches(ident, ROOT, SEARCH_DIRS):
        k = kind(ident, path, text)
        if k:
            defs.append(f"{k} at {path}:{no}")
        else:
            uses[path].append(no)
    if not any(d.startswith("sprite") for d in defs) and ident.upper().startswith("GFX_"):
        for path, no, text in matches(ident, VANILLA, ("interface",)):
            if kind(ident, path, text) == "sprite":
                defs.append(f"vanilla sprite at {path}:{no}")
                break
    count = sum(len(v) for v in uses.values())
    if not defs and not count:
        return f"{ident}: FREE"
    parts = [f"{ident}: " + ("; ".join(defs) if defs else "no definition found")]
    if count:
        first = [f"{p}:{n[0]}" for p, n in list(uses.items())[:SHOW_USES]]
        parts.append(f"  {count} uses in {len(uses)} files, e.g. {', '.join(first)}")
    return "\n".join(parts)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("ids", nargs="+")
    args = parser.parse_args()
    for ident in args.ids:
        print(check(ident))


if __name__ == "__main__":
    main()
