"""One-command static check of working-tree changes; prints only problems.

    python agent_tools/check.py                    # every file changed vs HEAD, untracked included
    python agent_tools/check.py FILE ...           # only these files
    python agent_tools/check.py --validators all   # also run every agent_tools/validate_*.py
    python agent_tools/check.py --audit            # include advisory cross-file analysis
    python agent_tools/check.py -v                 # list pre-existing problems too

Checks, each on the files it applies to:
- git diff --check (whitespace, conflict markers); conflict markers in untracked files
- script (.txt .gfx .gui under common/ events/ history/ interface/ map/ gfx/):
  brace balance, <= / >=, encoding and line endings (new files: UTF-8 no BOM, CRLF)
- loc (localisation/**/*.yml): BOM, l_<lang>: first line, CRLF, duplicate keys in the
  file and across English files
- loc keys referenced by changed script: focus name/desc, decision name, event
  title/desc/option, custom_effect_tooltip, custom_trigger_tooltip
- the custom tooltip newline rule (fix_custom_tooltip_newlines.py --check)
- Python: compile
- validators that name a changed file or the country it belongs to;
  map/ changes run validate_map.py

Where HEAD has the file, a problem it already had is "pre-existing" and does not fail
the run. Validator failures are not compared with HEAD. Exit 1 on any new problem.
Game files are read-only. Literal lookups refresh agent_tools/cache/.
"""
from __future__ import annotations

import argparse
import py_compile
import re
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "agent_tools"))
import country_overview as co  # noqa: E402
from model import parse  # noqa: E402  (painter parser, path set by country_overview)

SCRIPT_DIRS = ("common", "events", "history", "interface", "map", "gfx")
SCRIPT_SUFFIXES = (".txt", ".gfx", ".gui")
BINARY_SUFFIXES = (".dds", ".tga", ".png", ".jpg", ".bmp", ".mesh", ".anim", ".ogg", ".wav", ".pyc", ".psd")
LOC_KEY = re.compile(r'^[ \t]*([\w.\-]+):\d*[ \t]*"', re.M)
VALIDATOR_TIMEOUT = 600


def git(*args, binary=False):
    out = subprocess.run(["git", *args], cwd=ROOT, capture_output=True)
    return out.stdout if binary else out.stdout.decode("utf-8", "replace")


def changed_files():
    entries = git("status", "--porcelain=v1", "-z", "-uall").split("\0")
    files, tracked, skip = [], set(), False
    for e in entries:
        if skip or not e:
            skip = False
            continue
        status, path = e[:2], e[3:]
        if "R" in status or "C" in status:
            skip = True  # next entry is the old name
        p = ROOT / path
        if path.startswith("agent_configuration/references/"):
            continue
        if "D" in status or not p.is_file():
            continue
        files.append(p)
        if status != "??":
            tracked.add(p)
    return files, tracked


def head_bytes(path):
    """The HEAD copy as a checkout would write it (core.autocrlf converts line endings)."""
    rel = path.relative_to(ROOT).as_posix()
    out = subprocess.run(["git", "cat-file", "--filters", f"HEAD:{rel}"], cwd=ROOT, capture_output=True)
    return out.stdout if out.returncode == 0 else None


def decode(data):
    try:
        return data.decode("utf-8-sig"), True
    except UnicodeDecodeError:
        return data.decode("cp1252", "replace"), False


def endings(data):
    crlf = data.count(b"\r\n")
    lf = data.count(b"\n") - crlf
    return "CRLF" if crlf and not lf else "LF" if lf and not crlf else "mixed" if crlf else "none"


def code_lines(text):
    """Yield (line number, line with strings and comments removed)."""
    for no, line in enumerate(text.splitlines(), 1):
        out, in_str = [], False
        for ch in line:
            if ch == '"':
                in_str = not in_str
            elif ch == "#" and not in_str:
                break
            elif not in_str:
                out.append(ch)
        yield no, "".join(out)


def brace_problem(text):
    stack, negative = [], None
    for no, line in code_lines(text):
        for ch in line:
            if ch == "{":
                stack.append(no)
            elif ch == "}":
                if stack:
                    stack.pop()
                elif negative is None:
                    negative = no
    if negative:
        return f"extra '}}' at line {negative}"
    if stack:
        return f"{len(stack)} unclosed '{{' (outermost opened at line {stack[0]})"
    return None


def invalid_effects(text):
    return [no for no, line in code_lines(text)
            if re.search(r"\bwhile\s*=\s*\{|\bset_capital\s*=\s*\d", line)]


