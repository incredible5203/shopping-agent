"""Measure additional v26 space using repeated expression trees in catalog and item lookups."""
import ast
from hashlib import sha256
from itertools import accumulate
import json
from pathlib import Path
import re
import runpy
import sys
import tempfile

HERE = Path(__file__).resolve().parent
SPACE = runpy.run_path(str(HERE / "space-Codex.py"))
FORK = SPACE["FORK"]
MATRIX = SPACE["MATRIX"]
PIN = MATRIX["PIN"]

# Distinguish the three record preferences. A missing field in a nonempty
# search row does not imply fallback to details. Empty maps stay per-call.
GROUPS = [
    ("row_text", r"str\(\(self\.rows\.get\((\w+)\) or \{\}\)\.get\((\w+)\) or ''\)", r"self.row_text(\1, \2)",
     "    def category_key(", """    def row_text(self, ident, key):
        return str(self.row(ident).get(key) or '')

"""),
    ("catalog_text", r"str\(\(self\.rows\.get\((\w+)\) or self\.full\.get\(\1\) or \{\}\)\.get\((\w+)\) or ''\)",
     r"self.catalog_text(\1, \2)", "    def category_key(", """    def catalog_text(self, ident, key):
        return str((self.rows.get(ident) or self.full.get(ident) or {}).get(key) or '')

"""),
    ("record", r"self\.full\.get\((\w+)\) or self\.rows\.get\(\1\) or \{\}", r"self.record(\1)",
     "    def category_key(", """    def record(self, ident):
        return self.full.get(ident) or self.rows.get(ident) or {}

"""),
    ("row", r"self\.rows\.get\((\w+)\) or \{\}", r"self.row(\1)",
     "    def category_key(", """    def row(self, ident):
        return self.rows.get(ident) or {}

"""),
    ("detail", r"self\.full\.get\((\w+)\) or \{\}", r"self.detail(\1)",
     "    def category_key(", """    def detail(self, ident):
        return self.full.get(ident) or {}

"""),
    ("item", r"self\.items\[(\w+) - 1\]", r"self.item(\1)", "    def numbered(",
     """    def item(self, number):
        return self.items[number - 1]

"""),
    ("_facts", r"_fact_block\((\w+)\) or \{\}", r"_facts(\1)", "def _row_verdicts(",
     """def _facts(record):
    return _fact_block(record) or {}

"""),
]


def edits(source):
    tree = ast.parse(source)
    raw = source.encode()
    offsets = list(accumulate([0, *map(len, raw.splitlines(True))]))
    protected = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.JoinedStr) or (isinstance(node, ast.FunctionDef)
                and node.name in ("think", "context", "call", "proven_basket")):
            protected.update(range(node.lineno, node.end_lineno+1))
    patterns = [(name, re.compile(p), sub) for name, p, sub, _, _ in GROUPS]

    def visit(node, parent):
        if isinstance(node, (ast.BoolOp, ast.Call, ast.Subscript)) and node.lineno == node.end_lineno:
            if node.lineno in protected or not isinstance(getattr(node, "ctx", ast.Load()), ast.Load):
                return
            start = offsets[node.lineno-1]+node.col_offset
            end = offsets[node.lineno-1]+node.end_col_offset
            text = raw[start:end].decode()
            for name, pattern, replacement in patterns:
                match = pattern.fullmatch(text)
                if match:
                    if (isinstance(parent, ast.Attribute) and raw[start-1:start] == b"("
                            and raw[end:end+2] == b")."):
                        start, end = start-1, end+1
                    yield start, end, match.expand(replacement).encode(), name
                    return
        for child in ast.iter_child_nodes(node):
            yield from visit(child, node)
    return sorted(visit(tree, None))


def build(source: str):
    groups = {name: dict(sites=0, saved=-len(helper.encode())) for name, _, _, _, helper in GROUPS}
    base = source.encode()
    pieces, inverse = [], []
    cursor, written = 0, 0
    for start, end, new, name in edits(source):
        assert cursor <= start < end
        pieces.extend((base[cursor:start], new))
        written += start-cursor
        inverse.append((written, written+len(new), base[start:end]))
        written += len(new)
        groups[name]["sites"] += 1
        groups[name]["saved"] += end-start-len(new)
        cursor = end
    changed = b"".join([*pieces, base[cursor:]])
    text = changed.decode()
    for name, _, _, anchor, helper in GROUPS:
        assert groups[name]["saved"] > 0 and text.count(anchor) == 1 and f"def {name}(" not in source, name
        text = text.replace(anchor, helper+anchor)
    return text, groups, inverse


