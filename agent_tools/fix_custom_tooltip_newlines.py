r"""Custom effect tooltips must END with \n and never START with one.

HOI4 writes its own effect lines as indent + text + line break, but a custom_effect_tooltip
line as indent + text with no line break (in-game test lok_debug.99, 2026-12-05; see
agent_configuration/memory/plans/tooltip-line-breaks.md). So a custom line without a
trailing \n swallows the next line, and a leading \n leaves the indent behind (blank line,
unindented custom line).

    python agent_tools/fix_custom_tooltip_newlines.py            # report what would change
    python agent_tools/fix_custom_tooltip_newlines.py --write    # apply (originals backed up)
    python agent_tools/fix_custom_tooltip_newlines.py --check    # exit 1 if any tooltip breaks the rule

Only English loc defined in the mod is edited, in place: version numbers, comments, BOM and
CRLF are kept. Left alone: keys also used somewhere other than custom_effect_tooltip (they are
listed for review), and the naval technology "advice" paragraphs (technology files).
"""
from __future__ import annotations

import argparse
import datetime
import re
import shutil
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOC_DIR = ROOT / "localisation" / "english"
SCRIPT_DIRS = ("common", "events", "history")
OTHER_DIRS = ("common", "events", "history", "interface", "localisation", "gfx", "map")
NL = "\\n"                                     # backslash-n as written in loc files
USE = re.compile(r'custom_effect_tooltip\s*=\s*"?([A-Za-z0-9_.\-]+)')
BLOCK_USE = re.compile(r"custom_effect_tooltip\s*=\s*\{[^{}]*?localization_key\s*=\s*\"?([A-Za-z0-9_.\-]+)", re.S)
ENTRY = re.compile(r'^(\s*)([^\s:#]+)(:\d*\s*")((?:\\.|[^"\\])*)(".*)$')
# spacer tooltips that only existed to end the custom line before them: their calls are removed
SPACERS = {"LOK_change_state_manpower_tooltip"}


def strip_comments(text):
    return "\n".join(line.split("#", 1)[0] for line in text.splitlines())


def script_uses():
    """key -> set of script files using it as a custom effect tooltip."""
    uses = defaultdict(set)
    for folder in SCRIPT_DIRS:
        for p in (ROOT / folder).rglob("*.txt"):
            text = strip_comments(p.read_text(encoding="utf-8-sig", errors="replace"))
            rel = p.relative_to(ROOT).as_posix()
            for rx in (USE, BLOCK_USE):
                for k in rx.findall(text):
                    if k != "{":
                        uses[k].add(rel)
    uses.pop("{", None)
    return uses


def loc_entries():
    """key -> [(path, line number, value)] for English loc defined in the mod."""
    out = defaultdict(list)
    for p in sorted(LOC_DIR.rglob("*.yml")):
        for i, line in enumerate(p.read_text(encoding="utf-8-sig").splitlines()):
            m = ENTRY.match(line)
            if m:
                out[m[2]].append((p, i, m[4]))
    return out


def other_uses(keys):
    """key -> files referencing it other than as a custom effect tooltip or its own definition."""
    pattern = re.compile(r"(?<![A-Za-z0-9_.\-])(" + "|".join(map(re.escape, sorted(keys, key=len, reverse=True)))
                         + r")(?![A-Za-z0-9_.\-])")
    found = defaultdict(set)
    for folder in OTHER_DIRS:
        for p in (ROOT / folder).rglob("*"):
            if p.suffix not in (".txt", ".yml", ".gui", ".gfx") or not p.is_file():
                continue
            text = p.read_text(encoding="utf-8-sig", errors="replace")
            if p.suffix != ".yml":
                text = strip_comments(text)
                text = USE.sub("", text)
                text = re.sub(r"localization_key\s*=\s*\"?[A-Za-z0-9_.\-]+", "", text)
            else:
                text = "\n".join(ENTRY.sub(lambda m: m[4], line) for line in text.splitlines()
                                 if not line.lstrip().startswith("#"))
            rel = p.relative_to(ROOT).as_posix()
            for k in pattern.findall(text):
                found[k].add(rel)
    return found