def comparisons(text):
    return [no for no, line in code_lines(text) if re.search(r"<=|>=", line)]


def loc_keys(text):
    keys = defaultdict(list)
    for m in LOC_KEY.finditer(text):
        keys[m.group(1)].append(text.count("\n", 0, m.start()) + 1)
    return keys


class Report:
    def __init__(self):
        self.new, self.old = [], []

    def add(self, path, check, message, old=False):
        rel = path.relative_to(ROOT).as_posix() if isinstance(path, Path) else path
        (self.old if old else self.new).append(f"{check}: {rel}: {message}")


def check_encoding(path, data, head, report, want_bom):
    style, (_, utf8) = endings(data), decode(data)
    bom = data.startswith(b"\xef\xbb\xbf")
    if head is None:
        if style in ("LF", "mixed"):
            report.add(path, "line endings", f"{style}, expected CRLF")
        if bom and not want_bom:  # a missing loc BOM is reported by check_loc
            report.add(path, "encoding", "has a UTF-8 BOM, expected none")
        if not utf8:
            report.add(path, "encoding", "not valid UTF-8")
        return
    hstyle, (_, hutf8) = endings(head), decode(head)
    hbom = head.startswith(b"\xef\xbb\xbf")
    if style != hstyle and not (hstyle == "mixed" and style == "CRLF"):
        report.add(path, "line endings", f"{hstyle} at HEAD, now {style}")
    if bom != hbom:
        report.add(path, "encoding", "BOM " + ("added" if bom else "removed"))
    if utf8 != hutf8:
        report.add(path, "encoding", "UTF-8 at HEAD, now not" if hutf8 else "now UTF-8, was not")


def check_script(path, data, head, report):
    text, _ = decode(data)
    htext = decode(head)[0] if head is not None else None
    problem = brace_problem(text)
    if problem:
        report.add(path, "braces", problem, old=htext is not None and brace_problem(htext) is not None)
    lines = comparisons(text)
    if lines:
        old = htext is not None and len(comparisons(htext)) >= len(lines)
        report.add(path, "<= / >=", "lines " + ", ".join(map(str, lines[:8])), old=old)
    lines = invalid_effects(text)
    if lines:
        old = htext is not None and len(invalid_effects(htext)) >= len(lines)
        report.add(path, "invalid effect syntax", "lines " + ", ".join(map(str, lines[:8])) +
                   " (use while_loop_effect, set_capital = { state = ID })", old=old)
    check_encoding(path, data, head, report, want_bom=False)


def english_loc_index(skip):
    index = defaultdict(list)
    for p in (ROOT / "localisation/english").rglob("*.yml"):
        if p in skip:
            continue
        for key in loc_keys(decode(p.read_bytes())[0]):
            index[key].append(p)
    return index


def check_loc(path, data, head, report, index):
    text, _ = decode(data)
    if not data.startswith(b"\xef\xbb\xbf"):
        report.add(path, "loc BOM", "missing", old=head is not None and not head.startswith(b"\xef\xbb\xbf"))
    first = text.splitlines()[0] if text else ""
    if not re.match(r"l_\w+:\s*$", first):
        report.add(path, "loc first line", repr(first[:40]))
    check_encoding(path, data, head, report, want_bom=True)
    keys = loc_keys(text)
    hkeys = loc_keys(decode(head)[0]) if head is not None else {}
    for key, lines in keys.items():
        if len(lines) > 1:
            report.add(path, "duplicate loc key", f"{key} (lines {', '.join(map(str, lines))})",
                       old=len(hkeys.get(key, [])) > 1)
    if "english" in path.parts and "replace" not in path.parts:
        for key in keys:
            others = [p for p in index.get(key, []) if "replace" not in p.parts]
            if others:
                where = others[0].relative_to(ROOT).as_posix()
                report.add(path, "loc key also defined elsewhere", f"{key} (also {where})", old=key in hkeys)


REF_PATTERNS = {
    "events": re.compile(r"\b(?:title|desc|name|text)\s*=\s*([\w.\-]+)"),
    "common": re.compile(r"\b(?:custom_effect_tooltip|tooltip)\s*=\s*([\w.\-]+)"),
}


