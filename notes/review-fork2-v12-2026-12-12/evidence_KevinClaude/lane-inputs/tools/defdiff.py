# Parse two python sources as TEXT (ast.parse only; nothing is executed) and diff
# functions and module-level assignments.
import ast, sys, difflib
def defs(path):
    src = open(path, encoding='utf-8').read()
    tree = ast.parse(src)
    lines = src.splitlines()
    out = {}
    def walk(node, prefix=""):
        for ch in ast.iter_child_nodes(node):
            if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef)):
                name = prefix + ch.name
                seg = "\n".join(lines[ch.lineno-1:ch.end_lineno])
                key = name; i = 2
                while key in out: key = f"{name}#{i}"; i += 1
                out[key] = (ch.lineno, ch.end_lineno, seg)
                walk(ch, name + ".")
            elif isinstance(ch, ast.ClassDef):
                walk(ch, prefix + ch.name + ".")
            elif isinstance(ch, (ast.Assign, ast.AnnAssign)) and node is tree:
                tg = ch.targets[0] if isinstance(ch, ast.Assign) else ch.target
                if isinstance(tg, ast.Name):
                    seg = "\n".join(lines[ch.lineno-1:ch.end_lineno])
                    out['=' + tg.id] = (ch.lineno, ch.end_lineno, seg)
    walk(tree)
    return out
a = defs(sys.argv[1]); b = defs(sys.argv[2])
only = sys.argv[3:]  # optional name filters (substring)
def want(k): return not only or any(o in k for o in only)
added = [k for k in b if k not in a and want(k)]
removed = [k for k in a if k not in b and want(k)]
changed = [k for k in b if k in a and a[k][2] != b[k][2] and want(k)]
print("ADDED", len(added))
for k in added: print(f"  + {k} L{b[k][0]}-{b[k][1]}")
print("REMOVED", len(removed))
for k in removed: print(f"  - {k} L{a[k][0]}-{a[k][1]}")
print("CHANGED", len(changed))
for k in changed:
    d = list(difflib.unified_diff(a[k][2].splitlines(), b[k][2].splitlines(), lineterm="", n=0))
    plus = sum(1 for x in d if x.startswith('+') and not x.startswith('+++'))
    minus = sum(1 for x in d if x.startswith('-') and not x.startswith('---'))
    print(f"  ~ {k} src L{a[k][0]}-{a[k][1]} -> new L{b[k][0]}-{b[k][1]} (+{plus}/-{minus})")
