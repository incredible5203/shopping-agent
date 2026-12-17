"""Measure independent v24 space options. Use only a new scratch directory."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

PIN = "cb4b60fca53bc26ae2543d6bebd5edfa5d51a2fe82db4fe567af2eddc094b926"
source, out = map(Path, sys.argv[1:])
out.mkdir()
base = source.read_bytes()
assert sha256(base).hexdigest() == PIN
lib = runpy.run_path("forks/fork_2/analysis/v23-review/size_trials.py")
shape, check = lib["code_shape"], lib["check_bytes"]
report = {}


def save(key, raw):
    check(raw)
    (out / (key + ".py")).write_bytes(raw)
    report[key] = dict(bytes=len(raw), saved=len(base) - len(raw), room=899999-len(raw),
                       sha256=sha256(raw).hexdigest())


def prune(raw):
    lines = raw.splitlines(keepends=True)
    names = {"grouped", "unused", "list_asks"}
    cuts = set()
    for node in ast.walk(ast.parse(raw)):
        if isinstance(node, ast.Attribute) and node.attr in names:
            assert isinstance(node.ctx, ast.Store) and node.end_lineno == node.lineno
            cuts.add(node.lineno - 1)
        if isinstance(node, ast.FunctionDef) and node.name == "over_stated_limit":
            assert not node.decorator_list and raw.count(b"over_stated_limit") == 1
            cuts.update(range(node.lineno-1, node.end_lineno))
    assert len(cuts) == 8
    return b"".join(row for index, row in enumerate(lines) if index not in cuts)


def share(raw):
    expr = b"{ident: qty for ident in self.cart_ids() if (qty := self.held_units(ident))}"
    anchor = b"class CartLines:\n\n"
    assert raw.count(expr) == 6 and raw.count(anchor) == 1 and b"def held_cart(" not in raw
    # Retain exactly one held_units call per ID and the existing truth test.
    return raw.replace(expr, b"self.held_cart()").replace(
        anchor, anchor + b"    def held_cart(self):\n        return " + expr + b"\n\n")


def locals_only(raw):
    lines = raw.splitlines(keepends=True)
    count = 0
    for func in ast.walk(ast.parse(raw)):
        if not isinstance(func, ast.FunctionDef):
            continue
        pending = list(func.body)
        while pending:
            node = pending.pop()
            if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                continue
            pending.extend(ast.iter_child_nodes(node))
            if not (isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name)
                    and node.value is not None and node.lineno == node.end_lineno):
                continue
            if ast.unparse(node.value) not in ("[]", "{}", "set()"):
                continue
            i = node.lineno - 1
            lines[i] = lines[i][:node.target.end_col_offset] + lines[i][node.annotation.end_col_offset:]
            count += 1
    result = b"".join(lines)
    assert shape(check(raw)) == shape(check(result))
    return result, count


save("base", base)
save("prune", prune(base))
save("share", share(base))
small, count = locals_only(base)
save("locals", small)
combined, again = locals_only(share(prune(base)))
assert again == count
save("combined", combined)
assert source.read_bytes() == base
print(json.dumps(dict(arms=report, local_annotations=count, locals_code_equal=True), indent=2))