def referenced_keys(path, text):
    """Loc keys the file needs: (key, line)."""
    rel = path.relative_to(ROOT).as_posix()
    refs = set()
    folder = "events" if rel.startswith("events/") else "common" if rel.startswith("common/") else None
    if folder:
        for no, line in code_lines(text):
            for m in REF_PATTERNS[folder].finditer(line):
                if not m.group(1).replace(".", "").isdigit() and m.group(1) not in ("yes", "no"):
                    refs.add((m.group(1), no))
            if folder == "events":
                for m in REF_PATTERNS["common"].finditer(line):
                    refs.add((m.group(1), no))
    try:  # an unbalanced file cannot be parsed; the brace check reports it
        if rel.startswith("common/national_focus/"):
            for fid in co.read_focuses(path):
                refs.add((fid, 0))
                refs.add((fid + "_desc", 0))
        if rel.startswith("common/decisions/") and "/categories/" not in rel:
            for cat in parse(text):
                for d in cat.children or ():
                    if d.children is not None:
                        refs.add((d.key, text.count("\n", 0, d.start) + 1))
    except ValueError:
        pass
    return refs


def check_refs(path, data, head, report, defined):
    text, _ = decode(data)
    refs = referenced_keys(path, text)
    hrefs = {k for k, _ in referenced_keys(path, decode(head)[0])} if head is not None else set()
    missing = sorted({(k, no) for k, no in refs if k not in defined}, key=lambda r: r[1])
    for key, no in missing:
        report.add(path, "loc key missing", key + (f" (line {no})" if no else ""), old=key in hrefs)


def tag_of(path):
    """Country tags a changed game file belongs to, via tree ownership and content prefixes."""
    if path.relative_to(ROOT).parts[0] not in SCRIPT_DIRS + ("localisation",):
        return set()
    tags = {t for t, files in co.tree_owners().items() if path in files}
    m = re.match(r"(?:lok_)?([A-Z]{3,})(?=[_ \-.]|$)", path.name)
    if m:
        tags |= {t for t, prefixes in prefix_map().items() if m.group(1) in prefixes}
    return tags


_prefix_cache = {}


def prefix_map():
    if not _prefix_cache:
        for tag in co.all_tags():
            focuses = {}
            for p in co.tree_files(tag):
                try:
                    focuses.update(co.read_focuses(p))
                except ValueError:
                    pass  # unbalanced tree; the brace check reports it
            _prefix_cache[tag] = co.content_prefixes(tag, focuses)
    return _prefix_cache


def pick_validators(files, everything):
    all_vals = sorted((ROOT / "agent_tools").glob("validate_*.py"))
    if everything:
        return {v: "all" for v in all_vals}
    picks = {}
    sources = {v: v.read_text(encoding="utf-8", errors="replace") for v in all_vals}
    for f in files:
        rel = f.relative_to(ROOT).as_posix()
        if rel.startswith("agent_tools/validate_"):
            picks.setdefault(f, "changed")
        if rel.startswith(('localisation/english/', 'common/characters/', 'interface/')) or rel.endswith(('file_layout.py', 'file_layout.json')):
            picks.setdefault(ROOT / 'agent_tools/validate_file_layout.py', 'content layout')
        if rel.startswith("common/units/") and rel.endswith(".txt") or rel.startswith("interface/") and rel.endswith(".gfx"):
            picks.setdefault(ROOT / "agent_tools/validate_unit_icons.py", "unit icons")
        if rel.startswith("map/"):
            picks.setdefault(ROOT / "agent_tools/validate_map.py", "map change")
        for v, src in sources.items():
            if rel in src or rel.split("/", 1)[-1] in src:
                picks.setdefault(v, rel)
        for tag in tag_of(f):
            for name in co.validators(tag, prefix_map()[tag]):
                picks.setdefault(ROOT / "agent_tools" / name, tag)
    return picks


def run_validators(picks, report):
    lines = []
    for v, why in sorted(picks.items()):
        try:
            out = subprocess.run([sys.executable, str(v)], cwd=ROOT, capture_output=True,
                                 text=True, errors="replace", timeout=VALIDATOR_TIMEOUT)
            ok, tail = out.returncode == 0, (out.stdout + out.stderr).strip().splitlines()[-3:]
        except subprocess.TimeoutExpired:
            ok, tail = False, [f"timed out after {VALIDATOR_TIMEOUT}s"]
        lines.append(f"{v.name} {'ok' if ok else 'FAIL'} ({why})")
        if not ok:
            report.add(f"agent_tools/{v.name}", "validator", " | ".join(t.strip() for t in tail))
    return lines


