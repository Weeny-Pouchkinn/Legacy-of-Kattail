"""Localized state and victory-point names ("name lists": Katzen, Roqualian, Estalai, Basilisk, ...).

Sources of truth
  * names: paired state and VP files under localisation/english/geography/<folder>/.
    Auto rows follow defaults or patterns. Only differing names drive rename effects.
  * list settings: legacy_of_kattail_painter/painter_data/state_name_lists.json;
  * effects: common/scripted_effects/LOK_rename_state_effects.txt is generated from both. A state with
    at least one differing name in a list gets a branch in that list's effect, which shows exactly the
    list's names (missing ones reset to default); any other state is left alone. Definitions in the
    file that are not generated (e.g. create_petite_charles) are kept as they are.

Everything is staged as drafts on world.docs; Save writes it with backups.
"""
from __future__ import annotations

from file_layout import name_paths
import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path

from model import parse

HERE = Path(__file__).resolve().parent
REGISTRY = "legacy_of_kattail_painter/painter_data/state_name_lists.json"
LIST_DIR = "localisation/english/geography"
EFFECTS = "common/scripted_effects/LOK_rename_state_effects.txt"
CLEAR_EFFECT = "clear_state_rename_flags"
RESET_EFFECT = "reset_state_names"
LINE = re.compile(r'^\s*([^\s:#]+):(\d*)\s*"((?:\\.|[^"\\])*)"(.*)$')
NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
SUFFIX_RE = re.compile(r"^[A-Z][A-Z0-9_]*$")
PLACEHOLDER = re.compile(r"\{(id|hex3|hex4|name)(?::([A-Z][A-Z0-9_]*))?\}")


@dataclass
class NameList:
    id: str                     # = suffix
    label: str                  # shown in the painter, e.g. "Estalai"
    effect: str                 # rename effect, e.g. rename_state_kusnurk
    flag: str                   # state flag the effect sets, e.g. state_name_kusnurk
    vps: bool = True            # whether the list names victory points too
    state_pattern: str = ""     # e.g. "Sector #{hex3}"
    vp_pattern: str = ""        # e.g. "Torment Nexus #{hex4}"

    @property
    def suffix(self):
        return self.id

    @property
    def paths(self):
        return name_paths(self.id)

    @property
    def state_path(self):
        return self.paths[0]

    @property
    def vp_path(self):
        return self.paths[1]

    def state_key(self, sid):
        return f"STATE_{sid}_{self.id}"

    def vp_key(self, pid):
        return f"VICTORY_POINTS_{pid}_{self.id}"


@dataclass
class Entry:
    value: str                  # raw loc text (as between the quotes)
    version: str = "0"
    comment: str = ""           # trailing text after the closing quote, e.g. #AI-Generated Placeholder


@dataclass
class Row:
    """One name in the panel: the default plus a list's value."""
    key: str                    # the list's key (or the default key for the Default box)
    label: str                  # "State" / "VP 11535 · 10"
    default: str
    value: str = ""             # effective value ("" = same as default)
    pattern: str = ""           # what the pattern would give ("" if none)
    explicit: bool = False      # value is written by hand (not from the pattern)


def check_list(lst: NameList, others=()):
    if not SUFFIX_RE.match(lst.id):
        raise ValueError("Suffix: capital letters, digits and underscores, starting with a letter (e.g. KTZ)")
    for name, what in ((lst.effect, "Effect"), (lst.flag, "Flag")):
        if not NAME_RE.match(name):
            raise ValueError(f"{what} name: letters, digits and underscores only")
    if not lst.label.strip():
        raise ValueError("Give the list a name")
    for o in others:
        if o is lst:
            continue
        if o.id == lst.id:
            raise ValueError(f"Suffix {lst.id} is already used by {o.label}")
        if o.paths == lst.paths:
            raise ValueError(f"Folder already used by {o.label}")
        if o.effect == lst.effect or o.flag == lst.flag:
            raise ValueError(f"Effect or flag name already used by {o.label}")
    if lst.effect in (CLEAR_EFFECT, RESET_EFFECT):
        raise ValueError(f"{lst.effect} is reserved")
    for p in (lst.state_pattern, lst.vp_pattern):
        rest = PLACEHOLDER.sub("", p)
        if "{" in rest or "}" in rest:
            raise ValueError("Patterns may use {id}, {hex3}, {hex4}, {name} and {name:SUFFIX}")
        if '"' in p:
            raise ValueError("Patterns cannot contain double quotes")


