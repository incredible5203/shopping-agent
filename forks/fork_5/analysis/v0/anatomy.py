"""Static inventory of the frozen Loom mixins. No agent import."""
import ast
from collections import Counter, defaultdict
import json
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[2] / "agent_v0.py"
GROUPS = ("Runtime", "Request", "Catalog", "Search", "Interview", "Chains", "Follow", "Cart", "Ending", "Loom")


def analyze():
    tree = ast.parse(SOURCE.read_bytes())
    classes = {node.name: node for node in tree.body if isinstance(node, ast.ClassDef)}
    groups = {name: name for name in GROUPS}
    for name in ("Catalog", "Search", "Cart"):
        groups.update({base.id: name for base in classes[name].bases})
    definitions, functions = {}, {}
    for cls, group in groups.items():
        for func in classes[cls].body:
            if isinstance(func, ast.FunctionDef):
                functions[cls, func.name] = func
                if func.name != "_state":
                    assert func.name not in definitions
                    definitions[func.name] = group
    calls = defaultdict(Counter)
    access = defaultdict(set)
    refs = defaultdict(set)
    for (cls, method), func in functions.items():
        group = groups[cls]
        for node in ast.walk(func):
            if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "self":
                access[node.attr].add(group)
                refs[node.attr].add((cls, method))
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                target = node.func
                if isinstance(target.value, ast.Name) and target.value.id == "self" and target.attr in definitions:
                    calls[group][definitions[target.attr]] += 1
    attrs = ("roles", "items", "limits", "version", "rows", "full", "process", "msg_used", "cart_lines",
             "ref_values", "checked", "gate_ok", "gone", "budget", "bound", "step", "cost")
    all_defs = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]
    return dict(classes=len(classes), functions_including_nested=len(all_defs),
                soft_wrappers=sum(any(isinstance(d, ast.Call) and getattr(d.func, "id", "") == "_soft"
                                      for d in f.decorator_list) for f in all_defs),
                registered_call_kinds=sum(isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
                                          and getattr(n.value.func, "id", "") == "_register" for n in tree.body),
                loom_classes=len(groups), methods_by_group=Counter(groups[c] for c, m in functions),
                direct_self_call_sites=calls,
                attributes={k: dict(methods=len(refs[k]), groups=sorted(access[k])) for k in attrs})


if __name__ == "__main__":
    print(json.dumps(analyze(), indent=2, sort_keys=True))