def check_root_layout(report):
    for path in ROOT.iterdir():
        if path.name == "CREDITS.txt":  # Public attribution distributed with the mod.
            continue
        if path.is_file() and path.suffix.lower() in {
            ".py", ".pyc", ".ps1", ".bat", ".cmd", ".sh", ".log", ".csv",
            ".zip", ".tsv", ".sql", ".xlsx", ".txt", ".json", ".sqlite", ".tmp", ".ipynb",
        }:
            report.add(path, "root layout", "move development files into agent_tools or agent_configuration")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("files", nargs="*", help="files to check (default: all changes vs HEAD)")
    parser.add_argument("--validators", choices=("auto", "all", "none"), default="auto")
    parser.add_argument("-v", "--verbose", action="store_true", help="list pre-existing problems too")
    parser.add_argument("--audit", action="store_true", help="review literal references and scope hints (see lok.md)")
    args = parser.parse_args()

    if args.files:
        files = [Path(f).resolve() for f in args.files]
        tracked = {p for p in files if head_bytes(p) is not None}
    else:
        files, tracked = changed_files()
    files = [p for p in files if p.is_file() and p.suffix.lower() not in BINARY_SUFFIXES]
    report = Report()
    check_root_layout(report)

    import generate_credits
    if set(files).intersection({generate_credits.SOURCE, generate_credits.GUI, generate_credits.LOC,
                                generate_credits.SCRIPT, Path(generate_credits.__file__)}):
        try:
            for path in generate_credits.stale():
                report.add(path, "credits", "run python agent_tools/generate_credits.py")
        except (ValueError, OSError) as exc:
            report.add("CREDITS.txt", "credits", str(exc))

    if tracked:
        out = git("-c", "core.whitespace=cr-at-eol", "diff", "--check", "HEAD", "--", *[p.relative_to(ROOT).as_posix() for p in tracked])
        for line in out.splitlines():
            if not line.startswith(("+", "-")) and line.strip():
                report.add(line.split(":", 1)[0], "git diff --check", line.split(":", 1)[-1].strip())

    loc_files = [p for p in files if p.suffix == ".yml" and p.relative_to(ROOT).parts[0] == "localisation"]
    index = english_loc_index(skip=set(loc_files)) if loc_files else None
    defined = None
    counts = defaultdict(int)
    for p in files:
        rel = p.relative_to(ROOT)
        data = p.read_bytes()
        if b"\0" in data[:8192]:
            continue
        head = head_bytes(p) if p in tracked else None
        if p not in tracked and re.search(rb"^(<<<<<<<|>>>>>>>) ", data, re.M):
            report.add(p, "conflict markers", "found")
        if p in loc_files:
            counts["loc"] += 1
            check_loc(p, data, head, report, index)
        elif p.suffix in SCRIPT_SUFFIXES and rel.parts[0] in SCRIPT_DIRS:
            counts["script"] += 1
            check_script(p, data, head, report)
            if rel.parts[0] in ("common", "events"):
                if defined is None:
                    defined = set(english_loc_index(skip=set()))
                check_refs(p, data, head, report, defined)
        elif p.suffix == ".py":
            counts["python"] += 1
            try:
                with tempfile.TemporaryDirectory() as tmp:
                    py_compile.compile(str(p), cfile=str(Path(tmp) / "x.pyc"), doraise=True)
            except py_compile.PyCompileError as e:
                report.add(p, "python compile", str(e).strip().splitlines()[-1])
        else:
            counts["other"] += 1

    if counts["loc"] or counts["script"]:
        out = subprocess.run([sys.executable, str(ROOT / "agent_tools/fix_custom_tooltip_newlines.py"), "--check"],
                             cwd=ROOT, capture_output=True, text=True, errors="replace")
        if out.returncode:
            report.add("localisation", "custom tooltip newlines",
                       "run agent_tools/fix_custom_tooltip_newlines.py for the list")

    import lok_audit
    lok_audit.check(files, head_bytes, report, args.verbose, args.audit)

    val_lines = []
    if args.validators != "none":
        val_lines = run_validators(pick_validators(files, args.validators == "all"), report)

    print(f"check: {len(files)} files ({', '.join(f'{v} {k}' for k, v in sorted(counts.items())) or 'none'})")
    for line in report.new:
        print("NEW  " + line)
    if args.verbose:
        for line in report.old:
            print("OLD  " + line)
    if val_lines:
        print("validators: " + "; ".join(val_lines))
    tail = f", {len(report.old)} pre-existing" + ("" if args.verbose else " (-v lists them)") if report.old else ""
    print(f"{'FAIL' if report.new else 'OK'}: {len(report.new)} new problems{tail}")
    return 1 if report.new else 0


if __name__ == "__main__":
    sys.exit(main())
