"""Generate one isolated v9 experiment from the retained v8 submission candidate."""
import argparse
import ast
from collections import Counter
import hashlib
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
PLAN = runpy.run_path(str(HERE.parent / "v9-plan/check_space.py"))
SOURCE = FORK / "candidates/v8-recovery/agent.py"
EXTRA = ("records_text", "restore_field", "restore", "clip")
STAGES = {
    "neutral": (), "price": ("payable",), "endings": ("endings",),
    "combined": ("payable", "endings"),
    "evidence": ("payable", "endings", "evidence"),
    "schedule": ("payable", "endings", "schedule"),
    "both": ("payable", "endings", "evidence", "schedule"),
    "operation": ("payable", "endings", "evidence", "schedule", "ending_extension", "operation"),
    "choice": ("payable", "endings", "evidence", "schedule", "ending_extension", "operation", "choice"),
    "binding": ("payable", "endings", "evidence", "schedule", "ending_extension", "operation", "choice", "binding"),
    "final": ("payable", "endings", "evidence", "schedule", "ending_extension", "operation", "choice", "binding", "fields"),
    "expanded": ("endings", "ending_extension"),
    "full": ("payable", "endings", "evidence", "schedule", "ending_extension"),
}


def neutral(source):
    """Prove the alias group is closed under references before sharing bodies."""
    tree = ast.parse(source)
    lines = source.splitlines(keepends=True)
    names = {"_km_" + name: "_" + name for name in PLAN["NAMES"] + EXTRA}
    funcs = {node.name: node for node in tree.body if isinstance(node, ast.FunctionDef)}
    stores = Counter(n.id for n in ast.walk(tree) if isinstance(n, ast.Name)
                     and isinstance(n.ctx, (ast.Store, ast.Del)))
    assignments = {}
    for entry in tree.body:
        if isinstance(entry, ast.Assign) and len(entry.targets) == 1:
            left, right = entry.targets[0], entry.value
            if isinstance(left, ast.Name):
                assignments[left.id] = right
            elif isinstance(left, ast.Tuple) and isinstance(right, ast.Tuple):
                assignments.update((x.id, y) for x, y in zip(left.elts, right.elts, strict=True)
                                   if isinstance(x, ast.Name))
    bound = set(names) | set(names.values())
    assert all(not stores[k] for k in bound)
    assert sum(isinstance(n, ast.FunctionDef) and n.name in bound for n in tree.body) == len(bound)
    for n in ast.walk(tree):
        if isinstance(n, ast.Attribute):
            assert n.attr not in ("__code__", "__annotations__", "__name__")
        if isinstance(n, ast.Name):
            assert n.id not in ("globals", "inspect")
    for old, new in names.items():
        a, b = funcs[new], funcs[old]
        assert a.lineno < b.lineno and not (a.decorator_list or b.decorator_list)
        assert not b.args.kw_defaults
        assert all(type(ast.literal_eval(v)) in (bool, int) for v in b.args.defaults)
        for node in ast.walk(b):
            if not isinstance(node, ast.Name):
                continue
            key = node.id
            if key.startswith("KM_"):
                base = key[3:]
                assert stores[key] == stores[base] == 1
                assert ast.dump(assignments[key]) == ast.dump(assignments[base])
                assert type(ast.literal_eval(assignments[key])) in (str, int, float)
                node.id = base
            elif key.startswith("_km_"):
                base = "_" + key[4:]
                if key not in names:
                    assert stores[key] == 1 and not stores[base] and base in funcs
                    assert isinstance(assignments[key], ast.Name) and assignments[key].id == base
                node.id = base
        b.name = new
        assert ast.dump(a) == ast.dump(b), old
        lines[b.lineno - 1:b.end_lineno] = [f"{old} = {new}\n"] + [""] * (b.end_lineno - b.lineno)
    return "".join(lines)


def verify(label, src):
    data = src.encode("utf-8")
    print(label, len(data), hashlib.sha256(data).hexdigest(), flush=True)
    assert len(data) < 900000
    compile(src, label, "exec")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--stage", choices=STAGES, default="final")
    args = parser.parse_args()
    output = args.output.resolve()
    assert not output.is_relative_to(FORK) and not output.exists()
    data = SOURCE.read_bytes()
    assert hashlib.sha256(data).hexdigest() == PLAN["DIGEST"]
    src = neutral(data.decode("utf-8"))
    verify("neutral", src)
    for module in STAGES[args.stage]:
        src = runpy.run_path(str(HERE / (module + ".py")))["patch"](src)
        verify(module, src)
    with output.open("xb") as stream:
        stream.write(src.encode("utf-8"))


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Assertions required")
    main()
