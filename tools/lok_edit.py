"""One-shot generation and reviewable edits of existing UTF-8 Clausewitz blocks."""
from codecs import BOM_UTF8
from difflib import unified_diff
from pathlib import Path
from string import Template
import re

from lok import parse, select


def generate(template, records, *, key="id"):
    """Render a sequence of mappings using $field placeholders, reject duplicate IDs."""
    seen, blocks = set(), []
    for record in records:
        identifier = str(record[key])
        if not re.fullmatch(r"[\w.]+", identifier) or identifier in seen:
            raise ValueError(f"Invalid or duplicate ID {identifier}")
        seen.add(identifier)
        block = Template(template).substitute(record).strip().replace("\r\n", "\n")
        if not parse(block):
            raise ValueError("Empty generated block")
        blocks.append(block)
    return ("\n\n".join(blocks) + "\n").replace("\n", "\r\n")


class Draft:
    def __init__(self, path):
        self.path = Path(path)
        self.original = self.path.read_bytes()
        self.encoding = "utf-8-sig" if self.original.startswith(BOM_UTF8) else "utf-8"
        self.text = self.original.decode(self.encoding)
        self.nl = "\r\n" if "\r\n" in self.text else "\n"

    def edit(self, name, fragment, *, part=None, option=None, append=False):
        """Replace an assignment/block, or append assignments inside a block."""
        node = select(self.text, self.path.as_posix(), name, part=part, option=option)
        start, end = node.start, node.end
        indent = re.match(r"[ \t]*", self.text[self.text.rfind("\n", 0, start)+1:start])[0]
        lines = fragment.strip().splitlines()
        parsed = parse(fragment)
        if not parsed or any(not item.op for item in parsed):
            raise ValueError("Expected assignments")
        if append:
            if node.children is None:
                raise ValueError("Cannot append to a scalar")
            end -= 1
            last = self.text.rfind("\n", 0, end)+1
            own_line = not self.text[last:end].strip()
            start = last if own_line else end
            insert = ("" if own_line else self.nl) + "".join(
                indent + "\t" + line + self.nl for line in lines) + ("" if own_line else indent)
        else:
            if len(parsed) != 1 or parsed[0].key != node.key:
                raise ValueError(f"Expected a single {node.key} assignment")
            insert = (self.nl + indent).join(lines)
        result = self.text[:start] + insert + self.text[end:]
        parse(result)
        self.text = result
        return self

    def diff(self):
        return "".join(unified_diff(self.original.decode(self.encoding).splitlines(True),
                                    self.text.splitlines(True), str(self.path), str(self.path)))

    def save(self):
        if self.path.read_bytes() != self.original:
            raise RuntimeError("Source changed since draft creation")
        parse(self.text)
        self.path.write_bytes(self.text.encode(self.encoding))
        self.original = self.path.read_bytes()
