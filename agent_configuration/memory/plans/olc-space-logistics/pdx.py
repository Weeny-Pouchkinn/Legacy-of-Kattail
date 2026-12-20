"""Small helpers for brace-aware edits of Clausewitz files, preserving BOM and line endings."""
import re
from pathlib import Path

def read(path):
    raw = Path(path).read_bytes()
    bom = raw.startswith(b'\xef\xbb\xbf')
    text = raw[3:].decode('utf-8') if bom else raw.decode('utf-8')
    crlf = '\r\n' in text
    return text.replace('\r\n', '\n'), bom, crlf

def write(path, text, bom, crlf):
    if crlf:
        text = text.replace('\n', '\r\n')
    data = text.encode('utf-8')
    Path(path).write_bytes((b'\xef\xbb\xbf' if bom else b'') + data)

def block_end(text, open_idx):
    """open_idx points at '{'. Returns index just after matching '}' (comments/strings aware)."""
    depth = 0; i = open_idx; n = len(text); in_str = False
    while i < n:
        c = text[i]
        if in_str:
            if c == '"': in_str = False
        elif c == '#':
            j = text.find('\n', i); i = n if j < 0 else j; continue
        elif c == '"': in_str = True
        elif c == '{': depth += 1
        elif c == '}':
            depth -= 1
            if depth == 0: return i + 1
        i += 1
    raise ValueError('unbalanced')

def find_block(text, header_regex, start=0):
    """Find 'key = {' via regex (must end right before '{'). Returns (line_start, end_after_brace_line)."""
    m = re.compile(header_regex, re.M).search(text, start)
    if not m: return None
    brace = text.index('{', m.start())
    end = block_end(text, brace)
    ls = text.rfind('\n', 0, m.start()) + 1
    # consume rest of line after closing brace
    nl = text.find('\n', end)
    end2 = len(text) if nl < 0 else nl + 1
    if text[end:end2].strip() not in ('',) and not text[end:end2].strip().startswith('#'):
        end2 = end
    return ls, end2

def remove_block(text, header_regex, required=True):
    r = find_block(text, header_regex)
    if not r:
        if required: raise KeyError(header_regex)
        return text, False
    return text[:r[0]] + text[r[1]:], True

def balance(text):
    depth = 0; in_str = False; i = 0; n = len(text)
    while i < n:
        c = text[i]
        if in_str:
            if c == '"': in_str = False
        elif c == '#':
            j = text.find('\n', i); i = n if j < 0 else j; continue
        elif c == '"': in_str = True
        elif c == '{': depth += 1
        elif c == '}': depth -= 1
        if depth < 0: return depth
        i += 1
    return depth
