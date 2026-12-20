"""Incremental, local Clausewitz lookup. See agent_tools/lok.md."""
import argparse
import itertools
import re
import sqlite3
import sys
import os
from pathlib import Path

from country_overview import ROOT, parse, scalar

CACHE = ROOT / "agent_tools/cache/index.sqlite"
WORD = re.compile(r"[A-Za-z_]\w*(?:\.\d+)?")
COMMENTS = re.compile(r'"(?:\\.|[^"\\])*"|#[^\r\n]*')
KINDS = {"national_focus": "focus", "characters": "character", "decisions": "decision",
         "scripted_effects": "effect", "scripted_triggers": "trigger", "dynamic_modifiers": "modifier"}


def source(path):
    return path.read_bytes().decode("utf-8-sig", "surrogateescape")


def definitions(rel, text):
    """Yield kind, identifier, node for addressable definitions."""
    folder = Path(rel).parent.name
    if folder not in (*KINDS, "events", "states", "categories") and not rel.endswith(".gfx"):
        return
    for top in parse(text):
        if top.children is None:
            continue
        if folder in ("national_focus", "characters", "decisions") or rel.endswith(".gfx"):
            nodes = top.children if top.key != "shared_focus" else [top]
        else:
            nodes = [top]
        for node in nodes:
            if node.children is None:
                continue
            name = node.key
            kind = KINDS.get(folder, folder)
            if folder in ("events", "states", "national_focus"):
                if folder == "national_focus" and node.key not in ("focus", "shared_focus", "joint_focus"):
                    continue
                kind = {"events": "event", "states": "state"}.get(folder, kind)
                name = scalar(text, node.children, "id")
            elif rel.endswith(".gfx"):
                kind = "sprite"
                name = scalar(text, node.children, "name")
            if name:
                yield kind, name, node


def scan(directory, suffixes):
    with os.scandir(directory) as entries:
        for entry in entries:
            if entry.is_dir(follow_symlinks=False):
                yield from scan(entry.path, suffixes)
            elif entry.name.lower().endswith(suffixes) and entry.is_file(follow_symlinks=False):
                yield Path(entry.path), entry.stat()


def files():
    for folder, suffixes in (("common", (".txt",)), ("events", (".txt",)), ("history", (".txt",)),
                             ("interface", (".gfx", ".gui")), ("localisation/english", (".yml",))):
        if (ROOT / folder).exists():
            yield from scan(ROOT / folder, suffixes)


def rows(rel, text):
    try:
        blocks = iter(sorted(definitions(rel, text), key=lambda x: x[2].start))
    except ValueError as exc:
        yield "!parse", 1, "", "error", str(exc)
        blocks = iter(())
    block = next(blocks, None)
    offset = 0
    for num, raw in enumerate(text.splitlines(True), 1):
        end = offset + len(raw)
        pieces = []
        cursor = offset
        while block and block[2].start < end:
            kind, owner, node = block
            if node.start > cursor:
                pieces.append(("", raw[cursor-offset:node.start-offset]))
                cursor = node.start
            if node.start >= offset:
                yield owner, num, owner, kind, ""
            pieces.append((owner, raw[cursor-offset:node.end-offset]))
            cursor = node.end
            if node.end > end:
                break
            block = next(blocks, None)
        if cursor < end:
            pieces.append(("", raw[cursor-offset:]))
        offset = end
        for owner, piece in pieces:
            line = COMMENTS.sub(lambda m: "" if m[0].startswith("#") else m[0], piece).strip()
            names = {owner}
            if not line:
                continue
            if rel.endswith(".yml") and ":" in line:
                key = line.split(":", 1)[0]
                yield key, num, key, "loc", ""
                names.add(key)
                owner = key
                line = " ".join(re.findall(r"\[[^]]+\]|\$[\w.]+\$", line))
            for word in dict.fromkeys(WORD.findall(line)):
                if word in names or len(word) < 2 or word in ("yes", "NOT", "AND", "ROOT", "FROM", "limit"):
                    continue
                yield word, num, owner, "ref", line[:240]


