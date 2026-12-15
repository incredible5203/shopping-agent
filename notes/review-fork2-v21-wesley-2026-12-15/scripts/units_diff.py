"""Two agent files compared by syntax tree: units (functions and methods) changed, added and removed, and any other
top-level or class-level statement that differs. Nothing of either file runs.

usage: python3 -I -B units_diff.py OLD.py NEW.py
"""
import ast
import sys

sys.dont_write_bytecode = True


def parts(path):
    tree = ast.parse(open(path).read())
    units, other = {}, []
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            for member in node.body:
                if isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    units[f'{node.name}.{member.name}'] = ast.dump(member)
                else:
                    other.append((node.name, ast.dump(member)))
            other.append((node.name, 'class bases ' + ast.dump(ast.Module(body=[], type_ignores=[])) + str([ast.dump(b) for b in node.bases])))
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            units[node.name] = ast.dump(node)
        else:
            other.append(('<module>', ast.dump(node)))
    return units, other


a, oa = parts(sys.argv[1])
b, ob = parts(sys.argv[2])
changed = sorted(k for k in a if k in b and a[k] != b[k])
added = sorted(k for k in b if k not in a)
removed = sorted(k for k in a if k not in b)
print(f'units: {len(a)} -> {len(b)}; changed {len(changed)}, added {len(added)}, removed {len(removed)}')
print('changed:', changed)
print('added:', added)
print('removed:', removed)
sa, sb = sorted(oa), sorted(ob)
print('other statements (top level and class level):', 'identical' if sa == sb else f'DIFFER: {len(set(sa) ^ set(sb))} differ')
for x in sorted(set(sa) ^ set(sb))[:10]:
    print('   ', x[0], x[1][:200])
