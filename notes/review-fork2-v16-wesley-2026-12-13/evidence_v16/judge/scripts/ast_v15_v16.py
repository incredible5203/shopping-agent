"""Functions that differ between agent_v15.py and agent_v16.py (parsed as text with ast; nothing imported or run)."""
import ast, sys
F = '/work/_tensor/oro/private/oro/forks/fork_2'


def funcs(path):
    tree = ast.parse(open(path).read())
    out = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            for sub in node.body:
                if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    out[f'{node.name}.{sub.name}'] = ast.dump(sub)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            out.setdefault(node.name, ast.dump(node))
    return out


a, b = funcs(f'{F}/agent_v15.py'), funcs(f'{F}/agent_v16.py')
print('only in v15:', sorted(set(a) - set(b)))
print('only in v16:', sorted(set(b) - set(a)))
print('changed:', sorted(k for k in set(a) & set(b) if a[k] != b[k]))
for k in ('keep_messages', 'gate_due', 'gate_prompt'):
    hits = [x for x in a if x.split('.')[-1] == k]
    print(k, [(h, a[h] == b.get(h)) for h in hits])