def read_entries(text: str) -> tuple[dict[str, Entry], list[str]]:
    """Loc entries of a file (later duplicates win) and its non-entry, non-comment lines."""
    entries, other = {}, []
    for line in text.splitlines():
        m = LINE.match(line)
        if m:
            entries[m[1]] = Entry(m[3], m[2] or "0", m[4].strip())
    return entries, other


def pattern_value(pattern: str, ident: int, default: str, lookup) -> str:
    def sub(m):
        kind, suffix = m[1], m[2]
        if kind == "id":
            return str(ident)
        if kind == "hex3":
            return f"{ident:03X}"
        if kind == "hex4":
            return f"{ident:04X}"
        return lookup(suffix) if suffix else default
    return PLACEHOLDER.sub(sub, pattern)


class StateNames:
    """Reads and writes the name lists through world.docs (drafts)."""

    def __init__(self, world, characters, geography):
        self.world, self.characters, self.geography = world, characters, geography
        self.docs = world.docs

    # ------------------------------------------------------------ registry
    def lists(self) -> list[NameList]:
        text = self.docs.text(REGISTRY)
        if not text.strip():
            return []
        return [NameList(**d) for d in json.loads(text)["lists"]]

    def save_lists(self, lists: list[NameList]):
        for lst in lists:
            check_list(lst, lists)
        body = {"comment": "Name lists for the painter's Localized names (state_names_model.py). "
                           "Names live in " + LIST_DIR + "/<folder>/ (states and victory points); effects in " + EFFECTS + ".",
                "lists": [asdict(lst) for lst in lists]}
        self.docs.replace(REGISTRY, json.dumps(body, indent=1, ensure_ascii=False) + "\n")

    def get(self, list_id) -> NameList:
        return next(lst for lst in self.lists() if lst.id == list_id)

    # ------------------------------------------------------------ map facts
    def vps_by_state(self) -> dict[int, list[int]]:
        out = {}
        for pid, d in self.geography.victory_points().items():
            out.setdefault(int(d["state"]), []).append(int(pid))
        return {s: sorted(v) for s, v in out.items()}

    def raw_loc(self) -> dict[str, str]:
        return {k: rows[-1][2] for k, rows in self.characters.loc_records().items()}

    def state_default_key(self, sid) -> str:
        return self.world.states[sid].name

    def defaults(self, loc=None):
        """(state default by id, VP default by province) as raw loc text."""
        loc = loc if loc is not None else self.raw_loc()
        states = {sid: loc.get(s.name, s.name) for sid, s in self.world.states.items()}
        vps = {pid: loc.get(f"VICTORY_POINTS_{pid}", "") for pids in self.vps_by_state().values() for pid in pids}
        return states, vps

    def entries(self, lst: NameList) -> dict[str, Entry]:
        entries = {}
        for path, prefix in zip(lst.paths, ("STATE_", "VICTORY_POINTS_")):
            for key, entry in read_entries(self.docs.text(path))[0].items():
                if not re.fullmatch(prefix + r"\d+_" + lst.id, key):
                    raise ValueError(f"Unexpected key {key} in {path}")
                # A manual edit to the copied value must become an override.
                if entry.comment == ("# Auto: " + entry.value).rstrip():
                    continue
                if entry.comment.startswith("# Auto: "):
                    entry.comment = ""
                entries[key] = entry
        return entries

    # ------------------------------------------------------------ effective names
    def resolve(self, lst: NameList, entries=None, facts=None) -> dict[str, tuple[str, bool]]:
        """key -> (value, explicit) for every name the list gives (differing from the default)."""
        entries = self.entries(lst) if entries is None else entries
        loc = facts["loc"] if facts else self.raw_loc()
        states, vps = facts["defaults"] if facts else self.defaults(loc)
        by_state = facts["vps"] if facts else self.vps_by_state()

        def lookup_for(sid_default, key_of):
            def lookup(suffix):
                key = key_of(suffix)
                return loc.get(key, sid_default)
            return lookup
        out = {}
        for sid in sorted(self.world.states):
            default = states[sid]
            key = lst.state_key(sid)
            pat = (pattern_value(lst.state_pattern, sid, default, lookup_for(default, lambda s: f"STATE_{sid}_{s}"))
                   if lst.state_pattern else "")
            out_val = self._effective(entries.get(key), default, pat)
            if out_val:
                out[key] = out_val
            if not lst.vps:
                continue
            for pid in by_state.get(sid, []):
                vdefault = vps.get(pid, "")
                key = lst.vp_key(pid)
                pat = (pattern_value(lst.vp_pattern, pid, vdefault,
                                     lookup_for(vdefault, lambda s: f"VICTORY_POINTS_{pid}_{s}"))
                       if lst.vp_pattern else "")
                out_val = self._effective(entries.get(key), vdefault, pat)
                if out_val:
                    out[key] = out_val
        return out

    @staticmethod
    def _effective(entry, default, pat):
        if entry is not None and entry.value and entry.value != default and entry.value != pat:
            return entry.value, True
        if pat and pat != default:
            return pat, False
        return None

    def facts(self):
        loc = self.raw_loc()
        return {"loc": loc, "defaults": self.defaults(loc), "vps": self.vps_by_state()}

    # ------------------------------------------------------------ panel rows
    def rows(self, sid: int):
        """[("Default", rows), (list, rows) ...] for the state."""
        facts = self.facts()
        states, vps = facts["defaults"]
        pids = facts["vps"].get(sid, [])
        values = {pid: d["value"] for pid, d in self.geography.victory_points().items()}
        default_rows = [Row(self.state_default_key(sid), "State", states[sid], states[sid])]
        default_rows += [Row(f"VICTORY_POINTS_{pid}", f"VP {pid} · {values.get(pid, '')}", vps.get(pid, ""),
                             vps.get(pid, "")) for pid in pids]
        out = [("Default", default_rows)]
        for lst in self.lists():
            entries = self.entries(lst)
            resolved = self.resolve(lst, entries, facts)
            rows = [self._row(lst, lst.state_key(sid), "State", states[sid], resolved,
                              lst.state_pattern, sid, facts)]
            if lst.vps:
                rows += [self._row(lst, lst.vp_key(pid), f"VP {pid}", vps.get(pid, ""), resolved,
                                   lst.vp_pattern, pid, facts) for pid in pids]
            out.append((lst, rows))
        return out

    def _row(self, lst, key, label, default, resolved, pattern, ident, facts):
        pat = ""
        if pattern:
            prefix = "STATE_" if label == "State" else "VICTORY_POINTS_"
            pat = pattern_value(pattern, ident, default, lambda s: facts["loc"].get(f"{prefix}{ident}_{s}", default))
        value, explicit = resolved.get(key, ("", False))
        return Row(key, label, default, value, pat if pat != default else "", explicit)

    # ------------------------------------------------------------ editing
    def set_names(self, sid: int, changes: dict[str, dict[str, str]]):
        """changes: {"Default" or list id: {key: new text}}. "" (or the default / the pattern) means
        no name of its own. One undo step; loc files and effects re-rendered."""
        with self.docs.grouped():
            default = changes.get("Default", {})
            if default:
                from geography_model import STATE_LOC, VP_LOC
                for key, text in default.items():
                    if not text.strip():
                        raise ValueError("Default names cannot be empty")
                    if key.startswith("VICTORY_POINTS_"):
                        self.geography.set_loc(VP_LOC, key, text)
                    else:
                        self.geography.set_loc(STATE_LOC, key, text)
                if any(k.startswith("VICTORY_POINTS_") for k in default):
                    self.geography.organise_vp_localisation()
            overrides = {}
            for lst in self.lists():
                edits = changes.get(lst.id)
                if not edits:
                    continue
                entries = self.entries(lst)
                for key, text in edits.items():
                    text = text.strip()
                    if '"' in text.replace('\\"', ""):
                        raise ValueError('Use \\" for a double quote inside a name')
                    old = entries.get(key)
                    if not text:
                        entries.pop(key, None)
                    elif old is None or old.value != text:
                        entries[key] = Entry(text, old.version if old else "0")
                overrides[lst.id] = entries
            self.sync(overrides)

    # ------------------------------------------------------------ rendering
    def render_list(self, lst, entries, facts, resolved, *, points):
        """Keep complete files without making copied defaults explicit overrides."""
        states, vps = facts["defaults"]
        kind = "victory points" if points else "states"
        prefix = "VICTORY_POINTS_" if points else "STATE_"
        lines = ["l_english:", f"# {lst.id} - {lst.label} {kind}",
                 "# Auto rows follow the default or pattern. Edit in Painter > Localized names."]
        used = set()
        for sid in sorted(states):
            ids = facts["vps"].get(sid, []) if points else [sid]
            if not ids or (points and not lst.vps):
                continue
            lines.append(f" # {sid} - {states[sid]}")
            for ident in ids:
                key = lst.vp_key(ident) if points else lst.state_key(ident)
                used.add(key)
                default = vps[ident] if points else states[ident]
                value, explicit = resolved.get(key, (default, False))
                entry = entries.get(key)
                if entry and (explicit or entry.comment):
                    comment = " " + entry.comment if entry.comment else ""
                    lines.append(f' {key}:{entry.version} "{value}"{comment}')
                else:
                    lines.append(f' {key}:0 "{value}" # Auto: {value}'.rstrip())
        unused = [k for k in entries if k.startswith(prefix) and k not in used]
        if unused:
            lines.append("# Unused: preserved overrides outside the current map or disabled VP list")
            for key in sorted(unused, key=lambda k: int(k[len(prefix):].split("_")[0])):
                e = entries[key]
                lines.append(f' {key}:{e.version} "{e.value}"' + (" " + e.comment if e.comment else ""))
        return "\r\n".join(lines) + "\r\n"

    def render_effects(self, resolved_by_list: dict[str, dict], facts, lists, drop=()) -> str:
        nl = "\r\n"
        vps = facts["vps"]
        out = ["# State renaming scripted effects: GENERATED by the Legacy of Kattail painter",
               "# (State setup > Localized names) from " + LIST_DIR + "/<folder>/",
               "# and " + REGISTRY + ". Edit names there; hand edits to the generated effects",
               "# are overwritten. Definitions below them that the painter does not generate are kept.",
               "# A rename_* effect on a state with names in that list shows exactly those names (the",
               "# others reset to default) and sets the list's flag; on any other state it does nothing.",
               "",
               f"{CLEAR_EFFECT} = {{"]
        out += [f"\tclr_state_flag = {lst.flag}" for lst in lists]
        out.append("}")
        covered_all = set()
        branches = {}
        for lst in lists:
            resolved = resolved_by_list[lst.id]
            chain = []
            for sid in sorted(self.world.states):
                pids = vps.get(sid, []) if lst.vps else []
                if lst.state_key(sid) not in resolved and not any(lst.vp_key(p) in resolved for p in pids):
                    continue
                covered_all.add(sid)
                body = [f"\t\t{CLEAR_EFFECT} = yes", f"\t\tset_state_flag = {lst.flag}"]
                body.append(f"\t\tset_state_name = {lst.state_key(sid)}" if lst.state_key(sid) in resolved
                            else "\t\treset_state_name = yes")
                for p in pids:
                    if lst.vp_key(p) in resolved:    # the layout the painter's script formatter keeps
                        body += ["\t\tset_province_name = {", f"\t\t\tid = {p}", f"\t\t\tname = {lst.vp_key(p)}", "\t\t}"]
                    else:
                        body.append(f"\t\treset_province_name = {p}")
                chain.append((sid, body))
            branches[lst.id] = chain
        out += ["", f"{RESET_EFFECT} = {{", f"\t{CLEAR_EFFECT} = yes"]
        out += self._chain(((sid, ["\t\treset_state_name = yes"] + [f"\t\treset_province_name = {p}"
                                                                     for p in vps.get(sid, [])])
                            for sid in sorted(covered_all)))
        out.append("}")
        for lst in lists:
            out += ["", f"# {lst.label} ({lst.id})", f"{lst.effect} = {{"]
            out += self._chain(branches[lst.id])
            out.append("}")
        kept = self._kept_definitions(lists, drop)
        if kept:
            out += [""] + kept
        return nl.join(out) + nl

    @staticmethod
    def _chain(branches):
        out = []
        for i, (sid, body) in enumerate(branches):
            out.append("\tif = {" if i == 0 else "\telse_if = {")
            out.append(f"\t\tlimit = {{ state = {sid} }}")
            out += body
            out.append("\t}")
        return out

    def _kept_definitions(self, lists, drop=()) -> list[str]:
        """Top-level definitions of the effects file the painter does not generate, verbatim."""
        text = self.docs.text(EFFECTS)
        if not text.strip():
            return []
        generated = {CLEAR_EFFECT, RESET_EFFECT} | {lst.effect for lst in lists} | set(drop)
        out = []
        for n in parse(text):
            if n.key in generated:
                continue
            start = n.start
            # keep comment lines directly above the definition
            ls = text.rfind("\n", 0, start) + 1
            while ls > 0:
                prev = text.rfind("\n", 0, ls - 1) + 1
                if text[prev:ls].strip().startswith("#"):
                    ls = prev
                else:
                    break
            out += text[ls:n.end].replace("\r\n", "\n").split("\n")
        return out

    # ------------------------------------------------------------ sync
    def sync(self, overrides: dict[str, dict[str, Entry]] | None = None, drop=()) -> list[str]:
        """Re-render every list file and the effects; stage the ones that changed. overrides:
        entries to use instead of a list's file (edits not yet written); drop: effect names of
        removed/renamed lists, not to be kept. Returns changed paths."""
        lists = self.lists()
        if not lists and not drop:
            return []
        facts = self.facts()
        overrides = overrides or {}
        changed = []
        resolved = {}
        with self.docs.grouped():
            for lst in lists:
                entries = overrides.get(lst.id, self.entries(lst))
                resolved[lst.id] = self.resolve(lst, entries, facts)
                for path in lst.paths:
                    text = self.render_list(lst, entries, facts, resolved[lst.id], points=path == lst.vp_path)
                    if text.replace("\r\n", "\n") != self.docs.text(path).replace("\r\n", "\n"):
                        self.docs.replace(path, text)
                        changed.append(path)
            effects = self.render_effects(resolved, facts, lists, drop)
            if effects.replace("\r\n", "\n") != self.docs.text(EFFECTS).replace("\r\n", "\n"):
                self.docs.replace(EFFECTS, effects)
                changed.append(EFFECTS)
        return changed

    def references(self, effect: str) -> list[str]:
        """Script files (outside the effects file) that call an effect."""
        pat = re.compile(rf"\b{re.escape(effect)}\s*=")
        out = []
        for folder in ("common", "events", "history"):
            for p in sorted((self.world.root / folder).rglob("*.txt")):
                rel = p.relative_to(self.world.root).as_posix()
                if rel == EFFECTS:
                    continue
                if pat.search(self.docs.text(rel)):
                    out.append(rel)
        return out

    def add_list(self, lst: NameList):
        lists = self.lists()
        check_list(lst, lists + [lst])
        with self.docs.grouped():
            self.save_lists(lists + [lst])
            self.sync()

    def update_list(self, list_id: str, new: NameList):
        lists = self.lists()
        idx = next(i for i, lst in enumerate(lists) if lst.id == list_id)
        if new.id != list_id:
            raise ValueError("The suffix of an existing list cannot change (its loc keys use it)")
        old = lists[idx]
        lists[idx] = new
        with self.docs.grouped():
            self.save_lists(lists)
            self.sync(drop=[old.effect] if old.effect != new.effect else [])

    def move_list(self, list_id: str, offset: int):
        lists = self.lists()
        i = next(i for i, lst in enumerate(lists) if lst.id == list_id)
        j = max(0, min(len(lists) - 1, i + offset))
        lists.insert(j, lists.pop(i))
        with self.docs.grouped():
            self.save_lists(lists)
            self.sync()

    def delete_list(self, list_id: str):
        lists = self.lists()
        lst = next(x for x in lists if x.id == list_id)
        with self.docs.grouped():
            self.save_lists([x for x in lists if x.id != list_id])
            for path in lst.paths:
                self.docs.stage_bytes(path, None)
            self.sync(drop=[lst.effect])
