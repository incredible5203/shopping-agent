"""Estimate room in the isolated checkout file using its syntax tree only."""
import ast
from collections import Counter
import hashlib
from pathlib import Path
import sys


DIGEST = "163faba1ddac5d1b1654c0127e3e40e82e32755df6ec2ed439d79a9894285e10"
SHARE = ("judges", "ident", "learn_rows", "item_groups", "lists_things",
         "shelf_args", "list_cap", "told_about", "fit_index")
CONDITIONAL = ("fill_facts", "widen", "message_args", "value_template")


def loads(node):
    return Counter(n.id for n in ast.walk(node) if isinstance(n, ast.Name)
                   and isinstance(n.ctx, ast.Load))


def main(path):
    data = path.read_bytes()
    assert hashlib.sha256(data).hexdigest() == DIGEST
    tree = ast.parse(data.decode("utf-8"))
    lines = data.splitlines(keepends=True)
    funcs = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    methods = {c.name: {n.name: n for n in c.body if isinstance(n, ast.FunctionDef)}
               for c in tree.body if isinstance(c, ast.ClassDef)}
    writes = Counter(n.id for n in ast.walk(tree) if isinstance(n, ast.Name)
                     and isinstance(n.ctx, (ast.Store, ast.Del)))
    assignments = {}
    groups = []
    for stmt in tree.body:
        if not isinstance(stmt, ast.Assign) or len(stmt.targets) != 1:
            continue
        lhs, rhs = stmt.targets[0], stmt.value
        if isinstance(lhs, ast.Name):
            names = [lhs.id]
            values = [rhs]
        elif isinstance(lhs, ast.Tuple) and isinstance(rhs, ast.Tuple):
            names = [target.id for target in lhs.elts]
            values = rhs.elts
        else:
            continue
        assignments.update(zip(names, values, strict=True))
        if all(name.startswith(("KM_", "_km_")) for name in names):
            groups.append((stmt, names))

    def size(node):
        return sum(map(len, lines[node.lineno - 1:node.end_lineno]))

    def alias(name):
        base = "_" + name[4:]
        value = assignments[name]
        assert isinstance(value, ast.Name) and value.id == base
        assert writes[name] == 1 and not writes[base] and funcs[base].lineno < value.lineno
        return base

    used = loads(tree)
    assert not used.keys() & {"globals", "locals", "vars", "inspect"}
    loop, = [n for n in tree.body if isinstance(n, ast.For) and isinstance(n.target, ast.Name)
             and n.target.id == "_name"]
    assert not set(ast.literal_eval(loop.iter)) & set(SHARE + CONDITIONAL)
    print("Planning estimates only. No agent was built or executed.")
    print("SHA-256", DIGEST)
    print("UTF-8 bytes", len(data), "remaining", 899999 - len(data))
    print("Group method Cairn_line KmAsk_line method_bytes list_growth difference")
    savings = Counter()
    remaining = used.copy()
    for name in SHARE + CONDITIONAL:
        a, b = methods["Cairn"][name], methods["KmAsk"][name]
        assert not a.decorator_list and not b.decorator_list and not b.args.kw_defaults
        assert all(type(ast.literal_eval(x)) in (bool, int) for x in b.args.defaults)
        refs = loads(b)
        assert not refs.keys() & {"super", "__class__"}
        # Compare AST dumps without editing either tree or generating source.
        comparison = ast.dump(b)
        for key in refs:
            if key == "_km_shape":
                assert name in CONDITIONAL
                base = "_shape"  # Different behavior. This group is excluded from the estimate.
            elif key.startswith("_km_"):
                base = alias(key)
            elif key.startswith("KM_"):
                base = key[3:]
                assert writes[key] == writes[base] == 1
                assert ast.dump(assignments[key]) == ast.dump(assignments[base])
                assert type(ast.literal_eval(assignments[key])) in (str, int, float)
            else:
                continue
            comparison = comparison.replace(f"Name(id='{key}',", f"Name(id='{base}',")
        assert comparison == ast.dump(a), name
        group = "A" if name in SHARE else "C"
        growth = len(f", '{name}'".encode("utf-8"))
        savings[group] += size(b) - growth
        print(group, name, a.lineno, b.lineno, size(b), growth, size(b) - growth)
        if name in SHARE:
            remaining.subtract(refs)
        else:
            assert refs["_km_shape"] > 0

    # Whole statements only. Keep partial tuples, public exports and every callable body.
    print("Group assignment_line bytes names")
    for stmt, names in groups:
        if any(remaining[n] for n in names):
            continue
        for key in names:
            assert writes[key] == 1
            if key.startswith("_km_"):
                alias(key)
            else:
                assert type(ast.literal_eval(assignments[key])) in (str, int, tuple)
        group = "B1" if any(used[n] for n in names) else "B0"
        savings[group] += size(stmt)
        print(group, stmt.lineno, size(stmt), *names)

    print("B0 has no static reads in the original. B1 loses all static reads after A.")
    projected = len(data)
    for group in ("A", "B0", "B1"):
        projected -= savings[group]
        print(group, "saved", savings[group], "cumulative bytes", projected, "remaining", 899999 - projected)
    print("Excluded C", savings["C"], "bytes before the cost of preserving separate shape handlers.")
    for label, names in (("Terminal", ("ending_args", "ending")),
                         ("Price", ("fresh_evidence", "payable", "bill_terms", "read_bill", "price_limit", "fees"))):
        print(label, "existing bytes", sum(size(methods["Cairn"][key]) for key in names), *names)
    print("Runtime equivalence, external references and the build gates still require verification.")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit("Run python3 -I -B measure.py PATH_TO_ISOLATED_CHECKOUT with assertions enabled.")
    main(Path(sys.argv[1]))