def candidate(source: str) -> str:
    """Apply after space-Codex.py candidate()."""
    return build(source)[0]


def prove(base, text, inverse):
    revised = text
    for _, _, _, _, helper in GROUPS:
        assert revised.count(helper) == 1
        revised = revised.replace(helper, "")
    raw = revised.encode()
    chunks, cursor = [], 0
    for start, end, original in inverse:
        assert cursor <= start < end
        chunks.extend((raw[cursor:start], original))
        cursor = end
    assert b"".join([*chunks, raw[cursor:]]) == base.encode()
    extra = {name for name, *_ in GROUPS}
    sig = MATRIX["SIGNATURES"]
    expected = sig(base)
    assert [s for s in sig(text) if s[0] not in extra] == expected
    def protected(source):
        nodes = list(ast.walk(ast.parse(source)))
        methods = {n.name: ast.dump(n) for n in nodes if isinstance(n, ast.FunctionDef)
                   and n.name in ("think", "context", "call", "proven_basket")}
        return methods, [ast.dump(t) for t in nodes if isinstance(t, ast.JoinedStr)]
    methods, strings = protected(base)
    assert len(methods) == 4 and protected(text) == (methods, strings)
    return dict(inverse_exact=True, existing_signatures=len(expected), formatted_strings_equal=len(strings),
                unchanged_methods=sorted(methods))


def live_probe(path):
    mod, _ = MATRIX["OWN"]["FIXTURE"]["load"](str(path))
    obj = mod.Loom.__new__(mod.Loom)
    mappings = [None, {}, {"unrelated": 7}, {"field": False}, {"field": 0}, {"field": 12}, {"field": "row"}]
    for r in mappings:
        for d in mappings:
            obj.rows = {} if r is None else {"key": r}
            obj.full = {} if d is None else {"key": d}
            assert obj.row_text("key", "field") == str((r or {}).get("field") or "")
            assert obj.catalog_text("key", "field") == str((r or d or {}).get("field") or "")
            for method, expected in ((obj.row, r), (obj.detail, d), (obj.record, d or r)):
                if expected:
                    assert method("key") is expected
                else:
                    value = method("key")
                    assert value == {} and method("key") is not value
    obj.items = [object(), object(), object()]
    for number in (-2, -1, 0, 1, 2, 3):
        assert obj.item(number) is obj.items[number-1]
    for invalid in (-3, 4):
        try:
            obj.item(invalid)
        except IndexError:
            continue
        raise AssertionError(invalid)
    for record in (None, {}, 0, {"field": {"a": 1}}, {"field": {"a": 1, "b": "two"}}):
        assert mod._facts(record) == (mod._fact_block(record) or {})
    assert mod._facts(None) is not mod._facts(None)
    return dict(row_and_detail_pairs=len(mappings)**2, item_boundaries=8, fact_shapes=5,
                fresh_empty_maps=True, nonempty_identity=True)


def study(previous):
    raw = (FORK / "agent_v25.py").read_bytes()
    assert sha256(raw).hexdigest() == PIN
    base = SPACE["candidate"](MATRIX["clean"](raw.decode()))
    text, groups, inverse = build(base)
    data = text.encode()
    assert len(data) < 900000 and len(base.encode()) - len(data) == sum(r["saved"] for r in groups.values())
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / "reserve.py"
        path.write_bytes(data)
        return dict(frozen=PIN, base_sha256=sha256(base.encode()).hexdigest(), base_bytes=len(base.encode()),
                    sha256=sha256(data).hexdigest(), bytes=len(data), room=899999-len(data),
                    delta=len(data) - len(base.encode()), groups=groups,
                    proof=prove(base, text, inverse), live=live_probe(path),
                    previous_live=SPACE["live_probe"](path), checks=SPACE["compare"](path, previous))


if __name__ == "__main__":
    print(json.dumps(study(Path(sys.argv[1])), indent=2))
