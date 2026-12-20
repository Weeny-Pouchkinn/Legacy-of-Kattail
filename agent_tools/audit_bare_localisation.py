"""Read-only English raw-key audit; write evidence only with --output-dir.

This is a candidate finder, not an engine validator. Installed/reference vanilla
keys are fallbacks, hidden references and optional descriptions are separate,
and parameter substitutions still require manual review.
"""
from __future__ import annotations

import argparse
from bisect import bisect_right
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "legacy_of_kattail_painter/painter_data"))
from model import parse, scalar  # noqa: E402

LOC = re.compile(r'^\s*([^\s:#]+):\d*\s*"(.*)"\s*(?:#.*)?$')
KEY = re.compile(r"^[A-Za-z_][A-Za-z0-9_.-]*$")
FIELDS = {
    "custom_effect_tooltip", "custom_cost_text", "custom_override_tooltip",
    "custom_modifier_tooltip", "custom_tooltip", "tooltip", "pdx_tooltip",
    "localization_key", "localisation_key",
}
EVENTS = {"country_event", "news_event", "state_event", "unit_leader_event"}


def index_localisation(directory: Path):
    entries = defaultdict(list)
    issues = []
    hashes = {}
    for path in sorted(directory.rglob("*.yml")):
        if not path.name.endswith("_l_english.yml"):
            continue
        data = path.read_bytes()
        hashes[str(path)] = hashlib.sha256(data).hexdigest()
        try:
            source = data.decode("utf-8-sig")
        except UnicodeDecodeError as error:
            issues.append((str(path), 0, "invalid_utf8", str(error)))
            continue
        if not data.startswith(b"\xef\xbb\xbf"):
            issues.append((str(path), 1, "missing_bom", ""))
        header = next((s.strip() for s in source.splitlines()
                       if s.strip() and not s.lstrip().startswith("#")), "")
        if header != "l_english:":
            issues.append((str(path), 1, "invalid_header", header))
        for line, text in enumerate(source.splitlines(), 1):
            if not text.strip() or text.lstrip().startswith(("#", "l_english:")):
                continue
            match = LOC.match(text)
            if match:
                entries[match[1]].append({"file": str(path), "line": line, "value": match[2]})
            else:
                issues.append((str(path), line, "unparsed_line", text))
    return entries, issues, hashes


