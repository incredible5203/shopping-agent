import ast, sys
def funcs(path):
    src = open(path).read()
    tree = ast.parse(src)
    out = {}
    def walk(node, prefix=''):
        for ch in ast.iter_child_nodes(node):
            if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef)):
                out[prefix + ch.name] = ast.dump(ch, include_attributes=False)
                walk(ch, prefix + ch.name + '.')
            elif isinstance(ch, ast.ClassDef):
                walk(ch, prefix + ch.name + '.')
            elif isinstance(ch, (ast.Assign, ast.AnnAssign)) and node is tree:
                for t in (ch.targets if isinstance(ch, ast.Assign) else [ch.target]):
                    if isinstance(t, ast.Name):
                        out['=' + t.id] = ast.dump(ch.value, include_attributes=False)
    walk(tree)
    return out
a = funcs(sys.argv[1]); b = funcs(sys.argv[2])
changed = sorted(k for k in set(a) & set(b) if a[k] != b[k])
only_a = sorted(set(a) - set(b)); only_b = sorted(set(b) - set(a))
print('changed', len(changed)); [print('  ~', k) for k in changed]
print('only in first', len(only_a)); [print('  -', k) for k in only_a]
print('only in second', len(only_b)); [print('  +', k) for k in only_b]