def fixed(value):
    new = re.sub(r"^:?(?:\\n)+", "", value)        # leading line breaks (and the stray ":" of dismantle_wonder_tt)
    if new and not new.endswith(NL):
        new = new.rstrip() + NL
    return new


def plan():
    uses = script_uses()
    entries = loc_entries()
    keys = {k for k in uses if k in entries}
    elsewhere = other_uses(keys)
    changes, review, techs, ok = [], [], [], 0
    for k in sorted(keys):
        if k in SPACERS:
            continue
        if all(f.startswith("common/technologies/") for f in uses[k]):
            techs.append(k)
            continue
        if elsewhere.get(k):
            review.append((k, sorted(elsewhere[k])))
            continue
        for path, line, value in entries[k]:
            new = fixed(value)
            if new != value:
                changes.append((k, path, line, value, new))
            else:
                ok += 1
    return uses, entries, changes, review, techs, ok


def remove_spacer_calls(uses, write, backup):
    edits = []
    for key in SPACERS:
        for rel in sorted(uses.get(key, ())):
            p = ROOT / rel
            raw = p.read_bytes()
            text = raw.decode("utf-8-sig" if raw.startswith(b"\xef\xbb\xbf") else "utf-8")
            new = re.sub(rf"^[ \t]*custom_effect_tooltip\s*=\s*{re.escape(key)}[ \t]*\r?\n", "", text, flags=re.M)
            if new != text:
                edits.append(rel)
                if write:
                    keep(p, backup)
                    p.write_bytes((b"\xef\xbb\xbf" if raw.startswith(b"\xef\xbb\xbf") else b"") + new.encode("utf-8"))
    return edits


def keep(path, backup):
    target = backup / path.relative_to(ROOT)
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--report", help="write the full change list to this file")
    args = ap.parse_args()
    uses, entries, changes, review, techs, ok = plan()
    lead = sum(1 for c in changes if c[3].startswith((NL, ":" + NL)))
    print(f"{len(uses)} keys used by custom_effect_tooltip; {sum(1 for k in uses if k in entries)} defined in the "
          f"mod's English loc. Already fine: {ok}. To fix: {len(changes)} ({lead} start with \\n).")
    print(f"Left alone: {len(techs)} technology advice tooltips; {len(review)} keys also used elsewhere:")
    for k, files in review:
        print(f"   {k}: {', '.join(files[:4])}")
    spacers = remove_spacer_calls(uses, False, None)
    if spacers:
        print("Spacer calls to remove:", ", ".join(f"{k} in {f}" for k in SPACERS for f in spacers))
    if args.report:
        with open(args.report, "w", encoding="utf-8") as out:
            for k, path, line, old, new in changes:
                out.write(f"{path.relative_to(ROOT).as_posix()}:{line + 1} {k}\n  - {old}\n  + {new}\n")
    if args.check:
        sys.exit(1 if changes or spacers else 0)
    if not args.write:
        print("Report only; --write applies.")
        return
    backup = ROOT / "legacy_of_kattail_painter/painter_data" / "backups" / ("tooltip_newlines_" + datetime.datetime.now().strftime("%Y%m%d_%H%M%S"))
    by_file = defaultdict(dict)
    for k, path, line, old, new in changes:
        by_file[path][line] = (k, old, new)
    for path, lines in by_file.items():
        raw = path.read_bytes()
        bom = raw.startswith(b"\xef\xbb\xbf")
        text = raw.decode("utf-8-sig")
        nl = "\r\n" if "\r\n" in text else "\n"
        rows = text.split(nl)
        for i, (k, old, new) in lines.items():
            m = ENTRY.match(rows[i])
            assert m and m[2] == k and m[4] == old, (path, i, k)
            rows[i] = m[1] + m[2] + m[3] + new + m[5]
        keep(path, backup)
        path.write_bytes((b"\xef\xbb\xbf" if bom else b"") + nl.join(rows).encode("utf-8"))
    edited = remove_spacer_calls(uses, True, backup)
    print(f"Fixed {len(changes)} entries in {len(by_file)} loc files; removed spacer calls in {edited}; backup {backup}")


if __name__ == "__main__":
    main()
