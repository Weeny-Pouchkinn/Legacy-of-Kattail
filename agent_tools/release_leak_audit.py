"""List country content that a released (dynamic) puppet could still reach; read-only.

    python agent_tools/release_leak_audit.py            # unguarded hits only
    python agent_tools/release_leak_audit.py --all      # also guarded / safe hits

Released puppets are `create_dynamic_country { original_tag = X copy_tag = BPT }`
countries flagged `nation_content_ended`. Content gated on `original_tag = X` still
matches them unless the same unit (or its decision category) also checks
`nation_content_ended`. A unit is one decision, event, idea, MIO or on_action.

Not scanned: scripted triggers/effects (reached only through scanned units),
characters (puppets do not own X's characters), focus trees (puppets load
LOK_blank_occupation_puppet_focus). Events with `is_triggered_only = yes` are
listed as "triggered" because their caller decides.
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GATE = re.compile(r"\boriginal_tag\s*=\s*([A-Z][A-Z0-9]{2})\b")
GUARD = "nation_content_ended"


def strip_comments(text: str) -> str:
    out = []
    for line in text.splitlines():
        in_str = False
        for i, ch in enumerate(line):
            if ch == '"':
                in_str = not in_str
            elif ch == "#" and not in_str:
                line = line[:i]
                break
        out.append(line)
    return "\n".join(out)


def blocks(text: str, depth: int):
    """Yield (key, start_line, body) for `key = {` blocks opened at brace depth `depth`."""
    level = 0
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == "{":
            if level == depth:
                m = re.search(r"([A-Za-z0-9_.@:\-]+)\s*=\s*$", text[:i])
                key = m.group(1) if m else "?"
                start = i
                lvl = 0
                j = i
                while j < n:
                    if text[j] == "{":
                        lvl += 1
                    elif text[j] == "}":
                        lvl -= 1
                        if lvl == 0:
                            break
                    j += 1
                yield key, text.count("\n", 0, start) + 1, text[start : j + 1]
                i = j + 1
                continue
            level += 1
        elif ch == "}":
            level -= 1
        i += 1


def read(path: Path) -> str:
    return strip_comments(path.read_text(encoding="utf-8-sig", errors="replace"))


def guarded_categories() -> set[str]:
    cats = set()
    for p in (ROOT / "common/decisions/categories").glob("*.txt"):
        for key, _, body in blocks(read(p), 0):
            if GUARD in body:
                cats.add(key)
    return cats


def scan():
    rows = []
    cats = guarded_categories()

    for p in sorted((ROOT / "common/decisions").glob("*.txt")):
        for cat, _, cbody in blocks(read(p), 0):
            for key, line, body in blocks(cbody, 1):
                tags = sorted(set(GATE.findall(body)))
                if not tags:
                    continue
                if GUARD in body:
                    status = "guarded"
                elif cat in cats:
                    status = "guarded-by-category"
                else:
                    status = "UNGUARDED"
                rows.append((status, "decision", p, line, f"{cat} > {key}", tags))

    for p in sorted((ROOT / "events").glob("*.txt")):
        for key, line, body in blocks(read(p), 0):
            if not key.endswith("_event"):
                continue
            tags = sorted(set(GATE.findall(body)))
            if not tags:
                continue
            m = re.search(r"\bid\s*=\s*([\w.]+)", body)
            ev = m.group(1) if m else key
            if GUARD in body:
                status = "guarded"
            elif re.search(r"is_triggered_only\s*=\s*yes", body):
                status = "triggered"
            else:
                status = "UNGUARDED"
            rows.append((status, "event", p, line, ev, tags))

    for p in sorted((ROOT / "common/on_actions").glob("*.txt")):
        for _, _, obody in blocks(read(p), 0):
            for key, line, body in blocks(obody, 1):
                tags = sorted(set(GATE.findall(body)))
                if tags:
                    status = "guarded" if GUARD in body else "UNGUARDED"
                    rows.append((status, "on_action", p, line, key, tags))

    for sub, kind, depth in (("common/ideas", "idea", 2),
                             ("common/military_industrial_organization/organizations", "mio", 0)):
        for p in sorted((ROOT / sub).glob("*.txt")):
            for key, line, body in blocks(read(p), depth):
                tags = sorted(set(GATE.findall(body)))
                if tags:
                    status = "guarded" if GUARD in body else "UNGUARDED"
                    rows.append((status, kind, p, line, key, tags))
    return rows


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--all", action="store_true", help="also list guarded and triggered hits")
    args = ap.parse_args()
    rows = scan()
    shown = rows if args.all else [r for r in rows if r[0] == "UNGUARDED"]
    for status, kind, path, line, name, tags in shown:
        rel = path.relative_to(ROOT).as_posix()
        print(f"{status:20} {kind:9} {rel}:{line}  {name}  [{' '.join(tags)}]")
    counts = {}
    for r in rows:
        counts[r[0]] = counts.get(r[0], 0) + 1
    print("summary:", ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))


if __name__ == "__main__":
    main()
