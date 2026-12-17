"""Preserve Python syntax tree and nested executable code while cleaning redundant grouping."""
import ast
import io
import json
import runpy
import sys
import tokenize
from hashlib import sha256
from itertools import accumulate
from pathlib import Path


def apply(raw, edits):
    at = 0
    chunks = []
    for lo, hi, replacement in sorted(edits):
        assert at <= lo < hi and hi <= len(raw)
        chunks.extend([raw[at:lo], replacement])
        at = hi
    chunks.append(raw[at:])
    updated = b"".join(chunks)
    assert ast.dump(ast.parse(updated)) == ast.dump(ast.parse(raw))
    return updated


def grouping(raw):
    """Keep groups of multiple conditions, remove parentheses on individual comparisons and negations."""
    offsets = list(accumulate([0, *map(len, raw.splitlines(keepends=True))]))
    edits = []
    for node in ast.walk(ast.parse(raw)):
        if not isinstance(node, ast.BoolOp):
            continue
        for cond in node.values:
            simple = isinstance(cond, ast.Compare) or isinstance(cond, ast.UnaryOp) and isinstance(cond.op, ast.Not)
            if not simple or cond.lineno != cond.end_lineno:
                continue
            lo, hi = offsets[cond.lineno-1]+cond.col_offset, offsets[cond.end_lineno-1]+cond.end_col_offset
            if raw[lo-1:lo] == b"(" and raw[hi:hi+1] == b")":
                edits.extend(((lo-1, lo, b""), (hi, hi+1, b"")))
    return apply(raw, edits), len(edits)//2


def raw_strings(raw):
    """Use raw literals for backslash-heavy strings. Check the original value at each site."""
    edits = []
    lines = raw.decode().splitlines(keepends=True)
    offsets = list(accumulate([0, *map(len, raw.splitlines(keepends=True))]))
    def pos(t):
        return offsets[t[0]-1] + len(lines[t[0]-1][:t[1]].encode())
    for item in tokenize.generate_tokens(io.StringIO(raw.decode()).readline):
        orig = item.string
        if item.type != tokenize.STRING or orig[:1] not in ("'", '"') or item.start[0] != item.end[0]:
            continue
        value = ast.literal_eval(orig)
        if not value.isprintable() or "\\" not in value:
            continue
        for quote in (orig[0], '"' if orig[0]=="'" else "'"):
            if quote in value:
                continue
            new = "r" + quote + value + quote
            if len(new.encode()) >= len(orig.encode()):
                continue
            try:
                assert ast.literal_eval(new) == value
            except SyntaxError:
                continue
            a,b = pos(item.start), pos(item.end)
            assert raw[a:b] == orig.encode()
            edits.append((a, b, new.encode()))
            break
    return apply(raw, edits), len(edits)


def hanging_indent(raw):
    """Move continuation blocks together. Keep relative indentation within each group."""
    lines = raw.splitlines(keepends=True)
    starts = list(accumulate([0, *map(len, lines)]))
    pending, edits = [], []
    for token in tokenize.generate_tokens(io.StringIO(raw.decode()).readline):
        if token.type in (tokenize.INDENT, tokenize.DEDENT, tokenize.ENCODING, tokenize.ENDMARKER):
            continue
        if not pending and token.type == tokenize.NL:
            continue
        pending.append(token)
        if token.type != tokenize.NEWLINE:
            continue
        start, end = pending[0].start, pending[-1].end
        header = pending[0].string in ("if", "elif", "while", "for", "def", "with", "class")
        pending = []
        if start[0] == end[0]:
            continue
        indexes = range(start[0],end[0])
        base = start[1] + (8 if header else 4)
        shift = min(len(lines[j])-len(lines[j].lstrip()) for j in indexes) - base
        if shift <= 0:
            continue
        for j in indexes:
            assert lines[j][:shift] == b" "*shift
            edits.append((starts[j],starts[j]+shift,b''))
    return apply(raw, edits), len(edits)


def build(raw):
    original = raw
    lib = runpy.run_path("forks/fork_2/analysis/v23-review/size_trials.py")
    shape = lib['code_shape']
    baseline = shape(compile(original, 'agent.py', 'exec', dont_inherit=True))
    report = {}
    for trial in (grouping, raw_strings, hanging_indent):
        old = raw
        raw, n = trial(raw)
        report[trial.__name__] = dict(sites=n, saved=len(old)-len(raw))
    assert shape(compile(raw,'agent.py','exec',dont_inherit=True)) == baseline
    report["total"] = dict(sha256=sha256(raw).hexdigest(), before=sha256(original).hexdigest(),
                           bytes=len(raw), saved=len(original)-len(raw), room=899999-len(raw),
                           same_ast=True, same_code=True)
    return raw,report


if __name__ == "__main__":
    source, target = map(Path, sys.argv[1:])
    updated, info = build(source.read_bytes())
    with target.open("xb") as f:
        f.write(updated)
    print(json.dumps(info, indent=2))
