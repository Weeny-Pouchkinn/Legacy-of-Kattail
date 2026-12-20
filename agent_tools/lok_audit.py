"""Literal cross-file checks. Heuristics are advisory, see lok.md."""
import re
from bisect import bisect_right
from collections import Counter
from pathlib import Path

from lok import ROOT, index, parse, scalar, source

EVENT = re.compile(r"[\w]+\.\d+$")
INSTALL = Path("C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV")
UNIQUE = ("event", "focus", "effect", "trigger", "decision", "character", "modifier")


def facts(text, rel):
    """Emit (fact, target, line), avoiding matches inside comments/quoted prose."""
    try:
        nodes = parse(text)
    except ValueError:
        return

    breaks = [m.start() for m in re.finditer("\n", text)]

    def visit(children, scope="", parent=""):
        for n in children:
            key = n.key
            block = n.children is not None
            value = "" if block else text[n.value_start:n.end].strip('"')
            found = []
            if key.endswith("_event") and not (not parent and rel.startswith("events/")):
                target = scalar(text, n.children, "id") if block else value
                if EVENT.fullmatch(target):
                    found.append(("call", target))
            if key in ("events", "random_events") and block:
                for a in n.children:
                    target = text[a.value_start:a.end].strip('"') if a.op else a.key
                    if EVENT.fullmatch(target):
                        found.append(("call", target))
            if key in ("picture", "icon") and value.startswith("GFX_") and "$" not in value:
                found.append(("sprite", value))
            if key in ("ruling_party", "set_cosmetic_tag", "set_capital") or parent == "set_popularities":
                if "$" in key + value:
                    found.append(("government parameter", key))
            if key.endswith("_flag") and key.startswith(("set_", "has_")):
                flag = scalar(text, n.children, "flag") if block else value
                if re.fullmatch(r"\w+", flag):
                    found.append(("flag read" if key.startswith("has") else "flag write",
                                  key.split("_")[1] + "." + flag))
            if block and key in ("check_variable", "set_variable", "set_temp_variable", "add_to_temp_variable", "add_to_variable",
                                 "subtract_from_variable", "multiply_variable", "divide_variable"):
                var = scalar(text, n.children, "var") or next((a.key for a in n.children
                                                              if a.key not in ("value", "compare")), "")
                if re.fullmatch(r"\w+", var):
                    found.append(("variable read" if key == "check_variable" else "variable write", var))
            if scope == "state" and key in ("set_politics", "add_political_power", "set_country_flag"):
                found.append(("country command in state", key))
            if scope == "country" and key in ("set_state_flag", "add_core_of", "set_state_category"):
                found.append(("state command in country", key))
            if found:
                line = bisect_right(breaks, n.start) + 1
                for kind, name in found:
                    yield kind, name, line
            if block:
                new_scope = ""
                if key in ("every_state", "every_owned_state", "random_owned_state", "every_controlled_state"):
                    new_scope = "state"
                elif key in ("every_country", "every_other_country", "create_dynamic_country", "owner", "controller"):
                    new_scope = "country"
                elif key in ("if", "else", "else_if", "hidden_effect", "limit"):
                    new_scope = scope
                yield from visit(n.children, new_scope, key)

    yield from visit(nodes)


def duplicates(db):
    for kind, name, count in db.execute(
            "SELECT kind,name,count(*) FROM hits WHERE kind NOT IN ('loc','ref','sprite') "
            "GROUP BY name,kind HAVING count(*)>1"):
        if kind in UNIQUE:
            yield kind, name, count


def audit(db, selected):
    events = dict(db.execute("SELECT name,path FROM hits WHERE kind='event'"))
    sprites = {row[0] for row in db.execute("SELECT name FROM hits WHERE kind='sprite'")}
    for path in (INSTALL / "interface").rglob("*.gfx"):
        sprites.update(re.findall(r'\bname\s*=\s*"?(\w+)', source(path)))
    used, writes, reads = set(), set(), []
    for (rel,) in db.execute("SELECT path FROM files WHERE path LIKE '%.txt' ORDER BY path"):
        for kind, name, line in facts(source(ROOT / rel), rel):
            if kind.endswith(" write"):
                writes.add((kind.split()[0], name))
            elif kind == "call":
                used.add(name)
                if name not in events and (not selected or rel in selected):
                    yield f"{rel}:{line} unresolved event {name}"
            elif not selected or rel in selected:
                if kind.endswith(" read"):
                    reads.append((kind.split()[0], name, rel, line))
                elif kind == "sprite":
                    if name not in sprites:
                        yield f"{rel}:{line} unresolved sprite {name}"
                else:
                    yield f"{rel}:{line} {kind} {name}"
    for name in sorted(events.keys() - used):
        if not selected or events[name] in selected:
            yield f"{events[name]} no literal caller for {name}"
    seen = set()
    for kind, name, rel, line in reads:
        if (kind, name) not in writes and (rel, kind, name) not in seen:
            seen.add((rel, kind, name))
            yield f"{rel}:{line} no literal {kind} write for {name}"
    for kind, name, count in duplicates(db):
        paths = {r[0] for r in db.execute("SELECT path FROM hits WHERE name=? AND kind=?", (name, kind))}
        if not selected or paths & selected:
            yield f"{count} definitions of {kind} {name}"


def check(files, head_bytes, report, verbose, deep):
    paths = {p.relative_to(ROOT).as_posix(): p for p in files
             if p.suffix == ".txt" and p.relative_to(ROOT).parts[0] in ("events", "common", "history")}
    if not paths and not deep:
        return
    db = index()
    for rel, path in paths.items():
        before = (head_bytes(path) or b"").decode("utf-8-sig", "surrogateescape")
        old = Counter((k, n) for k, n, _ in facts(before, rel))
        for kind, name, line in facts(source(path), rel):
            if kind != "call":
                continue
            if old[kind, name]:
                old[kind, name] -= 1
                continue
            if not db.execute("SELECT 1 FROM hits WHERE kind='event' AND name=?", (name,)).fetchone():
                if db.execute("SELECT 1 FROM hits WHERE kind='event' AND name GLOB ?",
                              (name.partition(".")[0] + ".*",)).fetchone():
                    report.add(path, "event", f"line {line} undefined {name}")
    if paths:
        from lok import definitions
        for kind, name, count in duplicates(db):
            for (rel,) in db.execute("SELECT DISTINCT path FROM hits WHERE kind=? AND name=?", (kind, name)):
                if rel not in paths:
                    continue
                before = (head_bytes(paths[rel]) or b"").decode("utf-8-sig", "surrogateescape")
                try:
                    prior = sum((k, n) == (kind, name) for k, n, _ in definitions(rel, before))
                except ValueError:
                    continue
                current = db.execute("SELECT count(*) FROM hits WHERE path=? AND kind=? AND name=?",
                                     (rel, kind, name)).fetchone()[0]
                if current > prior:
                    report.add(rel, "duplicate", f"{kind} {name} has {count} definitions")
    if deep:
        warnings = list(audit(db, set(paths)))
        for warning in warnings[:None if verbose else 15]:
            print("REVIEW " + warning)
        print(f"audit: {len(warnings)} advisory findings (-v lists all)")
    db.close()