def index():
    CACHE.parent.mkdir(exist_ok=True)
    db = sqlite3.connect(CACHE, timeout=90)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS files(path PRIMARY KEY, stamp);
        CREATE TABLE IF NOT EXISTS hits(path, name, line, owner, kind, snippet);
        CREATE INDEX IF NOT EXISTS lookup ON hits(name,kind);
        CREATE INDEX IF NOT EXISTS bykind ON hits(kind,name);
        CREATE INDEX IF NOT EXISTS byfile ON hits(path);
        CREATE INDEX IF NOT EXISTS callers ON hits(owner,kind);
    """)
    version = Path(__file__).stat().st_mtime_ns
    with db:
        db.execute("BEGIN IMMEDIATE")
        old = dict(db.execute("SELECT * FROM files"))
        for path, stat in files():
            rel = path.relative_to(ROOT).as_posix()
            stamp = f"{version}/{stat.st_mtime_ns}/{stat.st_size}"
            if old.pop(rel, None) == stamp:
                continue
            db.execute("DELETE FROM hits WHERE path=?", (rel,))
            db.executemany("INSERT INTO hits VALUES(?,?,?,?,?,?)",
                           ((rel, *r) for r in rows(rel, source(path))))
            db.execute("INSERT OR REPLACE INTO files VALUES(?,?)", (rel, stamp))
        for rel in old:
            db.execute("DELETE FROM hits WHERE path=?", (rel,))
            db.execute("DELETE FROM files WHERE path=?", (rel,))
    return db


def select(text, rel, name, kind=None, part=None, option=None):
    nodes = [n for k, key, n in definitions(rel, text) if key == name and (not kind or kind == k)]
    if len(nodes) != 1:
        raise ValueError(f"{name}: expected one block, found {len(nodes)}")
    node = nodes[0]
    if option:
        options = [n for n in node.children if n.key == "option" and n.children is not None]
        matched = [n for n in options if scalar(text, n.children, "name").split(".")[-1] == option]
        if not matched and re.fullmatch("[a-z]", option):
            matched = options[ord(option)-97:ord(option)-96]
        if len(matched) != 1:
            raise ValueError("Missing or ambiguous option")
        node = matched[0]
    if part:
        choices = [n for n in node.children if n.key == part]
        if len(choices) != 1:
            raise ValueError(f"Expected one {part}, found {len(choices)}")
        node = choices[0]
    return node


def trace(db, name, depth, seen=None):
    seen = set() if seen is None else seen
    if depth <= 0 or name in seen:
        return
    seen.add(name)
    query = """SELECT DISTINCT a.name FROM hits a JOIN hits b ON a.name=b.name
               WHERE a.owner=? AND a.kind='ref' AND b.kind NOT IN ('loc','ref','sprite','error')
               AND a.name!=a.owner ORDER BY a.name"""
    for (target,) in db.execute(query, (name,)):
        yield f"{name} -> {target}"
        yield from trace(db, target, depth-1, seen)


def lookup(db, args):
    cmd, name = args.command, args.name
    if cmd == "trace":
        yield from trace(db, name, args.depth)
        return
    if cmd in ("refs", "find", "variable", "flag"):
        condition = "kind='ref'" if cmd != "find" else "1"
        for path, line, owner, kind, snippet in db.execute(
                f"SELECT path,line,owner,kind,snippet FROM hits WHERE name=? AND {condition} "
                "ORDER BY kind='ref',path,line", (name,)):
            if cmd in ("variable", "flag"):
                kind = "read/use"
                if re.search(r"\b(set_\w+|add_to_variable|subtract_from_variable|multiply_variable|"
                             r"divide_variable|clr_\w+|clear_variable)\s*=\s*(?:\{\s*(?:(?:var|flag)\s*=\s*)?)?"
                             r"(?:\w+\.)?" + re.escape(name) + r"\b", snippet):
                    kind = "write"
            yield f"{path}:{line} {kind} {owner} {snippet}".rstrip()
        return
    kind = None if cmd == "show" else cmd
    matches = list(db.execute("SELECT path,kind FROM hits WHERE name=? AND kind NOT IN ('ref','loc','error')"
                              " AND (? IS NULL OR kind=?)", (name, kind, kind)))
    if len(matches) != 1:
        raise ValueError(f"{name}: expected one definition, found {len(matches)}. Try find.")
    rel, kind = matches[0]
    text = source(ROOT / rel)
    node = select(text, rel, name, kind, args.part, args.option)
    yield f"{rel}:{text.count(chr(10), 0, node.start)+1}"
    yield from text[node.start:node.end].splitlines()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices="paths sprites find refs trace variable flag show event decision character state focus".split())
    parser.add_argument("name")
    parser.add_argument("--depth", type=int, default=2)
    parser.add_argument("--limit", type=int, default=60)
    parser.add_argument("--option")
    part = parser.add_mutually_exclusive_group()
    part.add_argument("--part")
    part.add_argument("--reward", action="store_const", const="completion_reward", dest="part")
    part.add_argument("--available", action="store_const", const="available", dest="part")
    args = parser.parse_args()
    if args.command in ('paths', 'sprites'):
        import file_layout as layout
        if args.command == 'sprites':
            if args.name not in layout.SPRITES:
                parser.error('Available types: ' + ', '.join(layout.SPRITES))
            print(layout.SPRITES[args.name])
        else:
            tag = args.name.upper()
            if layout.tag_of(tag) != tag:
                parser.error('Expected a three-character country tag')
            for path in (layout.characters(tag), layout.country_loc(tag), *layout.ATTRS.values()):
                print(path, '' if (ROOT / path).exists() else '(new)')
        return
    if args.limit < 1 or not 0 <= args.depth <= 20:
        parser.error("Use positive limit and depth 0..20")
    db = index()
    for path, error in db.execute("SELECT path,snippet FROM hits WHERE name='!parse'"):
        print(f"Warning: {path} references only ({error})", file=sys.stderr)
    try:
        lines = list(itertools.islice(lookup(db, args), args.limit + 1))
        if not lines:
            parser.error("No indexed matches. Check spelling or search source directly.")
        print("\n".join(lines[:args.limit]))
        if len(lines) > args.limit:
            print("... truncated, raise --limit")
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
