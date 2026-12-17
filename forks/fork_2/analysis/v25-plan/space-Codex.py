"""Measure saved bytes. Optionally write the equivalent pair to a new scratch file."""
import argparse
import ast
from hashlib import sha256
from itertools import accumulate
import json
from pathlib import Path
import runpy

FORK = Path(__file__).resolve().parents[2]
lib = runpy.run_path(str(FORK / "analysis/v23-review/size_trials.py"))
original = (FORK / "agent_v24.py").read_bytes()
assert sha256(original).hexdigest() == "21f30e2bfe00ee56b644112d3dd88d03ec3267c2adc7ec1bf97122f6436fcd51"
shape, check = lib["code_shape"], lib["check_bytes"]


def spans(raw):
    offsets = list(accumulate([0, *map(len, raw.splitlines(keepends=True))]))
    return lambda n: (offsets[n.lineno - 1] + n.col_offset, offsets[n.end_lineno - 1] + n.end_col_offset)


def cut(raw, edits):
    at, parts = 0, []
    for left, right in sorted(edits):
        assert at <= left < right
        parts.append(raw[at:left])
        at = right
    return b"".join(parts + [raw[at:]])


def grouping(raw):
    span, edits = spans(raw), []
    for node in ast.walk(ast.parse(raw)):
        if (isinstance(node, ast.Call) and len(node.args) == 1 and not node.keywords
                and isinstance(node.args[0], ast.GeneratorExp)):
            # An extra pair wrapped around a generator passed as the only argument.
            left, right = span(node.args[0])
            if raw[left-1:left+1] != b"((" or raw[right-1:right+1] != b"))":
                continue
        elif (isinstance(node, (ast.Assign, ast.Return)) and isinstance(node.value, ast.Tuple)
              and len(node.value.elts) > 1 and node.value.lineno == node.value.end_lineno):
            left, right = span(node.value)
            if raw[left:left+1] != b"(" or raw[right-1:right] != b")" or raw[left-1:left] != b" ":
                continue
            if left >= span(node.value.elts[0])[0] or right <= span(node.value.elts[-1])[1]:
                continue
        else:
            continue
        edits.extend(((left, left + 1), (right - 1, right)))
    edited = cut(raw, edits)
    assert ast.dump(ast.parse(edited)) == ast.dump(ast.parse(raw))
    return edited, len(edits) // 2


def signature_trial(raw):
    # Upper bound only. Source annotations and signature introspection would change.
    tree, span, edits = ast.parse(raw), spans(raw), []
    methods = 0
    for cls in (node for node in tree.body if isinstance(node, ast.ClassDef)):
        for fn in cls.body:
            if not (isinstance(fn, ast.FunctionDef) and not fn.decorator_list and not fn.name.startswith("__")
                    and fn.args.args and fn.args.args[0].arg == "self"):
                continue
            before = len(edits)
            for arg in fn.args.args[1:]:
                if arg.annotation and ast.unparse(arg.annotation) in ("Any", "int", "str", "bool", "float"):
                    l, r = span(arg.annotation)
                    assert raw[l-2:l] == b": "
                    edits.append((l-2, r))
                    arg.annotation = None
            if fn.returns and ast.unparse(fn.returns) in ("Any", "None", "int", "str", "bool", "float"):
                l, r = span(fn.returns)
                assert raw[l-4:l] == b" -> "
                edits.append((l-4, r))
                fn.returns = None
            methods += len(edits) > before
    edited = cut(raw, edits)
    assert ast.dump(ast.parse(edited)) == ast.dump(tree)
    check(edited)
    return edited, methods


def summary(data, count):
    return dict(sites=count, bytes=len(data), saved=len(original)-len(data), room=899999-len(data),
                sha256=sha256(data).hexdigest(), same_executable_shape=shape(check(data)) == shape(check(original)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scratch", type=Path)
    args = parser.parse_args()
    locals_only, a = lib["local_types"](original)
    syntax_only, b = grouping(original)
    both, _ = grouping(locals_only)
    assert shape(check(both)) == shape(check(original))
    if args.scratch:
        with args.scratch.open("xb") as scratch:
            scratch.write(both)
    bound, c = signature_trial(both)
    print(json.dumps(dict(frozen=summary(original, 0), local_annotations=summary(locals_only, a),
                          redundant_parentheses=summary(syntax_only, b), combined=summary(both, a+b),
                          optional_internal_signature_trial=dict(**summary(bound, c), additional_saved=len(both)-len(bound))),
                     indent=2))
