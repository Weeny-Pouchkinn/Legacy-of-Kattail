"""Check indexed source links in mechanic notes. Pass --write to refresh generated tails."""
import argparse
import re
from lok import ROOT, index


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    db = index()
    stale = []
    for path in sorted((ROOT / "modding_documentation/mechanics").glob("*.md")):
        data = path.read_bytes()
        match = re.search(rb"<!-- sources: ([\w. ]+) -->", data)
        if not match:
            continue
        lines = ["", "", "## Source definitions", ""]
        for name in match[1].decode().split():
            found = list(db.execute("SELECT path,line FROM hits WHERE name=? AND kind NOT IN ('loc','ref')", (name,)))
            if len(found) != 1:
                raise ValueError(f"{path.name}: {name} has {len(found)} definitions")
            rel, line = found[0]
            lines.append(f"- [{name}](../../{rel}#L{line})")
        nl = b"\r\n" if b"\r\n" in data else b"\n"
        new = data[:match.end()] + nl.join(s.encode() for s in lines + [""])
        if new != data:
            stale.append(path.name)
            if args.write:
                path.write_bytes(new)
    db.close()
    print(("Refreshed" if args.write else "Stale") + f": {len(stale)}", *stale)
    return int(bool(stale) and not args.write)


if __name__ == "__main__":
    raise SystemExit(main())
