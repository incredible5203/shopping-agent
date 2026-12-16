"""Estimate space for the v9 plan without building or running a new agent."""
import ast
from collections import Counter
import hashlib
from pathlib import Path


SOURCE = Path(__file__).resolve().parents[2] / "candidates/v8-recovery/agent.py"
DIGEST = "edefc6c9688178a6ad67734a81ac95dffa49c9938f6fa0de8ba10c244b7df938"
NAMES = ("failed", "table_text", "block_text", "column_rows", "id_texts",
         "keyed_rows", "holds_id", "snake", "stem", "spelled", "same_prop",
         "learn_id", "filler")


def main():
    data = SOURCE.read_bytes()
    assert hashlib.sha256(data).hexdigest() == DIGEST
    lines = data.splitlines(keepends=True)
    tree = ast.parse(data.decode("utf-8"))
    definitions = [n for n in tree.body if isinstance(n, ast.FunctionDef)]
    funcs = {n.name: n for n in definitions}
    assert len(definitions) == len(funcs)
    writes = Counter(n.id for n in ast.walk(tree)
                     if isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del)))
    assignments = {}
    for entry in tree.body:
        if isinstance(entry, ast.Assign) and len(entry.targets) == 1:
            left, right = entry.targets[0], entry.value
            if isinstance(left, ast.Name):
                assignments[left.id] = right
            elif isinstance(left, ast.Tuple) and isinstance(right, ast.Tuple):
                for key, value in zip(left.elts, right.elts, strict=True):
                    if isinstance(key, ast.Name):
                        assignments[key.id] = value

    # Compare syntax only. A future implementation must test the actual bindings and behavior.
    checked = set()
    saving = 0
    print("helper  line  body  proposed_assignment  net_bytes")
    for suffix in NAMES:
        key, other = "_" + suffix, "_km_" + suffix
        a, b = funcs[key], funcs[other]
        assert a.lineno < b.lineno and not (a.decorator_list or b.decorator_list)
        assert not writes[key] and not writes[other]
        assert not (a.args.defaults or a.args.kw_defaults)
        for node in ast.walk(b):
            if not isinstance(node, ast.Name):
                continue
            name = node.id
            assert name not in (key, other, "__class__", "super")
            if name.startswith("KM_"):
                base = name[3:]
                assert writes[name] == writes[base] == 1
                value = assignments[name]
                assert ast.dump(value) == ast.dump(assignments[base])
                assert type(ast.literal_eval(value)) in (str, float, int)
                node.id = base
            elif name.startswith("_km_"):
                base = "_" + name[4:]
                if name not in checked:
                    assert writes[name] == 1 and not writes[base]
                    assert isinstance(assignments[name], ast.Name) and assignments[name].id == base
                    assert base in funcs
                node.id = base
        b.name = key
        assert ast.dump(a) == ast.dump(b), other
        checked.add(other)
        body = sum(map(len, lines[b.lineno - 1:b.end_lineno]))
        cost = len(f"{other} = {key}\n".encode())
        saving += body - cost
        print(other, b.lineno, body, cost, body - cost)
    print("Original bytes", len(data))
    print("Potential saving", saving)
    print("Projected bytes before new logic", len(data) - saving)
    print("Projected space at 899999", 899999 - len(data) + saving)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions for this check.")
    main()
