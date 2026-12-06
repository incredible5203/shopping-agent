"""AST-compare named functions/classes between submitted and 497a90f0 agent files."""
import ast, json, sys
a, b, out = sys.argv[1], sys.argv[2], sys.argv[3]
names = sys.argv[4].split(",")

def index(path):
    tree = ast.parse(open(path).read())
    found = {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            found.setdefault(node.name, []).append(ast.dump(node, include_attributes=False))
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "PROTOCOLS" for t in node.targets):
            found.setdefault("PROTOCOLS", []).append(ast.dump(node))
    # all PROTOCOLS[...] += statements
    found["PROTOCOLS_aug"] = [ast.dump(n) for n in ast.walk(tree) if isinstance(n, ast.AugAssign) and isinstance(n.target, ast.Subscript) and getattr(n.target.value, "id", "") == "PROTOCOLS"]
    return found

A, B = index(a), index(b)
res = {n: ("identical" if A.get(n) == B.get(n) else "CHANGED" if n in A and n in B else "missing") for n in names + ["PROTOCOLS", "PROTOCOLS_aug"]}
changed_all = sorted(n for n in set(A) | set(B) if A.get(n) != B.get(n))
json.dump({"a": a, "b": b, "checked": res, "all_changed_defs": changed_all}, open(out, "w"), indent=1)
print(json.dumps(res, indent=0)); print("all changed defs:", changed_all)