def audit(root: Path, game: Path | None):
    mod, issues, hashes = index_localisation(root / "localisation")
    reference, _, _ = index_localisation(
        root / "agent_configuration/references/vanilla_folders/vanilla_localisation")
    installed, _, _ = index_localisation(game / "localisation") if game else ({}, [], {})
    fallbacks = set(reference) | set(installed)
    refs = []
    parse_errors = []
    files = 0
    scripted_names = set()

    def add(key, kind, path, line, context="", hidden=False, literal_ok=False):
        if not key or not KEY.fullmatch(key) or key.lower() in {
                "yes", "no", "root", "from", "prev", "this", "none"}:
            return
        if literal_ok and "_" not in key and "." not in key:
            return
        refs.append({"key": key, "kind": kind, "file": path.relative_to(root).as_posix(),
                     "line": line, "context": context, "hidden": hidden})

    roots = ("common", "events", "history", "interface", "map/strategicregions")
    for folder in roots:
        for path in sorted((root / folder).rglob("*")):
            if path.suffix not in {".txt", ".gui"}:
                continue
            data = path.read_bytes()
            rel = path.relative_to(root).as_posix()
            hashes[rel] = hashlib.sha256(data).hexdigest()
            try:
                source = data.decode("utf-8-sig")
            except UnicodeDecodeError:
                source = data.decode("cp1252")
            files += 1
            try:
                nodes = parse(source)
            except ValueError as error:
                parse_errors.append({"file": rel, "error": str(error)})
                continue
            newlines = [-1] + [m.start() for m in re.finditer("\n", source)]

            def line(node):
                return bisect_right(newlines, node.start)

            def value(node):
                return source[node.value_start:node.end].strip().strip('"')

            def expect(node, key, kind, hidden=False):
                add(key, kind, path, line(node), node.key, hidden)

            def visit(children, parents=(), inherited_hidden=False, loc_function=""):
                for node in children:
                    chain = parents + (node.key,)
                    hidden = inherited_hidden or node.key in {"hidden_effect", "hidden_ideas"}
                    if node.children is not None:
                        if node.key in EVENTS:
                            hidden |= scalar(source, node.children, "hidden") == "yes"
                        if rel.startswith("common/national_focus/") and node.key in {"focus", "shared_focus", "joint_focus"}:
                            ident = scalar(source, node.children, "id")
                            label = scalar(source, node.children, "text", ident)
                            expect(node, label, "focus_name", hidden)
                            expect(node, label + "_desc", "optional_focus_desc", hidden)
                        if rel.startswith("common/ideologies/") and (
                                parents == ("ideologies",) or
                                len(parents) == 3 and parents[-1] == "types"):
                            expect(node, node.key, "ideology_name", hidden)
                            expect(node, node.key + "_desc", "optional_ideology_desc", hidden)
                        if rel.startswith("common/decisions/"):
                            category = rel.startswith("common/decisions/categories/")
                            depth = 0 if category else 1
                            if len(parents) == depth and not node.key.startswith("@"):
                                label = scalar(source, node.children, "name", node.key)
                                expect(node, label, "category_name" if category else "decision_name", hidden)
                                expect(node, label + "_desc", "optional_decision_desc", hidden)
                        patterns = {
                            "common/ideas/": (2, "idea_name"),
                            "common/dynamic_modifiers/": (0, "dynamic_modifier_name"),
                            "common/opinion_modifiers/": (1, "opinion_modifier_name"),
                            "common/technologies/": (1, "technology_name"),
                            "common/technology_sharing/": (0, "technology_sharing_name"),
                            "common/country_leader/": (1, "trait_name"),
                            "common/unit_leader/": (1, "trait_name"),
                            "common/occupation_laws/": (0, "occupation_law_name"),
                            "common/abilities/": (1, "ability_name"),
                            "common/modifier_definitions/": (0, "modifier_label"),
                            "common/special_projects/projects/": (0, "project_name"),
                            "common/units/equipment/": (1, "equipment_name"),
                            "common/units/": (1, "unit_name"),
                        }
                        for prefix, (depth, kind) in patterns.items():
                            if rel.startswith(prefix):
                                schema_ok = True
                                if kind == "equipment_name":
                                    schema_ok = parents == ("equipments",)
                                elif kind == "unit_name":
                                    schema_ok = parents == ("sub_units",)
                                elif kind == "technology_name":
                                    schema_ok = parents == ("technologies",)
                                elif kind == "trait_name":
                                    schema_ok = parents in {("leader_traits",), ("traits",)}
                                if len(parents) == depth and schema_ok and not node.key.startswith("@"):
                                    label = scalar(source, node.children, "name", node.key)
                                    if kind == "dynamic_modifier_name" and scalar(source, node.children, "hidden") == "yes":
                                        hidden = True
                                    expect(node, label, kind, hidden)
                                break
                        if rel.startswith("common/scripted_localisation/") and node.key == "defined_text":
                            loc_function = scalar(source, node.children, "name")
                            scripted_names.add(loc_function)
                        visit(node.children, chain, hidden, loc_function)
                        continue
                    field = node.key
                    token = value(node)
                    kind = ""
                    literal_ok = False
                    if field in FIELDS:
                        kind = "explicit_" + field
                    elif rel.startswith("interface/") and field in {"text", "buttonText", "tooltipText"}:
                        kind = "gui_text"
                    elif rel.startswith("events/") and field in {"title", "desc", "text", "name"}:
                        # name outside option is often a literal person, ship or variant.
                        if field != "name" or (parents and parents[-1] == "option"):
                            kind = "event_" + field
                        literal_ok = True
                    elif rel.startswith("common/scripted_guis/") and field == "text":
                        kind = "scripted_gui_text"
                    elif field == "name" and parents and parents[-1] in {
                            "custom_desc", "add_named_threat", "add_research_bonus", "add_tech_bonus"}:
                        kind = "effect_label"
                        literal_ok = True
                    elif rel.startswith("common/characters/") and field == "name":
                        kind = "character_name"
                        literal_ok = True
                    elif rel.startswith("common/game_rules/") and field in {"text", "desc", "group"}:
                        kind = "game_rule_text"
                    elif rel.startswith("common/game_rules/") and field == "name" and len(parents) == 1:
                        kind = "game_rule_name"
                    elif rel.startswith(("history/states/", "map/strategicregions/")) and field == "name":
                        kind = "map_label"
                        literal_ok = True
                    elif rel.startswith("common/modifier_definitions/") and field == "localization":
                        kind = "modifier_label"
                    elif rel.startswith(("common/bop/", "common/operations/", "common/bookmarks/")) and field in {"name", "desc", "text"}:
                        kind = "database_text"
                        literal_ok = True
                    elif rel.startswith("common/special_projects/") and field in {"name", "desc", "title", "text"}:
                        kind = "project_text"
                        literal_ok = True
                    if kind:
                        context = loc_function or "/".join(parents[-4:])
                        add(token, kind, path, line(node), context, hidden, literal_ok)
            visit(nodes)

    used = {r["key"] for r in refs}
    for key, entries in mod.items():
        for entry in entries:
            path = Path(entry["file"])
            for match in re.finditer(r"\$([A-Za-z_][A-Za-z0-9_.-]*)(?:\|[^$]*)?\$", entry["value"]):
                add(match[1], "substitution_review", path, entry["line"], key)
            if entry["value"] == key and ("_" in key or "." in key):
                refs.append({"key": key, "kind": "identity_value", "file": path.relative_to(root).as_posix(),
                             "line": entry["line"], "context": "referenced" if key in used else "usage_unproven", "hidden": False})

    result = []
    for ref in refs:
        key, kind = ref["key"], ref["kind"]
        if kind == "identity_value":
            status = "identity_value_review"
        elif key in mod:
            continue
        elif key in fallbacks:
            status = "vanilla_fallback" if key in installed else "reference_only_fallback"
        elif kind.startswith("optional_"):
            status = "optional_description"
        elif ref["hidden"]:
            status = "hidden_reference"
        elif kind == "substitution_review":
            status = "substitution_review"
        elif "debug" in ref["file"].lower() or "debug" in key.lower() or ref["context"] in {"debug_decisions", "category_test_decisions"}:
            status = "debug_review"
        elif kind == "gui_text":
            status = "gui_template_review"
        elif kind == "explicit_localization_key" and (key.startswith("GFX_") or key == "_dead"):
            status = "scripted_data_review"
        elif kind == "explicit_localization_key" and key.startswith("var_"):
            status = "generated_branch_review"
        elif kind == "explicit_localization_key" and "_" not in key and "." not in key:
            status = "literal_review"
        else:
            status = "missing_candidate"
        result.append(dict(status=status, **ref))
    result.sort(key=lambda r: (r["status"], r["kind"], r["key"], r["file"], r["line"]))
    summary = {
        "script_files_scanned": files, "mod_keys": len(mod),
        "reference_vanilla_keys": len(reference), "installed_vanilla_keys": len(installed),
        "references_checked": len(refs), "parse_errors": parse_errors,
        "counts_by_status": dict(Counter(r["status"] for r in result)),
        "unique_keys_by_status": {s: len({r["key"] for r in result if r["status"] == s})
                                  for s in sorted({r["status"] for r in result})},
        "missing_by_kind": dict(Counter(r["kind"] for r in result if r["status"] == "missing_candidate")),
        "localisation_issues": issues,
        "duplicate_summary": {
            "keys_with_multiple_definitions": sum(len(v) > 1 for v in mod.values()),
            "keys_including_replace": sum(len(v) > 1 and any("/replace/" in e["file"].replace("\\", "/") for e in v)
                                          for v in mod.values()),
            "keys_repeated_in_same_file": sum(len({e["file"] for e in v}) < len(v) for v in mod.values()),
        },
        "scripted_localisation_functions": sorted(scripted_names),
        "baseline": {
            "game": str(game) if game else None,
            "launcher": json.loads((game / "launcher-settings.json").read_text(encoding="utf-8-sig")).get("rawVersion")
                       if game and (game / "launcher-settings.json").exists() else None,
            "limitations": "Vanilla fallback is key presence only; version, DLC activation and load order are not engine-validated.",
        },
        "input_sha256": hashes,
    }
    return result, summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--game", type=Path)
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    if not (root / "descriptor.mod").is_file():
        parser.error("--root must be a mod checkout containing descriptor.mod")
    if args.game and not (args.game / "localisation").is_dir():
        parser.error("--game must contain a localisation directory")
    rows, summary = audit(root, args.game)
    if args.output_dir:
        args.output_dir.mkdir(parents=True, exist_ok=True)
        with (args.output_dir / "candidates.csv").open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=["status", "key", "kind", "file", "line", "context", "hidden"])
            writer.writeheader()
            writer.writerows(rows)
        (args.output_dir / "evidence.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k not in {
        "input_sha256", "scripted_localisation_functions", "localisation_issues"}}, indent=2))
    print("Localisation format issues:", len(summary["localisation_issues"]))


if __name__ == "__main__":
    main()
